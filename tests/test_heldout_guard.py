from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_no_system_code_reads_heldout_docs():
    # ingestion/ writes snapshots (it must know the folder); everything that compiles, resolves or evaluates must not.
    for p in (ROOT / "src").rglob("*.py"):
        if "ingestion" in p.parts:
            continue
        assert "heldout" not in p.read_text(encoding="utf-8"), p


def test_no_system_code_reads_transfer_docs():
    # D-026: the transfer documentation is never used to write or tune rules, prompts or converters.
    banned = ("transfer_documents", "fr_public_inspection", "usda_report_faq", "dbt_release_practice", "ons_release_practice")
    for p in (ROOT / "src").rglob("*.py"):
        if "ingestion" in p.parts:
            continue
        text = p.read_text(encoding="utf-8")
        assert not any(b in text for b in banned), p
