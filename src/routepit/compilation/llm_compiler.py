"""LLM contract compiler (tracker 8). The model reads a route's registered documentation once and returns a
route-level spec (offsets from an anchor + use policies); specs are then instantiated per record exactly like the
rule compiler does. Same inputs as rule_compiler; never reads labels or oracle contracts."""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from routepit.compilation.rule_compiler import ROUTES, ET, doc_text, registry
from routepit.contract import TemporalContract
from routepit.llm import prompts
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json
from routepit.legacy_evidence import evidence  # noqa: E402

ROUTE_DESC = {
    ("SEC", "sec_website"): "the public SEC EDGAR website (sec.gov filing pages)",
    ("SEC", "sec_submissions_api"): "the data.sec.gov submissions / XBRL JSON APIs (per-company JSON)",
    ("SEC", "sec_bulk_zip"): "the nightly bulk archive file submissions.zip on data.sec.gov",
    ("SEC", "sec_pds"): "the EDGAR Public Dissemination Service (PDS) subscriber feed",
    ("BLS", "website"): "the public BLS website release (news release page)",
    ("BLS", "api"): "the BLS Public Data API",
    ("BEA", "website"): "the public BEA website release",
    ("BEA", "prerelease"): "BEA's pre-release access for authorised recipients before the public release",
    ("FRED", "fred_api"): "the FRED/ALFRED API, querying a specific vintage (real-time period)",
}
ANCHOR_DESC = {
    "SEC": "the filing's EDGAR acceptance time (acceptanceDateTime)",
    "BLS": "the scheduled public release time on the official release calendar",
    "BEA": "the scheduled public release time on the official release schedule",
    "FRED": "00:00 America/New_York on the vintage's real-time-start date",
}
COMPILER_ROUTES = list(ROUTE_DESC)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def route_docs(family: str, route: str) -> list[str]:
    reg_fam, reg_route, *_ = ROUTES[(family, route)]
    return next(r["docs"] for r in registry()[reg_fam]["routes"] if r["id"] == reg_route)


def docs_block(family: str, route: str) -> tuple[str, str]:
    ids = route_docs(family, route)
    parts = [f"=== {d} ===\n{doc_text(d).strip()}" for d in ids if doc_text(d).strip()]
    return "\n\n".join(parts), " ".join(doc_text(d) for d in ids)


def compiler_prompt(family: str, route: str, repeat: int = 0, version: str = "v0") -> tuple[str, str]:
    _f, _r, recip, _ch, _k = ROUTES[(family, route)]
    block, full = docs_block(family, route)
    kw = dict(family=family, route_desc=ROUTE_DESC[(family, route)], recipient=recip, anchor_desc=ANCHOR_DESC[family], docs=block)
    p = prompts.COMPILER.format(**kw) if version == "v0" else prompts.COMPILER_V1.format(tz="America/New_York", **kw)
    if repeat:  # distinct cache key per repeat; codex exec exposes no seed/temperature
        p += f"\n(run {repeat})\n"
    return p, full


def compile_specs(cx, repeat: int = 0, version: str = "v0") -> dict:
    specs = {}
    for fam, route in COMPILER_ROUTES:
        p, full = compiler_prompt(fam, route, repeat, version)
        raw = ""
        try:
            raw = cx.ask(p)
            spec = parse_json(raw)
        except (BudgetExceeded, UsageLimit):
            raise
        except Exception as e:  # recorded, not silently dropped
            spec = {"parse_error": f"{type(e).__name__}: {e}"[:300], "raw": raw[:500]}
        spec["quotes_verbatim"] = _quote_check(spec, full)
        specs[f"{fam}|{route}"] = spec
    return specs


def _quote_check(spec: dict, full: str) -> list[bool]:
    nf = norm(full)
    qs = [(spec.get("route_availability") or {}).get("evidence_quote")] + [p.get("evidence_quote") for p in spec.get("policies", [])]
    return [bool(q) and norm(q) in nf for q in qs if q]


def _ev(doc: str, quote: str | None):
    return evidence(doc, quote)


def spec_to_tv(spec: dict, anchor: datetime | None, doc: str) -> dict:
    ra = spec.get("route_availability") or {}
    st, lo, hi = ra.get("state"), ra.get("lower_offset_minutes"), ra.get("upper_offset_minutes")
    ev = _ev(doc, ra.get("evidence_quote"))
    at = lambda m: (anchor + timedelta(minutes=float(m))).isoformat()
    if st == "interval" and anchor is not None and lo is not None and hi is not None and float(lo) <= float(hi):
        return {"state": "interval", "lower": at(lo), "upper": at(hi), "evidence": ev}
    if st in ("interval", "typical") and anchor is not None:
        tv = {"state": "typical", "typical_latency": str(ra.get("typical_latency") or "llm"), "evidence": ev}
        if lo is not None:
            tv["lower"] = at(lo)
        return tv
    return {"state": "unknown", "unknown_reason": str(ra.get("unknown_reason") or "no usable timing"), "evidence": ev}


