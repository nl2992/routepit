"""Cluster-level comparison of compiler vs direct QA on the perturbation sets (ARIS round 1, weakness 2).
Item-level McNemar treats items sharing a document as independent. Here the unit is the document (doc_id):
per-document accuracy difference, a cluster bootstrap 95% CI over documents (10,000 resamples, seed 0) and an
exact two-sided sign test over documents with a non-zero difference. Uses only saved predictions; no model calls."""
import json
import random
from collections import defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETS = {"perturb": ("preds_perturb_llm_qa_docs", ["preds_perturb_llm_compiler_r0", "preds_perturb_llm_compiler_r1"]),
        "perturb2": ("preds_perturb_p2_llm_qa_docs", ["preds_perturb_p2_llm_compiler_r0", "preds_perturb_p2_llm_compiler_r1",
                                                     "preds_perturb_p2_v1_llm_compiler_r0", "preds_perturb_p2_v1_llm_compiler_r1"])}


def load(name):
    p = json.loads((ROOT / "experiments/perturb" / f"{name}.json").read_text(encoding="utf-8"))
    return p.get("doc", p)


def main():
    rng = random.Random(0)
    out = {}
    for s, (qa_name, comps) in SETS.items():
        items = [json.loads(l) for l in (ROOT / f"benchmarks/{s}/cases.jsonl").read_text(encoding="utf-8").splitlines()]
        qa = load(qa_name)
        for cname in comps:
            cp = load(cname)
            per = defaultdict(list)
            for i in items:
                g = i["labels"]["doc"]
                per[i["doc_id"]].append((cp[i["id"]] == g) - (qa[i["id"]] == g))
            diffs = [sum(v) / len(v) for v in per.values()]
            boots = []
            for _ in range(10000):
                smp = [rng.choice(diffs) for _ in diffs]
                boots.append(sum(smp) / len(smp))
            boots.sort()
            pos, neg = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
            n = pos + neg
            p = min(1.0, 2 * sum(comb(n, k) for k in range(min(pos, neg) + 1)) / 2 ** n) if n else 1.0
            out[f"{s}/{cname}"] = {"n_docs": len(diffs), "mean_doc_diff": sum(diffs) / len(diffs),
                                   "ci95": [boots[249], boots[9749]], "docs_compiler_better": pos, "docs_qa_better": neg,
                                   "sign_test_p": p}
    (ROOT / "experiments/analysis/results_cluster_tests.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    for k, v in out.items():
        print(k, {a: (round(b, 4) if isinstance(b, float) else ([round(x, 3) for x in b] if isinstance(b, list) else b)) for a, b in v.items()})


if __name__ == "__main__":
    main()
