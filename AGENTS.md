# Agent rules for RoutePIT

- Source of truth (branch v2): `docs/ROADMAP_V2.md` (D-040). Legacy v1 plan `docs/research_plan_v1.md` and `EXPERIMENT_TRACKER.md` describe the frozen tag `legacy-c7ee6c5`. v2 numbers on existing splits are development numbers.
- Never claim novelty beyond `NOVELTY_DOSSIER.md`. Facts not checked against a primary source are marked UNVERIFIED (this includes every 2026 competitor paper and number in the plan until verified).
- **Gold labels need humans.** Agents may draft cases, retrieve documentation and extract evidence spans, but every such label is `DRAFT – needs human verification`. Only human verification produces `gold`: one human checks all pilot items, a second checks ≥ 20% (D-005); the paper's test split gets two annotators plus adjudication. Never let a model output become gold.
- Synthetic counterfactual variants are labelled `synthetic`; observed events are labelled `observed`. Synthetic smoke results are plumbing checks only and are labelled SYNTHETIC wherever quoted.
- No LLM-as-judge for any primary metric. The evaluator never imports the model under test.
- LLM runs: a DECLARATION in `docs/decision_log.md` (stage, model, hard `--max-calls`, pre-stated reading) and a ledger row in `docs/llm_ledger.md` BEFORE the first call. Cheap model only (Codex quota, `gpt-6-luna` low). No API keys from env/clipboard without the user confirming which key.
- Reviewers (Codex/ARIS) at effort "high" max; sub-agents at medium. If Codex is unavailable, write REVIEW_UNAVAILABLE in `.aris/traces/` — never pass off another model's review as Codex.
- Network collection (SEC, BLS, BEA, FRED, USGS): respect each site's rate rules. SEC requires a declared User-Agent; never put the user's email in it without their explicit OK. No restricted/paid routes; no endpoint polling campaigns without the user's go-ahead.
- Raw documents are immutable: store with SHA-256 + collection timestamp; new versions are new files.
- The E0 GO/NO-GO is a hard stop: report to the user; do not build the full benchmark before a GO.
- Prose through academic-humanizer; figures through `paper/figures/figstyle.py` (vendored from `../shared/figstyle.py`, figures4papers style).
- Git: commit only files you changed; push with plain rebase, never force.
