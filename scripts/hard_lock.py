"""Lock RoutePIT-Hard (C1a/C2): refuses unless validation passes and every case has adjudicated labels; writes
benchmarks/routepit_hard/LOCK.json with SHA-256 of the split files and every snapshotted document. Then commit and tag
routepit-hard-locked (by hand)."""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hard_validate  # noqa: E402


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    d = ROOT / "benchmarks/routepit_hard"
    man = ROOT / "data/hard_documents/manifest.jsonl"
    rep, cases = hard_validate.validate(d, man)
    if rep["errors"] or not cases or rep["labelled"] != rep["n"]:
        sys.exit(f"not lockable: {len(rep['errors'])} errors, {rep['labelled']}/{rep['n']} labelled")
    files = {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in sorted(d.glob("*.jsonl"))}
    docs = [json.loads(l) for l in man.read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in docs:
        if sha(ROOT / r["path"]) != r["sha256"]:
            sys.exit(f"snapshot changed: {r['path']}")
        files[r["path"]] = r["sha256"]
    (d / "LOCK.json").write_text(json.dumps({"locked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                             "coverage": rep["coverage"], "files": files}, indent=1), encoding="utf-8")
    print("locked", len(files), "files")


if __name__ == "__main__":
    main()
