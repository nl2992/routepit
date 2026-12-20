"""Snapshot one provider document for RoutePIT-Hard (C1a). Saves the raw bytes under
data/hard_documents/<doc_id>/<sha256>.<ext> and appends a manifest row. Does not parse or print the text.
Usage: python scripts/hard_snapshot.py --doc-id example_release_policy --url https://...  (or --file local.pdf)"""
import argparse
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data/hard_documents"
UA = "routepit-research-snapshot/1.0"  # generic client name; no personal contact details


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc-id", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--url")
    g.add_argument("--file")
    a = ap.parse_args(argv)
    if a.url:
        req = urllib.request.Request(a.url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            data, status, ctype = r.read(), r.status, r.headers.get("Content-Type", "")
        src = a.url
    else:
        data, status, ctype, src = Path(a.file).read_bytes(), 200, "", Path(a.file).name
    ext = ".pdf" if "pdf" in ctype or src.lower().endswith(".pdf") else ".txt" if src.lower().endswith(".txt") else ".html"
    sha = hashlib.sha256(data).hexdigest()
    out = BASE / a.doc_id / f"{sha}{ext}"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    row = {"doc_id": a.doc_id, "url": src, "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": status,
           "sha256": sha, "path": str(out.relative_to(ROOT)).replace("\\", "/"), "bytes": len(data)}
    with (BASE / "manifest.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    print(a.doc_id, sha[:12], len(data), "bytes")


if __name__ == "__main__":
    main()
