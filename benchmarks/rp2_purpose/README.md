# RP2: purpose and exception reasoning set (ROADMAP_V4 P1.2)

A dedicated evaluation of permission reasoning, kept apart from timing extraction. **Humans write and label every
item** (AGENTS.md: gold labels need humans). The agent supplies this schema, the blank sheet and the scorer
(`scripts/score_rp2.py`), and never drafts items or labels here.

## Categories (each item has exactly one)

| Category | What the documentation does |
|---|---|
| `explicit_publication_ban` | names publication / disclosure as prohibited before a time |
| `explicit_internal_restriction` | names internal use (briefing, preparation) as restricted |
| `universal_restriction` | prohibits every use (all purposes, wording says so) |
| `purpose_silent_restriction` | restricts access or use without naming any purpose |
| `recipient_exception` | general prohibition with an explicit exception for named recipients |
| `time_dependent_permission` | permission changes at a stated time (embargo lifts, licence starts) |
| `overlapping_permit_prohibit` | a permit and a prohibition both apply; the text states which prevails |
| `unsupported_nested_exception` | an exception to an exception, or a precedence the contract format cannot state (gold should be UNRESOLVED where the text leaves it open) |

Aim: at least 10 items per category, half of them in minimal pairs where only the purpose (or recipient) changes.
Documents come from providers outside every development split.

## Labels per item (two annotators, then adjudication)

- `access` (A), `permission` (P), `validity` (V): `YES` / `NO` / `UNKNOWN` (V may be `NOT_REQUIRED`)
- `final`: computed, never typed: U = A AND P AND V in strong Kleene logic (any NO -> UNAVAILABLE; all YES -> AVAILABLE; else UNRESOLVED; NOT_REQUIRED counts as YES)
- `evidence_kind_permission`: `explicit` / `inferred` / `assumption`; `evidence_quote_permission`: verbatim passage
- `ambiguous`: `yes` if an annotator thinks the text supports more than one permission reading; ambiguous items are reported separately

`sheet_template.csv` has one row per (item, annotator). `scripts/score_rp2.py --check sheet.csv` validates a filled sheet and computes
`final`; `scripts/score_rp2.py --score gold.jsonl preds.json` scores a system with the error decomposition below.

## Main endpoint

Permission accuracy (P correct) is reported separately from access accuracy (A correct). Every wrong final answer is assigned to
one class: `permission_only`, `access_only`, `validity_only`, or `multiple`. A system that improves overall accuracy while its
`permission_only` errors stay flat has not improved purpose reasoning.
