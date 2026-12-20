"""Temporal expression language for RoutePIT v2 (ROADMAP_V2 B3). Deterministic; no LLM.

A compiled TIME expression is a small JSON object evaluated against a record anchor:
  {"op": "offset", "minutes": N}                                   anchor + N minutes
  {"op": "clock", "time": "HH:MM", "day": DAY, "tz": TZ, ["calendar": CAL]}
  {"op": "date_only", "day": DAY, "tz": TZ}                        whole local day [00:00, next 00:00)
  {"op": "daily",  "start": "HH:MM", "end": "HH:MM", "tz": TZ}     first daily window starting after the anchor
  {"op": "weekly", "weekday": "friday", "start": .., "end": .., "tz": TZ, ["calendar": CAL, "if_holiday": "skip|previous|next"]}
  {"op": "monthly", "day": MDAY, "start": .., "end": .., "tz": TZ, ["calendar": CAL, "if_holiday": "skip|previous|next"]}
      first monthly window starting after the anchor (ROADMAP_V3 14b; not emitted by the frozen prompts). MDAY is a
      day of month 1..31 (clamped to the month's last day), "last", "last_business_day", {"business_day": k}
      (k-th business day of the month) or {"weekday": "friday", "nth": n} (n = 1..5, or -1 for the last)
  {"op": "unsupported" | "ambiguous", "reason": "..."}             -> Unresolved (the predicate stays UNKNOWN)
DAY is "anchor_day", "next_day", "previous_day", "next_business_day", "previous_business_day" or {"business_days": k}.
Business days use a Calendar: weekends plus rule-based public holidays ("us_federal": 5 U.S.C. 6103 with weekend
observance; "uk_england": England and Wales bank holidays with substitute days) and caller-supplied extra dates.
One-off holidays (e.g. state funerals) are not in the rules and must be passed as extra dates.
Local wall-clock times are converted with zoneinfo; a local time that does not exist (DST gap) is Unresolved, and an
ambiguous one (DST fold) takes the first occurrence. Malformed input never raises: it returns Unresolved."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional, Union
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


@dataclass(frozen=True)
class Instant:
    at: datetime


@dataclass(frozen=True)
class Window:
    lower: datetime
    upper: datetime


@dataclass(frozen=True)
class Unresolved:
    reason: str


Result = Union[Instant, Window, Unresolved]


# ------------------------------------------------------------------------------------------------ calendars --------
def _nth_weekday(y, m, wd, n):
    d = date(y, m, 1)
    d += timedelta(days=(wd - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(y, m, wd):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    return d - timedelta(days=(d.weekday() - wd) % 7)


def _easter(y):  # anonymous Gregorian algorithm
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    return date(y, month, (h + l - 7 * m + 114) % 31 + 1)


def _us_federal(y):
    def obs(d):
        return d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d
    hs = {obs(date(y, 1, 1)), _nth_weekday(y, 1, 0, 3), _nth_weekday(y, 2, 0, 3), _last_weekday(y, 5, 0), obs(date(y, 6, 19)),
          obs(date(y, 7, 4)), _nth_weekday(y, 9, 0, 1), _nth_weekday(y, 10, 0, 2), obs(date(y, 11, 11)), _nth_weekday(y, 11, 3, 4),
          obs(date(y, 12, 25))}
    nxt = date(y + 1, 1, 1)
    if nxt.weekday() == 5:  # New Year's Day on a Saturday is observed on 31 December
        hs.add(date(y, 12, 31))
    return {d for d in hs if d.year == y}


def _uk_england(y):
    e = _easter(y)
    hs = {e - timedelta(days=2), e + timedelta(days=1), _nth_weekday(y, 5, 0, 1), _last_weekday(y, 5, 0), _last_weekday(y, 8, 0)}
    ny = date(y, 1, 1)
    hs.add(ny + timedelta(days={5: 2, 6: 1}.get(ny.weekday(), 0)))
    xmas, box = date(y, 12, 25), date(y, 12, 26)
    if xmas.weekday() == 5:
        hs |= {date(y, 12, 27), date(y, 12, 28)}
    elif xmas.weekday() == 6:
        hs |= {date(y, 12, 26), date(y, 12, 27)}
    elif box.weekday() == 5:
        hs |= {xmas, date(y, 12, 28)}
    else:
        hs |= {xmas, box}
    return hs


RULES = {"us_federal": _us_federal, "uk_england": _uk_england}


@dataclass(frozen=True)
class Calendar:
    rules: Optional[str] = None
    extra_holidays: frozenset = field(default_factory=frozenset)
    weekend: tuple = (5, 6)

    def __init__(self, rules: Optional[str] = None, extra_holidays=(), weekend=(5, 6)):
        object.__setattr__(self, "rules", rules)
        object.__setattr__(self, "extra_holidays", frozenset(extra_holidays))
        object.__setattr__(self, "weekend", tuple(weekend))

    @classmethod
    def named(cls, name: Optional[str], extra=()) -> "Calendar":
        if name is not None and name not in RULES:
            raise KeyError(name)
        return cls(name, extra)

    def holidays_for(self, y: int) -> set:
        base = RULES[self.rules](y) if self.rules else set()
        return base | {d for d in self.extra_holidays if d.year == y}

    def is_business_day(self, d: date) -> bool:
        return d.weekday() not in self.weekend and d not in self.holidays_for(d.year)

    def shift(self, d: date, k: int) -> date:
        step = 1 if k > 0 else -1
        for _ in range(abs(k)):
            d += timedelta(days=step)
            while not self.is_business_day(d):
                d += timedelta(days=step)
        return d


def _month_day(y: int, m: int, spec, cal: "Calendar") -> Optional[date]:
    last = (date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)) - timedelta(days=1)
    if isinstance(spec, bool):
        raise ValueError(spec)
    if isinstance(spec, int):
        if not 1 <= spec <= 31:
            raise ValueError(spec)
        return date(y, m, min(spec, last.day))
    if spec == "last":
        return last
    if spec == "last_business_day":
        return last if cal.is_business_day(last) else cal.shift(last, -1)
    if isinstance(spec, dict) and isinstance(spec.get("business_day"), int) and spec["business_day"] >= 1:
        d = date(y, m, 1)
        d = d if cal.is_business_day(d) else cal.shift(d, 1)
        d = cal.shift(d, spec["business_day"] - 1) if spec["business_day"] > 1 else d
        return d if d.month == m else None
    if isinstance(spec, dict) and "weekday" in spec:
        wd, n = WEEKDAYS.index(str(spec["weekday"]).lower()), spec.get("nth")
        if n == -1:
            return _last_weekday(y, m, wd)
        if isinstance(n, int) and 1 <= n <= 5:
            d = _nth_weekday(y, m, wd, n)
            return d if d.month == m else None
    raise ValueError(spec)


# ----------------------------------------------------------------------------------------------- evaluation -------
def _tz(name):
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        return None


def _hm(s):
    hh, mm = (int(x) for x in str(s).split(":")[:2])
    if not (0 <= hh <= 24 and 0 <= mm < 60) or (hh == 24 and mm):
        raise ValueError(s)
    return hh, mm


def _local(d: date, hh: int, mm: int, tz) -> Optional[datetime]:
    """Aware datetime for a local wall-clock time; None if it falls in a DST gap."""
    if hh == 24:
        d, hh = d + timedelta(days=1), 0
    naive = datetime.combine(d, time(hh, mm))
    dt = naive.replace(tzinfo=tz, fold=0)
    back = dt.astimezone(timezone.utc).astimezone(tz)
    if back.replace(tzinfo=None) != naive:
        return None
    return dt


def _day(spec, anchor: datetime, tz, cal: Calendar) -> Optional[date]:
    d = anchor.astimezone(tz).date()
    if spec == "anchor_day":
        return d
    if spec == "next_day":
        return d + timedelta(days=1)
    if spec == "previous_day":
        return d - timedelta(days=1)
    if spec == "next_business_day":
        return cal.shift(d, 1)
    if spec == "previous_business_day":
        return cal.shift(d, -1)
    if isinstance(spec, dict) and isinstance(spec.get("business_days"), int):
        return cal.shift(d, spec["business_days"])
    return None


def evaluate(expr: dict, anchor: datetime, calendar: Optional[Calendar] = None) -> Result:
    if not isinstance(expr, dict):
        return Unresolved("not an object")
    op = expr.get("op")
    if op in ("unsupported", "ambiguous"):
        return Unresolved(f"{op}: {expr.get('reason', '')}".strip())
    try:
        if op == "offset":
            # elapsed time, not wall-clock time: aware arithmetic in a DST zone would add wall time (ROADMAP_V3 16)
            return Instant((anchor.astimezone(timezone.utc) + timedelta(minutes=float(expr["minutes"]))).astimezone(anchor.tzinfo))
        tz = _tz(expr.get("tz", "UTC"))
        if tz is None:
            return Unresolved(f"unknown time zone {expr.get('tz')!r}")
        cal = calendar or Calendar.named(expr.get("calendar"))
        if op in ("clock", "date_only"):
            d = _day(expr.get("day", "anchor_day"), anchor, tz, cal)
            if d is None:
                return Unresolved(f"unknown day reference {expr.get('day')!r}")
            if op == "date_only":
                return Window(_local(d, 0, 0, tz), _local(d + timedelta(days=1), 0, 0, tz))
            at = _local(d, *_hm(expr["time"]), tz)
            return Instant(at) if at is not None else Unresolved("local time does not exist (DST gap)")
        if op == "monthly":
            sh, sm = _hm(expr["start"])
            eh, em = _hm(expr["end"])
            loc = anchor.astimezone(tz)
            y, m = loc.year, loc.month
            for _ in range(60):  # first window starting strictly after the anchor
                d = _month_day(y, m, expr["day"], cal)
                if d is not None and not cal.is_business_day(d) and expr.get("if_holiday") in ("previous", "next", "skip"):
                    mode = expr["if_holiday"]
                    d = None if mode == "skip" else cal.shift(d, -1 if mode == "previous" else 1)
                if d is not None:
                    lo, hi = _local(d, sh, sm, tz), _local(d, eh, em, tz)
                    if lo is None or hi is None:
                        return Unresolved("window boundary does not exist (DST gap)")
                    if hi <= lo:
                        hi = _local(d + timedelta(days=1), eh, em, tz)
                    if lo > anchor:
                        return Window(lo, hi)
                y, m = (y + 1, 1) if m == 12 else (y, m + 1)
            return Unresolved("no window found within 60 periods")
        if op in ("daily", "weekly"):
            sh, sm = _hm(expr["start"])
            eh, em = _hm(expr["end"])
            d = anchor.astimezone(tz).date()
            if op == "weekly":
                wd = WEEKDAYS.index(str(expr["weekday"]).lower())
                d += timedelta(days=(wd - d.weekday()) % 7)
                step = 7
            else:
                step = 1
            for _ in range(60):  # first window starting strictly after the anchor
                run_day = d
                if op == "weekly" and not cal.is_business_day(d) and expr.get("if_holiday") in ("previous", "next", "skip"):
                    mode = expr["if_holiday"]
                    run_day = None if mode == "skip" else cal.shift(d, -1 if mode == "previous" else 1)
                if run_day is not None:
                    lo, hi = _local(run_day, sh, sm, tz), _local(run_day, eh, em, tz)
                    if lo is None or hi is None:
                        return Unresolved("window boundary does not exist (DST gap)")
                    if hi <= lo:
                        hi = _local(run_day + timedelta(days=1), eh, em, tz)
                    if lo > anchor:
                        return Window(lo, hi)
                d += timedelta(days=step)
            return Unresolved("no window found within 60 periods")
    except (KeyError, ValueError, TypeError) as e:
        return Unresolved(f"malformed {op}: {type(e).__name__}")
    return Unresolved(f"unknown op {op!r}")
