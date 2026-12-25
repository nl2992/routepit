"""Build the anonymous supplementary archive for review: paper/supplement_anon.zip.

Includes code, schemas, tests, benchmarks, documentation snapshots that may be redistributed, experiment runners and
every committed prediction/result file. Excludes project-management files (decision log, ledger, tracker, review
traces, agent rules), the LLM cache, and snapshots whose terms do not allow redistribution (their manifests stay, so
scripts/fetch_missing_docs.py can fetch them). Fails if any shipped text file contains an identifying string.
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "supplement_anon.zip"
INCLUDE = ["LICENSE", "README.md", "Makefile", "pyproject.toml", "uv.lock", "schemas", "src", "tests", "scripts", "benchmarks",
           "data", "experiments", "docs/problem_definition.md", "docs/temporal_ontology.md", "docs/pilot_protocol.md",
           "docs/source_registry.md", "paper/RESPONSIBLE_NLP_CHECKLIST.md"]
SKIP_DIRS = {"__pycache__", "llm_cache", ".venv"}
SKIP_FILES = {"scripts/make_supplement.py",
              # crash tracebacks with local paths; not cited by the paper
              "experiments/v2/log_r7_transfer_direct_qwen3-8b.txt", "experiments/v2/log_b26.txt"}
NOT_REDISTRIBUTED = (re.compile(r"^data/raw_documents/(alfred_|fred_)"), re.compile(r"^data/heldout_documents/alphavantage_"),
                     re.compile(r"^data/observed_events/alfred/"))
TEXT = {".py", ".md", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".txt", ".csv", ".tex", ".lock", ""}
# Identifying strings: the GitHub owner, the local user folder, mail domains. Override via ROUTEPIT_ANON_PATTERNS.
PATTERNS = [p for p in __import__("os").environ.get("ROUTEPIT_ANON_PATTERNS", r"nl2992|Users[\\/]+nigel|nigel|@gmail\.com").split("|") if p]
BAD = re.compile("|".join(PATTERNS), re.IGNORECASE)


def files():
    for entry in INCLUDE:
        p = ROOT / entry
        for f in ([p] if p.is_file() else sorted(p.rglob("*"))):
            rel = f.relative_to(ROOT).as_posix()
            if not f.is_file() or SKIP_DIRS & set(f.relative_to(ROOT).parts) or rel in SKIP_FILES:
                continue
            if any(r.match(rel) for r in NOT_REDISTRIBUTED) and not rel.endswith("manifest.jsonl"):
                continue
            yield f, rel


def main() -> int:
    hits, n, size = [], 0, 0
    for f, rel in files():
        if f.suffix.lower() in TEXT or f.suffix.lower() in {".html", ".htm"}:
            for k, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if BAD.search(line):
                    hits.append(f"{rel}:{k}: {line.strip()[:120]}")
    if hits:
        print("Identifying strings found; nothing written:\n" + "\n".join(hits[:40]))
        return 1
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f, rel in files():
            z.write(f, "routepit/" + rel)
            n, size = n + 1, size + f.stat().st_size
    print(f"wrote {OUT.relative_to(ROOT)}: {n} files, {size / 1e6:.1f} MB uncompressed, {OUT.stat().st_size / 1e6:.1f} MB zipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
