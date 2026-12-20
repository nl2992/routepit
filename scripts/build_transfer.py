"""Build the real-documentation transfer split (D-026, D-027).

Providers in no other split, documentation snapshotted after LLM compiler v1 froze (D-019): the Office of the Federal
Register (public inspection), USDA (WASDE lockup), the UK Department for Business and Trade (pre-release access) and the
UK Office for National Statistics (release practice). The documentation is real and independent of us; the records,
questions and labels are ours.

Labels are drafted by hand-built contracts run through the shared resolver under two regimes. The practical assumptions
H6-H8 are fixed here before any system runs. Unlike the held-out split, none of them states a route time read from the
documentation: H6 and H8 use only the record's own anchor clock, and H7 is a tolerance relative to whatever lower bound a
contract gives the route, so a contract that has not read the documentation gains nothing from it.
All labels are DRAFT until a human checks them. Record dates are synthetic except the USDA WASDE dates, which come from
the snapshotted WASDE page.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from routepit.contract import TemporalContract
from routepit.resolution.resolver import Assumption, resolve
from routepit.legacy_evidence import evidence  # noqa: E402
from routepit.legacy_evidence import register_store as _reg_ev  # noqa: E402
from routepit.v2.evidence import DocStore as _EvStore  # noqa: E402
_reg_ev(_EvStore(Path(__file__).resolve().parents[1] / "data/transfer_documents/manifest.jsonl", Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/transfer"
ET, UK = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
DRAFT = "DRAFT - needs human verification"
US_FED_HOLIDAYS = {date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18)}

ASSUMPTIONS_TEXT = {
    "H6": "A pre-announced public release time that is part of the record (its anchor clock) is met within 5 min: available in [anchor, anchor + 5 min]",
    "H7": "When the documentation states a clock time at which a route posts or releases (e.g. 'at 8:45 a.m.', 'normally at 9:30am', 'at 7:00am', 'as soon after 8:45 a.m. as possible'), the record is available on that route within 60 min of that time",
    "H8": "A recipient whose documented access starts before the public release holds the record no later than the public release: available by anchor + 5 min",
}
H6 = Assumption("H6", lambda a: (a, a + timedelta(minutes=5)))
H7 = Assumption("H7", route_tolerance=timedelta(minutes=60))
H8 = Assumption("H8", lambda a: (None, a + timedelta(minutes=5)))


def prev_fed_business_day(d: date) -> date:
    d -= timedelta(days=1)
    while d.weekday() >= 5 or d in US_FED_HOLIDAYS:
        d -= timedelta(days=1)
    return d


def ev(doc, span):
    return evidence(doc, span, limit=10**6)


def contract(family, record, clocks, access, policy=()):
    return TemporalContract.model_validate({
        "record": {"source": family, "dataset": record.get("dataset", "release"), "record_id": record["record_id"], "version": "first_release"},
        "clocks": clocks, "access": access, "policy": list(policy),
        "provenance": {"compiled_by": "transfer-hand-v1", "label_status": "draft", "documents": []}})


def acc(provider, channel, endpoint, recipient, tv):
    return {"route": {"provider": provider, "channel": channel, "endpoint": endpoint}, "recipient_class": recipient,
            "view_mode": "current", "route_availability": tv}


def day_interval(d0: datetime, doc, span):
    return {"state": "interval", "lower": d0.isoformat(), "upper": (d0 + timedelta(days=1)).isoformat(), "precision": "day",
            "evidence": ev(doc, span)}


# ------------------------------------------------------------------ families: (record, contract, assumption per route) ----
def fedreg(pub: date, rid: str):
    d0 = datetime(pub.year, pub.month, pub.day, tzinfo=ET)
    pb = prev_fed_business_day(pub)
    pi = datetime(pb.year, pb.month, pb.day, 8, 45, tzinfo=ET)
    rec = {"source": "FEDREG", "dataset": "Federal Register document (regular filing)", "record_id": rid,
           "publication_date": pub.isoformat(), "filing_type": "regular", "synthetic": True}
    pubday = day_interval(d0, "fr_public_inspection_about", "the date it will appear in the Federal Register")
    c = contract("FEDREG", rec, {"source_publication": pubday, "scheduled_release": {"state": "scheduled", "value": d0.isoformat()}}, [
        acc("OFR", "website", "fr_official_edition", "public", pubday),
        acc("OFR", "website", "fr_public_inspection_desk", "public",
            {"state": "typical", "lower": pi.isoformat(), "typical_latency": "new list posted as soon after 8:45 a.m. ET as possible, on the Federal business day before publication",
             "evidence": ev("fr_public_inspection_about", "We placed these documents on file at 8:45 a.m. Eastern Time, for publication in the next day's Federal Register .")}),
    ])
    return rec, c, {"fr_public_inspection_desk": H7}


def usda(rel: datetime, rid: str):
    d0 = rel.replace(hour=0, minute=0)
    rec = {"source": "USDA", "dataset": "WASDE report", "record_id": rid, "scheduled_release_et": rel.isoformat()}
    c = contract("USDA", rec, {"scheduled_release": {"state": "scheduled", "value": rel.isoformat()}}, [
        acc("USDA", "website", "usda_wasde_website", "public",
            {"state": "typical", "lower": (rel - timedelta(microseconds=1)).isoformat(), "typical_latency": "released at 12:00 noon ET to all end-users simultaneously",
             "evidence": ev("usda_report_faq", "Lockup is lifted when the report is released at 12:00 noon Eastern time.")}),
        acc("USDA", "other", "usda_wasde_lockup", "authorised_prerelease",
            {"state": "typical", "lower": d0.isoformat(), "typical_latency": "analysts enter the lockup on the morning of release",
             "evidence": ev("usda_report_faq", "On the morning of release, doors in the “lockup” area are secured")}),
    ], [{"policy_id": "usda_lockup", "effective_from": "2000-01-01T00:00:00+00:00", "effective_to": rel.isoformat(),
         "applies_to": {"recipient_classes": ["authorised_prerelease"], "purposes": ["trading_decision", "publication"]},
         "rule": "no_external_use_before_release",
         "evidence": ev("usda_report_faq", "telephone and Internet communications are blocked")}])
    return rec, c, {"usda_wasde_website": H6, "usda_wasde_lockup": H8}


def dbt(rel: datetime, rid: str):
    rec = {"source": "UK_DBT", "dataset": "DBT official statistics release", "record_id": rid, "scheduled_release_uk": rel.isoformat(), "synthetic": True}
    c = contract("UK_DBT", rec, {"scheduled_release": {"state": "scheduled", "value": rel.isoformat()}}, [
        acc("DBT", "website", "dbt_website", "public",
            {"state": "typical", "lower": (rel - timedelta(microseconds=1)).isoformat(), "typical_latency": "release normally occurs at 9:30am",
             "evidence": ev("dbt_release_practice", "Release normally occurs at 9:30am.")}),
        acc("DBT", "other", "dbt_prerelease", "authorised_prerelease",
            {"state": "typical", "lower": (rel - timedelta(hours=24)).isoformat(), "typical_latency": "a maximum of 24 hours before public release",
             "evidence": ev("dbt_release_practice", "pre-release access to the organisation’s statistics is restricted to a maximum of 24 hours before their public release")}),
    ], [{"policy_id": "dbt_prerelease_conditions", "effective_from": "2000-01-01T00:00:00+00:00", "effective_to": rel.isoformat(),
         "applies_to": {"recipient_classes": ["authorised_prerelease"], "purposes": ["trading_decision", "publication"]},
         "rule": "embargo_until_public_release",
         "evidence": ev("dbt_release_practice", "must keep the statistics secure and under embargo")}])
    return rec, c, {"dbt_website": H6, "dbt_prerelease": H8}


def ons(pub: date, market_sensitive: bool, rid: str):
    d0 = datetime(pub.year, pub.month, pub.day, tzinfo=UK)
    t = d0 + (timedelta(hours=7) if market_sensitive else timedelta(hours=9, minutes=30))
    span = ("releasing market sensitive publications at 7:00am" if market_sensitive else "releasing publications at 9:30am on the scheduled day")
    rec = {"source": "UK_ONS", "dataset": "ONS statistical release", "record_id": rid, "publication_date": pub.isoformat(),
           "market_sensitive": market_sensitive, "synthetic": True}
    tv = {"state": "typical", "lower": (t - timedelta(microseconds=1)).isoformat(), "typical_latency": span,
          "evidence": ev("ons_release_practice", span)}
    c = contract("UK_ONS", rec, {"source_publication": day_interval(d0, "ons_release_practice", "pre-announced through the ONS release calendar"),
                                 "scheduled_release": {"state": "scheduled", "value": d0.isoformat()}}, [
        acc("ONS", "website", "ons_website", "public", tv),
        acc("ONS", "other", "ons_prerelease", "authorised_prerelease",
            {**tv, "typical_latency": "pre-release access removed in all but exceptional circumstances (none published for this release): no earlier than public release",
             "evidence": ev("ons_release_practice", "As of 1 July 2017, pre-release access to Office for National Statistics (ONS) statistics was removed in all but exceptional circumstances.")}),
    ])
    return rec, c, {"ons_website": H7, "ons_prerelease": H7}


DOCS = {"FEDREG": ["fr_public_inspection_about", "fr_public_inspection_index"],
        "USDA": ["usda_report_faq", "usda_wasde_page"],
        "UK_DBT": ["dbt_release_practice"],
        "UK_ONS": ["ons_release_practice"]}
RECIP = {"fr_official_edition": "public", "fr_public_inspection_desk": "public",
         "usda_wasde_website": "public", "usda_wasde_lockup": "authorised_prerelease",
         "dbt_website": "public", "dbt_prerelease": "authorised_prerelease",
         "ons_website": "public", "ons_prerelease": "authorised_prerelease"}
ROUTE_TEXT = {"fr_official_edition": "the published Federal Register (official edition)",
              "fr_public_inspection_desk": "the Federal Register's Electronic Public Inspection Desk",
              "usda_wasde_website": "the public USDA website",
              "usda_wasde_lockup": "the USDA WASDE lockup (as an analyst inside it)",
              "dbt_website": "the public DBT statistics release",
              "dbt_prerelease": "DBT pre-release access (as a listed government recipient)",
              "ons_website": "the public ONS website",
              "ons_prerelease": "ONS pre-release access (as a government official)"}
TZ = {"FEDREG": ET, "USDA": ET, "UK_DBT": UK, "UK_ONS": UK}


def label(c, asm, route, purpose, t):
    return {"strict": resolve(c, route, RECIP[route], purpose, t),
            "practical": resolve(c, route, RECIP[route], purpose, t, asm.get(route))}


def q(family, route, purpose, rec, t):
    return (f"Using {ROUTE_TEXT[route]}, could the record {rec['record_id']} have been used for "
            f"{purpose.replace('_', ' ')} at {t.astimezone(TZ[family]).strftime('%Y-%m-%d %H:%M %Z')}?")


def assumption_for(item):
    """Rebuild the practical-regime assumption for an item's route from its record (used by the system runners)."""
    r, fam = item["record"], item["family"]
    if fam == "FEDREG":
        _, _, asm = fedreg(date.fromisoformat(r["publication_date"]), r["record_id"])
    elif fam == "USDA":
        _, _, asm = usda(datetime.fromisoformat(r["scheduled_release_et"]), r["record_id"])
    elif fam == "UK_DBT":
        _, _, asm = dbt(datetime.fromisoformat(r["scheduled_release_uk"]), r["record_id"])
    else:
        _, _, asm = ons(date.fromisoformat(r["publication_date"]), r["market_sensitive"], r["record_id"])
    return asm.get(item["query"]["route"])


