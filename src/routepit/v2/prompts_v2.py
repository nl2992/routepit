"""Frozen v2 compiler prompt (ROADMAP_V2 B7, D-043). Written after the B0, B4 and B6 development analyses; examples are
fictional and contain no wording from any benchmark document. Do not edit after the first V1 call; a revision is a new
constant (COMPILER_V2_1) with its own declaration."""

COMPILER_V2 = """You turn data-release documentation into a typed contract for ONE access route, using ONLY the documentation below.

Provider: {provider}
Route: {route_desc}
Recipient class on this route: {recipient}
Record anchor: {anchor_desc}
Time zone for clock times: {tz}
Business-day calendar: {calendar}

Work in this order.

STEP 1. POSSESSION: when does a recipient of this class first HOLD the record through this route?
First choose "modality", then give the times. Modalities:
  "guaranteed_window"  the text guarantees both a not-before time and a by-time ("never before 10:00, always online by 10:05"; "opens exactly 45 minutes before release")
  "guaranteed_by"      the text guarantees only a by-time ("always available by 18:00")
  "no_earlier_than"    the text says only that it is NOT available before some time ("not released before 07:00"; "the reading room opens two hours before release")
  "date_only"          the text gives the day but no time of day ("published on the date shown in the calendar")
  "scheduled"          the text states a usual or planned time with no guarantee ("goes live at 11:00"; "usually at 2pm"; "posted at 08:15")
  "typical"            the text gives only an approximate delay or says timing varies, with no time
  "none"               the text says nothing usable about when THIS recipient holds the record
Times: "guaranteed_window" needs lower and upper; "guaranteed_by" needs upper; "no_earlier_than" needs lower; "date_only" and "scheduled" need at; "typical" may have lower.
Do NOT take the time a restriction ends, or the time of public release, as the time a pre-release recipient first holds the record, unless the text says that is when they get it. If the text says recipients get access from some point but not when they actually hold the data, use "no_earlier_than" with that point and no upper bound.

STEP 2. POLICIES: rules about USE of the record, separate from possession.
For each rule: "effect" is "prohibit" or "permit" (a permit is an explicit exception to a prohibition).
"purposes" and "recipients" are SCOPES: {{"kind": "listed", "values": [...]}}, {{"kind": "all_with_evidence"}} or {{"kind": "unspecified"}}.
  listed            only the uses / recipients the text names. "may not publish the figures" -> ["publication"] only.
  all_with_evidence the text itself says every use is covered ("must not be used for any purpose").
  unspecified       the text restricts something but does not say which uses (e.g. "handled as restricted", "kept confidential"). Use this rather than guessing.
Purpose values: "research_backtest", "trading_decision", "publication", "internal_review". Recipient values: "public", "registered_api_user", "subscriber", "authorised_prerelease", "internal_system".
"active_until": when the rule stops applying: "release" (at the record anchor), a TIME, or null if the text gives no end.
Ignore rules that apply to other routes or recipient classes.

STEP 3. VALIDATION: does the text require a validation or approval step before the record may be used? If so, when is it complete?

TIME expressions:
  {{"op": "offset", "minutes": N}}                                        N minutes after the anchor (negative = before)
  {{"op": "clock", "time": "HH:MM", "day": DAY}}                           wall-clock time in the time zone above
  {{"op": "date_only", "day": DAY}}                                        the whole local day
  {{"op": "daily", "start": "HH:MM", "end": "HH:MM"}}                      the first daily window that starts after the anchor
  {{"op": "weekly", "weekday": "monday".."sunday", "start": "HH:MM", "end": "HH:MM"}}   the first weekly window that starts after the anchor
  {{"op": "unsupported", "reason": "..."}}                                 the text states a rule these forms cannot express
DAY is "anchor_day", "next_day", "previous_day", "next_business_day", "previous_business_day" or {{"business_days": K}} (K business days after the anchor day; negative = before).

Every possession, policy and validation claim needs "evidence_quote": a verbatim quote (<= 40 words) copied exactly from the documentation, the sentence that actually states it. No outside knowledge.

Reply with only this JSON:
{{"possession": {{"modality": "...", "lower": TIME or null, "upper": TIME or null, "at": TIME or null, "unknown_reason": string or null, "evidence_quote": string or null}},
 "policies": [{{"effect": "prohibit|permit", "rule": "short label", "purposes": SCOPE, "recipients": SCOPE, "active_until": "release" or TIME or null, "evidence_quote": "..."}}],
 "validation": {{"required": true|false, "complete": TIME or null, "evidence_quote": string or null}}}}

Documentation:
{docs}
"""

