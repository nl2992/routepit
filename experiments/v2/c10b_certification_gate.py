"""ROADMAP_V3 10b (zero calls, DEVELOPMENT): effect of the certification gate (routepit.v2.certify) on every v2.1
contract: three models x five splits x two runs x two verifier arms. Frozen-arm answers are recomputed unchanged
and compared with the gated answers."""
import collections
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.certify import certify  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

out, why = {}, collections.Counter()
for split in ("pilot", "perturb", "perturb2", "transfer", "modality"):
    s = v2_splits.get(split)
    for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
        pfx, tg = S.MODELS[m]
        for cfg in ("none", "full"):
            for r in (0, 1):
                specs = json.loads((ROOT / f"experiments/v2/{pfx}_{split}{tg}_r{r}.json").read_text(encoding="utf-8"))
                C = S.contracts(s, specs, cfg)
                row = {}
                for reg in s.regimes:
                    st = collections.Counter()
                    for i in s.items:
                        q, g = i["query"], i["labels"][reg]
                        a, miss = certify(C[i["id"]], q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg))
                        base = "AVAILABLE" if miss else a.final
                        st["base_ok"] += base == g
                        st["gate_ok"] += a.final == g
                        st["base_fs"] += base == "AVAILABLE" and g != "AVAILABLE"
                        st["gate_fs"] += a.final == "AVAILABLE" and g != "AVAILABLE"
                        if miss:
                            st["downgraded"] += 1
                            st["downgraded_were_correct"] += g == "AVAILABLE"
                            for x in miss:
                                why[x.split(":")[0] + ":" + x.split(":")[1]] += 1
                    row[reg] = {"n": len(s.items), **st}
                out[f"{split} | {m} | {'no verifier' if cfg == 'none' else 'repair'} | r{r}"] = row
tot = collections.Counter()
for k, row in out.items():
    for reg, st in row.items():
        for x in ("downgraded", "downgraded_were_correct", "base_fs", "gate_fs"):
            tot[f"{reg}:{x}"] += st.get(x, 0)
write_result(ROOT / "experiments/v2/results_c10b_certification_gate.json",
             {"note": "zero calls, DEVELOPMENT; covers pilot, perturb, perturb2, transfer, modality (stamp split field is nominal); base = frozen-arm answer, gate = certified answer", "totals": dict(tot), "reasons": dict(why), "cells": out},
             stamp("C10b-certification-gate", "transfer", ["benchmarks/" + s_ + "/cases.jsonl" for s_ in ("pilot", "perturb", "perturb2", "transfer", "modality")], model="mixed", prompt_id="COMPILER_V2_1"))
print(dict(tot)); print(dict(why))
for k, row in out.items():
    s = "  ".join(f"{reg} {st['base_ok']}->{st['gate_ok']}/{st['n']} fs{st['base_fs']}->{st['gate_fs']} dg{st.get('downgraded', 0)}" for reg, st in row.items())
    if any(st.get("downgraded", 0) for st in row.values()):
        print(f"{k:42s} {s}")
