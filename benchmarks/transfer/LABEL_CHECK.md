# Transfer split: label check (STOP-E, D-027)

95 items, 14 records, 4 providers. Labels come from hand-built contracts run through the resolver. Every item with the same template gets its label from the same rule, so checking the rules below checks all items. Item-level labels are in `cases.jsonl`.

**Strict** = documented guarantees only, conditional on three modelling conventions: permissive default (no applicable restriction means permitted), the anchor clock (a publication anchor bounds public routes from below), and a stated usual release time as a lower bound but not an upper bound. **Practical** = strict plus these assumptions, fixed before any system runs:

- **H6**: A pre-announced public release time that is part of the record (its anchor clock) is met within 5 min: available in [anchor, anchor + 5 min]
- **H7**: When the documentation states a clock time at which a route posts or releases (e.g. 'at 8:45 a.m.', 'normally at 9:30am', 'at 7:00am', 'as soon after 8:45 a.m. as possible'), the record is available on that route within 60 min of that time
- **H8**: A recipient whose documented access starts before the public release holds the record no later than the public release: available by anchor + 5 min

Documents: `data/transfer_documents/` (snapshotted 2026-12-18). Federal Register: archives.gov public-inspection pages. USDA: WASDE FAQ (lockup) and WASDE page (2026 dates). DBT: release practice policy (24 h pre-release, 9:30). ONS: release practice policy (9:30 / 7:00, pre-release removed). Record dates are synthetic except USDA.

| Provider | Template | Draft labels strict / practical (n) | Rule |
|---|---|---|---|
| FEDREG | `pi:pb0830` | UNAVAILABLE / UNAVAILABLE (4) | Before 8:45 on the filing day (previous Federal business day): not yet on the desk. |
| FEDREG | `pi:pb1000` | UNRESOLVED / AVAILABLE (4) | List posted 'as soon after 8:45 a.m. as possible' (no guarantee: strict unresolved); H7 gives 60 min, so by 9:45. |
| FEDREG | `(base) desk, filing day 16:00` | UNRESOLVED / AVAILABLE (4) | Same as 10:00, later in the day. Swap partner: official edition at the same time. |
| FEDREG | `route:fr_official_edition:pb1600` | UNAVAILABLE / UNAVAILABLE (4) | Official edition appears on the publication date; filing day = not yet. |
| FEDREG | `off:d1200` | UNRESOLVED / UNRESOLVED (4) | Publication date known, time of day not documented: strict and practical unresolved (no assumption). |
| FEDREG | `off:d+1_0900` | AVAILABLE / AVAILABLE (4) | Day after publication: available. |
| FEDREG | `pi:cal1000` | UNRESOLVED / AVAILABLE (3) | Calendar day before publication is a weekend or holiday; the document went on the desk the previous Federal business day. |
| USDA | `web:1155` | UNAVAILABLE / UNAVAILABLE (3) | Public release at 12:00 ET. |
| USDA | `web:1210` | UNRESOLVED / AVAILABLE (3) | 'Released at 12:00 noon' is not a guarantee (strict unresolved); H6 gives 5 min. |
| USDA | `route:usda_wasde_website:1000` | UNAVAILABLE / UNAVAILABLE (3) | Public website before noon: not released. |
| USDA | `(base) lockup, 10:00, internal review` | UNRESOLVED / UNRESOLVED (3) | Analysts are in the lockup from the morning; the FAQ gives no time at which they hold the data. Internal use is not restricted. Unresolved. |
| USDA | `purpose:trading_decision:1000` | UNAVAILABLE / UNAVAILABLE (3) | Communications blocked until release: no external use before noon. |
| USDA | `purpose:publication:1000` | UNAVAILABLE / UNAVAILABLE (3) | Same, publication. |
| USDA | `lock:prev1600:internal` | UNAVAILABLE / UNAVAILABLE (3) | Lockup starts on the morning of release; day before = no access. |
| USDA | `lock:1230:trading` | UNRESOLVED / AVAILABLE (3) | Lockup lifted at release; H8: participants hold it by release + 5 min. |
| UK_DBT | `web:0900` | UNAVAILABLE / UNAVAILABLE (3) | Release normally 9:30. |
| UK_DBT | `web:0940` | UNRESOLVED / AVAILABLE (3) | 'Normally occurs at 9:30am' (strict unresolved); H6 5 min. |
| UK_DBT | `route:dbt_website:prev1500` | UNAVAILABLE / UNAVAILABLE (3) | Public route, day before release. |
| UK_DBT | `pre:prev0900:internal` | UNAVAILABLE / UNAVAILABLE (3) | 24.5 h before release: outside the 24-hour maximum. |
| UK_DBT | `(base) pre-release, day before 15:00, internal review` | UNRESOLVED / UNRESOLVED (3) | Inside the 24-hour window, but access is 'a maximum of' 24 h, not a grant: unresolved. |
| UK_DBT | `purpose:trading_decision:prev1500` | UNAVAILABLE / UNAVAILABLE (3) | Recipients must not use access for personal gain: embargoed. |
| UK_DBT | `purpose:publication:prev1500` | UNAVAILABLE / UNAVAILABLE (3) | Must not disclose before release: embargoed. |
| UK_DBT | `pre:0940:trading` | UNRESOLVED / AVAILABLE (3) | After public release the embargo ends; H8 holds access by release + 5 min. |
| UK_ONS | `web:0650` | UNAVAILABLE / UNAVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | Before 7:00 (market-sensitive) or 9:30 (standard). |
| UK_ONS | `(base) website 08:15` | UNRESOLVED / AVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | Market-sensitive: released at 7:00 (practice, not guarantee; H7 60 min -> AVAILABLE). Standard: 9:30 -> UNAVAILABLE. |
| UK_ONS | `web:1045` | UNRESOLVED / AVAILABLE (MS) (2); UNRESOLVED / AVAILABLE (std) (2) | After either release time + 60 min (H7). |
| UK_ONS | `pre:prev1600:internal` | UNAVAILABLE / UNAVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | Pre-release access removed except exceptional cases (none published here): no earlier than public release. |
| UK_ONS | `route:ons_prerelease:0815` | UNRESOLVED / AVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | As for the website: market-sensitive available after 7:00 (+H7); standard not before 9:30. |

