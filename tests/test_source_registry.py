import json
from pathlib import Path

import yaml

ROOT = Path(__file__).parents[1]


def test_registry_docs_are_snapshotted():
    reg = yaml.safe_load((ROOT / "data" / "source_registry.yaml").read_text(encoding="utf-8"))
    have = {json.loads(l)["doc_id"] for l in (ROOT / "data/raw_documents/manifest.jsonl").read_text().splitlines()
            if "sha256" in json.loads(l)}
    used = {d for fam in reg["families"].values() for item in fam["routes"] + fam["policies"] for d in item["docs"]}
    missing = used - have - {"usgs_provisional_statement"}  # 403 to our client; read via browser (D-006)
    assert not missing, missing