def build():
    items, seen = [], set()

    def add(base_id, family, rec, c, asm, specs, scalar, prec, origin):
        for dim, route, purpose, t in specs:
            iid = f"{base_id}__{dim}" if dim else base_id
            assert iid not in seen, iid
            seen.add(iid)
            items.append({"id": iid, "base_id": base_id, "family": family, "variant_dim": dim, "origin": origin,
                          "question": q(family, route, purpose, rec, t), "record": rec,
                          "query": {"route": route, "recipient": RECIP[route], "purpose": purpose, "view_mode": "current",
                                    "cutoff": t.astimezone(TZ[family]).isoformat()},
                          "scalar_ts": scalar.isoformat(), "scalar_precision": prec,
                          "labels": label(c, asm, route, purpose, t), "label_status": DRAFT,
                          "evidence_docs": [{"doc_id": d} for d in DOCS[family]]})

    # Federal Register: Tuesday, Monday, Monday after Christmas, Tuesday after MLK Day
    for k, pub in enumerate([date(2026, 12, 15), date(2026, 12, 14), date(2026, 12, 28), date(2027, 1, 19)]):
        rec, c, asm = fedreg(pub, f"Federal Register document FR-SYN-{k + 1:03d}, regular filing, publication date {pub} (synthetic)")
        pb = prev_fed_business_day(pub)
        at = lambda d, h, m=0: datetime(d.year, d.month, d.day, h, m, tzinfo=ET)  # noqa: E731
        specs = [("pi:pb0830", "fr_public_inspection_desk", "research_backtest", at(pb, 8, 30)),
                 ("pi:pb1000", "fr_public_inspection_desk", "research_backtest", at(pb, 10)),
                 (None, "fr_public_inspection_desk", "research_backtest", at(pb, 16)),
                 ("route:fr_official_edition:pb1600", "fr_official_edition", "research_backtest", at(pb, 16)),
                 ("off:d1200", "fr_official_edition", "research_backtest", at(pub, 12)),
                 ("off:d+1_0900", "fr_official_edition", "research_backtest", at(pub + timedelta(days=1), 9))]
        cal = pub - timedelta(days=1)
        if cal != pb:  # the calendar day before is not the filing day (weekend or holiday)
            specs.append(("pi:cal1000", "fr_public_inspection_desk", "research_backtest", at(cal, 10)))
        add(f"fedreg_{k + 1:02d}", "FEDREG", rec, c, asm, specs, datetime(pub.year, pub.month, pub.day, tzinfo=ET), "day", "synthetic")

    # USDA WASDE: release dates from the snapshotted 2026 schedule, 12:00 ET
    for k, ds in enumerate(["2026-10-09", "2026-11-10", "2026-12-10"]):
        rel = datetime.fromisoformat(ds + "T12:00").replace(tzinfo=ET)
        rec, c, asm = usda(rel, f"WASDE report released {ds}")
        d = rel.date()
        at = lambda h, m=0, dd=d: datetime(dd.year, dd.month, dd.day, h, m, tzinfo=ET)  # noqa: E731
        prev = d - timedelta(days=1)
        specs = [("web:1155", "usda_wasde_website", "research_backtest", at(11, 55)),
                 ("web:1210", "usda_wasde_website", "research_backtest", at(12, 10)),
                 ("route:usda_wasde_website:1000", "usda_wasde_website", "internal_review", at(10)),
                 (None, "usda_wasde_lockup", "internal_review", at(10)),
                 ("purpose:trading_decision:1000", "usda_wasde_lockup", "trading_decision", at(10)),
                 ("purpose:publication:1000", "usda_wasde_lockup", "publication", at(10)),
                 ("lock:prev1600:internal", "usda_wasde_lockup", "internal_review", datetime(prev.year, prev.month, prev.day, 16, tzinfo=ET)),
                 ("lock:1230:trading", "usda_wasde_lockup", "trading_decision", at(12, 30))]
        add(f"usda_{k + 1:02d}", "USDA", rec, c, asm, specs, rel, "second", "observed")

    # DBT: synthetic release days, 09:30 UK
    for k, ds in enumerate(["2026-11-12", "2026-12-09", "2026-12-15"]):
        rel = datetime.fromisoformat(ds + "T09:30").replace(tzinfo=UK)
        rec, c, asm = dbt(rel, f"DBT official statistics release {ds} 09:30 UK (synthetic)")
        d, prev = rel.date(), rel.date() - timedelta(days=1)
        at = lambda dd, h, m=0: datetime(dd.year, dd.month, dd.day, h, m, tzinfo=UK)  # noqa: E731
        specs = [("web:0900", "dbt_website", "research_backtest", at(d, 9)),
                 ("web:0940", "dbt_website", "research_backtest", at(d, 9, 40)),
                 ("route:dbt_website:prev1500", "dbt_website", "internal_review", at(prev, 15)),
                 ("pre:prev0900:internal", "dbt_prerelease", "internal_review", at(prev, 9)),
                 (None, "dbt_prerelease", "internal_review", at(prev, 15)),
                 ("purpose:trading_decision:prev1500", "dbt_prerelease", "trading_decision", at(prev, 15)),
                 ("purpose:publication:prev1500", "dbt_prerelease", "publication", at(prev, 15)),
                 ("pre:0940:trading", "dbt_prerelease", "trading_decision", at(d, 9, 40))]
        add(f"dbt_{k + 1:02d}", "UK_DBT", rec, c, asm, specs, rel, "second", "synthetic")

    # ONS: two market-sensitive and two standard releases (synthetic dates)
    for k, (ds, ms) in enumerate([("2026-11-11", True), ("2026-12-16", True), ("2026-11-19", False), ("2026-12-10", False)]):
        pub = date.fromisoformat(ds)
        kind = "market-sensitive" if ms else "standard (not market-sensitive)"
        rec, c, asm = ons(pub, ms, f"ONS {kind} statistical release, publication date {ds} (synthetic)")
        prev = pub - timedelta(days=1)
        at = lambda dd, h, m=0: datetime(dd.year, dd.month, dd.day, h, m, tzinfo=UK)  # noqa: E731
        specs = [("web:0650", "ons_website", "research_backtest", at(pub, 6, 50)),
                 (None, "ons_website", "research_backtest", at(pub, 8, 15)),
                 ("web:1045", "ons_website", "research_backtest", at(pub, 10, 45)),
                 ("pre:prev1600:internal", "ons_prerelease", "internal_review", at(prev, 16)),
                 ("route:ons_prerelease:0815", "ons_prerelease", "research_backtest", at(pub, 8, 15))]
        add(f"ons_{k + 1:02d}", "UK_ONS", rec, c, asm, specs, datetime(pub.year, pub.month, pub.day, tzinfo=UK), "day", "synthetic")
    return items


def main():
    items = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cases.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
    (OUT / "assumptions.json").write_text(json.dumps(ASSUMPTIONS_TEXT, indent=2), encoding="utf-8")
    from collections import Counter
    print(len(items), "items;", len({i["base_id"] for i in items}), "bases")
    for reg in ("strict", "practical"):
        print(reg, Counter(i["labels"][reg] for i in items))


if __name__ == "__main__":
    main()
