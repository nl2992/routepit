"""Write human_tasks/hard_adjudicate.html: only the cases where the two annotators' strict or practical answers
differ. Run after importing both annotator exports. Usage: python scripts/make_hard_adjudicate_html.py"""
import argparse
from pathlib import Path

import hard_forms as hf
import make_hard_annotate_html as ann


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(hf.HARD))
    ap.add_argument("--docs-dir", default=str(hf.DOCS))
    ap.add_argument("--out-dir", default=str(hf.FORMS))
    a = ap.parse_args(argv)
    out_dir = Path(a.out_dir)
    cases, documents, snaps = ann.load(Path(a.dir), Path(a.docs_dir))
    items, incomplete = [], []
    for c in cases:
        d = hf.disagrees(c)
        if d is None:
            incomplete.append(c["id"])
        elif d:
            x = ann.item(c, documents, snaps, out_dir)
            x["others"] = [{k: n.get(k, "") for k in ("annotator", "strict", "practical", "evidence_kind", "evidence_quote")}
                           for n in c["annotations"]]
            items.append(x)
    ann.page(items, out_dir / "hard_adjudicate.html",
             line="For each item, choose the final answers, paste the line they rest on, then press Export JSON.",
             who_html='<label>Your initials <input type="text" id="who" size="6"></label>', role="adjudicator", who="",
             fmt="routepit_hard_adjudicate_v1", key="routepit_hard_adjudicate", prefix="Final: ")
    if incomplete:
        print(f"{len(incomplete)} cases lack two complete annotations and are not on the form:", ", ".join(incomplete))


if __name__ == "__main__":
    main()
