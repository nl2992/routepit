"""ROADMAP_V3 13b (zero calls, DEVELOPMENT): recompile every v2.1 contract with policy route scope = own route
(listed) or unspecified, and compare answers with the frozen default (all_with_evidence)."""
import functools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2 import compiler_v2  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

SPLITS = ("pilot", "perturb", "perturb2", "transfer", "modality")
out = {}
for split in SPLITS:
    s = v2_splits.get(split)
    for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
        pfx, tg = S.MODELS[m]
        for cfg in ("none", "full"):
            for r in (0, 1):
                specs = json.loads((ROOT / f"experiments/v2/{pfx}_{split}{tg}_r{r}.json").read_text(encoding="utf-8"))
                ans = {}
                for scope in (None, "own", "unspecified"):
                    S.compile_contract = functools.partial(compiler_v2.compile_contract, policy_route_scope=scope)
                    ans[str(scope)] = S.answers(s, S.contracts(s, specs, cfg))
                row = {}
                for reg in s.regimes:
                    lab = {i["id"]: i["labels"][reg] for i in s.items}
                    for sc in ("None", "own", "unspecified"):
                        p = ans[sc][reg]
                        row[f"{reg}:{sc}"] = {"correct": sum(p[k] == lab[k] for k in p), "fs": sum(p[k] == "AVAILABLE" and lab[k] != "AVAILABLE" for k in p),
                                              "changed_vs_default": sum(p[k] != ans["None"][reg][k] for k in p)}
                out[f"{split} | {m} | {cfg} | r{r}"] = row
S.compile_contract = compiler_v2.compile_contract
changed = {sc: sum(v[f"{reg}:{sc}"]["changed_vs_default"] for v in out.values() for reg in ("strict", "practical", "doc") if f"{reg}:{sc}" in v) for sc in ("own", "unspecified")}
write_result(ROOT / "experiments/v2/results_r13b_policy_route_scope.json",
             {"note": "zero calls, DEVELOPMENT; five splits (stamp split field nominal); answers changed vs frozen default", "changed_total": changed, "cells": out},
             stamp("R13b-policy-route-scope", "transfer", [f"benchmarks/{x}/cases.jsonl" for x in SPLITS], model="mixed", prompt_id="COMPILER_V2_1"))
print("answers changed vs default:", changed)
for k, v in out.items():
    d = {kk: vv for kk, vv in v.items() if vv["changed_vs_default"]}
    if d:
        print(k, d)
