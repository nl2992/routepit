"""Turn a v2 compiler reply (prompts_v2.COMPILER_V2) into a ContractV2 (ROADMAP_V2 B7).

Only documentation-derived fields come from the model: possession timing, policies, validation. Route id, provider,
channel, recipient class, record anchor and publication clock come from the base contract the caller builds from
record metadata (same as the legacy runners). Missing or malformed model fields default to the safe value
(modality 'none', scope 'unspecified'); malformed time expressions are passed through unchanged so the verifier sees
them. Nothing is repaired here. Quotes are located in the DocStore; a quote that is not found keeps its text with the
document hash but no offsets, and the verifier reports it."""
from __future__ import annotations

from typing import Optional

from routepit.v2.contract_v2 import ContractV2
from routepit.v2.evidence import DocStore

MODALITIES = {"observed", "guaranteed_window", "guaranteed_by", "no_earlier_than", "date_only", "scheduled", "typical", "none"}
NEED = {"guaranteed_window": ("lower", "upper"), "guaranteed_by": ("upper",), "no_earlier_than": ("lower",), "date_only": ("at",), "scheduled": ("at",)}
PURPOSES = {"research_backtest", "trading_decision", "publication", "internal_review"}
RECIPIENTS = {"public", "registered_api_user", "subscriber", "authorised_prerelease", "internal_system"}


def _expr(x, tz: str, calendar: Optional[str]):
    if not isinstance(x, dict) or "op" not in x:
        return None
    e = dict(x)
    if e["op"] in ("clock", "date_only", "daily", "weekly", "monthly"):
        e.setdefault("tz", tz)
    if calendar and e["op"] in ("clock", "date_only", "weekly", "monthly"):
        e.setdefault("calendar", calendar)
    return e


def _evidence(quote, store: DocStore, docs: list[str]) -> list[dict]:
    if not isinstance(quote, str) or not quote.strip():
        return []
    ev = store.locate(quote, docs)
    if ev is not None:
        return [ev]
    d = next((store.get(x) for x in docs if store.get(x) is not None), None)
    return [{"doc_id": docs[0] if docs else "none", "doc_sha256": d.sha256 if d else "0" * 64, "span": quote.strip()[:400]}]


def _scope(x, allowed: set) -> dict:
    if not isinstance(x, dict):
        return {"kind": "unspecified"}
    k = x.get("kind")
    if k == "all_with_evidence":
        return {"kind": "all_with_evidence"}
    if k == "listed":
        vals = [v for v in x.get("values") or [] if v in allowed]
        return {"kind": "listed", "values": vals} if vals else {"kind": "unspecified"}
    return {"kind": "unspecified"}


def possession(spec: dict, store: DocStore, docs: list[str], tz: str, calendar: Optional[str]) -> dict:
    p = spec.get("possession") if isinstance(spec.get("possession"), dict) else {}
    m = p.get("modality") if p.get("modality") in MODALITIES else "none"
    tc = {"modality": m, "evidence": _evidence(p.get("evidence_quote"), store, docs)}
    for k in ("lower", "upper", "at"):
        e = _expr(p.get(k), tz, calendar)
        if e is not None:
            tc[k] = e
    if any(k not in tc for k in NEED.get(m, ())):  # incomplete claim -> no claim
        return {"modality": "none", "unknown_reason": f"incomplete {m}", "evidence": tc["evidence"]}
    if m == "none":
        tc = {"modality": "none", "unknown_reason": str(p.get("unknown_reason") or "no timing stated")[:200], "evidence": tc["evidence"]}
    return tc


def policies(spec: dict, store: DocStore, docs: list[str], tz: str, calendar: Optional[str]) -> list[dict]:
    out = []
    for k, p in enumerate(spec.get("policies") or []):
        if not isinstance(p, dict) or p.get("effect") not in ("prohibit", "permit"):
            continue
        ev = _evidence(p.get("evidence_quote"), store, docs)
        if not ev:
            continue  # a policy without a quote is dropped (permissive default); counted by the runner
        until = p.get("active_until")
        out.append({"policy_id": f"v2_{k}", "effect": p["effect"], "rule": str(p.get("rule") or "rule")[:80],
                    "purposes": _scope(p.get("purposes"), PURPOSES), "recipients": _scope(p.get("recipients"), RECIPIENTS),
                    "active_until": {"op": "offset", "minutes": 0} if until == "release" else _expr(until, tz, calendar),
                    "evidence": ev})
    return out


def validation(spec: dict, store: DocStore, docs: list[str], tz: str, calendar: Optional[str]) -> Optional[dict]:
    v = spec.get("validation")
    if not isinstance(v, dict) or v.get("required") is not True:
        return None
    e = _expr(v.get("complete"), tz, calendar)
    return {"required": True, "complete": {"modality": "guaranteed_by", "upper": e, "evidence": []} if e else None,
            "evidence": _evidence(v.get("evidence_quote"), store, docs)}


def compile_contract(spec: dict, base: ContractV2, route_id: str, store: DocStore, docs: list[str], tz: str,
                     calendar: Optional[str] = None, publication_from_possession: bool = False,
                     policy_route_scope: Optional[str] = None) -> ContractV2:
    """base: metadata contract (anchor, publication clock, the queried route with any possession); only the queried
    route's possession, the policies and validation are replaced by the model's reading.
    policy_route_scope (ROADMAP_V3 13b; None = frozen-arm behaviour, schema default all_with_evidence):
    "own" -> listed [route_id] (a policy read from this route's documents applies to this route only);
    "unspecified" -> route applicability unknown (permission UNKNOWN wherever the policy could apply)."""
    d = base.model_dump(mode="python")
    tc = possession(spec, store, docs, tz, calendar)
    for r in d["routes"]:
        if r["route_id"] == route_id:
            r["possession"] = tc
    if publication_from_possession:
        d["publication"] = tc
    d["policies"] = policies(spec, store, docs, tz, calendar)
    if policy_route_scope == "own":
        for p in d["policies"]:
            p["routes"] = {"kind": "listed", "values": [route_id]}
    elif policy_route_scope == "unspecified":
        for p in d["policies"]:
            p["routes"] = {"kind": "unspecified", "values": []}
    elif policy_route_scope is not None:
        raise ValueError(policy_route_scope)
    d["validation"] = validation(spec, store, docs, tz, calendar)
    d["compiled_by"], d["label_status"] = "compiler_v2", "model_output"
    return ContractV2.model_validate(d)
