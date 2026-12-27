"""Ask ATLAS chat (spec §7–§10, §15): documents, as-of retrieval, status card, citation checks, pipeline.

Runs only with the optional `chat` group installed. A hashing embedder stands in for
sentence-transformers and the dry-run responder for the model, so nothing is downloaded.
"""

import hashlib
from datetime import timedelta

import pytest

pytest.importorskip("langgraph")
pytest.importorskip("rank_bm25")
np = pytest.importorskip("numpy")

from conftest import ev, ingest_events, utc
from test_snapshot_leakage import AS_OF, P, history

from pewa import snapshot
from pewa.chat import citations, documents, status_card
from pewa.chat import index as index_mod
from pewa.chat.data import assess_weekly
from pewa.chat.graph import FALLBACK_LEAD, NO_DATA, ChatPipeline
from pewa.chat.retrieve import match_epic, retrieve, rrf, tokenize
from pewa.llm import LLM


class HashEmbedder:
    """Bag of words hashed into 64 dimensions: deterministic, and similar texts get similar vectors."""

    name = "test-hash"

    def _vec(self, text: str) -> list[float]:
        v = np.zeros(64)
        for tok in tokenize(text):
            v[int(hashlib.md5(tok.encode()).hexdigest(), 16) % 64] += 1
        return list(v / (np.linalg.norm(v) or 1))

    def embed_documents(self, texts):
        return [self._vec(t) for t in texts]

    def embed_query(self, text):
        return self._vec(text)


def build_project(session, events=None, runs=True):
    ingest_events(session, P, events or history())
    if runs:
        assess_weekly(session, P, LLM(backend="dry-run", session=session))
    return index_mod.build(P, documents.build(session, P), HashEmbedder())


@pytest.fixture
def chat(session):
    return session, build_project(session)


# ----- documents and index -------------------------------------------------------------------


def test_documents_cover_events_signals_and_runs(chat):
    session, index = chat
    kinds = {d.kind for d in index.docs}
    assert {"event", "assessment"} <= kinds
    events = [d for d in index.docs if d.kind == "event"]
    assert len(events) == len(history())
    assert all(d.id.startswith("evt_") and d.epic_key is None for d in events)  # epic resolved at query time


def test_indexed_event_text_uses_only_what_was_known_that_day(session):
    renamed = history() + [ev("jira", "title_changed", "ATL-2", utc(2026, 1, 20, 9), "dee",
                              **{"from": "Charge", "to": "Charge v2"})]
    index = build_project(session, renamed, runs=False)
    early = [d for d in index.docs if d.kind == "event" and d.entity_id == "ATL-2" and d.time < utc(2026, 1, 20)]
    assert early and all("Charge v2" not in d.text for d in early)


def test_index_round_trips_through_disk(chat, tmp_path):
    _, index = chat
    index_mod.save(index, tmp_path)
    loaded = index_mod.load(P, tmp_path)
    assert [d.id for d in loaded.docs] == [d.id for d in index.docs]
    assert np.allclose(loaded.vectors, index.vectors)
    assert loaded.docs[0].time == index.docs[0].time


def test_missing_index_says_how_to_build_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="pewa chat-index"):
        index_mod.load("nope", tmp_path)


def test_signal_documents_on_atlas(atlas_engine):
    from pewa.db import session_scope

    with session_scope(atlas_engine) as session:
        sigs = documents.signal_docs(session, "atlas")
    assert sigs and all(d.id.startswith("sig_") and d.epic_key for d in sigs)
    assert all(d.time.weekday() == 0 for d in sigs)  # weekly Monday steps


# ----- retrieval -------------------------------------------------------------------------------


def test_rrf_on_a_hand_built_case():
    fused = rrf([["a", "b", "c"], ["c", "a"]], k=60)
    assert [d for d, _ in fused] == ["a", "c", "b"]
    assert fused[0][1] == pytest.approx(1 / 61 + 1 / 62)


def test_retrieval_never_returns_anything_after_the_date(chat):
    session, index = chat
    state = snapshot.build(session, P, AS_OF)
    got = retrieve(index, state, "blocked on infra ci failed review merged due date", HashEmbedder(), top_k=50)
    assert got.docs
    assert all(d.time <= AS_OF for d in got.docs)
    assert "blocked on infra" not in " ".join(d.text for d in got.docs)


