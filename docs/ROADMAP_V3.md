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
- [ ] 06 AGENT: audit every model input for answer leakage (assumption texts, question wording, record fields) across all prompts; zero calls
- [ ] 07/23 AGENT: corrected decomposed direct QA (validity polarity) on transfer, same inputs; one declared, capped run (gpt-6-luna and deepseek-flash)
- [ ] 08 AGENT: false-certification metric reports invalid outputs separately; recompute affected numbers; zero calls
- [x] 09 v2 evidence uses real SHA-256 snapshot hashes and character offsets (src/routepit/v2/evidence.py); legacy _ev placeholder documented as legacy only
- [x] 10 In reject/repair arms a quote not found in the document turns the claim into none (verify.py quote_not_found); stated in paper

## P0 stronger compiler (v2)
- [x] 11 timing modality (8 values) · [x] 12 scope kinds for purpose and recipient · [x] 13 unspecified scope -> permission UNKNOWN
- [x] 14 daily/weekly windows · [ ] 14b AGENT: monthly windows in the temporal language (language only, frozen prompts unchanged; tests)
- [x] 15 business-day calendars (us_federal, uk_england)
- [ ] 16 AGENT: boundary test suite (inclusive/exclusive endpoints, time zones, DST gaps and overlaps)
- [x] 17 prohibit/permit exceptions · [ ] 17b AGENT: document what composition is not represented (conditions) in limitations
- [x] 18 unsupported/ambiguous ops resolve to UNRESOLVED · [x] 19 evidence verifier · [x] 20 inverted window check
- [D] 21 bounded model repair after a verifier failure (B5b, not in the frozen arms; would be a new registered arm)
- [x] 22 frozen v2 (v2-frozen) and Arm B (v2-arm-b, D-053)

## P1 real-world test set
- [H] Expansion to 8-12 providers, 30-50 document groups, 100+ scenarios, 400-600 questions, 100-150 contrast pairs, independently authored templates: this is RoutePIT-Hard (C1b/C2); protocol and tooling ready (docs/ROUTEPIT_HARD_PROTOCOL.md). AGENT: [ ] P1a extend the protocol with the domain list (science repositories, weather/environment, public sector, software/API docs) and the phenomena table (modality, scope, recipient, route, recurrence, version, exceptions, composition) before any case exists
- [H] C3 single sealed evaluation after C1b/C2

## P1 baselines and mechanistic ablations
- [ ] 24 AGENT: query-specific extraction + deterministic resolution (extract a contract per question, not per route); declared, capped (deepseek-flash, transfer)
- [ ] 25 AGENT: clause-level NLI + resolution (per clause: entails / contradicts / neutral for access, permission, validity, then strong Kleene); declared, capped (deepseek-flash, transfer)
- [ ] 26 AGENT: direct QA with an equivalent verifier (direct QA must quote its timing evidence and modality; the same guarantee and quote checks downgrade unsupported AVAILABLE); declared, capped
- [D] 27 stronger reasoning model (needs a model choice within budget rules)
- [ ] 28 AGENT: matched-budget comparison from logged tokens (accuracy vs tokens; zero calls)
- [x] 29/30/31 oracles on v2.1 contracts, transfer (experiments/v2/o1_oracles_v2.py -> results_o1_oracles_v2.json). Strict: gold contract 95/95 for all. With reference timing every compiler's remaining errors are exactly the 12 purpose-denial items (83/95; deepseek-flash without verifier 89/95, keeping its 6 purpose pairs). With reference policies: deepseek-flash 87-91/95 (purpose pairs 12/12), gpt-6-luna 69-80, gemma3:12b 60-66. Tree D reading: for the strong compiler the bottleneck is permission scope; for the weaker two it is timing first. Zero false-safe under reference timing.

## Theory
- [ ] T1 AGENT: route-blind limitation, generalised to any omitted query variable, with the measured penalty on RoutePIT pairs
- [ ] T2 AGENT: conditional soundness of certification (resolver never returns AVAILABLE unless A, P, V are established, given faithful extraction)
- [ ] T3 AGENT: contract reuse consistency (proof) + experiment: dense cutoff grid, contracts vs repeated direct QA; declared, capped (deepseek-flash)

## Analysis and manuscript
- [ ] M1 AGENT: per-class precision/recall, precision among AVAILABLE, unresolved coverage, for all transfer systems; zero calls
- [ ] M2 AGENT: provider-level paired comparisons for the headline claims (exists for records; add provider macro)
- [ ] M3 AGENT: restructure the paper around RQ1-RQ4; related work on document-level NLI (ContractNLI), policy/exception reasoning, NL-to-specification, temporal semantic parsing, evidence verification, selective prediction (only citations verified by citation-audit)
- [ ] M4 AGENT: E2-style claim audit after M3 (declared, cap 1)

## Acceptance targets (review's proposed gates; recorded, not tuned against)
Practical transfer >= 85%, strict >= 80%, strict false-safe <= 3%, strict pair accuracy >= 65%, purpose pairs >= 65%, weekly >= 90%, kappa >= 0.80. Current development status per E1/D-054. Gates are evaluated only on RoutePIT-Hard.
