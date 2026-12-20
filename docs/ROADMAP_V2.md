# RoutePIT v2 roadmap tracker (loop state, branch `v2`)

Source: user's "Roadmap to an 8.5/10 ACL paper" (2026-12-19), recorded as D-040. Legacy checkpoint: tag `legacy-c7ee6c5`
(= `main` at c7ee6c5). `main` stays frozen; all v2 work happens on branch `v2`.

Each 10-minute tick takes the first open `AGENT` item whose prerequisites are met, does one bounded unit, runs the tests,
ticks or annotates the item, commits and pushes `v2`. Items marked `BLOCKED-ON-HUMAN` or `NEEDS-USER-OK` are skipped.
When only those remain, the loop deletes its cron job and reports.

Rules kept from AGENTS.md: every LLM stage gets a DECLARATION in `docs/decision_log.md` and a ledger row with a hard cap
before the first call; no model output becomes gold; no LLM-as-judge for a primary metric. All v2 numbers on the
existing splits (pilot, held-out, transfer, perturbation sets) are DEVELOPMENT numbers (D-040) and are labelled so.
Targets below are development aims, not claims, and v2 is not tuned item by item to reach them.

Labels: `AGENT` = agent can do it. `BLOCKED-ON-HUMAN` = needs a person. `NEEDS-USER-OK` = needs the user's decision.

## Development targets (development splits only; final claims need the locked test set)
| Metric | Legacy | Aim |
|---|---|---|
| Transfer practical accuracy | 0.76-0.77 | 0.85 |
| Transfer strict accuracy | 0.58-0.75 | 0.80 |
| Strict route/purpose pairs | <= 3/26 (compilers) | >= 19/26 |
| Purpose pairs | 0/12 (compilers) | >= 9/12 |
| Strict false-safe, gpt-6-luna v1 | 0.15 | < 0.05 |
| Weekly-window diagnostic | 4/20 | >= 18/20 |
| Expressible synthetic templates | 1.00 | >= 0.95 |

## Phase A: foundation
- [x] A1a. (2026-12-19) Tag `legacy-c7ee6c5`, branch `v2`, tracker, D-040; AGENTS.md points here
- [x] A1b. (2026-12-19; src/routepit/v2/provenance.py, tests/test_v2_provenance.py; B0 result stamped) Provenance manifest: every v2 result file records model, prompt id, schema version, split, tracker item
- [ ] A2. BLOCKED-ON-HUMAN. Second annotator fills `benchmarks/second_annotator/sheet.csv` (119 items); agent then runs `scripts/score_agreement.py` (kappa overall, strict, practical, by category) and an adjudication log
- [x] A3a. (2026-12-19; experiments/v2/a3_factorised_labels.py -> benchmarks/factorised/{pilot,perturb,perturb2}.jsonl, 411 items, recombination matches every existing label; finding: no split requires validation, so V is untested -> RoutePIT-Hard needs validation cases) Factorised label schema (access, permission, validity, temporal modality, evidence span, final) and DRAFT factorised labels derived from the hand (oracle) contracts. Status DRAFT
- [ ] A3c. AGENT. DRAFT factorised labels for transfer (95 items) from LABEL_CHECK rationales (no hand contracts exist); DRAFT only
- [ ] A3b. BLOCKED-ON-HUMAN. Human check of the factorised DRAFT labels

