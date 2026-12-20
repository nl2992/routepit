"""Validate RoutePIT-Hard files (C1a; amended ROADMAP_V4 P0.4, D-072, before any case exists): schema, unique ids,
document references, minimal pairs, annotation completeness, and eligibility against the current protocol targets.
Reads metadata only, never document text. --sheet writes a blank annotation sheet for C2.

Amendments (D-072):
  P0.4b  a case counts as labelled only with >= 2 annotations by distinct annotators and an adjudicated label that the
         `labels` field copies; lock refuses otherwise.
  P0.4c  a pair is valid only if the two cases differ in the declared dimension and in nothing else (allowed extra
         differences: id, variant_dim, question wording, labels, annotations, adjudication, factorised,
         practical assumption text/spec, and the fields that belong to the dimension).
  P0.4e  targets follow docs/ROUTEPIT_HARD_PROTOCOL.md; shortfalls are eligibility failures, not warnings. hard_lock.py
         refuses an ineligible split unless given a waiver naming a decision-log entry, which LOCK.json records.
Usage: python scripts/hard_validate.py [--dir benchmarks/routepit_hard] [--sheet out.csv]"""
import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQ = ("id", "base_id", "provider", "domain", "origin", "variant_dim", "phenomena", "question", "record", "query", "route_desc",
       "route_recipients", "anchor_desc", "tz", "doc_ids")
QREQ = ("route", "recipient", "purpose", "cutoff")
LABELS = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}
ORIGINS = {"natural", "constructed"}
# docs/ROUTEPIT_HARD_PROTOCOL.md (ROADMAP_V4 P0.3a): lower ends of the collection targets
TARGETS = {"providers": 8, "domains": 3, "document_groups": 30, "base_scenarios": 100, "questions": 400, "pairs": 100,
           "templates": 12, "strict_available": 60}
# fields each pair dimension may change (besides ALWAYS)
DIM_FIELDS = {"route": {"query.route", "route_desc", "route_recipients", "doc_ids"},
              "purpose": {"query.purpose"}, "recipient": {"query.recipient"}, "cutoff": {"query.cutoff"},
              "doc": {"doc_ids"}, "version": {"query.version", "doc_ids", "record"}}
ALWAYS = {"id", "variant_dim", "question", "labels", "annotations", "adjudication", "factorised", "practical_assumption",
          "practical_assumption_spec", "phenomena"}


def _flat(c):
    out = {k: json.dumps(v, sort_keys=True) for k, v in c.items() if k != "query"}
    out.update({f"query.{k}": json.dumps(v, sort_keys=True) for k, v in (c.get("query") or {}).items()})
    return out


def pair_errors(a, b, kind):
    dim = (kind or "").split(":")[0]
    if dim not in DIM_FIELDS:
        return [f"pair {a.get('id')}/{b.get('id')}: unknown kind {kind}"]
    fa, fb = _flat(a), _flat(b)
    diff = {k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)}
    extra = diff - DIM_FIELDS[dim] - ALWAYS
    errs = [f"pair {a['id']}/{b['id']} ({dim}): also differs in {sorted(extra)}"] if extra else []
    if not (diff & DIM_FIELDS[dim]):
        errs.append(f"pair {a['id']}/{b['id']} ({dim}): declared dimension does not change")
    return errs


def annotation_errors(c):
    """P0.4b: >= 2 independent annotations, an adjudicated label, labels == adjudication."""
    errs, ann, adj = [], c.get("annotations") or [], c.get("adjudication") or {}
    who = {x.get("annotator") for x in ann if x.get("annotator")}
    if len(who) < 2:
        errs.append(f"{c['id']}: {len(who)} independent annotator(s), need 2")
    for x in ann:
        if any(x.get(k) not in LABELS for k in ("strict", "practical")):
            errs.append(f"{c['id']}: annotation by {x.get('annotator')} lacks strict/practical label")
    if any(adj.get(k) not in LABELS for k in ("strict", "practical")) or not adj.get("adjudicator"):
        errs.append(f"{c['id']}: no adjudicated label")
    elif any((c.get("labels") or {}).get(k) != adj.get(k) for k in ("strict", "practical")):
        errs.append(f"{c['id']}: labels differ from adjudication")
    return errs


