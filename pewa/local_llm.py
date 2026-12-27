"""Local GGUF model through llama.cpp (Ask ATLAS, `PEWA_LLM=local`).

`llama-cpp-python` and `huggingface-hub` are optional: install the `local` group
(`uv sync --group local`). Nothing here is imported unless the local backend is used, so the
core install and the Claude path are unchanged.

The model file is downloaded from the Hugging Face Hub on first use and cached by
`huggingface_hub`. Public models need no token.
"""

import logging
import time
from dataclasses import dataclass
from typing import Any

from pewa.config import Settings, get_settings

log = logging.getLogger(__name__)


@dataclass
class Timing:
    """Measured for one call. Prompt tokens come from the context size after the call."""

    prompt_tokens: int
    output_tokens: int
    ttft_ms: int  # time to first token, which is mostly prompt processing on CPU
    total_ms: int

    @property
    def tokens_per_s(self) -> float:
        gen_ms = self.total_ms - self.ttft_ms
        return round(self.output_tokens / (gen_ms / 1000), 2) if gen_ms > 0 and self.output_tokens else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"prompt_tokens": self.prompt_tokens, "output_tokens": self.output_tokens, "ttft_ms": self.ttft_ms,
                "total_ms": self.total_ms, "tokens_per_s": self.tokens_per_s}


class LocalModel:
    """One loaded GGUF model. Load once and reuse: loading takes seconds to tens of seconds."""

    def __init__(self, cfg: Settings | None = None, llama: Any = None):
        self.cfg = cfg or get_settings()
        self._llama = llama  # tests pass a fake with the llama_cpp.Llama methods used below
        self.load_ms = 0

    @property
    def name(self) -> str:
        return f"{self.cfg.pewa_local_model_repo}/{self.cfg.pewa_local_model_file}"

    @property
    def llama(self) -> Any:
        if self._llama is None:
            try:
                from llama_cpp import Llama
            except ImportError as exc:  # pragma: no cover - depends on the install
                raise RuntimeError("The local backend needs llama-cpp-python: `uv sync --group local`.") from exc
            started = time.monotonic()
            self._llama = Llama.from_pretrained(
                repo_id=self.cfg.pewa_local_model_repo,
                filename=self.cfg.pewa_local_model_file,
                n_ctx=self.cfg.pewa_local_n_ctx,
                n_threads=self.cfg.pewa_local_n_threads,
                verbose=False,
            )
            self.load_ms = int((time.monotonic() - started) * 1000)
            log.info("loaded %s in %d ms", self.name, self.load_ms)
        return self._llama

    def chat(self, system: str, messages: list[dict[str, Any]], *, max_tokens: int, temperature: float,
             schema: dict[str, Any] | None = None) -> tuple[str, Timing]:
        """Generate a reply. With `schema`, decoding is constrained to JSON matching it (llama.cpp grammar)."""
        llama = self.llama
        request: dict[str, Any] = {
            "messages": [{"role": "system", "content": system}, *messages],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }
        if schema is not None:
            request["response_format"] = {"type": "json_object", "schema": schema}
        started = time.monotonic()
        first: float | None = None
        parts: list[str] = []
        chunks = 0
        for chunk in llama.create_chat_completion(**request):
            delta = chunk["choices"][0].get("delta", {}).get("content")
            if delta:
                if first is None:
                    first = time.monotonic()
                parts.append(delta)
                chunks += 1
        done = time.monotonic()
        text = "".join(parts)
        out_tokens = len(llama.tokenize(text.encode(), add_bos=False, special=False)) if text else 0
        prompt_tokens = max(int(getattr(llama, "n_tokens", 0)) - out_tokens, 0)
        timing = Timing(prompt_tokens=prompt_tokens, output_tokens=out_tokens,
                        ttft_ms=int(((first or done) - started) * 1000), total_ms=int((done - started) * 1000))
        return text, timing


_MODELS: dict[tuple[str, str, int, int], LocalModel] = {}


def shared_model(cfg: Settings | None = None) -> LocalModel:
    """One LocalModel per model file and context settings, kept for the life of the process."""
    cfg = cfg or get_settings()
    key = (cfg.pewa_local_model_repo, cfg.pewa_local_model_file, cfg.pewa_local_n_ctx, cfg.pewa_local_n_threads)
    if key not in _MODELS:
        _MODELS[key] = LocalModel(cfg)
    return _MODELS[key]
