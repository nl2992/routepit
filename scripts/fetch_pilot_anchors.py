"""Fetch real anchor records for the E0 pilot (public endpoints only, low volume, generic UA).
SEC submissions JSON (acceptanceDateTime is UTC; index headers give the same instant in ET) and ALFRED vintage CSVs.
Raw responses are stored content-addressed under data/observed_events/ with a manifest row each."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "observed_events"
MAN = OUT / "manifest.jsonl"
UA = "RoutePIT-academic-research/0.1 (documentation snapshot; low volume)"

CIKS = {"AAPL": 320193, "MSFT": 789019, "TSLA": 1318605, "NVDA": 1045810, "JPM": 19617}
ALFRED = {  # series -> vintage dates bracketing known releases (first-release and revision checks)
    "PAYEMS": ["2026-09-04", "2026-09-06", "2026-10-02", "2026-10-04", "2026-11-06", "2026-11-08", "2026-12-05"],
    "GDPC1": ["2026-07-29", "2026-07-31", "2026-08-27", "2026-08-29", "2026-09-24", "2026-09-26"],
    "UNRATE": ["2026-11-06", "2026-11-08", "2026-12-05"],
}


def fetch(kind: str, key: str, url: str, ext: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
    sha = hashlib.sha256(body).hexdigest()
    p = OUT / kind / f"{key}__{sha[:16]}.{ext}"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_bytes(body)
    row = {"kind": kind, "key": key, "url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "sha256": sha, "path": p.relative_to(ROOT).as_posix()}
    with MAN.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    time.sleep(0.5)
    return row


def main() -> None:
    for tic, cik in CIKS.items():
        print(fetch("sec_submissions", tic, f"https://data.sec.gov/submissions/CIK{cik:010d}.json", "json")["path"])
    for sid, dates in ALFRED.items():
        for d in dates:
            print(fetch("alfred", f"{sid}_{d}", f"https://alfred.stlouisfed.org/graph/alfredgraph.csv?id={sid}&vintage_date={d}", "csv")["path"])


if __name__ == "__main__":
    main()
