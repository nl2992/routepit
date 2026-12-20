# RoutePIT-Hard case template

One JSON object per line in `cases.jsonl`. Fields (see `case_template.json` for a filled fictional example):

- `id`: `<base_id>` for the base question, `<base_id>__<variant_dim>` for a variant
- `base_id`, `provider`, `domain`, `variant_dim` (null for a base question; else `route:<id>`, `purpose:<id>`, `recipient:<id>`, `cutoff:<label>`, `doc:<label>`)
- `phenomena`: list from the protocol
- `question`: the natural-language question
- `record`: record metadata, including the anchor fields (publication date or scheduled release time, time zone)
- `query`: `route`, `recipient`, `purpose`, `cutoff` (ISO 8601 with offset), optional `version`
- `route_desc`, `anchor_desc`, `tz`, `calendar`: what the compiler is told (written before any system is run)
- `doc_ids`: snapshot ids from `data/hard_documents/manifest.jsonl`
- `labels`: `{"strict": ..., "practical": ...}` filled only after adjudication (C2); empty before
- `practical_assumption`: short text
- `factorised`: optional, after adjudication

`pairs.jsonl`: `{"a": id, "b": id, "kind": variant kind, "gold_differs": bool}` (gold_differs filled after adjudication).
