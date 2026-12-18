# Decision log

## D-001 (2026-12-17) Repository created
Private repo `nl2992/routepit`, matching the other ACL-27 research repos. Plan v1.0 stored in `docs/research_plan_v1.md`.

## D-002 (2026-12-17) DataTime baseline
DataTime (named as RoutePIT's predecessor) is not present in `ACL-27/` or in the user's GitHub repo list. Its contents are not invented here. Until the user points to it, the "DataTime-style" baseline is a **route-agnostic temporal contract** defined in this repo: the same schema with `route`, `recipient`, `policy` and interval uncertainty collapsed to one availability timestamp plus precision. Open question logged in `EXPERIMENT_TRACKER.md`.

## D-003 (2026-12-17) Authorisation status
No standing authorisation for LLM runs on routepit yet (grants for other repos do not transfer). Items 1–6 and 9 need no LLM calls. LLM stages wait for a declaration and the user's OK.

## D-004 (2026-12-17) Novelty verification (item 1b)
N1–N5, S1–S3 verified against arXiv / sec.gov pages (see NOVELTY_DOSSIER.md). Two corrections to the plan: BuySideFlow tasks are Chinese-language; LAF is a type-and-effect system. N6 (Run EDGAR Run) not yet located; do not cite until found.
