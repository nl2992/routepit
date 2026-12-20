"""Rule-based contract compiler (E1 'rule-based parser' baseline; tracker 8a). No LLM.

Input: the snapshotted documentation for a route (via data/source_registry.yaml) and the record metadata.
Method: split doc text into sentences, keep sentences that mention the route's keywords, and apply a fixed
lexicon of temporal patterns. Deliberately simple: it is the deterministic floor the LLM compiler must beat.
Never reads pilot labels or the oracle contracts.
"""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from routepit.contract import TemporalContract
from routepit.legacy_evidence import evidence  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
ET = ZoneInfo("America/New_York")

# item route id -> (registry family, registry route id, recipient, channel, sentence keywords)
ROUTES = {
    ("SEC", "sec_website"): ("SEC_EDGAR", "sec_website", "public", "website", ["sec.gov", "website", "lag", "timestamp"]),
    ("SEC", "sec_submissions_api"): ("SEC_EDGAR", "sec_data_api", "public", "api", ["submissions api", "apis are updated"]),
    ("SEC", "sec_bulk_zip"): ("SEC_EDGAR", "sec_data_api", "public", "bulk_download", ["zip"]),
    ("SEC", "sec_pds"): ("SEC_EDGAR", "sec_pds", "subscriber", "feed", ["pds"]),
    ("BLS", "website"): ("BLS", "bls_website", "public", "website", ["release", "a.m.", "am"]),
    ("BLS", "api"): ("BLS", "bls_api_v1", "public", "api", ["api"]),
    ("BEA", "website"): ("BEA", "bea_website", "public", "website", ["release time", "disseminated"]),
    ("BEA", "prerelease"): ("BEA", "bea_prerelease", "authorised_prerelease", "other", ["minutes ahead", "pre-release", "prerelease", "secure environment"]),
    ("FRED", "fred_api"): ("FRED_ALFRED", "fred_api", "registered_api_user", "api", ["real-time period", "realtime", "known"]),
}

P_RANGE_MIN = re.compile(r"within (\d+)\s*[-–]\s*(\d+) minutes", re.I)
P_DELAY = re.compile(r"delay of (?:less than|under) an? (second|minute)", re.I)
P_NIGHTLY = re.compile(r"approximately (\d{1,2}):(\d{2}) ?am ?ET", re.I)
P_HEDGE = re.compile(r"(?:don't|do not|cannot) guarantee|may be longer|cannot predict", re.I)
P_NOTS = re.compile(r"no timestamp", re.I)
P_NOT_BEFORE = re.compile(r"not disseminated before the official release time", re.I)
P_AHEAD = re.compile(r"no earlier than (\d+) minutes ahead", re.I)
P_NO_EXT = re.compile(r"no external communication", re.I)
P_REALTIME = re.compile(r"real-time period", re.I)
P_BEFORE_PDS = re.compile(r"website before such filings are made available to PDS", re.I)


@lru_cache(maxsize=None)
def registry():
    return yaml.safe_load((ROOT / "data/source_registry.yaml").read_text(encoding="utf-8"))["families"]


