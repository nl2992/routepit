"""Transfer split breakdowns (D-028): per provider, FR weekday vs weekend/holiday, swap pairs, H7-induced false-safes,
per-record descriptive gains. Reads predictions only; no model calls."""
import json, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/transfer")); sys.argv = [sys.argv[0]]
import run_transfer as T  # noqa: E402
from routepit.resolution.resolver import Assumption, resolve  # noqa: E402

D = ROOT / "experiments/transfer"
items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
ids = {i["id"]: i for i in items}
P = {n: json.loads((D / f"preds_transfer_{n}.json").read_text()) for n in ("null_contract", "route_agnostic", "always_unavailable", "rule_compiler", "llm_qa_docs")}
for v, sfx in (("v0", ""), ("v1", "_v1")):
    for r in (0, 1):
        P[f"{v}_r{r}"] = json.loads((D / f"preds_transfer_llm_compiler{sfx}_r{r}.json").read_text())
FR_WEEKEND = {"fedreg_02", "fedreg_03", "fedreg_04"}  # Monday, after Christmas, after MLK Day


def acc(pred, reg, sel):
    s = [i for i in items if sel(i)]
    return round(sum(pred[reg][i["id"]] == i["labels"][reg] for i in s) / len(s), 3), len(s)


out = {"per_provider": {}, "fr_split": {}, "swap_detail": {}, "h7_false_safe": {}, "record_gains": {}}
for n, p in P.items():
    out["per_provider"][n] = {reg: {f: acc(p, reg, lambda i, f=f: i["family"] == f)[0] for f in ("FEDREG", "USDA", "UK_DBT", "UK_ONS")} for reg in ("strict", "practical")}
    out["fr_split"][n] = {reg: {"weekday": acc(p, reg, lambda i: i["base_id"] == "fedreg_01"), "weekend_holiday": acc(p, reg, lambda i: i["base_id"] in FR_WEEKEND)} for reg in ("strict", "practical")}

# swap pairs: which kind (route / purpose) the systems get right on both items, practical
from routepit.evaluation.metrics import swap_pairs  # noqa: E402
pairs = swap_pairs(items)
for n, p in P.items():
    d = defaultdict(lambda: [0, 0])
    for b, v in pairs:
        k = v["variant_dim"].split(":")[0] + ":" + b["family"]
        d[k][1] += 1
        d[k][0] += all(p["practical"][x["id"]] == x["labels"]["practical"] for x in (b, v))
    out["swap_detail"][n] = dict(d)

# H7-induced false-safes: re-resolve compiler contracts without H7's route tolerance
for v, sfx in (("v0", ""), ("v1", "_v1")):
    for r in (0, 1):
        specs = json.loads((D / f"specs_transfer_llm_compiler{sfx}_r{r}.json").read_text(encoding="utf-8"))
        fs_all, fs_noh7, by = [], [], defaultdict(int)
        for i in items:
            g = i["labels"]["practical"]
            if P[f"{v}_r{r}"]["practical"][i["id"]] == "AVAILABLE" and g != "AVAILABLE":
                fs_all.append(i["id"])
                c = T.llm_contract(i, specs[i["query"]["route"]], v)
                a = T.assumption_for(i)
                a2 = Assumption(a.name, a.bound) if a is not None else None
                q = i["query"]
                if resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), a2) == "AVAILABLE":
                    fs_noh7.append(i["id"])
        out["h7_false_safe"][f"{v}_r{r}"] = {"practical_false_safe": fs_all, "still_false_safe_without_H7": fs_noh7}
        sfs = [i["id"] for i in items if P[f"{v}_r{r}"]["strict"][i["id"]] == "AVAILABLE" and i["labels"]["strict"] != "AVAILABLE"]
        out["h7_false_safe"][f"{v}_r{r}"]["strict_false_safe"] = sfs

# per-record accuracy gain over direct QA (descriptive), bootstrap over records
rng = random.Random(0)
recs = sorted({i["base_id"] for i in items})
for n in ("v0_r0", "v0_r1", "v1_r0", "v1_r1", "route_agnostic", "null_contract"):
    for reg in ("strict", "practical"):
        g = []
        for b in recs:
            s = [i for i in items if i["base_id"] == b]
            a1 = sum(P[n][reg][i["id"]] == i["labels"][reg] for i in s) / len(s)
            a0 = sum(P["llm_qa_docs"][reg][i["id"]] == i["labels"][reg] for i in s) / len(s)
            g.append(a1 - a0)
        boots = sorted(sum(rng.choice(g) for _ in g) / len(g) for _ in range(10000))
        out["record_gains"][f"{n}:{reg}"] = {"better": sum(x > 0 for x in g), "worse": sum(x < 0 for x in g), "n_records": len(g),
                                             "mean_gain": round(sum(g) / len(g), 3), "ci95_descriptive": [round(boots[249], 3), round(boots[9749], 3)]}
(ROOT / "experiments/analysis/results_transfer_analysis.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out["per_provider"], indent=0)); print(json.dumps(out["fr_split"])); print(json.dumps(out["swap_detail"]))
print(json.dumps({k: {kk: len(vv) for kk, vv in v.items()} for k, v in out["h7_false_safe"].items()}))
print(json.dumps(out["record_gains"]))
