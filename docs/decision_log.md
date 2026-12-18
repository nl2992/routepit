# Decision log

## D-001 (2026-12-17) Repository created
Private repo `nl2992/routepit`, matching the other ACL-27 research repos. Plan v1.0 stored in `docs/research_plan_v1.md`.

## D-002 (2026-12-17) DataTime baseline
DataTime (named as RoutePIT's predecessor) is not present in `ACL-27/` or in the user's GitHub repo list. Its contents are not invented here. Until the user points to it, the "DataTime-style" baseline is a **route-agnostic temporal contract** defined in this repo: the same schema with `route`, `recipient`, `policy` and interval uncertainty collapsed to one availability timestamp plus precision. Open question logged in `EXPERIMENT_TRACKER.md`.

## D-003 (2026-12-17) Authorisation status
No standing authorisation for LLM runs on routepit yet (grants for other repos do not transfer). Items 1–6 and 9 need no LLM calls. LLM stages wait for a declaration and the user's OK.

## D-004 (2026-12-17) Novelty verification (item 1b)
N1–N5, S1–S3 verified against arXiv / sec.gov pages (see NOVELTY_DOSSIER.md). Two corrections to the plan: BuySideFlow tasks are Chinese-language; LAF is a type-and-effect system. N6 (Run EDGAR Run) not yet located; do not cite until found.

## D-005 (2026-12-17) Realistic standards (user: "be realistic and don't set crazy standards")
Pilot (E0) is a directional feasibility check, not a significance test; 30 cases cannot carry that.
- **Pilot GO** if: (a) ≥ 15% of route/recipient swaps change the gold answer; (b) RoutePIT is at least as good as the route-agnostic baseline overall and lower on false-safe decisions (direction, with bootstrap CI reported but not required to exclude 0). Anything weaker → "revise" (narrow scope, e.g. SEC + ALFRED only), not kill. Kill only if swaps essentially never change the answer (< 5%).
- Statistical claims (CIs excluding 0, McNemar, multiple-comparison correction) are required for the **full benchmark** only.
- **Annotation**: agent drafts labels + evidence spans; the user (or one human) verifies all pilot labels; a second human double-labels a ≥ 20% subset for agreement. Full two-annotator + adjudication only for the paper's test split.
- Benchmark size: 200–300 tasks is an acceptable paper target (plan said 400–600); fixtures scale with variants, not a fixed 1,500.
- Downstream (E7) and USGS (E6) are nice-to-have: keep one of each small; drop before compromising the core E1–E3.
Supersedes the stricter thresholds in plan §11 and pilot_protocol.md.

## D-006 (2026-12-17) Snapshot store
Raw documents are content-addressed and committed byte-exact (`.gitattributes`: `-text`). Manifest is append-only; the `bls_release_policy` row points to a deleted file (bls.gov/bls/pss.htm turned out to be a privacy page, not a release policy) and is ignored. The USGS provisional-data statement returns 403 to the generic snapshot client; its text was read via browser fetch only.
