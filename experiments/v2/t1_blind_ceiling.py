"""ROADMAP_V3 T1 (zero calls): representational penalty of omitting one query variable. For a variable X, group the
items that agree on everything except X (record, documentation, remaining query fields). Any deterministic system
whose answer does not depend on X gives one answer per group, so its accuracy is at most
  sum over groups of (largest label count in the group) / n,
and it gets no gold-differing X-pair fully right. Computed on gold labels for every split and regime."""
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
from routepit.v2.provenance import stamp, write_result  # noqa: E402

VARS = ("route", "recipient", "route+recipient", "purpose", "view_mode", "cutoff", "documentation")


def key(i, x):
    q = dict(i["query"])
    rec = (i.get("record") or {}).get("record_id")
    doc = i.get("doc_id") or i.get("variant") or ""
    if x == "documentation":
        doc = ""
    else:
        for f in x.split("+"):
            q.pop(f, None)
    return json.dumps([rec, doc, sorted(q.items())])


out = {}
for split in ("pilot", "heldout", "perturb", "perturb2", "transfer", "modality"):
    items = [json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    regs = list(items[0]["labels"])
    row = {}
    for x in VARS:
        if x == "documentation" and not any(i.get("doc_id") for i in items):
            continue
        for reg in regs:
            g = collections.defaultdict(list)
            for i in items:
                g[key(i, x)].append(i["labels"][reg])
            multi = [v for v in g.values() if len(v) > 1]
            ceiling = sum(max(collections.Counter(v).values()) for v in g.values()) / len(items)
            affected = sum(len(v) for v in multi if len(set(v)) > 1)
            row[f"{x}:{reg}"] = {"ceiling": round(ceiling, 3), "items_in_label_varying_groups": affected, "n": len(items),
                                 "groups_varying": sum(len(set(v)) > 1 for v in multi)}
    out[split] = row
write_result(ROOT / "experiments/v2/results_t1_blind_ceiling.json", {"note": "zero calls; gold labels only; ceiling = best accuracy of any system blind to the variable", "splits": out},
             stamp("T1-blind-ceiling", "transfer", [f"benchmarks/{s}/cases.jsonl" for s in out]))
for s, row in out.items():
    print(s, {k: (v["ceiling"], v["items_in_label_varying_groups"]) for k, v in row.items() if v["ceiling"] < 1})
