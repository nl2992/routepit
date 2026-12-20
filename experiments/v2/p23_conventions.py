"""ROADMAP_V4 P2.3 (RP6; declared D-087): sensitivity of answers and labels to the three modelling conventions.
Zero calls; DEVELOPMENT; transfer. Contracts are transformed before the frozen resolver."""
import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b6b_transfer_oracle as G  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.contract_v2 import ContractV2  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

Z = "0" * 64
V = ROOT / "experiments/v2"


def no_c1(d):
    d["policies"] = list(d["policies"]) + [{"policy_id": "rp6_conservative_default", "effect": "prohibit", "rule": "rp6_default",
                                            "routes": {"kind": "all_with_evidence", "values": []}, "recipients": {"kind": "all_with_evidence", "values": []},
                                            "purposes": {"kind": "unspecified", "values": []},
                                            "evidence": [{"doc_id": "rp6", "doc_sha256": Z, "span": "conservative default (RP6)"}]}]


def no_c2(d):
    d["publication"] = None


def _drop_usual(tc):
    if tc is None:
        return
    if tc["modality"] == "typical":
        tc["lower"] = None
    elif tc["modality"] == "scheduled":
        tc.update(modality="typical", at=None, lower=None)


def no_c3(d):
    for r in d["routes"]:
        _drop_usual(r["possession"])
    _drop_usual(d.get("publication"))


def usual_as_exact(d):
    for r in d["routes"]:
        tc = r["possession"]
        v = tc.get("lower") if tc["modality"] == "typical" else tc.get("at") if tc["modality"] == "scheduled" else None
        if v is not None:
            if isinstance(v, datetime):
                tc.update(modality="guaranteed_window", lower=v - timedelta(minutes=1), upper=v, at=None)
            else:  # expression: claim the guarantee at the stated time
                tc.update(modality="guaranteed_by", upper=v, lower=None, at=None)


SETS = {"current": [], "no_C1": [no_c1], "no_C2": [no_c2], "no_C3": [no_c3], "guarantees_only": [no_c1, no_c2, no_c3], "usual_as_exact": [usual_as_exact]}


def apply(c, fns):
    if not fns:
        return c
    d = c.model_dump(mode="python")
    for f in fns:
        f(d)
    return ContractV2.model_validate(d)


def main():
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    lab = {i["id"]: i["labels"] for i in s.items}
    csets = {"reference": {i["id"]: from_v1(G.gold_contract(i)) for i in s.items}}
    for name, tg, mode in (("deepseek-flash none", "_deepseek-flash", "none"), ("deepseek-flash repair_core", "_deepseek-flash", "repair_core"),
                           ("gpt-6-luna repair", "", "repair")):
        for r in (0, 1):
            specs = json.loads((V / f"specs_v21_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            C = {}
            for i in s.items:
                b, pub = s.base(i); unit = s.item_unit(i); tz, cal = s.ctx(i)
                sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
                C[i["id"]] = verify(compile_contract(sp, b, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub), mode, s.store, units[unit]["docs"]).contract
            csets[f"{name} r{r}"] = C
    res = {}
    for cname, C in csets.items():
        for reg in s.regimes:
            ans = {}
            for sname, fns in SETS.items():
                ans[sname] = {}
                for i in s.items:
                    q = i["query"]
                    ans[sname][i["id"]] = resolve(apply(C[i["id"]], fns), q["route"], q["recipient"], q["purpose"],
                                                  datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final
            cur = ans["current"]
            row = {}
            for sname, a in ans.items():
                row[sname] = {"correct_vs_current_gold": sum(a[k] == lab[k][reg] for k in a),
                              "changed_vs_current": sum(a[k] != cur[k] for k in a),
                              "changes": dict(Counter(f"{cur[k]}->{a[k]}" for k in a if a[k] != cur[k])),
                              "false_safe_vs_current_gold": sum(a[k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in a)}
            res[f"{cname} | {reg}"] = row
    write_result(V / "results_p23_conventions.json", {"note": "D-087; zero calls; DEVELOPMENT; transfer; gold labels assume the current conventions", "results": res},
                 stamp("V4-P2.3-RP6", "transfer", ["benchmarks/transfer/cases.jsonl"], model="mixed", prompt_id="COMPILER_V2_1"))
    for k, row in res.items():
        print(k, " | ".join(f"{s}: {v['correct_vs_current_gold']} ch{v['changed_vs_current']} fs{v['false_safe_vs_current_gold']}" for s, v in row.items()))


if __name__ == "__main__":
    main()
