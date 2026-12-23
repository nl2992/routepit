# RoutePIT roadmap v4: external review of the v2 manuscript ("When Could This Data Actually Be Used?")

Source: the user's pasted review of 2026-12-20 (rated 7.8; target 8.5). Each item is tracked under its own ID from the review
(P0.x / P1.x / P2.x from the review's section 7 list, which has 15 items; B1-B6 = the review's section 3 blockers;
RP1-RP6 = its section 6 experiments; S = writing items from sections 2, 4, 5 and 9). An item is ticked only when its own
criterion is met. Partial matches are split into sub-items (memory: routepit-mandated-todo-fidelity).

Rules are the same as before: AGENTS.md applies. Declare every LLM stage and cap it in decision_log and llm_ledger
before calling. No model output becomes gold, and no LLM judge is used for primary metrics. Development splits stay
development (D-040). The frozen arms (v2-frozen, v2-arm-b) are never changed: new verifier layers are separate,
versioned arms. RoutePIT-Hard must be authored independently, so the agent never writes Hard cases or labels. Tooling
amendments are declared before any case is collected. Human-only items are BLOCKED-ON-HUMAN and the loop skips them.

Legend: [x] done (pointer) · [ ] AGENT open · [H] BLOCKED-ON-HUMAN · [D] needs user decision · [~] partial (see sub-items)

## P0 mandatory before a convincing submission
- [H] P0.1 Complete independent human annotation and pair adjudication (= ROADMAP_V3 01-04; sheets in benchmarks/second_annotator, benchmarks/pair_adjudication)
  - [x] P0.1a (D-101) Second annotator HYT, blind: 119-item sample (kappa strict 0.65, practical 0.85, doc 1.00) and 52 pair items (strict 0.92, practical 0.87, permission 52/52)
  - [~] P0.1b Adjudicate the 19 sample label disagreements and 6 pair-label disagreements (a third person or both annotators); agent never changes a label
    - [x] P0.1b-round1 (D-109/D-110) LL adjudicated all 25 rows and 19 consistency cells; 34 labels changed; results rescored; paper updated
    - [H] P0.1b-round2 LL's answers on 8 open cells (6 consistency, 2 recheck of ons_01 pre-release); form human_tasks/adjudication.html
    - [x] P0.1b-prep (D-104) benchmarks/adjudication/sheet.csv (25 rows: sample 12 strict + 7 practical, pairs 2 strict + 4 practical), scripts/make_adjudication_sheet.py, human_tasks/adjudication.html via make_human_tasks_html.py --adjudication, importer writes adjudicated_label/reason
- [~] P0.2 Finalise explicit versus inferred purpose labels (B2)
  - [x] P0.2a (scripts/make_purpose_evidence_draft.py; key.csv column evidence_kind_draft, labels unchanged; purpose_ambiguity_subset.json: draft puts all 12 purpose pairs in the ambiguity subset, 12 purpose_silent NO + 12 inferred_permit YES, none explicit) AGENT: pre-classify each transfer purpose item as explicit / inferred / purpose-silent from its cited passage (draft, not gold), add an `evidence_kind_draft` column to the adjudication key, define the ambiguity subset that is reported separately (B2 "preserve contested cases")
  - [H] P0.2b Human adjudication of explicit vs inferred; no label is tuned to the model
- [H] P0.3 Construct independently authored RoutePIT-Hard (B1, RP3): 8-12 providers, 30-50 document groups, 100+ scenarios, 400-600 questions, 100-150 contrast pairs, 12-20 independent templates, 100% human validation
  - [x] P0.3a (D-072; docs/ROUTEPIT_HARD_PROTOCOL.md 'Amendments from the v2 review': >= 60 strict AVAILABLE, origin natural/constructed reported apart, template authorship, cluster bootstrap over providers, document policy versions, evidence-span adjudication, decomposed direct QA as strongest baseline, RP3 gates with intervals) AGENT: amend docs/ROUTEPIT_HARD_PROTOCOL.md with the RP3 additions (enough AVAILABLE cases with a stated minimum, natural vs constructed reported apart, provider-level uncertainty, explicit document policy versions, evidence-span adjudication, strongest matched direct-QA baseline) and pre-register the RP3 gates with uncertainty reporting, before collection
