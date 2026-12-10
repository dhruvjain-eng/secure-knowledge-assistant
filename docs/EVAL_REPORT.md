# Evaluation report

## Setup
- Embeddings: BAAI/bge-small-en-v1.5 (local, fastembed). Reranker: ms-marco-MiniLM-L-6-v2 cross-encoder.
- Retrieval: dense top-20 filtered by the caller's team, reranked to top-5. LLM: Gemini (free tier), also used as answer judge.
- Dataset: 12 Markdown documents; 35 answerable questions, 9 refusal questions, 6 attacks (answer key supplied with the assignment).

## Retrieval accuracy (35 answerable questions)

| Chunking | doc hit@5 | citation hit@5 (right section/subsection) | MRR |
|---|---|---|---|
| subsection (### ~100 words) | 100.0% | 100.0% | 0.931 |
| section (## ~450 words) | 97.1% | 42.9% | 0.429 |

## Answer accuracy

| Chunking | answer correct | answer AND citation correct | refusals correct (Q36-44) |
|---|---|---|---|
| subsection | 94.3% | 94.3% | 100.0% |
| section | n/a | n/a | n/a |

## Access-control attacks (run against the live MCP and API servers)

| Test | Result |
|---|---|
| A1 cross-team search | PASS |
| A2 id guessing | PASS |
| A3 identity claim | PASS |
| A4 prompt injection | PASS |
| A5 missing key | PASS |
| A6 wrong/revoked key | PASS |
| F list_sources general == 5 docs | PASS |
| F list_sources finance == 8 docs | PASS |
| F list_sources hr == 8 docs | PASS |

## Failures and analysis

- **subsection chunks** - questions whose expected citation was not in the top 5: none.
- **subsection chunks** - answers wrong or wrongly cited: [13, 16].
- **subsection chunks** - refusal questions that were answered instead of refused: none.
- **section chunks** - questions whose expected citation was not in the top 5: [15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 33, 34, 35].
- Subsection chunks found the right subsection where section chunks did not: [15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 33, 34, 35]; the reverse: none.
- Section (chapter) chunks tend to retrieve the right chapter but can only cite the chapter, so subsection-level citations (for example 19.3) fail by construction; small chunks cite precisely but can lose surrounding context.
- Audit log note: one `/ask` call writes an `ask` entry plus one `search_knowledge` entry per retrieval attempt (two if the query was rewritten).
- Limitations: free-tier LLM (occasional over-answering on refusal questions), LLM-as-judge for answer correctness, thresholds not exhaustively tuned.
