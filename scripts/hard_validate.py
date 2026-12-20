"""Validate RoutePIT-Hard files (C1a): schema, unique ids, pairs, document references, coverage against the protocol
targets. Reads metadata only, never document text. --sheet writes a blank annotation sheet for C2.
Usage: python scripts/hard_validate.py [--dir benchmarks/routepit_hard] [--sheet out.csv]"""
import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQ = ("id", "base_id", "provider", "domain", "variant_dim", "phenomena", "question", "record", "query", "route_desc", "anchor_desc", "tz", "doc_ids")
QREQ = ("route", "recipient", "purpose", "cutoff")
LABELS = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}
TARGETS = {"providers": 8, "domains": 3, "base_scenarios": 60, "questions": 300, "pairs": 100}


def validate(d: Path, manifest: Path):
    errs, warn = [], []
    cases = [json.loads(l) for l in (d / "cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()] if (d / "cases.jsonl").exists() else []
    pairs = [json.loads(l) for l in (d / "pairs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()] if (d / "pairs.jsonl").exists() else []
    docs = {json.loads(l)["doc_id"] for l in manifest.read_text(encoding="utf-8").splitlines() if l.strip()} if manifest.exists() else set()
    ids = Counter(c.get("id") for c in cases)
    errs += [f"duplicate id {k}" for k, n in ids.items() if n > 1]
    labelled = 0
    for c in cases:
        miss = [k for k in REQ if k not in c]
        if miss:
            errs.append(f"{c.get('id')}: missing {miss}")
            continue
        qm = [k for k in QREQ if k not in c["query"]]
        if qm:
            errs.append(f"{c['id']}: query missing {qm}")
        try:
            if datetime.fromisoformat(c["query"]["cutoff"]).tzinfo is None:
                errs.append(f"{c['id']}: cutoff has no UTC offset")
        except (ValueError, KeyError):
            errs.append(f"{c['id']}: bad cutoff")
        if (c["variant_dim"] is None) != (c["id"] == c["base_id"]):
            errs.append(f"{c['id']}: base/variant id mismatch")
        errs += [f"{c['id']}: unknown doc_id {x}" for x in c["doc_ids"] if x not in docs]
        lab = c.get("labels") or {}
        if lab:
            bad = [k for k in ("strict", "practical") if lab.get(k) not in LABELS]
            errs += [f"{c['id']}: bad label {k}" for k in bad]
            labelled += not bad
    for p in pairs:
        for k in ("a", "b"):
            if p.get(k) not in ids:
                errs.append(f"pair refers to unknown id {p.get(k)}")
    cov = {"providers": len({c.get("provider") for c in cases}), "domains": len({c.get("domain") for c in cases}),
           "base_scenarios": len({c.get("base_id") for c in cases}), "questions": len(cases), "pairs": len(pairs)}
    warn += [f"{k}: {cov[k]} below target {v} (report as is)" for k, v in TARGETS.items() if cov[k] < v]
    phen = Counter(x for c in cases for x in c.get("phenomena", []))
    return {"errors": errs, "warnings": warn, "coverage": cov, "phenomena": dict(phen), "labelled": labelled, "n": len(cases)}, cases


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(ROOT / "benchmarks/routepit_hard"))
    ap.add_argument("--manifest", default=str(ROOT / "data/hard_documents/manifest.jsonl"))
    ap.add_argument("--sheet", default=None)
    a = ap.parse_args(argv)
    rep, cases = validate(Path(a.dir), Path(a.manifest))
    print(json.dumps(rep, indent=1))
    if a.sheet:
        with open(a.sheet, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "question", "route", "recipient", "purpose", "cutoff", "doc_ids", "strict", "practical", "assumption", "access", "permission", "validity", "evidence_quote", "notes"])
            for c in cases:
                q = c["query"]
                w.writerow([c["id"], c["question"], q["route"], q["recipient"], q["purpose"], q["cutoff"], " ".join(c["doc_ids"]), "", "", "", "", "", "", "", ""])
    return 1 if rep["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
