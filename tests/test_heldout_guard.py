from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_no_system_code_reads_heldout_docs():
    for p in (ROOT / "src").rglob("*.py"):
        assert "heldout" not in p.read_text(encoding="utf-8"), p
