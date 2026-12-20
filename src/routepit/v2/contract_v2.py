"""RoutePIT v2 contract (ROADMAP_V2 B1 + B2). New module; v1 (`routepit.contract`) stays frozen.

Changes from v1:
  * Timing modality is a field of its own, separate from the time value (B1):
      observed           exact time known (e.g. local receipt log)                  -> lower = upper = time
      guaranteed_window  'never earlier than L, always by U'                       -> (L, U]
      guaranteed_by      'available by U' (enforceable upper bound)                -> (anchor bound, U]
      no_earlier_than    'not before L'                                            -> (L, -)
      date_only          'on date D' with day precision                            -> (D 00:00, D+1 00:00]
      scheduled          a release time stated for the route, no guarantee         -> (T, -)  (convention 3: lower bound only;
                         a calendar time used as the record anchor is not a route claim)
      typical            typical delay; may carry a stated lower bound             -> (L or -, -)
      none               no timing information                                     -> UNKNOWN
    Bounds are concrete datetimes or v2 temporal expressions (routepit.v2.temporal) evaluated at the anchor.
  * Access and permission are separate (B2). A policy has an effect (prohibit / permit), a purpose scope and a
    recipient scope, each with an explicit kind:
      listed              only the listed values
      all_with_evidence   every value, because the evidence says so (blanket wording)
      unspecified         the text restricts something but does not say which purposes / recipients
    An unspecified scope makes permission UNKNOWN for values it might cover, never FALSE; v1 read an empty list as
    'applies to everything'. Permit policies act as exceptions to prohibitions. Activation / expiry are bounds.
  * Validity: an optional explicit validation requirement with its own timing claim.
Every field carries evidence (routepit.v2.evidence EvidenceRef dicts)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "v2.0"
Modality = Literal["observed", "guaranteed_window", "guaranteed_by", "no_earlier_than", "date_only", "scheduled", "typical", "none"]
ScopeKind = Literal["listed", "all_with_evidence", "unspecified"]
Bound = Union[datetime, dict, None]


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(_M):
    doc_id: str
    doc_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    span: str = Field(min_length=1)
    char_start: Optional[int] = Field(default=None, ge=0)
    char_end: Optional[int] = Field(default=None, ge=0)


class TimingClaim(_M):
    modality: Modality
    lower: Bound = None
    upper: Bound = None
    at: Bound = None  # observed / scheduled / date_only reference point
    unknown_reason: Optional[str] = None
    evidence: list[Evidence] = []

    @model_validator(mode="after")
    def _shape(self):
        m = self.modality
        need = {"observed": ("at",), "guaranteed_window": ("lower", "upper"), "guaranteed_by": ("upper",),
                "no_earlier_than": ("lower",), "date_only": ("at",)}.get(m, ())
        for f in need:
            if getattr(self, f) is None:
                raise ValueError(f"{m} needs {f}")
        for f in ("lower", "upper", "at"):
            v = getattr(self, f)
            if isinstance(v, datetime) and v.tzinfo is None:
                raise ValueError("timestamps must be timezone-aware")
        return self


class Scope(_M):
    kind: ScopeKind
    values: list[str] = []

    @model_validator(mode="after")
    def _shape(self):
        if self.kind == "listed" and not self.values:
            raise ValueError("a listed scope needs values")
        return self

    def covers(self, v: str) -> str:
        """'T' covered, 'F' not covered, 'U' cannot tell (unspecified)."""
        if self.kind == "all_with_evidence":
            return "T"
        if self.kind == "unspecified":
            return "U"
        return "T" if v in self.values else "F"


class Route(_M):
    route_id: str
    provider: str
    channel: str
    recipients: Scope  # recipient eligibility for this route
    possession: TimingClaim  # when an eligible recipient holds the record through this route


class PolicyV2(_M):
    policy_id: str
    effect: Literal["prohibit", "permit"]
    rule: str  # free label, e.g. embargo_until_public_release
    routes: Scope = Scope(kind="all_with_evidence")
    recipients: Scope
    purposes: Scope
    active_from: Bound = None
    active_until: Bound = None  # exclusive
    evidence: list[Evidence] = Field(min_length=1)


class Validation(_M):
    required: bool
    complete: Optional[TimingClaim] = None
    evidence: list[Evidence] = []


class ContractV2(_M):
    schema_version: Literal["v2.0"] = SCHEMA_VERSION
    record_id: str
    anchor: Optional[datetime] = None  # record anchor used to evaluate expressions
    publication: Optional[TimingClaim] = None  # source publication clock; bounds public routes from below
    routes: list[Route] = Field(min_length=1)
    policies: list[PolicyV2] = []
    validation: Optional[Validation] = None
    compiled_by: str
    label_status: Literal["draft", "gold", "model_output"] = "model_output"

    def route(self, route_id: str, recipient: str) -> Optional[Route]:
        for r in self.routes:
            if r.route_id == route_id and r.recipients.covers(recipient) != "F":
                return r
        return None
