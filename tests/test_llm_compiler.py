"""Offline checks for the LLM compiler's spec -> contract step (no model calls)."""
from datetime import datetime, timezone

from routepit.compilation.llm_compiler import spec_to_tv

A = datetime(2026, 1, 9, 13, 30, tzinfo=timezone.utc)


def test_typical_never_gets_upper_bound():
    tv = spec_to_tv({"route_availability": {"state": "typical", "lower_offset_minutes": 0, "upper_offset_minutes": 3}}, A, "d")
    assert tv["state"] == "typical" and "upper" not in tv and tv["lower"] == A.isoformat()


def test_interval_needs_both_bounds_in_order():
    ok = spec_to_tv({"route_availability": {"state": "interval", "lower_offset_minutes": 0, "upper_offset_minutes": 1440}}, A, "d")
    bad = spec_to_tv({"route_availability": {"state": "interval", "lower_offset_minutes": 5, "upper_offset_minutes": 1}}, A, "d")
    assert ok["state"] == "interval" and bad["state"] == "typical"


def test_garbage_spec_is_unknown():
    assert spec_to_tv({"parse_error": "x"}, A, "d")["state"] == "unknown"


def test_v1_clock_and_day_rules():
    from zoneinfo import ZoneInfo
    from routepit.compilation.llm_compiler import spec_to_tv_v1
    et = ZoneInfo("America/New_York")
    a = datetime(2026, 11, 30, 0, 0, tzinfo=et)  # a Monday
    tv = spec_to_tv_v1({"route_availability": {"state": "interval", "lower": {"kind": "clock", "time": "08:30", "day": "anchor_day"},
                                               "upper": {"kind": "offset", "minutes": 515}}}, a, "d", et)
    assert tv["state"] == "interval" and tv["lower"].startswith("2026-11-30T08:30")
    pw = spec_to_tv_v1({"route_availability": {"state": "typical", "lower": {"kind": "clock", "time": "16:00", "day": "previous_working_day"}}}, a, "d", et)
    assert pw["lower"].startswith("2026-11-27T16:00")  # Friday
    day = spec_to_tv_v1({"route_availability": {"state": "interval", "lower": {"kind": "clock", "time": "00:00", "day": "anchor_day"},
                                                "upper": {"kind": "clock", "time": "00:00", "day": "next_day"}}}, a, "d", et)
    assert day["upper"].startswith("2026-12-01T00:00")
