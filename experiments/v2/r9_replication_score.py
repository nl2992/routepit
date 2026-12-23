"""D-140 scoring (zero calls, DEVELOPMENT): registered open-weight replication on transfer + held-out.
P1: contracts in reject and repair arms make 0 false-safe calls at labelled times, transfer and held-out, every model and run.
P2: each model's direct answers make >=1 practical false-safe call on transfer (qwen3:8b: stored D-033 file, not pre-registered).
P3: for the 3-4B models, unverified (none) contracts make false-safe calls that the verifier removes.
Per model, split, run and arm: accuracy, false-safe (FS), false certification (FC), distinct FS items, share of answers
identical to the null contract; exact McNemar on FS (contract vs own direct); held-out record bootstrap vs null contract.
Stamp split is "transfer" by repository convention for multi-split files (as r7_mcnemar_fs.py); both splits are scored."""
import json, random, sys
from math import comb
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S, v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

MODELS = {"qwen3:8b": ("qwen3-8b", 8), "qwen3.5:4b": ("qwen35-4b", 4), "phi4-mini": ("phi4-mini", 3.8), "llama3.2:3b": ("llama32-3b", 3)}
SPL = {n: v2_splits.get(n) for n in ("transfer", "heldout")}
LAB = {n: {i["id"]: i["labels"] for i in s.items} for n, s in SPL.items()}
REC = {n: {i["id"]: i["base_id"] for i in s.items} for n, s in SPL.items()}
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
import routepit.v2.verify as VF  # noqa: E402


def contracts(s, specs, cfg):
    """As s1_salvage.contracts, but cfg in none/reject/full selects the verifier MODE (s1_salvage always repairs)."""
    if cfg != "reject":
        return S.contracts(s, specs, "full" if cfg == "full" else "none")
    units = {u["unit_id"]: u for u in s.units()}; out = {}
    for i in s.items:
        base, pub = s.base(i); unit = s.item_unit(i)
        if unit is None:
            out[i["id"]] = base; continue
        sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
        tz, cal = s.ctx(i)
        c = compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
        out[i["id"]] = VF.verify(c, "reject", s.store, units[unit]["docs"]).contract
    return out


NULL = {n: S.answers(s, S.contracts(s, {}, "none")) for n, s in SPL.items()}


def fsset(P, n, g):
    return {k for k in LAB[n] if P[g][k] == "AVAILABLE" and LAB[n][k][g] != "AVAILABLE"}


def sc(P, n, g):
    lab = LAB[n]
    return {"acc": round(sum(P[g][k] == lab[k][g] for k in lab) / len(lab), 3), "fs": len(fsset(P, n, g)),
            "fc": sum(P[g][k] != "UNRESOLVED" and lab[k][g] == "UNRESOLVED" for k in lab),
            "fs_items": sorted(fsset(P, n, g)),
            "same_as_null": round(sum(P[g][k] == NULL[n][g][k] for k in lab) / len(lab), 3)}


def mcn(P, D, n, g):
    a, b = fsset(D, n, g), fsset(P, n, g)
    x, y = len(a - b), len(b - a); m = x + y
    p = 1.0 if m == 0 else min(1.0, 2 * sum(comb(m, i) for i in range(min(x, y) + 1)) / 2**m)
    return {"direct_only": x, "contract_only": y, "p": round(p, 6)}


def boot_vs_null(P, n, g):
    lab, rec = LAB[n], REC[n]; recs = sorted(set(rec.values())); by = {r: [k for k in lab if rec[k] == r] for r in recs}
    rng = random.Random(0); ds = []
    for _ in range(10000):
        ks = [k for r in (rng.choice(recs) for _ in recs) for k in by[r]]
        ds.append(sum((P[g][k] == lab[k][g]) - (NULL[n][g][k] == lab[k][g]) for k in ks) / len(ks))
    ds.sort(); return [round(ds[249], 3), round(ds[9749], 3)]


def direct(tag, n):
    if n == "transfer":
        return json.loads((ROOT / f"experiments/transfer/preds_transfer_llm_qa_docs_{tag}.json").read_text(encoding="utf-8"))
    return json.loads((ROOT / f"experiments/v2/results_r6_heldout_direct_{tag}.json").read_text(encoding="utf-8"))["preds"]


out = {"note": "D-140 scoring; zero calls; DEVELOPMENT; splits transfer + heldout", "null": {n: {g: sc(NULL[n], n, g) for g in s.regimes} for n, s in SPL.items()}, "models": {}}
for m, (tag, size) in MODELS.items():
    R = {"size_b": size, "splits": {}}
    for n, s in SPL.items():
        D = direct(tag, n)
        row = {"direct": {g: sc(D, n, g) for g in s.regimes}, "runs": {}}
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/specs_v21_{n}_{tag}_r{r}.json").read_text(encoding="utf-8"))
            x = {"parse_errors": sum(1 for v in specs.values() if isinstance(v, dict) and "parse_error" in v), "units": len(specs)}
            for cfg in ("none", "reject", "full"):
                P = S.answers(s, contracts(s, specs, cfg))
                x[cfg] = {g: {**sc(P, n, g), "mcnemar_fs_vs_direct": mcn(P, D, n, g)} for g in s.regimes}
                if n == "heldout" and cfg == "full":
                    for g in s.regimes:
                        x[cfg][g]["gain_vs_null_ci95"] = boot_vs_null(P, n, g)
            row["runs"][f"r{r}"] = x
        R["splits"][n] = row
    cells = [(n, r, g) for n in SPL for r in ("r0", "r1") for g in SPL[n].regimes]
    per_arm = {cfg: {f"{n}/{r}/{g}": R["splits"][n]["runs"][r][cfg][g]["fs"] for n, r, g in cells} for cfg in ("none", "reject", "full")}
    distinct_checked = sorted({(r, k) for n, r, g in cells for cfg in ("reject", "full") for k in R["splits"][n]["runs"][r][cfg][g]["fs_items"]})
    R["fs_per_arm"] = per_arm
    R["P1"] = {"checked_fs_distinct_run_items": len(distinct_checked), "items": [f"{r}:{k}" for r, k in distinct_checked],
               "confirmed": not distinct_checked}
    R["P2"] = {"transfer_direct_practical_fs": R["splits"]["transfer"]["direct"]["practical"]["fs"],
               "confirmed": R["splits"]["transfer"]["direct"]["practical"]["fs"] >= 1, "preregistered": m != "qwen3:8b"}
    none_tot, full_tot = sum(per_arm["none"].values()), sum(per_arm["full"].values())
    R["P3"] = ({"none_fs_sum": none_tot, "full_fs_sum": full_tot, "reject_fs_sum": sum(per_arm["reject"].values()),
                "confirmed": none_tot > full_tot and full_tot == 0 and sum(per_arm["reject"].values()) == 0}
               if size <= 4 else {"registered": False, "none_fs_sum": none_tot, "full_fs_sum": full_tot})
    out["models"][m] = R
print(json.dumps({m: {k: R[k] for k in ("P1", "P2", "P3")} for m, R in out["models"].items()}, indent=1))
write_result(ROOT / "experiments/v2/results_r9_replication.json", out,
             stamp("R7-replication-score", "transfer", [], model="+".join(MODELS), prompt_id="COMPILER_V2_1"))
