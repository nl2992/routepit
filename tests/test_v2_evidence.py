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


def test_guarantee_wording_variants():
    for g in ("Releases are never posted before that time and are always online within 5 minutes after it.",
              "the lock-up, which opens exactly 30 minutes before the official release time",
              "The secure lock-up opens one hour ahead of the official release, no earlier and no later.",
              "Every accepted filing appears on the public website within 10 minutes of its acceptance time."):
        assert supports("guaranteed_bound", g), g
    for h in ("Accepted filings usually appear within about 10 minutes, but we cannot guarantee any particular time.",
              "Regular Filing Documents are routinely placed on file at 8:45 a.m. Eastern Time"):
        assert not supports("guaranteed_bound", h), h


def test_more_guarantee_and_date_and_recipient_inheritance():
    assert supports("guaranteed_bound", "Nothing is published earlier than that, and every release is up no more than five minutes later.")
    assert supports("guaranteed_bound", "between 6:00 and 6:15 a.m. Eastern Time, and never earlier")
    assert supports("date_only", "publishes each dataset on its portal on the publication date shown in the calendar")
    assert scope([], ["authorised_prerelease"], "Until the official release, recipients may not publish the figures.")["unsupported_recipients"] == []
    assert scope([], ["subscriber"], "Pre-release access is for accredited officials only.")["unsupported_recipients"] == ["subscriber"]


def test_trailing_digit_patterns_match():
    assert supports("guaranteed_bound", "between 12:00 and 12:30 ET; never before 12:00")
    assert supports("guaranteed_bound", "always available by 9:00")
    assert supports("guaranteed_bound", "Embargoed copies go out to accredited media at 5 p.m. Eastern sharp")
    assert supports("restriction", "Until 9 a.m. on release day, no figure may appear in print, online or on air.")