def compile_item_llm(item: dict, specs: dict, version: str = "v0") -> TemporalContract:
    r, q, fam = item["record"], item["query"], item["family"]
    access, policy, clocks = [], [], {}
    if fam == "SEC":
        anchor = datetime.fromisoformat(r["acceptance_utc"])
        clocks = {"source_publication": {"state": "exact", "value": anchor.isoformat(), "precision": "second"}}
    elif fam in ("BLS", "BEA"):
        anchor = datetime.fromisoformat(r["scheduled_release_et"]).replace(tzinfo=ET)
        clocks = {"scheduled_release": {"state": "scheduled", "value": anchor.isoformat()}}
    else:
        day = r["revised_vintage"] if q.get("version") == "revised" else r["release_day_et"]
        d = datetime.fromisoformat(day).date()
        anchor = datetime(d.year, d.month, d.day, tzinfo=ET)
    if q["route"] == "local_store":  # no documentation involved: local receipt log
        access.append({"route": {"provider": "local", "channel": "local_store", "endpoint": "local_store"}, "recipient_class": "internal_system",
                       "view_mode": "current", "route_availability": {"state": "exact", "value": r["local_receipt_utc"], "precision": "second"}})
    else:
        spec = specs.get(f"{fam}|{q['route']}", {})
        _f, _r, recip, channel, _k = ROUTES[(fam, q["route"])]
        doc = route_docs(fam, q["route"])[0]
        tv = spec_to_tv(spec, anchor, doc) if version == "v0" else spec_to_tv_v1(spec, anchor, doc, ET)
        if fam == "FRED":
            clocks = {"source_publication": tv}
        access.append({"route": {"provider": fam, "channel": channel, "endpoint": q["route"]}, "recipient_class": recip,
                       "view_mode": q.get("view_mode", "current"), "route_availability": tv})
        for k, p in enumerate(spec.get("policies") or []):
            if p.get("rule") not in ("embargo_until_public_release", "no_external_use_before_release", "licence_restricted"):
                continue
            policy.append({"policy_id": f"{q['route']}_llm_{k}", "effective_from": "2000-01-01T00:00:00+00:00",
                           "effective_to": anchor.isoformat() if p.get("effective_until") == "anchor" else None,
                           "applies_to": {"recipient_classes": [x for x in p.get("recipient_classes") or [] if isinstance(x, str)],
                                          "purposes": [x for x in p.get("purposes") or [] if isinstance(x, str)]},
                           "rule": p["rule"], "evidence": _ev(doc, p.get("evidence_quote"))})
    return TemporalContract.model_validate({
        "record": {"source": fam, "dataset": r.get("dataset", "filings"), "record_id": r["record_id"], "version": r.get("version", "original")},
        "clocks": clocks, "access": access, "policy": policy,
        "provenance": {"compiled_by": f"llm_compiler_{version}", "label_status": "model_output", "documents": []}})


# ------------------------------------------------------------------------------------------------ v1 (D-019) ---------
def _v1_time(t, anchor: datetime, tz):
    """Resolve a v1 TIME object to an aware datetime, or None if malformed."""
    if not isinstance(t, dict):
        return None
    try:
        if t.get("kind") == "offset":
            return anchor + timedelta(minutes=float(t["minutes"]))
        if t.get("kind") == "clock":
            hh, mm = (int(x) for x in str(t["time"]).split(":")[:2])
            d = anchor.astimezone(tz).date()
            day = t.get("day", "anchor_day")
            if day == "next_day":
                d += timedelta(days=1)
            elif day == "previous_working_day":
                d -= timedelta(days=1)
                while d.weekday() >= 5:
                    d -= timedelta(days=1)
            if hh == 24:
                return datetime(d.year, d.month, d.day, tzinfo=tz) + timedelta(days=1)
            return datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz)
    except (KeyError, ValueError, TypeError):
        return None
    return None


def spec_to_tv_v1(spec: dict, anchor: datetime | None, doc: str, tz) -> dict:
    ra = spec.get("route_availability") or {}
    st = ra.get("state")
    ev = _ev(doc, ra.get("evidence_quote"))
    if anchor is None:
        return {"state": "unknown", "unknown_reason": "no anchor", "evidence": ev}
    lo, hi = _v1_time(ra.get("lower"), anchor, tz), _v1_time(ra.get("upper"), anchor, tz)
    if st == "interval" and lo is not None and hi is not None and lo <= hi:
        if lo == hi:  # exact instant: available from that instant on
            lo = lo - timedelta(microseconds=1)
        return {"state": "interval", "lower": lo.isoformat(), "upper": hi.isoformat(), "evidence": ev}
    if st in ("interval", "typical"):
        tv = {"state": "typical", "typical_latency": str(ra.get("typical_latency") or "llm"), "evidence": ev}
        if lo is not None:
            tv["lower"] = lo.isoformat()
        return tv
    return {"state": "unknown", "unknown_reason": str(ra.get("unknown_reason") or "no usable timing"), "evidence": ev}
