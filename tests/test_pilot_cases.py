import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
ITEMS = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
LABELS = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}


def test_thirty_bases_and_draft_status():
    assert len({i["base_id"] for i in ITEMS}) == 30
    assert all(i["label_status"].startswith(("DRAFT", "VERIFIED")) for i in ITEMS)


def test_labels_and_ids():
    assert len({i["id"] for i in ITEMS}) == len(ITEMS)
    for i in ITEMS:
        assert set(i["labels"]) == {"strict", "practical"} and set(i["labels"].values()) <= LABELS


def test_strict_never_more_certain_than_practical():
    # strict may only be UNRESOLVED where practical is definitive, never the opposite definitive answer
    for i in ITEMS:
        s, p = i["labels"]["strict"], i["labels"]["practical"]
        assert s == p or s == "UNRESOLVED", i["id"]


def test_evidence_present_for_definitive_practical_labels():
    for i in ITEMS:
        if i["labels"]["practical"] != "UNRESOLVED" and i["query"]["route"] != "local_store":
            assert i["evidence_docs"], i["id"]
