"""B1b (ROADMAP_V2): modality minimal-pair set. SYNTHETIC, labels DRAFT - needs human verification.

Same fictional provider, same record, same clock time (09:00 local) in every variant; only the timing modality of the
documentation sentence changes: guaranteed window, guaranteed-by, no-earlier-than, scheduled, typical, date-only, plus
a paraphrase of the guaranteed window (answer must NOT change). Each variant's text and its v2 hand contract come from
the same parameters; labels come from the v2 resolver ('doc' regime: strict, no assumptions). Built after the v2
schema (B1/B2) and before any v2 compiler run, as development data (D-040)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from routepit.v2.contract_v2 import ContractV2
from routepit.v2.resolver_v2 import resolve

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/modality"
DRAFT = "DRAFT - needs human verification"
Z = "0" * 64


def clock(t, tz, day="anchor_day"):
    return {"op": "clock", "time": t, "day": day, "tz": tz}


def variants(tz, noun, place):
    from routepit.legacy_evidence import evidence
    ev = lambda vid: evidence(vid, "see document", limit=10**6)
    return {
        "window": (f"{noun} are posted to {place} at 09:00 local time on the release date. They never appear earlier, and they are always online by 09:05.",
                   lambda v: {"modality": "guaranteed_window", "lower": clock("09:00", tz), "upper": clock("09:05", tz), "evidence": ev(v)}),
        "window_para": (f"Not a minute before 9 a.m. local time on release day, and no later than five past nine, {noun.lower()} go up on {place}.",
                        lambda v: {"modality": "guaranteed_window", "lower": clock("09:00", tz), "upper": clock("09:05", tz), "evidence": ev(v)}),
        "by": (f"{noun} are guaranteed to be on {place} by 09:05 local time on the release date.",
               lambda v: {"modality": "guaranteed_by", "upper": clock("09:05", tz), "evidence": ev(v)}),
        "nlt": (f"{noun} are never posted to {place} before 09:00 local time on the release date.",
                lambda v: {"modality": "no_earlier_than", "lower": clock("09:00", tz), "evidence": ev(v)}),
        "sched": (f"{noun} are released on {place} at 09:00 local time on the release date.",
                  lambda v: {"modality": "scheduled", "at": clock("09:00", tz), "evidence": ev(v)}),
        "typical": (f"{noun} usually appear on {place} within a few hours on the release date; we do not publish a time.",
                    lambda v: {"modality": "typical", "evidence": ev(v)}),
        "dateonly": (f"{noun} are posted to {place} on the release date.",
                     lambda v: {"modality": "date_only", "at": {"op": "date_only", "day": "anchor_day", "tz": tz}, "evidence": ev(v)}),
    }


TEMPLATES = [
    dict(tid="m1_bulletin", provider="Harrowgate Statistics Office", route="hso_website", recipient="public", channel="website",
         tz="Europe/London", noun="Bulletins", place="the public website", route_desc="the public Harrowgate Statistics Office website",
         records=[datetime(2026, 2, 11), datetime(2026, 7, 15)]),
    dict(tid="m2_api", provider="Pemberton Freight Index", route="pfi_api", recipient="registered_api_user", channel="api",
         tz="America/Chicago", noun="Index values", place="the registered-user API", route_desc="the Pemberton Freight Index API for registered users",
         records=[datetime(2026, 3, 4), datetime(2026, 10, 21)]),
    dict(tid="m3_feed", provider="Ostrava Energy Exchange", route="oee_feed", recipient="subscriber", channel="feed",
         tz="Europe/Prague", noun="Settlement prices", place="the subscriber feed", route_desc="the Ostrava Energy Exchange subscriber feed",
         records=[datetime(2026, 1, 20), datetime(2026, 8, 12)]),
]
QUERIES = [("at0800", timedelta(hours=8)), ("at1000", timedelta(hours=10)), ("next0030", timedelta(days=1, minutes=30))]


def build():
    items, docs, pairs = [], {}, []
    for t in TEMPLATES:
        tz = ZoneInfo(t["tz"])
        V = variants(t["tz"], t["noun"], t["place"])
        for ri, d in enumerate(t["records"]):
            a = d.replace(tzinfo=tz)
            rec = {"source": t["provider"], "record_id": f"{t['tid']}_rec{ri + 1}", "synthetic": True, "release_date": a.date().isoformat()}
            for vid, (text, tc) in V.items():
                doc = f"{t['tid']}__{vid}"
                docs[doc] = text
                c = ContractV2.model_validate({"record_id": rec["record_id"], "anchor": a, "compiled_by": "modality-hand-v2", "label_status": "draft",
                                               "routes": [{"route_id": t["route"], "provider": t["provider"], "channel": t["channel"],
                                                           "recipients": {"kind": "listed", "values": [t["recipient"]]}, "possession": tc(doc)}]})
                for qid, off in QUERIES:
                    ct = a + off
                    ans = resolve(c, t["route"], t["recipient"], "research_backtest", ct)
                    items.append({"id": f"{t['tid']}__rec{ri + 1}__{vid}__{qid}", "template": t["tid"], "base_id": rec["record_id"], "variant": vid,
                                  "query_id": qid, "family": t["provider"], "doc_id": doc, "record": rec, "origin": "synthetic",
                                  "query": {"route": t["route"], "recipient": t["recipient"], "purpose": "research_backtest", "view_mode": "current",
                                            "cutoff": ct.isoformat()},
                                  "question": (f"Using {t['route_desc']} as a {t['recipient'].replace('_', ' ')} user, could record {rec['record_id']} "
                                               f"(release date {rec['release_date']}) have been used for research backtest at {ct.strftime('%Y-%m-%d %H:%M %Z')}?"),
                                  "labels": {"doc": ans.final}, "factorised": {"access": ans.access, "permission": ans.permission,
                                                                                "modality": tc(doc)["modality"]},
                                  "label_status": DRAFT})
            for vid in V:
                if vid == "window":
                    continue
                for qid, _ in QUERIES:
                    a_id, b_id = (f"{t['tid']}__rec{ri + 1}__{v}__{qid}" for v in ("window", vid))
                    pairs.append({"a": a_id, "b": b_id, "kind": "paraphrase" if vid == "window_para" else f"modality:{vid}"})
    gold = {i["id"]: i["labels"]["doc"] for i in items}
    for p in pairs:
        p["gold_differs"] = gold[p["a"]] != gold[p["b"]]
    return items, docs, pairs


def main():
    items, docs, pairs = build()
    (OUT / "docs").mkdir(parents=True, exist_ok=True)
    for d, text in docs.items():
        (OUT / "docs" / f"{d}.txt").write_text(text + "\n", encoding="utf-8")
    (OUT / "cases.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
    (OUT / "pairs.jsonl").write_text("".join(json.dumps(p) + "\n" for p in pairs), encoding="utf-8")
    from collections import Counter
    print(len(items), "items", len(docs), "docs", len(pairs), "pairs")
    print("labels", Counter(i["labels"]["doc"] for i in items))
    print("pairs differing by kind", {k: f"{sum(p['gold_differs'] for p in pairs if p['kind']==k)}/{sum(p['kind']==k for p in pairs)}"
                                      for k in sorted({p['kind'] for p in pairs})})
    by = {}
    for i in items:
        if i["template"] == "m1_bulletin" and i["base_id"].endswith("rec1"):
            by.setdefault(i["variant"], []).append(i["labels"]["doc"][:5])
    print(by)


if __name__ == "__main__":
    main()
