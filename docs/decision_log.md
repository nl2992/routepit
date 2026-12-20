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

## D-007 (2026-12-17) Two label regimes for gold
Taken literally, official documentation almost never *guarantees* availability (SEC: lag "not guaranteed"; BLS posting lag undocumented). A strict-only benchmark would be mostly UNRESOLVED, which helps nobody (D-005). Every item therefore carries two labels:
- **strict**: only documented guarantees.
- **practical** (primary): strict plus named, conservative assumptions A1–A6 (`benchmarks/pilot/assumptions.json`), e.g. A1 "SEC website availability ≤ acceptance + 24h".
Systems are scored on both; practical is headline, strict is reported as the evidence-discipline view (E3). The assumption list is fixed before any system is run.

## D-008 (2026-12-17) Pilot composition
30 base cases: 10 SEC (real filings from data.sec.gov submissions JSON), 5 BLS Employment Situation releases, 5 BEA GDP releases (times from snapshotted schedules), 10 FRED/ALFRED (real vintages; 4 are version/view-mode cases). USGS is left out of the pilot because its latency claim is not grounded; it returns for E6. 181 items in total, single-dimension variants only (route, cutoff, purpose/recipient, view mode, scalar precision). Drafted labels come from `scripts/build_pilot.py` (annotator aid, independent of `src/routepit`), and all are DRAFT. SEC `acceptanceDateTime` in the submissions JSON is true UTC (checked: index header 18:33:55 ET = JSON 23:33:55Z).

## D-009 (2026-12-18) Risk: rules may suffice on the pilot documents
The rule-based compiler reaches 0.97 practical accuracy on the pilot, but in-sample (lexicon written from the same docs). Consequences:
1. The pilot supports the route-conditioning claim (route-aware ≫ route-agnostic; McNemar 55/0) independent of any LLM.
2. The NLP claim (an LLM compiler is needed) must be tested on documentation the rules were not written for: new providers (e.g. Census, Treasury, ECB, Eurostat, a vendor API doc), paraphrased and conflicting doc variants, and older policy versions. The full benchmark adds these and freezes the rule lexicon now (v0, commit of this entry) so it cannot be tuned on them.
3. If the frozen rules still match LLMs on unseen docs, the paper reframes toward the benchmark and contract semantics (still publishable) rather than claiming an LLM compiler advantage. Not a kill condition.

## D-010 (2026-12-18) Held-out documentation set
13 pages from Census, Treasury (TIC, Fiscal Data), Eurostat and Alpha Vantage snapshotted to `data/heldout_documents/` (ECB API page errored). Not used for rules, prompts or examples; a test fails if `src/` references the folder. They seed the E6 documentation-disjoint split after GO. Snapshot client gained `--out`.

## D-011 (2026-12-18) DECLARATION: capped LLM runs (user: "Yes, run them capped")
Backend: local Codex CLI (`codex exec`, ChatGPT-plan quota, no API keys), model `gpt-6-luna`, reasoning effort `low`, read-only sandbox, ephemeral, no user config. Responses cached on disk by prompt hash (`experiments/llm_cache/`, gitignored), so re-runs cost nothing. Each stage has a hard `--max-calls`; hitting it stops the stage, the event is logged here, and partial results are not analysed.

| Stage | What | Hard cap |
|---|---|---|
| L0 | smoke test (model name, output file) | 2 |
| L1 | LLM compiler: route-level temporal spec from the route's registered docs, 9 (family, route) pairs × 3 repeats | 30 |
| L2 | Direct LLM QA with the same docs, 181 pilot items, one call each, strict + practical answer in one JSON | 190 |
| L3 | Closed-book LLM QA (no docs), 181 items | 190 |
| **Total** | | **412** |

Fixed before any call: prompts live in `src/routepit/llm/prompts.py` and are committed before L1; the assumptions A1–A6 are given to the QA baselines because they are part of the practical task definition; labels and oracle contracts are never shown to the model; no LLM judges anything (scoring is exact match). Held-out documentation (D-010) is NOT opened in this round. Results are DRAFT-PILOT, like the labels.

## D-012 (2026-12-18) LLM pilot results (DRAFT labels) and what they do and do not support
390 of 412 declared calls used; no stage hit its cap. Outcomes on the 181 DRAFT items (practical / strict accuracy):
- LLM compiler + resolver (L1, 3 repeats): 0.84–0.90 / 0.79–0.90, **false-safe 0.00** in all repeats, all evidence quotes verbatim. Main error: it marks the FRED real-time period as "unknown timing", so FRED items drop to 0.46. It also gives BLS/BEA website no "not before release" lower bound. One repeat invents a PDS embargo (repeat variance is real: route-swap accuracy 0.76–0.93).
- Direct LLM QA with the same documents (L2): 0.51 / 0.73, false-safe 0.27 (practical). Worse than the route-agnostic gate on practical (McNemar 17/45). In strict mode it is right mostly by answering UNRESOLVED (166/181) and gives the same answer on 90% of gold-differing swap pairs.
- Closed-book LLM QA (L3): 0.51 / 0.75, false-safe 0.38 (practical); same answer on 80% / 100% of gold-differing swap pairs.
Supported claim (pilot, directional; **withdrawn in this form by D-016**): **compile-then-resolve beats answering directly**, with the same model and the same documents (0.89 vs 0.51 practical, false-safe 0 vs 0.27). Not supported: an LLM compiler beating the frozen rules (rules 0.97, in-sample; D-009). That comparison waits for the held-out documentation. The LLM compiler's non-model parts (anchor choice, per-record instantiation, local_store bypass, route descriptions) are hand-coded and are disclosed as such. Prompts stay frozen: the FRED miss is reported, not tuned away.

