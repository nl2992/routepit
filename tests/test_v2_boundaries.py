"""ROADMAP_V3 16: boundary semantics of the v2 temporal language and resolver: inclusive/exclusive endpoints,
time zones, DST gaps and folds, offsets across DST, windows across midnight, holiday shifts."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from routepit.v2.contract_v2 import ContractV2
from routepit.v2.resolver_v2 import resolve
from routepit.v2.temporal import Calendar, Instant, Unresolved, Window, evaluate

ET, LON, UTC = ZoneInfo("America/New_York"), ZoneInfo("Europe/London"), timezone.utc
Z = "0" * 64
EV = [{"doc_id": "d", "doc_sha256": Z, "span": "s"}]


def clock(t, day="anchor_day", tz="America/New_York", **kw):
    return {"op": "clock", "time": t, "day": day, "tz": tz, **kw}


def test_dst_gap_is_unresolved_and_fold_takes_first():
    a = datetime(2026, 3, 8, tzinfo=ET)  # US spring forward 02:00 -> 03:00
    assert isinstance(evaluate(clock("02:30"), a), Unresolved)
    f = evaluate(clock("01:30"), datetime(2026, 11, 1, tzinfo=ET))  # fall back: 01:30 happens twice
    assert isinstance(f, Instant) and f.at.utcoffset() == timedelta(hours=-4)


def test_offset_is_elapsed_time_across_dst():
    a = datetime(2026, 3, 8, 1, 30, tzinfo=ET)  # EST
    r = evaluate({"op": "offset", "minutes": 120}, a)
    assert r.at.astimezone(UTC) - a.astimezone(UTC) == timedelta(minutes=120)
    assert r.at.astimezone(ET).hour == 4  # 01:30 EST + 2h elapsed = 04:30 EDT


def test_time_zones_are_respected():
    a = datetime(2026, 6, 10, 12, tzinfo=UTC)
    ny, lon = evaluate(clock("09:30"), a), evaluate(clock("09:30", tz="Europe/London"), a)
    assert ny.at.astimezone(UTC).hour == 13 and lon.at.astimezone(UTC).hour == 8
    # anchor day is taken in the expression's zone: 02:00 UTC is still the previous day in New York
    early = evaluate(clock("09:00"), datetime(2026, 6, 10, 2, tzinfo=UTC))
    assert early.at.date().day == 9


def test_date_only_is_whole_local_day_including_short_dst_day():
    w = evaluate({"op": "date_only", "day": "anchor_day", "tz": "America/New_York"}, datetime(2026, 3, 8, 12, tzinfo=ET))
    assert isinstance(w, Window) and w.upper.astimezone(UTC) - w.lower.astimezone(UTC) == timedelta(hours=23)


def test_daily_window_across_midnight_and_first_after_anchor():
    w = evaluate({"op": "daily", "start": "23:00", "end": "01:00", "tz": "America/New_York"}, datetime(2026, 5, 4, 12, tzinfo=ET))
    assert w.lower == datetime(2026, 5, 4, 23, tzinfo=ET) and w.upper == datetime(2026, 5, 5, 1, tzinfo=ET)
    w2 = evaluate({"op": "daily", "start": "23:00", "end": "01:00", "tz": "America/New_York"}, datetime(2026, 5, 4, 23, tzinfo=ET))
    assert w2.lower.day == 5  # a window starting exactly at the anchor is not "after" it


def test_holiday_shifts():
    us = Calendar.named("us_federal")
    # Tuesday after Labor Day (Mon 2026-09-07): previous business day is Friday 09-04
    p = evaluate(clock("08:30", day="previous_business_day", calendar="us_federal"), datetime(2026, 9, 8, 12, tzinfo=ET))
    assert p.at.date().isoformat() == "2026-09-04"
    assert not us.is_business_day(datetime(2026, 7, 3).date())  # July 4 2026 is Saturday -> observed Friday
    w = evaluate({"op": "weekly", "weekday": "friday", "start": "18:00", "end": "20:00", "tz": "America/New_York",
                  "calendar": "us_federal", "if_holiday": "previous"}, datetime(2026, 7, 1, 12, tzinfo=ET))
    assert w.lower.date().isoformat() == "2026-07-02"
    uk = evaluate(clock("07:00", day="next_business_day", tz="Europe/London", calendar="uk_england"), datetime(2026, 12, 24, 12, tzinfo=LON))
    assert uk.at.date().isoformat() == "2026-12-29"  # 25 Fri, 26 Sat -> substitute Mon 28


def _c(possession, policies=()):
    return ContractV2.model_validate({"record_id": "r", "anchor": datetime(2026, 3, 10, tzinfo=ET), "compiled_by": "test",
                                      "routes": [{"route_id": "w", "provider": "X", "channel": "website", "recipients": {"kind": "listed", "values": ["public"]},
                                                  "possession": possession}], "policies": list(policies)})


WIN = {"modality": "guaranteed_window", "lower": clock("08:30"), "upper": clock("08:35"), "evidence": EV}


def test_access_endpoints():
    at = lambda h, m, s=0: resolve(_c(WIN), "w", "public", "research_backtest", datetime(2026, 3, 10, h, m, s, tzinfo=ET)).final
    assert at(8, 30) == "UNAVAILABLE"  # at the earliest moment: not yet held (exclusive lower)
    assert at(8, 30, 1) == "UNRESOLVED"
    assert at(8, 34, 59) == "UNRESOLVED"
    assert at(8, 35) == "AVAILABLE"  # at the guaranteed time: held (inclusive upper)


def test_policy_active_until_is_exclusive():
    pol = {"policy_id": "e", "effect": "prohibit", "rule": "embargo", "recipients": {"kind": "all_with_evidence"},
           "purposes": {"kind": "all_with_evidence"}, "active_until": clock("10:00"), "evidence": EV}
    at = lambda h, m: resolve(_c(WIN, [pol]), "w", "public", "publication", datetime(2026, 3, 10, h, m, tzinfo=ET)).final
    assert at(9, 59) == "UNAVAILABLE" and at(10, 0) == "AVAILABLE"


def test_cutoff_in_other_zone_compares_instants():
    t = datetime(2026, 3, 10, 12, 35, tzinfo=UTC)  # = 08:35 EDT
    assert resolve(_c(WIN), "w", "public", "research_backtest", t).final == "AVAILABLE"


def mon(day, **kw):
    return {"op": "monthly", "day": day, "start": "09:30", "end": "10:00", "tz": "America/New_York", **kw}


def test_monthly_windows():
    """ROADMAP_V3 14b."""
    a = datetime(2026, 1, 20, 12, tzinfo=ET)
    assert evaluate(mon(15), a).lower == datetime(2026, 2, 15, 9, 30, tzinfo=ET)  # 15th already passed -> next month
    assert evaluate(mon(31), a).lower.date().isoformat() == "2026-01-31"
    assert evaluate(mon(31), datetime(2026, 2, 1, tzinfo=ET)).lower.date().isoformat() == "2026-02-28"  # clamped
    assert evaluate(mon("last"), datetime(2028, 2, 1, tzinfo=ET)).lower.date().isoformat() == "2028-02-29"
    # first Friday of the month (US jobs report style)
    assert evaluate(mon({"weekday": "friday", "nth": 1}), a).lower.date().isoformat() == "2026-02-06"
    assert evaluate(mon({"weekday": "monday", "nth": -1}), datetime(2026, 5, 1, tzinfo=ET)).lower.date().isoformat() == "2026-05-25"
    # 5th Friday does not exist in February 2026 -> next month that has one (May 2026)
    assert evaluate(mon({"weekday": "friday", "nth": 5}), datetime(2026, 2, 1, tzinfo=ET)).lower.date().isoformat() == "2026-05-29"
    # business-day forms with the US federal calendar: Jan 2026 starts Thu 1 Jan (holiday)
    us = {"calendar": "us_federal"}
    assert evaluate(mon({"business_day": 1}, **us), datetime(2025, 12, 31, tzinfo=ET)).lower.date().isoformat() == "2026-01-02"
    assert evaluate(mon({"business_day": 3}, **us), datetime(2025, 12, 31, tzinfo=ET)).lower.date().isoformat() == "2026-01-06"
    assert evaluate(mon("last_business_day", **us), datetime(2026, 5, 1, tzinfo=ET)).lower.date().isoformat() == "2026-05-29"
    # a holiday on the fixed day: shift or skip as the text says (4 July 2027 is a Sunday, observed Monday 5 July)
    j = datetime(2027, 6, 30, tzinfo=ET)
    assert evaluate(mon(5, if_holiday="next", **us), j).lower.date().isoformat() == "2027-07-06"
    assert evaluate(mon(5, if_holiday="skip", **us), j).lower.date().isoformat() == "2027-08-05"
    assert isinstance(evaluate(mon(0), a), Unresolved) and isinstance(evaluate(mon({"weekday": "friday", "nth": 9}), a), Unresolved)


def test_monotone_answers_and_why_the_condition_is_needed():
    """Proposition 3(b): monotone in t without permit end times; an ending permit breaks monotonicity."""
    pro = {"policy_id": "e", "effect": "prohibit", "rule": "embargo", "recipients": {"kind": "all_with_evidence"},
           "purposes": {"kind": "all_with_evidence"}, "active_until": clock("12:00"), "evidence": EV}
    per = {**pro, "policy_id": "x", "effect": "permit", "active_until": clock("09:00")}
    ORD = {"UNAVAILABLE": 0, "UNRESOLVED": 1, "AVAILABLE": 2}
    grid = [datetime(2026, 3, 10, 6, tzinfo=ET) + timedelta(minutes=15 * k) for k in range(40)]
    seq = lambda c: [ORD[resolve(c, "w", "public", "publication", t).final] for t in grid]
    ok = seq(_c(WIN, [pro]))
    assert all(b >= a for a, b in zip(ok, ok[1:]))
    bad = seq(_c({**WIN, "lower": clock("07:00"), "upper": clock("07:05")}, [pro, per]))
    assert any(b < a for a, b in zip(bad, bad[1:]))
