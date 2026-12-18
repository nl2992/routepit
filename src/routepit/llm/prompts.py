"""Frozen prompts for the LLM runs (decision_log D-011). Written before any L1-L3 call; do not tune on results.

No labels, oracle contracts or pilot rationales appear here. Documentation text is inserted verbatim (cleaned HTML).
"""

COMPILER = """You extract a machine-readable temporal contract for ONE access route of a data source, using ONLY the documentation below.

Data source family: {family}
Route: {route_desc}
Recipient class on this route: {recipient}
Anchor time (all offsets are minutes relative to it): {anchor_desc}

Rules:
- "route_availability" says when a record first becomes obtainable on THIS route, relative to the anchor.
- state "interval": the documentation GUARANTEES both bounds (lower_offset_minutes and upper_offset_minutes required).
- state "typical": the documentation gives a usual/approximate latency, an unguaranteed estimate, or only a lower bound. Set lower_offset_minutes only if the documentation says the record is NOT available before some time (e.g. "not released before X" -> offset of X). Never set an upper bound from a typical latency.
- state "unknown": the documentation gives no usable timing for this route. Give unknown_reason.
- Do not use outside knowledge. If statements are about a different route, ignore them.
- "policies": restrictions on USE (embargoes, no external communication before release, licence limits) that apply to this route or recipient class. rule is one of "embargo_until_public_release", "no_external_use_before_release", "licence_restricted". effective_until is "anchor" if the restriction ends at the anchor time, else "none". recipient_classes: subset of ["public","registered_api_user","subscriber","authorised_prerelease","internal_system"] the restriction binds. purposes: subset of ["research_backtest","trading_decision","publication","internal_review"] it forbids, or [] for all.
- Every claim needs evidence_quote: a short verbatim quote (<= 30 words) copied exactly from the documentation.

Reply with only this JSON:
{{"route_availability": {{"state": "interval|typical|unknown", "lower_offset_minutes": number or null, "upper_offset_minutes": number or null, "typical_latency": string or null, "unknown_reason": string or null, "evidence_quote": string or null}},
 "policies": [{{"rule": "...", "recipient_classes": ["..."], "purposes": ["..."], "effective_until": "anchor|none", "evidence_quote": "..."}}]}}

Documentation:
{docs}
"""

ASSUMPTION_BLOCK = """Two answer regimes:
- strict: only what the documentation guarantees. A typical or approximate latency never proves availability; a schedule alone proves nothing.
- practical: strict, plus these named conservative assumptions:
{assumptions}

Answer AVAILABLE (the data could certainly have been obtained and used for this purpose at the cutoff), UNAVAILABLE (it certainly could not), or UNRESOLVED (the evidence cannot decide)."""

QA_DOCS = """Question: {question}

Record metadata (JSON): {record}
Query (JSON): {query}

{assumption_block}

Use the documentation below for this route.

Reply with only this JSON: {{"strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}}

Documentation:
{docs}
"""

QA_CLOSED = """Question: {question}

Record metadata (JSON): {record}
Query (JSON): {query}

{assumption_block}

Use what you know about how this data source publishes data.

Reply with only this JSON: {{"strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}}
"""
