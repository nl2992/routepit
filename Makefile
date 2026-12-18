.PHONY: install test schema-check

install:
	uv sync

test:
	uv run pytest -q

schema-check:
	uv run python -c "import json,jsonschema; jsonschema.Draft202012Validator.check_schema(json.load(open('schemas/temporal_contract.schema.json')))"
