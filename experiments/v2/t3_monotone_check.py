"""ROADMAP_V3 T3 (zero calls): Proposition 3(b) checked on every stored v2.1 contract. For each question, evaluate
the contract at a dense grid of decision times (cutoff -3 days .. +3 days, 15-minute steps) and count answer
sequences that are not monotone along UNAVAILABLE < UNRESOLVED < AVAILABLE, and contracts that break the
proposition's condition (prohibition start time or permit end time)."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

ORD = {"UNAVAILABLE": 0, "UNRESOLVED": 1, "AVAILABLE": 2}
GRID = [timedelta(minutes=15 * k) for k in range(-288, 289)]
out, seen = {}, set()
for split in ("pilot", "perturb", "perturb2", "transfer", "modality"):
    s = v2_splits.get(split)
    for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
        pfx, tg = S.MODELS[m]
        for cfg in ("none", "full"):
            for r in (0, 1):
                specs = json.loads((ROOT / f"experiments/v2/{pfx}_{split}{tg}_r{r}.json").read_text(encoding="utf-8"))
                C = S.contracts(s, specs, cfg)
                st = {"questions": 0, "non_monotone": 0, "max_changes": 0, "condition_broken": 0, "non_monotone_with_condition": 0}
                for i in s.items:
                    c, q = C[i["id"]], i["query"]
                    t0 = datetime.fromisoformat(q["cutoff"])
                    broken = any((p.effect == "prohibit" and p.active_from is not None) or (p.effect == "permit" and p.active_until is not None) for p in c.policies)
                    for reg in s.regimes:
                        seq = [ORD[resolve(c, q["route"], q["recipient"], q["purpose"], t0 + d, s.assumption(i, reg)).final] for d in GRID]
                        ch = sum(a != b for a, b in zip(seq, seq[1:]))
                        nm = any(b < a for a, b in zip(seq, seq[1:]))
                        st["questions"] += 1
                        st["non_monotone"] += nm
                        st["condition_broken"] += broken
                        st["non_monotone_with_condition"] += nm and not broken
                        st["max_changes"] = max(st["max_changes"], ch)
                out[f"{split} | {m} | {cfg} | r{r}"] = st
tot = {k: sum(v[k] for v in out.values()) for k in ("questions", "non_monotone", "condition_broken", "non_monotone_with_condition")}
write_result(ROOT / "experiments/v2/results_t3_monotone_check.json", {"note": "zero calls; question = item x regime; grid 577 times", "totals": tot, "cells": out},
             stamp("T3-monotone-check", "transfer", [f"benchmarks/{x}/cases.jsonl" for x in ("pilot", "perturb", "perturb2", "transfer", "modality")], model="mixed", prompt_id="COMPILER_V2_1"))
print(tot)
for k, v in out.items():
    if v["non_monotone"] or v["condition_broken"]:
        print(k, v)