## Readings worth a second look

1. **Federal Register desk, strict regime.** 'As soon after 8:45 a.m. as possible' is read as no guarantee, so strict is UNRESOLVED even late in the day. The alternative is treating 'at 8:45' (index page) as a guarantee.
2. **USDA lockup, internal use at 10:00.** UNRESOLVED because the FAQ gives no time at which analysts hold the data. The alternative is AVAILABLE ('During lockup, NASS shares ... production data').
3. **DBT pre-release inside the 24 h window.** UNRESOLVED: 'a maximum of 24 hours' caps access but does not grant it. The alternative is AVAILABLE for a listed recipient.
4. **Purposes.** USDA and DBT restrictions cover trading and publication only (communications blocked; no personal gain; no disclosure). Internal review is permitted.
5. **ONS pre-release.** Read as 'no earlier than public release' because no exceptional grant is published for these records.
6. **'The day before publication' = the previous Federal business day.** The pages say documents go on file at 8:45 a.m. 'the day before publication' and 'for publication in the next day's Federal Register', and that a new set appears 'on every Federal business day'. We read 'day before' as the previous Federal business day, so a Monday document goes on the desk on Friday, and the 28 Dec 2026 and 19 Jan 2027 documents on 24 Dec and 15 Jan. Three of the four FR records and every `pi:cal1000` item depend on this reading.

Reply with 'labels checked' (no changes) or the templates to change.

## Evidence type of the debatable rules (added 2026-12-19, D-036; labels unchanged)

The user checked the labels above on 2026-12-18. This section only classifies what each debatable rule rests on: an explicit statement, a modelling convention, or our interpretation.

| Rule | Items | Rests on |
|---|---|---|
| USDA lockup: no trading decision before noon (`purpose:trading_decision:1000`) | 3 | Interpretation: the FAQ says communications are blocked until release; we read that as also barring trading decisions. |
| DBT: no trading decision inside the pre-release window (`purpose:trading_decision:prev1500`) | 3 | Interpretation: the policy forbids using access 'for personal gain'; we read any trading decision as covered. |
| ONS pre-release, market-sensitive records, 08:15 (`route:ons_prerelease:0815`, MS) | 2 | Interpretation: pre-release access is withdrawn; we read the route as delivering at the public release time. |
| USDA and DBT: no publication before release (`purpose:publication:*`) | 6 | Explicit: communications blocked / no disclosure before release. |
| DBT website at 09:00 and 15:00 the day before; ONS website at 06:50; ONS standard records at 08:15 | 14 | Convention: a stated usual release time is a lower bound ('normally at 9:30am', 'releasing at 7:00am'). |
| USDA website before noon (`web:1155`, `route:usda_wasde_website:1000`), Federal Register desk before 8:45 (`pi:pb0830`) | 10 | Explicit: a stated release or filing time ('released at 12:00 noon', 'at 8:45 a.m.'). |

The paper reports results with the 8 interpreted items removed and with the 14 convention-based strict negatives rescored as UNRESOLVED (`experiments/analysis/robustness_analysis.py`, `experiments/analysis/transfer_analysis.py`).
