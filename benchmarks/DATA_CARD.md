# RoutePIT data card

RoutePIT asks whether a record could be used at a decision time, given the access route, the recipient and the purpose. Each item has a gold answer of AVAILABLE, UNAVAILABLE or UNRESOLVED. Gold answers come from public data documentation read by a person. No model output was ever used as gold.

## Splits

| Split | Items | Base cases | Labels | Sources | Role |
|---|---|---|---|---|---|
| `pilot` | 181 | 30 | strict, practical | SEC, BLS, BEA, FRED/ALFRED | in-domain; the rule lexicon was written from these documents |
| `heldout` | 86 | 14 | strict, practical | Census, Treasury TIC and Fiscal Data, Eurostat, Alpha Vantage | documentation-disjoint; no rule or prompt was written from these documents |
| `perturb` | 120 | 10 | doc | synthetic providers (author-written) | documentation pairs that differ in one stated fact; development data for compiler v1 |
| `perturb2` | 110 | 10 | doc | synthetic providers (author-written) | the same design, written after compiler v1 was frozen |
| `transfer` | 95 | 14 | strict, practical | Federal Register, USDA, UK DBT, UK ONS | real documentation collected after both compilers were frozen |

Total: 592 items.

Each `cases.jsonl` line holds the record, the query (route, recipient, purpose, view mode, cutoff, version), a natural-language question, the gold labels, `base_id` and `variant_dim`. Items that share a `base_id` form counterfactual pairs. Most change one field; of the 55 pilot route pairs, 20 also change the recipient and 10 the recipient and purpose, because the route determines who receives the data and on what terms. `assumptions.json` lists the named assumptions that the practical regime adds. Perturbation splits also include `pairs.jsonl`, `templates.json` and the documents themselves in `docs/`.

## Label regimes

- **strict**: documented guarantees only. This rests on three modelling conventions: a route with no applicable policy is permitted; each source has an anchor clock; and a stated usual release time is a lower bound but not an upper bound.
- **practical**: strict plus the named assumptions of each split (A1 to A6 for the pilot, H1 to H5 for held-out, H6 to H8 for transfer).
- **doc** (perturbation splits): strict reading of the single synthetic document.

Three transfer readings (8 items) go beyond what the text states outright, and 14 strict transfer negatives rest only on a usual release time (a modelling convention). `benchmarks/transfer/LABEL_CHECK.md` classifies each debatable rule as explicit, convention or interpretation, and the paper's appendix lists the items. `experiments/analysis/robustness_analysis.py` reports results without the 8 items (87-item comparison) and `experiments/analysis/transfer_analysis.py` with the 14 rescored; the 95-item results use the provisional labels as checked.

## Annotation

All labels were drafted by the authors and checked item by item by one annotator, with no changes made. The checks were recorded on 2026-12-18 in `docs/decision_log.md`, D-013, D-023 and D-028. A second annotator labelled a blind 119-item sample (20% of each split) in `second_annotator/sheet.csv`: Cohen's kappa against the released labels is 0.65 strict, 0.85 practical and 1.00 on document-only labels. The same annotator labelled the 52 transfer pair items in `pair_adjudication/sheet.csv` (0.92 strict, 0.87 practical). `scripts/score_agreement.py` and `scripts/score_pair_agreement.py` reproduce these figures. Disagreements are not yet adjudicated.

## Documentation snapshots

Snapshots were fetched between 2026-12-17 and 2026-12-18. Every page is stored under its SHA-256 hash with a `manifest.jsonl` entry giving the URL, the retrieval time and the HTTP status:

- `data/raw_documents/`: pilot sources, 22 manifest entries
- `data/heldout_documents/`: held-out sources, 14 entries
- `data/transfer_documents/`: transfer sources, 10 entries, including the failed and excluded fetches named in `data/transfer_sources.yaml`

Redistribution follows each provider's terms.

- **Shipped as files.** US federal pages (SEC, BLS, BEA, USGS, Census, Treasury and Fiscal Data, Federal Register, USDA, EIA) are works of the US government. UK DBT and ONS pages are published under the Open Government Licence v3.0, which requires attribution. Eurostat pages allow reuse with acknowledgement of the source.
- **Shipped as URL and hash only.** FRED/ALFRED pages (Federal Reserve Bank of St. Louis) and Alpha Vantage pages carry their own terms. The anonymous supplement leaves out their files. `scripts/fetch_missing_docs.py` fetches them again and checks the hash; a page that has changed since the snapshot will fail the check.
- **Series data.** FRED's terms require the St. Louis Fed's written permission to redistribute data downloaded from FRED or ALFRED, including series that BLS and BEA first published. The 16 ALFRED vintage CSVs in `data/observed_events/alfred/` are therefore left out of the anonymous supplement, and `scripts/fetch_missing_docs.py` fetches them again. The pilot items keep two published figures per FRED record (the first and the revised value), which are official BLS and BEA numbers that the labels do not depend on. FRED's terms also bar using its data to train machine-learning systems; RoutePIT uses none of it for training. Cite as: Source: BLS and BEA via ALFRED, Federal Reserve Bank of St. Louis.

## Intended use and limits

- **Intended use:** a diagnostic benchmark of whether a system reads availability, route, recipient and purpose conditions out of documentation, and of its false-safe rate, meaning AVAILABLE when the gold answer is not.
- **Out of scope:** it is not legal or compliance advice, and it does not certify any production data pipeline.
- **Limits:**
  - The real-documentation splits are small (30, 14 and 14 base cases).
  - The perturbation documents were written by the authors, who knew the contract format.
  - Availability through paid or restricted routes is inferred from public policy only.

## Licence

Code: MIT (`LICENSE`). Benchmark items, labels and synthetic documents: CC BY 4.0 (`benchmarks/LICENSE`). Third-party snapshots keep their providers' terms, listed above.
