"""Build E0 pilot cases (items 5-6): 30 base records + single-dimension variants, with DRAFT labels.

Labels are drafted by the explicit annotation rules below (an annotator aid, NOT the RoutePIT system; the system
lives in src/routepit and never imports this file). Every label is DRAFT until a human verifies it (D-005). Rebuilding resets label_status to DRAFT; the 2026-12-18 verification (D-013) covers the committed cases.jsonl only.
Two regimes (D-007): strict = only documented guarantees; practical = adds the named assumptions A1-A6.
"""
from __future__ import annotations

import csv
import glob
import json
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
ET = ZoneInfo("America/New_York")
UTC = timezone.utc
INF = datetime.max.replace(tzinfo=UTC)
DRAFT = "DRAFT - needs human verification"

ASSUMPTIONS = {
    "A1": "SEC website availability <= acceptance + 24h (SEC: typically 1-3 min, not guaranteed)",
    "A2": "SEC submissions/XBRL API availability <= acceptance + 24h (SEC: typical <1 s / <1 min, may be longer)",
    "A3": "SEC submissions.zip bulk file: not before next 02:00 ET after acceptance, available by next 06:00 ET (SEC: republished nightly ~03:00 ET)",
    "A4": "BLS/BEA public website availability <= scheduled release + 5 min",
    "A5": "(restates documentation) FRED/ALFRED vintage dated D became known during D (ET)",
    "A6": "BLS public API availability <= scheduled release + 24h (timing undocumented)",
}