## Phase B: method (RoutePIT v2, "verified route-conditioned semantic compilation")
- [x] B0. (2026-12-19; experiments/v2/b0_purpose_pair_diagnosis.py -> results_b0_purpose_pairs.json) Finding: in all 8 compiler runs the purpose VARIANTS are right and the BASE (internal_review, gold strict UNRESOLVED, a contested label in LABEL_CHECK) is wrong (UNAVAILABLE). Causes: a policy whose purpose list covers internal use (v0: empty list = all, DBT/USDA; v1: DBT lists all four purposes) and, where no policy matches, the lockup's end read as the access time (v1 USDA: interval 12:00-12:00). The 12 pairs rest on 2 base items (6 copies each). So B2 must separate "scope unspecified" from "applies to all", and B1/B3 must keep "in the lockup from the morning, time not stated" as an unresolved lower-bounded interval. Caveat for the write-up: the purpose-pair target depends on contested base labels; report pair results with and without them. Original item text: AGENT. Diagnose the 0/12 purpose pairs on cached v1 specs (zero calls): how often `applies_to.purposes` / `recipient_classes` is empty (= applies to all in `permission()`), and how often purpose strings fall outside the `Purpose` literal
- [x] B4. (2026-12-19; src/routepit/v2/evidence.py + tests; experiments/v2/b4_evidence_audit.py -> results_b4_evidence_audit.json) DocStore gives real SHA-256 + offsets (exact, then case/punctuation-folded match). On cached transfer specs: 29 of 30 timing quotes exist; every interval claim (13 across 4 runs) lacks guarantee wording, i.e. schedule read as guarantee = the strict false-safe source; v0 policies all have empty purpose lists without blanket wording; v1 DBT policy lists 4 purposes its quote names none of. Caveat: the cue lexicons were adjusted once after seeing development flags (schedule wording != guarantee, matching LABEL_CHECK); they must be re-checked, unchanged, on RoutePIT-Hard. Original item: Real provenance: replace `_ev`'s `"0"*64` with snapshot SHA-256; char offsets by locating the verbatim quote; existence / entailment-by-rule / scope checks (no LLM judge)
- [x] B3. (2026-12-19; src/routepit/v2/temporal.py, tests/test_v2_temporal.py written first, 7 tests; experiments/v2/b3_weekly_e2e.py) Ops: offset, clock, date_only, daily, weekly (holiday skip/previous/next), business-day shifts, rule-based us_federal / uk_england calendars + extra dates, zoneinfo with DST gap -> Unresolved, unsupported/ambiguous -> Unresolved. Weekly diagnostic with the batch rule written as one v2 expression: 20/20 (expressibility only; a compiler must still produce the expression, B7). Original item: Temporal operators in a new module (`src/routepit/v2/temporal.py`): daily/weekly windows, previous/next business day, holiday calendars, time zones and DST, record-relative schedules, unsupported/ambiguous. Unit tests first. End-to-end check: weekly diagnostic with hand contracts (zero calls)
- [x] B1. (2026-12-19; contract_v2.TimingClaim.modality: observed / guaranteed_window / guaranteed_by / no_earlier_than / date_only / scheduled / typical / none; unit test: same time, guaranteed_by -> AVAILABLE vs scheduled -> UNRESOLVED) Modality field separate from the time value (guarantee upper bound / scheduled / typical / lower bound / date-only / none) and modality minimal pairs (synthetic, DRAFT)
- [x] B2. (2026-12-19; src/routepit/v2/{contract_v2,resolver_v2,convert}.py, tests/test_v2_contract.py 8 tests. Regression: every pilot (strict + practical) and perturbation label reproduced from the hand contracts through the v2 resolver. Scope kinds listed / all_with_evidence / unspecified; unspecified -> permission UNKNOWN; permit exceptions; activation/expiry as temporal expressions; validation requirement. The USDA/DBT purpose-pair pattern resolves correctly by construction (internal UNRESOLVED, trading UNAVAILABLE) once a compiler emits it. Scope validator = evidence.scope, wired in B5) `contract_v2.py` + schema: recipient eligibility, possession, permitted / prohibited purposes, activation and expiry, exceptions, explicit `scope_unspecified` vs `applies_to_all_with_evidence`; scope validator
- [x] B1b. (2026-12-19; scripts/build_modality.py -> benchmarks/modality/, 126 items, 21 docs, 108 pairs; 3 fictional providers in 3 time zones; gold from v2 hand contracts + v2 resolver; pairs that flip: by 6/18, nlt 12/18, sched 12/18, date-only 12/18, typical 18/18, paraphrase 0/18. Decision: a release time stated for the route = lower bound only (paper convention 3 / temporal_ontology); NOTE for E1: paper line 111 says 'a scheduled release time alone gives no strict bound', which refers to calendar anchors; make the wording consistent) Modality minimal-pair set (synthetic, DRAFT): same timestamp, modality changes (guarantee vs schedule vs typical vs lower bound vs date-only); fictional providers like perturbation sets; for B7 evaluation
- [x] B5a. (2026-12-19; src/routepit/v2/verify.py, tests/test_v2_verify.py 7 tests) Deterministic verifier: quote_not_found, unsupported_guarantee (downgrade to scheduled/typical), invalid_expression, inverted_window, overextended_scope (narrow), unsupported_blanket, no_restriction_wording (-> unspecified), unrepresentable (kept). Modes none / verify / reject / repair; 'full' adds model repair for listed paths (B7). Known limit: a quote about a different event (USDA 'lockup is lifted at 12:00' used as possession time) passes every rule; only a model re-read or the oracle ablation exposes it.
- [ ] B5b. AGENT (with B7). Model repair of listed paths only, unaffected fields frozen. Original item: Verifier error classes + targeted repair (deterministic first; model repair only for what rules cannot fix). Ablation arms: none / verify / verify+reject / verify+repair / full
- [x] B6a. (2026-12-19; experiments/v2/b6_oracle_ablations.py -> results_b6_oracle.json; zero calls; v1-bridge agrees with the v1 resolver on every item) Findings, accuracy / false-safe: (1) TIMING is the ceiling: gold timing + compiled policy gives pilot 0.92-0.97, set 1 0.87-1.00, set 2 0.94-1.00; compiled timing + gold policy adds at most +0.03 on pilot and on v1 (v0 set 1: +0.10-0.14). (2) Deterministic repair removes every pilot false-safe (v1 strict 0.84/0.06 -> 0.90/0.00) but costs 0.02-0.12 on the synthetic sets, where compiled contracts were already safe: residual downgrades of real guarantees whose wording is outside the cue lexicon. So for B7: unsupported_guarantee should go to a model re-check of the full sentence ('full' mode), not straight to downgrade. (3) Lexicon iterated 3 times on development data (perturbation sets) incl. one real regex bug (trailing \b after \d); no further tuning; frozen with v2 (D-042).
- [x] B6b. (2026-12-19; experiments/v2/b6b_transfer_oracle.py -> results_b6b_transfer_oracle.json; the hand contracts already existed in scripts/build_transfer.py; gate passed: v2 bridge reproduces all 95 labels x 2 regimes) gpt-6-luna v1 strict / practical: pred 0.58-0.59 / 0.76-0.77 (strict FS 0.15); gold timing + compiled policy 0.91 / 0.91 (FS 0); compiled timing + gold policy 0.62-0.67 / 0.79-0.86. Repair: strict FS 0.15 -> 0.00 at equal strict accuracy, practical 0.76 -> 0.68. Purpose pairs need BOTH components: gold timing alone 0/12 (scopes over-extended), gold policy alone 6-12/12 (gpt-6-luna), both 12/12. So the v2 compiler must get possession timing (the lockup/pre-release window) and policy scope right together; repair alone fixes neither the timing of the base items nor the scope when the quote is generic. Original item: v2 hand contracts for the 8 transfer routes (DRAFT), accepted only if they reproduce all 95 human-verified transfer labels; then the same oracle table on transfer. Original item: Oracle ablations, zero calls first: gold contract + resolver; cached predicted timing + gold policy; cached policy + gold timing (human-verified contracts only)
- [ ] B7a. (declared D-043, cap 142; prompt/converter/runner committed, tests/test_v2_compiler.py) Run stage V1 in the background: `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe experiments/v2/run_v2_compiler.py --stage V1 --max-calls 142`; check experiments/v2/RUNNING_V1.lock before relaunching
- [ ] B7b. AGENT. (script written + plumbing-checked on all-failed dummy specs: reproduces the legacy null-contract numbers, transfer 0.44/0.48) Evaluate V1 (experiments/v2/b7_eval.py, zero calls): all arms and metrics listed in D-043
- [ ] B7c. AGENT. At most ONE declared revision v2.1 (and B5b model repair, separately declared), then tag v2-frozen WHATEVER the result. No further prompt edits after that. Original item: v2 LLM stages on development splits (declare + cap each); follow the conditional tree in the roadmap; then FREEZE v2 (commit + tag `v2-frozen`)

