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

## Targets (realistic, not gates)

Targets from the ROADMAP_V3 review (collection targets, not gates; the final size depends on between-provider variability, annotation cost and power, and a smaller locked set is reported as it is):

| Component | Target |
|---|---|
| New provider organisations (none in any development split) | 8-12 |
| Independent document groups | 30-50 |
| Independent record scenarios | 100+ |
| New questions | 400-600 |
| Route/purpose contrast pairs | 100-150 |
| Independently authored synthetic templates (author has not seen the contract format) | 12-20 |
| Human validation of primary test labels | 100% |

Domains, at least one provider each where possible:
- financial disclosures and official statistics
- scientific data repositories (e.g. data release and embargo policies of archives)
- weather and environmental data (forecast, observation and reanalysis release schedules)
- public-sector information systems (registries, gazettes, procurement)
- software/API data-distribution documentation (rate tiers, delayed feeds, bulk dumps)

Adding paraphrased questions from existing records does not count toward these targets.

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
