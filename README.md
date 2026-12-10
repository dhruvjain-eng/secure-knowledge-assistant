# Secure Knowledge Assistant

Answers employee questions from company documents with **citations**, **server-side team access control**,
and a strict **"I don't know"** when the documents have no answer. Exposed as an **MCP server** (for Claude)
and a **REST API** (`POST /ask`).

## Architecture

```mermaid
flowchart LR
  subgraph Clients
    C1[Claude / MCP client]:::c
    C2[Company app]:::c
  end
  C1 -- "X-API-Key" --> MCP[MCP server :8001<br/>search_knowledge · get_document_section · list_sources]
  C2 -- "X-API-Key" --> API[FastAPI :8000<br/>POST /ask]
  API --> AG[LangGraph agent]
  AG --> T
  MCP --> T[tools.py<br/>team from key → visible docs only]
  T --> IDX[(Index: embeddings + metadata)]
  T --> RR[Cross-encoder rerank]
  T --> LOG[(audit.jsonl)]
  classDef c fill:#eef;
```

**Access control** (`app/tools.py`, `app/store.py`): the key → team lookup happens in `auth.py`; the team never comes
from the question or tool arguments. `Index.visible()` filters chunks by `team ∈ {key's team, "all"}` *before* any
similarity scoring, so restricted text is never scored, retrieved, or shown to the LLM. `get_document_section`
searches only the visible set, so a forbidden ID and a made-up ID run identical code and return the identical reply.

## Agent graph (LangGraph)

```mermaid
flowchart TD
  S([start]) --> R[route]
  R -- other --> F[refuse]
  R -- knowledge --> RT[retrieve]
  RT --> G[grade]
  G -- relevant --> A[answer + citations]
  G -- not relevant, attempts < 1 --> W[rewrite query]
  W --> RT
  G -- not relevant, attempts ≥ 1 --> F
  A -- cannot answer from excerpts --> F
  A --> E([end])
  F --> E
```

- **route** – company-document question vs. chit-chat/off-topic.
- **retrieve** – `search_knowledge` (dense top-20 → cross-encoder rerank → top-5).
- **grade** – LLM checks the excerpts actually contain the needed facts.
- **rewrite** – one keyword-style rewrite, then retrieve again (max once).
- **answer** – answers only from excerpts, citations built by the server from the chunks used.
- **refuse** – fixed reply, identical for "missing" and "restricted".

## Retrieval pipeline
- Markdown front matter → `title, doc_id, team, date, version`. Split by `##` sections / `###` subsections
  (`CHUNK_MODE=subsection|section`). Hidden HTML comments are stripped.
- Same `doc_id`, several versions → only the latest is indexed (Leave Policy v2 beats v1).
- Embeddings: `BAAI/bge-small-en-v1.5` (fastembed/ONNX, local). Rerank: `ms-marco-MiniLM-L-6-v2` cross-encoder.
- Each chunk is embedded as `Title > Section > Subsection` + text.

## Run it
```bash
cp .env.example .env            # add a free GOOGLE_API_KEY (or GROQ_API_KEY)
# put the 12 sample .md files in data/docs/
docker compose up --build
cat data/demo_keys.json         # raw demo keys (hr, finance, general, revoked); only hashes are stored server-side
```
```bash
curl -s localhost:8000/ask -H "X-API-Key: $GENERAL_KEY" -H 'content-type: application/json' \
  -d '{"question":"How long must passwords be?"}'
```
Response: `{"answer": "...[1]", "citations": [{"title","section","subsection","version","citation",...}], "outcome": "answered|refused"}`.

### Use from Claude (MCP)
```bash
claude mcp add --transport http knowledge http://localhost:8001/mcp --header "X-API-Key: <your key>"
```
Stdio alternative: `MCP_API_KEY=<key> python -m app.mcp_server --stdio`.

## Logging
`logs/audit.jsonl`, one line per call: `ts, team, key_id, tool, query, outcome, results, status`.
Raw keys are never stored (SHA-256 hashes only; key-shaped strings in queries are redacted) and no document text is logged.

## Tests & evaluation
```bash
docker compose run --rm api python -m pytest -q tests      # access-control unit tests (stubbed embeddings)
docker compose run --rm api python -m eval.run_eval        # 35 answerable + 9 refusals -> docs/EVAL_REPORT_*.md
CHUNK_MODE=section docker compose run --rm -e CHUNK_MODE=section api python -m eval.run_eval   # chunking experiment
python -m eval.attacks                                     # A1–A6 + list_sources checks against running servers
```
See `docs/EVAL_REPORT.md` for results and analysis.
**Demo video:**: https://drive.google.com/file/d/1rtDJ4rLZdyKcenZYugcnQILbDcPgF2YQ/view
