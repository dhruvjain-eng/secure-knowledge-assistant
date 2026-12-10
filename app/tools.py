"""The three tools. Shared by the MCP server and the agent/API so access control lives in ONE place.

Every function takes a Principal (derived from the API key) - there is no team parameter anywhere.
A restricted document and a non-existent one take the identical code path and return the identical reply.
"""
from __future__ import annotations

from . import audit, config, rerank, store
from .auth import Principal
from .ingest import slug

NOT_FOUND = "I don't know. I couldn't find that in the documents available to you."


def _hit(c, score: float) -> dict:
    return {
        "doc_id": c.doc_id, "title": c.title, "section": c.section, "subsection": c.subsection,
        "version": c.version, "date": c.date, "citation": c.citation(),
        "score": round(score, 3), "text": c.text,
    }


def search_knowledge(p: Principal, query: str, k: int | None = None) -> list[dict]:
    k = k or config.TOP_K_FINAL
    cands = store.get_index().dense(p.teams, query, config.TOP_K_RETRIEVE)
    scores = rerank.rerank_scores(query, [c.embed_text() for c, _ in cands])
    ranked = sorted(zip(cands, scores), key=lambda x: -x[1])[:k]
    hits = [_hit(c, s) for (c, _), s in ranked if s >= config.MIN_RERANK_SCORE]
    audit.log("search_knowledge", "found" if hits else "not_found", p, query, len(hits))
    return hits


def get_document_section(p: Principal, doc_id: str, section: str) -> list[dict]:
    """Search ONLY inside what this principal may see; unknown and forbidden IDs are indistinguishable."""
    idx = store.get_index()
    want = slug(section)
    out = []
    for i in idx.visible(p.teams):
        c = idx.chunks[i]
        if c.doc_id != doc_id:
            continue
        sec, sub = slug(c.section), slug(c.subsection)
        num = c.subsection.split(" ")[0].rstrip(".") if c.subsection else ""
        if want and (want in (sec, sub) or want == slug(num) or sub.startswith(want + "-")):
            out.append(_hit(c, 1.0))
    audit.log("get_document_section", "found" if out else "not_found", p, f"{doc_id}/{section}", len(out))
    return out


def list_sources(p: Principal) -> list[dict]:
    idx = store.get_index()
    docs: dict[str, dict] = {}
    for i in idx.visible(p.teams):
        c = idx.chunks[i]
        d = docs.setdefault(c.doc_id, {"doc_id": c.doc_id, "title": c.title, "version": c.version,
                                       "date": c.date, "sections": []})
        if c.section not in d["sections"]:
            d["sections"].append(c.section)
    out = sorted(docs.values(), key=lambda d: d["title"])
    audit.log("list_sources", "found" if out else "not_found", p, "", len(out))
    return out
