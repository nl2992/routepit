import re
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from routepit.adapters.pilot import ASSUMPTIONS, contract_for
from routepit.contract import TemporalContract
from routepit.evaluation.metrics import mcnemar_exact, point_metrics
from routepit.resolution.resolver import resolve

ROOT = Path(__file__).parents[1]
ITEMS = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
EV = [{"doc_id": "d", "doc_sha256": "0" * 64, "span": "s"}]
ACC = datetime(2026, 11, 3, 13, 5, 15, tzinfo=timezone.utc)



def pre_adjudication(i, reg):
    """Label before human adjudication (D-109). Hand contracts encode the original labels; adjudicated cells
    are recorded in label_status and must come from benchmarks/adjudication/*.csv."""
    m = re.findall(rf"ADJUDICATED {reg}: (\w+) -> (\w+) by (\w+)", i.get("label_status", ""))
    if not m:
        return i["labels"][reg]
    assert m[-1][1] == i["labels"][reg], (i["id"], reg)
    return m[0][0]

def sec_contract(state):
    tv = {"state": state, "typical_latency": "1-3 min"} if state == "typical" else {"state": "exact", "value": (ACC + timedelta(minutes=2)).isoformat(), "precision": "second"}
    return TemporalContract.model_validate({
        "record": {"source": "SEC", "dataset": "f", "record_id": "x", "version": "original"},
        "clocks": {"source_publication": {"state": "exact", "value": ACC.isoformat(), "precision": "second"}},
        "access": [{"route": {"provider": "SEC", "channel": "website", "endpoint": "sec_website"}, "recipient_class": "public",
                    "view_mode": "current", "route_availability": tv}],
        "provenance": {"compiled_by": "t", "documents": []}})


def test_typical_latency_never_proves_availability():
    c = sec_contract("typical")
    assert resolve(c, "sec_website", "public", "research_backtest", ACC + timedelta(days=30)) == "UNRESOLVED"
    assert resolve(c, "sec_website", "public", "research_backtest", ACC - timedelta(seconds=1)) == "UNAVAILABLE"


def test_named_assumption_bounds_typical():
    c = sec_contract("typical")
    assert resolve(c, "sec_website", "public", "research_backtest", ACC + timedelta(hours=25), ASSUMPTIONS["sec_website"]) == "AVAILABLE"


def test_exact_route_time():
    c = sec_contract("exact")
    assert resolve(c, "sec_website", "public", "research_backtest", ACC + timedelta(minutes=1)) == "UNAVAILABLE"
    assert resolve(c, "sec_website", "public", "research_backtest", ACC + timedelta(minutes=2)) == "AVAILABLE"


def test_undescribed_route_is_unresolved():
    assert resolve(sec_contract("typical"), "sec_pds", "subscriber", "research_backtest", ACC + timedelta(days=1)) == "UNRESOLVED"


def test_oracle_matches_drafted_labels():
    for i in ITEMS:
        q = i["query"]
        for reg in ("strict", "practical"):
            p = resolve(contract_for(i), q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]),
                        ASSUMPTIONS.get(q["route"]) if reg == "practical" else None)
            assert p == pre_adjudication(i, reg), (i["id"], reg)


def test_metrics_on_perfect_and_flipped():
    gold = {i["id"]: i["labels"]["practical"] for i in ITEMS}
    m = point_metrics(ITEMS, gold, "practical")
    assert m["accuracy"] == 1 and m["false_safe_rate"] == 0 and m["fcr"] == 0
    allavail = {k: "AVAILABLE" for k in gold}
    assert point_metrics(ITEMS, allavail, "practical")["fcr"] == 1
    b, c, p = mcnemar_exact(ITEMS, gold, allavail, "practical")
    assert c == 0 and p < 0.001
