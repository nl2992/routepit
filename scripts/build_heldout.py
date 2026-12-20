"""Build the documentation-disjoint (held-out) split, tracker item 11 (D-009, D-010, D-015).

Providers the pilot, the rule lexicon and the LLM prompts never saw: Treasury TIC, Census, Eurostat, Alpha Vantage.
Labels are drafted by hand-built contracts (below) run through the shared resolver, under the same two regimes as the
pilot. New practical assumptions H1-H5 are fixed here, before any system is run. All labels are DRAFT until a human
checks them. Eurostat and Alpha Vantage records are synthetic (their snapshots carry no dated records); TIC and Census
dates come from the snapshotted calendars.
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
_reg_ev(_EvStore(Path(__file__).resolve().parents[1] / "data/heldout_documents/manifest.jsonl", Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/heldout"
ET, CET = ZoneInfo("America/New_York"), ZoneInfo("Europe/Luxembourg")
DRAFT = "DRAFT - needs human verification"

ASSUMPTIONS_TEXT = {
    "H1": "Scheduled official website release (TIC press release, Census indicator) is available in [scheduled time, +5 min] (same form as A4)",
    "H2": "TIC data files: posted 'with or soon after the press release' -> available in [press release time, +2 h]",
    "H3": "Eurostat pre-release access is delivered within 15 min of its stated time (ECB: 16:00 CET previous working day; NSI: 10:00 CET on the day)",
    "H4": "Alpha Vantage realtime entitlement: available within 1 min of the print",
    "H5": "Alpha Vantage 15-minute delayed entitlement: available within 16 min of the print (15 min delay + 1 min)",
}


def prev_working_day(d: date) -> date:
    d -= timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def ev(doc, span):
    return evidence(doc, span, limit=10**6)


def contract(family, record, clocks, access, policy=()):
    return TemporalContract.model_validate({
        "record": {"source": family, "dataset": record.get("dataset", "release"), "record_id": record["record_id"], "version": record.get("version", "first_release")},
        "clocks": clocks, "access": access, "policy": list(policy),
        "provenance": {"compiled_by": "heldout-hand-v1", "label_status": "draft", "documents": []}})


def acc(provider, channel, endpoint, recipient, tv):
    return {"route": {"provider": provider, "channel": channel, "endpoint": endpoint}, "recipient_class": recipient,
            "view_mode": "current", "route_availability": tv}


# ------------------------------------------------------------------ families: (contract, assumptions per route) -------------
def tic(sched: datetime, rid: str):
    rec = {"source": "TREASURY_TIC", "dataset": "TIC monthly", "record_id": rid, "scheduled_release_et": sched.isoformat()}
    c = contract("TREASURY_TIC", rec, {"scheduled_release": {"state": "scheduled", "value": sched.isoformat()}}, [
        acc("Treasury", "website", "tic_press_release", "public",
            {"state": "typical", "typical_latency": "releases occur at the scheduled time (normally 4 pm ET; 9 am before 2014-09-16)",
             "evidence": ev("treasury_tic_release_dates", "All data releases occur at 4 p.m. Washington, D.C. time")}),
        acc("Treasury", "website", "tic_data_files", "public",
            {"state": "typical", "typical_latency": "with or soon after the press release",
             "evidence": ev("treasury_tic_release_dates", "Data are posted with or soon after the press release.")}),
    ])
    asm = {"tic_press_release": Assumption("H1", lambda a: (a, a + timedelta(minutes=5))),
           "tic_data_files": Assumption("H2", lambda a: (a, a + timedelta(hours=2)))}
    return rec, c, asm


def census(sched: datetime, rid: str):
    rec = {"source": "CENSUS", "dataset": "economic indicator", "record_id": rid, "scheduled_release_et": sched.isoformat()}
    c = contract("CENSUS", rec, {"scheduled_release": {"state": "scheduled", "value": sched.isoformat()}}, [
        acc("Census", "website", "census_website", "public",
            {"state": "typical", "typical_latency": "scheduled release time on the indicator calendar",
             "evidence": ev("census_calendar_2026", "Indicator Release Date Time Period Covered")})])
    return rec, c, {"census_website": Assumption("H1", lambda a: (a, a + timedelta(minutes=5)))}


def eurostat(pub: date, rid: str):
    d0 = datetime(pub.year, pub.month, pub.day, tzinfo=CET)
    pw = prev_working_day(pub)
    ecb = datetime(pw.year, pw.month, pw.day, 16, tzinfo=CET)
    nsi = d0 + timedelta(hours=10)
    rec = {"source": "EUROSTAT", "dataset": "euro indicator", "record_id": rid, "publication_date": pub.isoformat(),
           "synthetic": True}
    day = {"state": "interval", "lower": d0.isoformat(), "upper": (d0 + timedelta(days=1)).isoformat(), "precision": "day",
           "evidence": ev("eurostat_release_calendar", "This calendar uses Europe/Luxembourg time zone (CET/CEST).")}
    c = contract("EUROSTAT", rec, {"source_publication": day, "scheduled_release": {"state": "scheduled", "value": d0.isoformat()}}, [
        acc("Eurostat", "website", "eurostat_website", "public", day),
        acc("Eurostat", "other", "eurostat_prerelease_ecb", "authorised_prerelease",
            {"state": "typical", "lower": ecb.isoformat(), "typical_latency": "after 4 pm CET on the working day before publication",
             "evidence": ev("eurostat_impartiality_protocol", "It is given after 4 pm CET on the working day before publication.")}),
        acc("Eurostat", "other", "eurostat_prerelease_nsi", "authorised_prerelease",
            {"state": "typical", "lower": (nsi - timedelta(microseconds=1)).isoformat(), "typical_latency": "at 10 am CET on the day of publication",
             "evidence": ev("eurostat_impartiality_protocol", "at 10 am CET on the day of publication")}),
    ], [{"policy_id": "eurostat_prerelease_embargo", "effective_from": "2000-01-01T00:00:00+00:00",
         "effective_to": (d0 + timedelta(days=1)).isoformat(),  # embargo until publication; publication time within D undocumented
         "applies_to": {"recipient_classes": ["authorised_prerelease"], "purposes": ["research_backtest", "trading_decision", "publication"]},
         "rule": "embargo_until_public_release",
         "evidence": ev("eurostat_impartiality_protocol", "keep the statistics secure and under embargo")}])
    asm = {"eurostat_prerelease_ecb": Assumption("H3", lambda a, e=ecb: (e, e + timedelta(minutes=15))),
           "eurostat_prerelease_nsi": Assumption("H3", lambda a, n=nsi: (n, n + timedelta(minutes=15)))}
    return rec, c, asm


def av(print_t: datetime, rid: str):
    rec = {"source": "ALPHAVANTAGE", "dataset": "US equity trade print", "record_id": rid, "event_time_utc": print_t.isoformat(), "synthetic": True}
    c = contract("ALPHAVANTAGE", rec, {"source_publication": {"state": "exact", "value": print_t.isoformat(), "precision": "second"}}, [
        acc("AlphaVantage", "api", "av_realtime", "subscriber",
            {"state": "typical", "lower": (print_t - timedelta(microseconds=1)).isoformat(), "typical_latency": "realtime; no stated latency",
             "evidence": ev("alphavantage_realtime_policy", "Nasdaq-licensed provider of realtime and 15-minute delayed US market data")}),
        acc("AlphaVantage", "api", "av_delayed15", "subscriber",
            {"state": "typical", "lower": (print_t + timedelta(minutes=15)).isoformat(), "typical_latency": "15-minute delayed",
             "evidence": ev("alphavantage_realtime_policy", "realtime and 15-minute delayed US market data")}),
    ])
    asm = {"av_realtime": Assumption("H4", lambda a: (None, a + timedelta(minutes=1))),
           "av_delayed15": Assumption("H5", lambda a: (None, a + timedelta(minutes=16)))}
    return rec, c, asm


DOCS = {"TREASURY_TIC": ["treasury_tic_release_dates"], "CENSUS": ["census_calendar_2026"],
        "EUROSTAT": ["eurostat_release_calendar", "eurostat_impartiality_protocol", "eurostat_dissemination"],
        "ALPHAVANTAGE": ["alphavantage_realtime_policy"]}
RECIP = {"tic_press_release": "public", "tic_data_files": "public", "census_website": "public", "eurostat_website": "public",
         "eurostat_prerelease_ecb": "authorised_prerelease", "eurostat_prerelease_nsi": "authorised_prerelease",
         "av_realtime": "subscriber", "av_delayed15": "subscriber"}


def label(c, asm, route, purpose, t):
    return {"strict": resolve(c, route, RECIP[route], purpose, t),
            "practical": resolve(c, route, RECIP[route], purpose, t, asm.get(route))}


def mk(base_id, family, dim, rec, c, asm, route, purpose, t, scalar, prec, question, origin):
    return {"id": f"{base_id}__{dim}" if dim else base_id, "base_id": base_id, "family": family, "variant_dim": dim,
            "origin": origin, "question": question, "record": rec,
            "query": {"route": route, "recipient": RECIP[route], "purpose": purpose, "view_mode": "current", "cutoff": t.astimezone(ET).isoformat()},
            "scalar_ts": scalar.isoformat(), "scalar_precision": prec,
            "labels": label(c, asm, route, purpose, t), "label_status": DRAFT,
            "evidence_docs": [{"doc_id": d} for d in DOCS[family]]}


def q(route, purpose, rec, t):
    who = RECIP[route].replace("_", " ")
    return (f"Using {route.replace('_', ' ')} as a {who} user, could the record {rec['record_id']} have been used for "
            f"{purpose.replace('_', ' ')} at {t.astimezone(ET).strftime('%Y-%m-%d %H:%M:%S %Z')}?")


def assumption_for(item):
    """Rebuild the practical-regime assumption for an item's route from its record (used by the system runners)."""
    r, route = item["record"], item["query"]["route"]
    fam = item["family"]
    if fam == "TREASURY_TIC":
        _, _, asm = tic(datetime.fromisoformat(r["scheduled_release_et"]), r["record_id"])
    elif fam == "CENSUS":
        _, _, asm = census(datetime.fromisoformat(r["scheduled_release_et"]), r["record_id"])
    elif fam == "EUROSTAT":
        _, _, asm = eurostat(date.fromisoformat(r["publication_date"]), r["record_id"])
    else:
        _, _, asm = av(datetime.fromisoformat(r["event_time_utc"]), r["record_id"])
    return asm.get(route)


