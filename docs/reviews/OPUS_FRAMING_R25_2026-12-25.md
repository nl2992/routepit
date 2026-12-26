# Opus framing review, R25 (2026-12-25)

**Score: 7/10 (ACL main). Verdict: almost.** The story holds together: typing time removes false-safe calls, the prompt is the most accurate use, and compiling is the safe, reusable, fast use. Three scope slips in the intro and abstract are factual overclaims and must be fixed. Several strong numbers are understated or buried.

## 1. Coherence of the story

1.1 **Abstract, l.11-34.** The headline arrives at l.11 and the abstract then stacks eight numbers in one run, so the reader loses the two-use structure. Proposed abstract tail (same length, all numbers kept):
"Typing every stated time as guaranteed, scheduled or typical removes false-safe calls (admitting a record that is not provably usable), and the semantics works in two ways. In a direct prompt it is the most accurate: for deepseek-flash, the timing categories alone take false-safe calls on a timing-wording set from 8 to 0, and the full typed rules answer all 126 items correctly, against 105 when the model reads the documentation first. Compiled once per access route, its contracts also score 126 of 126 and, on real documentation from 12 providers, make no false-safe call at a labelled time on any of the 58 records. Compiling pays off after about 1.5 questions per route (1.4 s per question against 10.9 s), with every non-empty quote located in the source."
Move "separates possession from permission and scopes every policy" into the preceding sentence on the semantics.

1.2 **§7 headings** (7.1 removes false-safe calls; 7.2 works in a prompt, contracts stay safe; 7.3 buys reuse) line up with the abstract. Good. Keep them.

1.3 **Conclusion, l.607-621.** It names only one accuracy win ("the most accurate system on transfer providers under practical labels"). The body supports more (see 3.1).

## 2. Overclaims and understatements

2.1 **Overclaim. Abstract l.27-29:** "typed-semantics systems are the most accurate on transfer providers in both label regimes (86 strict, 87 practical, with no false-safe call)." The 86 is *per-question extraction* (Table 17, one run, 11 times the tokens, a compiler variant). The sentence directly follows "its contracts make no false-safe call", so a reader takes 86 to be the per-route compiled contracts, which score 80-84 (Table 2). Rewrite: "and the typed-rules prompt is the most accurate system in Table 2 on transfer providers in both label regimes (85 strict, 87 practical of 95, with no false-safe call)." This is true from Table 2 alone, and the paper's headline no longer rests on an appendix-only arm.

2.2 **Overclaim. Intro l.89-92:** "Typing the time makes reading safe, in both uses of the semantics: in a prompt it gives the most accurate answers". On held-out strict, plain direct (77) and documentation first (76) beat the typed-rules prompt (74), and the typed-rules prompt makes 1 practical false-safe call on held-out (Table 2). Rewrite: "Typing the time makes reading safe in both uses of the semantics: in a prompt it gives the most accurate answers on transfer providers and on held-out providers under practical labels; compiled, it gives contracts that admit no unsupported record at a labelled time."

2.3 **Overclaim. Contribution (3), l.114-119:** "typed-semantics systems are the most accurate in both label regimes". This is unscoped, and held-out strict contradicts it (77 plain vs 74 typed, 69-72 contracts). Rewrite: "...the most accurate on transfer providers in both label regimes...".

2.4 **Understatement. Table 2 caption and §7.2 l.492-495:** "at least as accurate as those contracts in every column". In fact the typed-rules prompt is strictly higher than the contract range in all four columns (85 vs 80-84, 87 vs 72-82, 74 vs 69-72, 82 vs 72-75). Rewrite the caption: "...and the typed-rules prompt is more accurate than those contracts in every column."

2.5 **Understatement. §7.2 "Other compilers", l.533-537:** "gemma3:12b practical gains of 0.14-0.24". Table 2 shows gemma3:12b going from 35 to 48-55 on transfer practical (0.14-0.21) and from 38 to 60-64 on held-out practical (0.26-0.30). The stated range matches neither split. The larger wins are missing too: held-out strict goes from 19 to 50 right, and false-safe calls fall from 19 to 0 (strict) and from 47 to 0-2 (practical). Either the range is per-record bootstrap means, in which case say so, or it should be corrected. Proposed: "gemma3:12b contracts raise held-out strict accuracy from 19 to 50 of 86 and cut its false-safe calls from 19 to 0."

2.6 **Check. Abstract l.32-34:** "answers that never move backwards in time" is stated without condition. Monotonicity holds under the §4 condition and was measured on 14 sequences. Rewrite: "and answers that never move backwards as the decision time advances (Table 3)". This adds no length.

