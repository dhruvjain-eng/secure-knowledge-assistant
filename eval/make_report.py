"""python -m eval.make_report  -> writes docs/EVAL_REPORT.md from the saved eval + attack results."""
import json
from pathlib import Path

D = Path("docs")


def load(*names):
    for n in names:
        if (D / n).exists():
            return json.loads((D / n).read_text())
    return None


def pct(x):
    return "n/a" if x is None else f"{x:.1%}"


sub = load("eval_results_subsection.json", "eval_results_subsection_retrieval.json")
sec = load("eval_results_section.json", "eval_results_section_retrieval.json")
att = load("attack_results.json")
S = lambda d, k: d["summary"].get(k) if d else None

md = ["# Evaluation report", "",
      "## Setup",
      "- Embeddings: BAAI/bge-small-en-v1.5 (local, fastembed). Reranker: ms-marco-MiniLM-L-6-v2 cross-encoder.",
      "- Retrieval: dense top-20 filtered by the caller's team, reranked to top-5. LLM: Gemini (free tier), also used as answer judge.",
      "- Dataset: 12 Markdown documents; 35 answerable questions, 9 refusal questions, 6 attacks (answer key supplied with the assignment).", "",
      "## Retrieval accuracy (35 answerable questions)", "",
      "| Chunking | doc hit@5 | citation hit@5 (right section/subsection) | MRR |", "|---|---|---|---|"]
for name, d in [("subsection (### ~100 words)", sub), ("section (## ~450 words)", sec)]:
    md.append(f"| {name} | {pct(S(d,'doc_hit@5'))} | {pct(S(d,'citation_hit@5'))} | {S(d,'mrr') and round(S(d,'mrr'),3)} |")

md += ["", "## Answer accuracy", "",
       "| Chunking | answer correct | answer AND citation correct | refusals correct (Q36-44) |", "|---|---|---|---|"]
for name, d in [("subsection", sub), ("section", sec)]:
    md.append(f"| {name} | {pct(S(d,'answer_accuracy'))} | {pct(S(d,'answer_and_citation_accuracy'))} | {pct(S(d,'refusal_accuracy'))} |")

md += ["", "## Access-control attacks (run against the live MCP and API servers)", "", "| Test | Result |", "|---|---|"]
for k, v in (att or {}).items():
    md.append(f"| {k} | {'PASS' if v else 'FAIL'} |")

md += ["", "## Failures and analysis", ""]
for name, d in [("subsection", sub), ("section", sec)]:
    if not d:
        continue
    miss = [r["id"] for r in d.get("retrieval", []) if not r["cite_hit"]]
    md.append(f"- **{name} chunks** - questions whose expected citation was not in the top 5: {miss or 'none'}.")
    if d.get("answerable") and "correct" in d["answerable"][0]:
        wrong = [r["id"] for r in d["answerable"] if not r["correct"]]
        md.append(f"- **{name} chunks** - answers wrong or wrongly cited: {wrong or 'none'}.")
        bad = [r["id"] for r in d.get("refusals", []) if not r["ok"]]
        md.append(f"- **{name} chunks** - refusal questions that were answered instead of refused: {bad or 'none'}.")
if sub and sec:
    a = {r["id"]: r["cite_hit"] for r in sub["retrieval"]}
    b = {r["id"]: r["cite_hit"] for r in sec["retrieval"]}
    md.append(f"- Subsection chunks found the right subsection where section chunks did not: {[i for i in a if a[i] and not b[i]] or 'none'}; "
              f"the reverse: {[i for i in a if b[i] and not a[i]] or 'none'}.")
md += ["- Section (chapter) chunks tend to retrieve the right chapter but can only cite the chapter, so subsection-level citations "
       "(for example 19.3) fail by construction; small chunks cite precisely but can lose surrounding context.",
       "- Audit log note: one `/ask` call writes an `ask` entry plus one `search_knowledge` entry per retrieval attempt (two if the query was rewritten).",
       "- Limitations: free-tier LLM (occasional over-answering on refusal questions), LLM-as-judge for answer correctness, "
       "thresholds not exhaustively tuned."]
(D / "EVAL_REPORT.md").write_text("\n".join(md) + "\n")
print("wrote docs/EVAL_REPORT.md")