## D-013 (2026-12-18) Pilot labels verified by the user
The user reported the pilot labels checked ("its checked"), with no corrections. All 181 items keep their drafted labels; `label_status` is now VERIFIED. The per-item human columns of `annotation_sheet.csv` were not filled in, so this is recorded as the user's attestation, not as item-level annotation. The second-annotator ≥ 20% subset (D-005) is not on record: it is needed before any agreement statistic is reported and is required for the paper's test split. It does not block the pilot GO/NO-GO.

## D-014 (2026-12-18) GO
User approved GO on the E0 pilot ("Yes, all approve, please continue"). Phase 1 starts with tracker items 11–15, in that order of priority.

## D-015 (2026-12-18) Held-out split built; DECLARATION for held-out LLM runs
`scripts/build_heldout.py` → `benchmarks/heldout/cases.jsonl`: 86 items, 14 base cases over Treasury TIC (4 observed 2026 releases + a 2014/2026 release-time policy-version pair), Census (4 observed releases, two same-day 08:30/10:00 pairs), Eurostat (2 synthetic publication dates, one a Monday so ECB pre-release falls on the Friday) and Alpha Vantage (2 synthetic prints, realtime vs 15-minute delayed). Labels: hand contracts + shared resolver, regimes as in D-007, new practical assumptions H1–H5 (`benchmarks/heldout/assumptions.json`) fixed before any system runs. All DRAFT until a human checks them.

