"""Blind sheet for R4 W7: the 43 transfer items that no second annotator has labelled yet (neither in
benchmarks/second_annotator nor in benchmarks/pair_adjudication). Labels empty; a person fills them in
human_tasks/grid_check.html. Output: benchmarks/transfer_rest/sheet.csv (same columns as the second-annotator sheet)."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/transfer"))
_a, sys.argv = sys.argv, [sys.argv[0]]
import run_transfer as RT  # noqa: E402
sys.argv = _a

FIELDS = ["split", "id", "question", "record", "query", "documents", "regimes", "label_strict", "label_practical", "label_doc", "annotator", "comment"]
done = {r["id"] for r in csv.DictReader(open(ROOT / "benchmarks/second_annotator/sheet.csv", encoding="utf-8")) if r["split"] == "transfer" and r["annotator"]}
done |= {r["item_id"] for r in csv.DictReader(open(ROOT / "benchmarks/pair_adjudication/sheet.csv", encoding="utf-8")) if r["annotator"]}
rows = []
for line in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines():
    i = json.loads(line)
    if i["id"] in done:
        continue
    rows.append({"split": "transfer", "id": i["id"], "question": i["question"], "record": json.dumps(i["record"]), "query": json.dumps(i["query"]),
                 "documents": " ".join(RT.ROUTES[i["query"]["route"]][1]), "regimes": "strict/practical",
                 "label_strict": "", "label_practical": "", "label_doc": "", "annotator": "", "comment": ""})
out = ROOT / "benchmarks/transfer_rest/sheet.csv"
out.parent.mkdir(exist_ok=True)
if out.exists():
    raise SystemExit(f"{out} exists; refusing to overwrite")
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
print(f"wrote {out}: {len(rows)} rows")
