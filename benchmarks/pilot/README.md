# Pilot split

- `cases.jsonl`: 181 items over 30 base cases. Fields: `id`, `base_id`, `family`, `variant_dim` (null = base item), `origin`, `question`, `record`, `query` (route, recipient, purpose, view_mode, cutoff UTC), `scalar_ts` (what a single-timestamp pipeline would use), `labels.{strict,practical}`, `rationale`, `evidence_docs` (doc_id + sha256).
- `assumptions.json`: the practical-regime assumptions A1–A6.
- Rebuild: `uv run python scripts/build_pilot.py` (deterministic, given the snapshots).

Labels were drafted from rules and checked item by item by one annotator (`docs/pilot_protocol.md`; sheet `annotation_sheet.csv`); a second annotator labelled a 20% sample (`../second_annotator/`).
