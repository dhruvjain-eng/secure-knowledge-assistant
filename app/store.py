"""Embedding index (numpy, persisted). Access filtering happens HERE, before any scoring."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import config
from .ingest import Chunk, load_chunks

_model = None


def embed_texts(texts: list[str]) -> np.ndarray:
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(config.EMBED_MODEL)
    return _norm(np.array(list(_model.embed(texts)), dtype="float32"))


def embed_query(q: str) -> np.ndarray:
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(config.EMBED_MODEL)
    return _norm(np.array(list(_model.query_embed(q))[0], dtype="float32"))


def _norm(a: np.ndarray) -> np.ndarray:
    return a / np.clip(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9, None)


def _dir() -> Path:
    return config.INDEX_DIR / config.CHUNK_MODE


def data_hash() -> str:
    h = hashlib.sha256(config.CHUNK_MODE.encode() + config.EMBED_MODEL.encode())
    for p in sorted(config.DATA_DIR.rglob("*.md")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def build_index() -> None:
    chunks = load_chunks()
    emb = embed_texts([c.embed_text() for c in chunks])
    d = _dir()
    d.mkdir(parents=True, exist_ok=True)
    np.save(d / "emb.npy", emb)
    (d / "chunks.json").write_text(json.dumps([asdict(c) for c in chunks]))
    (d / "meta.json").write_text(json.dumps({"hash": data_hash(), "n": len(chunks)}))
    get_index.cache_clear()


class Index:
    def __init__(self, chunks: list[Chunk], emb: np.ndarray):
        self.chunks, self.emb = chunks, emb

    def visible(self, teams: set[str]) -> list[int]:
        return [i for i, c in enumerate(self.chunks) if c.team in teams]

    def dense(self, teams: set[str], query: str, k: int) -> list[tuple[Chunk, float]]:
        idx = self.visible(teams)  # restricted chunks never enter the scoring step
        if not idx:
            return []
        sims = self.emb[idx] @ embed_query(query)
        order = np.argsort(-sims)[:k]
        return [(self.chunks[idx[j]], float(sims[j])) for j in order]


@lru_cache(maxsize=1)
def get_index() -> Index:
    d = _dir()
    meta = d / "meta.json"
    if not meta.exists() or json.loads(meta.read_text()).get("hash") != data_hash():
        build_index()
    chunks = [Chunk(**c) for c in json.loads((d / "chunks.json").read_text())]
    return Index(chunks, np.load(d / "emb.npy"))
