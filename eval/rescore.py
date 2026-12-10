"""python -m eval.rescore  -> re-score saved docs/eval_results_*.json with the current expected citations (no LLM calls)."""
import json, re
from pathlib import Path
from eval.questions import ANSWERABLE


def cite_match(c, doc, sec):
    if doc.lower() not in c.lower():
        return False
    if not sec:
        return True
    if sec[0].isdigit():
        return re.search(r"(?<![\w.])" + re.escape(sec) + r"(?![\d])", c) is not None
    return sec.lower() in c.lower()


EXP = {qid: cites for qid, _, _, _, cites in ANSWERABLE}
for f in sorted(Path("docs").glob("eval_results_*.json")):
    d = json.loads(f.read_text())
    ret = []
    for r in d["answerable"]:
        cites, got = EXP[r["id"]], r["retrieved"]
        rank = next((i + 1 for i, c in enumerate(got) if any(cite_match(c, a, b) for a, b in cites)), None)
        doc_hit = any(cite_match(c, a, "") for c in got for a, _ in cites)
        ret.append({"id": r["id"], "doc_hit": doc_hit, "cite_hit": rank is not None, "rank": rank})
        if "citations" in r:
            r["citation_ok"] = any(cite_match(c, a, b) for c in r["citations"] for a, b in cites)
            r["correct"] = r["answer_ok"] and r["citation_ok"]
    n = len(ret)
    s = d["summary"]
    s["doc_hit@5"] = sum(x["doc_hit"] for x in ret) / n
    s["citation_hit@5"] = sum(x["cite_hit"] for x in ret) / n
    s["mrr"] = sum(1 / x["rank"] for x in ret if x["rank"]) / n
    if "answer_accuracy" in s:
        s["answer_and_citation_accuracy"] = sum(r["correct"] for r in d["answerable"]) / n
    d["retrieval"] = ret
    f.write_text(json.dumps(d, indent=2))
    print(f.name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items()})
