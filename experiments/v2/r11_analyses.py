"""R11 follow-up analyses (zero model calls, DEVELOPMENT). Splits pilot, heldout, transfer (real documents).
Reads stored specs and predictions, writes only results_r11_analyses.json; labels, paper and src are untouched.
1. per gold class correct/total and macro recall; 2. held-out assumption-independent subsets; 3. omission check
(post hoc sensitivity, not an adopted arm); 4. purpose pairs under both labelings, relabel vs oracle swap;
5. gemma3:12b unverified false-safe counts; 6. gains over plain direct answers before / after adjudication."""
import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402  (main guarded)
import v2_splits  # noqa: E402
import routepit.v2.verify as VF  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
import b6b_transfer_oracle as G  # noqa: E402  (main guarded)
from b6_oracle_ablations import swap  # noqa: E402
import build_heldout as BH  # noqa: E402  (build() writes nothing)

SPLITS = ("pilot", "heldout", "transfer")
REGS = ("strict", "practical")
CLASSES = ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED")
SP = {n: v2_splits.get(n) for n in SPLITS}
inputs = {f"benchmarks/{n}/cases.jsonl" for n in SPLITS}


def load(rel, key=None):
    inputs.add(rel)
    d = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    return d[key] if key else d


def contracts(s, specs, cfg):
    """As r9_replication_score.contracts: cfg none / reject / full selects the verifier mode (full = repair)."""
    if cfg != "reject":
        return S.contracts(s, specs, "full" if cfg == "full" else "none")
    units = {u["unit_id"]: u for u in s.units()}
    out = {}
    for i in s.items:
        base, pub = s.base(i)
        unit = s.item_unit(i)
        if unit is None:
            out[i["id"]] = base
            continue
        sp = specs.get(unit, {})
        sp = {} if "parse_error" in sp else sp
        tz, cal = s.ctx(i)
        c = compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
        out[i["id"]] = VF.verify(c, "reject", s.store, units[unit]["docs"]).contract
    return out


MAIN = [("deepseek-flash", "deepseek v2.1", ("none", "full")), ("gpt-6-luna", "luna v2.1", ("full",)),
        ("gemma3:12b", "gemma v2.1", ("none", "full"))]
REPL = {"qwen3:8b": "qwen3-8b", "qwen3.5:4b": "qwen35-4b", "phi4-mini": "phi4-mini", "llama3.2:3b": "llama32-3b"}
DIRECT = {
    "gpt-6-luna direct plain": {"pilot": ("experiments/llm/preds_pilot_llm_qa_docs.json", None),
                                "heldout": ("experiments/heldout/preds_heldout_llm_qa_docs.json", None),
                                "transfer": ("experiments/transfer/preds_transfer_llm_qa_docs.json", None)},
    "deepseek-flash direct plain": {"transfer": ("experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json", None)},
    "deepseek-flash direct plain rerun": {"transfer": ("experiments/v2/results_r3_plain_r1.json", "preds")},
    "deepseek-flash direct docs-first": {"transfer": ("experiments/v2/results_p13b_docs_first_qa.json", "preds")},
    "gemma3:12b direct plain": {"heldout": ("experiments/v2/results_r6_heldout_direct_gemma3-12b.json", "preds"),
                                "transfer": ("experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json", None)},
}


def spec_path(model_key, split, r):
    pfx, tg = S.MODELS[model_key]
    return f"experiments/v2/{pfx}_{split}{tg}_r{r}.json"


def systems(split):
    s = SP[split]
    P = {"null contract": S.answers(s, S.contracts(s, {}, "none"))}
    for c in ("UNRESOLVED", "UNAVAILABLE"):
        P[f"always {c}"] = {g: {i["id"]: c for i in s.items} for g in REGS}
    for name, key, arms in MAIN:
        for r in (0, 1):
            f = spec_path(key, split, r)
            if (ROOT / f).exists():
                specs = load(f)
                for cfg in arms:
                    P[f"{name} contract {cfg} r{r}"] = S.answers(s, contracts(s, specs, cfg))
    for name, m in DIRECT.items():
        if split in m:
            P[name] = load(*m[split])
    return P


