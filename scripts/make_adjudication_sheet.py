"""List every disagreement between the released labels and the second annotator as an adjudication sheet.

python scripts/make_adjudication_sheet.py   -> benchmarks/adjudication/sheet.csv
Reads only; never changes a label. Keeps adjudicated_label / reason already filled in for a row.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks" / "adjudication" / "sheet.csv"
FIELDS = ["source", "id", "split", "regime", "question", "record", "query", "documents",
          "label_original", "label_second", "second_annotator", "adjudicator", "adjudicated_label", "reason"]


def rows(p):
    return list(csv.DictReader(open(ROOT / p, encoding="utf-8")))


def build():
    out = []
    key = {r["id"]: r for r in rows("benchmarks/second_annotator/key.csv")}
    for r in rows("benchmarks/second_annotator/sheet.csv"):
        k = key.get(r["id"])
        for reg in ("strict", "practical", "doc"):
            g, a = (k or {}).get(f"gold_{reg}", ""), r.get(f"label_{reg}", "")
            if g and a and g != a:
                out.append(dict(source="sample", id=r["id"], split=r["split"], regime=reg, question=r["question"],
                                record=r["record"], query=r["query"], documents=r["documents"],
                                label_original=g, label_second=a, second_annotator=r["annotator"]))
    key = {(r["pair"], r["item_id"]): r for r in rows("benchmarks/pair_adjudication/key.csv")}
    for r in rows("benchmarks/pair_adjudication/sheet.csv"):
        k = key.get((r["pair"], r["item_id"]))
        for reg in ("strict", "practical"):
            g, a = (k or {}).get(reg, ""), r.get(f"annotator_{reg}", "")
            if g and a and g != a:
                q = {f: r[f] for f in ("route", "recipient", "purpose", "cutoff")}
                out.append(dict(source="pairs", id=r["pair"] + r["member"], split="transfer", regime=reg,
                                question=r["question"], record=r["item_id"], query=str(q).replace("'", '"'),
                                documents=r["documents"], label_original=g, label_second=a,
                                second_annotator=r.get("annotator", "")))
    return out


def main():
    old = {(r["source"], r["id"], r["regime"]): r for r in csv.DictReader(open(OUT, encoding="utf-8"))} if OUT.exists() else {}
    out = build()
    for r in out:
        o = old.get((r["source"], r["id"], r["regime"]), {})
        r["adjudicator"], r["adjudicated_label"], r["reason"] = o.get("adjudicator", ""), o.get("adjudicated_label", ""), o.get("reason", "")
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out)
    by = {}
    for r in out:
        by[(r["source"], r["regime"])] = by.get((r["source"], r["regime"]), 0) + 1
    print(f"wrote {OUT}: {len(out)} rows {by}")


if __name__ == "__main__":
    main()
