"""Hand-built reference ("oracle") contracts for E0 pilot items, plus the practical-regime assumption table.

These contracts encode what the snapshotted documentation says, written by hand from the source registry.
They are the ceiling input for the resolver (plan §7 'Oracle RoutePIT'); compiled contracts (item 8) are
scored against the same items. This module never reads the pilot labels.
"""
from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from routepit.contract import TemporalContract
from routepit.resolution.resolver import Assumption

ET = ZoneInfo("America/New_York")
H = "0" * 64  # kept for importers; evidence below carries the stored snapshot hash (ROADMAP_V3 09b)


def _ev(doc_id, span):
    from routepit.legacy_evidence import evidence
    return evidence(doc_id, span, limit=10**6)


def _next_et(dt, hh):
    d = dt.astimezone(ET).date() + timedelta(days=1)
    return datetime.combine(d, time(hh), ET)


def _day(dstr):
    d = datetime.fromisoformat(dstr).date()
    return datetime.combine(d, time(0), ET), datetime.combine(d + timedelta(days=1), time(0), ET)


ASSUMPTIONS = {  # route_id -> Assumption over the record anchor (publication or scheduled release)
    "sec_website": Assumption("A1", lambda a: (None, a + timedelta(hours=24))),
    "sec_submissions_api": Assumption("A2", lambda a: (None, a + timedelta(hours=24))),
    "sec_bulk_zip": Assumption("A3", lambda a: (_next_et(a, 2), _next_et(a, 6))),
    "website": Assumption("A4", lambda a: (a, a + timedelta(minutes=5))),
    "api": Assumption("A6", lambda a: (a, a + timedelta(hours=24))),
}


def contract_for(item: dict) -> TemporalContract:
    r, q, fam = item["record"], item["query"], item["family"]
    prov = {"compiled_by": "oracle-hand-v1", "label_status": "gold", "documents": []}
    if fam == "SEC":
        acc = r["acceptance_utc"]
        access = [
            {"route": {"provider": "SEC", "channel": "website", "endpoint": "sec_website"}, "recipient_class": "public", "view_mode": "current",
             "route_availability": {"state": "typical", "typical_latency": "1-3 minutes, not guaranteed",
                                    "evidence": _ev("sec_webmaster_faq", "We don't guarantee and cannot predict this lag")}},
            {"route": {"provider": "SEC", "channel": "api", "endpoint": "sec_submissions_api"}, "recipient_class": "public", "view_mode": "current",
             "route_availability": {"state": "typical", "typical_latency": "< 1 s, may be longer at peak",
                                    "evidence": _ev("sec_edgar_apis", "typical processing delay of less than a second")}},
            {"route": {"provider": "SEC", "channel": "bulk_download", "endpoint": "sec_bulk_zip"}, "recipient_class": "public", "view_mode": "current",
             "route_availability": {"state": "typical", "typical_latency": "republished nightly ~03:00 ET",
                                    "evidence": _ev("sec_edgar_apis", "updated and republished nightly at approximately 3:00 a.m. ET")}},
            {"route": {"provider": "SEC", "channel": "feed", "endpoint": "sec_pds"}, "recipient_class": "subscriber", "view_mode": "current",
             "route_availability": {"state": "unknown", "unknown_reason": "PDS follows the website; no timing published",
                                    "evidence": _ev("sec_pds_system", "available to the public on the SEC website before")}},
            {"route": {"provider": "local", "channel": "local_store", "endpoint": "local_store"}, "recipient_class": "internal_system", "view_mode": "current",
             "route_availability": {"state": "exact", "value": r["local_receipt_utc"], "precision": "second"}},
        ]
        clocks = {"source_publication": {"state": "exact", "value": acc, "precision": "second", "source_timezone": "America/New_York"}}
        return TemporalContract.model_validate({"record": {"source": "SEC_EDGAR", "dataset": "filings", "record_id": r["record_id"], "version": r["version"]},
                                                "clocks": clocks, "access": access, "policy": [], "provenance": prov})
    if fam in ("BLS", "BEA"):
        sched = datetime.fromisoformat(r["scheduled_release_et"]).replace(tzinfo=ET)
        clocks = {"scheduled_release": {"state": "scheduled", "value": sched.isoformat()}}
        web_tv = {"state": "typical", "typical_latency": "posting lag undocumented"}
        if fam == "BEA":  # BEA: data are not disseminated before the official release time
            web_tv["lower"] = sched.isoformat()
            web_tv["evidence"] = _ev("bea_embargo_policy", "data are not disseminated before the official release time")
        access = [{"route": {"provider": fam, "channel": "website", "endpoint": "website"}, "recipient_class": "public", "view_mode": "current",
                   "route_availability": web_tv}]
        policy = []
        if fam == "BLS":
            access.append({"route": {"provider": "BLS", "channel": "api", "endpoint": "api"}, "recipient_class": "public", "view_mode": "current",
                           "route_availability": {"state": "unknown", "unknown_reason": "API timing undocumented"}})
        else:
            access.append({"route": {"provider": "BEA", "channel": "other", "endpoint": "prerelease"}, "recipient_class": "authorised_prerelease",
                           "view_mode": "current",
                           "route_availability": {"state": "typical", "lower": (sched - timedelta(minutes=30)).isoformat(),
                                                  "typical_latency": "no earlier than 30 minutes before release",
                                                  "evidence": _ev("bea_embargo_policy", "No earlier than 30 minutes ahead of the official release time")}})
            policy.append({"policy_id": "bea_no_external_comm", "effective_from": "2000-01-01T00:00:00+00:00", "effective_to": sched.isoformat(),
                           "applies_to": {"recipient_classes": ["authorised_prerelease"], "purposes": ["research_backtest", "trading_decision", "publication"]},
                           "rule": "no_external_use_before_release",
                           "evidence": _ev("bea_embargo_policy", "No external communication of information from the secure environment is allowed")})
        return TemporalContract.model_validate({"record": {"source": fam, "dataset": r["dataset"], "record_id": r["record_id"], "version": r["version"]},
                                                "clocks": clocks, "access": access, "policy": policy, "provenance": prov})
    if fam == "FRED":
        # revised value: its ALFRED vintage day; first release: the official release day (ALFRED vintage
        # dates for a release can be the following day, so the agency release day is used)
        start, end = _day(r["revised_vintage"] if q.get("version") == "revised" else r["release_day_et"])
        tv = {"state": "interval", "lower": start.isoformat(), "upper": end.isoformat(), "precision": "day",
              "evidence": _ev("fred_realtime_period", "when information was known until it changed")}
        access = [{"route": {"provider": "StLouisFed", "channel": "api", "endpoint": "fred_api"}, "recipient_class": "registered_api_user",
                   "view_mode": q["view_mode"], "route_availability": tv}]
        return TemporalContract.model_validate({"record": {"source": "FRED_ALFRED", "dataset": r["dataset"], "record_id": r["record_id"],
                                                           "version": q.get("version", "first_release")},
                                                "clocks": {"source_publication": tv}, "access": access, "policy": [], "provenance": prov})
    raise KeyError(fam)
