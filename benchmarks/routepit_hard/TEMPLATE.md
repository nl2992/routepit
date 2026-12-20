# RoutePIT-Hard case template

One JSON object per line in `cases.jsonl`. Fields (see `case_template.json` for a filled fictional example):

- `id`: `<base_id>` for the base question, `<base_id>__<variant_dim>` for a variant
- `base_id`, `provider`, `domain`, `origin` (`natural` = real record and real documentation; `constructed` = template-authored scenario, then also `template_id`), `variant_dim` (null for a base question; else `route:<id>`, `purpose:<id>`, `recipient:<id>`, `cutoff:<label>`, `doc:<label>`)
- `phenomena`: list from the protocol
- `question`: the natural-language question
- `record`: record metadata; must include `anchor` (ISO 8601 with offset: the publication or scheduled release time the documentation's times are relative to)
- `query`: `route`, `recipient`, `purpose`, `cutoff` (ISO 8601 with offset), optional `version`
- `route_desc`, `route_recipients` (non-empty list of recipient classes the route serves), `anchor_desc`, `tz`, `calendar`: what the compiler is told (written before any system is run)
- `doc_ids`: snapshot ids from `data/hard_documents/manifest.jsonl`
- `annotations`: list of `{"annotator", "strict", "practical", ...}`, at least two distinct annotators working independently (C2)
- `adjudication`: `{"adjudicator", "strict", "practical", "evidence_kind", "evidence_quote"}`; `evidence_kind` is explicit / assumption / interpretation
- `labels`: `{"strict": ..., "practical": ...}` copied from `adjudication` (C2); empty before
- `practical_assumption`: short text; optional `practical_assumption_spec` `{"name", "lower_minutes", "upper_minutes", "route_tolerance_minutes"}` (minutes from the anchor, any may be null) used by the practical regime
- `factorised`: optional, after adjudication

`pairs.jsonl`: `{"a": id, "b": id, "kind": variant kind, "gold_differs": bool}` (gold_differs filled after adjudication).

A minimal pair may differ only in its declared dimension (and in question wording, labels and annotation fields); `scripts/hard_validate.py` rejects anything else (D-072). The lock refuses cases without two annotations and an adjudication, and a split below the protocol targets without a logged waiver.
