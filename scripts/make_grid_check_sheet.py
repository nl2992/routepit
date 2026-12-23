"""Blind sheet for the dense-grid check (paper section 7.4): the USDA lockup internal-review question for the three
WASDE records one and two days after the labelled time, where the v2 contracts answer AVAILABLE and the reference
contract does not. No label is written here; a person fills label_strict / label_practical in the human form.
Output: benchmarks/grid_check/sheet.csv (same columns as benchmarks/second_annotator/sheet.csv)."""
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/transfer"))
_a, sys.argv = sys.argv, [sys.argv[0]]
import run_transfer as RT  # noqa: E402
sys.argv = _a

FIELDS = ["split", "id", "question", "record", "query", "documents", "regimes", "label_strict", "label_practical", "label_doc", "annotator", "comment"]
items = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()}
rows = []
for bid in ("usda_01", "usda_02", "usda_03"):
    i = items[bid]
    t0 = datetime.fromisoformat(i["query"]["cutoff"])
    old = t0.strftime("%Y-%m-%d %H:%M")
    assert old in i["question"], (bid, old)
    for h in (24, 48):
        t = t0 + timedelta(hours=h)
        q = dict(i["query"], cutoff=t.isoformat())
        rows.append({"split": "transfer", "id": f"{bid}__grid:+{h}h", "question": i["question"].replace(old, t.strftime("%Y-%m-%d %H:%M")),
                     "record": json.dumps(i["record"]), "query": json.dumps(q), "documents": " ".join(RT.ROUTES[i["query"]["route"]][1]),
                     "regimes": "strict/practical", "label_strict": "", "label_practical": "", "label_doc": "", "annotator": "", "comment": ""})
out = ROOT / "benchmarks/grid_check/sheet.csv"
out.parent.mkdir(exist_ok=True)
if out.exists():
    raise SystemExit(f"{out} exists; refusing to overwrite")
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
print(f"wrote {out}: {len(rows)} rows")
for r in rows:
    print(r["id"], "|", r["question"])