## Phase C: RoutePIT-Hard (only after `v2-frozen`)
- [ ] C1a. AGENT. Collection tooling and case template (no documents opened before the freeze)
- [ ] C1b. BLOCKED-ON-HUMAN. Independent construction / selection of a meaningful share of cases by another person; 8-12 new providers, 60-80 base scenarios, 300-400 questions, 100+ pairs, >= 3 domains
- [ ] C2. BLOCKED-ON-HUMAN. Double annotation + adjudication of RoutePIT-Hard
- [ ] C3. AGENT (after C1b/C2). Single locked evaluation of frozen v2 and baselines; results by provider and phenomenon; no prompt changes afterwards

## Phase D: comparisons
- [ ] D1. AGENT. Matched baselines: direct, CoT, factorised QA, factorised QA + deterministic combination, structured extraction without verification, v1, v2, gold contract
- [ ] D2. AGENT (approved D-041). gemma3:12b (local, installed) and DeepSeek API (env key) on matched comparisons, after v2 freeze; declare + cap each stage
- [ ] D3. AGENT. Cost: tokens, calls, latency, verification overhead, measured break-even N > C_c / (C_q - C_r)
- [ ] D4. AGENT. Provider-clustered robustness (bootstrap by provider, leave-one-provider-out)

## Phase E: paper
- [ ] E1. AGENT. Reposition the manuscript (method paper; legacy negatives kept as motivation), related work
- [ ] E2. AGENT. Independent claim audit (paper-claim-audit, reviewer cap declared)
