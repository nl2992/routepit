"""ROADMAP_V3 29/30/31 (zero calls, DEVELOPMENT): oracle ablations on the frozen v2.1 contracts of all three models,
transfer split. goldA+predP = reference access timing with predicted policies; predA+goldP = predicted timing with
reference policies; gold = reference contract (B6b gate: reproduces every label). Arms: none and repair."""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b6b_transfer_oracle as G  # noqa: E402
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from b6_oracle_ablations import swap  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

s = v2_splits.get("transfer")
lab = {i["id"]: i["labels"] for i in s.items}
gold = {i["id"]: from_v1(G.gold_contract(i)) for i in s.items}
out = {}
for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
    pfx, tg = S.MODELS[m]
    for cfg in ("none", "full"):
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/{pfx}_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            C = S.contracts(s, specs, cfg)
            conds = {"pred": lambda k: C[k], "goldA+predP": lambda k: swap(C[k], gold[k], True),
                     "predA+goldP": lambda k: swap(C[k], gold[k], False), "gold": lambda k: gold[k]}
            row = {}
            for c, fn in conds.items():
                P = {reg: {} for reg in s.regimes}
                for i in s.items:
                    q = i["query"]; con = fn(i["id"])
                    for reg in s.regimes:
                        P[reg][i["id"]] = resolve(con, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final
                for reg in s.regimes:
                    p = P[reg]
                    acc = sum(p[k] == lab[k][reg] for k in p) / len(p)
                    fs = sum(p[k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in p) / len(p)
                    pr = sum(p[a] == lab[a][reg] and p[b] == lab[b][reg] for a, b, _ in G.pairs)
                    pp = sum(p[a] == lab[a][reg] and p[b] == lab[b][reg] for a, b, kd in G.pairs if kd == "purpose")
                    row[f"{reg}:{c}"] = {"correct": sum(p[k] == lab[k][reg] for k in p), "acc": round(acc, 3), "fs": round(fs, 3), "pairs": pr, "purpose_pairs": pp}
            key = f"{m} {cfg} r{r}"; out[key] = row
            print(key, " | ".join(f"{k} {v['correct']}/95 fs{v['fs']} p{v['pairs']} pp{v['purpose_pairs']}" for k, v in row.items() if k.startswith("strict")))
write_result(ROOT / "experiments/v2/results_o1_oracles_v2.json", {"note": "zero calls, DEVELOPMENT; v2.1 contracts x reference parts; pairs of 26, purpose pairs of 12", "results": out},
             stamp("O1-oracles-v2", "transfer", ["benchmarks/transfer/cases.jsonl"], model="mixed", prompt_id="COMPILER_V2_1"))
