"""Scenario generator, labels and splits (Ask ATLAS §6, §15)."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from conftest import ListConnector
from pewa import assess, snapshot
from pewa.cli import app
from pewa.config import REPO_ROOT, get_settings
from pewa.connectors.fixtures import FixtureConnector
from pewa.db import make_engine, session_scope
from pewa.ingest import ingest
from pewa.labels import ambiguous_steps, label_project, rating_for, step_dates
from pewa.scenarios.check import check_manifest, run_checks
from pewa.scenarios.evaluate import ingest_fixture, run_project
from pewa.scenarios.generate import (MANIFEST, SPLITS, TRAINING_SPLITS, generate, load_manifest, manifest_entry,
                                     parse_seeds, story_mix, write_project)
from pewa.scenarios.stories import HELD_OUT, ON_TIME, SLIPPING, STORIES
from pewa.llm import LLM
from pewa.schemas import SOURCES

ALL = list(STORIES)  # one project with every story, held-out one included (never a training project)


def utc(*a: int) -> datetime:
    return datetime(*a, tzinfo=UTC)  # type: ignore[misc]


@pytest.fixture(scope="module")
def every_story(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, str]:
    base = tmp_path_factory.mktemp("fixtures")
    name = "scn-901"
    write_project(generate(901, ALL, "test_new"), base / name)
    return base, name


@pytest.fixture(scope="module")
def every_story_db(every_story, tmp_path_factory: pytest.TempPathFactory):
    base, name = every_story
    engine = make_engine(tmp_path_factory.mktemp("db") / "scn.db")
    with session_scope(engine) as s:
        ingest_fixture(s, name, base)
    return engine


@pytest.fixture
def scn(every_story_db):
    with session_scope(every_story_db) as s:
        yield s
        s.rollback()


@pytest.fixture(scope="module")
def truth(every_story) -> dict[str, dict]:
    base, name = every_story
    return {t["story"]: t for t in json.loads((base / name / "truth.json").read_text())["epics"]}


# ----- generation -------------------------------------------------------------------------------


def test_same_seed_same_project():
    assert json.dumps(generate(3), sort_keys=True) == json.dumps(generate(3), sort_keys=True)
    assert generate(3)["jira.json"] != generate(4)["jira.json"]


def test_parse_seeds():
    assert parse_seeds("1-3,7,9-10") == [1, 2, 3, 7, 9, 10]


def test_every_story_generates_its_evidence_and_outcome(every_story, truth):
    base, name = every_story
    files = {f: json.loads((base / name / f).read_text()) for f in ("jira.json", "github.json", "slack.json",
                                                                        "outcomes.json", "meta.json")}
    from pewa.schemas import make_event_id

    ids = {make_event_id(name, src, r["kind"], r["entity_id"], datetime.fromisoformat(r["occurred_at"]))
           for src in ("jira", "github", "slack") for r in files[f"{src}.json"]}
    outcomes = {o["epic_key"]: o for o in files["outcomes.json"]}
    assert set(truth) == set(STORIES)
    for story, t in truth.items():
        assert t["evidence"], story
        assert all(e["id"] in ids for e in t["evidence"]), story
        o = outcomes[t["epic_key"]]
        assert (o["planned_date"], o["actual_date"], o["slipped"]) == (t["planned_date"], t["actual_date"], t["slipped"])
        assert t["slipped"] == (story in SLIPPING), story
        if story in SLIPPING:
            assert t["onset"] and t["onset"] < t["planned_date"], story
    assert all(e["occurred_at"] <= files["meta.json"]["end"] + "T23:59:59" for src in ("jira", "github", "slack")
               for e in files[f"{src}.json"])


def test_story_specifics(truth, scn: Session, every_story):
    _, name = every_story
    end = snapshot.build(scn, name, utc(2030, 1, 1))
    events = {e.id: e for e in end.events}
    # blocked_review: an 7+ business day wait on another team's reviewer
    br = truth["blocked_review"]
    assert br["vars"]["team"] and any(events[e["id"]].kind == "pr_review_requested" for e in br["evidence"])
    # scope_growth: tickets added after the epic started, 25-50% of the baseline
    assert 25 <= int(truth["scope_growth"]["vars"]["pct"]) <= 50
    # due_date_churn: at least two pushes
    assert len(truth["due_date_churn"]["pushes"]) >= 2
    # vendor_dependency: visible only in Slack (plus the ticket's own status)
    vd = truth["vendor_dependency"]
    sources = {events[e["id"]].source for e in vd["evidence"] if datetime.fromisoformat(e["at"]) <= datetime.fromisoformat(vd["onset"])}
    assert sources <= {"slack", "jira"} and "github" not in sources
    # late_scare: the blocker clears within a week, on time
    ls = truth["late_scare"]
    gap = datetime.fromisoformat(ls["resolved"]) - datetime.fromisoformat(ls["onset"])
    assert gap.days <= 7 and not ls["slipped"]
    # noisy_healthy: a reopen fixed the next day
    assert any(f["kind"] == "noise" and "reopened" in f["text"] for f in truth["noisy_healthy"]["facts"])


def test_owner_overload_exceeds_the_in_progress_limit(truth, scn: Session, every_story):
    _, name = every_story
    t = truth["owner_overload"]
    state = snapshot.build(scn, name, datetime.fromisoformat(t["onset"]))
    load = sum(1 for k in state.tickets.values() if k.assignee == t["owner"] and k.category == "in_progress")
    assert load > get_settings().pewa_owner_overload_n


@pytest.mark.parametrize("frac", [0.2, 0.45, 0.7, 0.95])
def test_scenario_snapshot_matches_store_truncated_at_as_of(every_story, scn: Session, tmp_path, frac):
    """ATLAS's strongest leakage check, on a scenario project: a store with the full history and a store
    that only saw events up to as_of give the same snapshot."""
    base, name = every_story
    meta = json.loads((base / name / "meta.json").read_text())
    steps = step_dates(meta)
    when = steps[int(frac * (len(steps) - 1))]
    full = snapshot.build(scn, name, when)
    with session_scope(make_engine(tmp_path / "trunc.db")) as truncated:
        past = [e for s in SOURCES for e in FixtureConnector(name, s, base).fetch() if e.occurred_at <= when]
        ingest(truncated, name, [ListConnector(s, past) for s in SOURCES], incremental=False)
        expected = snapshot.build(truncated, name, when)
    assert full.events and full == expected
    assert all(e.occurred_at <= when for e in full.events)


# ----- labels -----------------------------------------------------------------------------------


def _t(story: str, onset: str | None = None, resolved: str | None = None, pushes=()) -> dict:
    return {"story": story, "onset": onset, "resolved": resolved, "pushes": list(pushes)}


def test_rating_rules():
    onset = "2026-02-02T10:00:00+00:00"
    assert rating_for(_t("blocked_review", onset), utc(2026, 2, 1), 20) == "green"
    assert rating_for(_t("blocked_review", onset), utc(2026, 2, 2, 23), 20) == "amber"
    assert rating_for(_t("blocked_review", onset), utc(2026, 2, 9), 10) == "red"  # within 10 business days
    assert rating_for(_t("blocked_review", onset), utc(2026, 2, 9), 11) == "amber"
    pushed = _t("scope_growth", onset, pushes=["2026-02-05T15:00:00+00:00"])
    assert rating_for(pushed, utc(2026, 2, 6), 30) == "red"  # after a push
    assert rating_for(pushed, utc(2026, 2, 4), 30) == "amber"
    scare = _t("late_scare", onset, resolved="2026-02-06T11:00:00+00:00")
    assert [rating_for(scare, utc(2026, 2, d), 5) for d in (1, 3, 9)] == ["green", "amber", "green"]
    for story in ("healthy", "noisy_healthy"):
        assert rating_for(_t(story), utc(2026, 3, 1), 1) == "green"


def test_ambiguous_steps_are_the_neighbours_of_onset():
    steps = [utc(2026, 1, d, 23, 59) for d in (5, 12, 19, 26)]
    assert ambiguous_steps(_t("blocked_review", "2026-01-14T10:00:00+00:00"), steps) == {steps[1], steps[2]}
    assert ambiguous_steps(_t("healthy"), steps) == set()


def test_every_label_passes_atlas_validator_and_guard(scn: Session, every_story):
    base, name = every_story
    labels = label_project(scn, name, base / name)
    assert labels
    problems = [(l.epic_key, l.as_of, l.problems) for l in labels if l.problems]
    assert problems == []
    seen = {(l.story, l.rating) for l in labels if not l.skipped}
    for story in SLIPPING:
        assert (story, "green") in seen and ((story, "amber") in seen or (story, "red") in seen), story
    for story in ("healthy", "noisy_healthy"):
        assert {r for s, r in seen if s == story} == {"green"}


def test_label_citations_are_known_by_the_step(scn: Session, every_story, truth):
    base, name = every_story
    times = {e["id"]: datetime.fromisoformat(e["at"]) for t in truth.values() for e in t["evidence"]}
    for l in label_project(scn, name, base / name):
        for risk in (l.output or {}).get("key_risks", []):
            for i in risk["evidence_ids"]:
                assert i in l.packet.evidence_ids
                assert times.get(i, l.as_of) <= l.as_of


def test_label_text_never_names_later_facts(scn: Session, every_story, truth):
    """A label written before the scope was added mustn't name the added tickets."""
    base, name = every_story
    t = truth["scope_growth"]
    added_at = datetime.fromisoformat(t["var_times"]["added"])
    first_added = t["vars"]["added"].split(", ")[0]
    for l in label_project(scn, name, base / name, epic=t["epic_key"]):
        if l.output and l.as_of < added_at:
            assert first_added not in json.dumps(l.output)


