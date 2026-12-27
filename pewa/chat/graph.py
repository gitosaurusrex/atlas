"""The chat pipeline as a LangGraph graph (Ask ATLAS spec §9).

    condense -> status -> retrieve -> generate -> validate -> (done | fallback)

Code supplies the facts (status card, retrieval), the model writes the answer, and code checks it.
An answer that fails validation never reaches the user: the fallback lists the most relevant events
instead. With `PEWA_CHAT_RETRY_ON_INVALID`, validate sends one failed answer back to generate with
the errors first (off by default; evaluations record the setting).
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from pewa import snapshot as snapshot_mod
from pewa.chat import citations
from pewa.chat import status_card as card_mod
from pewa.chat.documents import Doc
from pewa.chat.index import ChatIndex, Embedder
from pewa.chat.retrieve import retrieve
from pewa.config import Settings, get_settings

PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "chat_system.md").read_text()
FALLBACK_LEAD = "I couldn't write an answer I can fully support. These events look most relevant:"
NO_DATA = "ATLAS doesn't have that in its data."


class ChatState(TypedDict, total=False):
    question: str
    history: list[tuple[str, str]]  # earlier (question, answer) turns, oldest first
    epic: str | None
    query: str
    card: Any
    docs: list[Doc]
    lexical_hit: bool
    raw: str
    attempts: int
    checked: Any
    answer: str
    outcome: str  # answer | decline | fallback
    timings: list[dict[str, Any]]


@dataclass
class ChatResult:
    question: str
    answer: str
    outcome: str
    as_of: datetime
    docs: list[Doc]
    card: Any
    query: str
    raw: str
    cited: list[str] = field(default_factory=list)
    invalid: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    attempts: int = 0
    timings: list[dict[str, Any]] = field(default_factory=list)
    total_ms: int = 0


def evidence_block(docs: list[Doc]) -> str:
    lines = []
    for d in docs:
        where = d.source or d.kind
        lines.append(f"[{d.id}] {d.time:%Y-%m-%d} {where}: {d.text}")
    return "\n".join(lines) or "(no evidence found)"


def user_prompt(state: ChatState, as_of: datetime) -> str:
    parts = [f"Date: {as_of:%Y-%m-%d}", "", "Status card (cite as [status]):", state["card"].to_text(), "",
             "Evidence:", evidence_block(state.get("docs", [])), ""]
    if state.get("history"):
        parts += [f"Previous question: {state['history'][-1][0]}", ""]
    parts.append(f"Question: {state['question']}")
    return "\n".join(parts)


def dry_run_answer(state: ChatState) -> str:
    """The offline responder: the top retrieved event, cited, or a decline when nothing matches."""
    events = [d for d in state.get("docs", []) if d.kind == "event"]
    if not events or not state.get("lexical_hit"):
        return NO_DATA
    top = events[0]
    return f"{top.text} [{top.id}]"


class ChatPipeline:
    def __init__(self, session: Session, index: ChatIndex, embedder: Embedder, model: BaseChatModel | None = None,
                 cfg: Settings | None = None, runs_model: str | None = None):
        self.session, self.index, self.embedder, self.model = session, index, embedder, model
        self.cfg = cfg or get_settings()
        self.runs_model = runs_model
        self.graph = self._build()

    @property
    def label(self) -> str:
        return "dry-run" if self.model is None else f"local:{self.cfg.pewa_local_model_file}"

    # nodes ------------------------------------------------------------------------------------

    def _condense(self, state: ChatState) -> ChatState:
        history = state.get("history") or []
        query = state["question"] if not history else f"{history[-1][0]} {state['question']}"
        return {"query": query, "attempts": 0, "timings": []}

    def _status(self, state: ChatState) -> ChatState:
        return {"card": card_mod.build(self.session, self.state, self.runs_model)}

    def _retrieve(self, state: ChatState) -> ChatState:
        got = retrieve(self.index, self.state, state["query"], self.embedder, epic=state.get("epic"),
                       top_k=self.cfg.pewa_chat_top_k)
        return {"docs": got.docs, "epic": got.epic, "lexical_hit": got.lexical_hit}

    def _generate(self, state: ChatState) -> ChatState:
        attempts = state.get("attempts", 0) + 1
        if self.model is None:
            return {"raw": dry_run_answer(state), "attempts": attempts}
        messages = [SystemMessage(PROMPT), HumanMessage(user_prompt(state, self.state.as_of))]
        if attempts > 1 and state.get("checked"):
            messages += [AIMessage(state["raw"]),
                         HumanMessage("That answer broke these rules: " + "; ".join(state["checked"].errors)
                                      + ". Write it again following every rule.")]
        before = len(getattr(self.model, "timings", []))
        raw = str(self.model.invoke(messages).content)
        timings = state.get("timings", []) + list(getattr(self.model, "timings", [])[before:])
        return {"raw": raw, "attempts": attempts, "timings": timings}

    def _validate(self, state: ChatState) -> ChatState:
        retrieved = {d.id: d.time for d in state.get("docs", [])}
        checked = citations.check(state["raw"], retrieved, self.state.as_of, self.cfg.pewa_chat_max_words)
        if checked.ok:
            return {"checked": checked, "answer": checked.text, "outcome": "decline" if checked.decline else "answer"}
        return {"checked": checked}

    def _fallback(self, state: ChatState) -> ChatState:
        events = [d for d in state.get("docs", []) if d.kind == "event"][:3]
        if not events:
            return {"answer": NO_DATA, "outcome": "fallback"}
        lines = [FALLBACK_LEAD, ""] + [f"- {d.time:%Y-%m-%d}: {d.text} [{d.id}]" for d in events]
        return {"answer": "\n".join(lines), "outcome": "fallback"}

    def _after_validate(self, state: ChatState) -> str:
        if state.get("outcome"):
            return "done"
        if self.cfg.pewa_chat_retry_on_invalid and state.get("attempts", 0) < 2 and self.model is not None:
            return "retry"
        return "fallback"

    def _build(self) -> Any:
        g = StateGraph(ChatState)
        for name, fn in [("condense", self._condense), ("status", self._status), ("retrieve", self._retrieve),
                         ("generate", self._generate), ("validate", self._validate), ("fallback", self._fallback)]:
            g.add_node(name, fn)
        g.add_edge(START, "condense")
        g.add_edge("condense", "status")
        g.add_edge("status", "retrieve")
        g.add_edge("retrieve", "generate")
        g.add_edge("generate", "validate")
        g.add_conditional_edges("validate", self._after_validate, {"done": END, "retry": "generate",
                                                                    "fallback": "fallback"})
        g.add_edge("fallback", END)
        return g.compile()

    # entry point ------------------------------------------------------------------------------

    def ask(self, question: str, as_of: datetime, history: list[tuple[str, str]] | None = None,
            epic: str | None = None) -> ChatResult:
        started = time.monotonic()
        self.state = snapshot_mod.build(self.session, self.index.project, as_of)
        out: ChatState = self.graph.invoke({"question": question, "history": history or [], "epic": epic})
        checked = out.get("checked")
        return ChatResult(
            question=question, answer=out["answer"], outcome=out["outcome"], as_of=self.state.as_of,
            docs=out.get("docs", []), card=out["card"], query=out["query"], raw=out.get("raw", ""),
            cited=checked.cited if checked else [], invalid=checked.invalid if checked else [],
            errors=checked.errors if checked else [], attempts=out.get("attempts", 0),
            timings=out.get("timings", []), total_ms=int((time.monotonic() - started) * 1000),
        )
