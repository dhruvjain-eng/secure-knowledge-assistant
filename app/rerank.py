from __future__ import annotations

from . import config

_enc = None


def rerank_scores(query: str, texts: list[str]) -> list[float]:
    """Cross-encoder relevance scores (higher = more relevant)."""
    global _enc
    if not texts:
        return []
    if _enc is None:
        from fastembed.rerank.cross_encoder import TextCrossEncoder
        _enc = TextCrossEncoder(model_name=config.RERANK_MODEL)
    return [float(s) for s in _enc.rerank(query, texts)]