Systems: scalar, route-agnostic, frozen rule lexicon v0 (patterns unchanged; only the plumbing that picks a route's documents is generalised, with no keyword filter), frozen LLM compiler v0 (prompt unchanged; route descriptions and anchors for the new routes written in `experiments/heldout/run_heldout.py` and committed before any call), direct LLM QA with docs (prompt unchanged).

| Stage | What | Hard cap |
|---|---|---|
| L4 | LLM compiler v0, 8 held-out routes × 3 repeats | 30 |
| L5 | Direct LLM QA with docs, 86 items | 90 |
| **Total** | | **120** |
Same backend, model and effort as D-011 (gpt-6-luna, low).

## D-016 (2026-12-18) Null-contract control: most of the contract systems' score is scaffolding, not documentation reading
`experiments/analysis/null_contract.py`. The null contract keeps the record's anchor clock (SEC acceptance, scheduled release, print time; record metadata, not documentation; FRED's day interval is cleared because it comes from documentation; the local_store receipt log is kept) and says nothing else: route availability "unknown", no policies. It is resolved with the same route-keyed assumptions.
- Pilot: null scores 0.90 practical / 0.84 strict, false-safe 0, route-swap accuracy 0.93. The LLM compiler (0.84–0.90) does not beat it. Always-UNRESOLVED scores 0.73 strict, so direct QA's 0.73 strict is no better than a constant.
- Documentation-dependent subset (items the null contract gets wrong; defined independently of every evaluated system): pilot practical n = 19 (14 FRED, 5 BEA), strict n = 29; held-out practical n = 10 (6 Eurostat, 4 Alpha Vantage), strict n = 16. On the pilot practical subset: route-agnostic 1.00, rules 1.00 (in-sample), LLM compiler 0.26 in all three runs, direct QA with docs 0.74, closed-book 0.47. On held-out the frozen rules score 0.00 on this subset.
Consequences:
1. **Withdrawn**: the D-012 claim "compile-then-resolve beats answering directly" as evidence of documentation reading, and GO report claim 2 as worded. What the data supports is narrower: *a deterministic resolver applying stated bounds beats an LLM applying the same bounds in context* (the model reads an upper bound such as A1 as proof the record is out). The route-conditioning claim (claim 1) and the D-005 GO criteria are unaffected.
2. Every results table now carries the null-contract and always-UNRESOLVED rows, and documentation-dependent subset accuracy next to overall accuracy. Subset numbers are small-n and indicative.
3. The TIC 2014/2026 policy pair is solved by `scheduled_release_et` in the record, so it does not test reading the policy change; noted as such.
4. **Fix (within D-009's approved plan, "paraphrased and conflicting doc variants")**: documentation-perturbation pairs: same record and query, documentation text altered (lag, release time, pre-release window, embargo scope) so that the gold label flips. Anchor + assumptions cannot solve these. They become the headline test for any claim that a system reads documentation (tracker item 16).

## D-017 (2026-12-18) Documentation-perturbation set built; DECLARATION for its LLM runs
`scripts/build_perturb.py` → `benchmarks/perturb/` (cases.jsonl, pairs.jsonl, docs/*.txt, templates.json): 120 items, 16 short documents for 4 fictional providers, 5 templates (release time; guaranteed vs typical lag and lag size; lock-up window and embargo scope; bulk-API refresh cadence; stated time vs date only), 2 records each. 54 perturbation pairs (24 flip gold) and 30 paraphrase pairs (0 flip). One regime, `doc`: only what the variant text states; the record carries only the anchor; no assumptions. Labels from hand contracts generated with the text from the same parameters, via the shared resolver. DRAFT until a human checks them. Fictional providers keep closed-book knowledge and the pilot's route-keyed assumptions out of play.

| Stage | What | Hard cap |
|---|---|---|
| L6 | LLM compiler v0 (frozen prompt), 16 documents × 2 repeats | 40 |
| L7 | Direct LLM QA with the document (frozen prompt; assumption list "none"), 120 items | 125 |
| **Total** | | **165** |
Non-LLM systems: null contract (anchor only), frozen rule lexicon v0 (generic plumbing as in D-015). Primary metrics: accuracy, false-safe, and on pairs: flip accuracy (both items right on perturbation pairs whose gold differs), sensitivity (prediction changes when gold changes), paraphrase invariance (same prediction on paraphrase pairs).

## D-018 (2026-12-18) Perturbation and held-out results; what the paper can claim now
652 of 697 declared calls used to date, no cap hit. Details in `docs/results_phase1.md`.
- Perturbations (the test where anchor + assumptions cannot help): null and frozen rules 0.25, 0/24 flip pairs. LLM compiler 0.68, false-safe 0.017, flip pairs 0.50–0.58, paraphrase invariance 0.53–0.67. Direct QA with the document 0.57, false-safe 0.058, flip pairs 0.50, invariance 0.77. Compiler vs QA McNemar 32/18, p ≈ 0.07.
- Held-out providers: no system beats the null contract overall (0.88); on the small documentation-dependent subset the frozen rules score 0.00, the LLM compiler 0.20–0.60, QA 0.30.
Claims the evidence supports today (directional, draft labels): (1) route, recipient and purpose change the correct answer (pilot, 64% of swaps); (2) fixed rules do not transfer to unseen documentation, LLM extraction partly does; (3) an LLM compiler + resolver is more accurate and safer than direct LLM answers on documentation it must actually read, but less paraphrase-stable; its main limits are anchor confusion, over-broad embargo scope and a spec that cannot express clock-time windows. Not supported: any claim of a large or significant compiler advantage.
Next (realistic): v1 spec + prompt with clock-time windows and anchor-explicit times (tracker 14), frozen before re-scoring, reported as a separate version; grow the perturbation set (more templates, more records) so compiler-vs-QA can reach significance; human check of held-out and perturbation labels.

## D-019 (2026-12-18) LLM compiler v1 frozen
`prompts.COMPILER_V1` + `spec_to_tv_v1`. Changes from v0, all from the v0 error analysis (pilot FRED, perturbation set 1): times may be wall-clock (`{"kind": "clock", "time", "day": anchor_day | next_day | previous_working_day}`) as well as offsets; a date-only publication is a whole-day interval; an exact instant is an interval with lower = upper; embargo `purposes` must list only the uses the text forbids. v0 is unchanged and stays the reported baseline. Because v1 was designed from perturbation set 1 and the pilot, v1 scores there are **development** numbers. The test for v1 is a fresh perturbation set (perturb2) written after this commit.

## D-020 (2026-12-18) Fresh perturbation set (perturb2) built; DECLARATION for v1 and perturb2 runs
`scripts/build_perturb2.py` → `benchmarks/perturb2/`: 110 items, 17 documents, 5 new templates and fictional providers (24-hour clock time; exact vs typical feed delay; journalist embargo delivered on the previous working day, embargo scope; weekly Friday batch, not expressible in v1; guaranteed noon window vs date only). 24 flip pairs, 32 paraphrase pairs. Written after v1 was frozen (D-019). DRAFT labels.

| Stage | What | Hard cap |
|---|---|---|
| L8 | v1 on pilot (dev), 9 routes × 2 | 20 |
| L9 | v1 on held-out providers, 8 routes × 2 | 20 |
| L10 | v1 on perturbation set 1 (dev), 16 docs × 2 | 35 |
| L11 | v0 on perturb2, 17 docs × 2 | 40 |
| L12 | v1 on perturb2 (test), 17 docs × 2 | 40 |
| L13 | Direct QA with the document on perturb2, 110 items | 115 |
| **Total** | | **270** |

## D-021 (2026-12-18) v1 and perturb2 results
896 of 967 declared calls used, no cap hit. On the fresh perturbation set (perturb2, written after v1 froze): v1 0.96–1.00, v0 0.79–0.83, direct QA 0.51, null/rules 0.11; compiler vs QA McNemar p < 0.001 for both versions; no compiler false-safe calls. v1's weekly-batch score is right for the wrong reason (window placed on the registration day); disclosed, not patched by adding items. On real documents v1 over-certifies schedules (pilot false-safe 0.028 practical / 0.055 strict; held-out strict 0.16). Claim now supported (directional, draft labels): compile-then-resolve beats direct LLM answers on documentation that must be read, by a wide and significant margin on the fresh set; the open problem is schedule-versus-guarantee on real calendars. v0 stays the primary reported compiler for real documentation; v1 is reported as a separate version.

## D-022 (2026-12-18) Benchmark size: four splits, 497 items; no further in-domain growth for now
Tracker 13 asked for 200–300 tasks (D-005). The benchmark now has 497 items in four splits (pilot 181, held-out 86, perturb 120, perturb2 110). More SEC/BLS/BEA records would add volume to the split whose answers the null contract already gets right (D-016), not new signal. Growth effort goes to the perturbation-style test instead, if anything. Item 13 is closed on that basis. The abstract and benchmark section now state these numbers; all remain on DRAFT labels for the three new splits until STOP-C.

## D-023 (2026-12-18) STOP-C: held-out and perturbation labels verified by the user
The user reported the held-out (86), perturb (120) and perturb2 (110) labels checked. The files were unchanged, so there were no corrections; `label_status` is now VERIFIED and every reported number stands. As with D-013, this is the user's attestation, not item-level annotation. With this, all 497 items have been checked by one annotator. The second-annotator ≥ 20% subset (D-005) is still outstanding; it is the only remaining input needed for the paper's agreement statistic.

## D-024 (2026-12-18) Second-annotator agreement deferred
User: "Skip agreement for now." The paper's agreement placeholder is replaced by a plain statement that all labels were checked by one annotator, repeated in Limitations. The blind sheet (benchmarks/second_annotator/) and scorer stay in the repo; if a second annotator is found before submission, rerun scripts/score_agreement.py and restore the statistic.

## D-025 (2026-12-18) Paper retitled
User approved the ARIS round-3 suggestion. New title: "When Could This Data Actually Be Used? A Diagnostic Benchmark for Route-Conditioned Point-in-Time Semantics in Data Documentation". The old subtitle ("Compiling ... from Data Documentation") foregrounded the compiler, which the evidence supports only as a controlled proof of concept. docs/research_plan_v1.md keeps the old title as a historical record.

## D-026 (2026-12-18) Real-documentation transfer set (transfer split): selection criteria fixed before fetching
User asked to fix the two remaining "needs experiment" gaps. (a) Independent annotation needs a person other than the user, who already checked every label (D-023); no model may fill the sheet (AGENTS.md). It stays a user action (sheet ready). (b) Transfer: the held-out split uses outside documentation, but its results were seen (D-018) before v1 was designed and frozen (D-019), and its null contract already scores 0.88 there. So there is no real-documentation test assembled after v1 froze. This split is that test.
Provider selection criteria, fixed before any fetch: (1) official public documentation from the provider itself, fetchable without login; (2) provider not used in any existing split (excluded: SEC, BLS, BEA, FRED/ALFRED, USGS, Treasury TIC, Census, Eurostat, Alpha Vantage, all fictional perturb providers); (3) the documentation states at least two routes, recipients or purposes whose availability times differ, so the anchor clock alone cannot answer; (4) 3-4 providers, about 80-100 items. Candidates screened in this order, first ones meeting all four are used: Federal Register (public inspection vs publication), USDA (report lock-up vs public release), EIA (website vs API), UK ONS / GOV.UK (pre-release access vs public release), Statistics Canada (The Daily).
Protocol: snapshot with the existing tool (generic User-Agent); freeze new practical assumptions (H6 onward) before any system runs; draft labels from hand contracts, marked DRAFT; STOP for user label check; only then declare and run frozen v0, v1, direct answers, null and rules with no prompt or format change; report whatever comes out. The documentation is independent, but questions and labels are still ours; the paper must say so.

## D-027 (2026-12-18) Transfer split built (DRAFT labels); STOP-E for label check
Screening (D-026 order): Federal Register, USDA, UK DBT and ONS meet all four criteria. EIA fails criterion 3 (its schedule and calendar pages give one time per product, no route or recipient difference) and is not used. The federalregister.gov "What is public inspection" page returned a CAPTCHA wall and is excluded; the two archives.gov public-inspection pages are used. USDA's NASS Lockup Q&A PDF failed to download and is not used.
`scripts/build_transfer.py` -> `benchmarks/transfer/`: 95 items, 14 records (FR 4, USDA 3 observed WASDE dates, DBT 3, ONS 4), 28 templates. Routes: FR official edition vs Electronic Public Inspection Desk (8:45 a.m. ET on the previous Federal business day, incl. weekend and holiday cases); USDA public website vs lockup analyst (no external use until 12:00); DBT public 9:30 vs pre-release (at most 24 h before; no trading or disclosure); ONS 7:00 market-sensitive vs 9:30 standard, pre-release removed.
Practical assumptions H6-H8 fixed before any system runs. None states a route time taken from the documentation: H6 and H8 use only the record's anchor clock; H7 is a 60-minute tolerance relative to whatever lower bound a contract gives the route. This needed a backward-compatible resolver option (`Assumption.route_tolerance`, default off; all earlier splits unchanged, tests pass). Reason: on held-out, assumptions such as H3 encoded documented route times, so the null contract inherited them (0.88).
No-model baselines on the draft labels (strict / practical): null contract 0.44 / 0.48, frozen rules 0.44 / 0.48 (nothing matches), route-agnostic 0.61 / 0.65, always-UNAVAILABLE 0.53 / 0.53. Only the strict regime is comparable across splits (no assumptions): null 0.81 on held-out vs 0.44 here. The practical regimes are built differently (held-out assumptions encode route times, these do not), so the practical drop from 0.88 is partly by design.
Known in advance, frozen and not patched: v1's `previous_working_day` skips weekends but not US federal holidays, so FR records published after Christmas and MLK Day test that.
Second-annotator sheet extended with 19 transfer items (20%, appended last so the first 100 sampled items are unchanged).
STOP-E: the user checks `benchmarks/transfer/LABEL_CHECK.md`. Planned LLM stages, to be declared with ledger rows only after the check: T1 compiler v0, 8 routes x 2 repeats (cap 20); T2 compiler v1, 8 x 2 (cap 20); T3 direct QA with documents, 95 items (cap 105). Total cap 145, gpt-6-luna low.
Amendments before STOP-E (same day, no model calls): (1) H7 reworded in terms of what the documentation states, because direct QA receives `assumptions.json` verbatim and has no contract; gold unchanged. For contract systems H7 credits any route lower bound a contract emits, including anchor-only ones (e.g. 00:00 on an ONS publication date gives 'available by 01:00'), so after the runs compiler false-safes are split into H7-induced and contract-induced by resolving once with `route_tolerance=None`. (2) Items restructured so route and purpose swaps score: one base item per record plus `route:`/`purpose:` variants at the same cutoff (26 pairs, gold differs in 22 under practical labels); three purposes changed to make single-dimension pairs (USDA and DBT website items to internal_review, ONS pre-release 08:15 to research_backtest); labels unchanged in value. (3) Disclosure: the FR publication dates (Monday, after Christmas, after MLK Day) were chosen knowing that v1's `previous_working_day` skips weekends but not holidays; v0's single minute offset cannot express 'previous business day 8:45' for both weekday and Monday records at all. FR results will be reported split into weekday vs weekend/holiday records. (4) Re-running the no-model scorers on held-out, perturb and the null-contract analysis gives value-identical results, so the resolver option is a no-op on earlier splits. (5) LABEL_CHECK.md adds reading 6 ('day before publication' = previous Federal business day), generated by `scripts/make_transfer_label_check.py`.

## D-028 (2026-12-18) STOP-E passed; DECLARATION for transfer LLM runs
User: "Labels checked" (no changes). All 95 transfer items are VERIFIED (attestation by the same single annotator as D-013/D-023; not independent agreement).
DECLARATION. Model gpt-6-luna, effort low, Codex CLI. Frozen prompts and converters, no edits. Stages and hard caps:
| Stage | What | Cap |
|---|---|---|
| T1 | LLM compiler v0, 8 routes x 2 repeats | 20 |
| T2 | LLM compiler v1, 8 routes x 2 repeats | 20 |
| T3 | Direct QA with documents, 95 items | 105 |
Total cap 145. Pre-stated reading: the transfer split is the real-documentation test assembled after v1 froze. Primary comparison: compilers vs direct QA vs null contract and route-agnostic, strict and practical, reported per provider, with FR split into weekday vs weekend/holiday records and compiler false-safes split into H7-induced vs contract-induced. Whatever the outcome (including v1 losing to the null or to always-UNAVAILABLE) it is reported; no prompt, format or plumbing change after seeing results.

## D-029 (2026-12-18) Transfer results
127 of 145 declared calls used (T1 16, T2 16, T3 95), no cap hit, 0 invalid QA answers, one v1 parse error. Accuracy strict / practical: null 0.44 / 0.48, rules same, always-UNAVAILABLE 0.53, scalar 0.48 / 0.69, route-agnostic 0.61 / 0.65, direct QA 0.54 / 0.50 (practical false-safe 0.11), v0 0.57-0.60 / 0.61-0.66, v1 0.58-0.59 / 0.76-0.77 (practical false-safe 0.00-0.02; strict false-safe 0.15 in both runs). Per record vs direct QA (practical, descriptive): v1 better on 12 of 14 (gain 0.29-0.31), v0 on 9-10. Strict gains all include zero. H7 induces none of the compiler false-safes. Swap pairs: compilers answer 77-100% of gold-differing pairs identically; no compiler run gets any of 12 purpose pairs (direct QA gets 3). Errors: every run embargoes DBT internal use; 3 of 4 runs read the USDA lockup's end as access time; v1 reads 'released at 12:00 noon' as exact; v1 r1 misses post-holiday FR items (weekend-only working days).
Claim supported: on independent real documentation collected after freezing, compile-then-resolve (v1) is the most accurate system under practical labels, from reading release times; it does not transfer route or purpose conditioning, and under strict labels it over-certifies schedules. Paper: new subsection and Table 3, abstract, intro, contributions (592 items, five splits), limitations, conclusion, appendix (H6-H8, budget, per-record gains).

## D-030 (2026-12-18) DECLARATION: second ARIS review loop (A3)
User: "Run ARIS on the paper again". Reviewer gpt-6.1-sol, effort medium, codex exec, read-only sandbox, files inlined. Hard cap 3 calls (max 3 rounds). Text-level fixes only; no new model runs; numbers changed only after checking raw result files.

## D-031 (2026-12-18) Second ARIS loop result
3 of 3 reviewer calls used (A3). Scores 4, 5, 5; verdict not ready. Text and analysis fixes only: label sensitivity on existing transfer predictions (5 contested items; 14 strict negatives resting on usual release times), third modelling convention stated, view mode scoped to upstream contract construction, Acc_4 column and weekly-window example, pair accuracy column in the transfer table, several small number corrections. Remaining reviewer blockers need new evidence (second annotator, D-024; a second model family), not text.

## D-032 (2026-12-18) DECLARATION: second model family (Q0-Q5)
User: "run the second model family capped". Model: qwen3:8b (Alibaba, Q4 GGUF) through local Ollama on the laptop GPU; no API key, no cost. Settings fixed before any call: thinking off, num_ctx 16384 (a call whose prompt fills the window raises instead of truncating), Ollama default sampling, the same frozen prompts, converters, resolver and scoring as the gpt-6-luna runs. Client: src/routepit/llm/ollama_chat.py; runners gain --model ollama:qwen3:8b and write files with suffix _qwen3-8b, leaving existing results untouched.
Stages and hard caps (live calls): Q0 smoke test 2; Q1 transfer compiler v0, 2 repeats, 20; Q2 transfer compiler v1, 2 repeats, 20; Q3 transfer direct QA with docs, 105; Q4 perturbation set 2 compiler v1, 2 repeats, 40; Q5 perturbation set 2 direct QA, 120. Total cap 307. If a stage hits its cap: log, do not analyse partial results.
Question: does the ordering "compile then resolve beats direct answers" and the transfer failure on route/purpose pairs hold for a second, smaller open model? Either answer goes in the paper.

## D-033 (2026-12-18) Second model family results (Q0-Q5)
271 of 307 declared calls, no cap hit, 0 parse errors, 0 invalid answers. qwen3:8b direct QA answers UNRESOLVED to every strict question (transfer 95/95, perturb set 2 110/110); reported as abstention, not rerun with other settings (none declared). Transfer: v1 0.75 strict (3 false-safe) / 0.78 practical (better than its own direct QA on 13 of 14 records); v0 0.56-0.58 / 0.72-0.74; at most 2 of 26 route/purpose pairs, 0 of 12 purpose pairs. Perturb set 2: v1 0.84-0.89 (Acc_4 0.80-0.87), 0 false-safe. Paper: Qwen rows in Tables 2 and 4, a "second model family" paragraph, abstract, limitations, conclusion and appendix B updated. Analysis: experiments/analysis/second_family_analysis.py -> results_second_family.json.

## D-034 (2026-12-19) DECLARATION: third ARIS review loop (A4)
User: "keep them, run ARIS on the paper again", then "I would rather you take the initiative and run experiments if we find inadequacies". Reviewer gpt-6.1-sol, effort medium, codex exec, read-only sandbox, files inlined (now including the second-family result files). Hard cap 3 reviewer calls (max 3 rounds). Fixes may now include experiments; any experiment that calls a model gets its own DECLARATION and ledger row with a hard cap before the first call. Numbers change only after checking raw result files.

## D-035 (2026-12-19) DECLARATION: ARIS run 3 fixes (re-analyses, weekly diagnostic, T4 decomposed direct QA)
Reviewer round 1 (A4) asked for: (a) an eight-item contested set (adds the 3 DBT purpose:trading_decision items) and provider-level robustness; (b) diagnostic cutoffs for the weekly-window template evaluated on cached contracts; (c) a decomposed direct-answer control. (a) and (b) read existing predictions and cached specs only: experiments/analysis/robustness_analysis.py, experiments/analysis/weekly_window_diagnostic.py, no model calls. The weekly diagnostic is a post hoc repair; the frozen set-2 results stay as reported and the diagnostic is reported separately.
(c) Stage T4: one direct-answer prompt (QA_DECOMPOSED, frozen in src/routepit/llm/prompts.py before the first call) that asks for access, permission and validity separately, each with a quoted span and time bounds, then the three-valued strict and practical answers. Same question, record, query, assumptions block and documentation as T3. Model gpt-6-luna, effort low, Codex CLI, one pass over the 95 transfer items, hard cap 95 calls, no reruns. Parse failures count as INVALID (wrong), as in T3. If the cap is hit, log it and do not analyse partial results.

## D-036 (2026-12-19) ARIS run 3 fix results
(a) Robustness (no model calls): without all 8 contested items, practical accuracy v1 0.76/0.81, route-agnostic 0.64, direct 0.49, null 0.53. Provider-macro practical v1 0.76, RA 0.64, direct 0.48. Leaving out any one provider, v1 >= RA (tie only without ONS) and > direct, both model families. Compilers get none of the DBT pairs, trading or publication.
(b) Weekly diagnostic (no model calls, post hoc, 20 questions): every compiler run 4/20; false-safe v0 0/0, v1 12/10, Qwen v1 12/12. The frozen zero-false-safe result on set 2 holds only at the frozen cutoffs; paper abstract, results and conclusion qualified.
(c) T4 decomposed direct QA (95/95 calls, 0 invalid): strict 0.66 (FS 0.02), practical 0.48 (FS 0.02), pairs 3/26. Best gpt-6-luna system under strict labels (McNemar vs route-agnostic p = 0.46); no gain under practical labels, where v1 is better on 12 and 11 of 14 records. Reported as is.

## D-037 (2026-12-19) DECLARATION: corrected decomposed direct QA (T5 transfer, T6 perturbation set 2)
ARIS run 3 round 2 (6/10, almost) found that QA_DECOMPOSED (T4) tests validity as "not yet published", which can wrongly block authorised pre-release use, and that no direct prompt states the paper's three modelling conventions. New prompt QA_DECOMPOSED_V2, frozen in src/routepit/llm/prompts.py and committed before the first call: states the three conventions (permissive default; anchor clock, a publication anchor bounds public routes from below; usual release time is a lower bound only), defines validity as completion of an explicitly required validation step (YES when none is required), and says lack of public publication does not by itself block authorised pre-release use. Otherwise identical inputs to T3/T4.
Stages, gpt-6-luna low effort, Codex CLI, one pass each, no reruns: T5 transfer, 95 items, hard cap 95; T6 perturbation set 2 without the weekly-window template (92 items), hard cap 92. Parse failures count as INVALID. T4 stays reported as run. If a cap is hit, log it and do not analyse partial results.

## D-038 (2026-12-19) T5/T6 results
T5 (95/95, 0 invalid): QA_DECOMPOSED_V2 on transfer, strict 0.53 (FS 0.02), practical 0.47 (FS 0.21), pairs 3/26; worse than T4 under both labels. T6 (92/92, 0 invalid): set 2 without the weekly template, 0.71, FS 0, flip 15/20; same items: original direct 0.55 (flip 8/20), v0 0.88-0.92 (17/20), v1 1.00 (20/20); v1 better on 9 of 14 documents, worse on none. Paper: synthetic compilation advantage holds against the decomposed prompt; transfer strict-label comparison depends on the prompt (T4 best gpt-6-luna strict, T5 not). Reported as run; no reruns.

## D-039 (2026-12-19) Third ARIS loop result (A4)
3 of 3 reviewer calls used. Scores 5, 6 (almost), 7 (almost). Round 3 named no critical experimental blocker. Round 3 fixes, no model calls: strict pair column in the transfer table (direct prompts 7-14 of 26 strict pairs vs at most 3 for any compiler; experiments/analysis/pair_accuracy.py), audit of QA_DECOMPOSED_V2's reversed-polarity validity question (every answer gives validity YES, so it blocked nothing; recorded, runs kept as frozen), abstract and introduction scope corrections (v0 vs v1 ranges, three direct prompts, 92-item scope of T6, T4 described as semantically imperfect). Remaining limitation that needs a person: second annotator (D-024).

## D-040 (2026-12-19) v2 roadmap adopted; existing splits become development data
User: "Please set up 10minute loops to complete all of the following" (the "Roadmap to an 8.5/10 ACL paper": RoutePIT v2, verified route-conditioned semantic compilation). Legacy checkpoint frozen as tag legacy-c7ee6c5; main stays at that state, v2 work on branch v2; loop state in docs/ROADMAP_V2.md.
On the user's instruction, the transfer and perturbation results already inspected become development evidence for v2. This overrides, for v2 only, the rule that held-out and transfer documents are never used for rules or prompts. Consequence: every v2 number on the pilot, held-out, transfer and perturbation splits is a development number and is labelled so in any write-up; generalisation claims for v2 need the locked RoutePIT-Hard test set, built after v2 is frozen and with another person constructing part of it. Roadmap targets are development aims; v2 is not tuned item by item to reach them. Human-only items (second annotator, factorised-label check, independent construction, double annotation) and stronger/frontier models (D2, outside the cheap-model rule) wait for the user.

## D-041 (2026-12-19) D2 model coverage approved
User: "im happy with open weight ones, etc, as long as it can fit" and "if not, we have deepseek key". Hardware: RTX 4060 Laptop 8 GB VRAM, 29 GB free disk. Stronger open-weight model: gemma3:12b (Google, already installed in Ollama, 8.2 GB; partial CPU offload, slow but fits), a different family from qwen3:8b. Frontier slot: DeepSeek through its API, using the DEEPSEEK_API_KEY environment variable the user referred to (fail loudly on empty output; large max_tokens). Each D2 stage still gets its own DECLARATION, ledger row and hard cap before the first call; runs happen only after v2 is frozen (B7), on matched systems (same model for v2 and its direct baselines).

## D-042 (2026-12-19) v2 verifier cue lexicons are development-tuned
The rule-based cue lexicons in src/routepit/v2/evidence.py (guarantee, hedge, restriction, date, purpose and recipient cues) were adjusted on development data: once after the transfer evidence audit (B4: schedule wording is not a guarantee, matching LABEL_CHECK) and three times during the B6 oracle ablations on the perturbation sets (guarantee phrasings, recipients named as journalists/media, a regex bug where a trailing \b after \d blocked "by 9" and "between 12:00 and 12:30"). Each change has a unit test. No further tuning is done item by item; the lexicons are frozen at v2-frozen and evaluated unchanged on RoutePIT-Hard, and any write-up reports them as development-tuned.

## D-043 (2026-12-19) DECLARATION: v2 compiler stage V1 (B7)
Prompt: src/routepit/v2/prompts_v2.py COMPILER_V2, frozen and committed before the first call; written after the B0, B4 and B6 development analyses, with fictional examples only (checked: no transfer phrasing). It asks for possession modality before times, possession separate from the end of a restriction, policy scopes listed / all_with_evidence / unspecified, validation, the B3 time grammar, and verbatim quotes. Route, recipient, anchor and publication clock come from record metadata (experiments/v2/v2_splits.py), as in the legacy runners. Converter: src/routepit/v2/compiler_v2.py (missing or malformed fields -> modality none / scope unspecified; nothing repaired). Runner: experiments/v2/run_v2_compiler.py (lock file, per-call cost log for D3).
Stage V1: gpt-6-luna, effort low, Codex CLI. One call per compile unit per repeat, 2 repeats: pilot 9 routes, transfer 8 routes, perturbation set 1 16 documents, set 2 17 documents, modality set 21 documents = 71 x 2 = hard cap 142 live calls. Parse failures count as failed contracts (no retries). If the cap is hit: log it, do not analyse partial results.
Evaluation (zero extra calls, from the same contracts): verifier arms none / verify / reject / repair (B5); transfer strict and practical accuracy, false-safe, 26 route/purpose pairs and 12 purpose pairs (reported with and without the two contested base items, LABEL_CHECK readings 2 and 3); pilot both regimes; sets 1 and 2 accuracy and flip pairs; the 20-question weekly diagnostic; modality-set accuracy and pair flips; timing-modality accuracy against the DRAFT A3a and modality-set labels (DRAFT, so reported as agreement with draft labels).
Pre-stated reading (development numbers, D-040): v2 counts as an improvement on transfer if, in both repeats, practical accuracy is at least v1's 0.76-0.77 AND strict accuracy exceeds v1's 0.58-0.59, with strict false-safe at most 0.05 in the repair arm. Purpose pairs: any gain over 0/12 is reported with the contested-item caveat. If accuracy rises but pairs stay poor, or pairs rise but timing errors persist, follow the roadmap's conditional tree. Revision rule: at most one declared revision (v2.1, new prompt constant, new declaration and cap); after V1 and at most one revision, v2 is frozen (tag v2-frozen) whatever the result. A model-repair stage (B5b) is declared separately, capped at the number of fields V1 flags for model repair.

## D-044 (2026-12-19) Stage V1 result against the D-043 reading
Run complete: 142/142 live calls, 0 parse errors, cap not exceeded. Evaluation: experiments/v2/b7_eval.py -> results_b7_specs_v2.json (development numbers, D-040).
Evaluation fix made after the first evaluation pass, disclosed: the split adapters built base contracts with no anchor for the pilot FRED items and the perturbation templates whose v1 contracts carried no anchor field, so every v2 time expression on those items resolved to UNRESOLVED. The adapters now take the anchor from record metadata exactly as the legacy runners do (llm_compiler for FRED, run_perturb.anchor_of), and tests/test_v2_compiler.py checks that every base contract has an anchor. No prompt, converter or label changed. Numbers below are after the fix.
Transfer (both repeats identical): strict 0.66, practical 0.64, strict false-safe 0.00 in all arms; pairs 3/26, purpose pairs 0/12 (0/8 without the contested bases). Against the pre-stated test: strict accuracy above v1 (0.58-0.59) with false-safe <= 0.05 PASSES; practical accuracy at least v1's 0.76-0.77 FAILS (0.64). So V1 does not count as an improvement on transfer. Verifier arms change nothing on transfer.
Other splits: pilot strict 0.73-0.76 / practical 0.79-0.84, FS 0; set 1 0.65-0.73, set 2 0.74-0.78; modality set 1.00 with all 60 flip pairs and 126/126 modality agreement (synthetic, written by us, so an easy upper check); weekly diagnostic 4/20 and 12/20 (target 0.90 not met); modality agreement with DRAFT A3a labels pilot 45/171, set 1 38-48/120, set 2 56-70/110.
Error reading (transfer, r0): (1) day relation: the model puts the public-inspection and official-edition times on the wrong day (previous_business_day vs anchor_day), giving 15 wrong items; (2) over-use of scope 'unspecified': 4 of the 6 dbt_prerelease policies are unspecified, so permission is UNKNOWN where gold is UNAVAILABLE (6 items) and no purpose pair can pass; (3) ons_prerelease has no possession reading at all; (4) on set 2 the model wrote "weekly" as a modality (invalid, so converted to none) instead of a weekly TIME expression, which is the weekly-diagnostic failure. The one permitted revision (v2.1) targets these four, stated in general terms; then v2 is frozen whatever the result.
D-044 addendum (same day, before any v2.1 design). (a) Nonzero false-safes omitted above: weekly diagnostic r0 6/20 false-safe (r1 0/20); perturbation set 1 r0 FS 0.02 in all arms. (b) Anchor check: for every transfer unit the anchor description sent to the model equals the base-contract anchor used in scoring (FR and ONS 00:00 on the publication date, USDA and DBT the scheduled release time), so the day-relation errors are model reading errors, not an evaluator mismatch. (c) Pilot FRED items are unchanged by the anchor fix because V1 gives FRED possession modality 'none' (no stated time), so all 26 resolve UNRESOLVED (12/26 correct). (d) Verifier on transfer: the reject arm changes the contracts of the 15 dbt_prerelease items (flags on the generic policies) but no answer, because those policies already have unspecified scope. (e) DBT scope: the gold hand contract lists trading_decision and publication for the DBT policy, but its quote ("must keep the statistics secure and under embargo") names no purpose. Under v2's own contract rule that quote gets scope 'unspecified', which is what V1 wrote. So the 6 DBT misses and the 0/12 purpose pairs come from the label's reading of the quote (label assumption H8), not a compiler error; v2.1 will NOT discourage 'unspecified'. This goes to A3c (factorised transfer labels) and the E1 label discussion.

## D-045 (2026-12-19) Freeze rule for the one permitted revision, fixed before v2.1 is designed
v2.1 is designed from V1's errors on these same development splits, so every v2.1 number is in-sample and will be reported as such. Whatever v2.1 scores, v2.1 is the version tagged v2-frozen (no choosing between V1 and v2.1 after seeing results). v2.1 may only change instructions stated in general terms (no wording from any benchmark document) for: day relation to the anchor, the weekly TIME form (weekly is an expression, not a modality), and possession when the text gives a maximum lead time. It does not change scope rules. Its stage gets its own declaration and cap before any call.

