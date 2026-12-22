import re
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from routepit.adapters.pilot import ASSUMPTIONS, contract_for
from routepit.v2.contract_v2 import ContractV2
from routepit.v2.convert import from_v1
from routepit.v2.resolver_v2 import resolve

ROOT = Path(__file__).parents[1]
ET = ZoneInfo("America/New_York")
Z = "0" * 64
EV = [{"doc_id": "d", "doc_sha256": Z, "span": "s"}]



def pre_adjudication(i, reg):
    """Label before human adjudication (D-109). Hand contracts encode the original labels; adjudicated cells
    are recorded in label_status and must come from benchmarks/adjudication/*.csv."""
    m = re.findall(rf"ADJUDICATED {reg}: (\w+) -> (\w+) by (\w+)", i.get("label_status", ""))
    if not m:
        return i["labels"][reg]
    assert m[-1][1] == i["labels"][reg], (i["id"], reg)
    return m[0][0]

def test_v2_reproduces_pilot_labels_from_hand_contracts():
    for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines():
        i = json.loads(l)
        q, c = i["query"], from_v1(contract_for(i))
        for reg in ("strict", "practical"):
            a = resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]),
                        ASSUMPTIONS.get(q["route"]) if reg == "practical" else None)
            assert a.final == pre_adjudication(i, reg), (i["id"], reg)


def test_v2_reproduces_perturbation_labels():
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_perturb as BP
    import build_perturb2 as BP2
    for split, T in (("perturb", BP.T), ("perturb2", BP2.T2)):
        items = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines()}
        for t in T:
            for ri, a in enumerate(t["records"]):
                rec = {"source": t["provider"], "record_id": f"{t['tid']}_rec{ri + 1}", "synthetic": True, **t["record_fields"](a)}
                for vid in t["variants"]:
                    c = from_v1(BP.contract(t, rec, a, vid))
                    for qid, *_ in t["queries"]:
                        i = items[f"{t['tid']}__rec{ri + 1}__{vid}__{qid}"]
                        q = i["query"]
                        assert resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"])).final == i["labels"]["doc"], i["id"]


def _c(possession, policies=(), validation=None):
    return ContractV2.model_validate({
        "record_id": "r", "anchor": datetime(2026, 3, 10, tzinfo=ET), "compiled_by": "test",
        "routes": [{"route_id": "pre", "provider": "X", "channel": "other", "recipients": {"kind": "listed", "values": ["authorised_prerelease"]},
                    "possession": possession}],
        "policies": list(policies), "validation": validation})


LOCK = {"modality": "guaranteed_window", "lower": {"op": "clock", "time": "08:00", "day": "anchor_day", "tz": "America/New_York"},
        "upper": {"op": "clock", "time": "08:30", "day": "anchor_day", "tz": "America/New_York"}, "evidence": EV}
T10 = datetime(2026, 3, 10, 10, tzinfo=ET)


def _pol(purposes, effect="prohibit"):
    return {"policy_id": "p", "effect": effect, "rule": "no_external_use_before_release", "recipients": {"kind": "all_with_evidence"},
            "purposes": purposes, "active_until": {"op": "clock", "time": "12:00", "day": "anchor_day", "tz": "America/New_York"}, "evidence": EV}


def test_purpose_scoped_restriction_does_not_block_internal_use():
    c = _c(LOCK, [_pol({"kind": "listed", "values": ["publication", "trading_decision"]})])
    assert resolve(c, "pre", "authorised_prerelease", "internal_review", T10).final == "AVAILABLE"
    assert resolve(c, "pre", "authorised_prerelease", "publication", T10).final == "UNAVAILABLE"
    assert resolve(c, "pre", "authorised_prerelease", "publication", T10 + timedelta(hours=3)).final == "AVAILABLE"  # policy expired


def test_unspecified_scope_is_unknown_not_blanket():
    c = _c(LOCK, [_pol({"kind": "unspecified"})])
    a = resolve(c, "pre", "authorised_prerelease", "internal_review", T10)
    assert (a.access, a.permission, a.final) == ("YES", "UNKNOWN", "UNRESOLVED")
    assert resolve(_c(LOCK, [_pol({"kind": "all_with_evidence"})]), "pre", "authorised_prerelease", "internal_review", T10).final == "UNAVAILABLE"


