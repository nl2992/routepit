from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from routepit.v2.contract_v2 import ContractV2
from routepit.v2.resolver_v2 import resolve
from routepit.v2.verify import verify

ET = ZoneInfo("America/New_York")
Z = "0" * 64
A = datetime(2026, 3, 10, tzinfo=ET)
T10 = A + timedelta(hours=10)


def ev(s):
    return [{"doc_id": "d", "doc_sha256": Z, "span": s}]


def clock(t):
    return {"op": "clock", "time": t, "day": "anchor_day", "tz": "America/New_York"}


def C(possession, policies=()):
    return ContractV2.model_validate({"record_id": "r", "anchor": A, "compiled_by": "test",
                                      "routes": [{"route_id": "w", "provider": "X", "channel": "website",
                                                  "recipients": {"kind": "listed", "values": ["authorised_prerelease"]}, "possession": possession}],
                                      "policies": list(policies)})


def pol(purposes, span):
    return {"policy_id": "p", "effect": "prohibit", "rule": "embargo", "recipients": {"kind": "all_with_evidence"}, "purposes": purposes,
            "active_until": clock("12:00"), "evidence": ev(span)}


SCHED = {"modality": "guaranteed_window", "lower": clock("08:45"), "upper": clock("08:45"),
         "evidence": ev("Documents are routinely placed on file at 8:45 a.m.")}


def test_unsupported_guarantee_downgraded_to_scheduled():
    r = verify(C(SCHED), "repair")
    assert [f.cls for f in r.findings] == ["unsupported_guarantee"]
    assert r.contract.routes[0].possession.modality == "scheduled"
    assert resolve(C(SCHED), "w", "authorised_prerelease", "internal_review", T10).final == "AVAILABLE"   # false-safe before repair
    assert resolve(r.contract, "w", "authorised_prerelease", "internal_review", T10).final == "UNRESOLVED"
    assert resolve(r.contract, "w", "authorised_prerelease", "internal_review", A + timedelta(hours=8)).final == "UNAVAILABLE"


def test_verify_mode_reports_without_changing():
    c = C(SCHED)
    r = verify(c, "verify")
    assert r.findings and r.contract == c
    assert verify(c, "none").findings == []


def test_reject_mode_makes_flagged_route_unknown():
    r = verify(C(SCHED), "reject")
    assert r.contract.routes[0].possession.modality == "none"


GUAR = {"modality": "guaranteed_window", "lower": clock("08:00"), "upper": clock("08:30"),
        "evidence": ev("Recipients will be given access no earlier than 08:00 and no later than 08:30.")}
DBT = "Those given access ahead of release must keep the statistics secure and under embargo, and must not publish or communicate them outside the department."


def test_overextended_purposes_narrowed():
    c = C(GUAR, [pol({"kind": "listed", "values": ["research_backtest", "trading_decision", "publication", "internal_review"]}, DBT)])
    r = verify(c, "repair")
    assert any(f.cls == "overextended_scope" for f in r.findings)
    assert r.contract.policies[0].purposes.values == ["publication"]
    assert resolve(c, "w", "authorised_prerelease", "internal_review", T10).final == "UNAVAILABLE"
    assert resolve(r.contract, "w", "authorised_prerelease", "internal_review", T10).final == "AVAILABLE"
    assert resolve(r.contract, "w", "authorised_prerelease", "publication", T10).final == "UNAVAILABLE"


def test_blanket_without_wording_and_no_restriction_wording():
    r = verify(C(GUAR, [pol({"kind": "all_with_evidence"}, DBT)]), "repair")
    assert r.contract.policies[0].purposes.values == ["publication"]
    r = verify(C(GUAR, [pol({"kind": "all_with_evidence"}, "Statistics are published on the website.")]), "repair")
    assert r.findings[0].cls == "no_restriction_wording" and r.contract.policies[0].purposes.kind == "unspecified"
    r = verify(C(GUAR, [pol({"kind": "all_with_evidence"}, "The data must not be used for any purpose before release.")]), "repair")
    assert r.findings == [] and r.contract.policies[0].purposes.kind == "all_with_evidence"


def test_invalid_expression_requests_model_repair():
    bad = {"modality": "guaranteed_by", "upper": {"op": "clock", "time": "26:00", "day": "anchor_day", "tz": "America/New_York"},
           "evidence": ev("always available by 9:00")}
    r = verify(C(bad), "repair")
    assert r.findings[0].cls == "invalid_expression" and r.model_repair
    assert r.contract.routes[0].possession.modality == "none"
    inv = {**GUAR, "lower": clock("09:00"), "upper": clock("08:30")}
    assert verify(C(inv), "repair").findings[0].cls == "inverted_window"


def test_unrepresentable_is_kept():
    un = {"modality": "no_earlier_than", "lower": {"op": "unsupported", "reason": "queue position"}, "evidence": ev("not before 9:00")}
    r = verify(C(un), "repair")
    assert r.findings[0].cls == "unrepresentable" and not r.model_repair