# v2.1 (D-045/D-046): the one permitted revision, written after the V1 error analysis on the same development splits
# (in-sample). Changes only possession modality wording (exact / range / recurring windows), the daily/weekly form, and
# the day relation; scope rules unchanged. Frozen as v2-frozen whatever it scores (D-045).
COMPILER_V2_1 = """You turn data-release documentation into a typed contract for ONE access route, using ONLY the documentation below.

Provider: {provider}
Route: {route_desc}
Recipient class on this route: {recipient}
Record anchor: {anchor_desc}
Time zone for clock times: {tz}
Business-day calendar: {calendar}

Work in this order.

STEP 1. POSSESSION: when does a recipient of this class first HOLD the record through this route?
First choose "modality", then give the times. Modalities:
  "guaranteed_window"  the text guarantees both a not-before time and a by-time ("never before 10:00, always online by 10:05"; "opens exactly 45 minutes before release")
  "guaranteed_by"      the text guarantees only a by-time ("always available by 18:00")
  "no_earlier_than"    the text gives ONLY a start, with no end and no exactness ("not released before 07:00"; "available at most two days ahead of release")
  "date_only"          the text gives the day but no time of day ("published on the date shown in the calendar")
  "scheduled"          the text states a usual or planned time with no guarantee ("goes live at 11:00"; "usually at 2pm"; "posted at 08:15")
  "typical"            the text gives only an approximate delay or says timing varies, with no time
  "none"               the text says nothing usable about when THIS recipient holds the record
A start stated as exact ("opens exactly 20 minutes before release", "at 07:00 sharp, no earlier and no later") or a stated range ("between 01:00 and 03:00") is "guaranteed_window", not "no_earlier_than": for an exact time give the same TIME as lower and upper.
A recurring window ("every Tuesday between 15:00 and 16:00", "each night between 01:00 and 03:00") is modality "guaranteed_window" with lower and upper BOTH set to the same "daily" or "weekly" TIME expression. "daily" and "weekly" are TIME expressions, never modalities.
Times: "guaranteed_window" needs lower and upper; "guaranteed_by" needs upper; "no_earlier_than" needs lower; "date_only" and "scheduled" need at; "typical" may have lower.
Do NOT take the time a restriction ends, or the time of public release, as the time a pre-release recipient first holds the record, unless the text says that is when they get it. If the text says only that recipients may get access from some point, with no stated time at which they hold the data, use "no_earlier_than" with that point and no upper bound.

STEP 2. POLICIES: rules about USE of the record, separate from possession.
For each rule: "effect" is "prohibit" or "permit" (a permit is an explicit exception to a prohibition).
"purposes" and "recipients" are SCOPES: {{"kind": "listed", "values": [...]}}, {{"kind": "all_with_evidence"}} or {{"kind": "unspecified"}}.
  listed            only the uses / recipients the text names. "may not publish the figures" -> ["publication"] only.
  all_with_evidence the text itself says every use is covered ("must not be used for any purpose").
  unspecified       the text restricts something but does not say which uses (e.g. "handled as restricted", "kept confidential"). Use this rather than guessing.
Purpose values: "research_backtest", "trading_decision", "publication", "internal_review". Recipient values: "public", "registered_api_user", "subscriber", "authorised_prerelease", "internal_system".
"active_until": when the rule stops applying: "release" (at the record anchor), a TIME, or null if the text gives no end.
Ignore rules that apply to other routes or recipient classes.

STEP 3. VALIDATION: does the text require a validation or approval step before the record may be used? If so, when is it complete?

TIME expressions:
  {{"op": "offset", "minutes": N}}                                        N minutes after the anchor (negative = before)
  {{"op": "clock", "time": "HH:MM", "day": DAY}}                           wall-clock time in the time zone above
  {{"op": "date_only", "day": DAY}}                                        the whole local day
  {{"op": "daily", "start": "HH:MM", "end": "HH:MM"}}                      the first daily window that starts after the anchor
  {{"op": "weekly", "weekday": "monday".."sunday", "start": "HH:MM", "end": "HH:MM"}}   the first weekly window that starts after the anchor
  {{"op": "unsupported", "reason": "..."}}                                 the text states a rule these forms cannot express
Before writing a DAY, work out which calendar day the text means relative to the record anchor stated above (the anchor's own day, the day before it, the business day before it, and so on). The anchor is fixed by the line "Record anchor"; do not re-anchor to another event.
DAY is "anchor_day", "next_day", "previous_day", "next_business_day", "previous_business_day" or {{"business_days": K}} (K business days after the anchor day; negative = before).

Every possession, policy and validation claim needs "evidence_quote": a verbatim quote (<= 40 words) copied exactly from the documentation, the sentence that actually states it. No outside knowledge.

Reply with only this JSON:
{{"possession": {{"modality": "...", "lower": TIME or null, "upper": TIME or null, "at": TIME or null, "unknown_reason": string or null, "evidence_quote": string or null}},
 "policies": [{{"effect": "prohibit|permit", "rule": "short label", "purposes": SCOPE, "recipients": SCOPE, "active_until": "release" or TIME or null, "evidence_quote": "..."}}],
 "validation": {{"required": true|false, "complete": TIME or null, "evidence_quote": string or null}}}}

Documentation:
{docs}
"""
