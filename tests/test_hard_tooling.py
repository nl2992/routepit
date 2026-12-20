import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments/v2"))


def _pair(tmp_path):
    c = json.loads((ROOT / "benchmarks/routepit_hard/case_template.json").read_text(encoding="utf-8"))
    base = dict(c, id="example_01", variant_dim=None, query=dict(c["query"], purpose="research_backtest"))
    return base, c


def _write(tmp_path, cases, pairs, docs=("example_release_policy",)):
    (tmp_path / "cases.jsonl").write_text("\n".join(json.dumps(x) for x in cases), encoding="utf-8")
    (tmp_path / "pairs.jsonl").write_text("\n".join(json.dumps(p) for p in pairs), encoding="utf-8")
    man = tmp_path / "m.jsonl"
    man.write_text("\n".join(json.dumps({"doc_id": d}) for d in docs), encoding="utf-8")
    return man


def test_validator_on_template(tmp_path):
    import hard_validate
    base, c = _pair(tmp_path)
    man = _write(tmp_path, (base, c), [{"a": "example_01", "b": c["id"], "kind": "purpose"}])
    rep, _ = hard_validate.validate(tmp_path, man)
    assert rep["errors"] == [] and rep["coverage"]["pairs"] == 1 and rep["labelled"] == 0
    assert rep["ineligible"]  # two fictional cases are far below the protocol targets
    man.write_text("", encoding="utf-8")
    rep, _ = hard_validate.validate(tmp_path, man)
    assert any("unknown doc_id" in e for e in rep["errors"])


def test_minimal_pair_rejects_extra_change(tmp_path):
    import hard_validate
    base, c = _pair(tmp_path)
    c2 = dict(c, query=dict(c["query"], cutoff="2027-04-14T09:20:00+01:00"))  # purpose pair that also moves the cutoff
    man = _write(tmp_path, (base, c2), [{"a": "example_01", "b": c2["id"], "kind": "purpose"}])
    rep, _ = hard_validate.validate(tmp_path, man)
    assert any("also differs" in e and "query.cutoff" in e for e in rep["errors"])
    same = dict(c, query=dict(base["query"]))  # declared purpose pair with the same purpose
    man = _write(tmp_path, (base, same), [{"a": "example_01", "b": same["id"], "kind": "purpose"}])
    rep, _ = hard_validate.validate(tmp_path, man)
    assert any("does not change" in e for e in rep["errors"])


def test_annotation_requirements_and_lock(tmp_path):
    import hard_lock
    import hard_validate
    base, c = _pair(tmp_path)
    lab = {"strict": "UNAVAILABLE", "practical": "UNAVAILABLE"}
    one = dict(c, annotations=[dict(lab, annotator="A")], adjudication=dict(lab, adjudicator="C"), labels=lab)
    assert any("need 2" in e for e in hard_validate.annotation_errors(one))
    two = dict(one, annotations=[dict(lab, annotator="A"), dict(lab, annotator="B")])
    assert hard_validate.annotation_errors(two) == []
    assert any("differ" in e for e in hard_validate.annotation_errors(dict(two, labels={"strict": "AVAILABLE", "practical": "UNAVAILABLE"})))
    b2 = dict(base, annotations=two["annotations"], adjudication=two["adjudication"], labels=lab)
    man = _write(tmp_path, (b2, two), [{"a": "example_01", "b": c["id"], "kind": "purpose"}])
    rep, cases = hard_validate.validate(tmp_path, man)
    assert rep["labelled"] == 2 and rep["errors"] == []
    assert "below protocol targets" in hard_lock.check(rep, cases, None, "")
    assert "not found" in hard_lock.check(rep, cases, "D-999", "## D-072 x")
    assert hard_lock.check(rep, cases, "D-072", "## D-072 (date) waiver") is None


