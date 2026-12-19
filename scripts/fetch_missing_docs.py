"""Re-fetch documentation snapshots that the anonymous supplement does not redistribute (FRED/ALFRED, Alpha Vantage)
and check each against the SHA-256 recorded in its manifest. A page edited since 2026-12-18 fails the check; the
benchmark labels refer to the recorded version.

    python scripts/fetch_missing_docs.py            # fetch only snapshots that are missing locally
"""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOT_REDISTRIBUTED = {"data/raw_documents": ("alfred_", "fred_"), "data/heldout_documents": ("alphavantage_",)}
UA = "RoutePIT-benchmark-fetch/1.0"


def main() -> int:
    bad = 0
    for folder, prefixes in NOT_REDISTRIBUTED.items():
        for line in (ROOT / folder / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if not row.get("path") or not row["doc_id"].startswith(prefixes):
                continue
            dest = ROOT / row["path"]
            if dest.exists():
                continue
            req = urllib.request.Request(row["url"], headers={"User-Agent": UA})
            body = urllib.request.urlopen(req, timeout=60).read()
            ok = hashlib.sha256(body).hexdigest() == row["sha256"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
            print(f"{row['doc_id']}: {'ok' if ok else 'HASH MISMATCH (page changed since snapshot)'}")
            bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
