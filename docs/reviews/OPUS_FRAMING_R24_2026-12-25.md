# Opus framing review R24 (2026-12-25)

**Score: 6.5/10 for ACL main. Verdict: almost.** The paper now has a clear positive story: typed time makes reading safe, in a prompt or compiled. Four headline sentences go further than the tables, though, and an ACL reviewer will catch them. Fixing them costs no experiment, and several stronger numbers that already exist are buried in the appendix.

## 1. Coherence of the story

1.1 **Abstract, lines 007–016.** The headline ("Typing the time makes a model safe") only arrives about halfway through the abstract. Before it come six lines of format detail. Rewrite of lines 007–016: "We present RoutePIT, a typed semantics for route-conditioned availability with three answers (AVAILABLE, UNAVAILABLE, UNRESOLVED), and a benchmark of 718 items. Typing every stated time as guaranteed, scheduled or typical removes false-safe calls (admitting a record that is not provably usable). The semantics also separates possession from permission and scopes every policy. It works in a direct prompt, or compiled once per access route into a contract that code evaluates."

1.2 **Two protagonists.** The typed prompt wins on accuracy and the contracts win on safety. The story holds together only if the semantics is the hero and the prompt and the contract are its two deliveries. §7.2's heading already says this. Say it once more in the intro, right after "Typing the time is what makes reading safe.": "Both ways of using the semantics benefit: in a prompt it gives the most accurate answers, and compiled it gives contracts that never admit an unsupported record at a labelled time."

1.3 The §7 headings (7.1 removes false-safe calls; 7.2 works in a prompt, contracts stay safe; 7.3 reuse and monotone answers) line up with contribution (3) and with the conclusion. Keep them.

## 2. Overclaims (factual; must fix)

2.1 **"most accurate system on transfer providers … (87 of 95)"**: abstract l.026–028, intro l.094–096, contribution l.110–111, conclusion l.611–612. This holds only under practical labels, and by one answer over the better documentation-first run (87 vs 86; App. F). Under strict labels, per-question extraction scores 86 against the typed prompt's 85 (Table 17), and the plain contracts reach 80–84. Rewrite: "the typed-rules prompt is the most accurate system on transfer providers under practical labels (87 of 95), and a typed-semantics system tops both label regimes (per-question contracts: 86 strict)." This also strengthens the claim (see 3.1).

2.2 **"they make no false-safe call on any of the 58 records"**: abstract l.024–026; intro l.093; conclusion l.608–609 ("none on any real record"); Fig. 2 banner. The body adds a qualifier: "at a labelled time" (§7.2, App. F). At 112 unlabelled times the contracts make 6 strict false-safe answers per run (§7.2, l.547–550). Also, "they" reads as all compiled contracts, but qwen3:8b and gemma3:12b post-freeze repair make 2 each (§7.2, l.553–556). Rewrite: "deepseek-flash's contracts make no false-safe call at a labelled time on any of the 58 records." Fig. 2 banner: "126 of 126 with no false-safe call · deepseek-flash contracts: no false-safe call at a labelled time on any of 58 real records".

2.3 **"Typing the time makes a model safe"**: abstract l.016. The evidence is one model on a synthetic set. On real documentation the typed-rules prompt makes 1 practical false-safe call on held-out (Table 2). Rewrite: "Typing the time removes false-safe calls: given the typed rules, deepseek-flash answers…"

2.4 **"up from 105 with 8 such calls"**: abstract l.020–021. The 126 arm also received C1–C4 and time zones, which the 105 arm did not (Limitations l.630–633). The clean, unconfounded result is the next clause: modality rules alone take false-safe calls from 8 to 0 under the same headers (§7.1). Lead with that: "the timing categories alone take its false-safe calls from 8 to 0, and with the full typed rules it answers all 126 items correctly, against 105 when it reads the documentation first."

2.5 **"with every quote located in the source"**: abstract l.031. The body says 88 of 88 *non-empty* quotes, with 47 quote fields empty (§7.3, App. D). Rewrite: "every non-empty quote located in the source".

2.6 **Contribution (3), "typing the time removes every false-safe call on timing wordings"**. That holds for deepseek-flash. gemma3:12b contracts make 12 per run until repair (App. F). Add "for deepseek-flash" or "with the typed rules or the checker".

2.7 **§7.2, l.491–494, "Contracts match the plain and documentation-first prompts in accuracy … (strict gains of 0.00 to +0.08 …)"**. Only the strict gains are cited. Practical gains run from −0.15 to +0.03 (App. F). The claim of parity still holds because every interval includes zero, so cite both regimes: "Contracts are statistically level with the plain and documentation-first prompts at 14 records: every paired interval includes zero in both regimes (Appendix F)."

