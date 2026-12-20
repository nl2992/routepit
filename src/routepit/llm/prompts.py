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

QA_DECOMPOSED = """Question: {question}

Record metadata (JSON): {record}
Query (JSON): {query}

{assumption_block}

Use the documentation below for this route. Work in three separate parts before answering, for exactly this route, recipient, purpose and cutoff:
1. access: could this recipient have held the record through this route at the cutoff? Give the earliest and latest time the documentation allows (or null if it states none) and quote the sentence you rely on.
2. permission: was this recipient allowed to use the record for this purpose at the cutoff, whatever it held? Quote the sentence, or say no restriction is stated.
3. validity: does anything make the record itself not yet valid at the cutoff (for example not yet published or not yet issued)? Quote the sentence, or say none.
Each part is YES, NO or UNKNOWN. The record is AVAILABLE only if all three are YES, UNAVAILABLE if any is NO, otherwise UNRESOLVED. Do this once under strict and once under practical.

Reply with only this JSON: {{"access": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "earliest": "<time or null>", "latest": "<time or null>", "quote": "..."}}, "permission": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "quote": "..."}}, "validity": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "quote": "..."}}, "strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}}

Documentation:
{docs}
"""

# D-037: corrected decomposed prompt (ARIS run 3 round 2). Frozen before T5/T6.
QA_DECOMPOSED_V2 = """Question: {question}

Record metadata (JSON): {record}
Query (JSON): {query}

{assumption_block}

Modelling conventions (apply them in both regimes):
- Permission: if no stated restriction applies to this recipient and purpose, use is permitted.
- Anchor clock: the record's own time (filing acceptance, scheduled release time, publication or vintage date) is the reference point. If that time is a publication time (not just a schedule), nothing reaches a public route before it.
- A stated usual release time ("normally at 9:30am", "releasing at 7:00am") is a lower bound: nothing is available on that route before it. It is not an upper bound: it does not prove availability after it.

Use the documentation below for this route. Work in three separate parts before answering, for exactly this route, recipient, purpose and cutoff:
1. access: could this recipient have held the record through this route at the cutoff? Give the earliest and latest time the documentation allows (or null if it states none) and quote the sentence you rely on. Authorised pre-release access counts as access even though the record is not yet public.
2. permission: was this recipient allowed to use the record for this purpose at the cutoff, whatever it held? Quote the restriction, or answer YES if none applies.
3. validity: did a validation or approval step that the documentation explicitly requires before use remain incomplete at the cutoff? If the documentation requires no such step, answer YES. Not yet being public does not make the record invalid.
Each part is YES, NO or UNKNOWN. The record is AVAILABLE only if all three are YES, UNAVAILABLE if any is NO, otherwise UNRESOLVED. Do this once under strict and once under practical.

Reply with only this JSON: {{"access": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "earliest": "<time or null>", "latest": "<time or null>", "quote": "..."}}, "permission": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "quote": "..."}}, "validity": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "quote": "..."}}, "strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}}

Documentation:
{docs}
"""

