"""Copy answers exported from human_tasks/human_tasks.html into the sheets. Never edits a value; only copies.

python scripts/import_human_tasks.py <export.json> [--write]
Without --write it prints what it would change. Writes:
  benchmarks/second_annotator/sheet.csv      label_* / annotator / comment
  benchmarks/grid_check/sheet.csv            label_* / annotator / comment (from grid_check.html)
  benchmarks/pair_adjudication/sheet.csv     annotator columns (sheet_<initials>.csv if a second annotator file is imported)
  benchmarks/rp2_purpose/sheet.csv           appended items (one row per item and annotator)
  benchmarks/routepit_hard/authoring_<initials>.jsonl   raw authored cases (snapshot + validate come after)
  docs/human_decisions.json                  decisions, if any
  benchmarks/adjudication/sheet.csv          adjudicator / adjudicated_label / reason (from adjudication.html)
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rw(path, rows, fields, write):
    if write:
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)


def main():
    src, write = Path(sys.argv[1]), "--write" in sys.argv
    o = json.loads(src.read_text(encoding="utf-8"))
    assert o.get("format") == "routepit_human_tasks_v1", "not a RoutePIT tasks export"
    ini = (o.get("annotator") or "").strip()
    assert ini, "export has no annotator initials"

    # 1. second annotator, and the dense-grid check sheet (human_tasks/grid_check.html; same columns)
    for name in ("second_annotator", "grid_check", "transfer_rest"):
        p = ROOT / f"benchmarks/{name}/sheet.csv"
        if not p.exists():
            continue
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        n = 0
        for r in rows:
            a = o["second"].get(r["id"]) or {}
            vals = {k: a.get(k, "") for k in ("label_strict", "label_practical", "label_doc", "comment")}
            if any(vals.values()):
                if r["annotator"] and r["annotator"] != ini:
                    raise SystemExit(f"{r['id']} already labelled by {r['annotator']}; refusing to overwrite")
                r.update(vals, annotator=ini)
                n += 1
        rw(p, rows, list(rows[0].keys()), write and n > 0)
        print(f"{name}: {n} rows")

    # 2. pairs
    p = ROOT / "benchmarks/pair_adjudication/sheet.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    fields = list(rows[0].keys())
    if "annotator" not in fields:
        fields.insert(fields.index("annotator_strict"), "annotator")
    if any(r.get("annotator") and r["annotator"] != ini for r in rows):
        p = p.with_name(f"sheet_{ini}.csv")  # a second independent annotator gets their own file
    ea, ep = "evidence_access (explicit/assumption/interpretation)", "evidence_permission (explicit/assumption/interpretation)"
    n = 0
    for r in rows:
        a = o["pairs"].get(r["pair"] + r["member"]) or {}
        if any(a.values()):
            r.update(annotator=ini, annotator_strict=a.get("annotator_strict", ""), annotator_practical=a.get("annotator_practical", ""),
                     access=a.get("access", ""), permission=a.get("permission", ""), validity=a.get("validity", ""),
                     quoted_passage=a.get("quoted_passage", ""), notes=a.get("notes", ""))
            r[ea], r[ep] = a.get("evidence_access", ""), a.get("evidence_permission", "")
            n += 1
        else:
            r.setdefault("annotator", "")
    rw(p, rows, fields, write and n > 0)
    print(f"pair_adjudication -> {p.name}: {n} rows")

    # 3. RP2 items
    if o.get("rp2"):
        p = ROOT / "benchmarks/rp2_purpose/sheet.csv"
        fields = next(csv.reader(open(ROOT / "benchmarks/rp2_purpose/sheet_template.csv", encoding="utf-8")))
        old = list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []
        new = [{k: (it.get(k, "") if k != "annotator" else ini) for k in fields} for it in o["rp2"]]
        keep = [r for r in old if r["annotator"] != ini]  # re-import replaces this annotator's rows
        rw(p, keep + new, fields, write)
        print(f"rp2_purpose: {len(new)} items from {ini}")

    # 4. Hard authoring
    if o.get("hard"):
        p = ROOT / f"benchmarks/routepit_hard/authoring_{ini}.jsonl"
        if write:
            p.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in o["hard"]), encoding="utf-8")
        print(f"routepit_hard: {len(o['hard'])} authored cases -> {p.name}")

    # 5. adjudication
    if o.get("adj"):
        p = ROOT / "benchmarks/adjudication/sheet.csv"
        rows = list(csv.DictReader(open(p, encoding="utf-8")))
        n = 0
        for r in rows:
            a = o["adj"].get(f"{r['source']}|{r['id']}|{r['regime']}") or {}
            if a.get("adjudicated_label") or a.get("reason"):
                if r.get("adjudicator") and r["adjudicator"] != ini:
                    raise SystemExit(f"{r['id']} ({r['regime']}) already adjudicated by {r['adjudicator']}; refusing to overwrite")
                r.update(adjudicator=ini, adjudicated_label=a.get("adjudicated_label", ""), reason=a.get("reason", ""))
                n += 1
        rw(p, rows, list(rows[0].keys()), write and n > 0)
        print(f"adjudication: {n} rows")

    # 6. decisions
    if o.get("decisions"):
        p = ROOT / "docs/human_decisions.json"
        allv = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        allv[ini] = {"exported_at": o["exported_at"], **o["decisions"]}
        if write:
            p.write_text(json.dumps(allv, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"decisions: {o['decisions']}")
    print("written" if write else "dry run; add --write")


if __name__ == "__main__":
    main()