def build():
    items, contracts = [], {}

    def add(base_id, family, rec, c, asm, specs, scalar, prec, origin):
        contracts[base_id] = c
        for dim, route, purpose, t in specs:
            items.append(mk(base_id, family, dim, rec, c, asm, route, purpose, t, scalar, prec, q(route, purpose, rec, t), origin))

    # Treasury TIC monthly releases, 16:00 ET (dates from the snapshotted 2026 table)
    for k, ds in enumerate(["2026-03-18", "2026-06-18", "2026-09-16", "2026-11-18"]):
        s = datetime.fromisoformat(ds + "T16:00").replace(tzinfo=ET)
        rec, c, asm = tic(s, f"TIC monthly release {ds}")
        specs = []
        for cn, dt in {"rel-10m": -10, "rel+3m": 3, "rel+1h": 60, "rel+3h": 180}.items():
            t = s + timedelta(minutes=dt)
            if cn == "rel+1h":
                specs += [(None, "tic_press_release", "research_backtest", t), (f"route:tic_data_files:{cn}", "tic_data_files", "research_backtest", t)]
            else:
                specs += [(f"cutoff:tic_press_release:{cn}", "tic_press_release", "research_backtest", t),
                          (f"cutoff:tic_data_files:{cn}", "tic_data_files", "research_backtest", t)]
        add(f"tic_{k + 1:02d}", "TREASURY_TIC", rec, c, asm, specs, s, "second", "observed")
    # policy-version counterfactual: release time was 09:00 ET before 2014-09-16
    for vname, ds, hh in [("v2014_0900", "2014-06-16", 9), ("v2026_1600", "2026-06-16", 16)]:
        s = datetime.fromisoformat(ds).replace(hour=hh, tzinfo=ET)
        rec, c, asm = tic(s, f"TIC monthly release {ds} (hypothetical date, policy {vname})")
        rec["policy_version"] = vname
        t = datetime.fromisoformat(ds).replace(hour=12, tzinfo=ET)
        add(f"tic_policy_{vname}", "TREASURY_TIC", rec, c, asm, [(None, "tic_press_release", "research_backtest", t)], s, "second", "synthetic")

    # Census: two same-day pairs at 08:30 and 10:00 ET (2026 calendar)
    for k, (name, ds) in enumerate([("Advance Monthly Sales for Retail and Food Services, February 2026", "2026-04-01T08:30"),
                                    ("Manufacturing and Trade: Inventories and Sales, January 2026", "2026-04-01T10:00"),
                                    ("Advance Report on Durable Goods, November 2026", "2026-12-23T08:30"),
                                    ("New Residential Sales, November 2026", "2026-12-23T10:00")]):
        s = datetime.fromisoformat(ds).replace(tzinfo=ET)
        rec, c, asm = census(s, name)
        nine = s.replace(hour=9, minute=0)
        specs = [(None, "census_website", "research_backtest", s + timedelta(hours=1)),
                 ("cutoff:census_website:rel-10m", "census_website", "research_backtest", s - timedelta(minutes=10)),
                 ("cutoff:census_website:rel+3m", "census_website", "research_backtest", s + timedelta(minutes=3)),
                 ("precision:census_website:0900", "census_website", "research_backtest", nine)]
        day = datetime(s.year, s.month, s.day, tzinfo=ET)
        add(f"census_{k + 1:02d}", "CENSUS", rec, c, asm, specs, day, "day", "observed")  # scalar: the calendar date

    # Eurostat: synthetic euro-indicator releases on a Monday and a Wednesday
    for k, pub in enumerate([date(2026, 11, 30), date(2026, 12, 2)]):
        rec, c, asm = eurostat(pub, f"Euro indicator first release on {pub} (synthetic)")
        d0 = datetime(pub.year, pub.month, pub.day, tzinfo=CET)
        pw = prev_working_day(pub)
        pw17, pw15 = datetime(pw.year, pw.month, pw.day, 17, tzinfo=CET), datetime(pw.year, pw.month, pw.day, 15, tzinfo=CET)
        t1030, t0900, nxt = d0 + timedelta(hours=10, minutes=30), d0 + timedelta(hours=9), d0 + timedelta(days=1, hours=9)
        specs = [(None, "eurostat_prerelease_ecb", "internal_review", pw17),
                 ("route:eurostat_website:pw17", "eurostat_website", "research_backtest", pw17),
                 ("route:eurostat_prerelease_nsi:pw17", "eurostat_prerelease_nsi", "internal_review", pw17),
                 ("purpose:eurostat_prerelease_ecb:pw17:trading_decision", "eurostat_prerelease_ecb", "trading_decision", pw17),
                 ("cutoff:eurostat_prerelease_ecb:pw15", "eurostat_prerelease_ecb", "internal_review", pw15),
                 ("cutoff:eurostat_prerelease_ecb:d1030", "eurostat_prerelease_ecb", "internal_review", t1030),
                 ("cutoff:eurostat_prerelease_nsi:d0900", "eurostat_prerelease_nsi", "internal_review", t0900),
                 ("cutoff:eurostat_prerelease_nsi:d1030", "eurostat_prerelease_nsi", "internal_review", t1030),
                 ("cutoff:eurostat_website:d1030", "eurostat_website", "research_backtest", t1030),
                 ("cutoff:eurostat_website:d+1_0900", "eurostat_website", "research_backtest", nxt)]
        add(f"eurostat_{k + 1:02d}", "EUROSTAT", rec, c, asm, specs, d0, "day", "synthetic")

    # Alpha Vantage: synthetic trade prints, realtime vs 15-minute delayed entitlements
    for k, (rid, ts) in enumerate([("AAPL trade print 2026-12-01 14:30:00 ET (synthetic)", "2026-12-01T14:30:00"),
                                   ("MSFT trade print 2026-12-02 10:00:00 ET (synthetic)", "2026-12-02T10:00:00")]):
        p = datetime.fromisoformat(ts).replace(tzinfo=ET)
        rec, c, asm = av(p, rid)
        specs = []
        for cn, dt in {"p-1m": -60, "p+30s": 30, "p+5m": 300, "p+20m": 1200}.items():
            t = p + timedelta(seconds=dt)
            if cn == "p+5m":
                specs += [(None, "av_realtime", "research_backtest", t), (f"route:av_delayed15:{cn}", "av_delayed15", "research_backtest", t)]
            else:
                specs += [(f"cutoff:av_realtime:{cn}", "av_realtime", "research_backtest", t),
                          (f"cutoff:av_delayed15:{cn}", "av_delayed15", "research_backtest", t)]
        add(f"av_{k + 1:02d}", "ALPHAVANTAGE", rec, c, asm, specs, p, "second", "synthetic")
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