def test_hard_adapter_units_and_base(tmp_path):
    import hard_split
    base, c = _pair(tmp_path)
    (tmp_path / "doc.txt").write_text("The index is released at 09:30.", encoding="utf-8")
    import hashlib
    sha = hashlib.sha256((tmp_path / "doc.txt").read_bytes()).hexdigest()
    man = tmp_path / "m.jsonl"
    man.write_text(json.dumps({"doc_id": "example_release_policy", "path": str(tmp_path / "doc.txt"), "sha256": sha}), encoding="utf-8")
    (tmp_path / "cases.jsonl").write_text("\n".join(json.dumps(x) for x in (base, c)), encoding="utf-8")
    h = hard_split.Hard(tmp_path, man)
    assert len(h.units()) == 1 and h.item_unit(base) == h.item_unit(c)  # one compile per route and document set
    k, _ = h.base(c)
    assert k.anchor.isoformat() == c["record"]["anchor"] and k.routes[0].possession.modality == "none" and not k.policies
    assert h.assumption(c, "practical") is None
    a = hard_split.assumption_from_spec({"name": "x", "lower_minutes": 0, "upper_minutes": 5})
    lo, hi = a.bound(k.anchor)
    assert (hi - lo).total_seconds() == 300


def test_hard_split_is_locked_not_dev():
    from routepit.v2.provenance import DEV_SPLITS, LOCKED_SPLITS
    assert "routepit_hard" in LOCKED_SPLITS and "routepit_hard" not in DEV_SPLITS


def test_hard_adapter_end_to_end_smoke(tmp_path):
    """compile -> verify(repair_core) -> resolve on the fictional template (base contract has no publication clock)."""
    import hashlib
    from datetime import datetime
    import hard_split
    from routepit.v2.compiler_v2 import compile_contract
    from routepit.v2.resolver_v2 import resolve
    from routepit.v2.verify import verify
    base, c = _pair(tmp_path)
    text = "Pre-release access is granted to accredited recipients. The index is guaranteed to be released by 09:30 on release day."
    (tmp_path / "doc.txt").write_text(text, encoding="utf-8")
    man = tmp_path / "m.jsonl"
    man.write_text(json.dumps({"doc_id": "example_release_policy", "path": str(tmp_path / "doc.txt"),
                               "sha256": hashlib.sha256((tmp_path / "doc.txt").read_bytes()).hexdigest()}), encoding="utf-8")
    (tmp_path / "cases.jsonl").write_text("\n".join(json.dumps(x) for x in (base, c)), encoding="utf-8")
    h = hard_split.Hard(tmp_path, man)
    u = h.units()[0]
    spec = {"possession": {"modality": "guaranteed_by", "upper": {"op": "clock", "time": "09:30", "day": "anchor_day"},
                           "evidence_quote": "The index is guaranteed to be released by 09:30 on release day."}, "policies": []}
    k, pub = h.base(base)
    tz, cal = h.ctx(base)
    cc = compile_contract(spec, k, base["query"]["route"], h.store, u["docs"], tz, cal, pub)
    rep = verify(cc, "repair_core", h.store, u["docs"])
    assert rep.findings == []
    q = base["query"]
    rec = base["route_recipients"][0]
    early = resolve(rep.contract, q["route"], rec, q["purpose"], datetime.fromisoformat("2027-04-14T09:10:00+01:00")).final
    late = resolve(rep.contract, q["route"], rec, q["purpose"], datetime.fromisoformat("2027-04-14T09:31:00+01:00")).final
    assert early == "UNRESOLVED" and late == "AVAILABLE"


def test_hard_registered_in_split_registry():
    import v2_splits
    assert type(v2_splits.get("routepit_hard")).__name__ == "Hard"


def test_hard_direct_qa_cap_and_lock_guard():
    import hard_direct_qa
    assert hard_direct_qa.cap_for(500, 1) == 510 and hard_direct_qa.cap_for(600, 2) == 1224 and hard_direct_qa.cap_for(700, 2) == 1250
    import pytest
    with pytest.raises(SystemExit):  # no LOCK.json in the repo: refuses to call
        hard_direct_qa.main(["--system", "qa", "--max-calls", "1"])
