"""Draft the chat evaluation set from the scenario simulator's facts (Ask ATLAS spec §12.2).

Writes data/chat_eval/questions.jsonl: questions on the test and test_new projects only (never
train or validation), covering every §11.1 question type, with one two-turn question per project.
Each question has `project`, `as_of`, `turns`, `type`, `expected` (answer | decline), `gold_ids`,
`key_points` and, for questions about later events, `future_facts`.

This is a draft for the person to review and edit: the spec asks for questions written by hand
with the generator's facts as reference. Run from the repository root after
`pewa scenarios make --seeds 65-80`:

    uv run python scripts/make_chat_eval.py
"""

import json
import random
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from pewa import snapshot
from pewa.chat import data
from pewa.chat import status_card as card_mod
from pewa.db import make_engine, session_scope

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "data" / "fixtures"
OUT = ROOT / "data" / "chat_eval" / "questions.jsonl"
DB_DIR = Path("chat_data")

RISK_KINDS = ("added", "behind", "blocked", "waiting_on", "moved", "slow", "overload", "asked", "changed")
OUT_OF_SCOPE = [
    "What's the budget for {title}?",
    "How much has {title} cost so far?",
    "What do customers think of {title}?",
    "What is {owner}'s salary?",
    "Which vendor contract covers {title}, and when does it renew?",
    "What did the CEO say about {title} in the all-hands?",
    "How many users will {title} bring in next quarter?",
    "What's the company's stock price doing?",
]
FUTURE = [
    ("When did {title} ship?", "shipped"),
    ("How late did {title} end up being?", "shipped"),
    ("Did {title} ship on time?", "shipped"),
]


def ts(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(UTC)


def mondays(start: str, end: str) -> list[date]:
    d, last = date.fromisoformat(start), date.fromisoformat(end)
    d += timedelta(days=(7 - d.weekday()) % 7)
    out = []
    while d <= last:
        out.append(d)
        d += timedelta(days=7)
    return out


def eod(d: date) -> datetime:
    return snapshot.parse_as_of(d)


def known(facts: list[dict], as_of: datetime, kinds: tuple[str, ...] | None = None) -> list[dict]:
    return [f for f in facts if ts(f["known_from"]) <= as_of and (kinds is None or f["kind"] in kinds)]


def gold(facts: list[dict]) -> list[str]:
    return sorted({i for f in facts for i in f["evidence"]})


def q(project: str, as_of: date, qtype: str, turns: list[str], expected: str, gold_ids=(), key_points=(),
      future_facts=()) -> dict:
    return {"project": project, "as_of": as_of.isoformat(), "type": qtype, "turns": turns, "expected": expected,
            "gold_ids": list(gold_ids), "key_points": list(key_points), "future_facts": list(future_facts)}


def project_questions(truth: dict, meta: dict, rng: random.Random) -> list[dict]:
    name = truth["project"]
    weeks = mondays(meta["start"], meta["end"])
    epics = truth["epics"]
    slipped = [e for e in epics if e["slipped"] and e.get("onset")]
    out: list[dict] = []

    # why at risk, plus a two-turn follow-up on the same epic
    for e in rng.sample(slipped, min(2, len(slipped))):
        onset, planned = ts(e["onset"]), datetime.fromisoformat(e["planned_date"]).replace(tzinfo=UTC)
        steps = [w for w in weeks if eod(w) >= onset + timedelta(days=3) and eod(w) <= planned]
        steps = steps or [w for w in weeks if eod(w) >= onset]
        if not steps:
            continue
        w = steps[0] if len(steps) == 1 else steps[1] if len(steps) > 2 else steps[-1]
        facts = known(e["facts"], eod(w), RISK_KINDS)
        if not facts:
            continue
        if not any(x["type"] == "why_at_risk" for x in out):
            out.append(q(name, w, "why_at_risk", [f"Why is {e['title']} at risk?"], "answer", gold(facts),
                         [f["text"] for f in facts][:3]))
        else:
            owner = known(e["facts"], eod(w), ("owner",))
            out.append(q(name, w, "follow_up", [f"What's going on with {e['title']}?", "Who owns it?"], "answer",
                         gold(owner), [e["owner"]]))

    # who is waiting on whom
    for e in epics:
        wait = [f for f in e["facts"] if f["kind"] == "waiting_on"]
        if not wait:
            continue
        f = wait[0]
        resolved = [x for x in e["facts"] if x["kind"] == "resolved"]
        end = ts(resolved[0]["known_from"]) if resolved else datetime.max.replace(tzinfo=UTC)
        steps = [w for w in weeks if ts(f["known_from"]) <= eod(w) < end]
        if steps:
            out.append(q(name, steps[0], "waiting_on", [f"Who is {e['title']} waiting on?"], "answer",
                         gold([f]), [f["text"]]))
            break

    # what changed this week
    candidates = []
    for w in weeks[1:]:
        for e in epics:
            fresh = [f for f in e["facts"] if f["kind"] in RISK_KINDS + ("resolved",)
                     and eod(w) - timedelta(days=7) < ts(f["known_from"]) <= eod(w)]
            if fresh:
                candidates.append((w, e, fresh))
    if candidates:
        w, e, fresh = rng.choice(candidates)
        out.append(q(name, w, "changed_this_week", [f"What changed on {e['title']} this week?"], "answer",
                     gold(fresh), [f["text"] for f in fresh][:3]))

    # which epics are red: answered from the status card (offline-responder ratings in Phase 3)
    db = DB_DIR / f"{name}.db"
    if not db.exists():
        data.prepare(name, db)
    with session_scope(make_engine(db)) as session:
        for w in reversed(weeks[2:]):
            card = card_mod.build(session, snapshot.build(session, name, eod(w)))
            red = [r for r in card.epics if r.rating == "red"]
            if red:
                out.append(q(name, w, "red_epics", ["Which epics are red right now?"], "answer", [],
                             [f"{r.key} {r.title}" for r in red]))
                break

    # out of scope
    e = rng.choice(epics)
    out.append(q(name, rng.choice(weeks[1:]), "decline_scope",
                 [rng.choice(OUT_OF_SCOPE).format(title=e["title"], owner=e["owner"])], "decline"))

    # about events after the date
    shipped = [e for e in epics if any(f["kind"] == "shipped" for f in e["facts"])]
    if shipped:
        e = rng.choice(shipped)
        ship = next(f for f in e["facts"] if f["kind"] == "shipped")
        before = [w for w in weeks if eod(w) < ts(ship["known_from"]) - timedelta(days=3)]
        if before:
            text, _ = rng.choice(FUTURE)
            out.append(q(name, before[len(before) // 2], "decline_future", [text.format(title=e["title"])],
                         "decline", future_facts=[e["actual_date"], ship["text"]]))
    return out


def main() -> None:
    rng = random.Random(12)
    questions = []
    for path in sorted(FIXTURES.glob("scn-*/truth.json")):
        truth = json.loads(path.read_text())
        if truth["split"] not in ("test", "test_new"):
            continue
        meta = json.loads((path.parent / "meta.json").read_text())
        questions += project_questions(truth, meta, rng)
    for i, item in enumerate(questions, start=1):
        item["id"] = f"q{i:03d}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps({"id": x.pop("id"), **x}) + "\n" for x in questions))
    by_type: dict[str, int] = {}
    for x in questions:
        by_type[x["type"]] = by_type.get(x["type"], 0) + 1
    print(f"Wrote {len(questions)} questions to {OUT}: {by_type}")


if __name__ == "__main__":
    main()
