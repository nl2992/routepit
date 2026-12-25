# RoutePIT-Hard collection protocol (ROADMAP_V2 C1)

RoutePIT-Hard is the locked test split. It is evaluated once (C3) with two pre-registered arms, the frozen v2 (tag `v2-frozen`, Arm A) and the DeepSeek compiler with the reduced verifier (tag `v2-arm-b`, Arm B, D-053), plus the matched baselines. No prompt, lexicon or converter changes happen after any RoutePIT-Hard result is seen.

## Who does what

| Step | Who | Tooling |
|---|---|---|
| Choose providers and documents | a person other than the system's author, for a meaningful share (C1b) | this protocol |
| Snapshot documents | anyone | `scripts/hard_snapshot.py` |
| Write base scenarios, questions, pairs | the collector (C1b) | `benchmarks/routepit_hard/TEMPLATE.md`, `case_template.json` |
| Label (two annotators) and adjudicate | humans only (C2) | `scripts/hard_validate.py --sheet` makes the annotation sheet |
| Validate and lock | agent | `scripts/hard_validate.py`, `scripts/hard_lock.py` |
| Single evaluation | agent | C3 |

The agent never chooses cases, never writes labels and never reads document text before the split is locked, except to compute hashes.

## Targets (eligibility rules since D-072)

Targets from the ROADMAP_V3 review. Since D-072 (ROADMAP_V4 P0.4e, before any case exists) the lower end of each range is an eligibility rule that `scripts/hard_validate.py` checks and `scripts/hard_lock.py` enforces. A split below target can be locked only with a waiver: a decision-log entry stating each shortfall and why, which LOCK.json records. A smaller locked set is still reported as it is.

| Component | Target |
|---|---|
| New provider organisations (none in any development split) | 8-12 |
| Independent document groups | 30-50 |
| Independent record scenarios | 100+ |
| New questions | 400-600 |
| Route/purpose contrast pairs | 100-150 |
| Independently authored synthetic templates (author has not seen the contract format) | 12-20 |
| Human validation of primary test labels | 100% (two independent annotators + adjudication per case, D-072) |
| Strict-gold AVAILABLE questions (D-072) | at least 60 |

Domains, at least one provider each where possible:
- financial disclosures and official statistics
- scientific data repositories (e.g. data release and embargo policies of archives)
- weather and environmental data (forecast, observation and reanalysis release schedules)
- public-sector information systems (registries, gazettes, procurement)
- software/API data-distribution documentation (rate tiers, delayed feeds, bulk dumps)

Adding paraphrased questions from existing records does not count toward these targets.

## Amendments from the v2 review (ROADMAP_V4 RP3, D-072; written before any case exists)

- **Enough AVAILABLE cases.** At least 60 questions with strict gold AVAILABLE, so availability precision and recall are measurable and a zero-false-safe result has a usable bound. The development transfer split has only 4.
- **Natural and constructed cases, reported separately.** Every case has `origin` (`natural` = a real record and real documentation; `constructed` = a template-authored scenario on real or fictional documentation, with `template_id`). All metrics are reported for each origin and for the union; a gain on constructed cases alone is not ecological evidence.
- **Independent provider and template authorship.** Template authors have not seen the contract format or any development split; the collector records who authored each template (outside the case file).
- **Provider-level uncertainty.** Questions on one provider are not independent. The primary intervals are cluster bootstrap intervals over providers (resampling providers, then questions within them), and the false-safe upper bound is computed per provider cluster as well as per question.
- **Explicit document policy versions.** Each snapshotted document carries its retrieval date and, where stated, its effective date; questions whose cutoff precedes the documented policy version are labelled against the version in force at the cutoff or flagged `version_uncertain` and reported separately (no historical semantic leakage).
- **Evidence-span adjudication.** Each adjudicated label records the evidence kind (explicit / assumption / interpretation) and the quoted passage it rests on; purpose labels distinguish explicit from inferred prohibitions, and contested cases form a separately reported ambiguity subset.
- **Strongest matched direct-QA baseline.** C3 runs, besides plain direct QA, the strongest development direct-QA variant (decomposed direct QA, ROADMAP_V3 E07) with the same model as each arm, under the same call budget rules.

