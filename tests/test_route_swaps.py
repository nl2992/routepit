import json
from pathlib import Path

from routepit.evaluation.metrics import swap_pairs

ITEMS = [json.loads(l) for l in (Path(__file__).parents[1] / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]


def test_swap_pairs_share_cutoff_and_base():
    pairs = swap_pairs(ITEMS)
    assert pairs
    for b, v in pairs:
        assert b["base_id"] == v["base_id"] and b["query"]["cutoff"] == v["query"]["cutoff"]


def test_some_swaps_change_gold():  # pilot GO criterion (a) needs >= 15% (D-005); this guards the data, not a result
    pairs = swap_pairs(ITEMS)
    changed = sum(b["labels"]["practical"] != v["labels"]["practical"] for b, v in pairs)
    assert changed / len(pairs) >= 0.15
