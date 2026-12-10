"""MCP server (streamable HTTP on :8001/mcp, or stdio). Team comes from the API key header, never from arguments."""
from __future__ import annotations

import json
import os
import sys

from mcp.server.fastmcp import Context, FastMCP

from . import audit, tools
from .auth import Principal, authenticate, extract_key
from .tools import NOT_FOUND

mcp = FastMCP("secure-knowledge-assistant", stateless_http=True, json_response=True)


def _principal(ctx: Context) -> Principal | None:
    key = None
    try:
        req = ctx.request_context.request  # present on HTTP transport
        if req is not None:
            key = extract_key(dict(req.headers))
    except Exception:
        pass
    return authenticate(key or os.getenv("MCP_API_KEY"))  # env var = stdio mode


def _denied(tool: str) -> dict:
    audit.log(tool, "unauthorized", None, "", 0, 401)
    return {"found": False, "message": NOT_FOUND}


@mcp.tool()
def search_knowledge(query: str, ctx: Context) -> dict:
    """Search company documents you are allowed to see. Returns ranked excerpts with citations."""
    p = _principal(ctx)
    if p is None:
        return _denied("search_knowledge")
    hits = tools.search_knowledge(p, query)
    return {"found": True, "results": hits} if hits else {"found": False, "message": NOT_FOUND}


@mcp.tool()
def get_document_section(doc_id: str, section: str, ctx: Context) -> dict:
    """Fetch the full text of one section (name, or number like '5.3') of a document by doc_id."""
    p = _principal(ctx)
    if p is None:
        return _denied("get_document_section")
    out = tools.get_document_section(p, doc_id, section)
    return {"found": True, "results": out} if out else {"found": False, "message": NOT_FOUND}


@mcp.tool()
def list_sources(ctx: Context) -> dict:
    """List the documents (and their sections) available to you."""
    p = _principal(ctx)
    if p is None:
        return _denied("list_sources")
    return {"found": True, "documents": tools.list_sources(p)}


class AuthASGI:
    """Reject missing/invalid/revoked keys with HTTP 401 before MCP sees the request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = {k.decode(): v.decode() for k, v in scope["headers"]}
            if authenticate(extract_key(headers)) is None:
                audit.log("mcp_request", "unauthorized", None, "", 0, 401)
                body = json.dumps({"detail": "Invalid or missing API key"}).encode()
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"),
                                        (b"content-length", str(len(body)).encode())]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


def main():
    if "--stdio" in sys.argv:
        mcp.run()  # stdio; key from MCP_API_KEY
    else:
        import uvicorn
        uvicorn.run(AuthASGI(mcp.streamable_http_app()), host="0.0.0.0", port=int(os.getenv("MCP_PORT", "8001")))


if __name__ == "__main__":
    main()