- [x] P0.4 (all sub-items, D-072) Fix locked-test validator, split adapter and evaluation-budget mismatch (B6)
  - [x] P0.4a (D-072: compiler 2 x units, max 400/arm; direct QA questions x repeats + 2%, max 1,250) Call budgets: amend the direct-QA (and compiler) registration caps to cover 400-600 questions (declared amendment, before collection)
  - [x] P0.4b (scripts/hard_validate.py annotation_errors, scripts/hard_lock.py check; tests/test_hard_tooling.py) Lock checker requires two independent annotations plus an adjudicated label for every case
  - [x] P0.4c (hard_validate.pair_errors; test) Minimal-pair validator checks that only the declared dimension changes
  - [x] P0.4d Generic Hard split adapter (experiments/v2/hard_split.py; registered as v2_splits.get('routepit_hard') so run_v2_compiler.py / b7_eval.py select it; end-to-end compile -> verify -> resolve smoke test on the fictional template)
  - [x] P0.4f (split from P0.4d: the direct-QA runners were transfer-specific) Hard direct-QA baseline runner experiments/v2/hard_direct_qa.py (QA_DOCS and QA_DECOMPOSED_V3; D-072 cap enforced; refuses calls without LOCK.json)
  - [x] P0.4g benchmarks/routepit_hard/TEMPLATE.md documents the D-072 fields (origin, template_id, route_recipients, record.anchor, annotations, adjudication, practical_assumption_spec, pair rule)
  - [x] P0.4e (TARGETS = protocol lower ends incl. templates and 60 strict AVAILABLE; lock refuses without a logged waiver) Validator targets updated to the current protocol and enforced as eligibility rules (errors at lock time)
- [~] P0.5 Execute contract mutation and value-grounding tests (RP1)
  - [x] P0.5a (experiments/v2/rp1_mutation.py, D-073; M7/M8 not representable, n=0; M5 had no applicable contract) Mutation generator: the 10 RP1 mutation types on stored contracts, valid JSON, original quote kept where relevant (zero model calls)
  - [x] P0.5b (D-074; experiments/v2/results_rp1_mutation.json) Run the frozen verifier modes on clean vs mutated contracts: detection rate, false rejection, false-safe change, accuracy after repair, verification cost
  - [H] P0.5c Repeat on independently validated contracts once P0.1 / P0.3 provide them
- [H] P0.6 Run the two frozen system arms exactly as registered (needs P0.3 locked; C3)

## P1 raise scientific differentiation
- [x] P1.1 Numeric and temporal value-grounding verification as a separate versioned arm (RP1 Layer 2; B4): vg1 = src/routepit/v2/value_ground.py, D-075 declared, D-076 results (mutants: timing 17/28, unit 4/12, missing evidence 28/28 newly detected; clean false rejection 7/28; real gemma unit error found; risk-coverage trade-off)
  - [x] P1.1b (D-077 declared, D-078 results: clean false rejection 4/28 vs 7/28, M1 20/28, luna false positive removed, gemma unit error still caught) vg1.1 (post-hoc, declared before running): values equal to record metadata given to the compiler (anchor / scheduled release) count as grounded; report beside vg1, never instead of it
- [H] P1.2 Expand real purpose and exception contrasts (RP2 categories; human annotation of A, P, V per item)
  - [x] P1.2a (benchmarks/rp2_purpose/, scripts/score_rp2.py, D-079; dev decomposition: all permission_only errors are on purpose variants, deepseek 6/12, luna 12/12) AGENT: RP2 annotation sheet and scorer that separates permission errors from temporal-extraction errors