def validate(d: Path, manifest: Path):
    errs, warn, ann_errs = [], [], []
    rd = lambda p: [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []
    cases, pairs = rd(d / "cases.jsonl"), rd(d / "pairs.jsonl")
    docs = {r["doc_id"] for r in rd(manifest)}
    ids = Counter(c.get("id") for c in cases)
    byid = {c.get("id"): c for c in cases}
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
        for fld, val in (("cutoff", c["query"].get("cutoff")), ("record.anchor", (c["record"] or {}).get("anchor"))):
            try:
                if datetime.fromisoformat(val).tzinfo is None:
                    errs.append(f"{c['id']}: {fld} has no UTC offset")
            except (ValueError, TypeError):
                errs.append(f"{c['id']}: bad {fld}")
        if c["origin"] not in ORIGINS:
            errs.append(f"{c['id']}: origin must be natural or constructed")
        if c["origin"] == "constructed" and not c.get("template_id"):
            errs.append(f"{c['id']}: constructed case without template_id")
        if not isinstance(c["route_recipients"], list) or not c["route_recipients"]:
            errs.append(f"{c['id']}: route_recipients must be a non-empty list")
        spec = c.get("practical_assumption_spec")
        if spec is not None and (not isinstance(spec, dict) or set(spec) - {"name", "lower_minutes", "upper_minutes", "route_tolerance_minutes"}):
            errs.append(f"{c['id']}: bad practical_assumption_spec")
        if (c["variant_dim"] is None) != (c["id"] == c["base_id"]):
            errs.append(f"{c['id']}: base/variant id mismatch")
        errs += [f"{c['id']}: unknown doc_id {x}" for x in c["doc_ids"] if x not in docs]
        lab = c.get("labels") or {}
        if lab:
            bad = [k for k in ("strict", "practical") if lab.get(k) not in LABELS]
            errs += [f"{c['id']}: bad label {k}" for k in bad]
        a = annotation_errors(c)
        ann_errs += a
        labelled += not a
    for p in pairs:
        a, b = byid.get(p.get("a")), byid.get(p.get("b"))
        if a is None or b is None:
            errs.append(f"pair refers to unknown id {p.get('a') if a is None else p.get('b')}")
            continue
        errs += pair_errors(a, b, p.get("kind") or (b.get("variant_dim") or ""))
    cov = {"providers": len({c.get("provider") for c in cases}), "domains": len({c.get("domain") for c in cases}),
           "document_groups": len({tuple(sorted(c.get("doc_ids", []))) for c in cases}),
           "base_scenarios": len({c.get("base_id") for c in cases}), "questions": len(cases), "pairs": len(pairs),
           "templates": len({c.get("template_id") for c in cases if c.get("origin") == "constructed"}),
           "strict_available": sum((c.get("labels") or {}).get("strict") == "AVAILABLE" for c in cases),
           "natural": sum(c.get("origin") == "natural" for c in cases), "constructed": sum(c.get("origin") == "constructed" for c in cases)}
    inelig = [f"{k}: {cov[k]} below target {v}" for k, v in TARGETS.items() if cov[k] < v]
    phen = Counter(x for c in cases for x in c.get("phenomena", []))
    return {"errors": errs, "annotation_errors": ann_errs, "ineligible": inelig, "warnings": warn, "coverage": cov,
            "phenomena": dict(phen), "labelled": labelled, "n": len(cases)}, cases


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
            w.writerow(["id", "question", "route", "recipient", "purpose", "cutoff", "doc_ids", "annotator", "strict", "practical", "assumption",
                        "access", "permission", "validity", "evidence_kind", "evidence_quote", "notes"])
            for c in cases:
                q = c["query"]
                w.writerow([c["id"], c["question"], q["route"], q["recipient"], q["purpose"], q["cutoff"], " ".join(c["doc_ids"])] + [""] * 10)
    return 1 if rep["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
