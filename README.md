# RoutePIT

**Route-conditioned point-in-time semantics from natural-language data documentation.**

When was a piece of information actually accessible, through which distribution channel, to which recipient, and under what conditions could it be used?

Most point-in-time (PIT) pipelines store one `ts_available` per record. RoutePIT treats availability as a relation over record version, access route, recipient profile, purpose and decision time, compiled from official documentation with evidence spans and explicit uncertainty, and resolved to `AVAILABLE`, `UNAVAILABLE` or `UNRESOLVED`.

Target venue: ACL / EMNLP main. Status: **Phase 0 (definition and novelty audit)**. Nothing here is a result yet.

## Layout
- `docs/research_plan_v1.md` — the plan (source of truth)
- `docs/problem_definition.md`, `docs/temporal_ontology.md`, `docs/pilot_protocol.md` — specification
- `schemas/temporal_contract.schema.json` — contract schema v1 (frozen 2026-12-17)
- `EXPERIMENT_TRACKER.md` — checklist driving the work loop
- `NOVELTY_DOSSIER.md` — prior work and claims still to verify
- `src/routepit/` — ingestion, extraction, compilation, resolution, verification, repair, adapters
- `data/`, `benchmarks/`, `experiments/`, `paper/`

## Setup
```
uv sync
uv run pytest
```

Rules for agents working in this repo are in `AGENTS.md`.
