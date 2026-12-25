# Actor-critic loop: language, formatting, visuals, ACL fit (from 2026-12-25)

**Critic:** a fresh Opus agent each round. It reads only the compiled manuscript: the pdftotext dump plus page images of the body pages (1 to 9) and every page that holds a figure or table. It does not see logs, ledgers or earlier reviews.

**Actor:** a Sonnet agent. It implements the critic's findings in `paper/` (tex and `paper/figures/*.py`), keeps every number traceable, and writes nothing about labels or human items.

**Lead (Opus, main session):**
- verifies the actor's diff;
- runs the checks:
  - the Discussion ends on page 8;
  - 0 undefined references;
  - 0 em-dashes;
  - pytest gives 103 passed;
  - changed figures are viewed rendered;
- saves the review as `AC_R<n>_<date>.md`;
- logs a D-entry, commits and pushes.

## Critic scope

The critic judges presentation only:
- prose clarity and concision, with writing that is not defensive;
- structure and flow;
- figure and table design and legibility at print size;
- caption quality;
- LaTeX formatting;
- ACL conformance: anonymity, page limit, Limitations section, citations, appendix use, the responsible-NLP framing.

The critic does not ask for new experiments.

## Actor rules

- **Anti-defensive writing.** Lead with what works. Cut hedges, stacked caveats and apology clauses. Each limitation is stated once, in Limitations, and nowhere else.
- **Positive only** governs emphasis, not omission. No number changes without the raw file, and no new claims.
- **Style:** zero em-dashes; research-writing-skills prose rules. Figures go through `figstyle.py` in the figures4papers Misc style.
- **Page fit:** the Discussion and Conclusion end on page 8.

## Stop rule

Stop when either condition holds; the hard cap is 6 rounds:
- the critic's presentation score is at least 8/10 with no CRITICAL or MAJOR finding;
- two rounds in a row produce no CRITICAL or MAJOR finding.

## Critic prompt (fixed; change only the folder)

You are a senior ACL/EMNLP area chair and a professional scientific editor. Read ONLY the files in FOLDER:
- `paper.txt`, the full text of a submitted long paper;
- the `page-NN.png` images of its pages.

Open no other file and do not search the web.

Judge presentation only, not the science:
- prose (clarity, concision, defensive or hedging writing, repetition, jargon before definition);
- structure and flow, and whether the first page states the contribution;
- every figure and table: legibility at print size, design, whether it carries its point, and caption quality;
- LaTeX and typography;
- ACL conformance: anonymity, an 8-page body, a Limitations section, citations, appendix use.

Output:
1. `Presentation score: X/10`.
2. A list of findings, each tagged CRITICAL, MAJOR or MINOR. Each one quotes the text, or names the figure, table or page, and gives the exact fix, written as replacement text where possible.
3. The five changes that would most improve the paper's presentation.

Do not ask for new experiments. Keep it under 1,500 words.