2.7 **Verified as supported:** 8 to 0, 126/126, 105, 111 to 119, 58 records and 12 providers, no labelled-time false-safe call for deepseek-flash contracts, 1.4 vs 10.9 s (7.8x, so "nearly eight times" is fine), 88/88 quotes, 34 of 35 available records, 3 of 14 backward sequences, and the 5.1% bound (Clopper-Pearson across eight cells, appendix).

## 3. Showing the positive result more strongly with existing numbers

3.1 **Conclusion l.614-616.** Add the held-out win: "the most accurate system on transfer providers in both label regimes and on held-out providers under practical labels (82 of 86)". This costs about eight words. To make room, cut "RoutePIT-Hard, the locked test on providers chosen and annotated by other people, is the next step", which Limitations already states.

3.2 **§7.2 l.505-507, "finds 34 of the 35 practically available records, so its safety does not come from abstaining."** This is the best answer to the "safe by abstention" objection. Put it in the intro after "no false-safe call": "...with no false-safe call while finding 34 of 35 available records". Cut "per question, with its quotes attached" (l.105-106) to compensate.

3.3 **§7.1 l.485-489.** The NLI contrast (40 strict false-safe calls, and on those 40 items contracts answer 30-34 correctly and admit none) is a real-documentation result for the typing claim, but it sits mid-paragraph. Start the paragraph with it: "On real documentation, typing turns 40 false-safe calls into 30-34 correct answers: clause-level NLI, which has no modality, admits 40 records it should not on transfer, and deepseek-flash contracts answer 30-34 of those correctly and admit none (Table 14)."

3.4 **§7.2 "Safety beyond defaults", l.574-579** (17 and 20 vs none, p < 10^-4). This is strong evidence against the defaults objection. Point to it from Limitations l.649-651 (see 4.3).

## 4. Negative or self-undermining sentences

4.1 **Limitations l.623:** "All results are development results (§5)". Rewrite: "The pilot, transfer and synthetic splits informed the v2 design (§5); the held-out split ran only after the freeze, and RoutePIT-Hard, a locked test, awaits providers chosen and annotated by other people."

4.2 **§7.2 "Route pairs", l.508-512:** "Contracts read the route: ... 12 strict and 10-12 practical, against 11-12 and 12-13 for documentation first." The heading claims a win that the practical numbers do not give. Rewrite: "Contracts read the route: on the 14 transfer route pairs, deepseek-flash contracts get both members right on 12 strict, at or above documentation first (11-12), and on 10-12 practical (documentation first 12-13; Table 9)."

4.3 **Limitations l.649-651:** "At labelled times, weak compilers' safety comes mostly from defaults the null contract shares." Rewrite: "Where weak compilers cannot read a route, their contracts fall back on the null contract's safe defaults; beyond those questions, contracts make no false-safe call (§7.2)."

4.4 **§7.2 l.550-553:** "their false certifications (9-10 strict on held-out, against 5-8 for direct answers)". The comparison makes the paper volunteer a deficit. Rewrite: "Their definitive errors are cautious: every false certification (9-10 strict on held-out) denies rather than admits a record (Table 2)."

4.5 **Limitations l.646-647:** "Whether stored quotes help a person find errors is unmeasured." Cut it. That saves a line for 3.1.

## 5. Presentation

5.1 **Time zones, Limitations l.634-635:** "only the compiler received time zones in the baseline comparison" conflicts on its face with §7.1 and Table 1 "Direct, typed rules + time zones". Specify: "the documentation-first baseline received no time zones."

5.2 **Abstract l.21:** "with the full typed rules" should be "with the typed rules and time zones", to match Table 1's row name and the intro.

5.3 **§7.3 l.584-586:** "a deepseek-flash route costs 1.4 s per question over 95" reads as 95 questions per route. Rewrite: "on transfer, deepseek-flash contracts cost 1.4 s per question averaged over all 95 questions, compile time included".

5.4 **Figure 2 banner:** "126 of 126 with no false-safe call" names no subject. Rewrite: "Typed prompt and contracts: 126 of 126, no false-safe call; deepseek-flash contracts: none at a labelled time on 58 real records".

5.5 **Table 2:** the bold for "best Right per column" does not survive in text extraction. Confirm it marks typed rules (85, 87, 82) and plain direct (77, held-out strict). The parsed gpt-6-luna and gemma3:12b rows are hard to read. Check that their row labels sit on the same line as their numbers.

5.6 **Terms:** "typed semantics", "typed rules" and "typed-rules prompt" are used in different places for the same arm. Define "typed-rules prompt" once in §6 and use only that name in §7, the abstract and the conclusion.
