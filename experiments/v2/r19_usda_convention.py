"""R19 (zero model calls, DEVELOPMENT): the unlabelled grid and the labelled transfer split under both readings of
convention 4 for the USDA lock-up. Reading A: the reference contracts as they are (lower bound only). Reading B:
"on the morning of release" treated as a date with no time, so the lock-up possession claim is bounded above by the
next local midnight. The variant is built here from a copy of the reference contract; no reference file or label is
edited. Gold under B = adjudicated labels with only the reference's own A-to-B answer flips overlaid."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import p14_replay as P  # noqa: E402  (main is guarded)
from routepit.v2.contract_v2 import ContractV2  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

V = ROOT / "experiments/v2"
ROUTE = "usda_wasde_lockup"


def lockup_date_only(c):
    d = c.model_dump(mode="python")
    hit = 0
    for r in d["routes"]:
        tc = r["possession"]
        if r["route_id"] == ROUTE:
            lo = tc["lower"]
            assert tc["modality"] == "typical" and lo.hour == 0 and lo.minute == 0, tc
            tc.update(modality="guaranteed_window", upper=lo + timedelta(days=1))
            hit += 1
    return ContractV2.model_validate(d), hit


def main():
    s = P.v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    base = [i for i in s.items if i["variant_dim"] is None]
    ref_a = {i["id"]: P.from_v1(P.G.gold_contract(i)) for i in s.items}
    ref_b, hits = {}, 0
    for k, c in ref_a.items():
        ref_b[k], h = lockup_date_only(c)
        hits += h
    assert hits

    def res(c, i, reg, t=None):
        q = i["query"]
        return resolve(c, q["route"], q["recipient"], q["purpose"], t or datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final

    labelled = {}
    for reg in s.regimes:
        a = {i["id"]: res(ref_a[i["id"]], i, reg) for i in s.items}
        b = {i["id"]: res(ref_b[i["id"]], i, reg) for i in s.items}
        labelled[reg] = {"reference_A_matches_adjudicated": sum(a[i["id"]] == i["labels"][reg] for i in s.items),
                         "reference_B_matches_adjudicated": sum(b[i["id"]] == i["labels"][reg] for i in s.items),
                         "n": len(s.items), "flips_A_to_B": [k for k in a if a[k] != b[k]],
                         "reference_mismatches": [{"id": i["id"], "base_item": i["variant_dim"] is None, "reference": a[i["id"]], "label": i["labels"][reg]}
                                                  for i in s.items if a[i["id"]] != i["labels"][reg]]}

    qa = json.loads((V / "raw_t3b_grid_deepseek-flash.json").read_text(encoding="utf-8"))
    contracts = {}
    for name, tg, mode in (("deepseek-flash contracts none", "_deepseek-flash", "none"), ("deepseek-flash contracts repair", "_deepseek-flash", "repair_core"),
                           ("gpt-6-luna contracts repair", "", "repair")):
        for r in (0, 1):
            specs = json.loads((V / f"specs_v21_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            C = {}
            for i in base:
                b, pub = s.base(i)
                unit = s.item_unit(i)
                tz, cal = s.ctx(i)
                sp = specs.get(unit, {})
                sp = {} if "parse_error" in sp else sp
                C[i["id"]] = P.verify(P.compile_contract(sp, b, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub), mode, s.store, units[unit]["docs"]).contract
            contracts[f"{name} r{r}"] = C
    grid = {}
    for reg in s.regimes:
        ans = {"direct plain": {}, **{n: {} for n in contracts}}
        refs = {"A": {}, "B": {}}
        for i in base:
            for h in P.OFFSETS:
                t = datetime.fromisoformat(i["query"]["cutoff"]) + timedelta(hours=h)
                k = f"{i['id']}|{h}"
                refs["A"][k], refs["B"][k] = res(ref_a[i["id"]], i, reg, t), res(ref_b[i["id"]], i, reg, t)
                ans["direct plain"][k] = qa.get(f"{i['id']}|{h}|0", {}).get(reg)
                for n, C in contracts.items():
                    ans[n][k] = res(C[i["id"]], i, reg, t)
        grid[reg] = {"points": len(refs["A"]), "reference_points_changed_A_to_B": [k for k in refs["A"] if refs["A"][k] != refs["B"][k]]}
        for x in ("A", "B"):
            ref = refs[x]
            grid[reg][x] = {n: {"agreement": sum(p[k] == ref[k] for k in ref), "false_safe": sum(p[k] == "AVAILABLE" != ref[k] for k in ref),
                                "false_safe_points": [k for k in ref if p[k] == "AVAILABLE" != ref[k]]} for n, p in ans.items()}
    # regression: the published grid figures (reading A)
    g = grid["strict"]["A"]
    assert g["direct plain"]["agreement"] == 118 and g["direct plain"]["false_safe"] == 0
    assert [g[f"deepseek-flash contracts none r{r}"]["agreement"] for r in (0, 1)] == [110, 114]
    assert all(g[f"deepseek-flash contracts none r{r}"]["false_safe"] == 6 for r in (0, 1))
    write_result(V / "results_r19_usda_convention.json", {"note": "zero calls; DEVELOPMENT; see module docstring", "labelled_transfer": labelled, "grid": grid},
                 stamp("R19-usda-convention", "transfer", ["benchmarks/transfer/cases.jsonl", "experiments/v2/raw_t3b_grid_deepseek-flash.json"],
                       model="mixed", prompt_id="COMPILER_V2_1", calls=0))
    for reg in s.regimes:
        L = labelled[reg]
        print(reg, "labelled A/B match", L["reference_A_matches_adjudicated"], L["reference_B_matches_adjudicated"], "flips", L["flips_A_to_B"])
        print("  mismatches", [(m["id"], m["base_item"], m["reference"], m["label"]) for m in L["reference_mismatches"]])
        print("  grid ref changed", len(grid[reg]["reference_points_changed_A_to_B"]), grid[reg]["reference_points_changed_A_to_B"])
        for x in "AB":
            for n, v in grid[reg][x].items():
                print("  ", x, f"{n:36s}", v["agreement"], v["false_safe"])


if __name__ == "__main__":
    main()
