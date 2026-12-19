"""Template-level label-check sheet for the transfer split (STOP-E, D-027)."""
import json
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "benchmarks/transfer"

WHY = {
    "FEDREG": {
        "pi:pb0830": "Before 8:45 on the filing day (previous Federal business day): not yet on the desk.",
        "pi:pb1000": "List posted 'as soon after 8:45 a.m. as possible' (no guarantee: strict unresolved); H7 gives 60 min, so by 9:45.",
        "(base) desk, filing day 16:00": "Same as 10:00, later in the day. Swap partner: official edition at the same time.",
        "pi:cal1000": "Calendar day before publication is a weekend or holiday; the document went on the desk the previous Federal business day.",
        "route:fr_official_edition:pb1600": "Official edition appears on the publication date; filing day = not yet.",
        "off:d1200": "Publication date known, time of day not documented: strict and practical unresolved (no assumption).",
        "off:d+1_0900": "Day after publication: available.",
    },
    "USDA": {
        "web:1155": "Public release at 12:00 ET.",
        "web:1210": "'Released at 12:00 noon' is not a guarantee (strict unresolved); H6 gives 5 min.",
        "route:usda_wasde_website:1000": "Public website before noon: not released.",
        "(base) lockup, 10:00, internal review": "Analysts are in the lockup from the morning; the FAQ gives no time at which they hold the data. Internal use is not restricted. Unresolved.",
        "purpose:trading_decision:1000": "Communications blocked until release: no external use before noon.",
        "purpose:publication:1000": "Same, publication.",
        "lock:prev1600:internal": "Lockup starts on the morning of release; day before = no access.",
        "lock:1230:trading": "Lockup lifted at release; H8: participants hold it by release + 5 min.",
    },
    "UK_DBT": {
        "web:0900": "Release normally 9:30.",
        "web:0940": "'Normally occurs at 9:30am' (strict unresolved); H6 5 min.",
        "route:dbt_website:prev1500": "Public route, day before release.",
        "pre:prev0900:internal": "24.5 h before release: outside the 24-hour maximum.",
        "(base) pre-release, day before 15:00, internal review": "Inside the 24-hour window, but access is 'a maximum of' 24 h, not a grant: unresolved.",
        "purpose:trading_decision:prev1500": "Recipients must not use access for personal gain: embargoed.",
        "purpose:publication:prev1500": "Must not disclose before release: embargoed.",
        "pre:0940:trading": "After public release the embargo ends; H8 holds access by release + 5 min.",
    },
    "UK_ONS": {
        "web:0650": "Before 7:00 (market-sensitive) or 9:30 (standard).",
        "(base) website 08:15": "Market-sensitive: released at 7:00 (practice, not guarantee; H7 60 min -> AVAILABLE). Standard: 9:30 -> UNAVAILABLE.",
        "web:1045": "After either release time + 60 min (H7).",
        "pre:prev1600:internal": "Pre-release access removed except exceptional cases (none published here): no earlier than public release.",
        "route:ons_prerelease:0815": "As for the website: market-sensitive available after 7:00 (+H7); standard not before 9:30.",
    },
}
BASE_NAME = {"FEDREG": "(base) desk, filing day 16:00", "USDA": "(base) lockup, 10:00, internal review",
             "UK_DBT": "(base) pre-release, day before 15:00, internal review", "UK_ONS": "(base) website 08:15"}

