import json
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_modality_set_is_draft_synthetic_and_pairs_behave():
    items = [json.loads(l) for l in (ROOT / "benchmarks/modality/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    pairs = [json.loads(l) for l in (ROOT / "benchmarks/modality/pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(items) == 126 and all(i["label_status"].startswith("DRAFT") and i["origin"] == "synthetic" for i in items)
    assert not any(p["gold_differs"] for p in pairs if p["kind"] == "paraphrase")
    for k in {p["kind"] for p in pairs} - {"paraphrase"}:
        assert any(p["gold_differs"] for p in pairs if p["kind"] == k), k
