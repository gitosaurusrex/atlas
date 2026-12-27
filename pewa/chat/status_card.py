"""Deterministic epic status card as of a moment (Ask ATLAS spec §8).

Built from the snapshot, the detector signals at that moment and the newest stored run at or before
it. Shown in the UI and given to the model, so questions like "Which epics are red?" are answered
from code-derived facts, cited as `[status]`.
"""

from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from pewa import signals as signals_mod
from pewa.models import Assessment, Run
from pewa.schemas import ProjectState
from pewa.snapshot import natural_key


@dataclass
class EpicRow:
    key: str
    title: str
    owner: str | None
    status: str
    due_date: str | None
    original_due_date: str | None
    rating: str | None
    confidence: float | None
    signals: list[str] = field(default_factory=list)

    @property
    def due(self) -> str:
        if self.due_date and self.original_due_date and self.original_due_date != self.due_date:
            return f"{self.due_date} (moved from {self.original_due_date})"
        return self.due_date or "not set"


@dataclass
class StatusCard:
    project: str
    as_of: datetime
    run_as_of: datetime | None
    run_model: str | None
    epics: list[EpicRow]

    def to_text(self) -> str:
        """Compact lines for the model's prompt."""
        head = f"Epic status as of {self.as_of:%Y-%m-%d}"
        head += f" (ratings from ATLAS's run of {self.run_as_of:%Y-%m-%d})" if self.run_as_of else " (no ratings yet)"
        lines = [head + ":"]
        for e in self.epics:
            rating = f"{e.rating}" + (f" ({e.confidence:.2f})" if e.confidence else "") if e.rating else "not rated"
            sig = ", ".join(e.signals) or "none"
            lines.append(f"- {e.key} '{e.title}': owner {e.owner or 'none'}, status {e.status}, due {e.due}, "
                         f"rating {rating}, signals {sig}")
        return "\n".join(lines)

    def to_markdown(self) -> str:
        rows = ["| Epic | Owner | Status | Due | Rating | Signals |", "|---|---|---|---|---|---|"]
        for e in self.epics:
            rating = e.rating or "–"
            rows.append(f"| {e.key} {e.title} | {e.owner or '–'} | {e.status} | {e.due} | {rating} | "
                        f"{', '.join(e.signals) or '–'} |")
        return "\n".join(rows)


def newest_run(session: Session, project: str, as_of: datetime, model: str | None = None) -> Run | None:
    query = select(Run).where(Run.project == project, Run.as_of <= as_of)
    if model:
        query = query.where(Run.model == model)
    return session.scalars(query.order_by(Run.as_of.desc(), Run.created_at.desc()).limit(1)).first()


def build(session: Session, state: ProjectState, runs_model: str | None = None) -> StatusCard:
    run = newest_run(session, state.project, state.as_of, runs_model)
    ratings = {a.epic_key: a for a in session.scalars(select(Assessment).where(Assessment.run_id == run.id))} \
        if run else {}
    sigs = signals_mod.detect(state)
    rows = []
    for key in sorted(state.epics, key=natural_key):
        epic = state.epics[key]
        a = ratings.get(key)
        rated = a is not None and a.rating != "unknown" and not (a.detail or {}).get("skipped")
        rows.append(EpicRow(
            key=key, title=epic.title, owner=epic.owner, status=epic.status, due_date=epic.due_date,
            original_due_date=epic.original_due_date,
            rating=a.rating if rated else ("done" if epic.status == "Done" else None),
            confidence=a.confidence if rated else None,
            signals=[f"{s.type} (severity {s.severity})" for s in sorted(sigs.get(key, []), key=lambda s: -s.severity)],
        ))
    return StatusCard(state.project, state.as_of, run.as_of if run else None, run.model if run else None, rows)
