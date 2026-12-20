"""RP2 scorer (ROADMAP_V4 P1.2a). Zero model calls; never writes labels.
  --check sheet.csv           validate a filled RP2 sheet, compute final = A AND P AND V (strong Kleene) per row
  --score gold.jsonl preds.json   score predictions {id: {"access","permission","validity","final"}} against gold
                              ({"id","category","access","permission","validity",...}); reports final accuracy,
                              per-predicate accuracy, and the error decomposition permission_only / access_only /
                              validity_only / multiple, overall and per category."""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict

VAL = {"YES", "NO", "UNKNOWN"}
CATS = {"explicit_publication_ban", "explicit_internal_restriction", "universal_restriction", "purpose_silent_restriction",
        "recipient_exception", "time_dependent_permission", "overlapping_permit_prohibit", "unsupported_nested_exception"}


def kleene(a, p, v):
    parts = [a, p] + ([] if v in (None, "", "NOT_REQUIRED") else [v])
    if "NO" in parts:
        return "UNAVAILABLE"
    return "AVAILABLE" if all(x == "YES" for x in parts) else "UNRESOLVED"


def check(path):
    errs, rows = [], list(csv.DictReader(open(path, encoding="utf-8")))
    for k, r in enumerate(rows, 2):
        if r.get("category") not in CATS:
            errs.append(f"line {k}: unknown category {r.get('category')}")
        for f in ("access", "permission"):
            if r.get(f) not in VAL:
                errs.append(f"line {k}: {f} must be YES/NO/UNKNOWN")
        if r.get("validity") not in VAL | {"NOT_REQUIRED"}:
            errs.append(f"line {k}: validity must be YES/NO/UNKNOWN/NOT_REQUIRED")
        if r.get("evidence_kind_permission") not in {"explicit", "inferred", "assumption"}:
            errs.append(f"line {k}: evidence_kind_permission must be explicit/inferred/assumption")
        if not r.get("annotator"):
            errs.append(f"line {k}: annotator missing")
        r["final"] = kleene(r.get("access"), r.get("permission"), r.get("validity"))
    per_item = defaultdict(set)
    for r in rows:
        per_item[r["item_id"]].add(r["annotator"])
    errs += [f"{i}: {len(a)} annotator(s), need 2" for i, a in per_item.items() if len(a) < 2]
    return errs, rows


def decompose(g, p):
    wrong = [k for k in ("access", "permission", "validity")
             if (p.get(k) or "NOT_REQUIRED") != (g.get(k) or "NOT_REQUIRED") and not ({p.get(k), g.get(k)} <= {"YES", "NOT_REQUIRED"})]
    return "none" if not wrong else f"{wrong[0]}_only" if len(wrong) == 1 else "multiple"


def score(gold, preds):
    tot, cat = Counter(), defaultdict(Counter)
    for g in gold:
        p = preds.get(g["id"], {})
        gf = g.get("final") or kleene(g["access"], g["permission"], g.get("validity"))
        ok = p.get("final") == gf
        cls = "correct" if ok else decompose(g, p) if p else "missing"
        if not ok and cls == "none":
            cls = "final_only"  # predicates agree but the final differs (should not happen with the v2 resolver)
        for c in (tot, cat[g.get("category", "all")]):
            c["n"] += 1; c["final_correct"] += ok; c[cls] += not ok
            c["access_correct"] += p.get("access") == g["access"]
            c["permission_correct"] += p.get("permission") == g["permission"]
    return {"overall": dict(tot), "by_category": {k: dict(v) for k, v in cat.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check")
    ap.add_argument("--score", nargs=2, metavar=("GOLD", "PREDS"))
    a = ap.parse_args(argv)
    if a.check:
        errs, rows = check(a.check)
        print(json.dumps({"errors": errs, "rows": len(rows), "finals": Counter(r["final"] for r in rows)}, indent=1))
        return 1 if errs else 0
    if a.score:
        gold = [json.loads(l) for l in open(a.score[0], encoding="utf-8") if l.strip()]
        print(json.dumps(score(gold, json.load(open(a.score[1], encoding="utf-8"))), indent=1))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
