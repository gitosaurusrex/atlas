"""Per-project chat index: documents, their embeddings and a manifest (Ask ATLAS spec §7.2).

There is no approximate-nearest-neighbour index. A project has a few thousand documents at most, so
retrieval scores the time-filtered set exactly (DECISIONS #91), and the index is just three files:

    <PEWA_CHAT_INDEX_DIR>/<project>/docs.jsonl        one Doc per line
    <PEWA_CHAT_INDEX_DIR>/<project>/embeddings.npy    float32, L2-normalised, one row per doc
    <PEWA_CHAT_INDEX_DIR>/<project>/manifest.json     embedding model, counts, SHA-256 of both files

BM25 is built at query time over the filtered set, since its statistics depend on that set.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from pewa.chat.documents import Doc
from pewa.config import get_settings

# BGE v1.5 models retrieve better when short queries carry this instruction; passages carry none.
BGE_QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "


class Embedder(Protocol):
    name: str

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class HFEmbedder:
    """sentence-transformers through langchain-huggingface, normalised, on CPU unless told otherwise."""

    def __init__(self, model_name: str | None = None, device: str = "cpu"):
        from langchain_huggingface import HuggingFaceEmbeddings

        self.name = model_name or get_settings().pewa_embed_model
        self._prefix = BGE_QUERY_INSTRUCTION if "bge-" in self.name.lower() else ""
        self._model = HuggingFaceEmbeddings(model_name=self.name, model_kwargs={"device": device},
                                            encode_kwargs={"normalize_embeddings": True, "batch_size": 64})

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._model.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._model.embed_query(self._prefix + text)


_EMBEDDERS: dict[str, Embedder] = {}


def shared_embedder(model_name: str | None = None) -> Embedder:
    name = model_name or get_settings().pewa_embed_model
    if name not in _EMBEDDERS:
        _EMBEDDERS[name] = HFEmbedder(name)
    return _EMBEDDERS[name]


@dataclass
class ChatIndex:
    project: str
    docs: list[Doc]
    vectors: np.ndarray  # (n, dim) float32, rows normalised
    embed_model: str

    def __post_init__(self) -> None:
        self.by_id = {d.id: d for d in self.docs}
        self.times = np.array([d.time.timestamp() for d in self.docs], dtype=np.float64)


def _normalise(rows: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(rows, axis=1, keepdims=True)
    return (rows / np.where(norms == 0, 1, norms)).astype(np.float32)


def build(project: str, docs: list[Doc], embedder: Embedder) -> ChatIndex:
    vectors = np.asarray(embedder.embed_documents([d.text for d in docs]), dtype=np.float32) if docs \
        else np.zeros((0, 1), dtype=np.float32)
    return ChatIndex(project, docs, _normalise(vectors) if len(docs) else vectors, embedder.name)


def index_dir(project: str, base: Path | None = None) -> Path:
    return (base or get_settings().pewa_chat_index_dir) / project


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(index: ChatIndex, base: Path | None = None) -> Path:
    out = index_dir(index.project, base)
    out.mkdir(parents=True, exist_ok=True)
    docs_path, vec_path = out / "docs.jsonl", out / "embeddings.npy"
    docs_path.write_text("".join(json.dumps(d.to_json(), sort_keys=True) + "\n" for d in index.docs))
    np.save(vec_path, index.vectors)
    counts: dict[str, int] = {}
    for d in index.docs:
        counts[d.kind] = counts.get(d.kind, 0) + 1
    manifest: dict[str, Any] = {
        "project": index.project,
        "embed_model": index.embed_model,
        "dim": int(index.vectors.shape[1]) if len(index.docs) else 0,
        "docs": len(index.docs),
        "by_kind": counts,
        "docs_sha256": _sha256(docs_path),
        "embeddings_sha256": _sha256(vec_path),
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    return out


def load(project: str, base: Path | None = None) -> ChatIndex:
    src = index_dir(project, base)
    if not (src / "manifest.json").exists():
        raise FileNotFoundError(f"no chat index for '{project}' in {src.parent}; run `pewa chat-index --project "
                                f"{project}` first")
    manifest = json.loads((src / "manifest.json").read_text())
    docs = [Doc.from_json(json.loads(line)) for line in (src / "docs.jsonl").read_text().splitlines() if line]
    vectors = np.load(src / "embeddings.npy")
    if len(docs) != manifest["docs"] or (len(docs) and vectors.shape[0] != len(docs)):
        raise ValueError(f"chat index for '{project}' is inconsistent; rebuild it")
    return ChatIndex(project, docs, vectors, manifest["embed_model"])
