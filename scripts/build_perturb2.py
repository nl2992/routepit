"""Fresh documentation-perturbation set (perturb2; tracker 18, D-020). Written AFTER LLM compiler v1 was frozen (D-019),
so it is a test set for v1 as well as v0. New fictional providers and wording; same construction as build_perturb.py.
Two templates go beyond v1's time format on purpose (previous-working-day delivery is expressible; a weekly Friday batch
is not)."""
from __future__ import annotations

from datetime import datetime, timedelta

import build_perturb as BP
from build_perturb import ET, iv, next_day_at, typ

OUT = BP.ROOT / "benchmarks/perturb2"


def prev_wd_at(a, hh, mm=0):
    d = a.astimezone(ET).date() - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET)


def next_friday_window(a):
    d = a.astimezone(ET).date()
    k = (4 - d.weekday()) % 7
    lo = datetime(d.year, d.month, d.day, 18, tzinfo=ET) + timedelta(days=k)
    if lo <= a:
        lo += timedelta(days=7)
    return lo, lo + timedelta(hours=2)


def day0(a):
    d = a.astimezone(ET).date()
    return datetime(d.year, d.month, d.day, tzinfo=ET)


T2 = []
T2.append(dict(
    tid="p1_clock24", provider="Ridgeway Survey Unit", route="rsu_website", recipient="public", channel="website",
    anchor_desc="00:00 America/New_York on the scheduled publication date", route_desc="the public Ridgeway Survey Unit website",
    variants={
        "c1400": ("Survey results are published on the website at 14:00 ET on the scheduled date. They never appear earlier, and they are always online by 14:10 ET. "
                  "A printed bulletin is mailed to libraries the following week.",
                  lambda a: iv(a + timedelta(hours=14), a + timedelta(hours=14, minutes=10), "p1_clock24__c1400"), None),
        "c0700": ("Survey results are published on the website at 07:00 ET on the scheduled date. They never appear earlier, and they are always online by 07:10 ET. "
                  "A printed bulletin is mailed to libraries the following week.",
                  lambda a: iv(a + timedelta(hours=7), a + timedelta(hours=7, minutes=10), "p1_clock24__c0700"), None),
        "c1400p": ("Results go on our website at 2 p.m. Eastern on the publication date, not a minute before, and are up within ten minutes of that. "
                   "Libraries get a printed copy by post a week later.",
                   lambda a: iv(a + timedelta(hours=14), a + timedelta(hours=14, minutes=10), "p1_clock24__c1400p"), None),
    },
    records=[datetime(2026, 1, 21, tzinfo=ET), datetime(2026, 7, 8, tzinfo=ET)],
    record_fields=lambda a: {"publication_date": a.date().isoformat()},
    queries=[("at0600", lambda a: a + timedelta(hours=6), "research_backtest"), ("at0800", lambda a: a + timedelta(hours=8), "research_backtest"),
             ("at1500", lambda a: a + timedelta(hours=15), "research_backtest")],
    pairs=[("c1400", "c0700", "perturb"), ("c1400", "c1400p", "paraphrase")],
))
T2.append(dict(
    tid="p2_delay", provider="Cobalt Market Data", route="cmd_delayed_feed", recipient="subscriber", channel="feed",
    anchor_desc="the time the trade was executed on the exchange", route_desc="Cobalt Market Data's delayed trade feed for subscribers",
    variants={
        "x20": ("The delayed feed shows each trade exactly 20 minutes after it is executed. The real-time feed, sold separately to professional users, has no delay.",
                lambda a: iv(a + timedelta(minutes=20) - timedelta(microseconds=1), a + timedelta(minutes=20), "p2_delay__x20"), None),
        "x5": ("The delayed feed shows each trade exactly 5 minutes after it is executed. The real-time feed, sold separately to professional users, has no delay.",
               lambda a: iv(a + timedelta(minutes=5) - timedelta(microseconds=1), a + timedelta(minutes=5), "p2_delay__x5"), None),
        "t20": ("The delayed feed typically shows trades about 20 minutes after execution; the delay varies and is not guaranteed. The real-time feed, sold separately to professional users, has no delay.",
                lambda a: typ(a, "p2_delay__t20"), None),
        "x20p": ("Subscribers to the delayed product see every trade twenty minutes to the second after execution. Professional users can buy a separate live feed without any delay.",
                 lambda a: iv(a + timedelta(minutes=20) - timedelta(microseconds=1), a + timedelta(minutes=20), "p2_delay__x20p"), None),
    },
    records=[datetime(2026, 3, 4, 11, 12, 5, tzinfo=ET), datetime(2026, 9, 22, 15, 48, 40, tzinfo=ET)],
    record_fields=lambda a: {"execution_time": a.isoformat()},
    queries=[("p3m", lambda a: a + timedelta(minutes=3), "research_backtest"), ("p10m", lambda a: a + timedelta(minutes=10), "research_backtest"),
             ("p25m", lambda a: a + timedelta(minutes=25), "research_backtest")],
    pairs=[("x20", "x5", "perturb"), ("x20", "t20", "perturb"), ("x20", "x20p", "paraphrase")],
))
T2.append(dict(
    tid="p3_journalists", provider="Millbrook Statistical Agency", route="msa_media_embargo", recipient="authorised_prerelease", channel="other",
    anchor_desc="the official publication time", route_desc="Millbrook Statistical Agency embargoed copies for accredited journalists",
    variants={
        "wd17_pub": ("Accredited journalists receive embargoed copies at exactly 17:00 ET on the working day before publication. Official publication is at 09:00 ET. "
                     "Journalists may not publish or broadcast the figures before the official publication time.",
                     lambda a: iv(prev_wd_at(a, 17) - timedelta(microseconds=1), prev_wd_at(a, 17), "p3_journalists__wd17_pub"),
                     lambda a: [("embargo_until_public_release", ["publication"], a)]),
        "d06_pub": ("Accredited journalists receive embargoed copies at exactly 06:00 ET on the day of publication. Official publication is at 09:00 ET. "
                    "Journalists may not publish or broadcast the figures before the official publication time.",
                    lambda a: iv(day0(a) + timedelta(hours=6) - timedelta(microseconds=1), day0(a) + timedelta(hours=6), "p3_journalists__d06_pub"),
                    lambda a: [("embargo_until_public_release", ["publication"], a)]),
        "wd17_trade": ("Accredited journalists receive embargoed copies at exactly 17:00 ET on the working day before publication. Official publication is at 09:00 ET. "
                       "Journalists may not publish or broadcast the figures, or trade on them, before the official publication time.",
                       lambda a: iv(prev_wd_at(a, 17) - timedelta(microseconds=1), prev_wd_at(a, 17), "p3_journalists__wd17_trade"),
                       lambda a: [("embargo_until_public_release", ["publication", "trading_decision"], a)]),
        "wd17_pubp": ("Embargoed copies go out to accredited media at 5 p.m. Eastern sharp on the last business day before release; the release itself is at 9 a.m. "
                      "Until 9 a.m. on release day, no figure may appear in print, online or on air.",
                      lambda a: iv(prev_wd_at(a, 17) - timedelta(microseconds=1), prev_wd_at(a, 17), "p3_journalists__wd17_pubp"),
                      lambda a: [("embargo_until_public_release", ["publication"], a)]),
    },
    records=[datetime(2026, 6, 1, 9, 0, tzinfo=ET), datetime(2026, 10, 14, 9, 0, tzinfo=ET)],  # a Monday and a Wednesday
    record_fields=lambda a: {"official_publication_time": a.isoformat()},
    queries=[("pw18_internal", lambda a: prev_wd_at(a, 18), "internal_review"), ("pw18_trade", lambda a: prev_wd_at(a, 18), "trading_decision"),
             ("d07_internal", lambda a: day0(a) + timedelta(hours=7), "internal_review"), ("d07_publish", lambda a: day0(a) + timedelta(hours=7), "publication")],
    pairs=[("wd17_pub", "d06_pub", "perturb"), ("wd17_pub", "wd17_trade", "perturb"), ("wd17_pub", "wd17_pubp", "paraphrase")],
))
T2.append(dict(
    tid="p4_weekly", provider="Westfield Land Registry", route="wlr_search", recipient="public", channel="website",
    anchor_desc="the time the record was registered", route_desc="the public Westfield Land Registry online search",
    variants={
        "batch": ("New registrations are added to the online search in a weekly batch, run every Friday between 18:00 and 20:00 ET. "
                  "A registration appears in the first batch that starts after it was registered. Certified paper copies can be ordered at any time.",
                  lambda a: iv(*next_friday_window(a), "p4_weekly__batch"), None),
        "g2h": ("New registrations appear in the online search within 2 hours of being registered; this is guaranteed. Certified paper copies can be ordered at any time.",
                lambda a: iv(a, a + timedelta(hours=2), "p4_weekly__g2h"), None),
        "batchp": ("The online search is refreshed once a week: each Friday evening a batch job, starting no earlier than 6 p.m. and finished by 8 p.m. Eastern, loads every registration made before it began. "
                   "Paper copies with certification are available on request.",
                   lambda a: iv(*next_friday_window(a), "p4_weekly__batchp"), None),
    },
    records=[datetime(2026, 4, 15, 10, 20, tzinfo=ET), datetime(2026, 11, 3, 13, 5, tzinfo=ET)],  # a Wednesday and a Tuesday
    record_fields=lambda a: {"registration_time": a.isoformat()},
    queries=[("p1h", lambda a: a + timedelta(hours=1), "research_backtest"), ("p3h", lambda a: a + timedelta(hours=3), "research_backtest"),
             ("sat0900", lambda a: next_friday_window(a)[0] + timedelta(hours=15), "research_backtest")],
    pairs=[("batch", "g2h", "perturb"), ("batch", "batchp", "paraphrase")],
))
T2.append(dict(
    tid="p5_noon", provider="Harrowgate Statistics Board", route="hsb_portal", recipient="public", channel="website",
    anchor_desc="00:00 America/New_York on the publication date", route_desc="the public Harrowgate Statistics Board data portal",
    variants={
        "day": ("Tables are published on the portal on the date listed in the release calendar. Publication usually happens around midday, but no time of day is guaranteed.",
                lambda a: iv(a, a + timedelta(days=1), "p5_noon__day"), None),
        "g1200": ("Tables are published on the portal on the date listed in the release calendar, between 12:00 and 12:30 ET; never before 12:00.",
                  lambda a: iv(a + timedelta(hours=12), a + timedelta(hours=12, minutes=30), "p5_noon__g1200"), None),
        "g1200p": ("On each calendar date, our tables go live on the portal no earlier than noon Eastern and no later than half past twelve.",
                   lambda a: iv(a + timedelta(hours=12), a + timedelta(hours=12, minutes=30), "p5_noon__g1200p"), None),
    },
    records=[datetime(2026, 5, 19, tzinfo=ET), datetime(2026, 12, 8, tzinfo=ET)],
    record_fields=lambda a: {"publication_date": a.date().isoformat()},
    queries=[("at1100", lambda a: a + timedelta(hours=11), "research_backtest"), ("at1300", lambda a: a + timedelta(hours=13), "research_backtest"),
             ("next0100", lambda a: a + timedelta(days=1, hours=1), "research_backtest")],
    pairs=[("day", "g1200", "perturb"), ("g1200", "g1200p", "paraphrase")],
))

if __name__ == "__main__":
    BP.main(T2, OUT)
