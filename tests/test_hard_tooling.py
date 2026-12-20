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
