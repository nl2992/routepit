"""ROADMAP_V4 P1.4a (RP5; declared D-084): downstream information-set replay on the transfer development split.
Zero model calls. Reference = author-written reference contracts (not independently validated)."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in ("experiments/transfer", "experiments/v2"):
    sys.path.insert(0, str(ROOT / d))
_argv, sys.argv = sys.argv, [sys.argv[0]]
import run_transfer as RT  # noqa: E402
sys.argv = _argv
import b6b_transfer_oracle as G  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

OFFSETS = [-48, -24, -6, -1, 0, 1, 6, 24, 48]
V = ROOT / "experiments/v2"


def main():
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    base = [i for i in s.items if i["variant_dim"] is None]
    qa = json.loads((V / "raw_t3b_grid_deepseek-flash.json").read_text(encoding="utf-8"))
    contracts = {"reference": {i["id"]: from_v1(G.gold_contract(i)) for i in base}}
    for name, tg, mode in (("RoutePIT deepseek-flash none", "_deepseek-flash", "none"), ("RoutePIT deepseek-flash repair_core", "_deepseek-flash", "repair_core"),
                           ("RoutePIT gpt-6-luna repair", "", "repair")):
        for r in (0, 1):
            specs = json.loads((V / f"specs_v21_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            C = {}
            for i in base:
                b, pub = s.base(i); unit = s.item_unit(i); tz, cal = s.ctx(i)
                sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
                C[i["id"]] = verify(compile_contract(sp, b, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub), mode, s.store, units[unit]["docs"]).contract
            contracts[f"{name} r{r}"] = C
    calls = {"scalar timestamp": 0, "route-agnostic contract": 0, "direct QA deepseek-flash": 1.0}
    calls.update({k: round(8 / len(base * len(OFFSETS)), 3) for k in contracts if k.startswith("RoutePIT")})
    res = {}
    for reg in s.regimes:
        A = {k: {} for k in ["scalar timestamp", "route-agnostic contract", "direct QA deepseek-flash"] + list(contracts)}
        for i in base:
            q = i["query"]
            for h in OFFSETS:
                t = datetime.fromisoformat(q["cutoff"]) + timedelta(hours=h)
                key = f"{i['id']}|{h}"
                ii = dict(i, query=dict(q, cutoff=t.isoformat()))
                A["scalar timestamp"][key] = RT.scalar(ii)
                A["route-agnostic contract"][key] = RT.route_agnostic(ii)
                a = qa.get(f"{i['id']}|{h}|0", {})
                A["direct QA deepseek-flash"][key] = a.get(reg) if a.get(reg) in ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED") else "INVALID"
                for name, C in contracts.items():
                    A[name][key] = resolve(C[i["id"]], q["route"], q["recipient"], q["purpose"], t, s.assumption(i, reg)).final
        ref = A["reference"]
        n = len(ref)
        rows = {}
        for name, p in A.items():
            if name == "reference":
                continue
            rows[name] = {"early_inclusion": sum(p[k] == "AVAILABLE" and ref[k] != "AVAILABLE" for k in ref),
                          "wrong_exclusion": sum(p[k] == "UNAVAILABLE" and ref[k] == "AVAILABLE" for k in ref),
                          "unresolved": sum(p[k] == "UNRESOLVED" for k in ref),
                          "agreement": sum(p[k] == ref[k] for k in ref), "distortion": round(sum(p[k] != ref[k] for k in ref) / n, 3),
                          "model_calls_per_point": calls.get(name, 0)}
        res[reg] = {"points": n, "reference_available": sum(v == "AVAILABLE" for v in ref.values()),
                    "reference_unresolved": sum(v == "UNRESOLVED" for v in ref.values()), "systems": rows}
    write_result(V / "results_p14_replay.json", {"note": "D-084; zero calls; DEVELOPMENT; reference = author-written contracts", "results": res},
                 stamp("V4-P1.4a-replay", "transfer", ["benchmarks/transfer/cases.jsonl", "experiments/v2/raw_t3b_grid_deepseek-flash.json"], model="mixed", prompt_id="COMPILER_V2_1"))
    for reg, r in res.items():
        print(reg, "points", r["points"], "ref AVAILABLE", r["reference_available"], "ref UNRESOLVED", r["reference_unresolved"])
        for k, v in r["systems"].items():
            print("  ", k, v)


if __name__ == "__main__":
    main()
