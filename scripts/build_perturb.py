"""Documentation-perturbation pairs (tracker 16, D-016, D-017).

Same record and same query, documentation text changed in exactly one fact (release time, guaranteed vs typical lag,
lag size, pre-release window, embargo scope, route refresh cadence, stated vs missing time), so the gold answer flips.
Paraphrase variants restate the same facts in other words, so the gold answer must NOT change.

Providers are fictional, so neither closed-book knowledge nor the pilot's assumptions help. Labels use one regime,
'doc': only what the variant text states (strict semantics, no assumptions); the record carries only the anchor.
Each variant's text and its hand contract are generated from the same parameters, and labels come from the shared
resolver. All labels are DRAFT until a human checks them.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from routepit.contract import TemporalContract
from routepit.resolution.resolver import resolve
from routepit.legacy_evidence import evidence  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/perturb"
ET = ZoneInfo("America/New_York")
DRAFT = "DRAFT - needs human verification"
Z = timedelta(0)


def ev(doc, span="see document"):
    return evidence(doc, span, limit=10**6)


def iv(lo, hi, doc):
    return {"state": "interval", "lower": lo.isoformat(), "upper": hi.isoformat(), "evidence": ev(doc)}


def typ(lo, doc):
    tv = {"state": "typical", "typical_latency": "doc", "evidence": ev(doc)}
    if lo is not None:
        tv["lower"] = lo.isoformat()
    return tv


def next_day_at(t, hh, mm=0):
    d = (t.astimezone(ET) + timedelta(days=1)).date()
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET)


# ------------------------------------------------------------------------------------------------------------------
# Each template: provider, route, recipient, anchor kind, variants {vid: (text, tv_fn(anchor) , policies_fn(anchor))},
# records (anchor datetimes), queries [(qid, offset_fn(anchor)->cutoff, purpose)], and pairs [(v1, v2, kind)].
# ------------------------------------------------------------------------------------------------------------------
T = []

# T1 release time on a date (anchor = 00:00 ET on the release date; time is only in the doc)
T.append(dict(
    tid="t1_release_time", provider="Eastbrook Statistics Office", route="eso_website", recipient="public", channel="website",
    anchor_desc="00:00 America/New_York on the scheduled release date",
    route_desc="the public Eastbrook Statistics Office website release",
    variants={
        "h0830": ("Release practice. Eastbrook Statistics Office indicator releases are posted on the public website at 8:30 a.m. Eastern Time on the scheduled release date. "
                  "Releases are never posted before that time and are always online within 5 minutes after it. "
                  "Subscribers to the e-mail alert service receive a notification once the release is online; alert delivery times vary.",
                  lambda a: iv(a + timedelta(hours=8, minutes=30), a + timedelta(hours=8, minutes=35), "t1_release_time__h0830"), None),
        "h1000": ("Release practice. Eastbrook Statistics Office indicator releases are posted on the public website at 10:00 a.m. Eastern Time on the scheduled release date. "
                  "Releases are never posted before that time and are always online within 5 minutes after it. "
                  "Subscribers to the e-mail alert service receive a notification once the release is online; alert delivery times vary.",
                  lambda a: iv(a + timedelta(hours=10), a + timedelta(hours=10, minutes=5), "t1_release_time__h1000"), None),
        "h0830p": ("How releases are published. On each scheduled release date, our indicators go live on the public website at half past eight in the morning (ET). "
                   "Nothing is published earlier than that, and every release is up no more than five minutes later. "
                   "E-mail alerts follow once a release is live, but their timing is not fixed.",
                   lambda a: iv(a + timedelta(hours=8, minutes=30), a + timedelta(hours=8, minutes=35), "t1_release_time__h0830p"), None),
    },
    records=[datetime(2026, 3, 10, tzinfo=ET), datetime(2026, 9, 15, tzinfo=ET)],
    record_fields=lambda a: {"release_date": a.date().isoformat()},
    queries=[("at0800", lambda a: a + timedelta(hours=8), "research_backtest"),
             ("at0900", lambda a: a + timedelta(hours=9), "research_backtest"),
             ("at1030", lambda a: a + timedelta(hours=10, minutes=30), "research_backtest")],
    pairs=[("h0830", "h1000", "perturb"), ("h0830", "h0830p", "paraphrase")],
))

# T2 guaranteed vs typical lag, and lag size (anchor = acceptance time, in the record)
T.append(dict(
    tid="t2_lag", provider="Harbor Filings Registry", route="hfr_website", recipient="public", channel="website",
    anchor_desc="the filing's acceptance time recorded by the registry",
    route_desc="the public Harbor Filings Registry website (filing pages)",
    variants={
        "g10": ("Publication of accepted filings. Every accepted filing appears on the public website within 10 minutes of its acceptance time. "
                "This is a service guarantee. The registry's nightly statistics file is produced separately and is not covered by this guarantee.",
                lambda a: iv(a, a + timedelta(minutes=10), "t2_lag__g10"), None),
        "t10": ("Publication of accepted filings. Accepted filings usually appear on the public website within about 10 minutes of acceptance, "
                "but delays can occur and we cannot guarantee any particular time. The registry's nightly statistics file is produced separately.",
                lambda a: typ(a, "t2_lag__t10"), None),
        "g60": ("Publication of accepted filings. Every accepted filing appears on the public website within 60 minutes of its acceptance time. "
                "This is a service guarantee. The registry's nightly statistics file is produced separately and is not covered by this guarantee.",
                lambda a: iv(a, a + timedelta(minutes=60), "t2_lag__g60"), None),
        "g10p": ("When filings go public. We guarantee that a filing is visible on our public website no later than ten minutes after we accept it. "
                 "A separate statistics file is built overnight and has no such commitment.",
                 lambda a: iv(a, a + timedelta(minutes=10), "t2_lag__g10p"), None),
    },
    records=[datetime(2026, 5, 12, 14, 7, 31, tzinfo=ET), datetime(2026, 10, 6, 9, 41, 2, tzinfo=ET)],
    record_fields=lambda a: {"acceptance_time": a.isoformat()},
    queries=[("m1m", lambda a: a - timedelta(minutes=1), "research_backtest"),
             ("p5m", lambda a: a + timedelta(minutes=5), "research_backtest"),
             ("p15m", lambda a: a + timedelta(minutes=15), "research_backtest"),
             ("p90m", lambda a: a + timedelta(minutes=90), "research_backtest")],
    pairs=[("g10", "t10", "perturb"), ("g10", "g60", "perturb"), ("g10", "g10p", "paraphrase")],
))

# T3 pre-release window and embargo scope (anchor = official release time, in the record)
LOCK = "The lock-up is held in a secure room and recipients' devices are disconnected."
T.append(dict(
    tid="t3_lockup", provider="Lakeside Economic Bureau", route="leb_lockup", recipient="authorised_prerelease", channel="other",
    anchor_desc="the official public release time",
    route_desc="Lakeside Economic Bureau lock-up (pre-release) access for authorised recipients",
    variants={
        "n60_pub": (f"Pre-release access. Authorised recipients enter the lock-up, which opens exactly 60 minutes before the official release time. {LOCK} "
                    "Until the official release, recipients may not publish the figures or communicate them outside their organisation.",
                    lambda a: iv(a - timedelta(minutes=60, microseconds=1), a - timedelta(minutes=60), "t3_lockup__n60_pub"),
                    lambda a: [("embargo_until_public_release", ["publication"], a)]),
        "n30_pub": (f"Pre-release access. Authorised recipients enter the lock-up, which opens exactly 30 minutes before the official release time. {LOCK} "
                    "Until the official release, recipients may not publish the figures or communicate them outside their organisation.",
                    lambda a: iv(a - timedelta(minutes=30, microseconds=1), a - timedelta(minutes=30), "t3_lockup__n30_pub"),
                    lambda a: [("embargo_until_public_release", ["publication"], a)]),
        "n60_trade": (f"Pre-release access. Authorised recipients enter the lock-up, which opens exactly 60 minutes before the official release time. {LOCK} "
                      "Until the official release, recipients may not publish the figures, communicate them outside their organisation, or trade on them.",
                      lambda a: iv(a - timedelta(minutes=60, microseconds=1), a - timedelta(minutes=60), "t3_lockup__n60_trade"),
                      lambda a: [("embargo_until_public_release", ["publication", "trading_decision"], a)]),
        "n60_pubp": ("Lock-up rules. The secure lock-up opens one hour ahead of the official release, no earlier and no later. "
                     "Phones and laptops are disconnected inside. Before the release, nobody in the lock-up may make the figures public or share them with anyone outside their own organisation.",
                     lambda a: iv(a - timedelta(minutes=60, microseconds=1), a - timedelta(minutes=60), "t3_lockup__n60_pubp"),
                     lambda a: [("embargo_until_public_release", ["publication"], a)]),
    },
    records=[datetime(2026, 4, 29, 8, 30, tzinfo=ET), datetime(2026, 11, 24, 10, 0, tzinfo=ET)],
    record_fields=lambda a: {"official_release_time": a.isoformat()},
    queries=[("m45_internal", lambda a: a - timedelta(minutes=45), "internal_review"),
             ("m45_trade", lambda a: a - timedelta(minutes=45), "trading_decision"),
             ("m10_trade", lambda a: a - timedelta(minutes=10), "trading_decision"),
             ("m10_publish", lambda a: a - timedelta(minutes=10), "publication"),
             ("m10_internal", lambda a: a - timedelta(minutes=10), "internal_review")],
    pairs=[("n60_pub", "n30_pub", "perturb"), ("n60_pub", "n60_trade", "perturb"), ("n60_pub", "n60_pubp", "paraphrase")],
))

# T4 route refresh cadence (anchor = acceptance time; route = bulk API)
T.append(dict(
    tid="t4_bulk_api", provider="Harbor Filings Registry", route="hfr_bulk_api", recipient="registered_api_user", channel="api",
    anchor_desc="the filing's acceptance time recorded by the registry",
    route_desc="the Harbor Filings Registry bulk API for registered users",
    variants={
        "same": ("Bulk API. Registered users can download filings through the bulk API. The website shows each accepted filing within 10 minutes of acceptance, "
                 "and the bulk API is updated at the same time as the website, so a filing is available through the API within 10 minutes of acceptance as well.",
                 lambda a: iv(a, a + timedelta(minutes=10), "t4_bulk_api__same"), None),
        "nightly": ("Bulk API. Registered users can download filings through the bulk API. The website shows each accepted filing within 10 minutes of acceptance. "
                    "The bulk API is refreshed once a night: the refresh runs between 02:00 and 04:00 Eastern Time, and a filing becomes available through the API in the first refresh after its acceptance.",
                    lambda a: iv(next_day_at(a, 2), next_day_at(a, 4), "t4_bulk_api__nightly"), None),
        "nightlyp": ("Getting filings in bulk. The website lists a filing no more than ten minutes after we accept it. "
                     "The bulk API works differently: it is rebuilt overnight, starting no earlier than 2 a.m. and finishing by 4 a.m. ET, and each rebuild picks up every filing accepted before it began.",
                     lambda a: iv(next_day_at(a, 2), next_day_at(a, 4), "t4_bulk_api__nightlyp"), None),
    },
    records=[datetime(2026, 5, 12, 14, 7, 31, tzinfo=ET), datetime(2026, 10, 6, 9, 41, 2, tzinfo=ET)],
    record_fields=lambda a: {"acceptance_time": a.isoformat()},
    queries=[("p20m", lambda a: a + timedelta(minutes=20), "research_backtest"),
             ("next0300", lambda a: next_day_at(a, 3), "research_backtest"),
             ("next0500", lambda a: next_day_at(a, 5), "research_backtest")],
    pairs=[("same", "nightly", "perturb"), ("nightly", "nightlyp", "paraphrase")],
))

# T5 stated time vs date only (anchor = 00:00 ET on the publication date)
T.append(dict(
    tid="t5_time_given", provider="Northgate Data Service", route="nds_portal", recipient="public", channel="website",
    anchor_desc="00:00 America/New_York on the publication date",
    route_desc="the public Northgate Data Service data portal",
    variants={
        "dateonly": ("Publication schedule. Northgate Data Service publishes each dataset on its portal on the publication date shown in the calendar. "
                     "The calendar lists dates only; no publication time is given.",
                     lambda a: iv(a, a + timedelta(days=1), "t5_time_given__dateonly"), None),
        "t0600": ("Publication schedule. Northgate Data Service publishes each dataset on its portal on the publication date shown in the calendar, "
                  "between 6:00 and 6:15 a.m. Eastern Time, and never earlier.",
                  lambda a: iv(a + timedelta(hours=6), a + timedelta(hours=6, minutes=15), "t5_time_given__t0600"), None),
    },
    records=[datetime(2026, 2, 3, tzinfo=ET), datetime(2026, 8, 4, tzinfo=ET)],
    record_fields=lambda a: {"publication_date": a.date().isoformat()},
    queries=[("at0500", lambda a: a + timedelta(hours=5), "research_backtest"),
             ("at0900", lambda a: a + timedelta(hours=9), "research_backtest"),
             ("next0030", lambda a: a + timedelta(days=1, minutes=30), "research_backtest")],
    pairs=[("dateonly", "t0600", "perturb")],
))


def contract(t, rec, a, vid):
    _text, tv_fn, pol_fn = t["variants"][vid]
    pols = []
    for k, (rule, purposes, until) in enumerate(pol_fn(a) if pol_fn else []):
        pols.append({"policy_id": f"p{k}", "effective_from": "2000-01-01T00:00:00+00:00", "effective_to": until.isoformat(),
                     "applies_to": {"recipient_classes": [t["recipient"]], "purposes": purposes}, "rule": rule, "evidence": ev(f"{t['tid']}__{vid}")})
    return TemporalContract.model_validate({
        "record": {"source": t["provider"], "dataset": t["tid"], "record_id": rec["record_id"], "version": "first_release"},
        "clocks": {}, "access": [{"route": {"provider": t["provider"], "channel": t["channel"], "endpoint": t["route"]},
                                  "recipient_class": t["recipient"], "view_mode": "current", "route_availability": tv_fn(a)}],
        "policy": pols, "provenance": {"compiled_by": "perturb-hand-v1", "label_status": "draft", "documents": []}})


def build(templates=None):
    items, docs, pairs = [], {}, []
    for t in (templates or T):
        for vid, (text, *_r) in t["variants"].items():
            docs[f"{t['tid']}__{vid}"] = text
        for ri, a in enumerate(t["records"]):
            rec = {"source": t["provider"], "record_id": f"{t['tid']}_rec{ri + 1}", "synthetic": True, **t["record_fields"](a)}
            for vid in t["variants"]:
                c = contract(t, rec, a, vid)
                for qid, cut, purpose in t["queries"]:
                    ct = cut(a)
                    iid = f"{t['tid']}__rec{ri + 1}__{vid}__{qid}"
                    gold = resolve(c, t["route"], t["recipient"], purpose, ct)
                    items.append({"id": iid, "template": t["tid"], "base_id": f"{t['tid']}_rec{ri + 1}", "variant": vid, "query_id": qid,
                                  "family": t["provider"], "doc_id": f"{t['tid']}__{vid}", "record": rec,
                                  "query": {"route": t["route"], "recipient": t["recipient"], "purpose": purpose, "view_mode": "current", "cutoff": ct.isoformat()},
                                  "question": (f"Using {t['route_desc']} as a {t['recipient'].replace('_', ' ')} user, could record {rec['record_id']} have been used for "
                                               f"{purpose.replace('_', ' ')} at {ct.strftime('%Y-%m-%d %H:%M:%S %Z')}?"),
                                  "labels": {"doc": gold}, "label_status": DRAFT})
                for v1, v2, kind in t["pairs"]:
                    pass
            for v1, v2, kind in t["pairs"]:
                for qid, *_ in t["queries"]:
                    a_id, b_id = (f"{t['tid']}__rec{ri + 1}__{v}__{qid}" for v in (v1, v2))
                    pairs.append({"a": a_id, "b": b_id, "kind": kind})
    gold = {i["id"]: i["labels"]["doc"] for i in items}
    for p in pairs:
        p["gold_differs"] = gold[p["a"]] != gold[p["b"]]
    return items, docs, pairs


def main(templates=None, out=None):
    templates, out = templates or T, out or OUT
    items, docs, pairs = build(templates)
    (out / "docs").mkdir(parents=True, exist_ok=True)
    for d, text in docs.items():
        (out / "docs" / f"{d}.txt").write_text(text + "\n", encoding="utf-8")
    (out / "cases.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
    (out / "pairs.jsonl").write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
    meta = {t["tid"]: {"provider": t["provider"], "route": t["route"], "recipient": t["recipient"], "channel": t["channel"],
                       "anchor_desc": t["anchor_desc"], "route_desc": t["route_desc"]} for t in templates}
    (out / "templates.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    from collections import Counter
    print(len(items), "items;", len(docs), "documents;", len(pairs), "pairs", Counter(i["labels"]["doc"] for i in items))
    for kind in ("perturb", "paraphrase"):
        ps = [p for p in pairs if p["kind"] == kind]
        print(kind, len(ps), "gold differs:", sum(p["gold_differs"] for p in ps))


if __name__ == "__main__":
    main()