## 3. Positive results that could be shown more strongly

3.1 **Typed semantics tops the transfer table in both regimes.** Per-question extraction (the contract format, 86 strict, 0 FS) is the best strict system, and the typed prompt is the best practical one (Table 17). Add to §7.2 Transfer: "Typed-semantics systems lead both regimes: per-question contracts are right on 86 strict and the typed-rules prompt on 87 practical, both with no false-safe call."

3.2 **Safety without lost recall.** The typed prompt finds 34 of 35 practical AVAILABLE answers on transfer with 0 false-safe calls (App. F; Table 17 Rec). This answers the obvious objection that the system is safe only because it abstains. Add to §7.2: "It finds 34 of the 35 practically available records with no false-safe call, so its safety does not come from abstaining."

3.3 **NLI head-to-head.** §7.1 reports NLI's 40 strict false-safe calls but not Table 14's result: "deepseek-flash contracts answer 30–34 of those 40 correctly and admit none."

3.4 **Checker on small models (buried in App. D).** It removes all 53 unchecked false-safe calls for qwen3.5:4b and 116 of 118 for qwen3:8b. Replace §7.2 l.564–566 ("phi4-mini and llama3.2:3b stay close to the null contract…") with: "The checker removes all 53 of qwen3.5:4b's unchecked false-safe calls and 116 of qwen3:8b's 118 (Appendix D)." The null-contract detail stays in App. D.

3.5 **Robust to the annotator.** Under the second annotator's blind strict labels on 52 pair items, the typed-rules prompt ranks first (45), and unchecked contracts make no false-safe call under either labelling (App. F). One body sentence in §7.2 would close off the label-validity attack.

3.6 **Table 2 caption** leads with the comparison and not with the safety result. Rewrite: "deepseek-flash's contracts make no false-safe call at a labelled time in any column, and the typed-rules prompt is at least as accurate as those contracts in every column. Right: …"

3.7 **Table 18.** On the questions the null contract gets wrong, the typed prompt is right on 46 of 54 strict with 0 false-safe calls, the best in the table. This belongs in §7.2 "What reading buys".

## 4. Negative or self-undermining phrasing in the body

4.1 **§4, l.312–314:** "It helps weak compilers; its scope-wording rules improve accuracy under our labels for no model." Rewrite: "Its guarantee check removes gemma3:12b's false-safe calls on the pilot and modality set; the scope-wording rules can be switched off without adding a false-safe call (Arm B, Appendix D)."

4.2 **§7.2, l.534–537:** "The typed-rules prompt is nearly as safe: …" Rewrite: "The typed-rules prompt is also safe on transfer, with no false-safe call, and makes one practical call on held-out (Table 2)."

4.3 **§7.2, l.515–518:** "come within 4 answers of its 76 on held-out while reading the route themselves." Rewrite: "and on held-out reach 72–75 of its 76 while reading the route from documentation, not inheriting it from H1–H5."

4.4 **§7.2, l.552–556:** "make no more practical false-safe calls than the null contract, except…" Rewrite: "Checked gpt-6-luna and qwen3.5:4b contracts make no false-safe call at a labelled time on transfer; a qwen3:8b run and gemma3:12b's post-freeze model repair make 2 each."

4.5 **App. D, l.1005:** "so this gain is not robust either." Rewrite: "so this gain depends on the 8 adjudicated cells." (Appendix wording, low priority.)

## 5. Presentation

5.1 **Table 1** compares 105 (neutral headers) with 119 (variant headers) without saying so. A reader credits the rules with 14 answers when the same-header gain is 8 (111 to 119). Add to the caption: "Documentation first scores 111, with 8 false-safe calls, under the variant headers the modality-rules arm saw."

5.2 **Fig. 2 banner:** see 2.2.

5.3 **Table 2:** in the extracted text, the gpt-6-luna and gemma3:12b rows have their values shifted off the row labels. Check the alignment in the PDF and confirm that the bold falls on typed rules for transfer and held-out practical.

5.4 **§7.3:** add a single-clause definition of "break-even (questions per route at which compile plus resolve wall time falls below direct answering)". The abstract uses the number before the reader knows how it is measured.

5.5 **Abstract, l.016–018:** "deepseek-flash" appears without introduction. Write "the DeepSeek API model deepseek-flash" on first use, as the intro does.
