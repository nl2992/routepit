# Problem definition (draft v0)

## Objects
- **Record version** `x = (source, dataset, record_id, version)`. `version` ∈ {original, amendment, correction, revision-k, superseded}. A revised value is a different `x`.
- **Access route** `r = (provider, channel, endpoint)`, e.g. `(SEC, website, www.sec.gov/Archives)`, `(SEC, api, data.sec.gov)`, `(SEC, feed, PDS)`, `(BLS, website, news release)`, `(local, store, research_db)`.
- **View mode** `v` ∈ {current, real_time_period, vintage}. Separate from route: FRED and ALFRED are views over the same provider, not different routes.
- **Recipient profile** `p` ∈ {public, registered_api_user, subscriber, authorised_prerelease, internal_system}, with optional entitlement attributes.
- **Purpose** `q` ∈ {research_backtest, trading_decision, publication, internal_review}. We encode documented restrictions only; no legal judgement.
- **Decision cutoff** `t`: timezone-aware instant.

## Predicates
- `A(x, r, p, t)`: the record version was accessible through route `r` to recipient `p` by `t`.
- `P(x, r, p, q, t)`: documented policy and entitlement permit use for purpose `q` at `t` (embargo, prerelease conditions, licence).
- `V(x, r, t)`: required validation or processing is complete (e.g. local ingestion, USGS approval if the task requires approved data).
- `U(x, r, p, q, t) = A ∧ P ∧ V`.

## Three-valued semantics
Each predicate evaluates over evidence `E` to `TRUE`, `FALSE` or `UNKNOWN` (strong Kleene). `U` maps to:
- `AVAILABLE` iff `U` is TRUE: every conjunct is proven by cited evidence.
- `UNAVAILABLE` iff `U` is FALSE: at least one conjunct is proven false.
- `UNRESOLVED` otherwise.

For `A` with an interval-censored availability time `t_avail ∈ (L, R]`:
- TRUE if `R ≤ t`; FALSE if `t ≤ L`; UNKNOWN if `L < t < R`.
Exact time is the degenerate interval. A *typical* latency ("usually within 1–3 minutes") does **not** shrink the interval: it is recorded as `typical` evidence and cannot by itself make `A` TRUE. A scheduled release gives a lower bound only unless a source guarantees dissemination at the scheduled time.

## Error types
- **False-safe** (false-available): system says AVAILABLE, gold is UNAVAILABLE or UNRESOLVED. This is look-ahead risk and the primary harm.
- **False-unavailable**: system says UNAVAILABLE, gold AVAILABLE (lost data, lesser harm).
- **False certification**: any definitive answer where gold is UNRESOLVED (FCR, plan E3).

## Scope exclusions
No restricted or paid content is accessed. Subscriber routes are modelled only from public policy documents. No legal advice.

## Grounding in verified documentation (2026-12-17; see NOVELTY_DOSSIER.md)
Each motivating distinction below is backed by a snapshotted official page (`data/raw_documents/manifest.jsonl`).

| Distinction | Source (doc_id) | What it licenses |
|---|---|---|
| `source_publication` ≠ `route_availability` for SEC website | `sec_webmaster_faq` (S1) | acceptance time is exact; sec.gov availability has **no timestamp** and a typical, unguaranteed 1–3 min lag → `route_availability.state = typical/unknown`, never `exact` |
| Route order changes with policy version | `sec_pds_system` (S2) | from the 2025 PDS spec updates, website precedes PDS; earlier versions may differ → policy versioning with `effective_from` |
| Policy operator change as a version boundary | `sec_pds_system` (S3) | 2027-01-01 Inadev replaces Maximus; a natural before/after policy-version case |
| Recipient ≠ public, access ≠ permission | `bea_embargo_policy` (S5) | authorised officials may access ≤ 30 min before release, but external communication is prohibited → `A` true, `P` false for disclosure/trading purposes |
| Recipient tiers on one route | `bls_api_faq` | registered (v2) vs unregistered (v1) API users differ in limits and features → recipient class changes what is retrievable |
| View mode ≠ route | `fred_realtime_period` (S6) | real-time period = when information was known; FRED current vs ALFRED vintage are views over one provider |
| Validation clock | `usgs_provisional_statement` (S7, partial) | provisional data are subject to revision until approved → `V` for tasks requiring approved data |

Not yet grounded (do not use as motivation until found): BLS "within seconds" posting and lock-up; USGS telemetry-dependent latency; the 2017 PDS-advantage study.
