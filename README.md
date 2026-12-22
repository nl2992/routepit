# RoutePIT

**A diagnostic benchmark for route-conditioned point-in-time semantics in data documentation.**

Most point-in-time pipelines store one availability timestamp per record. RoutePIT treats availability as a relation over the record version, the access route, the recipient, the purpose and the decision time. The meaning of each condition has to be read from the provider's documentation. A three-valued resolver turns a typed temporal contract into `AVAILABLE`, `UNAVAILABLE` or `UNRESOLVED`.

Paper: `paper/main.tex`, an ACL/EMNLP long paper, under review. Data card: `benchmarks/DATA_CARD.md`.

## What is here
- `benchmarks/`: six splits with 718 items in total (pilot 181, heldout 86, perturb 120, perturb2 110, transfer 95, modality 126), the named assumptions for each split, the second annotator's labels on a 119-item sample and the 52 transfer pair items, and the adjudication sheet for their disagreements (`adjudication/`).
- `data/`: hashed snapshots of provider documentation, each with a `manifest.jsonl` giving the URL, the retrieval time and the SHA-256.
- `src/routepit/`:
  - `contract.py`: the v1 contract schema (frozen).
  - `resolution/resolver.py`: the strong-Kleene resolver.
  - `compilation/`: the rule compiler (frozen lexicon) and the v0 and v1 LLM compiler converters.
  - `v2/`: the v2 contract (`contract_v2.py`, typed timing modalities and scoped policies), temporal language (`temporal.py`), prompts (`prompts_v2.py`), reply converter (`compiler_v2.py`), verifier (`verify.py`) and resolver (`resolver_v2.py`).
  - `llm/`: the frozen prompts and the model clients.
  - `evaluation/metrics.py`
- `experiments/`: one runner per split, plus analysis scripts. Every reported run's predictions are committed as `preds_*.json` and its compiled contracts as `specs_*.json`.
- `docs/`: problem definition, temporal ontology, annotation protocol (`pilot_protocol.md`).

## Setup
```
uv sync
uv run pytest
```

## Reproduce the tables without model calls
```
make reproduce
```
This re-scores the v0/v1 baselines and analyses from the committed predictions. The v2 runs are in `experiments/v2/`, with their predictions, contracts and `results_*.json` committed. The output matches the committed `results_*.json` files value for value.

To re-run a model stage, use a runner with `--systems compiler|qa`, a hard `--max-calls` cap, and either the default model (gpt-6-luna through the Codex CLI) or `--model ollama:qwen3:8b` (a local Ollama server).

## Documentation snapshots that are not redistributed
FRED/ALFRED and Alpha Vantage pages carry their own terms, so a public release ships them as URL and hash only. To fetch them and check the hashes:
```
python scripts/fetch_missing_docs.py
```

## Second annotator
`benchmarks/second_annotator/sheet.csv` and `benchmarks/pair_adjudication/sheet.csv` hold the second annotator's labels; `python scripts/score_agreement.py` and `python scripts/score_pair_agreement.py` score them against `key.csv`. `python scripts/make_adjudication_sheet.py` lists the disagreements in `benchmarks/adjudication/sheet.csv`.

## Licence
Code: MIT (`LICENSE`). Benchmark items and synthetic documents: CC BY 4.0 (`benchmarks/LICENSE`). Third-party documentation snapshots keep their providers' terms (`benchmarks/DATA_CARD.md`).
