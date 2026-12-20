# Transfer pair adjudication (ROADMAP_V3 02, 03)

26 route/purpose pairs from the transfer split (52 questions; 14 route, 12 purpose). Built by `scripts/make_pair_adjudication_sheet.py`.

- `sheet.csv`: blind. Questions, query fields and the documents to read (snapshots in `data/transfer_documents/`). No labels.
- `key.csv`: current strict/practical labels, factorised labels, and the A3c flag `purpose_silent_flag` (the permission label rests on embargo wording that names no purpose). Do not open before finishing the sheet. It also holds `evidence_kind_draft` (ROADMAP_V4 P0.2a, rule-based DRAFT from the cited passage: explicit / purpose_silent / inferred_permit / no_policy; `scripts/make_purpose_evidence_draft.py`). `purpose_ambiguity_subset.json` lists the purpose pairs where neither member's permission rests on an explicit statement (draft: all 12); they are reported separately and not relabelled. Your adjudication of the evidence kind replaces the draft.

Instructions for each annotator (independently, without the key):
1. Answer strict and practical (AVAILABLE / UNAVAILABLE / UNRESOLVED) under the conventions in the paper's method section and the named assumptions H6-H8.
2. Give access, permission and validity (YES / NO / UNKNOWN / NOT_REQUIRED).
3. For access and permission, classify the evidence: explicit (the documentation states it), assumption (a named practical assumption), interpretation (a reading the text does not state). Paste the passage you relied on.
4. Disagreements with the key, or between annotators, go to adjudication; the adjudicated label, its evidence type and the reason are recorded, and changes from the original labels are reported (item 05).

The agent prepares sheets and scores agreement; it never writes or changes a label.
