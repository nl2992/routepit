"""ROADMAP_V3 21 analysis (zero calls, DEVELOPMENT; D-059): deterministic repair vs model repair + deterministic repair."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from r21_model_repair import flagged  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

out = {}
for m, tg in (("gpt-6-luna", ""), ("gemma3:12b", "_gemma3-12b")):
    for sp in ("pilot", "transfer", "perturb", "perturb2", "modality"):
        s = v2_splits.get(sp)
        units = {u["unit_id"]: u for u in s.units()}
        for r in (0, 1):
            f0 = ROOT / f"experiments/v2/specs_v21_{sp}{tg}_r{r}.json"
            f1 = ROOT / f"experiments/v2/specs_v21_{sp}{tg}_mrepair_r{r}.json"
            if not f1.exists():
                continue
            sp0, sp1 = (json.loads(x.read_text(encoding="utf-8")) for x in (f0, f1))
            row = {"flags_before": len(flagged(s, sp0, units)), "flags_after": len(flagged(s, sp1, units))}
            for name, specs in (("det_repair", sp0), ("model_plus_det_repair", sp1)):
                P = S.answers(s, S.contracts(s, specs, "full"))
                row[name] = {reg: {"correct": sum(P[reg][i["id"]] == i["labels"][reg] for i in s.items), "n": len(s.items),
                                   "fs": sum(P[reg][i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE" for i in s.items)} for reg in s.regimes}
                row[name + "_P"] = P
            row["answers_changed"] = sum(row["det_repair_P"][reg][i["id"]] != row["model_plus_det_repair_P"][reg][i["id"]] for reg in s.regimes for i in s.items)
            del row["det_repair_P"], row["model_plus_det_repair_P"]
            out[f"{m} | {sp} | r{r}"] = row
            print(f"{m} {sp} r{r}", json.dumps(row))
write_result(ROOT / "experiments/v2/results_r21_model_repair.json", {"note": "DEVELOPMENT; D-059; post-freeze arm", "cells": out},
             stamp("R21-model-repair", "transfer", [], model="mixed", prompt_id="COMPILER_V2_1+REPAIR"))