PRED = {n: systems(n) for n in SPLITS}
LAB = {n: {i["id"]: i["labels"] for i in SP[n].items} for n in SPLITS}
invalid = {f"{k} | {n} {g}": sum(p[g].get(i) not in CLASSES for i in LAB[n])
           for n in SPLITS for k, p in PRED[n].items() for g in REGS if any(p[g].get(i) not in CLASSES for i in LAB[n])}


# ---------------------------------------------------------------- 1. per class ------------------------------------------
def per_class(p, n, g, ids=None):
    ids = list(LAB[n]) if ids is None else ids
    out = {}
    for c in CLASSES:
        of = [i for i in ids if LAB[n][i][g] == c]
        out[c] = [sum(p[g].get(i) == c for i in of), len(of)]
    rec = [k / m for k, m in out.values() if m]
    return {**out, "macro_recall": round(sum(rec) / len(rec), 3),
            "accuracy": [sum(p[g].get(i) == LAB[n][i][g] for i in ids), len(ids)]}


q1 = {n: {g: {k: per_class(p, n, g) for k, p in PRED[n].items()} for g in REGS} for n in SPLITS}
strict_av = {n: sum(v["strict"] == "AVAILABLE" for v in LAB[n].values()) for n in SPLITS}


# ---------------------------------------------------------------- 2. held-out subsets -----------------------------------
def pre_label(i, g):
    m = re.search(rf"ADJUDICATED {g}: (\w+) ->", i.get("label_status", ""))
    return m.group(1) if m else i["labels"][g]


fresh = {i["id"]: i["labels"] for i in BH.build()}  # reference contracts, without (strict) and with (practical) H1-H5
assert set(fresh) == set(LAB["heldout"])
for i in SP["heldout"].items:
    assert fresh[i["id"]]["practical"] == i["labels"]["practical"], i["id"]
    assert fresh[i["id"]]["strict"] == pre_label(i, "strict"), i["id"]
items_h = SP["heldout"].items
same = [i["id"] for i in items_h if i["labels"]["practical"] == i["labels"]["strict"]]
indep = [i["id"] for i in items_h if fresh[i["id"]]["practical"] == fresh[i["id"]]["strict"]]
all_h = [i["id"] for i in items_h]
subsets = {"a_practical_eq_strict": same, "a_rest": [i for i in all_h if i not in same],
           "b_assumption_independent": indep, "b_assumption_dependent": [i for i in all_h if i not in indep]}
assert set(indep) <= set(same)  # so strict and practical gold coincide on the independent ids
no_help = {s: {**per_class(p, "heldout", "strict", indep), "items_where_strict_and_practical_answers_differ":
               sum(p["strict"].get(i) != p["practical"].get(i) for i in indep)} for s, p in PRED["heldout"].items()}
q2 = {"independent_ids_systems_strict_answers_no_assumption": no_help,
      "method_b": "scripts/build_heldout.build() resolves each item's hand reference contract without an assumption and with its "
                  "H1-H5 route assumption; an item is assumption-dependent iff the two answers differ. Checked: fresh with-assumption "
                  "answer = current practical gold and fresh without = pre-adjudication strict gold on all 86 items. Independence refers to the "
                  "REFERENCE label: systems' practical answers still use H1-H5; their strict answers on the same ids get no assumption help.",
      "items_in_a_eq_but_b_dependent": sorted(set(same) - set(indep)),
      "items_in_b_independent_but_a_rest": sorted(set(indep) - set(same)),
      "subsets": {k: {"n": len(v), "gold_practical": {c: sum(LAB["heldout"][i]["practical"] == c for i in v) for c in CLASSES},
                      "systems_practical": {s: per_class(p, "heldout", "practical", v) for s, p in PRED["heldout"].items()},
                      "ids": v} for k, v in subsets.items()}}


# ---------------------------------------------------------------- 3. omission check -------------------------------------
def blank(q):
    return not (isinstance(q, str) and q.strip())


