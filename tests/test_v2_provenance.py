import json

import pytest

from routepit.v2.provenance import stamp, write_result


def test_stamp_marks_development_and_hashes_inputs(tmp_path):
    p = stamp("B0", "transfer", ["benchmarks/transfer/cases.jsonl"])
    assert p["number_status"].startswith("DEVELOPMENT")
    assert len(p["inputs"]["benchmarks/transfer/cases.jsonl"]) == 64
    assert p["model"] == "none" and p["model_calls"] == 0
    out = tmp_path / "r.json"
    write_result(out, {"x": 1}, p)
    d = json.loads(out.read_text(encoding="utf-8"))
    assert d["provenance"]["tracker_item"] == "B0" and d["x"] == 1


def test_unknown_split_rejected():
    with pytest.raises(ValueError):
        stamp("B0", "nonsense", [])
