"""Semantic verification and targeted repair for ContractV2 (ROADMAP_V2 B5). Deterministic; no LLM judge.

Error classes (field path -> finding):
  quote_not_found        evidence span not in the stored document            -> request re-extraction (model) ; field set to none
  unsupported_guarantee  guaranteed_* modality, span has no guarantee words  -> downgrade: stated time -> scheduled, else typical
  invalid_expression     a temporal expression evaluates to Unresolved       -> request recompile (model) ; field set to none
  inverted_window        lower bound after upper bound                       -> request recompile (model) ; field set to none
  overextended_scope     listed purposes / recipients the span does not name -> narrow to the supported ones
  unsupported_blanket    all_with_evidence without blanket wording           -> narrow to supported cues, else unspecified
  no_restriction_wording prohibit policy whose span has no restriction words -> scope -> unspecified (permission UNKNOWN)
  unrepresentable        op unsupported / ambiguous                          -> kept: the predicate stays UNKNOWN
Model repair is reserved for findings whose action is 'model_repair'; this module only lists them.

Ablation modes (B5): 'none' (contract as compiled), 'verify' (findings only, contract unchanged),
'reject' (any finding on a route or policy -> that part becomes unknown: route possession none, policy scope
unspecified), 'repair' (deterministic repairs above), 'full' = repair + model repair (run in B7).
'repair_core' (D-053, declared after v2-frozen for RoutePIT-Hard only): 'repair' without the three policy cue rules
(no_restriction_wording, overextended_scope, unsupported_blanket); quote, expression, window and guarantee checks kept.
The other modes are unchanged."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Optional

from routepit.v2.contract_v2 import ContractV2
from routepit.v2.evidence import DocStore, scope as span_scope, supports
from routepit.v2.temporal import Unresolved, evaluate

MODES = ("none", "verify", "reject", "repair", "full", "repair_core")


@dataclass
class Finding:
    cls: str
    path: str
    action: str  # downgrade / narrow / unspecified / none_field / model_repair / keep
    detail: str = ""


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    model_repair: list[str] = field(default_factory=list)  # paths that need a model call (B7 'full')
    contract: Optional[ContractV2] = None


def _spans(evs) -> str:
    return " ".join(e.get("span", "") if isinstance(e, dict) else e.span for e in evs)


def _check_quotes(evs, store: Optional[DocStore], docs: list[str]) -> bool:
    if store is None:
        return True
    for e in evs:
        span = e["span"] if isinstance(e, dict) else e.span
        if store.locate(span, docs) is None:
            return False
    return True


def _exprs(tc: dict):
    for k in ("lower", "upper", "at"):
        v = tc.get(k)
        if isinstance(v, dict):
            yield k, v


def verify(c: ContractV2, mode: str = "repair", store: Optional[DocStore] = None, docs: Optional[list[str]] = None) -> Report:
    if mode not in MODES:
        raise ValueError(mode)
    docs = docs or []
    d = c.model_dump(mode="python")
    rep = Report()
    if mode == "none":
        rep.contract = c
        return rep
    bad_parts = set()

    # ------------------------------------------------------------------------------------------ routes ----------
    for ri, r in enumerate(d["routes"]):
        tc, path = r["possession"], f"routes[{ri}].possession"
        span = _spans(tc.get("evidence", []))
        m = tc["modality"]
        if tc.get("evidence") and not _check_quotes(tc["evidence"], store, docs):
            rep.findings.append(Finding("quote_not_found", path, "model_repair"))
            rep.model_repair.append(path); bad_parts.add(path)
            tc.update(modality="none", lower=None, upper=None, at=None, unknown_reason="quote not found")
            continue
        broken = False
        for k, e in _exprs(tc):
            if e.get("op") in ("unsupported", "ambiguous"):
                rep.findings.append(Finding("unrepresentable", f"{path}.{k}", "keep", e.get("reason", "")))
                continue
            if c.anchor is not None and isinstance(evaluate(e, c.anchor), Unresolved):
                rep.findings.append(Finding("invalid_expression", f"{path}.{k}", "model_repair", str(evaluate(e, c.anchor).reason)))
                rep.model_repair.append(f"{path}.{k}"); broken = True
        if not broken and m == "guaranteed_window" and c.anchor is not None:
            lo, hi = (evaluate(tc[k], c.anchor) if isinstance(tc[k], dict) else tc[k] for k in ("lower", "upper"))
            lo_t = getattr(lo, "at", getattr(lo, "lower", lo)); hi_t = getattr(hi, "at", getattr(hi, "upper", hi))
            if lo_t is not None and hi_t is not None and lo_t > hi_t:
                rep.findings.append(Finding("inverted_window", path, "model_repair"))
                rep.model_repair.append(path); broken = True
        if broken:
            bad_parts.add(path)
            tc.update(modality="none", lower=None, upper=None, at=None, unknown_reason="invalid timing expression")
            continue
        whole_day = False
        if m == "guaranteed_window" and c.anchor is not None:
            lo_r, hi_r = (evaluate(tc[k], c.anchor) if isinstance(tc[k], dict) else None for k in ("lower", "upper"))
            lt, ht = getattr(lo_r, "at", None), getattr(hi_r, "at", None)
            whole_day = bool(lt and ht and ht - lt == timedelta(days=1) and lt.hour == lt.minute == 0)
        if whole_day and supports("date_only", span):
            pass  # a whole-day window backed by date wording is a date-only claim, which is supported
        elif m in ("guaranteed_window", "guaranteed_by") and span and not supports("guaranteed_bound", span):
            stated = tc.get("lower") if m == "guaranteed_window" else tc.get("upper")
            new = "scheduled" if supports("timing_value", span) and stated is not None else "typical"
            rep.findings.append(Finding("unsupported_guarantee", path, "downgrade", f"{m} -> {new}"))
            bad_parts.add(path)
            if new == "scheduled":
                tc.update(modality="scheduled", at=stated, lower=None, upper=None)
            else:
                tc.update(modality="typical", upper=None, at=None)

    # ------------------------------------------------------------------------------------------ policies --------
    for pi, p in enumerate(d["policies"]):
        path = f"policies[{pi}]"
        span = _spans(p["evidence"])
        if not _check_quotes(p["evidence"], store, docs):
            rep.findings.append(Finding("quote_not_found", path, "model_repair"))
            rep.model_repair.append(path); bad_parts.add(path)
            p["purposes"] = {"kind": "unspecified", "values": []}
            continue
        if mode == "repair_core":
            continue
        if p["effect"] == "prohibit" and not supports("restriction", span):
            rep.findings.append(Finding("no_restriction_wording", path, "unspecified"))
            bad_parts.add(path)
            p["purposes"] = {"kind": "unspecified", "values": []}
            continue
        for key, vals_key in (("purposes", "supported_purposes"), ("recipients", "supported_recipients")):
            s = p[key]
            if s["kind"] == "listed":
                sc = span_scope(s["values"] if key == "purposes" else [], s["values"] if key == "recipients" else [], span)
                ok = sc[vals_key]
                if len(ok) < len(s["values"]):
                    rep.findings.append(Finding("overextended_scope", f"{path}.{key}", "narrow",
                                                f"{s['values']} -> {ok or 'unspecified'}"))
                    bad_parts.add(path)
                    p[key] = {"kind": "listed", "values": ok} if ok else {"kind": "unspecified", "values": []}
            elif s["kind"] == "all_with_evidence" and key == "purposes":
                sc = span_scope(["research_backtest", "trading_decision", "publication", "internal_review"], [], span)
                if not sc["blanket"]:
                    ok = sc["supported_purposes"]
                    rep.findings.append(Finding("unsupported_blanket", f"{path}.{key}", "narrow" if ok else "unspecified", str(ok)))
                    bad_parts.add(path)
                    p[key] = {"kind": "listed", "values": ok} if ok else {"kind": "unspecified", "values": []}

    if mode == "verify":
        rep.contract = c
        return rep
    if mode == "reject":
        d = c.model_dump(mode="python")
        for ri, r in enumerate(d["routes"]):
            if any(b.startswith(f"routes[{ri}]") for b in bad_parts):
                r["possession"] = {"modality": "none", "unknown_reason": "rejected by verifier", "evidence": r["possession"].get("evidence", [])}
        for pi, p in enumerate(d["policies"]):
            if any(b.startswith(f"policies[{pi}]") for b in bad_parts):
                p["purposes"] = {"kind": "unspecified", "values": []}
    rep.contract = ContractV2.model_validate(d)
    return rep
