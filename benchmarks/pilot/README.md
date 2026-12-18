# E0 pilot (DRAFT)

- `cases.jsonl`: 181 items over 30 base cases. Fields: `id`, `base_id`, `family`, `variant_dim` (null = base item), `origin`, `question`, `record`, `query` (route, recipient, purpose, view_mode, cutoff UTC), `scalar_ts` (what a single-timestamp pipeline would use), `labels.{strict,practical}`, `rationale`, `evidence_docs` (doc_id + sha256).
- `assumptions.json`: the practical-regime assumptions A1–A6 (decision_log D-007).
- Rebuild: `uv run python scripts/build_pilot.py` (deterministic, given the snapshots).

**Every label is `DRAFT - needs human verification`.** Verification protocol: `docs/pilot_protocol.md` (one human checks all base items and the rules; a second human checks ≥ 20%). The verification sheet is `annotation_sheet.csv`.
