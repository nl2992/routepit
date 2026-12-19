"""Three-valued access resolver: U = A and P and V over a TemporalContract (docs/problem_definition.md).

Availability time is treated as lying in (lower, upper]:
  - lower: the route's own lower bound if it has one, else the record's publication clock (nothing is available
    through any route before the source published it), else -inf.
  - upper: from the route's evidence (exact / interval); `typical` and `unknown` give no upper bound unless an
    explicit, named assumption supplies one (practical regime, decision_log D-007).
Strong-Kleene conjunction: any FALSE -> UNAVAILABLE; all TRUE -> AVAILABLE; else UNRESOLVED.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

from routepit.contract import Access, TemporalContract, TimeValue

NEG_INF = datetime.min.replace(tzinfo=timezone.utc)
POS_INF = datetime.max.replace(tzinfo=timezone.utc)
TRUE, FALSE, UNKNOWN = "T", "F", "U"


@dataclass(frozen=True)
class Assumption:
    """A named practical-regime bound: given the record's anchor time, returns (lower, upper) for a route."""
    name: str
    bound: Callable[[datetime], tuple[Optional[datetime], Optional[datetime]]] = lambda a: (None, None)
    # Route-relative tolerance (transfer split, D-027): the route is available within this long after the lower bound the
    # contract itself gives the route. A contract with no route lower bound (e.g. the null contract) gains nothing from it.
    route_tolerance: Optional[timedelta] = None


def _tv_bounds(tv: Optional[TimeValue]) -> tuple[Optional[datetime], Optional[datetime]]:
    if tv is None:
        return None, None
    if tv.state == "exact":
        return tv.value - timedelta(microseconds=1), tv.value
    if tv.state == "interval":
        return tv.lower, tv.upper
    if tv.state == "scheduled":
        return None, None  # a schedule alone proves nothing (temporal_ontology.md)
    return tv.lower, None  # typical / unknown: at most a lower bound


def anchor(c: TemporalContract) -> Optional[datetime]:
    for tv in (c.clocks.source_publication, c.clocks.scheduled_release):
        if tv is not None and tv.value is not None:
            return tv.value
    return None


def availability(c: TemporalContract, a: Access, t: datetime, assumption: Optional[Assumption] = None) -> str:
    lo, hi = _tv_bounds(a.route_availability)
    if assumption is not None and assumption.route_tolerance is not None and lo is not None and lo > NEG_INF:
        rhi = lo + assumption.route_tolerance
        hi = min(hi, rhi) if hi is not None else rhi
    if lo is None:
        plo, _ = _tv_bounds(c.clocks.source_publication)
        lo = plo
    if assumption is not None and anchor(c) is not None:
        alo, ahi = assumption.bound(anchor(c))
        if alo is not None:
            lo = max(lo, alo) if lo is not None else alo
        if ahi is not None:
            hi = min(hi, ahi) if hi is not None else ahi
    lo = lo or NEG_INF
    if t <= lo:
        return FALSE
    if hi is not None and t >= hi:
        return TRUE
    return UNKNOWN


def permission(c: TemporalContract, a: Access, purpose: str, t: datetime) -> str:
    verdict = TRUE
    for p in c.policy:
        if not p.in_force(t):
            continue
        ap = p.applies_to
        if ap.channels and a.route.channel not in ap.channels:
            continue
        if ap.recipient_classes and a.recipient_class not in ap.recipient_classes:
            continue
        if ap.purposes and purpose not in ap.purposes:
            continue
        if p.rule in ("embargo_until_public_release", "no_external_use_before_release", "licence_restricted"):
            return FALSE
        if p.rule == "unknown":
            verdict = UNKNOWN
    return verdict


def resolve(c: TemporalContract, route_id: str, recipient: str, purpose: str, t: datetime,
            assumption: Optional[Assumption] = None, require_validation: bool = False) -> str:
    a = next((x for x in c.access if x.route.endpoint == route_id and x.recipient_class == recipient), None)
    if a is None:
        return "UNRESOLVED"  # route not described by the documentation
    parts = [availability(c, a, t, assumption), permission(c, a, purpose, t)]
    if require_validation:
        lo, hi = _tv_bounds(c.clocks.validation_complete)
        parts.append(TRUE if hi is not None and t >= hi else FALSE if lo is not None and t <= lo else UNKNOWN)
    if FALSE in parts:
        return "UNAVAILABLE"
    if all(p == TRUE for p in parts):
        return "AVAILABLE"
    return "UNRESOLVED"