def omit(s, specs, possession, validation, explicit_only=False):
    """Transformed spec dicts (parse_error units become {} first, as contracts() treats them), plus fired units."""
    out, fired = {}, {"possession": [], "validation": []}
    for u in s.units():
        uid = u["unit_id"]
        sp = specs.get(uid, {})
        sp = {} if "parse_error" in sp else dict(sp)
        has_docs = all(s.store.get(d) is not None for d in u["docs"]) and bool(u["docs"])
        assert has_docs, uid
        p = sp.get("possession")
        if possession and isinstance(p, dict) and p.get("modality") not in (None, "none") and blank(p.get("evidence_quote")):
            sp["possession"] = {"modality": "none", "unknown_reason": "omission check", "evidence_quote": None}
            fired["possession"].append(uid)
        v = sp.get("validation")
        if validation:
            not_required = not (isinstance(v, dict) and v.get("required") is True)
            unquoted = blank(v.get("evidence_quote")) if isinstance(v, dict) else True
            if explicit_only:
                not_required = isinstance(v, dict) and v.get("required") is False
            if not_required and unquoted:
                sp["validation"] = {"required": True, "complete": None, "evidence_quote": None}  # resolves to UNKNOWN
                fired["validation"].append(uid)
        out[uid] = sp
    return out, fired


VARIANTS = {"possession_only": (True, False, False), "validation_only": (False, True, False), "both": (True, True, False),
            "validation_explicit_false_only": (False, True, True), "both_explicit_false": (True, True, True)}


def score(P, n, g):
    lab = LAB[n]
    fs = sorted(k for k in lab if P[g][k] == "AVAILABLE" != lab[k][g])
    return {"n": len(lab), "correct": sum(P[g][k] == lab[k][g] for k in lab), "fs": len(fs),
            "fc": sum(P[g][k] != "UNRESOLVED" and lab[k][g] == "UNRESOLVED" for k in lab),
            "available_correct": sum(P[g][k] == "AVAILABLE" == lab[k][g] for k in lab),
            "gold_available": sum(lab[k][g] == "AVAILABLE" for k in lab),
            "definitive": sum(P[g][k] != "UNRESOLVED" for k in lab), "fs_items": fs}


omission = []
models3 = [(name, key, ("none", "full")) for name, key, _ in MAIN] + [(m, tag, ("none", "reject", "full")) for m, tag in REPL.items()]
for name, key, arms in models3:
    for split in SPLITS:
        s = SP[split]
        for r in (0, 1):
            f = spec_path(key, split, r) if key in S.MODELS else f"experiments/v2/specs_v21_{split}_{key}_r{r}.json"
            if not (ROOT / f).exists():
                continue
            specs = load(f)
            trans = {v: omit(s, specs, *flags) for v, flags in VARIANTS.items()}
            for cfg in arms:
                before = S.answers(s, contracts(s, specs, cfg))
                after = {v: S.answers(s, contracts(s, t, cfg)) for v, (t, _) in trans.items()}
                for g in REGS:
                    omission.append({"model": name, "split": split, "run": r, "arm": cfg, "regime": g, "before": score(before, split, g),
                                     **{v: {**score(after[v], split, g), "units_fired": {k: len(x) for k, x in trans[v][1].items()}} for v in VARIANTS},
                                     "units": len(s.units())})

# named false-safe items: which variant removes them
ONS = ["ons_03__route:ons_prerelease:0815", "ons_04__route:ons_prerelease:0815"]
EUR = [f"eurostat_0{k}__purpose:eurostat_prerelease_ecb:pw17:trading_decision" for k in (1, 2)]
named = []
for row in omission:
    ids = ONS if (row["model"], row["split"], row["run"]) == ("qwen3:8b", "transfer", 1) else EUR if row["split"] == "heldout" and (
        row["model"] in ("phi4-mini", "llama3.2:3b") or (row["model"] == "gemma3:12b" and row["run"] == 1)) else []
    hit = [i for i in ids if i in row["before"]["fs_items"]]
    if hit:
        named.append({**{k: row[k] for k in ("model", "split", "run", "arm", "regime")}, "fs_items_before": hit,
                      "still_false_safe_after": {v: [i for i in hit if i in row[v]["fs_items"]] for v in VARIANTS}})


