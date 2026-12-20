"""ROADMAP_V3 07 analysis (zero calls, DEVELOPMENT; D-057): QA_DECOMPOSED_V3 on transfer for gpt-6-luna and
deepseek-flash. Primary: model's own answer. Secondary: strong-Kleene combination of the model's part answers."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
from routepit.v2.provenance import stamp, write_result  # noqa: E402

T = ROOT / "experiments/transfer"
items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
lab = {i["id"]: i["labels"] for i in items}
base = {i["base_id"]: i for i in items if i["variant_dim"] is None}
pairs = [(base[i["base_id"]]["id"], i["id"]) for i in items if (i["variant_dim"] or "").startswith(("route:", "purpose:")) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]
VALID = ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED")


def kleene(parts):
    if any(p == "NO" for p in parts):
        return "UNAVAILABLE"
    if parts and all(p == "YES" for p in parts):
        return "AVAILABLE"
    return "UNRESOLVED"


def score(P, reg):
    return {"correct": sum(P[k] == lab[k][reg] for k in lab), "fs": sum(P[k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in lab),
            "invalid": sum(P[k] not in VALID for k in lab), "pairs": sum(P[a] == lab[a][reg] and P[b] == lab[b][reg] for a, b in pairs)}


out = {}
for name, tg in (("gpt-6-luna", ""), ("deepseek-flash", "_deepseek-flash")):
    raw = json.loads((T / f"raw_transfer_llm_qa_decomposed_v3{tg}.json").read_text(encoding="utf-8"))
    row = {}
    for reg in ("strict", "practical"):
        own = {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()}
        comb = {k: (kleene([str((v.get(p) or {}).get(reg, "")).upper() for p in ("access", "permission", "validity")]) if "error" not in v else "INVALID") for k, v in raw.items()}
        row[reg] = {"own": score(own, reg), "combined_parts": score(comb, reg), "own_vs_combined_disagree": sum(own[k] != comb[k] for k in lab),
                    "validity_NO": sum(str((v.get("validity") or {}).get(reg, "")).upper() == "NO" for v in raw.values())}
    out[name] = row
ref = {}
for nm, f in (("T3 direct luna", "llm_qa_docs"), ("T4 decomposed luna", "llm_qa_decomposed"), ("T5 decomposed v2 luna", "llm_qa_decomposed_v2"), ("T3 direct deepseek-flash", "llm_qa_docs_deepseek-flash")):
    d = json.loads((T / f"preds_transfer_{f}.json").read_text(encoding="utf-8"))
    ref[nm] = {reg: score(d[reg], reg) for reg in ("strict", "practical")}
for nm, f in (("T4 decomposed luna", "llm_qa_decomposed"), ("T5 decomposed v2 luna", "llm_qa_decomposed_v2")):
    raw = json.loads((T / f"raw_transfer_{f}.json").read_text(encoding="utf-8"))
    ref[nm]["validity_NO"] = {reg: sum(str((v.get("validity") or {}).get(reg, "")).upper() == "NO" for v in raw.values()) for reg in ("strict", "practical")}
write_result(ROOT / "experiments/v2/results_e07_decomposed_v3.json", {"note": "DEVELOPMENT; D-057; pairs of 26", "v3": out, "reference": ref},
             stamp("E07-decomposed-v3", "transfer", ["benchmarks/transfer/cases.jsonl"], model="mixed", prompt_id="QA_DECOMPOSED_V3"))
print(json.dumps({"v3": out, "reference": ref}, indent=1))

# Paired per-record bootstrap (same procedure as e1_paired_bootstrap.py): v2.1 compiler, no verifier, minus the
# same-model decomposed v3 answers.
import random  # noqa: E402
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
s = v2_splits.get("transfer")
recs = sorted({i["base_id"] for i in s.items})
boot = {}
for m, tg_raw in (("deepseek v2.1", "_deepseek-flash"), ("luna v2.1", "")):
    Q = json.loads((T / f"preds_transfer_llm_qa_decomposed_v3{tg_raw}.json").read_text(encoding="utf-8"))
    pfx, tg = S.MODELS[m]
    for r in (0, 1):
        P = S.answers(s, S.contracts(s, json.loads((ROOT / f"experiments/v2/{pfx}_transfer{tg}_r{r}.json").read_text(encoding="utf-8")), "none"))
        for reg in s.regimes:
            diff = {b: [0, 0] for b in recs}
            for i in s.items:
                g = i["labels"][reg]
                diff[i["base_id"]][0] += (P[reg][i["id"]] == g) - (Q[reg][i["id"]] == g)
                diff[i["base_id"]][1] += 1
            rng = random.Random(0)
            bs = sorted(sum(diff[b][0] for b in smp) / sum(diff[b][1] for b in smp) for smp in ([rng.choice(recs) for _ in recs] for _ in range(10000)))
            boot[f"{m} none r{r} {reg}"] = {"gain_questions": sum(v[0] for v in diff.values()), "gain": round(sum(v[0] for v in diff.values()) / len(s.items), 3),
                                           "ci95": [round(bs[250], 3), round(bs[9749], 3)]}
            print("compiler minus decomposed v3:", m, f"r{r}", reg, boot[f"{m} none r{r} {reg}"])
res = json.loads((ROOT / "experiments/v2/results_e07_decomposed_v3.json").read_text(encoding="utf-8"))
res["compiler_minus_decomposed_v3_bootstrap"] = boot
(ROOT / "experiments/v2/results_e07_decomposed_v3.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
