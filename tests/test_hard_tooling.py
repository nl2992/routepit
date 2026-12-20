import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def test_validator_on_template(tmp_path):
    import hard_validate
    c = json.loads((ROOT / "benchmarks/routepit_hard/case_template.json").read_text(encoding="utf-8"))
    base = dict(c, id="example_01", variant_dim=None)
    (tmp_path / "cases.jsonl").write_text("\n".join(json.dumps(x) for x in (base, c)), encoding="utf-8")
    (tmp_path / "pairs.jsonl").write_text(json.dumps({"a": "example_01", "b": c["id"], "kind": "purpose"}), encoding="utf-8")
    man = tmp_path / "m.jsonl"
    man.write_text(json.dumps({"doc_id": "example_release_policy"}), encoding="utf-8")
    rep, _ = hard_validate.validate(tmp_path, man)
    assert rep["errors"] == [] and rep["coverage"]["pairs"] == 1 and rep["labelled"] == 0
    man.write_text("", encoding="utf-8")
    rep, _ = hard_validate.validate(tmp_path, man)
    assert any("unknown doc_id" in e for e in rep["errors"])


def test_hard_split_is_locked_not_dev():
    from routepit.v2.provenance import DEV_SPLITS, LOCKED_SPLITS
    assert "routepit_hard" in LOCKED_SPLITS and "routepit_hard" not in DEV_SPLITS