# ---------------------------------------------------------------- 4. purpose pairs and relabeling -----------------------
T = SP["transfer"]
inputs.add("benchmarks/factorised/transfer.jsonl")
fac = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "benchmarks/factorised/transfer.jsonl").read_text(encoding="utf-8").splitlines()}
ALT = {i["id"]: {g: "UNRESOLVED" if fac[i["id"]][g]["permission_rests_on_unnamed_scope"] and fac[i["id"]][g]["access"] != "NO"
                 else i["labels"][g] for g in REGS} for i in T.items}
CUR = LAB["transfer"]
relabelled = {g: sorted(k for k in CUR if ALT[k][g] != CUR[k][g]) for g in REGS}
assert all(len(v) == 12 for v in relabelled.values()), relabelled
ppairs = [(a, b) for a, b, kind in G.pairs if kind == "purpose"]
assert len(ppairs) == 12
q4 = {"relabelled_items": relabelled,
      "purpose_pairs_gold_differs": {t: {g: sum(L[a][g] != L[b][g] for a, b in ppairs) for g in REGS} for t, L in (("current", CUR), ("relabel", ALT))},
      "systems": {k: {g: {t: {"pairs_both_correct": sum(p[g].get(a) == L[a][g] and p[g].get(b) == L[b][g] for a, b in ppairs),
                              "correct": sum(p[g].get(i) == L[i][g] for i in L)} for t, L in (("current", CUR), ("relabel", ALT))}
                      for g in REGS} for k, p in PRED["transfer"].items()}}

gold_c = {i["id"]: from_v1(G.gold_contract(i)) for i in T.items}
vs = []
specs_ds = {r: load(spec_path("deepseek v2.1", "transfer", r)) for r in (0, 1)}
for cfg in ("none", "full"):
    for r in (0, 1):
        C = S.contracts(T, specs_ds[r], cfg)
        for g in REGS:
            def run(con):
                out = {}
                for i in T.items:
                    q = i["query"]
                    out[i["id"]] = resolve(con(i["id"]), q["route"], q["recipient"], q["purpose"],
                                           datetime.fromisoformat(q["cutoff"]), T.assumption(i, g)).final
                return out
            base = PRED["transfer"][f"deepseek-flash contract {cfg} r{r}"][g]
            oracle = run(lambda k: swap(C[k], gold_c[k], False))  # predicted timing, reference policies
            ok_rel = {k for k in CUR if base[k] == ALT[k][g]}
            ok_or = {k for k in CUR if oracle[k] == CUR[k][g]}
            vs.append({"arm": cfg, "run": r, "regime": g, "n": len(CUR), "current_correct": sum(base[k] == CUR[k][g] for k in CUR),
                       "relabel_correct": len(ok_rel), "oracle_policy_correct": len(ok_or), "same_correct_item_set": ok_rel == ok_or,
                       "correct_under_relabel_only": sorted(ok_rel - ok_or), "correct_under_oracle_only": sorted(ok_or - ok_rel),
                       "oracle_changed_answers": sum(oracle[k] != base[k] for k in CUR),
                       "oracle_changed_answers_among_relabelled": sum(oracle[k] != base[k] for k in relabelled[g])})
q4["relabel_vs_oracle_swap_deepseek"] = vs

# ---------------------------------------------------------------- 5. gemma unverified false-safe ------------------------
q5 = {}
for split in SPLITS:
    for r in (0, 1):
        for cfg in ("none", "full"):
            P = PRED[split][f"gemma3:12b contract {cfg} r{r}"]
            q5[f"{split} {cfg} r{r}"] = {g: score(P, split, g)["fs"] for g in REGS} | {"n": len(LAB[split])}
for cfg in ("none", "full"):
    for r in (0, 1):
        q5[f"pooled {cfg} r{r}"] = {g: sum(q5[f"{n} {cfg} r{r}"][g] for n in SPLITS) for g in REGS} | {"n": sum(len(v) for v in LAB.values())}

