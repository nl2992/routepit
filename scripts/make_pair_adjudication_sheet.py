"""ROADMAP_V3 02a/03: blind adjudication sheet for the 26 transfer route/purpose pairs (52 questions).
sheet.csv has no labels; key.csv holds the current labels, factorised labels and the A3c purpose-silent flag.
Annotators fill the label columns and classify the evidence behind each predicate as explicit (stated in the
documentation), assumption (a named practical assumption) or interpretation (a reading the text does not state).
No label is changed by this script."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/pair_adjudication"
items = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()}
fact = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "benchmarks/factorised/transfer.jsonl").read_text(encoding="utf-8").splitlines()}
base = {i["base_id"]: i for i in items.values() if i["variant_dim"] is None}
pairs = [(base[i["base_id"]]["id"], i["id"], "route" if i["variant_dim"].startswith("route") else "purpose") for i in items.values()
         if (i["variant_dim"] or "").startswith(("route:", "purpose:")) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]
assert len(pairs) == 26, len(pairs)
OUT.mkdir(parents=True, exist_ok=True)
blank = ["annotator_strict", "annotator_practical", "access", "permission", "validity",
         "evidence_access (explicit/assumption/interpretation)", "evidence_permission (explicit/assumption/interpretation)", "quoted_passage", "notes"]
with open(OUT / "sheet.csv", "w", newline="", encoding="utf-8") as fs, open(OUT / "key.csv", "w", newline="", encoding="utf-8") as fk:
    ws, wk = csv.writer(fs), csv.writer(fk)
    ws.writerow(["pair", "pair_kind", "member", "item_id", "question", "route", "recipient", "purpose", "cutoff", "documents"] + blank)
    wk.writerow(["pair", "item_id", "strict", "practical", "f_access", "f_permission", "f_modality", "purpose_silent_flag", "author_cited_access", "author_cited_policy"])
    for n, (a, b, kind) in enumerate(pairs, 1):
        for mem, iid in (("a", a), ("b", b)):
            i, f = items[iid], fact[iid]["strict"]
            q = i["query"]
            ws.writerow([n, kind, mem, iid, i["question"], q["route"], q["recipient"], q["purpose"], q["cutoff"],
                         " ".join(d["doc_id"] for d in i.get("evidence_docs", []))] + [""] * len(blank))
            wk.writerow([n, iid, i["labels"]["strict"], i["labels"]["practical"], f["access"], f["permission"], f["modality"],
                         f.get("permission_rests_on_unnamed_scope"), " | ".join(f["evidence"]["access"]), " | ".join(f["evidence"]["policy"])])
print("wrote", OUT, len(pairs), "pairs")
