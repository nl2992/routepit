import json
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_factorised_drafts_recombine_and_stay_draft():
    for split, regs in (("pilot", ("strict", "practical")), ("perturb", ("doc",)), ("perturb2", ("doc",))):
        rows = [json.loads(l) for l in (ROOT / f"benchmarks/factorised/{split}.jsonl").read_text(encoding="utf-8").splitlines()]
        assert rows
        for r in rows:
            assert r["label_status"].startswith("DRAFT")
            for reg in regs:
                f = r[reg]
                parts = [f["access"], f["permission"]]
                want = "UNAVAILABLE" if "NO" in parts else "AVAILABLE" if all(p == "YES" for p in parts) else "UNRESOLVED"
                assert f["final"] == want
