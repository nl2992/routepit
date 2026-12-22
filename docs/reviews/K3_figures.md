# K3: Figure audit (HKUSTDial figure-designer), 2026-12-21

## Figure 1 (`paper/figures/fig1_routes.pdf`, from `fig1_routes.py`)

1. Type: motivated example. It is the running example of the intro (SEC paragraph: website 1-3 min, API under 1 s, nightly bulk file, PDS after the website), so no new example is introduced.
2. Paradigm: side-by-side "status quo vs ours" over one concrete case (one 10-K, five routes, answer at one cutoff). This fits better than a pipeline figure, which would show the method but not the failure.
3. Layout: route labels left, timeline centre, two answer columns right (RoutePIT, scalar gate), cutoff line at +30 s. Concrete names throughout (accession number, sec.gov, data.sec.gov, PDS).
4. Audit:
   - [x] Vector format: PDF in the paper.
   - [x] Font size: readable at `\textwidth` (figure*), all labels above 8 pt.
   - [x] Colour-blind safe: red/blue/yellow plus text in every answer box; no colour-only encoding.
   - [~] Self-contained caption: complete, but the first sentence describes the setup; the finding (the scalar gate admits the filing on every route at +30 s while the resolver does not) comes third. **Minor.**
   - [x] Honest axis: marked "not to scale" in figure and caption.
   - [x] No chartjunk.
   - [~] **Minor (accuracy of encoding):** the nightly-bulk box spans next 02:00-06:00 ET and is drawn solid ("documented typical window"), but that span is the named practical assumption A3; the documentation says only "republished nightly at about 3:00 a.m." By the caption's own legend it should be hatched, with a small solid mark at about 03:00. The answers do not change (unavailable at +30 s either way).
   - [~] Legend merges the hatched (assumption) and dotted (no documented timing) styles into one entry; the caption separates them. Acceptable.

## Solution-overview figure

The body ends on page 8 with Limitations starting on page 8 (checked at every commit). A pipeline figure (documentation -> compiler -> contract -> verifier -> resolver) would cost about a third of a column and show nothing the method paragraphs do not. Recommendation: no overview figure in the body. A short excerpt of one compiled contract (one possession claim with modality and quote, one scoped policy) would help readers more; it fits in the appendix, not the body.

## Severity summary
- 0 CRITICAL, 0 MAJOR, 3 MINOR.
- K5 actions: (1) redraw the bulk-ZIP window as assumption with a typical mark at ~03:00; (2) lead the caption with the finding; (3) optional appendix contract excerpt if a compiled transfer contract can be shown verbatim from stored output.
