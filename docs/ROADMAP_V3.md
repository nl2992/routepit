# RoutePIT roadmap v3: "ACL Main evaluation and 8.5/10 roadmap" (external review of legacy commit c7ee6c5)

The review was written against the legacy paper (c7ee6c5, tag legacy-c7ee6c5). Much of it is already done on branch v2 (ROADMAP_V2.md, tags v2-frozen, v2-arm-b). This tracker maps every item to its state. Rules unchanged: AGENTS.md, declare and cap every LLM stage in decision_log + llm_ledger before calling, no model output becomes gold, no LLM judge for primary metrics, development splits stay development (D-040), RoutePIT-Hard stays sealed until C3, no prompt/lexicon change to the frozen arms. Human-only items are BLOCKED-ON-HUMAN and skipped by the loop.

Legend: [x] done (pointer) · [ ] AGENT open · [H] BLOCKED-ON-HUMAN · [D] needs user decision

## P0 benchmark and evaluation integrity
- [H] 01 Second annotator on the 119-item blind sample (sheet + scorer exist: scripts/make_second_annotator_sheet.py, scripts/score_agreement.py)
- [H] 02 Independent annotation of the 26 transfer route/purpose pairs, adjudication
- [ ] 02a AGENT: prepare the 26-pair adjudication sheet with quotes, factorised labels and the A3c purpose-silent flag (no labels changed)
- [H] 03 Evidence per adjudicated label (explicit / assumption / interpretation); AGENT prepares the column in 02a
- [H] 04 Agreement (raw, Cohen's kappa, class-level, prevalence); scorer ready, needs 01
- [H] 05 Freeze revised benchmark version (after 01-04); AGENT will write the diff report
- [x] 06 input leakage audit (docs/A06_INPUT_LEAKAGE.md, experiments/audit/a06_input_leakage.py). Clean: no label/gold fields in prompts, record fields, question words, assumptions. FOUND: on modality and both perturbation sets the `=== doc_id ===` header names the variant (e.g. `__typical`, `__nlt`, `g10` vs `t10`); 54 headers, 1,030 calls, all systems alike. Transfer, pilot and held-out unaffected.
- [ ] 06b AGENT: robustness rerun with neutral doc ids on modality, perturb, perturb2 (deepseek-flash v2.1 compile, 2 runs; gpt-6-luna v2.1 compile, 1 run); declared and capped; compare accuracy and false-safe to the variant-coded runs
- [ ] 06c AGENT: state the header issue and the 06b effect in the paper (benchmark + limitations)
- [ ] 07/23 AGENT: corrected decomposed direct QA (validity polarity) on transfer, same inputs; one declared, capped run (gpt-6-luna and deepseek-flash)
- [x] 08 metrics.point_metrics: FCR counts only AVAILABLE/UNAVAILABLE as definitive; n_invalid and invalid_rate reported (test added). Only invalid output in any run: 1 deepseek-flash direct answer on transfer (disclosed in the paper appendix); no reported FCR changes (the paper reports no FCR values).
- [x] 09a v2 evidence uses real SHA-256 snapshot hashes and character offsets (src/routepit/v2/evidence.py)
- [ ] 09b AGENT: replace the 64-zero placeholder in the legacy compiler `_ev()` and the legacy transfer/perturbation runners with real snapshot hashes and located spans (answers unchanged; regression check that every legacy prediction file is reproduced)
- [x] 10a In reject/repair arms a quote not found in the document turns the claim into none (verify.py quote_not_found)
- [x] 10b certification gate src/routepit/v2/certify.py (test added; frozen arms unchanged): AVAILABLE needs located quotes for the possession claim (when the document alone proves it), applying permits, expired prohibitions and validation. Effect over 3 models x 5 splits x 2 runs x 2 arms (experiments/v2/c10b_certification_gate.py): fires only on gemma3:12b, always for a possession claim with no quote at all (the verifier's quote check skips claims that give no quote). Removes all 4 strict false-safes of gemma no-verifier r0 on transfer (60->64/95) and 2 of 6 on perturbation set 1, but costs 4 correct AVAILABLE answers per gemma cell on modality and 4 on transfer practical; 0 effect on gpt-6-luna and deepseek-flash, whose AVAILABLE answers all rest on located quotes.

## P0 stronger compiler (v2)
- [x] 11 timing modality (8 values) · [x] 12 scope kinds for purpose and recipient · [x] 13 unspecified scope -> permission UNKNOWN (explicit universal = all_with_evidence, enumerated = listed, unresolved = unspecified)
- [x] 13b route applicability: PolicyV2.routes already had the three states and resolver_v2._applies uses them (new test). Added opt-in compile_contract(policy_route_scope='own'|'unspecified'); frozen default unchanged. Measured on all v2.1 contracts (experiments/v2/r13b_policy_route_scope.py): 'own' changes 0 answers, because every compiled contract is read from one route's documents and queried only for that route; 'unspecified' changes 172 answers and only lowers accuracy (e.g. deepseek-flash transfer strict 81->75, 85->79). So the route wildcard costs nothing in this design; it would matter only for contracts reused across routes.
- [x] 14 daily/weekly windows · [x] 14b monthly windows: op `monthly` with day of month (clamped), last, last business day, k-th business day, n-th / last weekday, and the holiday rule skip/previous/next (src/routepit/v2/temporal.py; test_monthly_windows covers clamping, leap year, 5th-weekday gaps, US holidays). Language only: the frozen prompts do not offer it and no stored spec contains it, so no answer changes; a prompt that offers it would be a new post-freeze arm
- [x] 15 business-day calendars (us_federal, uk_england)
- [x] 16 boundary suite tests/test_v2_boundaries.py (9 tests): exclusive lower / inclusive upper access endpoints, exclusive policy end, cross-zone cutoffs, DST gap -> Unresolved, DST fold -> first occurrence, 23-hour DST day, windows across midnight, US and England holiday shifts. Found and fixed one bug: `offset` added wall-clock rather than elapsed time across a DST change (01:30 EST + 120 min gave 03:30 EDT, one hour short). Fix changes no reported answer: all 60 v2.1 contract cells identical, all label-reproduction gates pass (record anchors carry fixed UTC offsets).
- [x] 17 prohibit/permit exceptions · [ ] 17b AGENT: document what composition is not represented (conditions) in limitations
- [x] 18 unsupported/ambiguous ops resolve to UNRESOLVED · [x] 19 evidence verifier · [x] 20 inverted window check
- [ ] 21 AGENT: bounded targeted repair (one model call per flagged field, max one round) after a verifier failure; implement, then run on development splits as a separate post-freeze arm (declared, capped; deepseek-flash and gpt-6-luna); development numbers only, frozen arms unchanged
- [x] 22 frozen v2 (v2-frozen) and Arm B (v2-arm-b, D-053)

## P1 real-world test set
- [H] Expansion to 8-12 providers, 30-50 document groups, 100+ scenarios, 400-600 questions, 100-150 contrast pairs, independently authored templates: this is RoutePIT-Hard (C1b/C2); protocol and tooling ready (docs/ROUTEPIT_HARD_PROTOCOL.md). AGENT: [ ] P1a extend the protocol with the domain list (science repositories, weather/environment, public sector, software/API docs) and the phenomena table (modality, scope, recipient, route, recurrence, version, exceptions, composition) before any case exists
- [H] C3 single sealed evaluation after C1b/C2

## P1 baselines and mechanistic ablations
- [ ] 24 AGENT: query-specific extraction + deterministic resolution (extract a contract per question, not per route); declared, capped (deepseek-flash, transfer)
- [ ] 25 AGENT: clause-level NLI + resolution (per clause: entails / contradicts / neutral for access, permission, validity, then strong Kleene); declared, capped (deepseek-flash, transfer)
- [ ] 26 AGENT: direct QA with an equivalent verifier (direct QA must quote its timing evidence and modality; the same guarantee and quote checks downgrade unsupported AVAILABLE); declared, capped
- [D] 27 stronger reasoning model: needs the user to name a model within budget rules (asked)
- [x] 28 matched budget (experiments/v2/b28_budget_amortisation.py): with the compiler's budget (deepseek-flash 64,457 tokens per run; 5,360 tokens per direct question) direct QA can answer 12 of 95 questions and must leave the rest UNRESOLVED: expected 44.9/95 strict, 18.7 practical, against the compiler's 81-85 strict and 73-83 practical without verifier (75-79 / 67-77 with repair) and full-budget direct QA 72 / 79. gpt-6-luna (characters as proxy): 9 affordable questions, 41.9 / 13.5 expected vs compiler with repair 68 / 66.
- [x] 29/30/31 oracles on v2.1 contracts, transfer (experiments/v2/o1_oracles_v2.py -> results_o1_oracles_v2.json). Strict: gold contract 95/95 for all. With reference timing every compiler's remaining errors are exactly the 12 purpose-denial items (83/95; deepseek-flash without verifier 89/95, keeping its 6 purpose pairs). With reference policies: deepseek-flash 87-91/95 (purpose pairs 12/12), gpt-6-luna 69-80, gemma3:12b 60-66. Tree D reading: for the strong compiler the bottleneck is permission scope; for the weaker two it is timing first. Zero false-safe under reference timing.

- [x] 28b-i amortisation from logs (results_b28_budget_amortisation.json): 8 compile calls per run vs 95 direct calls (0.084 per question); 11.9 questions per contract (8-15); deepseek-flash tokens compile/QA 0.13; gpt-6-luna characters 0.096, median break-even 1.2 questions; luna compile 4.8-7.6 s per route; deterministic resolve 1.8 ms per question; compile-run agreement in results_s1_salvage.json
- [ ] 28b-ii AGENT: consistency across repeated queries over dense cutoff grids and direct-QA latency (part of T3; needs a declared, capped run)

## Theory
- [x] T1 Proposition 1 (paper Appendix 'Formal properties', sections_v2/theory.tex): variable-blind ceiling for any omitted variable, with Table of ceilings from gold labels (experiments/v2/t1_blind_ceiling.py): transfer route+recipient 0.89, purpose 0.94; documentation 0.57 modality, 0.78-0.80 perturbation; cutoff 0.56-0.86
- [x] T2 Proposition 2 with conditions F1-F5 (faithful bounds, scopes, complete restrictions, validation, correct temporal evaluation) and proof; states that F3 is what the purpose errors break and that the converse fails
- [x] T3a Proposition 3: determinism under reuse and monotone answers in t when no prohibition starts later and no permit ends; necessity shown by test; checked on all stored v2.1 contracts at 577 decision times: 0 non-monotone sequences in 10,896 (744 outside the condition, all gemma3:12b permits with end times) (experiments/v2/t3_monotone_check.py)
- [ ] T3b AGENT: dense-grid experiment against repeated direct QA (deepseek-flash), declared and capped; also covers 28b-ii

## Analysis and manuscript
- [x] M1 per-class P/R, AVAILABLE precision, coverage, selective accuracy for 19 transfer systems (experiments/v2/m1_class_metrics.py -> results_m1_class_metrics.json). Strict gold has only 4 AVAILABLE items: deepseek-flash compilers find all 4 at precision 1.00 in every arm and run; gpt-6-luna and gemma3:12b compilers never say AVAILABLE under strict (gemma without verifier r0 says it 4 times, all wrong). Practical (35 gold AVAILABLE): AVAILABLE precision 1.00 for every v2.1 compiler cell except gemma no-verifier r0 (0.88); direct QA 0.90 deepseek-flash, 0.69 luna, 0.37 gemma. Coverage strict: deepseek compiler 0.36-0.51 vs its direct QA 0.34. Paper still to state the 4-item strict AVAILABLE caveat (M5).
- [x] M2 provider level (experiments/v2/m2_provider_level.py -> results_m2_provider_level.json; per-provider accuracy, false-safe, unresolved). deepseek-flash compiler without verifier vs its direct QA, strict: gains come from FEDREG (+0.22) and UK_DBT (+0.21); USDA -0.04 in both runs; UK_ONS -0.05 / +0.15; leave-one-provider-out stays positive (+0.04..+0.20). Practical r0 deficit is UK_ONS alone (-0.55). gpt-6-luna repair vs direct: positive on 3 providers, 0 on USDA, LOPO +0.09..+0.27. gemma practical gain led by UK_DBT (+0.63). Per template: luna and deepseek-flash are 0.40-0.45 on perturbation set 1 t3_lockup (purpose-scoped lockup) and >=0.78 elsewhere; gemma with repair is 0.00 on t1_release_time. Paper must say the deepseek-flash strict gain rests on 2 of 4 providers (M5).
- [ ] M3 AGENT: restructure the paper around RQ1-RQ4; related work on document-level NLI (ContractNLI), policy/exception reasoning, NL-to-specification, temporal semantic parsing, evidence verification, selective prediction (only citations verified by citation-audit)
- [ ] M4 AGENT: E2-style claim audit after M3 (declared, cap 1)

- [ ] M5 AGENT: paper states the review's statistical requirements and how each is met or not: >= 5 pt over strongest comparable baseline with uncertainty, provider-level pairing, per-class P/R, coverage

## Acceptance targets (review's proposed gates; recorded, not tuned against)
Practical transfer >= 85%, strict >= 80%, strict false-safe <= 3%, strict pair accuracy >= 65%, purpose pairs >= 65%, weekly >= 90%, kappa >= 0.80. Current development status per E1/D-054. Gates are evaluated only on RoutePIT-Hard.
