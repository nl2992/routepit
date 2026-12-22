# RoutePIT

**A diagnostic benchmark for route-conditioned point-in-time semantics in data documentation.**

Most point-in-time pipelines store one availability timestamp per record. RoutePIT treats availability as a relation over the record version, the access route, the recipient, the purpose and the decision time. The meaning of each condition has to be read from the provider's documentation. A three-valued resolver turns a typed temporal contract into `AVAILABLE`, `UNAVAILABLE` or `UNRESOLVED`.

Paper: `paper/main.tex`, an ACL/EMNLP long paper, under review. Data card: `benchmarks/DATA_CARD.md`.

## What is here
- `benchmarks/`: five splits with 592 items in total (pilot, heldout, perturb, perturb2, transfer), the named assumptions for each split, and the second annotator's labels on a 119-item sample.
- `data/`: hashed snapshots of provider documentation, each with a `manifest.jsonl` giving the URL, the retrieval time and the SHA-256.
- `src/routepit/`:
  - `contract.py`: the contract schema, frozen at v1.
  - `resolution/resolver.py`: the strong-Kleene resolver.
  - `compilation/`: the rule compiler (frozen lexicon) and the LLM compiler converters, v0 and v1.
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
This re-scores every split's baselines and all analyses from the committed predictions. The output matches the committed `results_*.json` files value for value.

To re-run a model stage, use a runner with `--systems compiler|qa`, a hard `--max-calls` cap, and either the default model (gpt-6-luna through the Codex CLI) or `--model ollama:qwen3:8b` (a local Ollama server).

## Documentation snapshots that are not redistributed
FRED/ALFRED and Alpha Vantage pages carry their own terms, so a public release ships them as URL and hash only. To fetch them and check the hashes:
```
python scripts/fetch_missing_docs.py
```

## Second annotator
`benchmarks/second_annotator/sheet.csv` holds the second annotator's labels; `python scripts/score_agreement.py` scores them against `key.csv`.

## Licence
Code: MIT (`LICENSE`). Benchmark items and synthetic documents: CC BY 4.0 (`benchmarks/LICENSE`). Third-party documentation snapshots keep their providers' terms (`benchmarks/DATA_CARD.md`).
