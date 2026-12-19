# ACL Responsible NLP Research checklist: draft answers

These are drafted from the paper and repository for the authors to confirm before they enter them in the submission form. Section references are to `paper/main.tex`.

## A. For every submission
- **A1. Did you discuss the limitations of your work?** Yes: the Limitations section, after the Conclusion.
- **A2. Did you discuss any potential risks of your work?** Yes: Ethical Considerations. The main risk is that someone treats benchmark answers or compiled contracts as compliance advice. The paper says it gives no legal advice, and it reports false-safe rates separately.

## B. Did you use or create scientific artifacts?
Yes. We create the benchmark, the resolver and the compilers. We use public data documentation and public records from SEC, BLS, BEA and ALFRED.
- **B1. Did you cite the creators of artifacts you used?** Yes: the Benchmark section and the bibliography (provider documentation cited by URL).
- **B2. Did you discuss the license or terms for use and distribution?** Yes: Ethical Considerations and `benchmarks/DATA_CARD.md`. US federal pages are works of the US government, UK pages are under the Open Government Licence v3.0, and Eurostat pages allow reuse with acknowledgement. FRED/ALFRED and Alpha Vantage pages are released as URL and hash with a fetch script. The proposed licences, still to be confirmed, are MIT for code and CC BY 4.0 for benchmark items.
- **B3. Was use of existing artifacts consistent with their intended use?** Yes. The documentation was written to tell users when and how data is released, and we use it for that purpose.
- **B4. Did you check whether the data contains personally identifying information or offensive content?** Yes. Records are corporate filings, statistical releases and series vintages. The perturbation providers are fictional, and no natural persons appear.
- **B5. Did you provide documentation of the artifacts?** Yes: `benchmarks/DATA_CARD.md`, which covers domains, sources, label regimes, conventions and intended use.
- **B6. Did you report relevant statistics such as the number of examples and splits?** Yes: the Benchmark section and the data card (592 items over five splits, with base-case counts per split).

## C. Did you run computational experiments?
Yes.
- **C1. Did you report the number of parameters and the computing infrastructure?** Partly. gpt-6-luna is a closed model of undisclosed size, called through the Codex CLI. Qwen3-8B (8B parameters, 4-bit) ran locally on one laptop GPU (8 GB) in under one hour. Call counts are in Appendix B.
- **C2. Did you discuss the experimental setup, including hyperparameter search and best-found values?** Yes: Appendix B. There was no hyperparameter search. Prompts and settings were frozen before each stage, and the call caps were declared in advance.
- **C3. Did you report descriptive statistics about your results?** Yes. Ranges over two or three compiler runs, record-clustered bootstrap intervals, exact McNemar tests and per-record descriptive gains.
- **C4. If you used existing packages, did you report the implementation, model and parameter settings?** Yes: Python 3.13 with pydantic, numpy, scipy and jsonschema, listed in `pyproject.toml`; the model settings are in Appendix B.

## D. Did you use human annotators?
Yes, the authors only. No crowdworkers or paid annotators.
- **D1. Did you report the full text of instructions given to participants?** Yes: `docs/pilot_protocol.md` and the second-annotator README are released.
- **D2. Did you report recruitment and payment?** Not applicable. One author checked every label, and no one else was recruited or paid.
- **D3. Did you discuss consent?** Not applicable (author annotation of public documentation).
- **D4. Was the protocol approved by an ethics review board?** Not applicable. No human subjects research.
- **D5. Did you report demographic and geographic characteristics of the annotator population?** Not applicable (a single author annotator).

## E. AI assistants in research or writing
- **E1. Did you use AI assistants in your research, coding, or writing?** **Yes. The authors must confirm the wording.**
  - An AI coding assistant (Claude) wrote and ran much of the code, drafted the benchmark items for human checking, and drafted and revised the paper text.
  - A separate model (gpt-6.1-sol) was used as an external reviewer of drafts.
  - Every gold label was checked by a person, and no model output was used as gold.
  - The paper's own experiments use gpt-6-luna and Qwen3-8B as the systems under test.
