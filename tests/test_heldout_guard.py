from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_no_system_code_reads_heldout_docs():
    # ingestion/ writes snapshots (it must know the folder); everything that compiles, resolves or evaluates must not.
    for p in (ROOT / "src").rglob("*.py"):
        if "ingestion" in p.parts:
            continue
        assert "heldout" not in p.read_text(encoding="utf-8"), p
