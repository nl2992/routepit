"""ROADMAP_V3 06b analysis (zero calls, DEVELOPMENT): variant-coded vs neutral document headers (D-056). Same
scoring as S1: v2.1 contracts, verifier arms none and repair; perturbation and modality sets."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

RUNS = {"deepseek-flash": ("_deepseek-flash", (0, 1)), "gpt-6-luna": ("", (0,))}
out = {}
for split in ("perturb", "perturb2", "modality"):
    s = v2_splits.get(split)
    lab = {i["id"]: i["labels"]["doc"] for i in s.items}
    pairs = [(i, j) for i in s.items for j in s.items if i["id"] < j["id"] and i["base_id"] == j["base_id"] and i.get("query_id") == j.get("query_id")
             and i["doc_id"] != j["doc_id"] and lab[i["id"]] != lab[j["id"]]]
    for m, (tg, runs) in RUNS.items():
        for cfg in ("none", "full"):
            for r in runs:
                row = {}
                for hdr, sfx in (("coded", ""), ("neutral", "_neutral")):
                    f = ROOT / f"experiments/v2/specs_v21_{split}{tg}{sfx}_r{r}.json"
                    P = S.answers(s, S.contracts(s, json.loads(f.read_text(encoding="utf-8")), cfg))["doc"]
                    row[hdr] = {"correct": sum(P[k] == lab[k] for k in P), "n": len(P),
                                "fs": sum(P[k] == "AVAILABLE" and lab[k] != "AVAILABLE" for k in P),
                                "doc_pairs_both_right": sum(P[a["id"]] == lab[a["id"]] and P[b["id"]] == lab[b["id"]] for a, b in pairs), "doc_pairs": len(pairs)}
                    row[hdr]["_P"] = P
                row["answers_changed"] = sum(row["coded"]["_P"][k] != row["neutral"]["_P"][k] for k in lab)
                for h in ("coded", "neutral"):
                    row[h].pop("_P")
                out[f"{split} | {m} | {'no verifier' if cfg == 'none' else 'repair'} | r{r}"] = row
write_result(ROOT / "experiments/v2/results_e06b_neutral_compare.json", {"note": "DEVELOPMENT; D-056; coded = original runs with variant-naming headers", "cells": out},
             stamp("E06b-neutral-headers", "perturb", [f"benchmarks/{x}/cases.jsonl" for x in ("perturb", "perturb2", "modality")], model="mixed", prompt_id="COMPILER_V2_1"))
for k, v in out.items():
    c, n = v["coded"], v["neutral"]
    print(f"{k:42s} coded {c['correct']}/{c['n']} fs{c['fs']} dp{c['doc_pairs_both_right']}/{c['doc_pairs']}  neutral {n['correct']}/{n['n']} fs{n['fs']} dp{n['doc_pairs_both_right']}  changed {v['answers_changed']}")