# ROADMAP_V3 07 (D-057): V2 asked whether a validation step 'remained incomplete' (YES = bad) while requiring YES on
# all three parts for AVAILABLE. V3 asks the validity part with the same polarity as access and permission
# (YES = good). Everything else is V2 verbatim. Frozen before the first V3 call.
QA_DECOMPOSED_V3 = """Question: {question}

Record metadata (JSON): {record}
Query (JSON): {query}

{assumption_block}

Modelling conventions (apply them in both regimes):
- Permission: if no stated restriction applies to this recipient and purpose, use is permitted.
- Anchor clock: the record's own time (filing acceptance, scheduled release time, publication or vintage date) is the reference point. If that time is a publication time (not just a schedule), nothing reaches a public route before it.
- A stated usual release time ("normally at 9:30am", "releasing at 7:00am") is a lower bound: nothing is available on that route before it. It is not an upper bound: it does not prove availability after it.

Use the documentation below for this route. Work in three separate parts before answering, for exactly this route, recipient, purpose and cutoff:
1. access: could this recipient have held the record through this route at the cutoff? Give the earliest and latest time the documentation allows (or null if it states none) and quote the sentence you rely on. Authorised pre-release access counts as access even though the record is not yet public.
2. permission: was this recipient allowed to use the record for this purpose at the cutoff, whatever it held? Quote the restriction, or answer YES if none applies.
3. validity: was the record valid for use at the cutoff, that is, was every validation or approval step the documentation explicitly requires before use complete by then? YES if every required step was complete or none is required, NO if a required step was still incomplete, UNKNOWN if the documentation does not let you tell. Not yet being public does not make the record invalid.
Each part is YES, NO or UNKNOWN. The record is AVAILABLE only if all three are YES, UNAVAILABLE if any is NO, otherwise UNRESOLVED. Do this once under strict and once under practical.

Reply with only this JSON: {{"access": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "earliest": "<time or null>", "latest": "<time or null>", "quote": "..."}}, "permission": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "quote": "..."}}, "validity": {{"strict": "YES|NO|UNKNOWN", "practical": "YES|NO|UNKNOWN", "quote": "..."}}, "strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}}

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

# ---------------------------------------------------------------------------------------------------------------
# v1 (D-019). Written after the v0 error analysis on the pilot and the first perturbation set; frozen before any v1 call
# and before the fresh perturbation set (perturb2) was written. v0 above is unchanged.
COMPILER_V1 = """You extract a machine-readable temporal contract for ONE access route of a data source, using ONLY the documentation below.

Data source family: {family}
Route: {route_desc}
Recipient class on this route: {recipient}
Anchor time: {anchor_desc}
Anchor timezone: {tz}

Times. Every time you give is a TIME object, one of:
  {{"kind": "offset", "minutes": N}}                       N minutes after the anchor (negative = before)
  {{"kind": "clock", "time": "HH:MM", "day": D}}            a wall-clock time in the anchor timezone, where D is
       "anchor_day" (the calendar date of the anchor), "next_day" (the day after it) or "previous_working_day" (the last Monday-Friday before it).
Use "clock" whenever the documentation states a time of day (e.g. "8:30 a.m.", "half past eight", "between 02:00 and 04:00 nightly"); use "offset" for durations ("within 10 minutes", "60 minutes before").

Rules:
- "route_availability" says when a record first becomes obtainable on THIS route.
- state "interval": the documentation GUARANTEES both a not-before time (lower) and a by time (upper). An exact time ("opens exactly at T") is an interval with lower = upper = T.
- If the documentation gives only a date (no time of day) for publication on this route, the record appears at some point during that date: state "interval", lower = clock 00:00 anchor_day, upper = clock 00:00 next_day.
- state "typical": a usual or approximate latency, an unguaranteed estimate, or only a not-before time. Set lower only if the documentation says the record is NOT available before some time. Never set an upper bound from a typical or hedged latency.
- state "unknown": no usable timing for this route. Give unknown_reason.
- Ignore statements about other routes. Do not use outside knowledge.
- "policies": restrictions on USE. rule is "embargo_until_public_release", "no_external_use_before_release" or "licence_restricted". purposes lists ONLY the uses the text actually forbids, from ["research_backtest","trading_decision","publication","internal_review"]: "may not publish or communicate outside the organisation" forbids ["publication"] only; add "trading_decision" only if trading is forbidden; use [] only if the text forbids every use. recipient_classes from ["public","registered_api_user","subscriber","authorised_prerelease","internal_system"]. effective_until is "anchor" if the restriction ends at the anchor time, else "none".
- Every claim needs evidence_quote: a short verbatim quote (<= 30 words) copied exactly from the documentation.

Reply with only this JSON:
{{"route_availability": {{"state": "interval|typical|unknown", "lower": TIME or null, "upper": TIME or null, "typical_latency": string or null, "unknown_reason": string or null, "evidence_quote": string or null}},
 "policies": [{{"rule": "...", "recipient_classes": ["..."], "purposes": ["..."], "effective_until": "anchor|none", "evidence_quote": "..."}}]}}

Documentation:
{docs}
"""
