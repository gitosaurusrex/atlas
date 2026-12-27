"""Prepare a chat database for a fixture project: ingest it, then store weekly assessment runs.

The runs give the status card its ratings and the chat its assessment documents. Phase 3 stores
runs from the offline responder (`dry-run`), which is instant and deterministic; the Space will use
runs made by the fine-tuned model (spec §13). See DECISIONS #94.
"""

from pathlib import Path

from sqlalchemy.orm import Session

from pewa import backtest as backtest_mod
from pewa.chat.documents import weekly_steps
from pewa.db import make_engine, session_scope
from pewa.llm import LLM
from pewa.scenarios.evaluate import ingest_fixture


def assess_weekly(session: Session, project: str, llm: LLM, label: str = "chat runs") -> int:
    steps = weekly_steps(session, project)
    if steps:
        backtest_mod.run(session, project, steps[0], steps[-1], 7, llm, label=label)
    return len(steps)


def prepare(project: str, db_path: Path, base: Path | None = None) -> Path:
    """A fresh SQLite file with the project's fixtures and weekly offline-responder runs."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.unlink(missing_ok=True)
    engine = make_engine(db_path)
    with session_scope(engine) as session:
        ingest_fixture(session, project, base)
        assess_weekly(session, project, LLM(backend="dry-run", session=session))
    return db_path
