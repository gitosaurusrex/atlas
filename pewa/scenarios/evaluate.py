"""Backtest many scenario projects and pool the results (Ask ATLAS §12.1).

Each project is ingested into its own database, replayed weekly with ATLAS's ordinary backtest,
and scored with ATLAS's existing metrics. Two extras come from the scenario truth:
- label agreement: share of non-ambiguous steps where the rating matches the label;
- guard overrides, retries and unknown assessments, from the stored runs.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from statistics import mean, median
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from pewa import backtest as backtest_mod
from pewa.connectors.fixtures import FixtureConnector, load_meta, load_outcomes
from pewa.db import make_engine, session_scope
from pewa.ingest import ingest, save_outcomes
from pewa.labels import label_project
from pewa.llm import LLM
from pewa.models import Assessment, BacktestStep
from pewa.schemas import SOURCES


@dataclass
class ProjectResult:
    project: str
    split: str
    evaluation: backtest_mod.Evaluation
    agree: int = 0
    compared: int = 0
    per_story: dict[str, list[int]] = field(default_factory=dict)  # story -> [agree, compared]
    first_try: int = 0
    replies: int = 0
    guard_overrides: int = 0


def ingest_fixture(session: Session, name: str, base: Path | None = None) -> None:
    ingest(session, name, [FixtureConnector(name, s, base) for s in SOURCES])
    save_outcomes(session, name, load_outcomes(name, base))


def run_project(name: str, llm_factory: Callable[[Session], LLM], *, db_dir: Path, base: Path | None = None,
                split: str = "") -> ProjectResult:
    meta = load_meta(name, base)
    db = db_dir / f"{name}.db"
    db.unlink(missing_ok=True)
    engine = make_engine(db)
    with session_scope(engine) as session:
        ingest_fixture(session, name, base)
        llm = llm_factory(session)
        bt = backtest_mod.run(session, name, date.fromisoformat(meta["start"]), date.fromisoformat(meta["end"]), 7,
                              llm, label=f"scenarios {split}".strip())
        ev = backtest_mod.evaluate(session, bt)
        result = ProjectResult(name, split, ev)
        fixture = (base or _fixtures_base()) / name
        labels = {(l.epic_key, l.as_of.date()): l for l in label_project(session, name, fixture)}
        rows = session.execute(
            select(Assessment, BacktestStep.as_of).join(BacktestStep, BacktestStep.run_id == Assessment.run_id)
            .where(BacktestStep.backtest_id == bt.id)).all()
        for a, as_of in rows:
            detail = a.detail or {}
            if detail.get("skipped") == "done":
                continue
            result.replies += 1
            result.first_try += detail.get("attempts") == 1 and a.rating != "unknown"
            result.guard_overrides += bool(detail.get("guard"))
            label = labels.get((a.epic_key, as_of.date()))
            if label is None or label.skipped or label.ambiguous:
                continue
            hit = int(a.rating == label.rating)
            result.agree += hit
            result.compared += 1
            per = result.per_story.setdefault(label.story, [0, 0])
            per[0] += hit
            per[1] += 1
    return result


def _fixtures_base() -> Path:
    from pewa.config import get_settings

    return get_settings().pewa_fixtures_dir


def _pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}% ({n}/{d})" if d else "n/a"


def pooled(results: list[ProjectResult]) -> dict[str, Any]:
    """Pool counts across projects (micro-averaged), as ATLAS's metrics would on one big project."""
    evs = [r.evaluation for r in results]
    tp, fp, fn, tn = (sum(getattr(e, k) for e in evs) for k in ("tp", "fp", "fn", "tn"))
    leads = [x for e in evs for x in e.lead_times]
    sustained = [x for e in evs for x in e.sustained_lead_times]
    cites, valid = sum(e.citations_total for e in evs), sum(e.citations_valid for e in evs)
    per_story: dict[str, list[int]] = {}
    for r in results:
        for story, (a, c) in r.per_story.items():
            per_story.setdefault(story, [0, 0])
            per_story[story][0] += a
            per_story[story][1] += c
    return {
        "projects": len(results),
        "epics scored": tp + fp + fn + tn,
        "recall": _pct(tp, tp + fn),
        "precision": _pct(tp, tp + fp),
        "false alarm rate": _pct(fp, fp + tn),
        "lead time (mean / median days)": f"{mean(leads):.1f} / {median(leads):.0f}" if leads else "n/a",
        "sustained lead time (mean days)": f"{mean(sustained):.1f}" if sustained else "n/a",
        "citation validity": _pct(valid, cites),
        "label agreement": _pct(sum(r.agree for r in results), sum(r.compared for r in results)),
        "first-try validity": _pct(sum(r.first_try for r in results), sum(r.replies for r in results)),
        "unknown rate": _pct(sum(e.unknown_assessments for e in evs), sum(r.replies for r in results)),
        "guard override rate": _pct(sum(r.guard_overrides for r in results), sum(r.replies for r in results)),
        "per story": {s: _pct(a, c) for s, (a, c) in sorted(per_story.items())},
    }


CAVEATS = (
    "One run per configuration on synthetic projects shows a direction, not a settled accuracy rate. "
    "Results come from a simulator whose stories were designed by hand, which is why the new-story-type "
    "test set exists, and validation on a real finished project is still open (ATLAS issue #10)."
)


def render_markdown(title: str, model: str, sets: dict[str, list[ProjectResult]]) -> str:
    lines = [f"# {title}", "", f"Model: `{model}`. Steps: weekly (Mondays, end of day UTC).", "", f"> {CAVEATS}", ""]
    for name, results in sets.items():
        if not results:
            continue
        p = pooled(results)
        lines += [f"## {name}", "", "| metric | value |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in p.items() if k != "per story"]
        lines += ["", "Label agreement by story:", "", "| story | agreement |", "|---|---|"]
        lines += [f"| {s} | {v} |" for s, v in p["per story"].items()]
        lines += ["", "| project | recall | precision | label agreement |", "|---|---|---|---|"]
        for r in results:
            e = r.evaluation
            lines.append(f"| {r.project} | {_pct(e.tp, e.tp + e.fn)} | {_pct(e.tp, e.tp + e.fp)} | "
                         f"{_pct(r.agree, r.compared)} |")
        lines.append("")
    return "\n".join(lines)
