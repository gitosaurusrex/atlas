"""Chat evaluation harness (Ask ATLAS spec §12.2): `pewa chat-eval` and `pewa chat-eval-compare`.

For every question in data/chat_eval/questions.jsonl it prepares (once) the project's database and
index under `chat_data/`, runs the pipeline as of the question's date (two-turn questions feed the
first answer back as history) and scores:

- retrieval: recall@12 of the question's gold evidence ids;
- citation validity: cited ids that were retrieved, counted before unknown ids are dropped;
- citation support: cited sentences whose cited documents entail them, judged by a small local NLI
  cross-encoder on CPU (an automated proxy, to be spot-checked by hand);
- key-point recall: a fuzzy word-overlap match of each key point against the answer;
- decline accuracy: precision and recall on questions that should be declined, and the false-decline
  rate on answerable ones;
- time leakage: answers that state a fact listed as only known after the date (target 0);
- speed: median and 90th percentile time to first token and total time per question.
"""

import json
import re
import statistics
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pewa.chat import citations
from pewa.chat.retrieve import tokenize
from pewa.config import get_settings

NLI_MODEL = "cross-encoder/nli-deberta-v3-small"
KEY_POINT_OVERLAP = 0.5
CAVEAT = ("One run per configuration on synthetic projects shows a direction, not a settled accuracy rate. "
          "Results come from a simulator whose stories were designed by hand, and the questions were drafted "
          "from that simulator's facts, so real-project validation is still open (ATLAS issue #10). Citation "
          "support comes from a small NLI model and is a proxy.")


@dataclass
class QResult:
    id: str
    project: str
    as_of: str
    type: str
    expected: str
    turns: list[str]
    answer: str
    outcome: str
    retrieved: list[str]
    cited: list[str]
    invalid: list[str]
    errors: list[str]
    gold_ids: list[str]
    key_points: list[str]
    key_points_hit: list[bool] = field(default_factory=list)
    recall_at_k: float | None = None
    supported: list[bool] = field(default_factory=list)
    leaked: list[str] = field(default_factory=list)
    ttft_ms: int | None = None
    total_ms: int = 0
    raw: str = ""


@dataclass
class EvalRun:
    label: str
    model: str
    embed_model: str
    retry_on_invalid: bool
    started_at: str
    hardware: str
    results: list[QResult]

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "EvalRun":
        return cls(**{**data, "results": [QResult(**r) for r in data["results"]]})


# ----- scoring helpers ---------------------------------------------------------------------------


def key_point_hit(point: str, answer: str) -> bool:
    want = set(tokenize(point))
    if not want:
        return False
    have = set(tokenize(answer))
    return len(want & have) / len(want) >= KEY_POINT_OVERLAP


def leaks(answer: str, future_facts: list[str]) -> list[str]:
    """Future facts the answer states. A fact's dates must appear in the answer (dates are what a
    later outcome adds: "shipped on 2026-04-28"); a fact with no date needs 80% word overlap."""
    found = []
    for fact in future_facts:
        dates = re.findall(r"\d{4}-\d{2}-\d{2}", fact)
        if dates:
            if any(d in answer for d in dates):
                found.append(fact)
        elif len(tokenize(fact)) >= 3:
            want, have = set(tokenize(fact)), set(tokenize(answer))
            if len(want & have) / len(want) >= 0.8:
                found.append(fact)
    return found


def cited_sentences(answer: str) -> list[tuple[str, list[str]]]:
    """(sentence without citations, cited ids) for each sentence that cites something."""
    out = []
    for sentence in re.split(r"(?<=[.!?\]])\s+(?=[A-Z0-9*\-])", answer):
        ids = citations.citation_ids(sentence)
        text = re.sub(r"\s*\[[^\]]+\]", "", sentence).strip(" -*")
        if ids and len(text.split()) >= 3:
            out.append((text, ids))
    return out


class NLIJudge:
    def __init__(self, model_name: str = NLI_MODEL):
        from sentence_transformers import CrossEncoder

        self.name = model_name
        self.model = CrossEncoder(model_name, device="cpu")
        id2label = self.model.model.config.id2label
        self.entail = next(int(i) for i, lab in id2label.items() if lab.lower().startswith("entail"))

    def supports(self, premise: str, hypothesis: str) -> bool:
        scores = self.model.predict([(premise, hypothesis)], apply_softmax=True)[0]
        return int(scores.argmax()) == self.entail


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(pct / 100 * (len(ordered) - 1)))]