def test_epic_links_are_resolved_as_of_the_date(chat):
    """ATL-4 moves from ATL-1 to ATL-9 on Jan 8: as of Jan 5 its activity still belongs to ATL-1."""
    session, index = chat
    early = retrieve(index, snapshot.build(session, P, AS_OF), "Movable", HashEmbedder(), top_k=50)
    movable = [d for d in early.docs if d.entity_id == "ATL-4"]
    assert movable and all(d.epic_key == "ATL-1" for d in movable)
    late = retrieve(index, snapshot.build(session, P, utc(2026, 1, 12)), "Movable", HashEmbedder(), epic="ATL-9",
                    top_k=50)
    assert any(d.entity_id == "ATL-4" for d in late.docs)
    early_search = retrieve(index, snapshot.build(session, P, AS_OF), "Movable", HashEmbedder(), epic="ATL-9")
    assert not any(d.entity_id == "ATL-4" for d in early_search.docs)


def test_epic_filter_and_per_entity_cap(chat):
    session, index = chat
    state = snapshot.build(session, P, utc(2026, 1, 12))
    got = retrieve(index, state, "charge endpoint", HashEmbedder(), epic="ATL-1", top_k=50, per_entity=2)
    assert got.docs and all(d.epic_key == "ATL-1" for d in got.docs)
    counts: dict[str, int] = {}
    for d in got.docs:
        counts[d.entity_id] = counts.get(d.entity_id, 0) + 1
    assert max(counts.values()) <= 2


def test_epic_named_in_the_question_by_key_or_title(chat):
    session, _ = chat
    state = snapshot.build(session, P, AS_OF)
    assert match_epic(state, "why is atl-1 late?") == "ATL-1"
    assert match_epic(state, "What's up with Search?") == "ATL-9"
    assert match_epic(state, "ATL-10 is not an epic") is None


# ----- status card -----------------------------------------------------------------------------


def test_status_card_shows_only_what_was_known(chat):
    session, _ = chat
    when = utc(2026, 1, 6, 12)  # after the first weekly run (Monday Jan 5, end of day)
    card = status_card.build(session, snapshot.build(session, P, when))
    payments = next(e for e in card.epics if e.key == "ATL-1")
    assert payments.due_date == "2026-02-01" and payments.due == "2026-02-01"  # moved on Jan 8
    assert card.run_as_of is not None and card.run_as_of <= when and payments.rating
    later = status_card.build(session, snapshot.build(session, P, utc(2026, 1, 12)))
    assert next(e for e in later.epics if e.key == "ATL-1").due == "2026-02-15 (moved from 2026-02-01)"
    assert "[status]" in "cite as [status]" and "ATL-1" in card.to_text()


def test_status_card_without_runs(session):
    ingest_events(session, P, history())
    card = status_card.build(session, snapshot.build(session, P, AS_OF))
    assert card.run_as_of is None and all(e.rating is None for e in card.epics)


# ----- citation checks -------------------------------------------------------------------------

T = {"evt_aaaaaaaaaaaa": utc(2026, 1, 3), "evt_bbbbbbbbbbbb": utc(2026, 1, 4)}


def test_valid_answer_with_status_citation():
    c = citations.check("Payments is red [status]. Review is stuck [evt_aaaaaaaaaaaa].", T, AS_OF)
    assert c.ok and c.decline is None and c.cited == ["status", "evt_aaaaaaaaaaaa"]


def test_unknown_ids_are_dropped_and_recorded():
    c = citations.check("Stuck [evt_aaaaaaaaaaaa][evt_ffffffffffff].", T, AS_OF)
    assert c.ok and c.invalid == ["evt_ffffffffffff"] and "evt_ffffffffffff" not in c.text


def test_answer_with_only_unknown_ids_fails():
    c = citations.check("Stuck [evt_ffffffffffff].", T, AS_OF)
    assert not c.ok and "no valid citation" in c.errors


def test_no_citations_fails():
    assert not citations.check("Payments is late.", T, AS_OF).ok


def test_paragraph_without_citation_fails():
    c = citations.check("Stuck [evt_aaaaaaaaaaaa].\n\nAlso the team is tired.", T, AS_OF)
    assert not c.ok and "a paragraph has no valid citation" in c.errors


def test_citation_after_the_date_fails():
    late = {**T, "evt_cccccccccccc": AS_OF + timedelta(days=1)}
    c = citations.check("Merged [evt_cccccccccccc].", late, AS_OF)
    assert not c.ok and c.invalid == ["evt_cccccccccccc"]


def test_declines():
    assert citations.check("ATLAS doesn't have that in its data.", T, AS_OF).decline == "none"
    c = citations.check("As of 2026-01-05, ATLAS doesn't know that yet.", T, AS_OF)
    assert c.ok and c.decline == "later"
    assert citations.check("ATLAS doesn\u2019t have that.", T, AS_OF).ok  # curly apostrophe


