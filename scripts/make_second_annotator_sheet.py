"""Blind 20% sample for the second annotator (D-005, D-023). Stratified by split and family, seed 0.
Writes benchmarks/second_annotator/sheet.csv (no gold labels) and key.csv (gold, kept apart for scoring).
Scoring: scripts/score_agreement.py computes raw agreement and Cohen's kappa per regime."""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/second_annotator"
SPLITS = {"pilot": ("strict", "practical"), "heldout": ("strict", "practical"), "perturb": ("doc",), "perturb2": ("doc",), "transfer": ("strict", "practical")}


def main():
    rng = random.Random(0)
    rows, key = [], []
    for split, regs in SPLITS.items():
        items = [json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines()]
        by = defaultdict(list)
        for i in items:
            by[i["family"]].append(i)
        for fam, group in sorted(by.items()):
            k = max(1, round(0.2 * len(group)))
            for i in rng.sample(group, k):
                docs = i.get("doc_id") or ";".join(d["doc_id"] for d in i.get("evidence_docs", []))
                rows.append({"split": split, "id": i["id"], "question": i["question"], "record": json.dumps(i["record"], ensure_ascii=False),
                             "query": json.dumps(i["query"]), "documents": docs, "regimes": "/".join(regs),
                             **{f"label_{r}": "" for r in ("strict", "practical", "doc")}, "annotator": "", "comment": ""})
                key.append({"split": split, "id": i["id"], **{f"gold_{r}": i["labels"].get(r, "") for r in ("strict", "practical", "doc")}})
    OUT.mkdir(parents=True, exist_ok=True)
    rng.shuffle(rows)
    for name, data in (("sheet.csv", rows), ("key.csv", key)):
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    (OUT / "README.md").write_text(
        "# Second-annotator check (blind)\n\nFill `label_<regime>` in `sheet.csv` for the regimes listed in `regimes` "
        "(AVAILABLE / UNAVAILABLE / UNRESOLVED) and your initials in `annotator`. Do not open `key.csv` or the cases files.\n"
        "Rules: `docs/pilot_protocol.md` (strict / practical, assumptions in each split's `assumptions.json`); for perturb sets "
        "use only the text in `benchmarks/<split>/docs/<documents>.txt`; for the transfer split use the snapshots in `data/transfer_documents/`.\nThen run `python scripts/score_agreement.py`.\n", encoding="utf-8")
    print(len(rows), "items sampled")


if __name__ == "__main__":
    main()
