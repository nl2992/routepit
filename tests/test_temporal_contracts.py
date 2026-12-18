import json
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from routepit.contract import TemporalContract, TimeValue

SCHEMA = json.loads((Path(__file__).parents[1] / "schemas" / "temporal_contract.schema.json").read_text())
H = "a" * 64
EV = [{"doc_id": "sec_webmaster_faq", "doc_sha256": H, "span": "no timestamp"}]


def contract(**over):
    d = {
        "record": {"source": "SEC_EDGAR", "dataset": "filings", "record_id": "0000-1", "version": "original"},
        "clocks": {"source_publication": {"state": "exact", "value": "2026-11-05T16:57:00-05:00", "precision": "second",
                                          "source_timezone": "America/New_York"}},
        "access": [{"route": {"provider": "SEC", "channel": "website"}, "recipient_class": "public", "view_mode": "current",
                    "route_availability": {"state": "unknown", "unknown_reason": "SEC records no website timestamp", "evidence": EV}}],
        "policy": [{"policy_id": "pds-2025", "effective_from": "2025-05-19T00:00:00-04:00",
                    "applies_to": {"channels": ["feed"]}, "rule": "permitted", "evidence": EV}],
        "provenance": {"compiled_by": "test", "label_status": "draft", "documents": []},
    }
    d.update(over)
    return d


def test_valid_contract_dumps_schema_valid():
    c = TemporalContract.model_validate(contract())
    jsonschema.validate(c.to_json(), SCHEMA)
    assert c.access_for("website", "public").route_availability.state == "unknown"


def test_naive_timestamp_rejected():
    with pytest.raises(ValidationError):
        TimeValue(state="exact", value="2026-11-05T16:57:00", precision="second")


@pytest.mark.parametrize("tv", [
    {"state": "unknown"},
    {"state": "exact", "value": "2026-11-05T16:57:00Z"},
    {"state": "interval", "lower": "2026-11-05T17:00:00Z", "upper": "2026-11-05T16:57:00Z"},
    {"state": "scheduled"},
])
def test_bad_time_values_rejected(tv):
    with pytest.raises(ValidationError):
        TimeValue.model_validate(tv)


def test_policy_needs_evidence():
    bad = contract(policy=[{"policy_id": "p", "effective_from": "2025-01-01T00:00:00Z", "applies_to": {}, "rule": "permitted", "evidence": []}])
    with pytest.raises(ValidationError):
        TemporalContract.model_validate(bad)


def test_policy_in_force():
    from datetime import datetime, timezone
    c = TemporalContract.model_validate(contract())
    p = c.policy[0]
    assert p.in_force(datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert not p.in_force(datetime(2025, 1, 1, tzinfo=timezone.utc))
