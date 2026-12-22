1. **File:** `paper/sections_v2/stat_checks.tex`  
   **Quote:** “We check five requirements for the headline comparison”  
   **Why:** Frames the appendix as satisfying an assessment checklist rather than analysing results.  
   **Replacement:** “We analyse the headline comparison”

2. **File:** `paper/sections_v2/stat_checks.tex`  
   **Quote:** “, so the five-point requirement holds for strict labels only.”  
   **Why:** Reports success against an internal requirement. The preceding differences and intervals already establish the result.  
   **Replacement:** “.”

3. **File:** `paper/sections_v2/method_v2.tex`  
   **Quote:** “We wrote the prompt once, evaluated it, allowed ourselves one declared revision designed from its errors, and froze the revision whatever it scored; both versions are reported.”  
   **Why:** “Allowed ourselves” and “whatever it scored” defend the authors’ conduct. Retain the development procedure directly.  
   **Replacement:** “The prompt was revised once using development errors and then frozen; both versions are reported.”

4. **File:** `paper/main.tex`  
   **Quote:** “The v2 prompt was revised once, from gpt-6-luna's errors, and then frozen whatever it scored; deepseek-flash and gemma3:12b saw only the frozen prompt.”  
   **Why:** The freeze needs disclosure, but “whatever it scored” is self-justification.  
   **Replacement:** “The v2 prompt was revised once using gpt-6-luna's errors, then frozen for deepseek-flash and gemma3:12b.”

5. **File:** `paper/sections_v2/results.tex`  
   **Quote:** “The gpt-6-luna rows for the frozen prompt are in-sample, because its one revision was designed from gpt-6-luna's errors on these splits (\S\ref{sec:benchmark}).”  
   **Why:** Repeats the development-status disclosure already given in the benchmark section, table caption and Limitations. Keep the caption so the rows remain clearly marked.  
   **Replacement:** DELETE

6. **File:** `paper/sections_v2/results.tex`  
   **Quote:** “(a subset chosen after seeing the results, to be replicated on the locked test)”  
   **Why:** The post-hoc status is necessary; the replication promise adds reassurance rather than evidence.  
   **Replacement:** “(a post-hoc subset)”

7. **File:** `paper/sections_v2/results.tex`  
   **Quote:** “; the locked test, not these numbers, will decide it.”  
   **Why:** Answers an anticipated objection through a future evaluation. The preceding registration statement and the benchmark’s unbuilt-test disclosure suffice.  
   **Replacement:** “.”

8. **File:** `paper/sections_v2/results.tex`  
   **Quote:** “but leaves no purpose pair with different gold answers, so it removes the test rather than passing it.”  
   **Why:** “Passing it” frames label sensitivity as a defence against gaming the evaluation. State the consequence directly.  
   **Replacement:** “but leaves no purpose pair with different gold answers.”

9. **File:** `paper/sections_v2/stat_checks.tex`  
   **Quote:** “They apply to RoutePIT-Hard, and we did not tune against them.”  
   **Why:** The final clause is a self-certification of process. Preserve the criteria’s intended scope.  
   **Replacement:** “These criteria apply to RoutePIT-Hard.”

10. **File:** `paper/sections_v2/results.tex`  
    **Quote:** “Monotone is not the same as right:”  
    **Why:** Pre-empts an interpretation that the following accuracy comparison already resolves. Preserve the reference-contract qualification that follows.  
    **Replacement:** DELETE

11. **File:** `paper/sections_v2/theory.tex`  
    **Quote:** “The bound is elementary; what matters is its size on natural documentation.”  
    **Why:** Apologises for the proposition’s simplicity and tells the reader how to value it. The following table introduces its empirical use.  
    **Replacement:** DELETE

12. **File:** `paper/sections_v2/theory.tex`  
    **Quote:** “, which is the reason those sets exist.”  
    **Why:** Justifies benchmark construction inside the interpretation of a formal bound.  
    **Replacement:** “.”