@lru_cache(maxsize=None)
def doc_text(doc_id: str) -> str:
    rows = [json.loads(l) for l in (ROOT / "data/raw_documents/manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    row = next((r for r in reversed(rows) if r.get("doc_id") == doc_id and r.get("path", "").endswith(".html")), None)
    if row is None or not (ROOT / row["path"]).exists():
        return ""
    t = (ROOT / row["path"]).read_text(encoding="utf-8", errors="ignore")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def sentences(text: str, keywords: list[str]) -> list[str]:
    out = []
    protected = re.sub(r"\b([ap])\.m\.", r"\1m", text, flags=re.I)  # keep 'a.m. ET' inside its sentence
    for s in re.split(r"(?<=[.!?])\s+", protected):
        low = s.lower()
        if len(s) < 600 and any(k in low for k in keywords):
            out.append(s)
    return out


def _ev(doc, span):
    return evidence(doc, span)


def compile_route(family: str, route: str, anchor: datetime | None) -> tuple[dict, list[dict]]:
    """Return (route_availability TimeValue dict, policies) extracted for one route."""
    reg_fam, reg_route, *_rest, kws = ROUTES[(family, route)]
    docs = next(r["docs"] for r in registry()[reg_fam]["routes"] if r["id"] == reg_route)
    if route == "prerelease":
        docs = list(docs)
    tv, policies = None, []
    for d in docs:
        for s in sentences(doc_text(d), kws):
            if (m := P_AHEAD.search(s)) and anchor is not None:
                tv = {"state": "typical", "lower": (anchor - timedelta(minutes=int(m.group(1)))).isoformat(),
                      "typical_latency": m.group(0), "evidence": _ev(d, s)}
            elif P_NOT_BEFORE.search(s) and anchor is not None and tv is None:
                tv = {"state": "typical", "lower": anchor.isoformat(), "typical_latency": "not before release", "evidence": _ev(d, s)}
            elif (P_RANGE_MIN.search(s) or P_DELAY.search(s) or P_NIGHTLY.search(s)) and tv is None:
                tv = {"state": "typical", "typical_latency": s[:120], "evidence": _ev(d, s)}
            elif P_NOTS.search(s) and tv is None:
                tv = {"state": "unknown", "unknown_reason": s[:200], "evidence": _ev(d, s)}
            elif P_BEFORE_PDS.search(s) and tv is None:
                tv = {"state": "unknown", "unknown_reason": "PDS after website; no timing", "evidence": _ev(d, s)}
            if P_NO_EXT.search(s) and anchor is not None and not policies:
                policies.append({"policy_id": f"{route}_no_external", "effective_from": "2000-01-01T00:00:00+00:00",
                                 "effective_to": anchor.isoformat(),
                                 "applies_to": {"recipient_classes": ["authorised_prerelease"]},
                                 "rule": "no_external_use_before_release", "evidence": _ev(d, s)})
    if tv is None:
        tv = {"state": "unknown", "unknown_reason": "no temporal statement matched"}
    return tv, policies


def compile_item(item: dict) -> TemporalContract:
    """Compile a contract for the queried record/route from documentation text alone."""
    r, q, fam = item["record"], item["query"], item["family"]
    if fam == "SEC":
        anchor = datetime.fromisoformat(r["acceptance_utc"])
        clocks = {"source_publication": {"state": "exact", "value": anchor.isoformat(), "precision": "second"}}
    elif fam in ("BLS", "BEA"):
        anchor = datetime.fromisoformat(r["scheduled_release_et"]).replace(tzinfo=ET)
        clocks = {"scheduled_release": {"state": "scheduled", "value": anchor.isoformat()}}
    else:
        anchor = None
        clocks = {}
    access, policy = [], []
    if q["route"] == "local_store":
        access.append({"route": {"provider": "local", "channel": "local_store", "endpoint": "local_store"}, "recipient_class": "internal_system",
                       "view_mode": "current", "route_availability": {"state": "exact", "value": r["local_receipt_utc"], "precision": "second"}})
    elif fam == "FRED":
        day = r["revised_vintage"] if q.get("version") == "revised" else r["release_day_et"]
        _, _ = compile_route(fam, q["route"], None)
        found = any(P_REALTIME.search(s) for s in sentences(doc_text("fred_realtime_period"), ["real-time period"]))
        d = datetime.fromisoformat(day).date()
        start = datetime(d.year, d.month, d.day, tzinfo=ET)
        tv = ({"state": "interval", "lower": start.isoformat(), "upper": (start + timedelta(days=1)).isoformat(), "precision": "day"}
              if found else {"state": "unknown", "unknown_reason": "no real-time statement matched"})
        clocks = {"source_publication": tv}
        access.append({"route": {"provider": "StLouisFed", "channel": "api", "endpoint": "fred_api"}, "recipient_class": "registered_api_user",
                       "view_mode": q["view_mode"], "route_availability": tv})
    else:
        _f, _r, recip, channel, _k = ROUTES[(fam, q["route"])]
        tv, pol = compile_route(fam, q["route"], anchor)
        access.append({"route": {"provider": fam, "channel": channel, "endpoint": q["route"]}, "recipient_class": recip,
                       "view_mode": "current", "route_availability": tv})
        policy += pol
    return TemporalContract.model_validate({
        "record": {"source": fam, "dataset": r.get("dataset", "filings"), "record_id": r["record_id"], "version": r.get("version", "original")},
        "clocks": clocks, "access": access, "policy": policy,
        "provenance": {"compiled_by": "rule_compiler_v0", "label_status": "model_output", "documents": []}})
