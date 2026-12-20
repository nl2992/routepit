"""Certification gate (ROADMAP_V3 10b). Not used by the frozen arms (v2-frozen, v2-arm-b); an optional layer on top
of resolve(). An AVAILABLE answer stands only if every documented claim it rests on has a quote located in the
stored documentation (Evidence.char_start set by DocStore.locate). Otherwise the answer becomes UNRESOLVED.

Claims checked for an AVAILABLE answer:
  access    the route's possession claim, when the documented claim alone (no practical assumption) proves possession;
            if only a named practical assumption proves possession, the assumption is the stated basis and is not quoted;
  permission a permit that applies, and any prohibition whose scope covers the query but that has expired (the end of
            an embargo is a documented claim); the absence of any restriction cannot be quoted and is not checked;
  validity  the validation completion claim, when validation is required."""
from __future__ import annotations

from datetime import datetime

from .contract_v2 import ContractV2
from .resolver_v2 import YES, Answer, _active, access, resolve


def located(evs) -> bool:
    return any(getattr(e, "char_start", None) is not None for e in (evs or []))


def unsupported(c: ContractV2, route_id: str, recipient: str, purpose: str, t: datetime, assumption=None) -> list[str]:
    """Claims behind an AVAILABLE answer that lack a located quote (empty list = certified)."""
    miss = []
    r = c.route(route_id, recipient)
    if r is not None and access(c, route_id, recipient, t, None) == YES and not located(r.possession.evidence):
        miss.append("access:possession")
    for p in c.policies:
        cov = [p.routes.covers(route_id), p.recipients.covers(recipient), p.purposes.covers(purpose)]
        if all(x == "T" for x in cov):
            if p.effect == "permit" and _active(p, t, c.anchor) == "T" and not located(p.evidence):
                miss.append(f"permission:permit:{p.policy_id}")
            if p.effect == "prohibit" and _active(p, t, c.anchor) == "F" and not located(p.evidence):
                miss.append(f"permission:expired_prohibit:{p.policy_id}")
    v = c.validation
    if v is not None and v.required and not located((v.complete.evidence if v.complete else []) or v.evidence):
        miss.append("validity:complete")
    return miss


def certify(c: ContractV2, route_id: str, recipient: str, purpose: str, t: datetime, assumption=None) -> tuple[Answer, list[str]]:
    a = resolve(c, route_id, recipient, purpose, t, assumption)
    if a.final != "AVAILABLE":
        return a, []
    miss = unsupported(c, route_id, recipient, purpose, t, assumption)
    if miss:
        return Answer(a.access, a.permission, a.validity, "UNRESOLVED"), miss
    return a, []
