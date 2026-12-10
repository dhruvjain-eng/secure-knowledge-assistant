from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import audit
from .agent import run_agent
from .auth import authenticate, extract_key

app = FastAPI(title="Secure Knowledge Assistant")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class Citation(BaseModel):
    n: int
    doc_id: str
    title: str
    section: str
    subsection: str = ""
    version: str
    citation: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    outcome: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, x_api_key: str | None = Header(default=None),
        authorization: str | None = Header(default=None)):
    headers = {}
    if x_api_key:
        headers["x-api-key"] = x_api_key
    if authorization:
        headers["authorization"] = authorization
    p = authenticate(extract_key(headers))
    if p is None:
        audit.log("ask", "unauthorized", None, "", 0, 401)
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    result = run_agent(p, req.question)
    audit.log("ask", result["outcome"], p, req.question, len(result["citations"]))
    return result