# ---------------------------------------------------------------- 6. gains over plain direct answers --------------------
PRE = {i["id"]: {g: pre_label(i, g) for g in REGS} for i in T.items}
recs = sorted({i["base_id"] for i in T.items})
q6 = []
for name in ("deepseek-flash", "gpt-6-luna", "gemma3:12b"):
    for cfg in ("none", "full"):
        for r in (0, 1):
            P = PRED["transfer"].get(f"{name} contract {cfg} r{r}")
            if P is None:  # luna none: not in the listed systems; recompute for e1's cell set
                P = S.answers(T, S.contracts(T, load(spec_path("luna v2.1", "transfer", r)), cfg))
            Q = PRED["transfer"][f"{name} direct plain"]
            for g in REGS:
                for tag, lab in (("pre_adjudication", PRE), ("current", CUR)):
                    diff = {b: [0, 0] for b in recs}
                    for i in T.items:
                        gold = lab[i["id"]][g]
                        diff[i["base_id"]][0] += (P[g][i["id"]] == gold) - (Q[g][i["id"]] == gold)
                        diff[i["base_id"]][1] += 1
                    rng = random.Random(0)
                    boots = []
                    for _ in range(10000):  # as e1_paired_bootstrap.py
                        smp = [rng.choice(recs) for _ in recs]
                        boots.append(sum(diff[b][0] for b in smp) / sum(diff[b][1] for b in smp))
                    boots.sort()
                    q6.append({"model": name, "arm": cfg, "run": r, "regime": g, "labels": tag,
                               "contract_correct": sum(P[g][k] == lab[k][g] for k in lab),
                               "direct_correct": sum(Q[g][k] == lab[k][g] for k in lab),
                               "gain": round(sum(v[0] for v in diff.values()) / len(T.items), 3),
                               "ci95": [round(boots[250], 3), round(boots[9749], 3)]})

# ---------------------------------------------------------------- sanity checks against stored values -------------------
checks = {
    "null transfer acc": ([round(q1["transfer"][g]["null contract"]["accuracy"][0] / 95, 3) for g in REGS], [0.432, 0.474]),
    "null heldout acc": ([round(q1["heldout"][g]["null contract"]["accuracy"][0] / 86, 3) for g in REGS], [0.721, 0.884]),
    "docs-first correct": ([q1["transfer"][g]["deepseek-flash direct docs-first"]["accuracy"][0] for g in REGS], [80, 86]),
    "strict gold AVAILABLE total": (sum(strict_av.values()), 12),
}
r9 = load("experiments/v2/results_r9_replication.json", "models")
mism = [(x["model"], x["split"], x["run"], x["arm"], x["regime"]) for x in omission if x["model"] in REPL
        and x["before"]["fs_items"] != r9[x["model"]]["splits"][x["split"]]["runs"][f"r{x['run']}"][x["arm"]][x["regime"]]["fs_items"]]
checks["omission 'before' FS items = stored r9"] = (mism, [])
checks = {k: {"computed": a, "expected": b, "pass": a == b} for k, (a, b) in checks.items()}
assert all(c["pass"] for c in checks.values()), checks

write_result(ROOT / "experiments/v2/results_r11_analyses.json",
             {"note": "zero calls, DEVELOPMENT; covers splits pilot, heldout and transfer (stamped 'transfer' by repo convention for multi-split files); "
                      "item 3 is a post hoc sensitivity analysis, not an adopted arm; items 4 and 6 are transfer only; item 2 held-out only; "
                      "docs-first rerun excluded (HTTP 402)",
              "splits": list(SPLITS), "sanity_checks": checks, "invalid_or_missing_answers": invalid,
              "q1_per_class": q1, "q1_strict_gold_available": {**strict_av, "total": sum(strict_av.values())},
              "q2_heldout_subsets": q2, "q3_omission": {"rows": omission, "named_false_safe": named},
              "q4_purpose": q4, "q5_gemma_fs": q5, "q6_gains": q6},
             stamp("R11-analyses", "transfer", sorted(inputs), model="mixed", prompt_id="COMPILER_V2_1"))
print("OK", json.dumps(checks), "\ninvalid", invalid)
