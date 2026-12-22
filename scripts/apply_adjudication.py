"""Apply human adjudications to the committed split files (D-109).

Reads benchmarks/adjudication/*.csv (rows with a non-empty adjudicated_label) and sets
labels[regime] on the matching case in benchmarks/{split}/cases.jsonl, appending the
original label, adjudicator and reason source to label_status. The labels come only from
the human adjudication sheets; this script writes nothing else. Idempotent.

Usage: apply_adjudication.py [--root PATH] [--write]
"""
import argparse
import csv
import json
from pathlib import Path


def load_rows(root):
    rows = []
    for f in sorted((root / "benchmarks/adjudication").glob("*.csv")):
        rows += [r | {"_sheet": f.name} for r in csv.DictReader(f.open(encoding="utf-8")) if r.get("adjudicated_label")]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    rows = load_rows(root)
    splits = sorted({r["split"] for r in rows})
    cases = {s: [json.loads(l) for l in (root / f"benchmarks/{s}/cases.jsonl").read_text(encoding="utf-8").splitlines()] for s in splits}
    changed, unmatched = [], []
    for r in rows:
        items = cases[r["split"]]
        hit = [i for i in items if i["id"] == r["id"]] or [i for i in items if i["question"] == r["question"]]
        if len(hit) != 1:
            unmatched.append((r["_sheet"], r["source"], r["id"], len(hit)))
            continue
        it, reg, new = hit[0], r["regime"], r["adjudicated_label"]
        if it["labels"][reg] != new:
            note = f"ADJUDICATED {reg}: {it['labels'][reg]} -> {new} by {r['adjudicator']} (D-109, {r['_sheet']})"
            changed.append((r["split"], it["id"], reg, it["labels"][reg], new))
            it["labels"][reg] = new
            it["label_status"] = (it.get("label_status", "") + " | " + note).strip(" |")
    for c in changed:
        print("changed", *c)
    for u in unmatched:
        print("UNMATCHED", *u)
    if unmatched:
        raise SystemExit(f"{len(unmatched)} adjudication rows did not match exactly one case")
    print(f"{len(rows)} adjudicated rows, {len(changed)} label changes")
    if a.write:
        for s, items in cases.items():
            (root / f"benchmarks/{s}/cases.jsonl").write_text("".join(json.dumps(i, ensure_ascii=False) + "\n" for i in items), encoding="utf-8")
        print("written")
    else:
        print("dry run; add --write")


if __name__ == "__main__":
    main()