def test_label_text_names_only_tickets_the_packet_shows(scn: Session, every_story):
    """Story facts (tickets, teams, PRs) appear in a label only when the packet's evidence shows them."""
    base, name = every_story
    checked = 0
    for l in label_project(scn, name, base / name):
        if not l.output or l.rating == "green":
            continue
        shown = "\n".join(e.summary for e in l.packet.evidence)
        text = l.output["rationale"] + " " + " ".join(r["summary"] for r in l.output["key_risks"])
        for key in set(re.findall(r"\b[A-Z]{2,4}-\d+\b", text)) - {l.epic_key}:
            assert key in shown, f"{l.epic_key} {l.as_of:%Y-%m-%d} names {key}, which its packet doesn't show"
            checked += 1
    assert checked


def test_scope_count_includes_a_late_add_once_known(tmp_path):
    """Seed 37's Search filters adds 4 tickets, then a fifth as a late add; red labels count all 5."""
    write_project(generate(37, manifest_entry(37)["stories"], "train"), tmp_path / "scn-037")
    engine = make_engine(tmp_path / "s.db")
    with session_scope(engine) as s:
        ingest_fixture(s, "scn-037", tmp_path)
        labels = label_project(s, "scn-037", tmp_path / "scn-037", epic="MER-2")
    late = [l for l in labels if l.as_of == utc(2026, 2, 2, 23, 59, 59, 999999)][0]
    assert "MER-89" in late.output["rationale"] and "5 tickets" in late.output["key_risks"][0]["summary"]


