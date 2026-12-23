"""R4 W2 analysis (zero calls, DEVELOPMENT): false-safe counts pooled over the real-document splits (pilot, held-out,
transfer) per model and arm, using every stored v2 contract run and every stored direct run. Clopper-Pearson one-sided
95% upper bounds on the per-item rate and on the per-record rate (records with any false-safe call)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402


def ub(k, n):  # one-sided 95% Clopper-Pearson upper bound
    lo, hi = 0.0, 1.0
    from math import comb
    for _ in range(60):
        m = (lo + hi) / 2
        if sum(comb(n, i) * m**i * (1 - m)**(n - i) for i in range(k + 1)) > 0.05:
            lo = m
        else:
            hi = m
    return round(hi, 4)


DIRECT = {("luna v2.1", "pilot"): "experiments/llm/preds_pilot_llm_qa_docs.json",
          ("luna v2.1", "heldout"): "experiments/heldout/preds_heldout_llm_qa_docs.json",
          ("luna v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs.json",
          ("deepseek v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
          ("gemma v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json"}
out = {}
for m in ("deepseek v2.1", "luna v2.1", "gemma v2.1"):
    pfx, tg = S.MODELS[m]
    for split in ("pilot", "heldout", "transfer"):
        s = v2_splits.get(split)
        for r in (0, 1):
            f = ROOT / f"experiments/v2/{pfx}_{split}{tg}_r{r}.json"
            if not f.exists():
                continue
            specs = json.loads(f.read_text(encoding="utf-8"))
            for cfg in ("none", "full"):
                P = S.answers(s, S.contracts(s, specs, cfg))
                for reg in s.regimes:
                    fs = [i for i in s.items if P[reg][i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE"]
                    out.setdefault(f"{m} contract {cfg} {reg}", []).append({"split": split, "run": r, "n": len(s.items), "fs": len(fs),
                        "records": len({i["base_id"] for i in s.items}), "fs_records": len({i["base_id"] for i in fs})})
        key = (m, split)
        if key in DIRECT and (ROOT / DIRECT[key]).exists():
            Q = json.loads((ROOT / DIRECT[key]).read_text(encoding="utf-8"))
            for reg in s.regimes:
                fs = [i for i in s.items if Q[reg].get(i["id"]) == "AVAILABLE" and i["labels"][reg] != "AVAILABLE"]
                out.setdefault(f"{m} direct {reg}", []).append({"split": split, "run": 0, "n": len(s.items), "fs": len(fs),
                    "records": len({i["base_id"] for i in s.items}), "fs_records": len({i["base_id"] for i in fs})})
summary = {}
for k, rows in out.items():
    for r in sorted({x["run"] for x in rows}):
        rr = [x for x in rows if x["run"] == r]
        n, fs, R, fr = (sum(x[f] for x in rr) for f in ("n", "fs", "records", "fs_records"))
        summary[f"{k} run{r}"] = {"splits": [x["split"] for x in rr], "items": n, "fs": fs, "item_ub95": ub(fs, n),
                                  "records": R, "fs_records": fr, "record_ub95": ub(fr, R)}
        print(k, f"run{r}", summary[f"{k} run{r}"])
write_result(ROOT / "experiments/v2/results_r4_pooled_fs.json", {"note": "zero calls, DEVELOPMENT; pooled false-safe over real splits", "per_split": out, "pooled": summary},
             stamp("R4-W2-pooled-fs", "transfer", [], model="mixed", prompt_id="COMPILER_V2_1"))
