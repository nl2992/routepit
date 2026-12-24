"""D-161 scoring (zero model calls, DEVELOPMENT): deepseek-flash held-out direct (documentation-first K-H1, plain K-H2),
second documentation-first transfer run (K-T2), modality baselines (documentation-first K-M1, clause-level NLI K-M2),
against stored v2.1 deepseek-flash contracts and the null contract. Paired record bootstrap as in e1_paired_bootstrap.py."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402  (main guarded)
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

PFX, TG = S.MODELS["deepseek v2.1"]
inputs = [f"benchmarks/{n}/cases.jsonl" for n in ("heldout", "transfer", "modality")]


def load(rel, key=None):
    inputs.append(rel)
    d = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    return d[key] if key else d


def metrics(items, p, reg):
    lr = lambda i: i["labels"].get(reg, i["labels"].get("doc"))
    pairs = [(p.get(i["id"]), lr(i)) for i in items]
    d = [(x, g) for x, g in pairs if x in ("AVAILABLE", "UNAVAILABLE")]
    return {"n": len(pairs), "correct": sum(x == g for x, g in pairs), "accuracy": round(sum(x == g for x, g in pairs) / len(pairs), 3),
            "false_safe": sum(x == "AVAILABLE" != g for x, g in pairs), "false_certifications": sum(g == "UNRESOLVED" for _, g in d),
            "coverage": round(len(d) / len(pairs), 3), "available_correct": sum(x == g == "AVAILABLE" for x, g in pairs),
            "gold_available": sum(g == "AVAILABLE" for _, g in pairs),
            "invalid_or_missing": sum(x not in ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED") for x, _ in pairs)}


def bootstrap(items, a, b, reg):
    """a minus b accuracy, records (base_id) resampled, 10000x, seed 0."""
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
    return {"gain": round(sum(v[0] for v in diff.values()) / len(items), 3), "ci95": [round(boots[250], 3), round(boots[9749], 3)],
            "records": len(recs), "records_better": sum(v[0] > 0 for v in diff.values()), "records_worse": sum(v[0] < 0 for v in diff.values())}


def contract_answers(s, split):
    out = {"null contract": S.answers(s, S.contracts(s, {}, "none"))}
    for r in (0, 1):
        specs = load(f"experiments/v2/{PFX}_{split}{TG}_r{r}.json")
        for arm, label in (("none", "no checker"), ("full", "repair")):
            out[f"contracts {label} r{r}"] = S.answers(s, S.contracts(s, specs, arm))
    return out


res = {"note": "zero calls; DEVELOPMENT; D-161/D-162"}
H = v2_splits.get("heldout")
T = v2_splits.get("transfer")
SYS = {"heldout": contract_answers(H, "heldout"), "transfer": contract_answers(T, "transfer")}
DIRECT = {"heldout": {"docs-first (K-H1)": load("experiments/v2/results_p13b_docs_first_qa_heldout.json", "preds"),
                      "plain (K-H2)": load("experiments/v2/results_r6_heldout_direct_deepseek-flash.json", "preds")},
          "transfer": {"docs-first run 1 (p13b)": load("experiments/v2/results_p13b_docs_first_qa.json", "preds"),
                       "docs-first run 2 (K-T2)": load("experiments/v2/results_r3_docsfirst_r2.json", "preds"),
                       "plain (stored)": load("experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json")}}

# known numbers must reproduce before any comparison
assert [metrics(T.items, DIRECT["transfer"]["docs-first run 1 (p13b)"][g], g)["correct"] for g in ("strict", "practical")] == [80, 86]
assert metrics(H.items, SYS["heldout"]["null contract"]["practical"], "practical")["available_correct"] == 31
assert metrics(H.items, SYS["heldout"]["null contract"]["practical"], "practical")["accuracy"] == 0.884

q2 = load("experiments/v2/results_r11_analyses.json", "q2_heldout_subsets")
indep = set(q2["subsets"]["b_assumption_independent"]["ids"])
tic = set(q2["items_in_a_eq_but_b_dependent"])
assert len(indep) == 40 and len(tic) == 8
for split, s in (("heldout", H), ("transfer", T)):
    subsets = {"all": s.items}
    if split == "heldout":
        subsets["assumption_independent_40"] = [i for i in s.items if i["id"] in indep]
        subsets["without_8_TIC_cells"] = [i for i in s.items if i["id"] not in tic]
    res[split] = {"tables": {}, "bootstrap": {}}
    for sub, items in subsets.items():
        res[split]["tables"][sub] = {name: {g: metrics(items, p[g], g) for g in ("strict", "practical")}
                                     for name, p in {**SYS[split], **DIRECT[split]}.items()}
        for c, cp in SYS[split].items():
            for d, dp in DIRECT[split].items():
                for g in ("strict", "practical"):
                    res[split]["bootstrap"][f"{sub} | {c} minus {d} | {g}"] = bootstrap(items, cp[g], dp[g], g)

M = v2_splits.get("modality")
pairs = [json.loads(l) for l in (ROOT / "benchmarks/modality/pairs.jsonl").read_text(encoding="utf-8").splitlines()]
inputs.append("benchmarks/modality/pairs.jsonl")
gold = {i["id"]: i["labels"]["doc"] for i in M.items}
flips = [x for x in pairs if x["gold_differs"]]
assert len(flips) == 60 and len(gold) == 126


def modality(p):
    ok = lambda x: p[x["a"]] == gold[x["a"]] and p[x["b"]] == gold[x["b"]]
    wrong = {i["id"]: {"variant": i["variant"], "query": i["query_id"], "gold": gold[i["id"]], "answer": p[i["id"]]} for i in M.items if p[i["id"]] != gold[i["id"]]}
    return {**metrics(M.items, p, "doc"), "flip_pairs_both_correct": sum(map(ok, flips)), "flip_pairs": 60,
            "all_pairs_both_correct": sum(map(ok, pairs)), "all_pairs": len(pairs),
            "errors_by_variant": {v: sum(w["variant"] == v for w in wrong.values()) for v in sorted({w["variant"] for w in wrong.values()})}, "errors": wrong}


docs_m = load("experiments/v2/results_p13b_docs_first_qa_modality.json", "preds")
res["modality"] = {"docs-first (K-M1), strict field": modality(docs_m["strict"]),
                   "docs-first (K-M1), practical field (same question set, no assumptions)": modality(docs_m["practical"]),
                   "clause NLI (K-M2)": modality(load("experiments/v2/preds_b25_nli_modality_deepseek-flash.json", "doc"))}
for r in (0, 1):
    specs = load(f"experiments/v2/{PFX}_modality{TG}_r{r}.json")
    for arm, label in (("none", "no checker"), ("full", "repair")):
        res["modality"][f"contracts v2.1 {label} r{r}"] = modality(S.answers(M, S.contracts(M, specs, arm))["doc"])

write_result(ROOT / "experiments/v2/results_r15_deepseek_runs.json", {**res, "splits": ["heldout", "transfer", "modality"]},
             stamp("R15-deepseek-runs", "transfer", sorted(set(inputs)), model="deepseek-flash", prompt_id="QA_DOCS / docs-first / b25 NLI / COMPILER_V2_1"))

for split in ("heldout", "transfer"):
    for sub, t in res[split]["tables"].items():
        print(f"== {split} {sub}")
        for name, v in t.items():
            print(f"  {name:28s} " + " || ".join(f"{g[0]} {m['correct']}/{m['n']} {m['accuracy']} FS{m['false_safe']} FC{m['false_certifications']} cov{m['coverage']} AV{m['available_correct']}/{m['gold_available']} inv{m['invalid_or_missing']}" for g, m in v.items()))
    print("-- bootstrap (contracts minus direct)")
    for k, v in res[split]["bootstrap"].items():
        print(f"  {k}: {v['gain']:+.3f} {v['ci95']} +{v['records_better']}/-{v['records_worse']}")
print("== modality")
for name, m in res["modality"].items():
    print(f"  {name}: {m['correct']}/126 flips {m['flip_pairs_both_correct']}/60 all {m['all_pairs_both_correct']}/{m['all_pairs']} FS{m['false_safe']} FC{m['false_certifications']} cov{m['coverage']} AV{m['available_correct']}/{m['gold_available']} inv{m['invalid_or_missing']} errs {m['errors_by_variant']}")
