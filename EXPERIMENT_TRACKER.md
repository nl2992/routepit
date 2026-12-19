# RoutePIT experiment tracker (loop state file)

The `/loop` reads this file each iteration, takes the first unchecked item whose prerequisites are met, does it, ticks it, commits and pushes. Items marked **STOP** end the loop until the user responds.

## Phase 0 — Week 1: definition and novelty audit
- [x] 1. Create the routepit repository (README, pyproject, layout) — 2026-12-17
- [x] 1b. (2026-12-17; N6 Run EDGAR Run still unlocated) Verify competitor papers (arXiv 2607.04958, 2608.09988, 2611.12966, FinFIRST, BIRD-History), BuySideFlow numbers, SEC PDS 2027-01-01 transition; update NOVELTY_DOSSIER.md (VERIFIED / NOT FOUND / DIFFERS)
- [x] 1c. (2026-12-17; 16 snapshots in data/raw_documents/manifest.jsonl; BLS 'within seconds' + USGS telemetry latency not found, USGS statement 403s our client) Verify the SEC/BLS/BEA/FRED/USGS documentation claims in plan §1.1 and §3 against live pages; snapshot pages into `data/raw_documents/` with hashes
- [x] 2. (2026-12-17) Formal problem definition — refine `docs/problem_definition.md` with the verified sources
- [x] 3. (2026-12-17, schema v1 frozen) Freeze temporal contract schema — Pydantic models in `src/routepit/contract.py` matching `schemas/temporal_contract.schema.json`; tests
- [x] 4. (2026-12-17) Source registry — `docs/source_registry.md` + `data/source_registry.yaml` (route, view mode, recipient classes, evidence docs, policy versions)
- [x] 5. (2026-12-17; 30 bases, USGS deferred to E6 — D-008) Draft the first 30 pilot cases (10 SEC, 10 BLS/BEA, 10 FRED/ALFRED/USGS) — status DRAFT
- [x] 6. (2026-12-17; 181 items, two label regimes — D-007) Paired counterfactuals (route, recipient, cutoff, data version, policy version, precision) — label synthetic
- [x] 9. (2026-12-17; oracle resolver reproduces all 181 drafted labels) Deterministic evaluator + three-valued resolver (`src/routepit/resolution/`), tests incl. route-swap and FCR metrics
- [x] 7. (non-LLM 2026-12-17; LLM direct QA with/without docs 2026-12-18, D-011/D-012; 362 calls) (non-LLM part done 2026-12-17: scalar, filingDate scalar, route-agnostic — docs/results_pilot_draft.md) Baselines: timestamp heuristic, rule-based, route-agnostic contract (non-LLM first); LLM baselines (schema-only, direct, RAG) **need a declaration + user authorisation**
- [x] 8a. (2026-12-18; in-sample 0.97 practical acc; lexicon frozen — D-009) Rule-based compiler (documentation text -> contract, no LLM; E1 'rule-based parser' baseline)
- [x] 8b. (2026-12-18; paper/main.tex 4pp skeleton, verified bib; Figure 1 and humanizer pass 1 done) Paper skeleton: outline, related work from VERIFIED dossier entries only, method + benchmark sections (humanizer pass)
- [x] 8c. (2026-12-18; paper/figures/fig1_routes.pdf, answers computed by the resolver) Figure 1 (one filing, five routes, five availability intervals) in figures4papers style
- [x] 8d. (2026-12-18; 13 pages, guard test — D-010) Held-out documentation set for D-009: snapshot release/dissemination docs from new providers (Census, Treasury, ECB, Eurostat, one vendor API); store only, never use for rules
- [x] 8. (2026-12-18; LLM compiler 0.84–0.90 practical, false-safe 0, 27 calls — D-012) Contract compiler v0 (evidence extraction → typed contract) — LLM stages need a declaration
- [x] **STOP-A.** (2026-12-18; user attests all checked, no changes — D-013; second annotator still outstanding) **Human verification of the 30 drafted pilot cases** (one human verifies all, second on ≥20% subset; D-005) — user action
- [x] 10. (2026-12-18; labels unchanged, numbers stand) Run the pilot; compute RouteSwapAccuracy, FCR, baseline deltas vs §11 criteria
- [x] **STOP-B.** (2026-12-18; GO approved by user — D-014) **GO/NO-GO report to the user** (`docs/go_no_go_pilot.md`) — the loop ends here until GO