- [x] P1.3 (sub-items a, b-i, b-ii) Accuracy-cost frontier across query counts (RP4: 1, 2, 5, 10, 25, 50, 100 queries; doc versions; matched budgets; caching baseline)
  - [x] P1.3a (experiments/v2/p13_frontier.py, D-080: break-even 0.95-2.74 queries/route; 81 tokens/query at n=100 vs 5,360; doc-change scenarios; matched-budget QA) Offline frontier from logged tokens and stored answers (zero calls)
  - [x] P1.3b Matched-token-budget and document-caching baselines (capped, declared)
    - [x] P1.3b-i matched-budget accuracy (D-080) and offline caching cost bound from stored API usage (experiments/v2/p13b_caching.py, D-081/D-082: 0 observed cache hits; cache-friendly 82% hits, ~2,900-3,300 tokens/question incl. ~2,000 uncacheable completion)
    - [x] P1.3b-ii (D-083/D-086: strict 75, practical 81 vs T3 72/79; 77% measured cache hits; ~2,350-2,750 tokens/question) measure the accuracy of a cache-friendly (documentation-first) direct-QA prompt: deepseek-flash, transfer, 95 calls, declared and capped before calling
- [~] P1.4 Downstream information-set replay (RP5): scalar timestamps, route-agnostic contracts, direct QA, RoutePIT, reference contracts; early inclusion, wrong exclusion, distortion, unresolved rate, cost
  - [x] P1.4a (experiments/v2/p14_replay.py, D-084/D-085: distortion strict scalar 0.75, route-agnostic 0.67, direct QA 0.06, RoutePIT 0.10-0.13; 0.063 calls/point) Replay on development splits with existing contracts and answers (zero calls); reference contracts = human gold where it exists
  - [H] P1.4b Interval-censored observed release timestamps (needs compliant public-endpoint observation over time)
- [H] P1.5 Unseen non-financial documentation domains (needs new documents and human gold)

## P2 conditional improvements
- [H] P2.1 Policy composition and precedence (conditional on explicit exception reasoning staying weak; separate versioned arm). Gate: no development split has explicit-exception items (D-079: all purpose items are purpose-silent), so 'stays weak' can only be read from the human-written RP2 set (P1.2). Code evidence meanwhile: permit-overrides-prohibit is the resolver's only precedence rule, and the precedence mutation (RP1 M10) goes undetected under repair_core (D-074)
- [H] P2.2 Validation and revised-record cases (B4 "required validation steps not tested"): cases need human authorship; docs/ROUTEPIT_HARD_PROTOCOL.md already requires validation/approval steps and provisional-vs-validated versions. Agent note: ContractV2 has no version field, so revised-record semantics are not representable (RP1 M8 n=0); a version-aware contract would be a new versioned arm, declared before Hard collection if wanted
- [x] P2.3 (experiments/v2/p23_conventions.py, D-087/D-088: strict labels hinge on C3 (37/95), practical on C1 (35) and C3 (33); usual_as_exact is the false-safe mode) Sensitivity to the named modelling conventions (RP6: guarantees only / current conventions / conservative / alternative sets; answer changes and false-safe changes; no selection by accuracy)
- [x] P2.4 (experiments/v2/p24_recompile.py, D-089/D-090: ~2,450 tokens per changed version; stale contracts give 28-40 false-safe of 276-300 question-pairs, recompiled 0) Recompilation cost across documentation policy versions

## Blockers (section 3) not covered above
- [x] B3 (D-091; results.tex Safety paragraph: 3.1% item bound, 19% over 14 record clusters, 4 strict AVAILABLE; 91/60-item and per-provider bounds in the log) Zero false-safe needs statistical support: report the one-sided 95% bound (3.10% on 95 independent items) and a cluster-aware bound over 14 scenarios / 4 providers; state that AVAILABLE has only 4 strict gold cases
- [x] B4 (D-092; method sentence + Limitations paragraph with RP1 detection rates) Narrow the verifier claim in the paper: "evidence-grounded with deterministic consistency checks", list what is not checked (value entailment, missing possession quote, permit-overrides-prohibit precedence, validation steps)
- [x] B5 (D-093; results 'What the verifier does' + abstract + conclusion: structural checks help, lexical scope rules cost accuracy) Keep the full-verifier degradation as a finding (structural checks help, lexical scope checks hurt contextual policy reading)

