"""Typed RoutePIT temporal contract (v1, frozen 2026-12-17). Mirrors schemas/temporal_contract.schema.json;
tests check that every valid model dumps to a schema-valid document."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TimeState = Literal["exact", "interval", "scheduled", "typical", "unknown"]
Precision = Literal["second", "minute", "hour", "day", "month", "quarter"]
Channel = Literal["website", "api", "feed", "bulk_download", "local_store", "other"]
Recipient = Literal["public", "registered_api_user", "subscriber", "authorised_prerelease", "internal_system"]
ViewMode = Literal["current", "real_time_period", "vintage"]
Rule = Literal["embargo_until_public_release", "no_external_use_before_release", "permitted", "licence_restricted", "unknown"]
Purpose = Literal["research_backtest", "trading_decision", "publication", "internal_review"]


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _aware(v: Optional[datetime]) -> Optional[datetime]:
    if v is not None and v.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return v


class EvidenceRef(_M):
    doc_id: str
    doc_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    span: str = Field(min_length=1)
    char_start: Optional[int] = Field(default=None, ge=0)
    char_end: Optional[int] = Field(default=None, ge=0)


class TimeValue(_M):
    state: TimeState
    value: Optional[datetime] = None
    lower: Optional[datetime] = None
    upper: Optional[datetime] = None
    lower_open: bool = True
    precision: Optional[Precision] = None
    source_timezone: Optional[str] = None
    typical_latency: Optional[str] = None
    unknown_reason: Optional[str] = None
    evidence: list[EvidenceRef] = []

    _tz = field_validator("value", "lower", "upper")(lambda cls, v: _aware(v))

    @model_validator(mode="after")
    def _shape(self):
        s = self.state
        if s == "exact" and (self.value is None or self.precision is None):
            raise ValueError("exact needs value and precision")
        if s == "interval":
            if self.lower is None or self.upper is None:
                raise ValueError("interval needs lower and upper")
            if self.lower > self.upper:
                raise ValueError("interval lower > upper")
        if s == "scheduled" and self.value is None:
            raise ValueError("scheduled needs value")
        if s == "unknown" and not self.unknown_reason:
            raise ValueError("unknown needs unknown_reason")
        return self


class RecordId(_M):
    source: str
    dataset: str
    record_id: str
    version: str
    supersedes: Optional[str] = None


class Clocks(_M):
    reference_period: Optional[str] = None
    observation_time: Optional[TimeValue] = None
    source_publication: Optional[TimeValue] = None
    scheduled_release: Optional[TimeValue] = None
    provider_receipt: Optional[TimeValue] = None
    local_receipt: Optional[TimeValue] = None
    validation_complete: Optional[TimeValue] = None
    supersession: Optional[TimeValue] = None


class Route(_M):
    provider: str
    channel: Channel
    endpoint: Optional[str] = None


class Access(_M):
    route: Route
    recipient_class: Recipient
    view_mode: ViewMode
    route_availability: TimeValue


class AppliesTo(_M):
    channels: list[str] = []
    recipient_classes: list[str] = []
    purposes: list[str] = []


class Policy(_M):
    policy_id: str
    effective_from: datetime
    effective_to: Optional[datetime] = None
    applies_to: AppliesTo
    rule: Rule
    evidence: list[EvidenceRef] = Field(min_length=1)

    _tz = field_validator("effective_from", "effective_to")(lambda cls, v: _aware(v))

    def in_force(self, t: datetime) -> bool:
        return self.effective_from <= t and (self.effective_to is None or t < self.effective_to)


class DocRef(_M):
    doc_id: str
    url: str
    retrieved_at: datetime
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class Provenance(_M):
    compiled_by: str
    label_status: Optional[Literal["draft", "gold", "model_output"]] = None
    documents: list[DocRef] = []


class TemporalContract(_M):
    record: RecordId
    clocks: Clocks
    access: list[Access] = Field(min_length=1)
    policy: list[Policy] = []
    provenance: Provenance

    def access_for(self, channel: str, recipient: str, provider: Optional[str] = None) -> Optional[Access]:
        for a in self.access:
            if a.route.channel == channel and a.recipient_class == recipient and (provider is None or a.route.provider == provider):
                return a
        return None

    def to_json(self) -> dict:
        return self.model_dump(mode="json", exclude_none=True)
