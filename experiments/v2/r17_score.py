"""D-169 scoring (zero model calls, DEVELOPMENT): K-RC rules-and-conventions prompt against stored deepseek-flash contracts,
documentation-first runs and the null contract, same metrics and bootstrap as r15_deepseek_runs.py (copied, not imported)."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

PFX, TG = S.MODELS["deepseek v2.1"]
inputs = [f"benchmarks/{n}/cases.jsonl" for n in ("heldout", "transfer")]


def load(rel, key=None):
    inputs.append(rel)
    d = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    return d[key] if key else d


def metrics(items, p, reg):
    lr = lambda i: i["labels"].get(reg, i["labels"].get("doc"))
    pairs = [(p.get(i["id"]), lr(i)) for i in items]
    d = [(x, g) for x, g in pairs if x in ("AVAILABLE", "UNAVAILABLE")]
    return {"n": len(pairs), "correct": sum(x == g for x, g in pairs), "false_safe": sum(x == "AVAILABLE" != g for x, g in pairs),
            "false_certifications": sum(g == "UNRESOLVED" for _, g in d), "coverage": round(len(d) / len(pairs), 3),
            "available_correct": sum(x == g == "AVAILABLE" for x, g in pairs), "gold_available": sum(g == "AVAILABLE" for _, g in pairs),
            "invalid_or_missing": sum(x not in ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED") for x, _ in pairs)}


def bootstrap(items, a, b, reg):
    recs = sorted({i["base_id"] for i in items})
    diff = {r: [0, 0] for r in recs}
    for i in items:
        g = i["labels"][reg]
        diff[i["base_id"]][0] += (a[i["id"]] == g) - (b[i["id"]] == g)
        diff[i["base_id"]][1] += 1
    rng, boots = random.Random(0), []
    for _ in range(10000):
        smp = [rng.choice(recs) for _ in recs]
        boots.append(sum(diff[r][0] for r in smp) / sum(diff[r][1] for r in smp))
    boots.sort()
    return {"gain": round(sum(v[0] for v in diff.values()) / len(items), 3), "ci95": [round(boots[250], 3), round(boots[9749], 3)]}


res = {"note": "zero calls; DEVELOPMENT; D-169"}
for split in ("transfer", "heldout"):
    s = v2_splits.get(split)
    sysd = {"null contract": S.answers(s, S.contracts(s, {}, "none"))}
    for r in (0, 1):
        specs = load(f"experiments/v2/{PFX}_{split}{TG}_r{r}.json")
        sysd[f"contracts no checker r{r}"] = S.answers(s, S.contracts(s, specs, "none"))
    direct = {"rules+conventions (K-RC)": load(f"experiments/v2/results_r17_rules_conventions_{split}.json", "preds")}
    if split == "transfer":
        direct["docs-first r1"] = load("experiments/v2/results_p13b_docs_first_qa.json", "preds")
        direct["docs-first r2"] = load("experiments/v2/results_r3_docsfirst_r2.json", "preds")
    else:
        direct["docs-first (K-H1)"] = load("experiments/v2/results_p13b_docs_first_qa_heldout.json", "preds")
        direct["plain (K-H2)"] = load("experiments/v2/results_r6_heldout_direct_deepseek-flash.json", "preds")
    allp = {**sysd, **direct}
    res[split] = {"table": {n: {g: metrics(s.items, p[g], g) for g in ("strict", "practical")} for n, p in allp.items()},
                  "bootstrap": {f"{c} minus K-RC | {g}": bootstrap(s.items, sysd[c][g], direct["rules+conventions (K-RC)"][g], g)
                                for c in sysd for g in ("strict", "practical")}}
    for n, v in res[split]["table"].items():
        print(split, f"{n:28s}", " | ".join(f"{g[0]} {m['correct']}/{m['n']} FS{m['false_safe']} AV{m['available_correct']}/{m['gold_available']} inv{m['invalid_or_missing']}" for g, m in v.items()))
    for k, v in res[split]["bootstrap"].items():
        print(split, k, v)
write_result(ROOT / "experiments/v2/results_r17_score.json", res,
             stamp("D-169", "transfer", inputs, model="deepseek-flash", prompt_id="K-RC scoring", calls=0))