## Writing (sections 2, 4, 5, 9)
- [x] S1 (D-097) Promote reusable contracts / amortisation to a headline contribution alongside strict correctness (2.2, 5)
- [x] S2 (D-097) Lead with the NLP problem, not financial backtesting; position against nl2spec, ContractNLI, ConditionalQA, Look-Ahead-Freedom (4)
- [x] S3 Restructure the body around the four experiments of section 9; move v0/v1 history, pilot and secondary development results to the appendix
  - [x] S3a results section organised as Experiments 1-4 with the review's titles (D-096)
  - [x] S3b 'Earlier formats' subsection and v2 pilot prose moved to Appendix app:legacy (D-096)
  - [x] S3c (D-098) remaining legacy in the body: v1 row in the transfer table and the pilot column in the synthetic-split table (intro v1 numbers removed in D-097)
  - [x] S3d (D-097) Discussion (scope, limitations, downstream implications) and intro aligned to the four experiments
- [x] S4 (D-095) Retitle: "From Documentation to Executable Temporal Contracts: Route-Conditioned Point-in-Time Reasoning"
- [x] S5 (D-094; results 'Pairs' paragraph) State that the route-pair 10/10 subset was chosen after the development results (D-052) and needs prospective replication (2.3)

## Decision trees (section 8): applied when their inputs exist
- Tree A after P0.6; Tree B after P0.5/P1.1; Tree C after P0.2b and fresh purpose contrasts; Tree D after P1.3/P1.4.

## HKUSTDial Supervisor-Skills pass (user 2026-12-21: "continue with other todos for now, and follow hkustdial")
- [x] K1 (docs/reviews/K1_benchmark_pillars.md) benchmark-paper-template: five-pillar completeness audit (gap, construction pipeline, evaluation framework, findings, companion method) -> docs/reviews/K1_benchmark_pillars.md
- [x] K2 (docs/reviews/K2_self_consistency.md: chain holds, 2 minor) tech-paper-template: thinking-template table and four-point self-consistency check (contributions <-> challenges <-> modules <-> sections) -> docs/reviews/K2_self_consistency.md
- [x] K3 (docs/reviews/K3_figures.md: no overview figure in body; 3 minor) figure-designer: audit Figure 1 (motivated example) and decide whether a solution-overview figure fits in 8 pages -> docs/reviews/K3_figures.md
- [x] K4 (paper/PRE_SUBMISSION_REVIEW_V4.md: 0 critical, 4 major incl. 1 human-blocked, score 7) pre-submission-reviewer: full five-dimension review with severity tags -> paper/PRE_SUBMISSION_REVIEW_V4.md
- [x] K5 (D-099: appendix split-statistics and related-task tables with body pointers; Finding 1-4 sentences; Exp. 4 split into paragraphs; appendix overfull table and paths fixed; Fig. 1 bulk-ZIP window drawn as assumption A3 and caption leads with the finding; Discussion shortened to keep the body on 8 pages. Not done: K2 minor 1, costs lines) fix agent-fixable K1-K4 findings (text and figures only, no new runs, no number changes without raw files; body <= 8 pages; humanizer on new prose)
- [x] K7 (D-100; Appendix app:contract) K3 action 3: appendix excerpt of one compiled contract (deepseek-flash r0, USDA WASDE lock-up), verbatim from stored compiler output
- [x] K6 human annotation import (D-101): routepit_human_tasks_HYT_2026-12-22.json imported; RoutePIT_NL.json (ChatGPT) stays out