13. **File:** `paper/sections_v2/theory.tex`  
    **Quote:** “The proposition says nothing about compilation.”  
    **Why:** Repeats the section opening’s explicit restriction to resolver properties given a contract. Keep the assumptions and subsequent discussion of their failures.  
    **Replacement:** DELETE

14. **File:** `paper/main.tex`  
    **Quote:** “; no model was called and the frozen code was not changed”  
    **Why:** Defends the integrity of an analysis already described as resolving cached contracts with selected rules disabled.  
    **Replacement:** DELETE

15. **File:** `paper/main.tex`  
    **Quote:** “$^\S$Added after review and run on the 92 Acc$_4$ items only;”  
    **Why:** Reviewer chronology does not explain the experiment. Preserve its evaluation scope.  
    **Replacement:** “$^\S$Run on the 92 Acc$_4$ items only;”

16. **File:** `paper/main.tex`  
    **Quote:** “A stronger direct prompt, added after review, that judges access, permission and validity separately”  
    **Why:** Presents the baseline as a response to review rather than by its operation.  
    **Replacement:** “A decomposed direct prompt that judges access, permission and validity separately”

17. **File:** `paper/main.tex`  
    **Quote:** “Added after review, one run each.”  
    **Why:** Internal review history interrupts the transfer-table caption.  
    **Replacement:** “One run each.”

18. **File:** `paper/main.tex`  
    **Quote:** “The same authors wrote both, knowing what v1 can express; to limit this, one of the five templates (a weekly batch window) is deliberately outside v1's format.”  
    **Why:** The authorship disclosure matters; “to limit this” turns a design choice into an assurance against bias.  
    **Replacement:** “The same authors wrote both, knowing what v1 can express; one of the five templates (a weekly batch window) is outside v1's format.”

19. **File:** `paper/main.tex`  
    **Quote:** “These transfer labels, like the rest, are checked by one annotator and remain provisional.”  
    **Why:** Repeats the annotation scope after the contested readings and sensitivity analyses have already been disclosed. Keep the canonical Annotation and Limitations disclosures, including agreement and unadjudicated disagreements.  
    **Replacement:** DELETE

20. **File:** `benchmarks/DATA_CARD.md`  
    **Quote:** “The checks were recorded on 2026-12-18 in `docs/decision_log.md`, D-013, D-023 and D-028.”  
    **Why:** Internal decision IDs belong in the process log, not the released data card.  
    **Replacement:** “The checks were recorded on 2026-12-18.”

21. **File:** `benchmarks/pair_adjudication/README.md`  
    **Quote:** “and the A3c flag `purpose_silent_flag`”  
    **Why:** “A3c” is an unexplained internal analysis identifier. The actual field name and its explanation are useful release documentation.  
    **Replacement:** “and `purpose_silent_flag`”

22. **File:** `benchmarks/rp2_purpose/README.md`  
    **Quote:** “# RP2: purpose and exception reasoning set”  
    **Why:** The title exposes an unexplained roadmap identifier. Preserve existing paths and script names for usability.  
    **Replacement:** “# Purpose and exception reasoning set”

23. **File:** `benchmarks/rp2_purpose/README.md`  
    **Quote:** “A system that improves overall accuracy while its `permission_only` errors stay flat has not improved purpose reasoning.”  
    **Why:** Sounds like a rebuttal to an anticipated result claim and repeats the preceding requirement to separate permission accuracy.  
    **Replacement:** DELETE

24. **Sections that are fine:** The problem formulation, core method definitions, substantive Limitations, Ethical Considerations and licence disclosures are fine. Keep the verifier blind spots, contested-label discussion, annotation agreement and unbuilt locked-test status. `README.md`, `benchmarks/pilot/README.md` and `benchmarks/second_annotator/README.md` are also fine; procedural instructions needed to reproduce results or preserve annotation blindness are appropriate.

Overall verdict: The substantive disclosures are appropriate; cut repeated caveats, reviewer chronology and process self-justification while retaining the evidence and its limits.