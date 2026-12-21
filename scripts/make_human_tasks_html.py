"""Build human_tasks/human_tasks.html: one offline form for every human-only ROADMAP_V4 item.

Blind: embeds only the blank sheets and the documentation text, never key.csv or gold labels.
The form autosaves in the browser and exports one JSON file; scripts/import_human_tasks.py writes it back.
The agent supplies the form; it never drafts a label, a Hard case or an RP2 item.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from routepit.v2.evidence import DocStore, normalise  # noqa: E402

OUT = ROOT / "human_tasks" / "human_tasks.html"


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
    second = rows("benchmarks/second_annotator/sheet.csv")
    pairs = rows("benchmarks/pair_adjudication/sheet.csv")
    docs, missing = {}, []
    for r in second + pairs:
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
    data = {"second": second, "pairs": pairs, "docs": docs, "assumptions": assumptions}
    html = (ROOT / "scripts" / "human_tasks_template.html").read_text(encoding="utf-8")
    html = html.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB); {len(second)} + {len(pairs)} rows, {len(docs)} docs; missing: {missing}")


if __name__ == "__main__":
    main()
