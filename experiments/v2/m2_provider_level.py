"""ROADMAP_V3 M2 (zero calls, DEVELOPMENT): provider-level paired comparisons on the transfer split (4 providers),
leave-one-provider-out gains, and per-template spread of the compilers on the synthetic splits. Accuracy, false-safe
and unresolved coverage are reported together."""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

s = v2_splits.get("transfer")
fam = {i["id"]: i["family"] for i in s.items}
lab = {i["id"]: i["labels"] for i in s.items}
provs = sorted(set(fam.values()))
sysP = {}
for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
    pfx, tg = S.MODELS[m]
    for cfg, arm in (("none", "no verifier"), ("full", "repair")):
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/{pfx}_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            sysP[f"{m} {arm} r{r}"] = S.answers(s, S.contracts(s, specs, cfg))
for name, f in (("direct QA luna", "llm_qa_docs"), ("direct QA deepseek-flash", "llm_qa_docs_deepseek-flash"), ("direct QA gemma3:12b", "llm_qa_docs_gemma3-12b")):
    sysP[name] = json.loads((ROOT / f"experiments/transfer/preds_transfer_{f}.json").read_text(encoding="utf-8"))


def cell(p, reg, ids):
    n = len(ids)
    return {"n": n, "correct": sum(p[k] == lab[k][reg] for k in ids), "fs": sum(p[k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in ids),
            "unresolved": sum(p[k] == "UNRESOLVED" for k in ids)}


per = {name: {reg: {pv: cell(P[reg], reg, [k for k in fam if fam[k] == pv]) for pv in provs} for reg in ("strict", "practical")} for name, P in sysP.items()}
PAIRS = [(f"{m} {arm} r{r}", f"direct QA {q}") for m, q in (("deepseek v2.1", "deepseek-flash"), ("luna v2.1", "luna"), ("gemma v2.1", "gemma3:12b"))
         for arm in ("no verifier", "repair") for r in (0, 1)]
gains = {}
for a, b in PAIRS:
    g = {}
    for reg in ("strict", "practical"):
        acc = {pv: (per[a][reg][pv]["correct"] - per[b][reg][pv]["correct"]) / per[a][reg][pv]["n"] for pv in provs}
        tot = lambda drop: sum(per[a][reg][pv]["correct"] - per[b][reg][pv]["correct"] for pv in provs if pv != drop) / sum(per[a][reg][pv]["n"] for pv in provs if pv != drop)
        g[reg] = {"per_provider_gain": {pv: round(v, 3) for pv, v in acc.items()}, "provider_macro_gain": round(sum(acc.values()) / len(provs), 3),
                  "providers_positive": sum(v > 0 for v in acc.values()), "providers_negative": sum(v < 0 for v in acc.values()),
                  "pooled_gain": round(tot(None), 3), "leave_one_provider_out": {pv: round(tot(pv), 3) for pv in provs}}
    gains[f"{a} - {b}"] = g
# per-template spread on synthetic splits
tmpl = {}
for split in ("perturb", "perturb2", "modality"):
    sp = v2_splits.get(split)
    for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
        pfx, tg = S.MODELS[m]
        for cfg in ("none", "full"):
            accs = collections.defaultdict(list)
            for r in (0, 1):
                specs = json.loads((ROOT / f"experiments/v2/{pfx}_{split}{tg}_r{r}.json").read_text(encoding="utf-8"))
                P = S.answers(sp, S.contracts(sp, specs, cfg))
                for reg in sp.regimes:
                    by = collections.defaultdict(list)
                    for i in sp.items:
                        by[i["template"]].append(P[reg][i["id"]] == i["labels"][reg])
                    for t, v in by.items():
                        accs[t].append(sum(v) / len(v))
            mean = {t: round(sum(v) / len(v), 3) for t, v in accs.items()}
            tmpl[f"{split} | {m} | {cfg}"] = {"per_template_acc": mean, "min": min(mean.values()), "max": max(mean.values())}
write_result(ROOT / "experiments/v2/results_m2_provider_level.json", {"note": "zero calls, DEVELOPMENT; transfer providers: " + ", ".join(provs),
             "per_provider": per, "compiler_minus_same_model_direct": gains, "per_template": tmpl},
             stamp("M2-provider-level", "transfer", ["benchmarks/transfer/cases.jsonl"], model="mixed", prompt_id="COMPILER_V2_1"))
print("providers", provs, {pv: sum(fam[k] == pv for k in fam) for pv in provs})
for k, g in gains.items():
    for reg in ("strict", "practical"):
        x = g[reg]
        print(f"{k:52s} {reg:9s} pooled {x['pooled_gain']:+.3f} macro {x['provider_macro_gain']:+.3f} +{x['providers_positive']}/-{x['providers_negative']} "
              f"per {x['per_provider_gain']} LOPO {min(x['leave_one_provider_out'].values()):+.3f}..{max(x['leave_one_provider_out'].values()):+.3f}")
for k, v in tmpl.items():
    print(k, v["min"], v["max"])