### Pre-registered reading (RP3 gates, D-072)

Research targets, registered before scoring. Each is reported with its 95% cluster bootstrap interval; "met" is read from the interval, not from a rounded point estimate.

| Metric | Development result (adjudicated labels, D-110) | Hard target |
|---|---|---|
| Strict accuracy | 0.84-0.88 | >= 0.80 |
| Practical accuracy | 0.76-0.86 | >= 0.85 |
| Strict false-safe rate | 0 | <= 0.03 |
| Strict pair accuracy | 0.69 | >= 0.65 |
| Purpose pair accuracy | 0.50 | >= 0.65 |
| Weekly recurrence | 1.00 | >= 0.90 |
| Inter-annotator agreement | kappa 0.65 strict, 0.85 practical (119-item sample, before adjudication) | kappa >= 0.80 |

D-053's reading for Arm B (strict >= 0.80, false-safe < 0.05, more gold-differing route pairs than deepseek-flash direct QA) stays the primary test of the method claim; the table above is reported beside it and does not replace it.

## Phenomena to cover (at least a few cases each)

- possession timing: guaranteed window, guaranteed by, no earlier than, date only, schedule only, typical delay, none
- day relation to the anchor (previous business day, next day), holidays, DST changes
- recurring windows (daily, weekly)
- pre-release routes with lock-ups or embargoes, including purpose-named and purpose-silent restrictions
- explicit permit exceptions to a prohibition
- validation or approval steps before use (no development split tests validity, A3a)
- route and recipient scope (a statement about one route that does not apply to another)
- revisions and versions (first release vs revised)

Phenomena table (ROADMAP_V3; each row needs cases where only that factor varies):

| Phenomenon | What to vary |
|---|---|
| Temporal modality | guaranteed vs scheduled vs typical |
| Scope | internal use vs publication |
| Recipient | authorised vs public recipients |
| Route | API vs website vs bulk distribution |
| Recurrence | daily vs weekly vs monthly refresh |
| Version | provisional vs validated records |
| Exceptions | general rule vs explicitly scoped exception |
| Composition | several applicable clauses at once (including forms the contract format cannot state, which must resolve UNRESOLVED) |

## Minimal pairs

Each pair changes one thing: the route, the purpose, the recipient, the cutoff time, or one documentation phrase (for a documentation pair, both versions are snapshotted). Record the changed dimension in `variant_dim`.

## Labels

Strict and practical labels as in the development splits, plus factorised labels (access, permission, validity, modality, evidence spans). Practical labels state the assumption used. Contested items are kept and flagged, not dropped.

## Locking

`scripts/hard_lock.py` hashes `cases.jsonl`, `pairs.jsonl`, the adjudicated labels and every snapshotted document into `LOCK.json`, and the lock commit is tagged `routepit-hard-locked`. Any later edit to a locked file is a protocol violation and must be logged in the decision log.

## Arm C: direct prompt carrying the typed semantics (registered D-172, 2026-12-24, before any RoutePIT-Hard case exists)

Arm C ("semantics prompt"), frozen at tag `v2-arm-c`: deepseek-flash answering each Hard question directly with the documentation-first QA_DOCS prompt plus, verbatim, the frozen COMPILER_V2_1 STEP 1 modality rules and the four-conventions paragraph, exactly as built by `experiments/v2/r17_rules_conventions.py` (D-169). The only change allowed at C3 is a loader for the Hard split that fills the same template with each Hard question, its route documentation and the Hard split's named practical assumptions; no prompt text changes.

C3 evaluates Arms A, B and C once, side by side, with the matched baselines. Arm C is primary alongside A and B.

Pre-stated reading (compiler against semantics prompt): the claim that compiled contracts at least match a prompt carrying the same semantics is supported if Arm B's strict and practical accuracy are each no more than 0.03 below Arm C's and Arm B makes no more false-safe calls than Arm C in either regime. Otherwise the paper reports that on the locked test the typed semantics, not the compiler, carries accuracy, and the contract's case rests on reuse, monotonicity and inspectable quotes.

LLM budget for Arm C at C3: cap = number of Hard items, hard maximum 300 calls, with a ledger row before any call. Zero calls are made by this registration.
