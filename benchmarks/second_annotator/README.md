# Second-annotator check (blind)

Fill `label_<regime>` in `sheet.csv` for the regimes listed in `regimes` (AVAILABLE / UNAVAILABLE / UNRESOLVED) and your initials in `annotator`. Do not open `key.csv` or the cases files.
Rules: `docs/pilot_protocol.md` (strict / practical, assumptions in each split's `assumptions.json`); for perturb sets use only the text in `benchmarks/<split>/docs/<documents>.txt`; for the transfer split use the snapshots in `data/transfer_documents/`.
Then run `python scripts/score_agreement.py`.
