"""Non-LLM baselines on the E0 pilot (tracker item 7, non-LLM part) and the oracle-contract ceiling.

Systems:
  scalar            single ts_available (SEC acceptance / scheduled release / ALFRED vintage date), binary gate.
  scalar_filingdate SEC uses the date-only filingDate at 00:00 ET instead of acceptance (common shortcut).
  route_agnostic    D-002: one availability clock with precision and three-valued output; no route/recipient/policy.
  oracle_routepit   hand-built reference contracts + resolver (ceiling; agrees with drafts by construction of the
                    shared reading of the docs, so it is a consistency check, not a result).
Labels are DRAFT (D-005); every number written here is labelled DRAFT-PILOT.
"""
from __future__ import annotations

import json
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from routepit.adapters.pilot import ASSUMPTIONS, contract_for
from routepit.evaluation.metrics import cluster_bootstrap, mcnemar_exact, point_metrics
from routepit.resolution.resolver import resolve

ROOT = Path(__file__).resolve().parents[2]
ET = ZoneInfo("America/New_York")
OUT = ROOT / "experiments/baselines"


def T(s):
    return datetime.fromisoformat(s)


def stamp(i):
    r, fam = i["record"], i["family"]
    if fam == "SEC":
        return T(r["acceptance_utc"]), None
    if fam in ("BLS", "BEA"):
        return datetime.fromisoformat(r["scheduled_release_et"]).replace(tzinfo=ET), None
    day = r["revised_vintage"] if i["query"].get("version") == "revised" else r["release_day_et"]
    d = datetime.fromisoformat(day).date()
    return datetime.combine(d, time(0), ET), datetime.combine(d + timedelta(days=1), time(0), ET)


def scalar(i, filingdate=False):
    t = T(i["query"]["cutoff"])
    if i["family"] == "FRED" and i["query"]["view_mode"] == "current":
        return "AVAILABLE"  # the current view always serves the latest (revised) value
    s, _ = stamp(i)
    if filingdate and i["family"] == "SEC":
        s = datetime.combine(datetime.fromisoformat(i["record"]["filing_date"]).date(), time(0), ET)
    return "AVAILABLE" if t >= s else "UNAVAILABLE"


def route_agnostic(i):
    t = T(i["query"]["cutoff"])
    lo, hi = stamp(i)
    if hi is None:  # exact clock
        return "AVAILABLE" if t >= lo else "UNAVAILABLE"
    return "UNAVAILABLE" if t <= lo else "AVAILABLE" if t >= hi else "UNRESOLVED"


def oracle(i, regime):
    q = i["query"]
    return resolve(contract_for(i), q["route"], q["recipient"], q["purpose"], T(q["cutoff"]),
                   ASSUMPTIONS.get(q["route"]) if regime == "practical" else None)


def main():
    items = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    systems = {
        "scalar": {r: {i["id"]: scalar(i) for i in items} for r in ("strict", "practical")},
        "scalar_filingdate": {r: {i["id"]: scalar(i, True) for i in items} for r in ("strict", "practical")},
        "route_agnostic": {r: {i["id"]: route_agnostic(i) for i in items} for r in ("strict", "practical")},
        "oracle_routepit": {r: {i["id"]: oracle(i, r) for i in items} for r in ("strict", "practical")},
    }
    res = {"status": "DRAFT-PILOT (labels unverified)", "n_items": len(items), "systems": {}}
    for name, by_reg in systems.items():
        res["systems"][name] = {}
        for reg, preds in by_reg.items():
            m = point_metrics(items, preds, reg)
            m["ci95"] = cluster_bootstrap(items, preds, reg)
            res["systems"][name][reg] = m
        (OUT / f"preds_pilot_{name}.json").write_text(json.dumps(by_reg, indent=0), encoding="utf-8")
    res["mcnemar_vs_route_agnostic"] = {
        reg: {n: dict(zip(("b", "c", "p"), mcnemar_exact(items, systems[n][reg], systems["route_agnostic"][reg], reg)))
              for n in systems if n != "route_agnostic"} for reg in ("strict", "practical")}
    (OUT / "results_pilot.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    for name, by_reg in res["systems"].items():
        for reg, m in by_reg.items():
            print(f"{name:18s} {reg:9s} acc={m['accuracy']:.2f} fs={m['false_safe_rate']:.2f} fcr={m['fcr']:.2f} "
                  f"rsa={m['route_swap_accuracy']:.2f} same|diff={m['same_answer_when_gold_differs']:.2f}")


if __name__ == "__main__":
    main()
