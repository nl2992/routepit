"""D-138 evaluation (zero calls, DEVELOPMENT): gemma3:12b contracts vs its own direct answers on the held-out split.
Accuracy, false-safe, false certification per run and arm; paired record bootstrap (10,000, seed 0) of the gain;
exact McNemar on false-safe calls."""
import json, random, sys
from math import comb
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S, v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
h = v2_splits.get("heldout"); lab = {i["id"]: i["labels"] for i in h.items}; rec = {i["id"]: i["base_id"] for i in h.items}
pfx, tg = S.MODELS["gemma v2.1"]
D = json.loads((ROOT / "experiments/v2/results_r6_heldout_direct_gemma3-12b.json").read_text(encoding="utf-8"))["preds"]
def sc(P, g): return {"acc": round(sum(P[g][k] == lab[k][g] for k in lab) / len(lab), 3), "fs": sum(P[g][k] == "AVAILABLE" and lab[k][g] != "AVAILABLE" for k in lab),
                      "fc": sum(P[g][k] != "UNRESOLVED" and lab[k][g] == "UNRESOLVED" for k in lab)}
def boot(P, g):
    recs = sorted(set(rec.values())); by = {r: [k for k in lab if rec[k] == r] for r in recs}; rng = random.Random(0); ds = []
    for _ in range(10000):
        ks = [k for r in (rng.choice(recs) for _ in recs) for k in by[r]]
        ds.append(sum((P[g][k] == lab[k][g]) - (D[g][k] == lab[k][g]) for k in ks) / len(ks))
    ds.sort(); return [round(ds[249], 3), round(ds[9749], 3)]
def mcn(P, g):
    b = sum(D[g][k] == "AVAILABLE" != lab[k][g] and not (P[g][k] == "AVAILABLE" != lab[k][g]) for k in lab)
    c = sum(P[g][k] == "AVAILABLE" != lab[k][g] and not (D[g][k] == "AVAILABLE" != lab[k][g]) for k in lab)
    n = b + c; p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2**n)
    return {"direct_only": b, "contract_only": c, "p": p}
out = {"direct": {g: sc(D, g) for g in h.regimes}, "records": len(set(rec.values()))}
for cfg in ("none", "full"):
    for r in (0, 1):
        P = S.answers(h, S.contracts(h, json.loads((ROOT / f"experiments/v2/{pfx}_heldout{tg}_r{r}.json").read_text(encoding="utf-8")), cfg))
        out[f"{cfg} r{r}"] = {g: {**sc(P, g), "gain_ci95": boot(P, g), "gain": round((sum(P[g][k] == lab[k][g] for k in lab) - sum(D[g][k] == lab[k][g] for k in lab)) / len(lab), 3), "mcnemar_fs": mcn(P, g)} for g in h.regimes}
print(json.dumps(out, indent=1))
write_result(ROOT / "experiments/v2/results_r6_heldout_gemma.json", {"note": "D-138 evaluation; zero calls; DEVELOPMENT", **out}, stamp("R6-W1-heldout-gemma", "heldout", [], model="gemma3:12b", prompt_id="COMPILER_V2_1"))
