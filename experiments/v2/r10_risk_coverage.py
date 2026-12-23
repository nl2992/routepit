"""R10 (zero model calls, DEVELOPMENT): coverage, selective accuracy, false-safe calls and AVAILABLE recall per real split
and regime, for stored v2.1 contracts (both runs, arms none/full), constant and null baselines, and stored direct answers.
Definitive = AVAILABLE or UNAVAILABLE; a missing or invalid output is neither definitive nor correct."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

SPLITS = ("pilot", "heldout", "transfer")
MODELS = {"luna v2.1": "gpt-6-luna", "deepseek v2.1": "deepseek-flash", "gemma v2.1": "gemma3:12b"}
DIRECT = {("luna v2.1", "pilot"): "experiments/llm/preds_pilot_llm_qa_docs.json",
          ("luna v2.1", "heldout"): "experiments/heldout/preds_heldout_llm_qa_docs.json",
          ("luna v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs.json",
          ("deepseek v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
          ("gemma v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json",
          ("gemma v2.1", "heldout"): "experiments/v2/results_r6_heldout_direct_gemma3-12b.json#preds"}
# other stored deepseek-flash direct prompts (transfer only)
EXTRA = {"deepseek-flash direct docs-first": "experiments/v2/results_p13b_docs_first_qa.json#preds",
         "deepseek-flash direct docs-first rerun": "experiments/v2/results_r3_docsfirst_r1.json#preds",
         "deepseek-flash direct plain rerun": "experiments/v2/results_r3_plain_r1.json#preds"}
inputs = set()


def load(spec):
    fp, _, key = spec.partition("#")
    inputs.add(fp)
    d = json.loads((ROOT / fp).read_text(encoding="utf-8"))
    return d[key] if key else d


def ratio(k, n):
    return round(k / n, 3) if n else None


def metrics(items, p, reg):
    pairs = [(p.get(i["id"]), i["labels"][reg]) for i in items]
    n = len(pairs)
    d = [(x, g) for x, g in pairs if x in ("AVAILABLE", "UNAVAILABLE")]
    av = sum(x == "AVAILABLE" for x, _ in pairs)
    gold_av = sum(g == "AVAILABLE" for _, g in pairs)
    hit_av = sum(x == g == "AVAILABLE" for x, g in pairs)
    fs = av - hit_av
    correct = sum(x == g for x, g in pairs)
    d_ok = sum(x == g for x, g in d)
    return {"n": n, "definitive": len(d), "coverage": ratio(len(d), n), "correct": correct, "accuracy": ratio(correct, n),
            "definitive_correct": d_ok, "selective_accuracy": ratio(d_ok, len(d)), "available_pred": av, "false_safe": fs,
            "false_safe_per_available": ratio(fs, av), "available_correct": hit_av, "gold_available": gold_av,
            "available_recall": ratio(hit_av, gold_av), "false_certifications": sum(g == "UNRESOLVED" for _, g in d),
            "invalid_or_missing": sum(x not in ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED") for x, _ in pairs)}


rows, not_stored, preds, gold = {}, [], {}, {}
for split in SPLITS:
    s = v2_splits.get(split)
    systems = {"null contract": S.answers(s, S.contracts(s, {}, "none"))}
    for c in ("UNRESOLVED", "UNAVAILABLE"):
        systems[f"always {c}"] = {reg: {i["id"]: c for i in s.items} for reg in s.regimes}
    for m, name in MODELS.items():
        pfx, tg = S.MODELS[m]
        for r in (0, 1):
            f = f"experiments/v2/{pfx}_{split}{tg}_r{r}.json"
            if not (ROOT / f).exists():
                not_stored.append(f"{name} contract r{r} on {split}")
                continue
            specs = load(f)
            for arm in ("none", "full"):
                systems[f"{name} contract {arm} r{r}"] = S.answers(s, S.contracts(s, specs, arm))
        if (m, split) in DIRECT and (ROOT / DIRECT[(m, split)].partition("#")[0]).exists():
            systems[f"{name} direct plain"] = load(DIRECT[(m, split)])
        else:
            not_stored.append(f"{name} direct on {split}")
    for k, spec in EXTRA.items():
        if split == "transfer":
            systems[k] = load(spec)
        else:
            not_stored.append(f"{k} on {split}")
    preds[split], gold[split] = systems, {i['id']: i['labels'] for i in s.items}
    rows[split] = {reg: {k: metrics(s.items, P[reg], reg) for k, P in systems.items()} for reg in s.regimes}

# task iv: contracts vs the same model's direct answers
compare = []
for split in SPLITS:
    for reg in ("strict", "practical"):
        t = rows[split][reg]
        for name, direct in (("gpt-6-luna", "gpt-6-luna direct plain"), ("gemma3:12b", "gemma3:12b direct plain"),
                             ("deepseek-flash", "deepseek-flash direct plain"), ("deepseek-flash", "deepseek-flash direct docs-first")):
            for arm in ("none", "full"):
                for r in (0, 1):
                    c, d = t.get(f"{name} contract {arm} r{r}"), t.get(direct)
                    if c is None or d is None:
                        continue
                    C, D, lab = preds[split][f"{name} contract {arm} r{r}"][reg], preds[split][direct][reg], gold[split]
                    bad = [k for k in lab if D.get(k) == "AVAILABLE" != lab[k][reg]]
                    on_fs = {"direct_false_safe": len(bad), **{f"contract_{v}": sum(C[k] == v for k in bad) for v in ("UNRESOLVED", "UNAVAILABLE", "AVAILABLE")},
                             "contract_UNAVAILABLE_correct": sum(C[k] == "UNAVAILABLE" == lab[k][reg] for k in bad),
                             "contract_UNRESOLVED_correct": sum(C[k] == "UNRESOLVED" == lab[k][reg] for k in bad)}
                    cr, dr = c["false_safe_per_available"], d["false_safe_per_available"]
                    compare.append({"on_direct_false_safe": on_fs, "split": split, "regime": reg, "contract": f"{name} {arm} r{r}", "direct": direct,
                                    "definitive": [c["definitive"], d["definitive"]], "n": c["n"],
                                    "available_pred": [c["available_pred"], d["available_pred"]], "false_safe": [c["false_safe"], d["false_safe"]],
                                    "false_safe_per_available": [cr, dr], "available_correct": [c["available_correct"], d["available_correct"]],
                                    "gold_available": c["gold_available"], "contract_coverage_at_least_direct": c["definitive"] >= d["definitive"]})

T = rows["transfer"]
H = rows["heldout"]
checks = {
    "deepseek no-verifier practical correct r0,r1": ([T["practical"][f"deepseek-flash contract none r{r}"]["correct"] for r in (0, 1)], [72, 82]),
    "docs-first correct strict,practical": ([T[g]["deepseek-flash direct docs-first"]["correct"] for g in ("strict", "practical")], [80, 86]),
    "null transfer acc strict,practical": ([T[g]["null contract"]["accuracy"] for g in ("strict", "practical")], [0.432, 0.474]),
    "null heldout acc strict,practical": ([H[g]["null contract"]["accuracy"] for g in ("strict", "practical")], [0.721, 0.884]),
    "null heldout practical false-safe": (H["practical"]["null contract"]["false_safe"], 2),
    "deepseek plain strict definitive": (T["strict"]["deepseek-flash direct plain"]["definitive"], 31),
}
checks = {k: {"computed": a, "expected": b, "pass": a == b} for k, (a, b) in checks.items()}

write_result(ROOT / "experiments/v2/results_r10_risk_coverage.json",
             {"note": "zero calls, DEVELOPMENT; covers splits pilot, heldout and transfer (stamped 'transfer' by repo convention for multi-split files); "
                      "definitive = AVAILABLE or UNAVAILABLE; plain_conv run excluded (91 of 95 outputs are HTTP 402 errors); the docs-first rerun row is incomplete (19 of 95 outputs are HTTP 402 errors)",
              "splits": list(SPLITS), "rows": rows, "contract_vs_direct": compare, "not_stored": not_stored, "sanity_checks": checks},
             stamp("R10-risk-coverage", "transfer", sorted(inputs), model="mixed", prompt_id="COMPILER_V2_1"))

for split in SPLITS:
    for reg, t in rows[split].items():
        print(f"\n== {split} {reg} (n, gold AVAIL {next(iter(t.values()))['gold_available']})")
        print(f"{'system':40s} cov        selacc     acc   AV  FS FS/AV AVrec      FC inv")
        for k, v in t.items():
            print(f"{k:40s} {v['definitive']:3d}/{v['n']:<3d} {str(v['coverage']):5s} {str(v['selective_accuracy']):5s} {v['accuracy']:.3f} {v['available_pred']:3d} {v['false_safe']:3d} "
                  f"{str(v['false_safe_per_available']):5s} {v['available_correct']:3d}/{v['gold_available']:<3d} {v['false_certifications']:3d} {v['invalid_or_missing']:3d}")
print("\nnot stored:", not_stored)
print("\n== compare [contract, direct]")
for c in compare:
    print(c["split"], c["regime"], c["contract"], "vs", c["direct"].split(" direct ")[1], "def", c["definitive"], "AV", c["available_pred"], "FS", c["false_safe"], "FS/AV", c["false_safe_per_available"], "AVok", c["available_correct"])
print("\n== contract answers on the direct answers' false-safe questions")
for c in compare:
    o = c["on_direct_false_safe"]
    print(c["split"], c["regime"], c["contract"], "vs", c["direct"].split(" direct ")[1], "n", o["direct_false_safe"], "UNRES", o["contract_UNRESOLVED"], f"({o['contract_UNRESOLVED_correct']} ok)",
          "UNAV", o["contract_UNAVAILABLE"], f"({o['contract_UNAVAILABLE_correct']} ok)", "AV", o["contract_AVAILABLE"])
print(json.dumps(checks))
