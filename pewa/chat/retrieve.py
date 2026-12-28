"""As-of hybrid retrieval (Ask ATLAS spec §7.2).

1. Time filter first: only documents known at or before the chosen moment are candidates.
2. Score every candidate exactly: dense cosine over the precomputed embeddings, and BM25 over the
   candidates' text.
3. Merge the two rankings with reciprocal rank fusion (k = 60), keep the top 12 with at most 4 from
   one entity.

Event documents are returned with their epic and text resolved from the snapshot as of the chosen
moment, so nothing about them reflects later knowledge.
"""

import re
from dataclasses import dataclass, replace

import numpy as np

from pewa import assess as assess_mod
from pewa.chat.documents import Doc
from pewa.chat.index import ChatIndex, Embedder
from pewa.schemas import ProjectState

RRF_K = 60
PER_ENTITY = 4
_TOKEN = re.compile(r"[a-z0-9]+(?:[-_.][a-z0-9]+)*")
_STOP = frozenset(["a", "an", "and", "are", "as", "at", "be", "by", "did", "do", "does", "for", "from", "has", "have", "how", "in", "is", "it", "of", "on", "or", "the", "to", "was", "were", "what", "when", "where", "which", "who", "why", "will", "with"])


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOP]


def rrf(rankings: list[list[str]], k: int = RRF_K) -> list[tuple[str, float]]:
    """Reciprocal rank fusion: score(d) = sum over rankings of 1 / (k + rank), ranks from 1."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def match_epic(state: ProjectState, text: str) -> str | None:
    """An epic named in the text by key (ATL-2) or title (Search revamp), as of the snapshot."""
    lowered = text.lower()
    for key in sorted(state.epics, key=len, reverse=True):
        if re.search(rf"(?<![A-Za-z0-9-]){re.escape(key.lower())}(?![0-9])", lowered):
            return key
    hits = [k for k, e in state.epics.items() if e.title and e.title.lower() in lowered]
    return max(hits, key=lambda k: len(state.epics[k].title)) if hits else None


# Words a TPM asks with, and the words the evidence uses for the same thing. Added to the query in
# code (no model call) so "waiting on" finds "blocked on review" and "at risk" finds "behind".
EXPANSIONS: dict[tuple[str, ...], str] = {
    ("waiting", "wait", "blocked", "blocking", "depend", "depends", "dependency"):
        "waiting blocked blocker review requested depends vendor team",
    ("risk", "risky", "late", "slip", "slipping", "behind", "delay", "delayed", "trouble"):
        "blocked behind slow delay moved due date scope added overload waiting capacity",
    ("changed", "change", "new", "happened", "update", "updates"):
        "changed added moved resolved merged approved unblocked",
    ("owns", "owner", "own", "lead", "responsible"): "owner owns assignee created epic",
}
RECENT = re.compile(r"(?i)\b(this week|past week|last week|last 7 days|today|yesterday|recently|lately)\b")
RECENT_DAYS = 7


def expand(query: str) -> str:
    words = set(tokenize(query))
    extra = [more for keys, more in EXPANSIONS.items() if words & set(keys)]
    return " ".join([query, *extra])


def strip_epic(query: str, state: ProjectState, epic: str) -> str:
    """The query without the epic's key and title. Once results are filtered to that epic, every
    candidate shares those words, so they only pull up documents that repeat the title."""
    out = re.sub(rf"(?i)(?<![A-Za-z0-9-]){re.escape(epic)}(?![0-9])", " ", query)
    title = state.epics[epic].title if epic in state.epics else ""
    if title:
        out = re.sub(re.escape(title), " ", out, flags=re.IGNORECASE)
    out = " ".join(out.split())
    return out if tokenize(out) else query


@dataclass
class Retrieved:
    docs: list[Doc]
    epic: str | None
    candidates: int
    lexical_hit: bool  # whether any candidate shares a word with the query (used by the dry-run responder)


def resolve(doc: Doc, state: ProjectState, events: dict) -> Doc:
    """An event document as of the snapshot: its epic link and its text from the state at that moment."""
    if doc.kind != "event":
        return doc
    event = events.get(doc.id)
    if event is None:  # not in the snapshot: cannot happen for a time-filtered doc, but never leak it
        return doc
    return replace(doc, epic_key=event.epic_key, text=assess_mod.describe(event, state))


def retrieve(index: ChatIndex, state: ProjectState, query: str, embedder: Embedder, *, epic: str | None = None,
             top_k: int = 12, per_entity: int = PER_ENTITY) -> Retrieved:
    from rank_bm25 import BM25Okapi

    as_of = state.as_of.timestamp()
    events = {e.id: e for e in state.events if e.id}
    epic = epic or match_epic(state, query)
    since = as_of - RECENT_DAYS * 86400 if RECENT.search(query) else float("-inf")
    rows = [i for i in np.flatnonzero((index.times <= as_of) & (index.times > since))
            if index.docs[i].kind != "event" or index.docs[i].id in events]
    docs = [resolve(index.docs[i], state, events) for i in rows]
    if epic:
        keep = [j for j, d in enumerate(docs) if d.epic_key == epic]
        rows, docs = [rows[j] for j in keep], [docs[j] for j in keep]
    if not docs:
        return Retrieved([], epic, 0, False)
    if epic:
        query = strip_epic(query, state, epic)
    query = expand(query)

    dense = index.vectors[rows] @ np.asarray(embedder.embed_query(query), dtype=np.float32)
    dense_rank = [docs[j].id for j in np.argsort(-dense, kind="stable")]
    q_tokens = tokenize(query)
    bm25_scores = BM25Okapi([tokenize(d.text) or ["_"] for d in docs]).get_scores(q_tokens) if q_tokens \
        else np.zeros(len(docs))
    lexical = [j for j in np.argsort(-bm25_scores, kind="stable") if bm25_scores[j] > 0]
    bm25_rank = [docs[j].id for j in lexical]

    by_id = {d.id: d for d in docs}
    chosen: list[Doc] = []
    per: dict[str, int] = {}
    for doc_id, _ in rrf([dense_rank, bm25_rank]):
        doc = by_id[doc_id]
        if per.get(doc.entity_id, 0) >= per_entity:
            continue
        per[doc.entity_id] = per.get(doc.entity_id, 0) + 1
        chosen.append(doc)
        if len(chosen) >= top_k:
            break
    return Retrieved(chosen, epic, len(docs), bool(lexical))
