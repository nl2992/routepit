from datetime import datetime, timezone

from routepit.v2.contract_v2 import ContractV2
from routepit.v2.value_ground import duration_mentions, ground, time_mentions

EV = [{"doc_id": "d", "doc_sha256": "0" * 64, "span": "The index is guaranteed to be available by 10:00 a.m. on release day."}]


def _c(poss):
    return ContractV2.model_validate({"record_id": "r", "anchor": datetime(2027, 1, 14, 0, 0, tzinfo=timezone.utc),
                                      "routes": [{"route_id": "w", "provider": "p", "channel": "website",
                                                  "recipients": {"kind": "listed", "values": ["public"]}, "possession": poss}],
                                      "compiled_by": "test"})


def test_mentions():
    assert 600 in time_mentions("by 10:00 a.m.") and 525 in time_mentions("at 8:45 a.m.") and 570 in time_mentions("9.30am")
    assert time_mentions("in 2026 there were 15 releases") == set()
    assert 1440 in duration_mentions("within one business day") and 120 in duration_mentions("up to 2 hours")


def test_reviewer_example_value_corruption():
    good = _c({"modality": "guaranteed_by", "upper": datetime(2027, 1, 14, 10, 0, tzinfo=timezone.utc), "evidence": EV})
    bad = _c({"modality": "guaranteed_by", "upper": datetime(2027, 1, 14, 9, 0, tzinfo=timezone.utc), "evidence": EV})
    assert ground(good, "w", "Europe/London").findings == []
    r = ground(bad, "w", "Europe/London")
    assert [f.cls for f in r.findings] == ["ungrounded_time"] and r.contract.routes[0].possession.modality == "none"


def test_missing_evidence_and_expressions():
    r = ground(_c({"modality": "guaranteed_by", "upper": {"op": "clock", "time": "10:00", "day": "anchor_day", "tz": "UTC"}, "evidence": []}), "w", "UTC")
    assert [f.cls for f in r.findings] == ["missing_evidence"]
    ok = ground(_c({"modality": "guaranteed_by", "upper": {"op": "clock", "time": "10:00", "day": "anchor_day", "tz": "UTC"}, "evidence": EV}), "w", "UTC")
    assert ok.findings == []
    off = ground(_c({"modality": "guaranteed_by", "upper": {"op": "offset", "minutes": 120}, "evidence": EV}), "w", "UTC")
    assert [f.cls for f in off.findings] == ["ungrounded_duration"]


def test_vg11_metadata_grounding():
    anchor_time = _c({"modality": "typical", "lower": datetime(2027, 1, 14, 9, 30, tzinfo=timezone.utc), "evidence": EV})
    anchor_time = ContractV2.model_validate(dict(anchor_time.model_dump(), anchor=datetime(2027, 1, 14, 9, 30, tzinfo=timezone.utc)))
    assert [f.cls for f in ground(anchor_time, "w", "UTC").findings] == ["ungrounded_time"]  # vg1 unchanged
    assert ground(anchor_time, "w", "UTC", metadata="the scheduled release time").findings == []  # equals the anchor
    other = _c({"modality": "typical", "lower": datetime(2027, 1, 14, 7, 0, tzinfo=timezone.utc), "evidence": EV})
    assert ground(other, "w", "UTC", metadata="release at 07:00 local time").findings == []
    assert ground(other, "w", "UTC", metadata="no time here").findings != []
