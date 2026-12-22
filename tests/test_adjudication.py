import csv
import json
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_split_files_carry_every_human_adjudication():
    """A rebuilt split file would silently drop the human adjudications (D-109); run scripts/apply_adjudication.py."""
    final = {}
    for f in sorted((ROOT / "benchmarks/adjudication").glob("*.csv")):
        for r in csv.DictReader(f.open(encoding="utf-8")):
            if r.get("adjudicated_label"):
                final[(r["split"], r["id"], r["question"], r["regime"])] = r["adjudicated_label"]
    cases = {}
    for split in {k[0] for k in final}:
        for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines():
            i = json.loads(l)
            cases[(split, i["id"])] = cases[(split, i["question"])] = i
    for (split, cid, question, reg), label in final.items():
        i = cases.get((split, cid)) or cases[(split, question)]
        assert i["labels"][reg] == label, (split, cid, reg, i["labels"][reg], label)
