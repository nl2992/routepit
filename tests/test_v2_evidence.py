import hashlib
import json

from routepit.v2.evidence import DocStore, scope, supports


def _store(tmp_path, html):
    b = html.encode()
    sha = hashlib.sha256(b).hexdigest()
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / f"{sha}.html").write_bytes(b)
    (tmp_path / "m.jsonl").write_text(json.dumps({"doc_id": "d", "sha256": sha, "path": f"d/{sha}.html"}) + "\n")
    return DocStore(tmp_path / "m.jsonl", tmp_path), sha


def test_locate_gives_real_hash_and_offsets(tmp_path):
    st, sha = _store(tmp_path, "<p>The report is released at 12:00 noon Eastern time.</p><p>Analysts may not trade.</p>")
    ev = st.locate("released at 12:00 noon", ["d"])
    assert ev["doc_sha256"] == sha and ev["doc_sha256"] != "0" * 64
    assert st.get("d").text[ev["char_start"]:ev["char_end"]] == ev["span"]
    assert st.exists(ev)
    folded = st.locate("ANALYSTS may-not trade", ["d"])  # case / punctuation differences
    assert folded is not None and st.exists(folded)
    assert st.locate("released at 13:00", ["d"]) is None
    assert not st.exists({**ev, "span": "tampered"})


def test_supports_rules():
    assert supports("timing_value", "released at 12:00 noon")
    assert not supports("guaranteed_bound", "typically within a few minutes")
    assert supports("guaranteed_bound", "Data will be available no later than 9:30")
    assert supports("restriction", "Recipients may not communicate the figures outside government")
    assert not supports("restriction", "Statistics are published on the website")


def test_scope_flags_overextended_purposes():
    s = scope(["publication", "trading_decision", "internal_review"], ["authorised_prerelease"],
              "Pre-release recipients may not publish or communicate the statistics outside the department")
    assert "publication" in s["supported_purposes"]
    assert set(s["unsupported_purposes"]) == {"trading_decision", "internal_review"}
    assert s["supported_recipients"] == ["authorised_prerelease"]
    assert scope(["internal_review"], [], "must not be used for any purpose before release")["blanket"]


def test_schedule_wording_is_not_a_guarantee():
    assert not supports("guaranteed_bound", "Lockup is lifted when the report is released at 12:00 noon Eastern time.")
