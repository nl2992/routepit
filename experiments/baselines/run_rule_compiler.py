"""Score the rule-based compiler (tracker 8a) on the E0 pilot: resolution metrics vs DRAFT labels and
field-level agreement with the hand-built reference contracts. Labelled DRAFT-PILOT."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from routepit.adapters.pilot import ASSUMPTIONS, contract_for
from routepit.compilation.rule_compiler import compile_item
from routepit.evaluation.metrics import cluster_bootstrap, mcnemar_exact, point_metrics
from routepit.resolution.resolver import resolve

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/baselines"


def fields(c, route):
    a = next((x for x in c.access if x.route.endpoint == route), None)
    tv = a.route_availability if a else None
    return {"present": a is not None, "state": tv.state if tv else None,
            "lower": tv.lower.isoformat() if tv and tv.lower else None,
            "upper": tv.upper.isoformat() if tv and tv.upper else None,
            "n_policy": len(c.policy)}


def main():
    items = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    preds = {"strict": {}, "practical": {}}
    agree = {k: 0 for k in ("present", "state", "lower", "upper", "n_policy")}
    seen = set()
    n_fields = 0
    for i in items:
        q = i["query"]
        c = compile_item(i)
        for reg in preds:
            preds[reg][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]),
                                          ASSUMPTIONS.get(q["route"]) if reg == "practical" else None)
        key = (i["base_id"], q["route"], q.get("version"))
        if key not in seen:  # field agreement once per (record, route, version)
            seen.add(key)
            n_fields += 1
            got, ref = fields(c, q["route"]), fields(contract_for(i), q["route"])
            for k in agree:
                agree[k] += got[k] == ref[k]
    oracle = json.loads((OUT / "preds_pilot_oracle_routepit.json").read_text())
    ra = json.loads((OUT / "preds_pilot_route_agnostic.json").read_text())
    res = {"status": "DRAFT-PILOT (labels unverified)", "field_agreement_with_reference": {k: v / n_fields for k, v in agree.items()},
           "n_contract_routes": n_fields, "resolution": {}}
    for reg, p in preds.items():
        m = point_metrics(items, p, reg)
        m["ci95"] = cluster_bootstrap(items, p, reg)
        m["mcnemar_vs_route_agnostic"] = dict(zip(("b", "c", "p"), mcnemar_exact(items, p, ra[reg], reg)))
        res["resolution"][reg] = m
    (OUT / "preds_pilot_rule_compiler.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
    (OUT / "results_rule_compiler.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res["field_agreement_with_reference"], indent=1))
    for reg, m in res["resolution"].items():
        print(reg, {k: round(v, 3) for k, v in m.items() if isinstance(v, float)}, m["mcnemar_vs_route_agnostic"])


if __name__ == "__main__":
    main()
