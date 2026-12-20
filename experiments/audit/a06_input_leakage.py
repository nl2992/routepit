"""ROADMAP_V3 06 (zero calls): audit every model input for answer leakage.
Scans all cached prompts (experiments/llm_cache) and benchmark items for: (1) document headers whose ids encode the
variant (modality, guarantee, purpose); (2) label or gold fields in record metadata or question text; (3) practical
assumption texts that are label-pure; (4) label words inside documentation bodies."""
import collections
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEM = {"typical": "modality", "sched": "modality", "dateonly": "modality", "nlt": "modality", "by": "modality",
       "window": "modality", "window_para": "modality", "trade": "purpose", "pub": "purpose", "pubp": "purpose",
       "nightly": "timing", "same": "timing"}
VARIANT_CODE = re.compile(r"__([a-z_]*?)(\d*)(p?)$")
out = {"note": "zero calls", "doc_headers": {}, "prompts": {}, "items": {}, "assumptions": {}, "doc_bodies": {}}

# (1) document headers shown to models
hdr = collections.defaultdict(lambda: collections.Counter())
for f in glob.glob(str(ROOT / "experiments/llm_cache/*.json")):
    d = json.loads(Path(f).read_text(encoding="utf-8"))
    for h in re.findall(r"^=== (\S+) ===$", d["prompt"], re.M):
        hdr[h][d["model"]] += 1
leaky = {}
for h, c in hdr.items():
    if "__" not in h:
        continue
    suf = h.split("__", 1)[1]
    words = [w for w in re.split(r"[_\d]+", suf) if w]
    hits = sorted({SEM.get(w, "") for w in words} - {""})
    prefix = re.match(r"([a-z]+)\d", suf)
    if prefix and prefix.group(1) in ("g", "t", "x", "h", "c", "d", "wd", "n"):
        hits.append(f"code:{prefix.group(1)}")
    if suf.endswith("p"):
        hits.append("paraphrase_marker:p")
    leaky[h] = {"encodes": hits, "calls_by_model": dict(c)}
out["doc_headers"] = {"n_distinct": len(hdr), "variant_named": leaky,
                      "n_variant_named": len(leaky), "calls_with_variant_named_header": sum(sum(v["calls_by_model"].values()) for v in leaky.values())}

# (2) prompts: forbidden field names / label status strings
bad = re.compile(r'"(labels?|gold|answer|expected|label_status|variant_dim|base_id|template)"\s*:|VERIFIED|DRAFT - ')
n, hits = 0, collections.Counter()
for f in glob.glob(str(ROOT / "experiments/llm_cache/*.json")):
    n += 1
    p = json.loads(Path(f).read_text(encoding="utf-8"))["prompt"]
    for m in bad.findall(p):
        hits[m if isinstance(m, str) else m[0]] += 1
out["prompts"] = {"n_cached_prompts": n, "forbidden_field_hits": dict(hits)}

# (2b) items: record metadata and question text
LABELW = re.compile(r"\b(available|unavailable|unresolved|allowed|forbidden|embargoed|prohibited|guaranteed|typically)\b", re.I)
for split in ("pilot", "heldout", "perturb", "perturb2", "transfer", "modality"):
    items = [json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rk = collections.Counter(k for i in items for k in (i.get("record") or {}))
    qw = collections.Counter(w.lower() for i in items for w in LABELW.findall(i.get("question", "")))
    rw = collections.Counter(w.lower() for i in items for w in LABELW.findall(json.dumps(i.get("record") or {})))
    out["items"][split] = {"n": len(items), "record_keys": dict(rk), "question_label_words": dict(qw), "record_label_words": dict(rw)}

# (3) practical assumptions: label-pure strings
for split in ("pilot", "heldout", "transfer"):
    a = ROOT / f"benchmarks/{split}/assumptions.json"
    if a.exists():
        out["assumptions"][split] = {"file": str(a.relative_to(ROOT)), "n_entries": len(json.loads(a.read_text(encoding="utf-8")))}

# (4) documentation bodies of synthetic splits
for split in ("perturb", "perturb2", "modality"):
    c = collections.Counter()
    for f in (ROOT / f"benchmarks/{split}/docs").glob("*.txt"):
        for w in re.findall(r"\b(AVAILABLE|UNAVAILABLE|UNRESOLVED|guaranteed|typically|scheduled|no later than)\b", f.read_text(encoding="utf-8"), re.I):
            c[w.lower()] += 1
    out["doc_bodies"][split] = dict(c)

(ROOT / "experiments/audit/results_a06_input_leakage.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("prompts", "doc_bodies")}, indent=1))
print("variant-named headers:", out["doc_headers"]["n_variant_named"], "calls:", out["doc_headers"]["calls_with_variant_named_header"])
for s, v in out["items"].items():
    print(s, v["n"], "record keys:", list(v["record_keys"]), "| q words:", v["question_label_words"], "| rec words:", v["record_label_words"])
