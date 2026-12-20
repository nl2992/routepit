"""Convert a v1 TemporalContract to ContractV2 (regression bridge, ROADMAP_V2 B2). Used to check that v2 semantics
reproduce every existing label from the hand contracts, and to score legacy compilers inside the v2 resolver.
v1 read an empty applies_to list as 'everything'; the bridge maps it to all_with_evidence, which is right for hand
contracts (written by a person) and is exactly the legacy compiler behaviour v2 removes."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from routepit.contract import TemporalContract, TimeValue
from routepit.resolution.resolver import anchor as v1_anchor
from routepit.v2.contract_v2 import ContractV2

Z = "0" * 64


def _ev(evs):
    return [{"doc_id": e.doc_id, "doc_sha256": e.doc_sha256, "span": e.span} for e in evs]


def timing(tv: Optional[TimeValue]) -> Optional[dict]:
    if tv is None:
        return None
    ev = _ev(tv.evidence)
    if tv.state == "exact":
        return {"modality": "observed", "at": tv.value, "evidence": ev}
    if tv.state == "interval":  # day-precision intervals stay windows: v1 hand contracts give explicit day bounds
        return {"modality": "guaranteed_window", "lower": tv.lower, "upper": tv.upper, "evidence": ev}
    if tv.state == "scheduled":
        return {"modality": "scheduled", "at": tv.value, "evidence": ev}
    if tv.state == "typical":
        return {"modality": "typical", "lower": tv.lower, "evidence": ev}
    return {"modality": "none", "lower": tv.lower, "unknown_reason": tv.unknown_reason, "evidence": ev}


def _scope(vals):
    return {"kind": "listed", "values": list(vals)} if vals else {"kind": "all_with_evidence"}


def from_v1(c: TemporalContract) -> ContractV2:
    routes = []
    for a in c.access:
        routes.append({"route_id": a.route.endpoint or a.route.channel, "provider": a.route.provider, "channel": a.route.channel,
                       "recipients": {"kind": "listed", "values": [a.recipient_class]}, "possession": timing(a.route_availability)})
    pols = []
    for p in c.policy:
        restrict = p.rule in ("embargo_until_public_release", "no_external_use_before_release", "licence_restricted")
        if not restrict and p.rule != "unknown":
            continue
        ap = p.applies_to
        chans = ap.channels
        route_ids = [a.route.endpoint or a.route.channel for a in c.access if a.route.channel in chans] if chans else []
        pols.append({"policy_id": p.policy_id, "effect": "prohibit", "rule": p.rule,
                     "routes": _scope(route_ids) if chans else {"kind": "all_with_evidence"},
                     "recipients": _scope(ap.recipient_classes),
                     "purposes": _scope(ap.purposes) if restrict else {"kind": "unspecified"},
                     "active_from": p.effective_from, "active_until": p.effective_to,
                     "evidence": _ev(p.evidence) or [{"doc_id": "none", "doc_sha256": Z, "span": "none"}]})
    pub = c.clocks.source_publication
    return ContractV2.model_validate({
        "record_id": c.record.record_id, "anchor": v1_anchor(c), "publication": timing(pub), "routes": routes, "policies": pols,
        "compiled_by": f"v1->{c.provenance.compiled_by}", "label_status": c.provenance.label_status or "model_output"})
