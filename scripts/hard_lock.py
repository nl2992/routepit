"""Lock RoutePIT-Hard (C1a/C2; amended ROADMAP_V4 P0.4b/e, D-072): refuses unless validation passes, every case has two
independent annotations and an adjudicated label, and the split meets the protocol targets. A split below target can
be locked only with --waiver D-xxx naming a decision-log entry that states the shortfall; LOCK.json records the waiver
and the shortfalls. Writes benchmarks/routepit_hard/LOCK.json with SHA-256 of the split files and every snapshotted
document. Then commit and tag routepit-hard-locked (by hand)."""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hard_validate  # noqa: E402


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check(rep, cases, waiver, log_text):
    if rep["errors"] or not cases:
        return f"not lockable: {len(rep['errors'])} errors, {len(cases)} cases"
    if rep["labelled"] != rep["n"]:
        return f"not lockable: {rep['labelled']}/{rep['n']} cases with two independent annotations and an adjudicated label"
    if rep["ineligible"]:
        if not waiver:
            return "not lockable: below protocol targets: " + "; ".join(rep["ineligible"]) + " (use --waiver D-xxx)"
        if not re.fullmatch(r"D-\d{3}", waiver) or f"## {waiver} " not in log_text:
            return f"waiver {waiver} not found in docs/decision_log.md"
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--waiver", default=None)
    a = ap.parse_args(argv)
    d = ROOT / "benchmarks/routepit_hard"
    man = ROOT / "data/hard_documents/manifest.jsonl"
    rep, cases = hard_validate.validate(d, man)
    err = check(rep, cases, a.waiver, (ROOT / "docs/decision_log.md").read_text(encoding="utf-8"))
    if err:
        sys.exit(err)
    files = {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in sorted(d.glob("*.jsonl"))}
    docs = [json.loads(l) for l in man.read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in docs:
        if sha(ROOT / r["path"]) != r["sha256"]:
            sys.exit(f"snapshot changed: {r['path']}")
        files[r["path"]] = r["sha256"]
    (d / "LOCK.json").write_text(json.dumps({"locked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                             "coverage": rep["coverage"], "waiver": a.waiver, "shortfalls": rep["ineligible"],
                                             "files": files}, indent=1), encoding="utf-8")
    print("locked", len(files), "files")


if __name__ == "__main__":
    main()
