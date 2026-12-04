"""Ask ATLAS §10.2/§10.4/§15: the local backend, with a fake llama.cpp model (no download, no llama-cpp-python)."""

import json
import re

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from pewa import assess, signals, snapshot
from pewa.cli import app
from pewa.config import get_settings
from pewa.llm import LLM, LLMError, timing_summary
from pewa.local_llm import LocalModel, Timing
from pewa.models import LLMCall

WEEK6 = "2026-02-13"


class FakeLlama:
    """Stands in for llama_cpp.Llama: streams queued replies and records each request."""

    def __init__(self, *replies: str, fail: Exception | None = None):
        self.replies = list(replies)
        self.requests: list[dict] = []
        self.fail = fail
        self.n_tokens = 0

    def create_chat_completion(self, **request):
        self.requests.append(request)
        if self.fail:
            raise self.fail
        text = self.replies.pop(0)
        prompt_words = sum(len(m["content"].split()) for m in request["messages"])
        self.n_tokens = prompt_words + len(self.tokenize(text.encode()))
        for i in range(0, len(text), 8):
            yield {"choices": [{"delta": {"content": text[i:i + 8]}}]}

    def tokenize(self, data: bytes, add_bos: bool = False, special: bool = False) -> list[int]:
        return list(range(len(data.split())))


def local_llm(fake: FakeLlama, session: Session | None = None) -> LLM:
    return LLM(backend="local", session=session, local_model=LocalModel(get_settings(), llama=fake))


def reply(rating="red", ids=("evt_x",)) -> str:
    risks = [{"summary": "PR stuck in review", "evidence_ids": list(ids)}] if ids else []
    return json.dumps({"rating": rating, "confidence": 0.8, "rationale": "Because.", "predicted_slip_days": None,
                       "key_risks": risks, "suggested_actions": ["Escalate"]})


@pytest.fixture
def week6(atlas: Session):
    state = snapshot.build(atlas, "atlas", snapshot.parse_as_of(WEEK6))
    return state, signals.detect(state)


def test_backend_defaults_to_anthropic_and_dry_run_wins(monkeypatch):
    assert LLM().backend == "anthropic"
    assert LLM(dry_run=True, backend="local").backend == "dry-run"
    monkeypatch.setenv("PEWA_LLM", "local")
    get_settings.cache_clear()
    try:
        assert LLM().backend == "local"
    finally:
        get_settings.cache_clear()
    with pytest.raises(ValueError, match="unknown backend"):
        LLM(backend="gpt")


def test_schema_constrained_output_is_parsed_and_validated(week6, atlas):
    state, found = week6
    epic = state.epics["ATL-1"]
    packet = assess.build_packet(state, epic, found["ATL-1"], get_settings().pewa_local_max_evidence)
    cited = sorted(packet.evidence_ids)[0]
    fake = FakeLlama(reply(ids=(cited,)))
    llm = local_llm(fake, atlas)
    result = assess.assess_epic(llm, state, epic, found["ATL-1"])

    request = fake.requests[0]
    assert request["response_format"] == {"type": "json_object", "schema": assess.OUTPUT_SCHEMA}
    assert request["temperature"] == 0.0 and request["max_tokens"] <= 1024
    assert request["messages"][0]["content"] == (assess.PROMPTS / "local_assess_system.md").read_text()
    assert result.rating in ("red", "green")  # green only if the thin-history guard stepped in
    assert result.attempts == 1 and [e.id for e in result.evidence] == [cited]
    assert len(llm.timings) == 1 and llm.timings[0]["output_tokens"] > 0
    call = atlas.scalars(select(LLMCall).order_by(LLMCall.id.desc())).first()
    assert call.model.startswith("local:") and call.cost_usd == 0 and not call.dry_run


def test_evidence_cap_applies_to_local_prompts_only(week6):
    state, found = week6
    epic = state.epics["ATL-1"]
    fake = FakeLlama(reply(rating="green", ids=()))
    assess.assess_epic(local_llm(fake), state, epic, found["ATL-1"])
    local_ids = set(re.findall(r"evt_[0-9a-f]+", fake.requests[0]["messages"][1]["content"]))
    full = assess.build_packet(state, epic, found["ATL-1"])
    assert len(full.evidence) > 20, "fixture should have more than the local cap"
    capped = assess.build_packet(state, epic, found["ATL-1"], 20)
    assert len(capped.evidence) == 20
    assert capped.evidence_ids <= local_ids
    _, claude_user = assess.render_prompt(full)
    assert full.evidence_ids <= set(re.findall(r"evt_[0-9a-f]+", claude_user))


def test_invalid_output_retries_with_the_error_then_stores_unknown(week6):
    state, found = week6
    fake = FakeLlama("not json", reply(ids=("evt_made_up",)))
    result = assess.assess_epic(local_llm(fake), state, state.epics["ATL-1"], found["ATL-1"])
    assert result.rating == "unknown" and result.attempts == 2
    retry = fake.requests[1]["messages"]
    assert retry[-2] == {"role": "assistant", "content": "not json"}
    assert "That response was invalid" in retry[-1]["content"]


def test_model_failure_becomes_unknown_not_a_crash(week6):
    state, found = week6
    fake = FakeLlama(fail=ValueError("Requested tokens exceed context window"))
    result = assess.assess_epic(local_llm(fake), state, state.epics["ATL-1"], found["ATL-1"])
    assert result.rating == "unknown" and "context window" in result.error


def test_missing_model_config_is_an_error():
    with pytest.raises(LLMError, match="PEWA_LOCAL_MODEL_REPO"):
        LLM(backend="local").complete("assess", "s", [{"role": "user", "content": "u"}])
    result = CliRunner().invoke(app, ["assess", "--llm", "local"])
    assert result.exit_code == 1 and "PEWA_LOCAL_MODEL_REPO" in result.output


def test_scenario_backtest_never_calls_claude():
    result = CliRunner().invoke(app, ["scenarios", "backtest", "--llm", "anthropic"])
    assert result.exit_code == 1 and "never calls Claude" in result.output


def test_timing_math():
    t = Timing(prompt_tokens=900, output_tokens=120, ttft_ms=6000, total_ms=18000)
    assert t.tokens_per_s == 10.0
    line = timing_summary([t.as_dict(), Timing(1100, 80, 8000, 16000).as_dict()])
    assert "2 local calls" in line and "prompt 1000 tokens" in line and "first token 7.0 s" in line


def test_free_text_uses_temperature_0_2():
    fake = FakeLlama("Hello there")
    text = local_llm(fake).complete("chat", "system", [{"role": "user", "content": "hi"}])
    assert text == "Hello there"
    assert fake.requests[0]["temperature"] == 0.2 and "response_format" not in fake.requests[0]
