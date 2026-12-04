"""`pewa scenarios check`: determinism, story evidence, outcomes, labels and split rules (Ask ATLAS §15)."""

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pewa.db import make_engine, session_scope
from pewa.labels import label_project
from pewa.scenarios.evaluate import ingest_fixture
from pewa.scenarios.generate import TRAINING_SPLITS, generate, split_for, story_mix
from pewa.scenarios.stories import HELD_OUT


@dataclass
class CheckResult:
    projects: int = 0
    labels: int = 0
    ambiguous: int = 0
    by_rating: Counter[str] = field(default_factory=Counter)
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def check_manifest(entries: list[dict[str, Any]]) -> list[str]:
    problems = []
    names = Counter(e["project"] for e in entries)
    problems += [f"{n}: listed {c} times in the manifest" for n, c in names.items() if c > 1]
    for e in entries:
        if e["project"] == "atlas":
            problems.append("atlas must never be a scenario project")
        if e["split"] != split_for(e["seed"]):
            problems.append(f"{e['project']}: split {e['split']} doesn't match its seed's split {split_for(e['seed'])}")
        if e["stories"] != story_mix(e["seed"], e["split"]):
            problems.append(f"{e['project']}: story mix doesn't match what its seed generates")
        if e["split"] in TRAINING_SPLITS and HELD_OUT in e["stories"]:
            problems.append(f"{e['project']}: {HELD_OUT} in a training split ({e['split']})")
        if e["split"] == "test_new" and HELD_OUT not in e["stories"]:
            problems.append(f"{e['project']}: test_new project without {HELD_OUT}")
    return problems


def check_project(entry: dict[str, Any], base: Path, result: CheckResult) -> None:
    name = entry["project"]
    fresh = generate(entry["seed"], entry["stories"], entry["split"])
    again = generate(entry["seed"], entry["stories"], entry["split"])
    if json.dumps(fresh, sort_keys=True) != json.dumps(again, sort_keys=True):
        result.problems.append(f"{name}: generation is not deterministic")
    folder = base / name
    for fname, data in fresh.items():
        path = folder / fname
        if not path.exists():
            result.problems.append(f"{name}: {fname} missing; run `pewa scenarios make --seeds {entry['seed']}`")
            return
        if json.loads(path.read_text()) != data:
            result.problems.append(f"{name}: {fname} differs from what seed {entry['seed']} generates (stale?)")

    events = {}
    for src in ("jira", "github", "slack"):
        for r in fresh[f"{src}.json"]:
            events[(src, r["kind"], r["entity_id"], r["occurred_at"])] = r
    from pewa.schemas import make_event_id
    from datetime import datetime

    ids = {make_event_id(name, k[0], k[1], k[2], datetime.fromisoformat(k[3])) for k in events}
    outcomes = {o["epic_key"]: o for o in fresh["outcomes.json"]}
    for t in fresh["truth.json"]["epics"]:
        missing = [e["id"] for e in t["evidence"] if e["id"] not in ids]
        if missing:
            result.problems.append(f"{name} {t['epic_key']} ({t['story']}): evidence ids not in the events {missing[:3]}")
        if not t["evidence"]:
            result.problems.append(f"{name} {t['epic_key']} ({t['story']}): no evidence events")
        o = outcomes[t["epic_key"]]
        if (o["planned_date"], o["actual_date"], o["slipped"]) != (t["planned_date"], t["actual_date"], t["slipped"]):
            result.problems.append(f"{name} {t['epic_key']}: outcomes.json disagrees with the story truth")
        if t["slipped"] and not t["onset"]:
            result.problems.append(f"{name} {t['epic_key']} ({t['story']}): slips but has no onset")
        if t["onset"] and t["onset"] >= t["planned_date"]:
            result.problems.append(f"{name} {t['epic_key']} ({t['story']}): onset on or after the planned date")

    engine = make_engine(":memory:")
    with session_scope(engine) as session:
        ingest_fixture(session, name, base)
        for label in label_project(session, name, folder):
            if label.skipped:
                continue
            result.labels += 1
            result.ambiguous += label.ambiguous
            result.by_rating[label.rating] += 1
            for p in label.problems:
                result.problems.append(f"{name} {label.epic_key} {label.as_of:%Y-%m-%d} ({label.story}, "
                                       f"{label.rating}): {p}")
    result.projects += 1


def run_checks(entries: list[dict[str, Any]], base: Path) -> CheckResult:
    result = CheckResult(problems=check_manifest(entries))
    for entry in entries:
        check_project(entry, base, result)
    return result
