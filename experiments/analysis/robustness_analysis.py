"""Transfer robustness re-analysis (ARIS run 3, D-035). Reads existing predictions only; no model calls.

1. Eight-item contested set: the five items of the run-2 sensitivity analysis plus the three DBT
   purpose:trading_decision items (DBT forbids use "for personal gain"; mapping that to every trading
   decision is an interpretation). Accuracy with all eight removed.
2. Pair accuracy split by provider and kind (route / purpose:trading / purpose:publication).
3. Provider-macro accuracy, and the range over leave-one-provider-out subsets.
"""
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "experiments/transfer"
items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
FAM = ("FEDREG", "USDA", "UK_DBT", "UK_ONS")

files = {"null_contract": "null_contract", "route_agnostic": "route_agnostic", "rule_compiler": "rule_compiler",
         "luna_qa": "llm_qa_docs", "luna_v0_r0": "llm_compiler_r0", "luna_v0_r1": "llm_compiler_r1",
         "luna_v1_r0": "llm_compiler_v1_r0", "luna_v1_r1": "llm_compiler_v1_r1",
         "qwen_qa": "llm_qa_docs_qwen3-8b", "qwen_v0_r0": "llm_compiler_qwen3-8b_r0", "qwen_v0_r1": "llm_compiler_qwen3-8b_r1",
         "qwen_v1_r0": "llm_compiler_v1_qwen3-8b_r0", "qwen_v1_r1": "llm_compiler_v1_qwen3-8b_r1",
         "luna_qa_decomposed": "llm_qa_decomposed", "luna_qa_decomposed_v2": "llm_qa_decomposed_v2"}
P = {n: json.loads((D / f"preds_transfer_{f}.json").read_text(encoding="utf-8"))
     for n, f in files.items() if (D / f"preds_transfer_{f}.json").exists()}


def contested5(i):
    return (i["family"] == "USDA" and i["variant_dim"] == "purpose:trading_decision:1000") or \
           (i["family"] == "UK_ONS" and i["variant_dim"] == "route:ons_prerelease:0815" and i["record"]["market_sensitive"])


def contested8(i):
    return contested5(i) or (i["family"] == "UK_DBT" and i["variant_dim"] == "purpose:trading_decision:prev1500")


def acc(p, reg, sel=lambda i: True):
    s = [i for i in items if sel(i)]
    return sum(p[reg][i["id"]] == i["labels"][reg] for i in s) / len(s)


base = {i["base_id"]: i for i in items if i["variant_dim"] is None}
pairs = [(base[i["base_id"]], i) for i in items
         if (i["variant_dim"] or "").startswith(("route:", "purpose:")) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]


def kind(v):
    d = v["variant_dim"]
    return "route" if d.startswith("route:") else "purpose:" + d.split(":")[1]


out = {"n_contested8": sum(map(contested8, items)), "n_pairs": len(pairs), "systems": {}}
for n, p in P.items():
    r = {}
    for reg in ("strict", "practical"):
        r[f"{reg}_acc"] = round(acc(p, reg), 3)
        r[f"{reg}_acc_excl_contested8"] = round(acc(p, reg, lambda i: not contested8(i)), 3)
        per = {f: acc(p, reg, lambda i, f=f: i["family"] == f) for f in FAM}
        r[f"{reg}_per_provider"] = {f: round(v, 3) for f, v in per.items()}
        r[f"{reg}_provider_macro"] = round(sum(per.values()) / 4, 3)
        loo = [acc(p, reg, lambda i, f=f: i["family"] != f) for f in FAM]
        r[f"{reg}_leave_one_provider_out_range"] = [round(min(loo), 3), round(max(loo), 3)]
        r[f"{reg}_leave_one_provider_out"] = {f"without_{f}": round(x, 3) for f, x in zip(FAM, loo)}
    pk = defaultdict(lambda: [0, 0])
    for b, v in pairs:
        k = f"{v['family']}:{kind(v)}"
        pk[k][1] += 1
        pk[k][0] += all(p["practical"][x["id"]] == x["labels"]["practical"] for x in (b, v))
    r["practical_pairs_by_provider_kind"] = dict(sorted(pk.items()))
    out["systems"][n] = r

(ROOT / "experiments/analysis/results_robustness.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for n, r in out["systems"].items():
    print(f"{n:20s} S {r['strict_acc']:.3f} ex8 {r['strict_acc_excl_contested8']:.3f} macro {r['strict_provider_macro']:.3f} loo {r['strict_leave_one_provider_out_range']} | "
          f"P {r['practical_acc']:.3f} ex8 {r['practical_acc_excl_contested8']:.3f} macro {r['practical_provider_macro']:.3f} loo {r['practical_leave_one_provider_out_range']}")
print(out["n_contested8"], out["n_pairs"])
for n in ("luna_v1_r0", "luna_v1_r1", "qwen_v1_r0", "luna_qa", "route_agnostic"):
    if n in out["systems"]:
        print(n, out["systems"][n]["practical_pairs_by_provider_kind"])
