"""Chat models for the pipeline: the local GGUF model as a LangChain chat model, and the dry-run responder.

`LocalChatModel` is a thin `BaseChatModel` over `pewa.local_llm.LocalModel` rather than
langchain-community's `ChatLlamaCpp`, so assessments and chat share one loaded model in a process
(loading takes seconds and a second copy would double the memory). See DECISIONS #93.
"""

import time
from collections.abc import Iterator
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from pydantic import ConfigDict, Field

from pewa.local_llm import LocalModel, Timing

CHAT_TEMPERATURE = 0.2
CHAT_MAX_TOKENS = 400

_ROLES = {"system": "system", "human": "user", "ai": "assistant"}


def to_llama(messages: list[BaseMessage]) -> tuple[str, list[dict[str, str]]]:
    system = "\n\n".join(str(m.content) for m in messages if m.type == "system")
    rest = [{"role": _ROLES[m.type], "content": str(m.content)} for m in messages if m.type != "system"]
    return system, rest


class LocalChatModel(BaseChatModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    local: LocalModel
    temperature: float = CHAT_TEMPERATURE
    max_tokens: int = CHAT_MAX_TOKENS
    timings: list[dict[str, Any]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "pewa-llama-cpp"

    def _stream(self, messages: list[BaseMessage], stop: list[str] | None = None,
                run_manager: CallbackManagerForLLMRun | None = None, **kwargs: Any) -> Iterator[ChatGenerationChunk]:
        system, rest = to_llama(messages)
        self.local.llama  # load before the clock starts
        started = time.monotonic()
        first: float | None = None
        parts: list[str] = []
        for delta in self.local.stream(system, rest, max_tokens=self.max_tokens, temperature=self.temperature):
            first = first or time.monotonic()
            parts.append(delta)
            chunk = ChatGenerationChunk(message=AIMessageChunk(content=delta))
            if run_manager:
                run_manager.on_llm_new_token(delta, chunk=chunk)
            yield chunk
        text = "".join(parts)
        timing: Timing = self.local.timed(parts, started, first, time.monotonic(), text)
        self.timings.append(timing.as_dict())

    def _generate(self, messages: list[BaseMessage], stop: list[str] | None = None,
                  run_manager: CallbackManagerForLLMRun | None = None, **kwargs: Any) -> ChatResult:
        text = "".join(str(c.message.content) for c in self._stream(messages, stop, run_manager, **kwargs))
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=text))])
