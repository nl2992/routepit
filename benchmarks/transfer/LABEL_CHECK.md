# Transfer split: label check (STOP gate, D-027)

95 items, 14 records, 4 providers. Labels come from hand-built contracts run through the resolver. Every item with the same template gets its label from the same rule, so checking the rules below checks all 95. Item-level labels are in `cases.jsonl`.

**Strict** = documented guarantees only (conditional on the anchor clock and permissive-default conventions). **Practical** = strict plus these assumptions, fixed before any system runs:

- **H6**: A pre-announced public release time that is part of the record (its anchor clock) is met within 5 min: available in [anchor, anchor + 5 min]
- **H7**: When a contract gives a route a lower bound (a clock time the route posts or releases at, 'normally at', or 'as soon after ... as possible'), the record is available on that route within 60 min of that bound. Contracts without a route lower bound gain nothing
- **H8**: A recipient whose documented access starts before the public release holds the record no later than the public release: available by anchor + 5 min

Documents: `data/transfer_documents/` (snapshotted 2026-12-18). Federal Register: archives.gov public-inspection pages. USDA: WASDE FAQ (lockup) and WASDE page (2026 dates). DBT: release practice policy (24 h pre-release, 9:30). ONS: release practice policy (9:30 / 7:00, pre-release removed).

| Provider | Template | Draft labels strict / practical (n) | Rule |
|---|---|---|---|
| FEDREG | `pi:pb0830` | UNAVAILABLE / UNAVAILABLE (4) | Before 8:45 on the filing day: not yet on the desk. |
| FEDREG | `pi:pb1000` | UNRESOLVED / AVAILABLE (4) | List posted 'as soon after 8:45 a.m. as possible' (no guarantee: strict unresolved); H7 gives 60 min, so by 9:45. |
| FEDREG | `pi:pb1600` | UNRESOLVED / AVAILABLE (4) | Same as 10:00, later in the day. |
| FEDREG | `off:pb1600` | UNAVAILABLE / UNAVAILABLE (4) | Official edition appears on the publication date; day before = not yet. |
| FEDREG | `off:d1200` | UNRESOLVED / UNRESOLVED (4) | Publication date known, time of day not documented: strict and practical unresolved (no assumption). |
| FEDREG | `off:d+1_0900` | AVAILABLE / AVAILABLE (4) | Day after publication: available. |
| FEDREG | `pi:cal1000` | UNRESOLVED / AVAILABLE (3) | Calendar day before publication is a weekend/holiday; the document went on the desk the previous Federal business day. |
| USDA | `web:1155` | UNAVAILABLE / UNAVAILABLE (3) | Public release at 12:00 ET. |
| USDA | `web:1210` | UNRESOLVED / AVAILABLE (3) | 'Released at 12:00 noon' is not a guarantee (strict unresolved); H6 gives 5 min. |
| USDA | `web:1000:trading` | UNAVAILABLE / UNAVAILABLE (3) | Public website before noon: not released. |
| USDA | `lock:1000:internal` | UNRESOLVED / UNRESOLVED (3) | Analysts are in the lockup from the morning; the doc gives no time they hold the data. Internal use not restricted. Unresolved. |
| USDA | `lock:1000:trading` | UNAVAILABLE / UNAVAILABLE (3) | Communications blocked until release: no external use before noon. |
| USDA | `lock:1000:publication` | UNAVAILABLE / UNAVAILABLE (3) | Same, publication. |
| USDA | `lock:prev1600:internal` | UNAVAILABLE / UNAVAILABLE (3) | Lockup starts on the morning of release; day before = no access. |
| USDA | `lock:1230:trading` | UNRESOLVED / AVAILABLE (3) | Lockup lifted at release; H8 says participants hold it by release + 5 min. |
| UK_DBT | `web:0900` | UNAVAILABLE / UNAVAILABLE (3) | Release normally 9:30. |
| UK_DBT | `web:0940` | UNRESOLVED / AVAILABLE (3) | 'Normally occurs at 9:30am' (strict unresolved); H6 5 min. |
| UK_DBT | `web:prev1500` | UNAVAILABLE / UNAVAILABLE (3) | Day before release. |
| UK_DBT | `pre:prev0900:internal` | UNAVAILABLE / UNAVAILABLE (3) | 25.5 h before release: outside the 24-hour maximum. |
| UK_DBT | `pre:prev1500:internal` | UNRESOLVED / UNRESOLVED (3) | Inside the 24-hour window, but access is 'a maximum of' 24 h, not guaranteed: unresolved. |
| UK_DBT | `pre:prev1500:trading` | UNAVAILABLE / UNAVAILABLE (3) | Pre-release recipients must not use access for personal gain: embargoed. |
| UK_DBT | `pre:prev1500:publication` | UNAVAILABLE / UNAVAILABLE (3) | Must not disclose before release: embargoed. |
| UK_DBT | `pre:0940:trading` | UNRESOLVED / AVAILABLE (3) | After public release embargo ends; H8 holds access by release + 5 min. |
| UK_ONS | `web:0650` | UNAVAILABLE / UNAVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | Before 7:00 (market-sensitive) or 9:30 (standard). |
| UK_ONS | `web:0815` | UNRESOLVED / AVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | Market-sensitive: released at 7:00 (practice, not guarantee; H7 60 min -> AVAILABLE). Standard: 9:30 -> UNAVAILABLE. |
| UK_ONS | `web:1045` | UNRESOLVED / AVAILABLE (MS) (2); UNRESOLVED / AVAILABLE (std) (2) | After either release time + 60 min (H7). |
| UK_ONS | `pre:prev1600:internal` | UNAVAILABLE / UNAVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | Pre-release access removed except exceptional cases (none here): no earlier than public release. |
| UK_ONS | `pre:0815:internal` | UNRESOLVED / AVAILABLE (MS) (2); UNAVAILABLE / UNAVAILABLE (std) (2) | As for the website: market-sensitive available after 7:00 (+H7); standard not before 9:30. |

## Things worth a second look

1. **Federal Register desk, strict regime.** 'As soon after 8:45 a.m. as possible' is read as no guarantee, so strict is UNRESOLVED even late in the day. The alternative is treating 'at 8:45' (index page) as a guarantee.
2. **USDA lockup, internal use at 10:00.** UNRESOLVED because the FAQ gives no time at which analysts hold the data. The alternative is AVAILABLE ('during lockup NASS shares production data').
3. **DBT pre-release inside the 24 h window.** UNRESOLVED: 'a maximum of 24 hours' caps access but does not grant it. The alternative is AVAILABLE for a listed recipient.
4. **Purposes.** USDA and DBT embargoes cover trading and publication only (communications blocked; no personal gain; no disclosure). Internal review is permitted.
5. **ONS pre-release.** Read as 'no earlier than public release' because no exceptional grant is published for these records.

Reply with 'labels checked' (no changes) or the templates to change.
