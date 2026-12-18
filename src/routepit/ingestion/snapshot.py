"""Immutable documentation snapshots: fetch a URL, store bytes under data/raw_documents/<doc_id>/<sha256>.<ext>,
and append a manifest row (doc_id, url, retrieved_at UTC, sha256, status). Never overwrites."""
from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw_documents"
MANIFEST = RAW / "manifest.jsonl"
# Generic client name, no personal contact (see AGENTS.md). SEC may require a contact; failures are logged, not retried.
UA = "RoutePIT-academic-research/0.1 (documentation snapshot; low volume)"


def fetch(url: str) -> tuple[int, bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        return e.code, b"", ""
    except Exception as e:  # network errors are recorded, not raised
        return -1, str(e).encode(), ""


def snapshot(doc_id: str, url: str, raw: Path = RAW) -> dict:
    status, body, ctype = fetch(url)
    row = {"doc_id": doc_id, "url": url, "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "status": status}
    if status == 200 and body:
        sha = hashlib.sha256(body).hexdigest()
        ext = "pdf" if "pdf" in ctype else "html"
        out = raw / doc_id / f"{sha}.{ext}"
        out.parent.mkdir(parents=True, exist_ok=True)
        if not out.exists():
            out.write_bytes(body)
        row |= {"sha256": sha, "path": out.relative_to(ROOT).as_posix(), "bytes": len(body)}
    with (raw / "manifest.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default=str(ROOT / "data" / "doc_sources.yaml"))
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--out", default=str(RAW), help="snapshot root (held-out docs use data/heldout_documents)")
    a = ap.parse_args()
    for d in yaml.safe_load(open(a.sources, encoding="utf-8")):
        if a.only and d["doc_id"] not in a.only:
            continue
        out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
        r = snapshot(d["doc_id"], d["url"], out)
        print(r["status"], d["doc_id"], r.get("sha256", "")[:12])
        time.sleep(1.0)  # polite


if __name__ == "__main__":
    main()
