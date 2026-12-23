"""R8 IC6 and task 5 (zero model calls, DEVELOPMENT): transfer pair counts per regime, and AVAILABLE precision/recall
of the stored documentation-first and plain direct deepseek-flash answers."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from routepit.v2.provenance import stamp, write_result  # noqa: E402

items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
base = {i["base_id"]: i for i in items if i["variant_dim"] is None}
pairs = [(base[i["base_id"]], i, i["variant_dim"].split(":")[0]) for i in items
         if (i["variant_dim"] or "").startswith(("route:", "purpose:")) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]
counts = {}
for kind in ("route", "purpose"):
    p = [(a, b) for a, b, k in pairs if k == kind]
    differ = {r: sorted(b["id"] for a, b in p if a["labels"][r] != b["labels"][r]) for r in ("strict", "practical")}
    counts[kind] = {"pairs": len(p), "gold_differs": {r: len(v) for r, v in differ.items()},
                    "same_pairs_differ_in_both_regimes": differ["strict"] == differ["practical"]}

lab = {i["id"]: i["labels"] for i in items}
preds = json.loads((ROOT / "experiments/v2/results_p13b_docs_first_qa.json").read_text(encoding="utf-8"))["preds"]
available = {}
for reg, p in preds.items():
    tp = sum(p[k] == "AVAILABLE" == lab[k][reg] for k in p)
    n_pred = sum(v == "AVAILABLE" for v in p.values())
    n_gold = sum(lab[k][reg] == "AVAILABLE" for k in p)
    available[reg] = {"pred": n_pred, "gold": n_gold, "true_pos": tp, "precision": round(tp / n_pred, 3), "recall": round(tp / n_gold, 3)}

res = {"note": "R8; zero calls; DEVELOPMENT", "n_items": len(items), "pairs": counts, "docs_first_available": available}
write_result(ROOT / "experiments/v2/results_r8_pair_counts.json", res,
             stamp("R8-pair-counts", "transfer", ["benchmarks/transfer/cases.jsonl", "experiments/v2/results_p13b_docs_first_qa.json"]))
print(json.dumps(res, indent=1))