def test_permit_exception_overrides_prohibition():
    c = _c(LOCK, [_pol({"kind": "all_with_evidence"}), _pol({"kind": "listed", "values": ["internal_review"]}, effect="permit")])
    assert resolve(c, "pre", "authorised_prerelease", "internal_review", T10).permission == "YES"
    assert resolve(c, "pre", "authorised_prerelease", "publication", T10).permission == "NO"


def test_modality_minimal_pair_same_time_different_answer():
    at = {"op": "clock", "time": "08:30", "day": "anchor_day", "tz": "America/New_York"}
    guaranteed = _c({"modality": "guaranteed_by", "upper": at, "evidence": EV})
    scheduled = _c({"modality": "scheduled", "at": at, "evidence": EV})
    assert resolve(guaranteed, "pre", "authorised_prerelease", "internal_review", T10).final == "AVAILABLE"
    assert resolve(scheduled, "pre", "authorised_prerelease", "internal_review", T10).final == "UNRESOLVED"


def test_lockup_with_unstated_access_time_stays_unresolved():
    # 'analysts are in the lockup from the morning; release at 12:00' -> possession lower-bounded, no upper bound
    c = _c({"modality": "no_earlier_than", "lower": {"op": "clock", "time": "00:00", "day": "anchor_day", "tz": "America/New_York"}, "evidence": EV},
           [_pol({"kind": "listed", "values": ["publication", "trading_decision"]})])
    assert resolve(c, "pre", "authorised_prerelease", "internal_review", T10).final == "UNRESOLVED"
    assert resolve(c, "pre", "authorised_prerelease", "trading_decision", T10).final == "UNAVAILABLE"


def test_validation_requirement():
    v = {"required": True, "complete": {"modality": "guaranteed_by", "upper": {"op": "offset", "minutes": 900}, "evidence": EV}}
    c = _c(LOCK, validation=v)
    assert resolve(c, "pre", "authorised_prerelease", "internal_review", T10).final == "UNRESOLVED"
    assert resolve(c, "pre", "authorised_prerelease", "internal_review", T10 + timedelta(hours=6)).validity == "YES"


def test_certification_gate_needs_located_quotes():
    """ROADMAP_V3 10b: AVAILABLE stands only with located quotes for the claims it rests on."""
    from routepit.v2.certify import certify
    loc = [{"doc_id": "d", "doc_sha256": Z, "span": "s", "char_start": 0, "char_end": 1}]
    pol = _pol({"kind": "listed", "values": ["publication"]})
    a, miss = certify(_c(LOCK, [pol]), "pre", "authorised_prerelease", "publication", T10 + timedelta(hours=3))
    assert a.final == "UNRESOLVED" and miss == ["access:possession", "permission:expired_prohibit:p"]
    a, miss = certify(_c({**LOCK, "evidence": loc}, [{**pol, "evidence": loc}]), "pre", "authorised_prerelease", "publication", T10 + timedelta(hours=3))
    assert a.final == "AVAILABLE" and miss == []
    a, _ = certify(_c(LOCK, [pol]), "pre", "authorised_prerelease", "publication", T10)  # non-AVAILABLE answers pass through
    assert a.final == "UNAVAILABLE"


def test_policy_route_scope_three_states():
    """ROADMAP_V3 13b: route applicability is universal, listed or unspecified, like purpose and recipient."""
    def c_(routes):
        return _c(LOCK, [{**_pol({"kind": "all_with_evidence"}), "routes": routes}])
    assert resolve(c_({"kind": "all_with_evidence"}), "pre", "authorised_prerelease", "publication", T10).final == "UNAVAILABLE"
    assert resolve(c_({"kind": "listed", "values": ["other_route"]}), "pre", "authorised_prerelease", "publication", T10).final == "AVAILABLE"
    a = resolve(c_({"kind": "unspecified"}), "pre", "authorised_prerelease", "publication", T10)
    assert (a.permission, a.final) == ("UNKNOWN", "UNRESOLVED")
