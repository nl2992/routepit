"""B3 unit tests (written before src/routepit/v2/temporal.py)."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from routepit.v2.temporal import Calendar, Instant, Unresolved, Window, evaluate

ET, LON = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
US, UK = Calendar.named("us_federal"), Calendar.named("uk_england")


def test_holiday_rules():
    assert date(2026, 7, 3) in US.holidays_for(2026)        # Jul 4 2026 is a Saturday -> observed Friday
    assert date(2026, 11, 26) in US.holidays_for(2026)      # 4th Thursday of November
    assert date(2026, 1, 19) in US.holidays_for(2026)       # 3rd Monday of January
    assert date(2026, 4, 3) in UK.holidays_for(2026)        # Good Friday (Easter 5 Apr 2026)
    assert date(2026, 12, 28) in UK.holidays_for(2026)      # Boxing Day on Saturday -> Monday 28th
    assert not US.is_business_day(date(2026, 12, 19))       # Saturday
    assert Calendar(extra_holidays={date(2026, 6, 1)}).holidays_for(2026) == {date(2026, 6, 1)}


def test_offset_and_clock():
    a = datetime(2026, 3, 10, 0, 0, tzinfo=ET)
    assert evaluate({"op": "offset", "minutes": 90}, a) == Instant(a + timedelta(minutes=90))
    r = evaluate({"op": "clock", "time": "08:30", "day": "anchor_day", "tz": "America/New_York"}, a)
    assert r == Instant(datetime(2026, 3, 10, 8, 30, tzinfo=ET))


def test_business_day_arithmetic_skips_weekends_and_holidays():
    a = datetime(2026, 7, 2, 12, tzinfo=ET)  # Thursday before the observed Jul 3 holiday
    r = evaluate({"op": "clock", "time": "09:00", "day": "next_business_day", "tz": "America/New_York", "calendar": "us_federal"}, a)
    assert r.at == datetime(2026, 7, 6, 9, tzinfo=ET)
    r = evaluate({"op": "clock", "time": "16:00", "day": {"business_days": -1}, "tz": "America/New_York", "calendar": "us_federal"},
                 datetime(2026, 7, 6, 8, tzinfo=ET))
    assert r.at == datetime(2026, 7, 2, 16, tzinfo=ET)


def test_weekly_window_first_starting_after_anchor():
    spec = {"op": "weekly", "weekday": "friday", "start": "18:00", "end": "20:00", "tz": "America/New_York"}
    thu = datetime(2026, 2, 5, 10, tzinfo=ET)
    assert evaluate(spec, thu) == Window(datetime(2026, 2, 6, 18, tzinfo=ET), datetime(2026, 2, 6, 20, tzinfo=ET))
    fri_late = datetime(2026, 2, 6, 19, tzinfo=ET)  # inside this week's window: it started before the record existed
    assert evaluate(spec, fri_late).lower == datetime(2026, 2, 13, 18, tzinfo=ET)


def test_daily_window():
    spec = {"op": "daily", "start": "02:00", "end": "06:00", "tz": "America/New_York"}
    a = datetime(2026, 2, 5, 22, tzinfo=ET)
    assert evaluate(spec, a) == Window(datetime(2026, 2, 6, 2, tzinfo=ET), datetime(2026, 2, 6, 6, tzinfo=ET))


def test_time_zones_and_dst():
    summer = evaluate({"op": "clock", "time": "09:30", "day": "anchor_day", "tz": "Europe/London"}, datetime(2026, 7, 1, tzinfo=LON))
    assert summer.at.astimezone(timezone.utc).hour == 8
    winter = evaluate({"op": "clock", "time": "09:30", "day": "anchor_day", "tz": "Europe/London"}, datetime(2026, 1, 7, tzinfo=LON))
    assert winter.at.astimezone(timezone.utc).hour == 9
    # weekly window across the US spring-forward weekend keeps local wall-clock time
    w = evaluate({"op": "weekly", "weekday": "sunday", "start": "18:00", "end": "20:00", "tz": "America/New_York"},
                 datetime(2026, 3, 6, tzinfo=ET))
    assert w.lower.astimezone(timezone.utc).hour == 22  # EDT after 8 Mar 2026
    # nonexistent local time (02:30 on 8 Mar 2026) is unresolved, not silently shifted
    assert isinstance(evaluate({"op": "clock", "time": "02:30", "day": "anchor_day", "tz": "America/New_York"},
                               datetime(2026, 3, 8, tzinfo=ET)), Unresolved)


def test_date_only_and_unsupported():
    a = datetime(2026, 5, 12, 15, tzinfo=ET)
    r = evaluate({"op": "date_only", "day": "anchor_day", "tz": "America/New_York"}, a)
    assert r == Window(datetime(2026, 5, 12, tzinfo=ET), datetime(2026, 5, 13, tzinfo=ET))
    assert isinstance(evaluate({"op": "unsupported", "reason": "depends on an unpublished queue"}, a), Unresolved)
    assert isinstance(evaluate({"op": "weekly", "weekday": "fryday", "start": "18:00", "end": "20:00", "tz": "America/New_York"}, a), Unresolved)
    assert isinstance(evaluate({"op": "clock", "time": "25:00", "day": "anchor_day", "tz": "America/New_York"}, a), Unresolved)
    assert isinstance(evaluate({"op": "clock", "time": "09:00", "day": "anchor_day", "tz": "Mars/Base"}, a), Unresolved)
