"""L1 (D-011): LLM compiler on the E0 pilot. 9 route specs x repeats; specs instantiated per item and resolved.
Scored like run_rule_compiler.py (DRAFT labels; field agreement with the hand reference contracts)."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from routepit.adapters.pilot import ASSUMPTIONS, contract_for
from routepit.compilation.llm_compiler import compile_item_llm, compile_specs
from routepit.evaluation.metrics import cluster_bootstrap, mcnemar_exact, point_metrics
from routepit.llm.codex_chat import Codex
from routepit.resolution.resolver import resolve

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/llm"
BASE = ROOT / "experiments/baselines"


def fields(c, route):
    a = next((x for x in c.access if x.route.endpoint == route), None)
    tv = a.route_availability if a else None
    return {"present": a is not None, "state": tv.state if tv else None,
            "lower": tv.lower.isoformat() if tv and tv.lower else None,
            "upper": tv.upper.isoformat() if tv and tv.upper else None, "n_policy": len(c.policy)}


def score(items, specs, version="v0"):
    preds = {"strict": {}, "practical": {}}
    agree, seen = {k: 0 for k in ("present", "state", "lower", "upper", "n_policy")}, set()
    for i in items:
        q = i["query"]
        c = compile_item_llm(i, specs, version)
        for reg in preds:
            preds[reg][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]),
                                          ASSUMPTIONS.get(q["route"]) if reg == "practical" else None)
        key = (i["base_id"], q["route"], q.get("version"))
        if key not in seen:
            seen.add(key)
            got, ref = fields(c, q["route"]), fields(contract_for(i), q["route"])
            for k in agree:
                agree[k] += got[k] == ref[k]
    return preds, {k: v / len(seen) for k, v in agree.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--version", choices=["v0", "v1"], default="v0")
    a = ap.parse_args()
    items = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    ra = json.loads((BASE / "preds_pilot_route_agnostic.json").read_text())
    cx = Codex(max_calls=a.max_calls)
    sfx = "" if a.version == "v0" else "_v1"
    runs = []
    for rep in range(a.repeats):
        specs = compile_specs(cx, rep, a.version)
        preds, agree = score(items, specs, a.version)
        res = {"repeat": rep, "field_agreement_with_reference": agree, "resolution": {}}
        for reg, p in preds.items():
            m = point_metrics(items, p, reg)
            m["ci95"] = cluster_bootstrap(items, p, reg)
            m["mcnemar_vs_route_agnostic"] = dict(zip(("b", "c", "p"), mcnemar_exact(items, p, ra[reg], reg)))
            res["resolution"][reg] = m
        q = [x for s in specs.values() for x in s.get("quotes_verbatim", [])]
        res["evidence_quotes_verbatim"] = sum(q) / len(q) if q else None
        res["parse_errors"] = sum("parse_error" in s for s in specs.values())
        runs.append(res)
        (OUT / f"specs_llm_compiler{sfx}_r{rep}.json").write_text(json.dumps(specs, indent=1, ensure_ascii=False), encoding="utf-8")
        (OUT / f"preds_pilot_llm_compiler{sfx}_r{rep}.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
        print(rep, json.dumps({reg: {k: round(v, 3) for k, v in m.items() if isinstance(v, float)} for reg, m in res["resolution"].items()}),
              "quotes", res["evidence_quotes_verbatim"], "agree", {k: round(v, 2) for k, v in agree.items()})
    out = {"status": "DRAFT-PILOT (labels unverified)", "stage": "L1", "budget": cx.summary(), "runs": runs}
    (OUT / f"results_llm_compiler{sfx}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(cx.summary()))


if __name__ == "__main__":
    main()
