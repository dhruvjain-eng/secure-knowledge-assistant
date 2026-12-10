"""python -m eval.run_eval [--retrieval-only] [--tag subsection]  -> docs/EVAL_REPORT_<tag>.md + results json"""
from __future__ import annotations

import argparse, json, os, re, time
from pathlib import Path

from app import config, tools
from app.auth import Principal
from eval.questions import ANSWERABLE, REFUSALS

P = {"hr": Principal("hr_key", "hr"), "finance": Principal("finance_key", "finance"),
     "general": Principal("general_key", "general")}


def cite_match(citation: str, doc: str, sec: str) -> bool:
    if doc.lower() not in citation.lower():
        return False
    if not sec:
        return True
    if sec[0].isdigit():
        return re.search(r"(?<![\w.])" + re.escape(sec) + r"(?![\d])", citation) is not None
    return sec.lower() in citation.lower()


def any_match(citations: list[str], expected, doc_only=False) -> bool:
    return any(cite_match(c, d, "" if doc_only else s) for c in citations for d, s in expected)


def judge(question: str, expected: str, answer: str) -> bool:
    from pydantic import BaseModel
    from app.agent import _llm

    class V(BaseModel):
        correct: bool

    v = _llm().with_structured_output(V).invoke([
        ("system", "Grade whether the ANSWER conveys the same key facts as EXPECTED (numbers must match; "
                   "wording may differ; extra correct detail is fine). A refusal is incorrect."),
        ("human", f"Question: {question}\nEXPECTED: {expected}\nANSWER: {answer}")])
    return v.correct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--retrieval-only", action="store_true")
    a = ap.parse_args()
    tag = config.CHUNK_MODE
    rows, ret = [], []

    for qid, key, q, exp, cites in ANSWERABLE:
        print(f"[{qid}/35] {q[:70]}", flush=True)
        hits = tools.search_knowledge(P[key], q, k=5)
        cs = [h["citation"] for h in hits]
        rank = next((i + 1 for i, c in enumerate(cs) if any_match([c], cites)), None)
        ret.append({"id": qid, "doc_hit": any_match(cs, cites, True), "cite_hit": rank is not None,
                    "rank": rank})
        row = {"id": qid, "q": q, "retrieved": cs}
        if not a.retrieval_only:
            from app.agent import run_agent
            r = run_agent(P[key], q)
            time.sleep(float(os.getenv("EVAL_SLEEP", "5")))  # stay under free-tier rate limits
            row.update(answer=r["answer"], citations=[c["citation"] for c in r["citations"]],
                       answer_ok=judge(q, exp, r["answer"]),
                       citation_ok=any_match([c["citation"] for c in r["citations"]], cites))
            row["correct"] = row["answer_ok"] and row["citation_ok"]
        rows.append(row)

    ref = []
    if not a.retrieval_only:
        from app.agent import run_agent
        for qid, key, q in REFUSALS:
            print(f"[refusal {qid}] {q[:70]}", flush=True)
            r = run_agent(P[key], q)
            time.sleep(float(os.getenv("EVAL_SLEEP", "5")))
            ref.append({"id": qid, "q": q, "ok": r["answer"] == tools.NOT_FOUND and not r["citations"],
                        "answer": r["answer"]})

    n = len(ret)
    s = {"chunk_mode": tag, "n_answerable": n,
         "doc_hit@5": sum(r["doc_hit"] for r in ret) / n,
         "citation_hit@5": sum(r["cite_hit"] for r in ret) / n,
         "mrr": sum(1 / r["rank"] for r in ret if r["rank"]) / n}
    if not a.retrieval_only:
        s["answer_accuracy"] = sum(r["answer_ok"] for r in rows) / n
        s["answer_and_citation_accuracy"] = sum(r["correct"] for r in rows) / n
        s["refusal_accuracy"] = sum(r["ok"] for r in ref) / len(ref)
    Path("docs").mkdir(exist_ok=True)
    ftag = tag + ("_retrieval" if a.retrieval_only else "")
    Path(f"docs/eval_results_{ftag}.json").write_text(json.dumps({"summary": s, "retrieval": ret, "answerable": rows, "refusals": ref}, indent=2))

    md = [f"# Evaluation ({tag} chunks)\n", "| Metric | Value |", "|---|---|"]
    md += [f"| {k} | {v:.1%} |" if isinstance(v, float) else f"| {k} | {v} |" for k, v in s.items()]
    bad = [r for r in rows if not r.get("correct", r.get("citation_ok", True))]
    md += ["", "## Failures", ""] + [f"- Q{r['id']}: {r['q']} -> {r.get('answer','')[:120]!r} cites {r.get('citations')}" for r in bad]
    md += [f"- Q{r['id']} (refusal): {r['q']} -> {r['answer'][:120]!r}" for r in ref if not r["ok"]]
    Path(f"docs/EVAL_REPORT_{ftag}.md").write_text("\n".join(md))
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