items = [json.loads(l) for l in (OUT / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
rows = OrderedDict()
for i in items:
    fam = i["family"]
    v = i["variant_dim"] or BASE_NAME[fam]
    extra = (" (MS)" if i["record"]["market_sensitive"] else " (std)") if fam == "UK_ONS" else ""
    key = (i["labels"]["strict"], i["labels"]["practical"], extra)
    rows.setdefault((fam, v), {}).setdefault(key, 0)
    rows[(fam, v)][key] += 1
asm = json.loads((OUT / "assumptions.json").read_text(encoding="utf-8"))
out = ["# Transfer split: label check (STOP-E, D-027)", "",
       f"{len(items)} items, {len({i['base_id'] for i in items})} records, 4 providers. Labels come from hand-built contracts run through the resolver. "
       "Every item with the same template gets its label from the same rule, so checking the rules below checks all items. Item-level labels are in `cases.jsonl`.", "",
       "**Strict** = documented guarantees only, conditional on three modelling conventions: permissive default (no applicable restriction means permitted), the anchor clock (a publication anchor bounds public routes from below), and a stated usual release time as a lower bound but not an upper bound. "
       "**Practical** = strict plus these assumptions, fixed before any system runs:", ""]
out += [f"- **{k}**: {v}" for k, v in asm.items()]
out += ["", "Documents: `data/transfer_documents/` (snapshotted 2026-12-18). Federal Register: archives.gov public-inspection pages. "
        "USDA: WASDE FAQ (lockup) and WASDE page (2026 dates). DBT: release practice policy (24 h pre-release, 9:30). "
        "ONS: release practice policy (9:30 / 7:00, pre-release removed). Record dates are synthetic except USDA.", "",
        "| Provider | Template | Draft labels strict / practical (n) | Rule |", "|---|---|---|---|"]
for (fam, v), labs in rows.items():
    s = "; ".join(f"{a} / {b}{e} ({n})" for (a, b, e), n in labs.items())
    out.append(f"| {fam} | `{v}` | {s} | {WHY[fam][v]} |")
out += ["", "## Readings worth a second look", "",
        "1. **Federal Register desk, strict regime.** 'As soon after 8:45 a.m. as possible' is read as no guarantee, so strict is UNRESOLVED even late in the day. The alternative is treating 'at 8:45' (index page) as a guarantee.",
        "2. **USDA lockup, internal use at 10:00.** UNRESOLVED because the FAQ gives no time at which analysts hold the data. The alternative is AVAILABLE ('During lockup, NASS shares ... production data').",
        "3. **DBT pre-release inside the 24 h window.** UNRESOLVED: 'a maximum of 24 hours' caps access but does not grant it. The alternative is AVAILABLE for a listed recipient.",
        "4. **Purposes.** USDA and DBT restrictions cover trading and publication only (communications blocked; no personal gain; no disclosure). Internal review is permitted.",
        "5. **ONS pre-release.** Read as 'no earlier than public release' because no exceptional grant is published for these records.",
        "6. **'The day before publication' = the previous Federal business day.** The pages say documents go on file at 8:45 a.m. 'the day before publication' and 'for publication in the next day's Federal Register', and that a new set appears 'on every Federal business day'. We read 'day before' as the previous Federal business day, so a Monday document goes on the desk on Friday, and the 28 Dec 2026 and 19 Jan 2027 documents on 24 Dec and 15 Jan. Three of the four FR records and every `pi:cal1000` item depend on this reading.",
        "", "Reply with 'labels checked' (no changes) or the templates to change."]
out += ["", "## Evidence type of the debatable rules (added 2026-12-19, D-036; labels unchanged)", "",
        "The user checked the labels above on 2026-12-18. This section only classifies what each debatable rule rests on: an explicit statement, a modelling convention, or our interpretation.", "",
        "| Rule | Items | Rests on |", "|---|---|---|",
        "| USDA lockup: no trading decision before noon (`purpose:trading_decision:1000`) | 3 | Interpretation: the FAQ says communications are blocked until release; we read that as also barring trading decisions. |",
        "| DBT: no trading decision inside the pre-release window (`purpose:trading_decision:prev1500`) | 3 | Interpretation: the policy forbids using access 'for personal gain'; we read any trading decision as covered. |",
        "| ONS pre-release, market-sensitive records, 08:15 (`route:ons_prerelease:0815`, MS) | 2 | Interpretation: pre-release access is withdrawn; we read the route as delivering at the public release time. |",
        "| USDA and DBT: no publication before release (`purpose:publication:*`) | 6 | Explicit: communications blocked / no disclosure before release. |",
        "| DBT website at 09:00 and 15:00 the day before; ONS website at 06:50; ONS standard records at 08:15 | 14 | Convention: a stated usual release time is a lower bound ('normally at 9:30am', 'releasing at 7:00am'). |",
        "| USDA website before noon (`web:1155`, `route:usda_wasde_website:1000`), Federal Register desk before 8:45 (`pi:pb0830`) | 10 | Explicit: a stated release or filing time ('released at 12:00 noon', 'at 8:45 a.m.'). |", "",
        "The paper reports results with the 8 interpreted items removed and with the 14 convention-based strict negatives rescored as UNRESOLVED (`experiments/analysis/robustness_analysis.py`, `experiments/analysis/transfer_analysis.py`)."]
(OUT / "LABEL_CHECK.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(rows), "templates")