## Phase 1+ (only after GO)
Adapters (SEC, BLS, BEA, FRED/ALFRED, USGS) → full benchmark (400–600 tasks) → verifier/repair (E4) → ablations (E5) → generalisation (E6) → downstream (E7) → robustness (E8) → paper.
Concrete Phase 1 items (realistic scope, D-005; start only after the user says GO):
- [x] 11. (2026-12-18; 86 items, DRAFT labels — D-015) Documentation-disjoint split (E6/D-009): routes + drafted labels for the held-out providers (Census, Treasury TIC/Fiscal Data, Eurostat, Alpha Vantage), ~10 base cases; human check
- [x] 12. (2026-12-18; docs/results_phase1.md — D-018) Run frozen rules + frozen LLM compiler v0 on the split (declare cap first); decides paper framing
- [x] 13. (2026-12-18; closed by D-022: 497 items over four splits; second annotator still pending under STOP-C) In-domain growth to 200–300 tasks (more SEC filings, BLS/BEA releases, ALFRED vintages); second annotator on ≥ 20%
- [x] 14. (2026-12-18; v1 frozen D-019; perturb2 1.00/0.96 vs QA 0.51; over-certifies schedules on real docs — D-021) LLM compiler v1 (spec: clock-time windows, explicit time-of-day anchors, purpose-scoped embargoes; fixes FRED/date-only), frozen before scoring; separate version. Optional LLM compiler v1 prompt (FRED real-time fix), frozen before item 12's split is scored, reported as a separate version
- [x] 16. (2026-12-18; 120 items, 84 pairs; LLM compiler 0.68 vs QA 0.57 vs null 0.25 — D-017/D-018) Documentation-perturbation pairs (D-016): same record/query, doc text altered so gold flips; headline test for documentation reading; assumptions must not carry the perturbed fact
- [x] 17. (2026-12-18; user check, no changes — D-023) **STOP-C. Human check of held-out (86), perturbation (120) and perturb2 (110) draft labels** — user action
- [x] 18. (2026-12-18; perturb2 110 items — D-020/D-021; compiler vs QA p < 0.001) Grow perturbation set (more templates/records) so compiler vs QA can reach significance
- [x] 15. (2026-12-18: done; agreement deferred per D-024) (related work done with 5 newly verified refs; croushore/snodgrass verified; humanizer pass 2 done; remaining: agreement statistics and verified-label numbers after STOP-C) Paper: related work, benchmark section, full tables, /citation-audit, humanizer pass 2

## Open questions for the user
- Where does DataTime live (repo/path)? Until answered, the "DataTime-style" baseline is a route-agnostic contract defined inside routepit (`docs/decision_log.md` D-002).
- Standing authorisation for capped LLM runs on routepit?
- SEC User-Agent contact string; go-ahead for interval-censored endpoint polling.

- [-] 19. (DEFERRED 2026-12-18 by user, D-024; paper states single annotator as a limitation) **STOP-D. Second annotator (not the user, who checked all labels) fills benchmarks/second_annotator/sheet.csv (119 blind items incl. 19 transfer); then scripts/score_agreement.py fills the paper's agreement slot** — user action
- [x] 20. Real-documentation transfer split (D-026, D-027): 4 new providers, 95 items, DRAFT labels; runner `experiments/transfer/run_transfer.py`; no-model baselines run
- [x] 21. (done, D-028) **STOP-E. User checks transfer labels (`benchmarks/transfer/LABEL_CHECK.md`)** — user action
- [x] 22. (done, D-029) Declare T1-T3 (cap 145) and run frozen v0, v1, direct QA on the transfer split; report whatever comes out
- [x] 23. (done; numbers checked against raw files, no external audit call) Paper: transfer subsection, abstract/limitations update; re-run claim audit on changed numbers
- [x] 24. (done, D-032/D-033) Second model family: qwen3:8b via local Ollama on transfer + perturb set 2, 271/307 calls; paper updated
- [x] 25. (done 2026-12-18) Submission package: `benchmarks/DATA_CARD.md`, `paper/RESPONSIBLE_NLP_CHECKLIST.md` (draft answers for the authors to confirm), Ethical Considerations section, README rewrite, `make reproduce` (no model calls; reproduces committed results value for value), `scripts/fetch_missing_docs.py`, `scripts/make_supplement.py` -> `paper/supplement_anon.zip` (identity scan; tested standalone: 32 tests pass, rescoring identical), humanizer pass 3
- [x] 26. **User decisions before release:** ~~licence~~ (approved 2026-12-19: MIT code, CC BY 4.0 data; LICENSE + benchmarks/LICENSE); ~~checklist section E wording~~ (approved 2026-12-19); ~~FRED terms~~ (checked 2026-12-19: redistribution needs written permission, so ALFRED CSVs left out of the supplement and fetched by script). All three resolved
