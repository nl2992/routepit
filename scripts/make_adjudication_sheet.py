"""List every disagreement between the released labels and the second annotator as an adjudication sheet.

python scripts/make_adjudication_sheet.py   -> benchmarks/adjudication/sheet.csv
Reads only; never changes a label. Keeps adjudicated_label / reason already filled in for a row.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks" / "adjudication" / "sheet.csv"
FIELDS = ["source", "id", "split", "regime", "question", "record", "query", "documents",
          "label_original", "label_second", "second_annotator", "adjudicator", "adjudicated_label", "reason", "note"]


# D-109: unsampled items that fall under the same documented rules as the adjudicated ones
# (ONS pre-release removed; strict cutoff before a scheduled release; ALFRED vintage dated after the cutoff).
# Listed for a human label only; the current label is shown and nothing is changed here.
CONSISTENCY = {
    "transfer": {"ons_01__pre:prev1600:internal": ("strict", "practical")},
    "pilot": {**{i: ("strict",) for i in ("bls_es_2026_08__cutoff:website:rel-45m:research_backtest",
                                          "bls_es_2026_08__cutoff:website:rel-10m:research_backtest",
                                          "bls_es_2026_09__cutoff:website:rel-45m:research_backtest",
                                          "bls_es_2026_10__cutoff:website:rel-45m:research_backtest")},
              **{i: ("strict", "practical") for i in ("alfred_gdpc1_2026_q2__cutoff:rel+1m",
                                                      "alfred_payems_2026_11__cutoff:rel_day_08:00",
                                                      "alfred_payems_2026_11__cutoff:rel+1m")}},
    "heldout": {i: ("strict",) for i in ("tic_01__cutoff:tic_data_files:rel-10m",
                                         *(f"tic_0{n}__cutoff:{r}:rel-10m" for n in (2, 3, 4)
                                           for r in ("tic_press_release", "tic_data_files")))},
}
# Second round (D-109): the same scheduled-release rule on BLS unemployment and Census website cutoffs.
CONSISTENCY2 = {
    "pilot": {i: ("strict",) for i in ("bls_ur_2026_10__cutoff:website:rel-45m:research_backtest",
                                       "bls_ur_2026_10__cutoff:website:rel-10m:research_backtest")},
    "heldout": {f"census_0{n}__cutoff:census_website:rel-10m": ("strict",) for n in (1, 2, 3, 4)},
}
# Re-check: two adjudicated items whose record, route, purpose and documents are identical apart from the dates.
RECHECK = {("transfer", "ons_01__pre:prev1600:internal", reg): "The same question for the release of 2026-12-16 "
           "(ons_02, cutoff 2026-12-15 16:00) was adjudicated UNRESOLVED; this one UNAVAILABLE. Only the dates differ."
           for reg in ("strict", "practical")}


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
    for split, want in CONSISTENCY.items():
        items = {i["id"]: i for i in map(json.loads, (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines())}
        for cid, regs in want.items():
            i = items[cid]
            docs = i.get("doc_id") or ";".join(d["doc_id"] for d in i.get("evidence_docs", []))
            for reg in regs:
                out.append(dict(source="consistency", id=cid, split=split, regime=reg, question=i["question"],
                                record=json.dumps(i["record"], ensure_ascii=False), query=json.dumps(i["query"]),
                                documents=docs, label_original=i["labels"][reg], label_second="", second_annotator=""))
    for split, want in CONSISTENCY2.items():
        items = {i["id"]: i for i in map(json.loads, (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines())}
        for cid, regs in want.items():
            i = items[cid]
            docs = i.get("doc_id") or ";".join(d["doc_id"] for d in i.get("evidence_docs", []))
            for reg in regs:
                out.append(dict(source="consistency2", id=cid, split=split, regime=reg, question=i["question"],
                                record=json.dumps(i["record"], ensure_ascii=False), query=json.dumps(i["query"]),
                                documents=docs, label_original=i["labels"][reg], label_second="", second_annotator=""))
    for (split, cid, reg), note in RECHECK.items():
        items = {i["id"]: i for i in map(json.loads, (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines())}
        i = items[cid]
        docs = i.get("doc_id") or ";".join(d["doc_id"] for d in i.get("evidence_docs", []))
        out.append(dict(source="recheck", id=cid, split=split, regime=reg, question=i["question"],
                        record=json.dumps(i["record"], ensure_ascii=False), query=json.dumps(i["query"]),
                        documents=docs, label_original=i["labels"][reg], label_second="", second_annotator="", note=note))
    return out


def main():
    old = {(r["source"], r["id"], r["regime"]): r for r in csv.DictReader(open(OUT, encoding="utf-8"))} if OUT.exists() else {}
    out = build()
    for r in out:
        o = old.get((r["source"], r["id"], r["regime"]), {})
        r["adjudicator"], r["adjudicated_label"], r["reason"] = o.get("adjudicator", ""), o.get("adjudicated_label", ""), o.get("reason", "")
        r.setdefault("note", "")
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