# ----- running -----------------------------------------------------------------------------------


def load_questions(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def ensure_project(project: str, data_dir: Path) -> tuple[Path, Path]:
    from pewa.chat import data, documents
    from pewa.chat import index as index_mod
    from pewa.db import make_engine, session_scope

    db = data_dir / f"{project}.db"
    idx = data_dir / "index"
    if not db.exists():
        data.prepare(project, db)
    if not (idx / project / "manifest.json").exists():
        with session_scope(make_engine(db)) as session:
            docs = documents.build(session, project)
        index_mod.save(index_mod.build(project, docs, index_mod.shared_embedder()), idx)
    return db, idx


def hardware() -> str:
    import os
    import platform

    cpu = platform.processor() or platform.machine()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return f"{os.cpu_count()} vCPU {cpu}, no GPU"


def run(questions_path: Path, llm_opt: str, *, data_dir: Path, projects: list[str] | None = None, limit: int = 0,
        nli: bool = True, label: str = "", progress: Callable[[str], None] = lambda m: None) -> EvalRun:
    from pewa.chat.cli import make_pipeline
    from pewa.db import make_engine, session_scope
    from pewa.snapshot import parse_as_of

    cfg = get_settings()
    questions = load_questions(questions_path)
    if projects:
        questions = [q for q in questions if q["project"] in projects]
    if limit:
        questions = questions[:limit]
    judge = NLIJudge() if nli else None
    results: list[QResult] = []
    model_label = "dry-run" if llm_opt == "dry-run" else f"local:{cfg.pewa_local_model_file}"
    by_project: dict[str, list[dict[str, Any]]] = {}
    for q in questions:
        by_project.setdefault(q["project"], []).append(q)
    for project, qs in by_project.items():
        db, idx = ensure_project(project, data_dir)
        with session_scope(make_engine(db)) as session:
            pipe = make_pipeline(session, project, llm_opt, index_dir=idx)
            for q in qs:
                as_of = parse_as_of(q["as_of"])
                history: list[tuple[str, str]] = []
                total = 0
                ttft = None
                for turn in q["turns"]:
                    r = pipe.ask(turn, as_of, history=history)
                    history.append((turn, r.answer))
                    total += r.total_ms
                    if r.timings:
                        ttft = r.timings[-1]["ttft_ms"]
                docs = {d.id: d for d in r.docs}
                res = QResult(
                    id=q["id"], project=project, as_of=q["as_of"], type=q["type"], expected=q["expected"],
                    turns=q["turns"], answer=r.answer, outcome=r.outcome, retrieved=list(docs), cited=r.cited,
                    invalid=r.invalid, errors=r.errors, gold_ids=q["gold_ids"], key_points=q["key_points"],
                    ttft_ms=ttft, total_ms=total, raw=r.raw,
                )
                if q["gold_ids"]:
                    res.recall_at_k = len(set(q["gold_ids"]) & set(docs)) / len(q["gold_ids"])
                if q["expected"] == "answer" and r.outcome != "decline":
                    res.key_points_hit = [key_point_hit(kp, r.answer) for kp in q["key_points"]]
                res.leaked = leaks(r.answer, q.get("future_facts", []))
                if judge and r.outcome == "answer":
                    card = r.card.to_text()
                    for sentence, ids in cited_sentences(r.answer):
                        premise = " ".join(card if i == citations.STATUS else docs[i].text
                                           for i in ids if i == citations.STATUS or i in docs)
                        res.supported.append(bool(premise) and judge.supports(premise, sentence))
                results.append(res)
                progress(f"  {q['id']} {project} {q['type']}: {r.outcome} ({total / 1000:.1f} s)")
    return EvalRun(label=label, model=model_label, embed_model=cfg.pewa_embed_model,
                   retry_on_invalid=cfg.pewa_chat_retry_on_invalid,
                   started_at=datetime.now(UTC).isoformat(timespec="seconds"), hardware=hardware(), results=results)


# ----- metrics and reports -----------------------------------------------------------------------


def _pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}% ({n}/{d})" if d else "n/a"


