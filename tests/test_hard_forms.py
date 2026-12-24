"""The RoutePIT-Hard forms and importers on a fictional example: case export -> import -> validate; two annotator
exports -> adjudication form with only the disagreements -> import -> lock refused below targets without a waiver."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import hard_forms as hf  # noqa: E402
import hard_lock  # noqa: E402
import hard_validate  # noqa: E402
import import_hard_collect as collect  # noqa: E402
import import_hard_labels as labels  # noqa: E402
import make_hard_adjudicate_html as make_adj  # noqa: E402
import make_hard_annotate_html as make_ann  # noqa: E402
import make_hard_collect_html as make_collect  # noqa: E402

Q1 = "Using the Example Office lock-up, could an analyst have used the March index for research at 09:10 on release day?"


def export():
    """What hard_collect.html exports for a fictional provider: one base question and one variant of each kind."""
    base = {"uid": "q1", "scenario": "s1", "route": "r1", "recipient": "authorised_prerelease", "purpose": "research_backtest",
            "cutoff": "2027-04-14T09:10", "cutoff_tz": "Europe/London", "question": Q1}

    def var(uid, dim, **new):
        return dict({"uid": uid, "variant_of": "q1", "variant_dim": dim, "question": f"{Q1} ({dim})"}, **new)

    route = {"provider": "p1", "route_desc": "the lock-up", "route_recipients": ["authorised_prerelease"], "doc_ids": ["d1"]}
    return {"format": "routepit_hard_collect_v1",
            "providers": [{"uid": "p1", "name": "Example Statistics Office (fictional)", "domain": "finance_statistics"}],
            "documents": [{"uid": "d1", "provider": "p1", "title": "Release policy", "url": "https://example.org/policy", "retrieved": "2027-01-05"},
                          {"uid": "d2", "provider": "p1", "title": "Release policy, changed", "url": "policy_v2.html"}],
            "scenarios": [{"uid": "s1", "provider": "p1", "record_id": "example index, March", "anchor": "2027-04-14T09:30",
                           "tz": "Europe/London", "anchor_desc": "scheduled release", "origin": "constructed",
                           "template_id": "example_template_A", "calendar": "uk_england"}],
            "routes": [dict(route, uid="r1", route="Lock-up"),
                       dict(route, uid="r2", route="Website", route_desc="the public website", route_recipients=["public"])],
            "questions": [base, var("q2", "purpose", purpose="publication"), var("q3", "route", route="r2"),
                          var("q4", "recipient", recipient="internal_process"),
                          var("q5", "cutoff", cutoff="2027-04-14T09:40", cutoff_tz="Europe/London"), var("q6", "doc", doc_ids=["d2"])]}


def imported(tmp_path):
    f = tmp_path / "export.json"
    f.write_text(json.dumps(export()), encoding="utf-8")
    d, dd = tmp_path / "split", tmp_path / "docs"
    collect.main([str(f), "--dir", str(d), "--docs-dir", str(dd)])
    return f, d, dd


def test_collect_form_is_empty_and_plain(tmp_path):
    make_collect.main(["--out", str(tmp_path / "c.html")])
    page = (tmp_path / "c.html").read_text(encoding="utf-8")
    assert not re.search(r"\b(models?|systems?|AI|arms?|compiler|contract|LLM|agents?)\b", page, re.I)
    assert "AVAILABLE" not in page and "strict" not in page.lower()  # no label fields


def test_collect_import_and_validate(tmp_path, capsys):
    f, d, dd = imported(tmp_path)
    cases, pairs = hf.read_jsonl(d / "cases.jsonl"), hf.read_jsonl(d / "pairs.jsonl")
    assert len(cases) == 6 and [p["kind"] for p in pairs] == ["purpose", "route", "recipient", "cutoff", "doc"]
    base = cases[0]
    assert base["record"]["anchor"] == "2027-04-14T09:30:00+01:00" and base["labels"] == {} and base["annotations"] == []
    assert cases[3]["query"]["recipient"] in {"internal_" + "system"}
    assert all(c["id"].startswith(base["id"]) for c in cases)
    urls = (dd / "urls.txt").read_bytes()
    assert urls == b'--doc-id example_statistics_office_fictional_release_policy --url "https://example.org/policy"\n'
    out = capsys.readouterr().out
    assert "--file" in out and "below target" in out and "error:" not in out
    man = tmp_path / "m.jsonl"
    man.write_text("\n".join(json.dumps({"doc_id": x["doc_id"]}) for x in hf.read_jsonl(dd / "documents.jsonl")), encoding="utf-8")
    rep, _ = hard_validate.validate(d, man)
    assert rep["errors"] == [] and rep["ineligible"]
    assert [c["id"] for c in collect.convert(export())[0]] == [c["id"] for c in cases]  # same entries, same ids
    before = (d / "cases.jsonl").read_bytes()
    with pytest.raises(SystemExit, match="--force"):
        collect.main([str(f), "--dir", str(d), "--docs-dir", str(dd)])
    assert (d / "cases.jsonl").read_bytes() == before
    collect.main([str(f), "--dir", str(d), "--docs-dir", str(dd), "--force"])


def test_collect_import_guesses_nothing():
    e = export()
    del e["scenarios"][0]["origin"]
    assert any("origin is missing" in x for x in collect.convert(e)[3])
    e = export()
    e["scenarios"][0]["anchor"] = "2027-03-28T01:30"  # skipped hour in London
    assert any("does not exist" in x for x in collect.convert(e)[3])
    e["scenarios"][0]["anchor"] = "2027-10-31T01:30"  # repeated hour
    assert any("happens twice" in x for x in collect.convert(e)[3])
    e["scenarios"][0]["anchor_repeat"] = "second"
    cases, _, _, errs = collect.convert(e)
    assert errs == [] and cases[0]["record"]["anchor"].endswith("+00:00")
    e = export()
    e["questions"][1]["purpose"] = "research_backtest"
    assert any("does not change" in x for x in collect.convert(e)[3])


def answers(cases, who, change=None, role="annotator"):
    a = {c["id"]: {"check": hf.shown_hash(c), "strict": "UNRESOLVED", "practical": "UNRESOLVED", "evidence_kind": "explicit",
                   "evidence_quote": "the line"} for c in cases}
    for cid, new in (change or {}).items():
        a[cid].update(new)
    fmt = "routepit_hard_annotate_v1" if role == "annotator" else "routepit_hard_adjudicate_v1"
    return {"format": fmt, role: who, "answers": a}


def run(tmp_path, d, name, data, *extra):
    f = tmp_path / f"{name}.json"
    f.write_text(json.dumps(data), encoding="utf-8")
    labels.main([str(f), "--dir", str(d), *extra])


def test_annotate_adjudicate_lock(tmp_path, capsys):
    _, d, dd = imported(tmp_path)
    cases = hf.read_jsonl(d / "cases.jsonl")
    ids = [c["id"] for c in cases]
    out = tmp_path / "forms"
    args = ["--dir", str(d), "--docs-dir", str(dd), "--out-dir", str(out)]
    one = answers(cases, "AB", {ids[1]: {"strict": "UNAVAILABLE", "evidence_quote": "quote from AB"}, ids[2]: {"practical": ""}})
    run(tmp_path, d, "ab", one)
    make_ann.main(["--annotator", "cd", *args])
    blank = (out / "hard_annotate_CD.html").read_text(encoding="utf-8")
    assert "quote from AB" not in blank and "variant_dim" not in blank and "Release policy" in blank
    with pytest.raises(SystemExit, match="already imported"):
        run(tmp_path, d, "again", one)
    with pytest.raises(SystemExit, match="unknown id"):
        run(tmp_path, d, "bad", {"format": "routepit_hard_annotate_v1", "annotator": "EF", "answers": {"nope": {}}})
    assert [x["annotator"] for x in hf.read_jsonl(d / "cases.jsonl")[0]["annotations"]] == ["AB"]
    run(tmp_path, d, "cd", answers(cases, "cd", {ids[3]: {"practical": "AVAILABLE"}, ids[4]: {"evidence_quote": "other line"}}))
    make_adj.main(args)
    page = (out / "hard_adjudicate.html").read_text(encoding="utf-8")
    items = json.loads(re.search(r"const DATA = (.*);\nconst KEY", page).group(1).replace("<\\/", "</"))["items"]
    assert [x["id"] for x in items] == [ids[1], ids[3]]  # the blank answer on ids[2] is not a disagreement
    now = {c["id"]: c for c in hf.read_jsonl(d / "cases.jsonl")}
    assert now[ids[0]]["adjudication"]["adjudicator"] == "agreed" and now[ids[0]]["labels"]["strict"] == "UNRESOLVED"
    assert now[ids[4]]["adjudication"]["evidence_quote"] == "" and now[ids[1]]["labels"] == {} and now[ids[2]]["labels"] == {}
    final = answers([now[ids[1]], now[ids[3]]], "GH", {ids[1]: {"strict": "UNAVAILABLE"}}, role="adjudicator")
    run(tmp_path, d, "adj", final)
    assert f"{ids[2]}: AB left practical empty" in capsys.readouterr().out
    run(tmp_path, d, "ab2", answers(cases, "AB", {ids[1]: {"strict": "UNAVAILABLE", "evidence_quote": "quote from AB"}}), "--replace")
    now = {c["id"]: c for c in hf.read_jsonl(d / "cases.jsonl")}
    assert now[ids[1]]["adjudication"]["adjudicator"] == "GH" and now[ids[2]]["labels"]["practical"] == "UNRESOLVED"
    pairs = {p["b"]: p["gold_differs"] for p in hf.read_jsonl(d / "pairs.jsonl")}
    assert pairs[ids[1]] is True and pairs[ids[2]] is False
    man = tmp_path / "m.jsonl"
    man.write_text("\n".join(json.dumps({"doc_id": x["doc_id"]}) for x in hf.read_jsonl(dd / "documents.jsonl")), encoding="utf-8")
    rep, got = hard_validate.validate(d, man)
    assert rep["errors"] == [] and rep["labelled"] == rep["n"] == 6, rep["annotation_errors"]
    assert "below protocol targets" in hard_lock.check(rep, got, None, "")
