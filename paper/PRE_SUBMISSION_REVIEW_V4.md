# Pre-submission review V4 (HKUSTDial pre-submission-reviewer), 2026-12-21

Paper: `paper/main.tex` + `sections_v2/*.tex` at f463ede. Paradigm: STEM / technical (method + benchmark), ACL long, 8-page body.
Venue fit: semantic parsing of documentation into executable specifications is in scope for ACL. No external reviewer was
called. The retrieval-grounded novelty and citation checks were not rerun here; positioning follows `NOVELTY_DOSSIER.md`
and the M3 citation check.

## Summary
- CRITICAL: 0
- MAJOR: 4 (one human-blocked)
- MINOR: 7
- Top three fixes: (1) overfull appendix table and paths; (2) split-statistics table; (3) benchmark comparison table.

## Dimension 1: Macro logic
| # | Finding | Severity | Suggested fix |
|---|---|---|---|
| 1 | Related Work positions RoutePIT in prose ("We sit between these", l.94) but has no table comparing prior benchmarks on route-conditioning, purpose scope, three-valued answers, minimal pairs, real documentation, executable output | MAJOR | Small comparison table (body if it fits, else appendix with a pointer) |
| 2 | "The benchmark has six splits and 718 items in all" (l.128) gives sizes but no label distribution; strict labels are skewed (pilot 6 / 43 / 132 AVAILABLE / UNAVAILABLE / UNRESOLVED, transfer 4 / 50 / 41) and the Safety bound depends on it ("only 4 strict gold answers are AVAILABLE") | MAJOR | Split-statistics table (items, base cases, providers, real/synthetic, label distribution) in the appendix and one body sentence |
| 3 | "one annotator checked all 592 items. We have not measured agreement" (l.136) | MAJOR (human-blocked) | Second annotation (form in `human_tasks/`); disclosed in Limitations already |
| 4 | Results subsections state findings in prose but have no one-line takeaways | MINOR | One bolded *Finding N:* sentence per experiment, from existing claims |
| 5 | Intro challenges paragraph ("We built the format around the errors of our own earlier compilers", l.59) points to the appendix and leaves checkability implicit | MINOR | Wording only, if no line cost (K2) |

Attribution: the headline gain is isolated by the timing/policy oracle swaps (Exp. 2) and verifier ablations (Exp. 3); claims are bounded ("development results", "these four providers"). No overclaim found.

## Dimension 2: Writing details
| # | Finding | Severity | Suggested fix |
|---|---|---|---|
| 1 | Experiment 4 is one paragraph of about 20 lines covering cost, caching, stale contracts, monotonicity and replay (results.tex l.92) | MINOR | Split into three paragraphs: cost and caching; change detection; monotonicity and replay |
| 2 | Exp. 1 opening cites Table~\ref{tab:v2transfer} twice in three sentences (l.44) | MINOR | Drop the second reference |
| 3 | "Table~\ref{tab:v2other} covers the synthetic splits (the pilot is discussed in Appendix...)" repeats the caption's "Pilot results are in Appendix" (l.76, l.72) | MINOR | Drop the parenthesis |

## Dimension 3: English grammar
| # | Finding | Severity | Suggested fix |
|---|---|---|---|
| 1 | Rule 4 (sentence complexity): "A direct prompt with the documentation moved first (...) had 77\% of its prompt tokens served from cache; if a cached token costs 0.1--0.25 ..., a question costs ..., a compile pass about a quarter ..., and compiling pays off after 3--3.4 questions per route" (l.92) | MINOR | Split after "served from cache." |
| 2 | Rule 4: sentence starting with a lowercase model name, "falls with use. deepseek-flash used 8{,}057 tokens" (l.92) | MINOR | "With deepseek-flash, a compile call used ..." |

## Dimension 4: LaTeX format
| # | Finding | Severity | Suggested fix |
|---|---|---|---|
| 1 | Overfull hbox 57 pt: Table~\ref{tab:blind} (theory.tex l.19-31) runs into the margin; five more overfull lines (12-38 pt) from `\texttt{experiments/...}` paths in theory.tex and stat_checks.tex | MAJOR | `\resizebox{\columnwidth}` or shorter headers for the table; `\path|...|` instead of `\texttt` so paths break |
| 2 | 0 undefined references; Limitations starts on page 8; citations use natbib `\citep` consistently | pass | none |

## Dimension 5: Figure quality
| # | Finding | Severity | Suggested fix |
|---|---|---|---|
| 1 | Figure 1 bulk-ZIP box (next 02:00-06:00 ET) is drawn solid ("documented typical window") although that span is named assumption A3; the documentation says "about 3:00 a.m." | MINOR | Hatched span with a solid mark at ~03:00 (K3) |
| 2 | Figure 1 caption's first sentence describes the setup; the finding comes third | MINOR (counted in K3) | Lead with the finding |

## Banned-vocabulary and em-dash scan
Full scan of main.tex and all sections_v2 files: 0 em-dashes; "yet" twice, both as "has not been built yet" / adverbial, not a connector; no other listed words.

## Final score (1-10)
7

## Submission recommendation
Needs 1-2 days more work on text and layout (items D1.1, D1.2, D4.1, and the minors), plus the human second annotation for D1.3.
