.PHONY: install test schema-check reproduce

install:
	uv sync

test:
	uv run pytest -q

schema-check:
	uv run python -c "import json,jsonschema; jsonschema.Draft202012Validator.check_schema(json.load(open('schemas/temporal_contract.schema.json')))"

# Re-score every reported table from the released predictions. Makes no model calls.
# Output must equal the committed results files value for value (only the hand-added
# `label_verification` note is not regenerated).
PY ?= uv run python
reproduce:
	$(PY) experiments/baselines/run_pilot_baselines.py
	$(PY) experiments/baselines/run_rule_compiler.py
	$(PY) experiments/heldout/run_heldout.py --systems base
	$(PY) experiments/perturb/run_perturb.py --systems base
	$(PY) experiments/perturb/run_perturb.py --systems base --set perturb2
	$(PY) experiments/transfer/run_transfer.py --systems base
	$(PY) experiments/analysis/null_contract.py
	$(PY) experiments/analysis/cluster_tests.py
	$(PY) experiments/analysis/transfer_analysis.py
	$(PY) experiments/analysis/second_family_analysis.py
	$(PY) experiments/analysis/robustness_analysis.py
	$(PY) experiments/analysis/weekly_window_diagnostic.py
	$(PY) experiments/analysis/pair_accuracy.py
