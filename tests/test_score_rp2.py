import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import score_rp2 as S  # noqa: E402


def test_kleene():
    assert S.kleene("YES", "YES", "NOT_REQUIRED") == "AVAILABLE"
    assert S.kleene("YES", "NO", "UNKNOWN") == "UNAVAILABLE"
    assert S.kleene("UNKNOWN", "YES", "YES") == "UNRESOLVED"


def test_decomposition():
    gold = [{"id": "a", "category": "explicit_publication_ban", "access": "YES", "permission": "NO", "validity": "NOT_REQUIRED"},
            {"id": "b", "category": "explicit_publication_ban", "access": "NO", "permission": "YES", "validity": "NOT_REQUIRED"},
            {"id": "c", "category": "recipient_exception", "access": "YES", "permission": "YES", "validity": "NOT_REQUIRED"}]
    preds = {"a": {"access": "YES", "permission": "YES", "validity": "NOT_REQUIRED", "final": "AVAILABLE"},
             "b": {"access": "UNKNOWN", "permission": "UNKNOWN", "validity": "NOT_REQUIRED", "final": "UNRESOLVED"},
             "c": {"access": "YES", "permission": "YES", "validity": "NOT_REQUIRED", "final": "AVAILABLE"}}
    r = S.score(gold, preds)["overall"]
    assert r["final_correct"] == 1 and r["permission_only"] == 1 and r["multiple"] == 1 and r["permission_correct"] == 1 and r["access_correct"] == 2


def test_check_requires_two_annotators(tmp_path):
    f = tmp_path / "s.csv"
    f.write_text((Path(__file__).parents[1] / "benchmarks/rp2_purpose/sheet_template.csv").read_text(encoding="utf-8")
                 + "x1,explicit_publication_ban,p1,P,q,r,public,publication,2027-01-01T09:00:00+00:00,d,A,YES,NO,NOT_REQUIRED,explicit,quote,no,\n",
                 encoding="utf-8")
    errs, rows = S.check(f)
    assert rows[0]["final"] == "UNAVAILABLE" and any("need 2" in e for e in errs)