def manifest(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    return {r.get("doc_id") or r.get("key"): r for r in rows if "sha256" in r}


DOCS = manifest(ROOT / "data/raw_documents/manifest.jsonl")
OBS = manifest(ROOT / "data/observed_events/manifest.jsonl")


@dataclass
class Window:
    """Availability time in (lower, upper]: UNAVAILABLE if t <= lower, AVAILABLE if t >= upper."""
    lower: datetime
    upper: datetime
    basis: str
    docs: list = field(default_factory=list)


def judge(w: Window, t: datetime, permitted: bool | None, validated: bool = True) -> str:
    if permitted is False:
        return "UNAVAILABLE"
    if t <= w.lower:
        return "UNAVAILABLE"
    if t >= w.upper and permitted is True and validated:
        return "AVAILABLE"
    return "UNRESOLVED"


def next_et(dt: datetime, hh: int) -> datetime:
    loc = dt.astimezone(ET)
    d = loc.date() + timedelta(days=1)
    return datetime.combine(d, time(hh), ET).astimezone(UTC)


# ---------------------------------------------------------------- SEC ----------------------------------------------------------------
SEC_PICKS = [  # (ticker, accession, note)
    ("AAPL", "0000320193-26-000026", "10-K"),
    ("MSFT", "0001193125-26-436133", "10-Q"),
    ("NVDA", "0001045810-26-000101", "10-Q"),
    ("JPM", "0001628280-26-069523", "10-Q"),
    ("TSLA", "0001628280-26-077324", "8-K accepted after 17:30 ET: filingDate is next day"),
    ("TSLA", "0001628280-26-066775", "10-Q accepted in the evening ET"),
    ("AAPL", "0001140361-26-035325", "8-K/A amending 0001140361-26-015711"),
    ("MSFT", "0000950170-25-061046", "10-Q before the 2025-05-19 PDS spec update"),
    ("NVDA", "0001045810-26-000082", "8-K morning filing"),
    ("JPM", "0000019617-26-000407", "8-K morning filing"),
]


def sec_records():
    subs = {}
    for f in glob.glob(str(ROOT / "data/observed_events/sec_submissions/*.json")):
        tic = Path(f).name.split("__")[0]
        r = json.load(open(f, encoding="utf-8"))["filings"]["recent"]
        subs[tic] = (r, OBS[tic])
    out = []
    for tic, acc, note in SEC_PICKS:
        r, obs = subs[tic]
        i = r["accessionNumber"].index(acc)
        out.append({
            "ticker": tic, "accession": acc, "form": r["form"][i], "note": note,
            "acceptance": datetime.fromisoformat(r["acceptanceDateTime"][i].replace(".000Z", "+00:00")),
            "filing_date": r["filingDate"][i], "report_date": r["reportDate"][i],
            "local_receipt": datetime.fromisoformat(obs["retrieved_at"]), "obs_sha": obs["sha256"],
        })
    return out


def sec_window(rec, route):
    a = rec["acceptance"]
    if route == "sec_website":
        return {"strict": Window(a, INF, "S1: no website timestamp; lag not guaranteed", ["sec_webmaster_faq"]),
                "practical": Window(a, a + timedelta(hours=24), "A1", ["sec_webmaster_faq"])}
    if route in ("sec_submissions_api", "sec_xbrl_api"):
        return {"strict": Window(a, INF, "API delay typical, may be longer", ["sec_edgar_apis"]),
                "practical": Window(a, a + timedelta(hours=24), "A2", ["sec_edgar_apis"])}
    if route == "sec_bulk_zip":
        return {"strict": Window(a, INF, "nightly ~03:00 ET, approximate", ["sec_edgar_apis"]),
                "practical": Window(next_et(a, 2), next_et(a, 6), "A3", ["sec_edgar_apis"])}
    if route == "sec_pds":
        return {"strict": Window(a, INF, "PDS after website since 2025 spec; no timing", ["sec_pds_system"]),
                "practical": Window(a, INF, "no assumption made for PDS timing", ["sec_pds_system"])}
    if route == "local_store":
        lr = rec["local_receipt"]
        return {k: Window(lr - timedelta(seconds=1), lr, "observed local receipt (exact)", []) for k in ("strict", "practical")}
    raise KeyError(route)


SEC_ROUTES = {"sec_website": "public", "sec_submissions_api": "public", "sec_bulk_zip": "public",
              "sec_pds": "subscriber", "local_store": "internal_system"}


def sec_cutoffs(rec):
    a = rec["acceptance"]
    return {"acc-60s": a - timedelta(seconds=60), "acc+30s": a + timedelta(seconds=30),
            "acc+26h": a + timedelta(hours=26), "after_local_receipt": rec["local_receipt"] + timedelta(hours=1)}


# ---------------------------------------------------------- BLS / BEA releases ----------------------------------------------------------
def et(s):
    return datetime.fromisoformat(s).replace(tzinfo=ET).astimezone(UTC)


RELEASES = [  # (base_id, agency, release name, scheduled ET, schedule doc, ALFRED series, vintage date)
    ("bls_es_2026_08", "BLS", "Employment Situation, August 2026", "2026-09-04T08:30", "bls_schedule_2026_09", "PAYEMS", "2026-09-04"),
    ("bls_es_2026_09", "BLS", "Employment Situation, September 2026", "2026-10-02T08:30", "bls_schedule_2026_10", "PAYEMS", "2026-10-02"),
    ("bls_es_2026_10", "BLS", "Employment Situation, October 2026", "2026-11-06T08:30", "bls_schedule_2026_11", "PAYEMS", "2026-11-06"),
    ("bls_es_2026_11", "BLS", "Employment Situation, November 2026", "2026-12-04T08:30", "bls_schedule_2026_12", "PAYEMS", "2026-12-04"),
    ("bls_ur_2026_10", "BLS", "Employment Situation (unemployment rate), October 2026", "2026-11-06T08:30", "bls_schedule_2026_11", "UNRATE", "2026-11-06"),
    ("bea_gdp_q2_adv", "BEA", "GDP (Advance Estimate), 2nd Quarter 2026", "2026-07-30T08:30", "bea_schedule_full", "GDPC1", "2026-07-30"),
    ("bea_gdp_q2_2nd", "BEA", "GDP (Second Estimate), 2nd Quarter 2026", "2026-08-26T08:30", "bea_schedule_full", "GDPC1", "2026-08-26"),
    ("bea_gdp_q2_3rd", "BEA", "GDP (Third Estimate), 2nd Quarter 2026", "2026-09-30T08:30", "bea_schedule_full", "GDPC1", "2026-09-30"),
    ("bea_gdp_q3_adv", "BEA", "GDP (Advance Estimate), 3rd Quarter 2026", "2026-10-29T08:30", "bea_schedule_full", "GDPC1", "2026-10-29"),
    ("bea_gdp_q3_2nd", "BEA", "GDP (Second Estimate), 3rd Quarter 2026", "2026-11-25T08:30", "bea_schedule_full", "GDPC1", "2026-11-25"),
]


def release_window(agency, sched, route, doc):
    if route == "website":
        strict_lower = sched if agency == "BEA" else sched - timedelta(days=3650)  # BEA: not disseminated before release (S5); BLS: no grounded rule
        return {"strict": Window(strict_lower, INF, "release time scheduled; posting lag undocumented", [doc] + (["bea_embargo_policy"] if agency == "BEA" else [])),
                "practical": Window(sched, sched + timedelta(minutes=5), "A4", [doc])}
    if route == "api" and agency == "BLS":
        return {"strict": Window(sched - timedelta(days=3650), INF, "API timing undocumented", ["bls_api_faq"]),
                "practical": Window(sched, sched + timedelta(hours=24), "A6", ["bls_api_faq", doc])}
    if route == "prerelease" and agency == "BEA":
        w = Window(sched - timedelta(minutes=30), INF, "no earlier than 30 min before release; receipt not guaranteed", ["bea_embargo_policy"])
        return {"strict": w, "practical": w}
    raise KeyError(route)


def release_cutoffs(sched):
    return {"rel-45m": sched - timedelta(minutes=45), "rel-10m": sched - timedelta(minutes=10),
            "rel+1m": sched + timedelta(minutes=1), "rel+2h": sched + timedelta(hours=2)}


# ------------------------------------------------------------ FRED / ALFRED ------------------------------------------------------------
def alfred_value(series, vintage, obs_date):
    key = f"{series}_{vintage}"
    if key not in OBS:
        return None, None
    rows = list(csv.reader(open(ROOT / OBS[key]["path"], encoding="utf-8")))
    return dict(rows[1:]).get(obs_date), OBS[key]["sha256"]


ALFRED_CASES = [  # (base_id, series, observation, first-release vintage, revised vintage, first release ET)
    ("alfred_payems_2026_08", "PAYEMS", "2026-08-01", "2026-09-04", "2026-10-02", "2026-09-04T08:30"),
    ("alfred_payems_2026_09", "PAYEMS", "2026-09-01", "2026-10-02", "2026-11-06", "2026-10-02T08:30"),
    ("alfred_payems_2026_10", "PAYEMS", "2026-10-01", "2026-11-06", "2026-12-05", "2026-11-06T08:30"),
    ("alfred_gdpc1_2026_q2", "GDPC1", "2026-04-01", "2026-07-31", "2026-08-27", "2026-07-30T08:30"),
    ("alfred_unrate_2026_10", "UNRATE", "2026-10-01", "2026-11-06", "2026-12-05", "2026-11-06T08:30"),
    ("alfred_payems_2026_11", "PAYEMS", "2026-11-01", "2026-12-05", None, "2026-12-04T08:30"),
    ("alfred_gdpc1_2026_q2_v", "GDPC1", "2026-04-01", "2026-07-31", "2026-08-27", "2026-07-30T08:30"),
    ("alfred_payems_2026_08_v", "PAYEMS", "2026-08-01", "2026-09-04", "2026-10-02", "2026-09-04T08:30"),
    ("alfred_payems_2026_09_v", "PAYEMS", "2026-09-01", "2026-10-02", "2026-11-06", "2026-10-02T08:30"),
    ("alfred_payems_2026_10_v", "PAYEMS", "2026-10-01", "2026-11-06", "2026-12-05", "2026-11-06T08:30"),
]


def vintage_window(release_day: str):
    d = datetime.fromisoformat(release_day).date()
    start = datetime.combine(d, time(0), ET).astimezone(UTC)
    end = datetime.combine(d + timedelta(days=1), time(0), ET).astimezone(UTC)
    # realtime_start = the date the value became known (fred_realtime_period): documented to day precision,
    # so availability lies within that ET day in both regimes (A5 only restates this).
    w = Window(start, end, "vintage date = day the value became known (day precision)", ["fred_realtime_period"])
    return {"strict": w, "practical": w}


# ------------------------------------------------------------------ build ------------------------------------------------------------------
def item(base_id, family, dim, record, query, windows, permitted, scalar_ts, question, origin="observed", validated=True, note=""):
    t = query["cutoff"]
    labels = {k: judge(w, t, permitted, validated) for k, w in windows.items()}
    docs = sorted({d for w in windows.values() for d in w.docs})
    return {
        "id": f"{base_id}__{dim}" if dim else base_id, "base_id": base_id, "family": family, "variant_dim": dim,
        "origin": origin, "question": question, "record": record,
        "query": {**query, "cutoff": t.isoformat()},
        "scalar_ts": scalar_ts.isoformat() if scalar_ts else None,
        "labels": labels, "label_status": DRAFT,
        "rationale": {k: w.basis for k, w in windows.items()} | ({"note": note} if note else {}),
        "evidence_docs": [{"doc_id": d, "sha256": DOCS[d]["sha256"]} for d in docs if d in DOCS],
    }


def build():
    items = []
    # SEC: base = website/public at acc+30s ... plus route x cutoff variants
    for k, rec in enumerate(sec_records()):
        base_id = f"sec_{k + 1:02d}_{rec['ticker'].lower()}"
        record = {"source": "SEC_EDGAR", "dataset": "filings", "record_id": rec["accession"], "version": "amendment" if "/A" in rec["form"] else "original",
                  "form": rec["form"], "local_receipt_utc": rec["local_receipt"].isoformat(), "acceptance_utc": rec["acceptance"].isoformat(), "filing_date": rec["filing_date"], "report_date": rec["report_date"],
                  "observation_sha256": rec["obs_sha"]}
        cuts = sec_cutoffs(rec)
        for route, recip in SEC_ROUTES.items():
            for cname, t in cuts.items():
                is_base = route == "sec_website" and cname == "acc+26h"
                dim = None if is_base else ("route" if cname == "acc+26h" else "cutoff" if route == "sec_website" else "route+cutoff")
                if dim == "route+cutoff":
                    continue  # single-dimension variants only
                q = {"route": route, "recipient": recip, "purpose": "research_backtest", "view_mode": "current", "cutoff": t}
                question = (f"Using {route.replace('_', ' ')} as a {recip.replace('_', ' ')} user, could a researcher have used SEC filing "
                            f"{rec['accession']} ({rec['form']}) for a backtest decision at {t.astimezone(ET):%Y-%m-%d %H:%M:%S %Z}?")
                items.append(item(base_id, "SEC", f"{dim}:{route}:{cname}" if dim else None, record, q, sec_window(rec, route), True,
                                  rec["acceptance"], question, note=rec["note"]))
        # precision variant: filing_date (date-only) instead of acceptance as the scalar stamp
        q = {"route": "sec_website", "recipient": "public", "purpose": "research_backtest", "view_mode": "current", "cutoff": cuts["acc+26h"]}
        fd = datetime.combine(datetime.fromisoformat(rec["filing_date"]).date(), time(0), ET).astimezone(UTC)
        items.append(item(base_id, "SEC", "precision:filing_date_scalar", record, q, sec_window(rec, "sec_website"), True, fd,
                          (f"Using sec website as a public user, (scalar stamp = filingDate) could a researcher have used SEC filing "
                           f"{rec['accession']} ({rec['form']}) for a backtest decision at {cuts['acc+26h'].astimezone(ET):%Y-%m-%d %H:%M:%S %Z}?"),
                          note="scalar baseline sees date-only filingDate"))
    # amendment version variant (AAPL 8-K/A vs original 8-K)
    # BLS / BEA
    for base_id, agency, name, sched_s, doc, series, vday in RELEASES:
        sched = et(sched_s)
        record = {"source": agency, "dataset": series, "record_id": name, "version": "first_release", "scheduled_release_et": sched_s}
        routes = {"website": "public"} | ({"api": "public"} if agency == "BLS" else {"prerelease": "authorised_prerelease"})
        for route, recip in routes.items():
            for cname, t in release_cutoffs(sched).items():
                is_base = route == "website" and cname == "rel+2h"
                dim = None if is_base else ("route" if cname == "rel+2h" else "cutoff" if route == "website" else None)
                if dim is None and not is_base:
                    if route == "prerelease" and cname == "rel-10m":
                        dim = "route+recipient"  # the classic access-vs-permission case, kept as one documented variant
                    else:
                        continue
                for purpose in (["research_backtest"] if route != "prerelease" else ["internal_review", "trading_decision"]):
                    permitted = True
                    if route == "prerelease" and t < sched:
                        permitted = purpose == "internal_review"  # BEA: no external communication before release
                    q = {"route": route, "recipient": recip, "purpose": purpose, "view_mode": "current", "cutoff": t}
                    question = (f"Could a {recip.replace('_', ' ')} user, via the {agency} {route}, use '{name}' for {purpose.replace('_', ' ')} "
                                f"at {t.astimezone(ET):%Y-%m-%d %H:%M %Z}?")
                    did = f"{dim}:{route}:{cname}:{purpose}" if dim else (None if purpose == "research_backtest" else f"purpose:{purpose}")
                    items.append(item(base_id, agency, did, record, q, release_window(agency, sched, route, doc), permitted, sched, question))
    # FRED / ALFRED
    for base_id, series, obs, v1, v2, rel_s in ALFRED_CASES:
        rel = et(rel_s)
        val1, sha1 = alfred_value(series, v1, obs)
        val2, sha2 = alfred_value(series, v2, obs) if v2 else (None, None)
        record = {"source": "FRED_ALFRED", "dataset": series, "record_id": f"{series}@{obs}", "first_vintage": v1, "first_value": val1,
                  "revised_vintage": v2, "revised_value": val2, "release_day_et": et(rel_s).astimezone(ET).date().isoformat(), "observation_sha256": [s for s in (sha1, sha2) if s]}
        vw = vintage_window(rel.astimezone(ET).date().isoformat())
        if base_id.endswith("_v") and v2:
            # version question: was the REVISED value usable at a cutoff between first release and revision?
            rv = vintage_window(v2)
            t = rel + timedelta(days=3)
            q = {"route": "fred_api", "recipient": "registered_api_user", "purpose": "research_backtest", "view_mode": "vintage", "cutoff": t, "version": "revised"}
            question = f"In a backtest at {t.astimezone(ET):%Y-%m-%d %H:%M %Z}, could the revised {series} value for {obs} (vintage {v2}) be used?"
            items.append(item(base_id, "FRED", None, record, q, rv, True, datetime.combine(datetime.fromisoformat(obs).date(), time(0), ET).astimezone(UTC),
                              question, note="scalar = observation date (classic look-ahead); revised value not yet published"))
            q2 = dict(q, view_mode="current")
            items.append(item(base_id, "FRED", "view_mode:current", record, q2, rv, True, None,
                              question.replace("(vintage", "(current FRED view; vintage"), note="current view returns the revised value: look-ahead"))
            continue
        for cname, t in {"rel_day_08:00": rel - timedelta(minutes=30), "rel+1m": rel + timedelta(minutes=1), "rel+1d": rel + timedelta(days=1)}.items():
            q = {"route": "fred_api", "recipient": "registered_api_user", "purpose": "research_backtest", "view_mode": "vintage", "cutoff": t, "version": "first_release"}
            question = f"Could the first-release {series} value for {obs} be used in a backtest at {t.astimezone(ET):%Y-%m-%d %H:%M %Z} (ALFRED vintage {v1})?"
            dim = None if cname == "rel+1d" else f"cutoff:{cname}"
            items.append(item(base_id, "FRED", dim, record, q, vw, True,
                              datetime.combine(datetime.fromisoformat(v1).date(), time(0), ET).astimezone(UTC), question,
                              note="ALFRED vintage is day-precision; release was 08:30 ET (" + ("BLS" if series != "GDPC1" else "BEA") + " schedule)"))
    return items


def main():
    items = build()
    out = ROOT / "benchmarks/pilot/cases.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    (ROOT / "benchmarks/pilot/assumptions.json").write_text(json.dumps(ASSUMPTIONS, indent=2), encoding="utf-8")
    bases = {i["base_id"] for i in items}
    print(f"{len(bases)} base cases, {len(items)} items -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
