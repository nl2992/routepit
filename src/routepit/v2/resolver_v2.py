"""Factorised resolver for ContractV2 (ROADMAP_V2 B1/B2): returns access, permission and validity separately
(YES / NO / UNKNOWN) and the final answer by strong-Kleene conjunction. Same interval convention as v1: availability
time lies in (lower, upper]; the record's publication clock bounds a route from below when the route has no lower
bound of its own (anchor convention); a schedule or typical delay gives no upper bound unless a named practical
assumption (v1 Assumption objects) supplies one."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from routepit.v2.contract_v2 import ContractV2, PolicyV2, TimingClaim
from routepit.v2.temporal import Instant, Window, evaluate

NEG_INF = datetime.min.replace(tzinfo=timezone.utc)
YES, NO, UNK = "YES", "NO", "UNKNOWN"
_EPS = timedelta(microseconds=1)


def _pt(b, anchor) -> Optional[datetime]:
    """A bound as a datetime: concrete, or a temporal expression (instant -> itself; window -> its upper end)."""
    if b is None or isinstance(b, datetime):
        return b
    if anchor is None:
        return None
    r = evaluate(b, anchor)
    return r.at if isinstance(r, Instant) else r.upper if isinstance(r, Window) else None


def _win(b, anchor):
    if isinstance(b, dict) and anchor is not None:
        r = evaluate(b, anchor)
        if isinstance(r, Window):
            return r.lower, r.upper
        if isinstance(r, Instant):
            return r.at, r.at
    p = _pt(b, anchor)
    return p, p


def bounds(tc: Optional[TimingClaim], anchor) -> tuple[Optional[datetime], Optional[datetime]]:
    if tc is None:
        return None, None
    m = tc.modality
    if m == "observed":
        t = _pt(tc.at, anchor)
        return (t - _EPS, t) if t else (None, None)
    if m == "guaranteed_window":
        lo = _win(tc.lower, anchor)[0]
        hi = _win(tc.upper, anchor)[1]
        return lo, hi
    if m == "guaranteed_by":
        return _pt(tc.lower, anchor), _win(tc.upper, anchor)[1]
    if m == "date_only":
        lo, hi = _win(tc.at, anchor)
        return lo, hi
    if m in ("no_earlier_than", "typical"):
        return _win(tc.lower, anchor)[0] if tc.lower is not None else None, None
    if m == "scheduled":  # convention 3: a release time the route documentation states is a lower bound only
        return (_win(tc.at, anchor)[0] if tc.at is not None else None), None
    return None, None  # none


def access(c: ContractV2, route_id: str, recipient: str, t: datetime, assumption=None) -> str:
    r = c.route(route_id, recipient)
    if r is None:
        return UNK
    elig = r.recipients.covers(recipient)
    lo, hi = bounds(r.possession, c.anchor)
    if assumption is not None and getattr(assumption, "route_tolerance", None) is not None and lo is not None and lo > NEG_INF:
        rhi = lo + assumption.route_tolerance
        hi = min(hi, rhi) if hi is not None else rhi
    if lo is None:
        lo = bounds(c.publication, c.anchor)[0]
    if assumption is not None and c.anchor is not None:
        alo, ahi = assumption.bound(c.anchor)
        if alo is not None:
            lo = max(lo, alo) if lo is not None else alo
        if ahi is not None:
            hi = min(hi, ahi) if hi is not None else ahi
    lo = lo or NEG_INF
    if t <= lo:
        return NO
    if hi is not None and t >= hi:
        return YES if elig == "T" else UNK
    return UNK


def _active(p: PolicyV2, t: datetime, anchor) -> str:
    lo, hi = _pt(p.active_from, anchor), _pt(p.active_until, anchor)
    if p.active_until is not None and hi is None:
        return "U"
    return "T" if (lo is None or lo <= t) and (hi is None or t < hi) else "F"


def _applies(p: PolicyV2, route_id: str, recipient: str, purpose: str, t: datetime, anchor) -> str:
    parts = [_active(p, t, anchor), p.routes.covers(route_id), p.recipients.covers(recipient), p.purposes.covers(purpose)]
    return "F" if "F" in parts else "T" if all(x == "T" for x in parts) else "U"


def permission(c: ContractV2, route_id: str, recipient: str, purpose: str, t: datetime) -> str:
    permits = [_applies(p, route_id, recipient, purpose, t, c.anchor) for p in c.policies if p.effect == "permit"]
    if "T" in permits:
        return YES  # an explicit exception wins
    verdict = YES
    for p in c.policies:
        if p.effect != "prohibit":
            continue
        a = _applies(p, route_id, recipient, purpose, t, c.anchor)
        if a == "T":
            return NO
        if a == "U":
            verdict = UNK
    return verdict


def validity(c: ContractV2, t: datetime) -> str:
    v = c.validation
    if v is None or not v.required:
        return "NOT_REQUIRED"
    lo, hi = bounds(v.complete, c.anchor)
    return YES if hi is not None and t >= hi else NO if lo is not None and t <= lo else UNK


@dataclass(frozen=True)
class Answer:
    access: str
    permission: str
    validity: str
    final: str


def resolve(c: ContractV2, route_id: str, recipient: str, purpose: str, t: datetime, assumption=None) -> Answer:
    A = access(c, route_id, recipient, t, assumption) if c.route(route_id, recipient) else UNK
    P = permission(c, route_id, recipient, purpose, t)
    V = validity(c, t)
    parts = [A, P] + ([] if V == "NOT_REQUIRED" else [V])
    final = "UNAVAILABLE" if NO in parts else "AVAILABLE" if all(x == YES for x in parts) else "UNRESOLVED"
    if c.route(route_id, recipient) is None:
        final = "UNRESOLVED"
    return Answer(A, P, V, final)
