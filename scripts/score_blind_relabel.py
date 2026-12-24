"""Agreement of a blind_relabel.html export with the current and the pre-adjudication labels, per group.

python scripts/score_blind_relabel.py <export.json>
Prints counts only. Writes nothing.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEFORE = "bff184b^"  # parent of the commit that applied the adjudications


def labels(text):
    return {i["id"]: i["labels"] for i in map(json.loads, text.splitlines())}


def main():
    o = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    assert o.get("format") == "routepit_blind_v1", "not a blind relabel export"
    assert (o.get("annotator") or "").strip(), "export has no annotator initials"
    key = list(csv.DictReader(open(ROOT / "benchmarks/blind_relabel/key.csv", encoding="utf-8")))
    assert {k["build"] for k in key} == {o.get("build")}, "export and key.csv come from different builds of the form"
    now, before = {}, {}
    for s in {k["split"] for k in key}:
        path = f"benchmarks/{s}/cases.jsonl"
        now[s] = labels((ROOT / path).read_text(encoding="utf-8"))
        before[s] = labels(subprocess.check_output(["git", "show", f"{BEFORE}:{path}"], cwd=ROOT).decode("utf-8"))
    print(f"annotator {o['annotator'].strip()}")
    print("group  cells  answered  agrees_current  agrees_pre_adjudication")
    for g in ("a", "b", "c", "d", "all"):
        rows = [k for k in key if g in (k["group"], "all")]
        done = [(k, o["answers"].get(k["index"], {}).get("answer")) for k in rows]
        done = [(k, a) for k, a in done if a]
        hits = [sum(a == src[k["split"]][k["id"]][k["regime"]] for k, a in done) for src in (now, before)]
        print(f"{g:5}  {len(rows):5}  {len(done):8}  " + "  ".join(f"{h:>{w}}" for h, w in zip((f"{n}/{len(done)}" for n in hits), (14, 23))))


if __name__ == "__main__":
    main()
