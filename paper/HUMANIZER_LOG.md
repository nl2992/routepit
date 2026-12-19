# Humanizer pass 1 (2026-12-18), per ACL-27/STYLE.md

Audit of paper/main.tex (body, figure captions excluded):
- Em-dashes: 0. Hype words (novel, significant, demonstrate, moreover, furthermore, extensive, crucial, robust, leverage): 0. "first" and "prove" appear only literally ("first appears", "proves nothing").
- Sentences over 30 words: 11 real ones (others were heading merges in the counter).

Rewrites (meaning, numbers and cite keys unchanged): split each long sentence into two or three. Abstract (3), Introduction (3), contribution (2), Problem (1), Contracts (1), Benchmark (2), Metrics (1).

Not changed: the claim-evidence discipline items wait for real results (every empirical claim will need a number, a table and a run ID).

## Pass 2 (2026-12-18)
Scope: text added since pass 1 (abstract results, benchmark splits, results, perturbation section, related work). Checks: no em-dashes, no listed hype words. Four sentences over 30 words split; no numbers or citations changed.

## Pass 3 (2026-12-18)
New prose from the pre-submission fixes and the appendix: no em-dashes, removed "clearly", replaced "fail"/"dominated" with numbers or plainer wording.

## Pass 3 (2026-12-18, detect-only, incremental)
Scope: abstract additions, transfer label-sensitivity paragraph, weekly-window example, "A second model family" paragraph, Ethical Considerations. Doc type: academic paper; no voice fingerprint applies (journal corpus does not fit paper prose); generic defaults. Tier 1: 0 hits. Tier 2: 1 tailing negation ("not only on compilation") rewritten. No em dashes. Numbers and claims unchanged.
