# Adjudication

`sheet.csv` lists every item where the released label and the second annotator's label differ (`label_original`, `label_second`).

For each row, read the question and the listed documents, then fill:
- `adjudicated_label`: AVAILABLE, UNAVAILABLE or UNRESOLVED, under the same conventions and named assumptions as the original labels.
- `reason`: one sentence, quoting the passage relied on.
- `adjudicator`: your initials.

Rebuild the list with `python scripts/make_adjudication_sheet.py` (filled rows are kept).