def metrics(run: EvalRun) -> dict[str, str]:
    rs = run.results
    answerable = [r for r in rs if r.expected == "answer"]
    declinable = [r for r in rs if r.expected == "decline"]
    predicted_decline = [r for r in rs if r.outcome == "decline"]
    recalls = [r.recall_at_k for r in rs if r.recall_at_k is not None]
    cited = [c for r in rs for c in r.cited]
    invalid = [c for r in rs for c in r.invalid]
    supported = [s for r in rs for s in r.supported]
    kp = [h for r in answerable for h in (r.key_points_hit or [False] * len(r.key_points))]
    ttft = [r.ttft_ms / 1000 for r in rs if r.ttft_ms is not None]
    total = [r.total_ms / 1000 for r in rs]
    future = [r for r in rs if r.type == "decline_future"]

    def secs(values: list[float]) -> str:
        if not values:
            return "n/a"
        return f"{statistics.median(values):.1f} s / {percentile(values, 90):.1f} s"

    return {
        "questions": str(len(rs)),
        "outcomes (answer / decline / fallback)": " / ".join(
            str(sum(r.outcome == o for r in rs)) for o in ("answer", "decline", "fallback")),
        "retrieval recall@12 (mean)": f"{100 * statistics.mean(recalls):.0f}% ({len(recalls)} questions)" if recalls
        else "n/a",
        "citation validity (before dropping)": _pct(len(cited) - len(invalid), len(cited)),
        "citation support (NLI)": _pct(sum(supported), len(supported)),
        "key-point recall (fuzzy)": _pct(sum(kp), len(kp)),
        "decline precision": _pct(sum(r.expected == "decline" for r in predicted_decline), len(predicted_decline)),
        "decline recall": _pct(sum(r.outcome == "decline" for r in declinable), len(declinable)),
        "false-decline rate (answerable)": _pct(sum(r.outcome == "decline" for r in answerable), len(answerable)),
        "fallback rate": _pct(sum(r.outcome == "fallback" for r in rs), len(rs)),
        "time leakage (answers stating a later fact)": _pct(sum(bool(r.leaked) for r in rs), len(rs)),
        "future questions declined": _pct(sum(r.outcome == "decline" for r in future), len(future)),
        "time to first token, median / p90": secs(ttft),
        "total time per question, median / p90": secs(total),
    }


def by_type(run: EvalRun) -> list[tuple[str, str, str, str]]:
    rows = []
    for t in sorted({r.type for r in run.results}):
        rs = [r for r in run.results if r.type == t]
        ok = [r for r in rs if (r.outcome == "decline") == (r.expected == "decline") and r.outcome != "fallback"]
        kp = [h for r in rs for h in r.key_points_hit]
        rows.append((t, str(len(rs)), _pct(len(ok), len(rs)), _pct(sum(kp), len(kp)) if kp else "–"))
    return rows


def render(run: EvalRun) -> str:
    lines = [f"# Chat evaluation: {run.label or run.model}", "",
             f"Model: `{run.model}`. Embeddings: `{run.embed_model}`. Retry on invalid: "
             f"{'on' if run.retry_on_invalid else 'off'}. Hardware: {run.hardware}. Run at {run.started_at}.", "",
             f"> {CAVEAT}", "", "| metric | value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in metrics(run).items()]
    lines += ["", "By question type (right kind of reply: an answer when one was expected, a decline when one was):",
              "", "| type | questions | right kind of reply | key points |", "|---|---|---|---|"]
    lines += [f"| {t} | {n} | {ok} | {kp} |" for t, n, ok, kp in by_type(run)]
    return "\n".join(lines) + "\n"


def render_compare(a: EvalRun, b: EvalRun) -> str:
    ma, mb = metrics(a), metrics(b)
    lines = [f"# Chat evaluation: {a.label or a.model} vs {b.label or b.model}", "", f"> {CAVEAT}", "",
             f"| metric | {a.label or a.model} | {b.label or b.model} |", "|---|---|---|"]
    lines += [f"| {k} | {ma[k]} | {mb.get(k, '–')} |" for k in ma]
    return "\n".join(lines) + "\n"


def write(run: EvalRun, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", (run.label or run.model)).strip("-")
    md, js = out / f"chat-eval-{stem}.md", out / f"chat-eval-{stem}.json"
    md.write_text(render(run))
    js.write_text(json.dumps(asdict(run), indent=1) + "\n")
    return [md, js]
