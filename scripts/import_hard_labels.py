"""Import annotator and adjudication exports into cases.jsonl (and gold_differs in pairs.jsonl).
Copies only what a person entered: a missing answer stays empty and is reported. Where the two annotators agree on
both answers the labels are copied and the adjudicator is recorded as "agreed"; evidence kind and quote are copied
only if both gave the same one. All files are checked before anything is written.
--replace lets an annotator's later export replace their earlier one (adjudication of changed cases is dropped).
Usage: python scripts/import_hard_labels.py export.json [more.json ...] [--replace] [--dir ...]"""
import argparse
import json
import sys
from pathlib import Path

import hard_forms as hf

ANSWER = ("strict", "practical", "evidence_kind", "evidence_quote")


def _answer(raw: dict, where: str, errs: list) -> dict:
    a = {k: str(raw.get(k) or "").strip() for k in ANSWER}
    errs.extend(f"{where}: bad {k} {a[k]!r}" for k in ("strict", "practical") if a[k] and a[k] not in hf.LABELS)
    if a["evidence_kind"] and a["evidence_kind"] not in hf.KINDS:
        errs.append(f"{where}: bad evidence_kind {a['evidence_kind']!r}")
    return a


def _settle(c: dict) -> None:
    """Fill or clear the 'agreed' adjudication; a person's adjudication is left alone."""
    if (c.get("adjudication") or {}).get("adjudicator") not in (None, "agreed"):
        return
    c["adjudication"], c["labels"] = {}, {}
    if hf.disagrees(c) is False:
        x, y = c["annotations"]
        same = {k: x[k] if x.get(k) == y.get(k) else "" for k in ("evidence_kind", "evidence_quote")}
        c["adjudication"] = {"adjudicator": "agreed", "strict": x["strict"], "practical": x["practical"], **same}
        c["labels"] = {"strict": x["strict"], "practical": x["practical"]}


def apply(cases: list, exports: list, replace: bool = False) -> list:
    """Change cases in place; return the list of errors (if any, the caller writes nothing)."""
    errs: list[str] = []
    byid = {c["id"]: c for c in cases}
    order = {"routepit_hard_annotate_v1": 0, "routepit_hard_adjudicate_v1": 1}
    errs += ["not an annotation or adjudication export" for e in exports if e.get("format") not in order]
    seen = set()
    for e in sorted((e for e in exports if e.get("format") in order), key=lambda e: order[e["format"]]):
        adj = order[e["format"]] == 1
        role = "adjudicator" if adj else "annotator"
        who = str(e.get(role) or "").strip().upper()
        if not who or who == "AGREED":
            errs.append(f"export without usable {role} initials")
            continue
        answers = e.get("answers") or {}
        if not adj:
            have = any(x["annotator"] == who for c in cases for x in c.get("annotations") or [])
            if who in seen or (have and not replace):
                errs.append(f"annotator {who} already imported (--replace to replace their answers)")
                continue
            seen.add(who)
        for cid, raw in answers.items():
            c = byid.get(cid)
            if c is None:
                errs.append(f"{who}: unknown id {cid}")
                continue
            if raw.get("check") != hf.shown_hash(c):
                errs.append(f"{who}: {cid} changed after the form was made")
                continue
            a = _answer(raw, f"{who} {cid}", errs)
            if not any(a.values()):
                continue
            if adj:
                if hf.disagrees(c) is not True:
                    errs.append(f"{who}: {cid} is not a disagreement between two complete annotations")
                    continue
                c["adjudication"] = {"adjudicator": who, **a}
                c["labels"] = {k: a[k] for k in ("strict", "practical")} if a["strict"] and a["practical"] else {}
                continue
            old = [x for x in c.get("annotations") or [] if x["annotator"] == who]
            others = [x for x in c.get("annotations") or [] if x["annotator"] != who]
            if len(others) >= 2:
                errs.append(f"{who}: {cid} already has two other annotators")
                continue
            new = {"annotator": who, **a}
            if old and old[0] != new:
                c["adjudication"], c["labels"] = {}, {}
            # keep the first annotator first when replacing
            c["annotations"] = [new if x["annotator"] == who else x for x in c["annotations"]] if old else others + [new]
            _settle(c)
    return errs


def report(cases: list) -> list:
    out = []
    for c in cases:
        ann, adj = c.get("annotations") or [], c.get("adjudication") or {}
        if len(ann) < 2:
            out.append(f"{c['id']}: {len(ann)} of 2 annotations")
        for x in ann:
            miss = [k for k in ANSWER if not x.get(k)]
            if miss:
                out.append(f"{c['id']}: {x['annotator']} left {', '.join(miss)} empty")
        if hf.disagrees(c) and not adj:
            out.append(f"{c['id']}: disagreement awaiting adjudication")
        elif adj:
            if adj["adjudicator"] in {x["annotator"] for x in ann}:
                out.append(f"{c['id']}: adjudicator {adj['adjudicator']} is also one of its annotators")
            miss = [k for k in ANSWER if not adj.get(k)]
            if miss:
                out.append(f"{c['id']}: final ({adj['adjudicator']}) has no {', '.join(miss)}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("exports", nargs="+")
    ap.add_argument("--dir", default=str(hf.HARD))
    ap.add_argument("--replace", action="store_true")
    a = ap.parse_args(argv)
    d = Path(a.dir)
    if (d / "LOCK.json").exists():
        sys.exit("the split is locked; nothing written")
    cases = hf.read_jsonl(d / "cases.jsonl")
    errs = apply(cases, [json.loads(Path(p).read_text(encoding="utf-8-sig")) for p in a.exports], a.replace)
    if errs:
        sys.exit("nothing written:\n  " + "\n  ".join(errs))
    pairs = hf.read_jsonl(d / "pairs.jsonl")
    lab = {c["id"]: (c.get("labels") or {}).get("strict") for c in cases}
    for p in pairs:  # gold_differs follows the strict labels; unknown until both are labelled
        x, y = lab.get(p["a"]), lab.get(p["b"])
        p["gold_differs"] = x != y if x and y else None
    hf.write_jsonl(d / "cases.jsonl", cases)
    hf.write_jsonl(d / "pairs.jsonl", pairs)
    open_ = report(cases)
    print(f"{sum(bool(c.get('labels')) for c in cases)}/{len(cases)} cases have final labels")
    for line in open_:
        print("  open:", line)


if __name__ == "__main__":
    main()
