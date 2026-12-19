"""Transfer pair accuracy under strict and practical labels, by pair kind (ARIS run 3 round 3, D-039). Reads predictions only.
Also audits the decomposed v2 direct answers: validity values, and accuracy if the three parts are combined by the stated rule."""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "experiments/transfer"
it = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
base = {i["base_id"]: i for i in it if i["variant_dim"] is None}
pairs = [(base[i["base_id"]], i) for i in it
         if (i["variant_dim"] or "").startswith(("route:", "purpose:")) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]
names = ["null_contract", "rule_compiler", "always_unavailable", "scalar", "route_agnostic", "llm_qa_docs", "llm_qa_decomposed",
         "llm_qa_decomposed_v2", "llm_compiler_r0", "llm_compiler_r1", "llm_compiler_v1_r0", "llm_compiler_v1_r1",
         "llm_qa_docs_qwen3-8b", "llm_compiler_qwen3-8b_r0", "llm_compiler_qwen3-8b_r1",
         "llm_compiler_v1_qwen3-8b_r0", "llm_compiler_v1_qwen3-8b_r1"]
out = {"n_pairs": len(pairs), "systems": {}}
for n in names:
    p = json.loads((D / f"preds_transfer_{n}.json").read_text())
    row = {}
    for reg in ("strict", "practical"):
        ok = [all(p[reg][x["id"]] == x["labels"][reg] for x in (b, v)) for b, v in pairs]
        k = collections.defaultdict(lambda: [0, 0])
        for (b, v), o in zip(pairs, ok):
            d = v["variant_dim"]
            kk = "route" if d.startswith("route") else d.split(":")[1]
            k[kk][0] += o
            k[kk][1] += 1
        row[reg] = sum(ok)
        row[reg + "_by_kind"] = dict(k)
    out["systems"][n] = row


def comb(v, reg):
    parts = [(v.get(x) or {}).get(reg) for x in ("access", "permission", "validity")]
    return "AVAILABLE" if all(q == "YES" for q in parts) else ("UNAVAILABLE" if "NO" in parts else "UNRESOLVED")


audit = {}
p2 = [json.loads(l) for l in (ROOT / "benchmarks/perturb2/cases.jsonl").read_text(encoding="utf-8").splitlines()]
for name, f, items, regs in (("transfer", D / "raw_transfer_llm_qa_decomposed_v2.json", it, ("strict", "practical")),
                             ("perturb2_no_weekly", ROOT / "experiments/perturb/raw_perturb_p2_llm_qa_decomposed_v2_no_p4_weekly.json",
                              [i for i in p2 if i["template"] != "p4_weekly"], ("strict",))):
    raw = json.loads(f.read_text(encoding="utf-8"))
    a = {"validity_values": dict(collections.Counter(f"{reg}:{(raw[i['id']].get('validity') or {}).get(reg)}" for i in items for reg in regs))}
    for reg in regs:
        gold = (lambda i: i["labels"][reg]) if name == "transfer" else (lambda i: i["labels"]["doc"])
        a[f"{reg}_final_disagrees_with_parts"] = sum(comb(raw[i["id"]], reg) != raw[i["id"]].get(reg) for i in items)
        a[f"{reg}_parts_combined_correct"] = sum(comb(raw[i["id"]], reg) == gold(i) for i in items)
        a[f"{reg}_parts_combined_false_safe"] = sum(comb(raw[i["id"]], reg) == "AVAILABLE" and gold(i) != "AVAILABLE" for i in items)
    audit[name] = a
out["decomposed_v2_audit"] = audit
(ROOT / "experiments/analysis/results_pair_accuracy.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for n, r in out["systems"].items():
    print(f"{n:32s} strict {r['strict']:2d}/26 practical {r['practical']:2d}/26 {r['strict_by_kind']}")
print(json.dumps(audit, indent=1))
