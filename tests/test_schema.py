import json
from pathlib import Path

import jsonschema
import pytest

SCHEMA = json.loads((Path(__file__).parents[1] / "schemas" / "temporal_contract.schema.json").read_text())
H = "0" * 64


def minimal(route_availability):
    return {
        "record": {"source": "SEC_EDGAR", "dataset": "filings", "record_id": "x", "version": "original"},
        "clocks": {"source_publication": {"state": "exact", "value": "2026-11-05T16:57:00Z", "precision": "second"}},
        "access": [{
            "route": {"provider": "SEC", "channel": "website"},
            "recipient_class": "public",
            "view_mode": "current",
            "route_availability": route_availability,
        }],
        "policy": [],
        "provenance": {"compiled_by": "test", "documents": []},
    }


def test_schema_is_valid():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)


def test_unknown_requires_reason():
    v = jsonschema.Draft202012Validator(SCHEMA)
    assert v.is_valid(minimal({"state": "unknown", "unknown_reason": "SEC does not record website time"}))
    assert not v.is_valid(minimal({"state": "unknown"}))


def test_interval_requires_bounds():
    v = jsonschema.Draft202012Validator(SCHEMA)
    assert v.is_valid(minimal({"state": "interval", "lower": "2026-11-05T16:57:00Z", "upper": "2026-11-05T17:00:00Z"}))
    assert not v.is_valid(minimal({"state": "interval", "lower": "2026-11-05T16:57:00Z"}))