def test_labels_use_the_local_evidence_cap(scn: Session, every_story):
    base, name = every_story
    labels = [l for l in label_project(scn, name, base / name) if l.packet]
    assert max(len(l.packet.evidence) for l in labels) <= get_settings().pewa_local_max_evidence


def test_claude_path_keeps_forty_evidence_items():
    assert assess.MAX_EVIDENCE == 40
    import inspect

    assert inspect.signature(assess.build_packet).parameters["max_evidence"].default == 40


# ----- splits -----------------------------------------------------------------------------------


def test_committed_manifest_follows_the_split_rules():
    entries = load_manifest(MANIFEST)
    assert len(entries) == 80
    assert check_manifest(entries) == []
    by_split = {s: [e for e in entries if e["split"] == s] for s in SPLITS}
    assert [len(by_split[s]) for s in ("train", "val", "test", "test_new")] == [56, 8, 10, 6]
    for e in entries:
        if e["split"] in TRAINING_SPLITS:
            assert HELD_OUT not in e["stories"]
        assert any(s in SLIPPING for s in e["stories"]) and any(s in ON_TIME for s in e["stories"])
    assert all(HELD_OUT in e["stories"] for e in by_split["test_new"])
    assert "atlas" not in {e["project"] for e in entries}


def test_manifest_check_catches_contamination():
    bad = manifest_entry(1)
    bad["stories"] = bad["stories"] + [HELD_OUT]
    assert any(HELD_OUT in p for p in check_manifest([bad]))
    assert any("listed 2 times" in p for p in check_manifest([manifest_entry(2), manifest_entry(2)]))


def test_story_mix_rules():
    for seed in range(1, 120):
        split = "test_new" if seed % 7 == 0 else "train"
        mix = story_mix(seed, split)
        assert 4 <= len(mix) <= 6 and len(set(mix)) == len(mix)
        assert (HELD_OUT in mix) == (split == "test_new")


# ----- end to end -------------------------------------------------------------------------------


def test_offline_backtest_and_label_agreement(every_story, tmp_path):
    base, name = every_story
    r = run_project(name, lambda s: LLM(dry_run=True, session=s), db_dir=tmp_path, base=base, split="test_new")
    assert r.compared > 0 and 0 < r.agree <= r.compared
    assert r.evaluation.tp + r.evaluation.fn == len(SLIPPING)
    assert r.first_try == r.replies


def test_cli_make_check_and_labels(tmp_path, monkeypatch):
    monkeypatch.setenv("PEWA_FIXTURES_DIR", str(tmp_path))
    get_settings.cache_clear()
    runner = CliRunner()
    result = runner.invoke(app, ["scenarios", "make", "--seeds", "3", "--no-manifest"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "scn-003" / "truth.json").exists()
    result = runner.invoke(app, ["scenarios", "check", "--seeds", "3"])
    assert result.exit_code == 0, result.output
    assert "All checks passed" in result.output
    result = runner.invoke(app, ["labels", "--project", "scn-003", "--json"])
    assert result.exit_code == 0, result.output
    assert '"rating"' in result.output


def test_checks_flag_a_stale_project(tmp_path):
    entry = manifest_entry(5)
    files = generate(5)
    files["outcomes.json"][0]["slipped"] = not files["outcomes.json"][0]["slipped"]
    write_project(files, tmp_path / entry["project"])
    result = run_checks([entry], tmp_path)
    assert any("differs" in p for p in result.problems)


def test_manifest_path_is_committed():
    assert MANIFEST.is_relative_to(REPO_ROOT / "data")
