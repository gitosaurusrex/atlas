"""Chat documents built from a project's ingested data (Ask ATLAS spec §7.1).

Three kinds, each with the moment it became known (`time`), so retrieval can drop anything after the
chosen date before scoring:

- **event**: one per event. The text indexed for search is `assess.describe(event, state)` with the
  state as of the end of the event's own day, so it never names anything learned later. The text
  shown at query time is described again from the snapshot as of the chosen date.
- **signal**: one per detector signal per weekly step, known from that step.
- **assessment**: the rationale and key risks of a stored run, known from the run's `as_of`.

An event's epic is deliberately not stored: it's resolved at query time from the snapshot, so a
ticket moved to another epic later doesn't carry its old activity with it.
"""

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime, time
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from pewa import assess as assess_mod
from pewa import backtest as backtest_mod
from pewa import signals as signals_mod
from pewa import snapshot as snapshot_mod
from pewa.models import Assessment, Run

KINDS = ("event", "signal", "assessment")


@dataclass
class Doc:
    id: str  # evt_… for events (ATLAS's evidence id), sig_… or asm_… otherwise
    kind: str
    text: str
    time: datetime  # occurred_at for events, as_of for signals and assessments
    entity_id: str  # ticket key, PR key or channel for events; the epic key otherwise
    epic_key: str | None = None  # signals and assessments only (events resolve theirs at query time)
    source: str | None = None
    actor: str | None = None
    url: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        data = asdict(self)
        data["time"] = self.time.isoformat()
        return data

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Doc":
        return cls(**{**data, "time": datetime.fromisoformat(data["time"])})

    def to_langchain(self) -> Any:
        from langchain_core.documents import Document

        return Document(page_content=self.text, id=self.id,
                        metadata={k: v for k, v in self.to_json().items() if k not in ("text", "id")})


def _end_of_day(moment: datetime) -> datetime:
    return datetime.combine(moment.astimezone(UTC).date(), time.max, tzinfo=UTC)


def _hash_id(prefix: str, *parts: object) -> str:
    return prefix + hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:12]


def event_docs(session: Session, project: str) -> list[Doc]:
    final = snapshot_mod.build(session, project, datetime.max.replace(tzinfo=UTC))
    days = sorted({_end_of_day(e.occurred_at) for e in final.events})
    docs: list[Doc] = []
    for day in days:
        state = snapshot_mod.build(session, project, day)
        for e in state.events:
            if e.id and _end_of_day(e.occurred_at) == day:
                docs.append(Doc(id=e.id, kind="event", text=assess_mod.describe(e, state), time=e.occurred_at,
                                entity_id=e.entity_id, source=e.source, actor=e.actor, url=e.url,
                                meta={"event_kind": e.kind}))
    return docs


def weekly_steps(session: Session, project: str) -> list:
    """Mondays from the first Monday on or after the first event to the last event, as backtests step."""
    rng = backtest_mod.event_range(session, project)
    if rng is None:
        return []
    start = rng[0]
    first = date.fromordinal(start.toordinal() + (7 - start.weekday()) % 7)
    return backtest_mod.step_dates(first, rng[1], 7)


def signal_text(signal: Any, title: str) -> str:
    return f"Signal {signal.type} (severity {signal.severity}) on {signal.epic_key} '{title}': {signal.detail}"


def signal_docs(session: Session, project: str) -> list[Doc]:
    docs: list[Doc] = []
    for day in weekly_steps(session, project):
        as_of = snapshot_mod.parse_as_of(day)
        state = snapshot_mod.build(session, project, as_of)
        for epic_key, sigs in signals_mod.detect(state).items():
            title = state.epics[epic_key].title if epic_key in state.epics else epic_key
            for s in sigs:
                docs.append(Doc(id=_hash_id("sig_", project, as_of.isoformat(), epic_key, s.type, s.detail),
                                kind="signal", text=signal_text(s, title), time=as_of, entity_id=epic_key,
                                epic_key=epic_key, source="atlas",
                                meta={"type": s.type, "severity": s.severity, "evidence": s.evidence}))
    return docs


def newest_runs(session: Session, project: str, model: str | None = None) -> list[Run]:
    """One run per as-of moment, the newest created, optionally only one model's runs."""
    query = select(Run).where(Run.project == project).order_by(Run.as_of, Run.created_at)
    if model:
        query = query.where(Run.model == model)
    by_as_of: dict[datetime, Run] = {}
    for run in session.scalars(query):
        by_as_of[run.as_of] = run
    return list(by_as_of.values())


def assessment_text(a: Assessment, title: str, as_of: datetime) -> str:
    risks = "; ".join(r.get("summary", "") for r in (a.detail or {}).get("key_risks", []) if r.get("summary"))
    text = f"ATLAS assessment of {a.epic_key} '{title}' as of {as_of:%Y-%m-%d}: {a.rating}"
    if a.confidence:
        text += f" (confidence {a.confidence:.2f})"
    text += f". {a.rationale}".rstrip()
    return text + (f" Key risks: {risks}." if risks else "")


def assessment_docs(session: Session, project: str, model: str | None = None) -> list[Doc]:
    docs: list[Doc] = []
    for run in newest_runs(session, project, model):
        state = snapshot_mod.build(session, project, run.as_of)
        for a in session.scalars(select(Assessment).where(Assessment.run_id == run.id)):
            if a.rating == "unknown" or (a.detail or {}).get("skipped"):
                continue
            title = state.epics[a.epic_key].title if a.epic_key in state.epics else a.epic_key
            docs.append(Doc(id=f"asm_{a.id}", kind="assessment", text=assessment_text(a, title, run.as_of),
                            time=run.as_of, entity_id=a.epic_key, epic_key=a.epic_key, source="atlas",
                            meta={"rating": a.rating, "run_id": run.id, "model": run.model,
                                  "evidence": [i for risk in (a.detail or {}).get("key_risks", [])
                                               for i in risk.get("evidence_ids", [])]}))
    return docs


def build(session: Session, project: str, runs_model: str | None = None) -> list[Doc]:
    docs = event_docs(session, project) + signal_docs(session, project) + assessment_docs(session, project, runs_model)
    return sorted(docs, key=lambda d: (d.time, d.id))
