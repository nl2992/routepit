import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "experiments/v2"))


def _resolve(split, spec, item_filter):
    import v2_splits
    from routepit.v2.compiler_v2 import compile_contract
    from routepit.v2.resolver_v2 import resolve
    s = v2_splits.get(split)
    u = {x["unit_id"]: x for x in s.units()}
    out = {}
    for i in s.items:
        if not item_filter(i):
            continue
        base, pub = s.base(i)
        tz, cal = s.ctx(i)
        unit = s.item_unit(i)
        c = compile_contract(spec, base, i["query"]["route"], s.store, u[unit]["docs"], tz, cal, pub)
        q = i["query"]
        out[i["id"]] = (resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"])).final, i["labels"]["strict"], c)
    return out


def test_malformed_reply_defaults_to_safe_values():
    r = _resolve("transfer", {"possession": {"modality": "guaranteed_window", "lower": None}, "policies": [{"effect": "prohibit", "purposes": "x"}]},
                 lambda i: i["query"]["route"] == "usda_wasde_lockup")
    for ans, _gold, c in r.values():
        assert c.routes[0].possession.modality == "none"   # incomplete claim -> no claim
        assert c.policies == []                             # policy without quote dropped
        assert ans != "AVAILABLE"


def test_well_formed_lockup_reading_gets_purpose_pairs():
    spec = {"possession": {"modality": "no_earlier_than", "lower": {"op": "clock", "time": "00:00", "day": "anchor_day"},
                           "evidence_quote": "Lockup is lifted when the report is released at 12:00 noon Eastern time."},
            "policies": [{"effect": "prohibit", "rule": "comms blocked", "purposes": {"kind": "listed", "values": ["trading_decision", "publication"]},
                          "recipients": {"kind": "listed", "values": ["authorised_prerelease"]}, "active_until": "release",
                          "evidence_quote": "telephone and Internet communications are blocked."}]}
    r = _resolve("transfer", spec, lambda i: i["query"]["route"] == "usda_wasde_lockup" and i["query"]["cutoff"].endswith("T10:00:00-04:00"))
    assert r
    for iid, (ans, gold, c) in r.items():
        assert c.policies[0].evidence[0].char_start is not None   # quote located in the real snapshot
        assert ans == gold, (iid, ans, gold)


def test_every_base_contract_has_an_anchor():
    import v2_splits
    for n in ("pilot", "transfer", "perturb", "perturb2", "modality"):
        s = v2_splits.get(n)
        for i in s.items:
            assert s.base(i)[0].anchor is not None, (n, i["id"])


def test_repair_core_only_drops_policy_cue_rules():
    """D-053: repair_core = repair minus the policy cue rules; on a contract whose only problem is a policy cue
    finding, repair narrows it and repair_core leaves it."""
    import inspect
    from routepit.v2 import verify as VF
    assert "repair_core" in VF.MODES
    src = inspect.getsource(VF.verify)
    assert src.index('if mode == "repair_core"') < src.index("no_restriction_wording")


def test_fcr_ignores_invalid_outputs():
    """ROADMAP_V3 08: an invalid output on a gold-UNRESOLVED item is not a false certification."""
    from routepit.evaluation.metrics import point_metrics
    items = [{"id": "a", "base_id": "a", "variant_dim": None, "query": {"cutoff": "x"}, "labels": {"strict": "UNRESOLVED"}},
             {"id": "b", "base_id": "b", "variant_dim": None, "query": {"cutoff": "x"}, "labels": {"strict": "UNRESOLVED"}}]
    m = point_metrics(items, {"a": "INVALID", "b": "AVAILABLE"}, "strict")
    assert m["fcr"] == 0.5 and m["n_invalid"] == 1