def test_decline_with_citations_fails():
    c = citations.check("ATLAS doesn't have that [evt_aaaaaaaaaaaa].", T, AS_OF)
    assert not c.ok and "a decline must not cite evidence" in c.errors


def test_only_the_decline_sentence_is_kept():
    c = citations.check("As of 2026-01-05, ATLAS does not know that yet. It is still open [status].", T, AS_OF)
    assert c.ok and c.decline == "later" and c.text == "As of 2026-01-05, ATLAS does not know that yet."


def test_a_reworded_later_decline_keeps_only_its_first_sentence():
    c = citations.check("As of 2026-01-05, ATLAS doesn't know when Payments shipped. It is open [status]", T, AS_OF)
    assert c.ok and c.decline == "later" and c.text == "As of 2026-01-05, ATLAS doesn't know when Payments shipped."


def test_a_line_of_citations_joins_the_paragraph_before_it():
    c = citations.check("Payments is red.\n\n[status]", T, AS_OF)
    assert c.ok and c.text == "Payments is red. [status]"
    assert not citations.check("Payments is red.\n\nIt is late.\n\n[status]", T, AS_OF).ok


def test_over_length_fails():
    c = citations.check(" ".join(["word"] * 201) + " [status]", T, AS_OF)
    assert not c.ok and any("over 200 words" in e for e in c.errors)


def test_bare_ids_count_as_citations():
    c = citations.check("See evt_ffffffffffff for details [status].", T, AS_OF)
    assert not c.ok and "evt_ffffffffffff" in c.invalid


def test_reasoning_block_is_stripped():
    c = citations.check("<think>hmm</think>\nStuck [evt_aaaaaaaaaaaa].", T, AS_OF)
    assert c.ok and c.text == "Stuck [evt_aaaaaaaaaaaa]."


# ----- pipeline (dry-run responder) ------------------------------------------------------------


def test_pipeline_answers_with_a_cited_event(chat):
    session, index = chat
    r = ChatPipeline(session, index, HashEmbedder()).ask("Who was asked to review the charge endpoint?", AS_OF)
    assert r.outcome == "answer"
    assert r.cited and r.cited[0] in {d.id for d in r.docs}
    assert all(d.time <= AS_OF for d in r.docs)


def test_pipeline_declines_when_nothing_matches(chat):
    session, index = chat
    r = ChatPipeline(session, index, HashEmbedder()).ask("Quarterly budget?", AS_OF)
    assert r.outcome == "decline" and r.answer == NO_DATA


class Scripted:
    """A stand-in chat model that replies with fixed texts in order."""

    def __init__(self, *replies):
        self.replies, self.timings = list(replies), []

    def invoke(self, messages):
        self.last = messages

        class Reply:
            content = self.replies.pop(0)
        return Reply()


def test_pipeline_falls_back_on_invalid_output(chat):
    session, index = chat
    r = ChatPipeline(session, index, HashEmbedder(), Scripted("It's fine, trust me.")).ask("How is ATL-1?", AS_OF)
    assert r.outcome == "fallback" and r.answer.startswith(FALLBACK_LEAD)
    assert "trust me" not in r.answer and r.errors


def test_pipeline_retries_once_when_configured(chat, monkeypatch):
    session, index = chat
    from pewa.config import get_settings

    cfg = get_settings().model_copy(update={"pewa_chat_retry_on_invalid": True})
    model = Scripted("No citations here.", "Payments is on the board [status].")
    r = ChatPipeline(session, index, HashEmbedder(), model, cfg=cfg).ask("How is ATL-1?", AS_OF)
    assert r.outcome == "answer" and r.attempts == 2
    assert "broke these rules" in model.last[-1].content


def test_follow_up_adds_the_previous_question_to_the_query(chat):
    session, index = chat
    model = Scripted("Payments is on the board [status].")
    r = ChatPipeline(session, index, HashEmbedder(), model).ask(
        "Who owns it?", AS_OF, history=[("Why is Payments late?", "…")])
    assert r.query == "Why is Payments late? Who owns it?"
    assert "Previous question: Why is Payments late?" in model.last[1].content


def test_prompt_carries_the_date_card_and_labelled_evidence(chat):
    session, index = chat
    model = Scripted("ATLAS doesn't have that in its data.")
    r = ChatPipeline(session, index, HashEmbedder(), model).ask("What's the budget?", AS_OF)
    prompt = model.last[1].content
    assert r.outcome == "decline"
    assert "Date: 2026-01-05" in prompt and "Status card" in prompt
    assert all(f"[{d.id}]" in prompt for d in r.docs)
    assert "blocked on infra" not in prompt and "2026-02-15" not in prompt  # nothing from after the date
