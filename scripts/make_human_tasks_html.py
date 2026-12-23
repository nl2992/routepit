"""Build human_tasks/human_tasks.html: one offline form for the human annotation tasks.

Blind: embeds only the blank sheets and the documentation text, never key.csv or gold labels.
With --grid it writes human_tasks/grid_check.html: only the labels tab, for benchmarks/grid_check/sheet.csv and benchmarks/transfer_rest/sheet.csv.
With --adjudication it writes human_tasks/adjudication.html instead: only the adjudication tab, which shows
both labels for each disagreement in benchmarks/adjudication/sheet.csv.
The form autosaves in the browser and exports one JSON file; scripts/import_human_tasks.py writes it back.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from routepit.v2.evidence import DocStore, normalise  # noqa: E402

OUT = ROOT / "human_tasks" / "human_tasks.html"
OUT_ADJ = ROOT / "human_tasks" / "adjudication.html"
OUT_GRID = ROOT / "human_tasks" / "grid_check.html"


def rows(p):
    return list(csv.DictReader(open(ROOT / p, encoding="utf-8")))


def doc_text(split, did, stores):
    if split in ("perturb", "perturb2", "modality"):
        f = ROOT / "benchmarks" / split / "docs" / f"{did}.txt"
        return f.read_text(encoding="utf-8") if f.exists() else None
    for s in stores:
        d = s.get(did)
        if d is not None:
            return d.text
    return None


def main():
    stores = [DocStore(ROOT / f"data/{n}/manifest.jsonl", ROOT) for n in ("raw_documents", "transfer_documents", "heldout_documents")]
    adj_mode, grid_mode = "--adjudication" in sys.argv, "--grid" in sys.argv
    if grid_mode:
        second, pairs, adj = rows("benchmarks/grid_check/sheet.csv") + rows("benchmarks/transfer_rest/sheet.csv"), [], []
    elif adj_mode:
        second, pairs, adj = [], [], [r for r in rows("benchmarks/adjudication/sheet.csv") if not r.get("adjudicated_label")]
    else:
        second, pairs, adj = rows("benchmarks/second_annotator/sheet.csv"), rows("benchmarks/pair_adjudication/sheet.csv"), []
    out = OUT_GRID if grid_mode else OUT_ADJ if adj_mode else OUT
    docs, missing = {}, []
    for r in second + pairs + adj:
        split = r.get("split", "transfer")
        for did in r["documents"].replace(";", " ").split():
            key = f"{split}/{did}" if split in ("perturb", "perturb2", "modality") else did
            if key in docs:
                continue
            t = doc_text(split, did, stores)
            if t is None:
                missing.append(key)
            else:
                docs[key] = normalise(t)
    assumptions = {s: json.loads((ROOT / f"benchmarks/{s}/assumptions.json").read_text(encoding="utf-8")) for s in ("pilot", "transfer", "heldout")}
    data = {"second": second, "pairs": pairs, "adj": adj, "docs": docs, "assumptions": assumptions, "grid": grid_mode}
    html = (ROOT / "scripts" / "human_tasks_template.html").read_text(encoding="utf-8")
    html = html.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size // 1024} KB); {len(second)} + {len(pairs)} + {len(adj)} rows, {len(docs)} docs; missing: {missing}")


if __name__ == "__main__":
    main()
