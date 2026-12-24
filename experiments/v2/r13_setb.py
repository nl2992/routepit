"""ARIS Opus R13 Set B (zero model calls, DEVELOPMENT): re-analysis of stored outputs.
B1 NLI false-safe calls by timing cue of the entailing sentences, against contract answers and modalities on the same items.
B2 dense-grid agreement with reference contracts (p14_replay construction). B3 per-provider risk and coverage.
B4 consistency facts. Splits: transfer (B1-B4) and held-out (B3, B4c); stamped "transfer" by repo convention for multi-split files.
No label, prompt or src/ change. The cue rule below was written after reading the entailing sentences (post hoc)."""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
import b25_clause_nli as B25  # noqa: E402
import p14_replay as P14  # noqa: E402
import routepit.v2.verify as VF  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

V = "experiments/v2/"
INPUTS = {"benchmarks/transfer/cases.jsonl", "benchmarks/heldout/cases.jsonl", "benchmarks/factorised/transfer.jsonl",
          "benchmarks/transfer/assumptions.json", "data/transfer_documents/manifest.jsonl"}
DEFINITE = ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED")


def load(spec):
    fp, _, key = spec.partition("#")
    INPUTS.add(fp)
    d = json.loads((ROOT / fp).read_text(encoding="utf-8"))
    return d[key] if key else d


def contracts(s, specs, arm):
    """none / reject / full(=repair). s1_salvage.contracts always repairs, so reject copies r9_replication_score.contracts()."""
    if arm != "reject":
        return S.contracts(s, specs, arm)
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


T = v2_splits.get("transfer")
H = v2_splits.get("heldout")
ITEMS = {i["id"]: i for i in T.items}

# ---------------------------------------------------------------- B1
# Multi-label rule over one (fragment-merged) documentation sentence; tuple order is the precedence for the primary cue.
CLOCK = r"\b\d{1,2}(?::\d\d)?\s*(?:a\.m\.|p\.m\.|am\b|pm\b)|\bnoon\b"
CUES = (
    ("guaranteed_or_by_bound", lambda x: re.search(r"guarantee|no later than|\b(?:available|posted|released|published) by\b|\bby (?:" + CLOCK + ")", x)),
    ("usual_time_of_route", lambda x: "before their public release" not in x and (re.search(r"\b(?:usual(?:ly)?|typical(?:ly)?|normally|generally|routinely|standard practice)\b", x)
     or (re.search(CLOCK, x) and re.search(r"regular filing|every (?:federal )?business day|\bappears\b", x)))),
    # DBT's pre-release sentence: "usually at 9:30am" dates the public release, not the recipient's access.
    ("usual_time_of_public_release", lambda x: "before their public release" in x and "usually" in x),
    ("scheduled_or_calendar_time", lambda x: re.search(r"\bscheduled\b|release dates?|release time|will be released|is released at|pre-?announc", x)),
    ("date_or_day_only", lambda x: re.search(r"morning of|morning it|for publication|publication in the next|dates listed", x)),
    ("embargo_or_permission_wording", lambda x: re.search(r"embargo|pre-release|lock-?up|disclos|eligib|credential|secured", x)),
)
ORDER = [n for n, _ in CUES] + ["other_no_cue"]


def cues_of(sentence):
    x = sentence.lower()
    if x.startswith("discover how about menu"):  # USDA site navigation text, not documentation
        return ["other_no_cue"]
    return [n for n, f in CUES if f(x)] or ["other_no_cue"]


def merged_clauses(docs):
    """Clause id -> whole sentence: rejoin fragments that b25's splitter cut at 'a.m.' or 'Jan.' style abbreviations."""
    cl = B25.clauses(docs)
    group, groups = {}, []
    for cid, txt in cl:
        if groups and groups[-1][0][0].split(".")[0] == cid.split(".")[0] and re.match(r"(Eastern Time|on every|\d{1,2}[,.])", txt):
            groups[-1].append((cid, txt))
        else:
            groups.append([(cid, txt)])
    for g in groups:
        full = " ".join(t for _, t in g)
        for cid, _ in g:
            group[cid] = full
    return group


def b1():
    units = {u["unit_id"]: u for u in T.units()}
    raw = load(V + "raw_b25_nli_transfer_deepseek-flash.json")
    preds = load(V + "preds_b25_nli_transfer_deepseek-flash.json")
    fac = {}
    for line in (ROOT / "benchmarks/factorised/transfer.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        fac[d["id"]] = d
    runs = {}
    for r in (0, 1):
        specs = load(V + f"specs_v21_transfer_deepseek-flash_r{r}.json")
        for arm in ("none", "full"):
            runs[f"{arm} r{r}"] = contracts(T, specs, arm)
    out = {}
    for reg in T.regimes:
        fs = [i for i in T.items if preds[reg][i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE"]
        rows = []
        for i in fs:
            k, q = i["id"], i["query"]
            docs = units[q["route"]]["docs"]
            full, ids = merged_clauses(docs), raw[k]["access"]["entails"]
            if reg == "strict":
                ids = [c for c in ids if not c.startswith("A")]
            per = [{"clause": c, "sentence": None if c.startswith("A") else full[c][:400],
                    "cues": ["named_assumption"] if c.startswith("A") else cues_of(full[c])} for c in ids]
            found = {c for p in per for c in p["cues"]}
            doc_found = [c for c in ORDER if c in found]
            primary = doc_found[0] if doc_found else "named_assumption"
            f = fac[k][reg]
            fails = "+".join(n for n, ok in (("access", f["access"] == "YES"), ("permission", f["permission"] == "YES"),
                                             ("validity", f["validity"] in ("YES", "NOT_REQUIRED"))) if not ok) or "none(factorised says all YES)"
            con = {}
            for name, C in runs.items():
                c = C[k]
                a = resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), T.assumption(i, reg))
                route = c.route(q["route"], q["recipient"])
                con[name] = {"answer": a.final, "access": a.access, "permission": a.permission,
                             "modality": route.possession.modality if route else "no_route"}
            rows.append({"id": k, "route": q["route"], "variant": i["variant_dim"], "gold": i["labels"][reg], "gold_fails_on": fails,
                         "primary_cue": primary, "any_cues": doc_found + (["named_assumption"] if "named_assumption" in found else []),
                         "entailing": per, "contract": con})
        table = {}
        for cue in ORDER + ["named_assumption", "TOTAL"]:
            sel = [r for r in rows if cue == "TOTAL" or r["primary_cue"] == cue]
            anyn = len(rows) if cue == "TOTAL" else sum(cue in r["any_cues"] for r in rows)
            if not sel and not anyn:
                continue
            table[cue] = {"nli_fs_primary": len(sel), "nli_fs_any_cue": anyn,
                          "gold": dict(Counter(r["gold"] for r in sel)), "gold_fails_on": dict(Counter(r["gold_fails_on"] for r in sel)),
                          "contract": {n: {"answers": dict(Counter(r["contract"][n]["answer"] for r in sel)),
                                           "correct": sum(r["contract"][n]["answer"] == r["gold"] for r in sel),
                                           "modality": dict(Counter(r["contract"][n]["modality"] for r in sel))} for n in runs}}
        out[reg] = {"n_false_safe": len(rows), "gold": dict(Counter(r["gold"] for r in rows)),
                    "by_route": dict(Counter(r["route"] for r in rows)), "table": table, "items": rows}
    assert out["strict"]["n_false_safe"] == 40 and out["practical"]["n_false_safe"] == 20
    return out


# ---------------------------------------------------------------- B2
def b2():
    s = T
    units = {u["unit_id"]: u for u in s.units()}
    base = [i for i in s.items if i["variant_dim"] is None]
    qa = load(V + "raw_t3b_grid_deepseek-flash.json")
    stored = load(V + "results_p14_replay.json#results")
    SPEC = {}
    systems = {"reference": {i["id"]: P14.from_v1(P14.G.gold_contract(i)) for i in base}}
    for name, tg, mode in (("deepseek-flash none", "_deepseek-flash", "none"), ("deepseek-flash repair_core", "_deepseek-flash", "repair_core"),
                           ("gpt-6-luna repair", "", "repair")):
        for r in (0, 1):
            specs = load(V + f"specs_v21_transfer{tg}_r{r}.json")
            C = {}
            for i in base:
                b, pub = s.base(i)
                unit = s.item_unit(i)
                tz, cal = s.ctx(i)
                sp = specs.get(unit, {})
                sp = {} if "parse_error" in sp else sp
                C[i["id"]] = VF.verify(compile_contract(sp, b, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub),
                                       mode, s.store, units[unit]["docs"]).contract
            systems[f"{name} r{r}"] = C
            SPEC[f"{name} r{r}"] = (tg, mode, r)
    out = {}
    for reg in s.regimes:
        ans, mod = {n: {} for n in list(systems) + ["direct deepseek-flash"]}, {}
        for i in base:
            q = i["query"]
            for h in P14.OFFSETS:
                t = datetime.fromisoformat(q["cutoff"]) + timedelta(hours=h)
                a = qa.get(f"{i['id']}|{h}|0", {})
                ans["direct deepseek-flash"][(i["id"], h)] = a.get(reg) if a.get(reg) in DEFINITE else "INVALID"
                for n, C in systems.items():
                    ans[n][(i["id"], h)] = resolve(C[i["id"]], q["route"], q["recipient"], q["purpose"], t, s.assumption(i, reg)).final
                    route = C[i["id"]].route(q["route"], q["recipient"])
                    mod[(n, i["id"])] = route.possession.modality if route else "no_route"
        ref = ans.pop("reference")
        rows = {}
        full = {"direct deepseek-flash": load("experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json")[reg]}
        for n, (tg, mode, r) in SPEC.items():
            specs = load(V + f"specs_v21_transfer{tg}_r{r}.json")
            full[n] = {}
            for i in s.items:
                b, pub = s.base(i)
                unit, q = s.item_unit(i), i["query"]
                tz, cal = s.ctx(i)
                sp = specs.get(unit, {})
                sp = {} if "parse_error" in sp else sp
                c = VF.verify(compile_contract(sp, b, q["route"], s.store, units[unit]["docs"], tz, cal, pub), mode, s.store, units[unit]["docs"]).contract
                full[n][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final
        for n, p in ans.items():
            dis = [{"item": k[0], "route": ITEMS[k[0]]["query"]["route"], "offset_h": k[1], "reference": ref[k], "answer": p[k],
                    "modality": mod.get((n, k[0]))} for k in ref if p[k] != ref[k]]
            usda = [d for d in dis if d["route"] == "usda_wasde_lockup" and d["modality"] == "date_only"]
            fs = [d for d in dis if d["answer"] == "AVAILABLE"]
            on = [i for i in base if p[(i["id"], 0)] == i["labels"][reg]]
            rows[n] = {"labelled_correct_95": sum(full[n][i["id"]] == i["labels"][reg] for i in s.items),
                       "labelled_fs_95": sum(full[n][i["id"]] == "AVAILABLE" != i["labels"][reg] for i in s.items), "agree_126": len(ref) - len(dis), "agree_off_grid_112": sum(p[k] == ref[k] for k in ref if k[1]),
                       "agree_at_offset0_14": sum(p[k] == ref[k] for k in ref if not k[1]),
                       "offset0_correct_vs_gold_14": len(on), "offset0_fs_vs_gold": sum(p[(i["id"], 0)] == "AVAILABLE" != i["labels"][reg] for i in base),
                       "fs_vs_reference": len(fs), "fs_usda_lockup": sum(d["route"] == "usda_wasde_lockup" for d in fs),
                       "disagreements": len(dis), "disagreements_usda_date_only": len(usda), "disagreements_other": len(dis) - len(usda),
                       "other_by_route_ref_answer": {f"{r}: ref {g} -> {a}": v for (r, g, a), v in
                                                     Counter((d["route"], d["reference"], d["answer"]) for d in dis if d not in usda).items()},
                       "list": dis}
            st = stored[reg]["systems"].get("direct QA deepseek-flash" if n.startswith("direct") else f"RoutePIT {n}")
            assert st and st["agreement"] == rows[n]["agree_126"] and st["early_inclusion"] == len(fs), (reg, n, st, rows[n]["agree_126"])
        out[reg] = {"points": len(ref), "systems": rows}
    return out


# ---------------------------------------------------------------- B3
def metrics(items, p, reg):
    """As r10_risk_coverage.metrics (copied: that script writes its output on import)."""
    pairs = [(p.get(i["id"]), i["labels"][reg]) for i in items]
    n = len(pairs)
    d = [(x, g) for x, g in pairs if x in ("AVAILABLE", "UNAVAILABLE")]
    av = sum(x == "AVAILABLE" for x, _ in pairs)
    gold_av = sum(g == "AVAILABLE" for _, g in pairs)
    hit = sum(x == g == "AVAILABLE" for x, g in pairs)
    ok = sum(x == g for x, g in d)
    rat = lambda k, m: round(k / m, 3) if m else None
    return {"n": n, "definitive": len(d), "coverage": rat(len(d), n), "correct": sum(x == g for x, g in pairs),
            "definitive_correct": ok, "selective_accuracy": rat(ok, len(d)), "false_safe": av - hit,
            "available_correct": hit, "gold_available": gold_av, "available_recall": rat(hit, gold_av)}


def b3():
    direct = {
        "transfer": {"deepseek-flash direct plain": "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
                     "deepseek-flash direct plain rerun": V + "results_r3_plain_r1.json#preds",
                     "deepseek-flash direct docs-first": V + "results_p13b_docs_first_qa.json#preds",
                     "gpt-6-luna direct plain": "experiments/transfer/preds_transfer_llm_qa_docs.json",
                     "gemma3:12b direct plain": "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json"},
        "heldout": {"gpt-6-luna direct plain": "experiments/heldout/preds_heldout_llm_qa_docs.json",
                    "gemma3:12b direct plain": V + "results_r6_heldout_direct_gemma3-12b.json#preds"}}
    pooled = load(V + "results_r10_risk_coverage.json#rows")
    out, missing = {}, []
    for s in (T, H):
        split = s.name
        systems = {"null contract": S.answers(s, S.contracts(s, {}, "none")),
                   "always UNRESOLVED": {reg: {i["id"]: "UNRESOLVED" for i in s.items} for reg in s.regimes}}
        for name, tg in (("deepseek-flash", "_deepseek-flash"), ("gpt-6-luna", ""), ("gemma3:12b", "_gemma3-12b")):
            for r in (0, 1):
                f = V + f"specs_v21_{split}{tg}_r{r}.json"
                if not (ROOT / f).exists():
                    missing.append(f"{split}: {name} contracts r{r}")
                    continue
                specs = load(f)
                for arm in ("none", "full"):
                    systems[f"{name} contract {arm} r{r}"] = S.answers(s, S.contracts(s, specs, arm))
        for name, spec in direct[split].items():
            systems[name] = load(spec)
        if split == "heldout":
            missing += ["heldout: deepseek-flash direct plain", "heldout: deepseek-flash direct docs-first"]
        providers = sorted({i["family"] for i in s.items})
        out[split] = {}
        for reg in s.regimes:
            out[split][reg] = {}
            for n, p in systems.items():
                row = {f: metrics([i for i in s.items if i["family"] == f], p[reg], reg) for f in providers}
                allm = metrics(s.items, p[reg], reg)
                for key in ("n", "definitive", "false_safe", "available_correct"):
                    assert sum(row[f][key] for f in providers) == allm[key]
                    old = pooled[split][reg].get(n)
                    assert old is None or old[key] == allm[key], (split, reg, n, key, old[key], allm[key])
                out[split][reg][n] = {"ALL": allm, **row}
    return out, missing


# ---------------------------------------------------------------- B4
def b4():
    gold = {i["id"]: i["labels"] for i in T.items}
    a = {}
    for r in (0, 1):
        for tag, f, arms in (("", f"specs_v21_transfer_gemma3-12b_r{r}.json", ("none", "reject", "full")),
                             ("mrepair ", f"specs_v21_transfer_gemma3-12b_mrepair_r{r}.json", ("full",))):
            specs = load(V + f)
            for arm in arms:
                p = S.answers(T, contracts(T, specs, arm))["practical"]
                m = metrics(T.items, p, "practical")
                a[f"{tag}{arm} r{r}"] = {"available_correct": m["available_correct"], "of": m["gold_available"], "false_safe": m["false_safe"],
                                        "definitive": m["definitive"]}
    b = {"source": "paper/sections_v2/method_v2.tex, paragraph Conventions (stated count: four)",
         "listed": ["1 route with no applicable policy is permitted",
                    "2 each source has a designated anchor clock; offsets and practical assumptions refer to it",
                    "2b (inside the same clause) an anchor that is a publication clock bounds public routes from below",
                    "3 stated usual release time is a lower bound only",
                    "4 a date with no time, stated for a route, is a guarantee for that day"],
         "stated": 4, "distinct_rules": 5,
         "other_places": {"paper/main.tex:152": "'four modelling conventions': permissive default, anchor clock, usual time, date as guarantee (no publication-clock rule)",
                          "paper/main.tex appendix (decomposed v2 prompt)": "'adds the three modelling conventions'",
                          "paper/main.tex:112": "publication clock as lower bound stated separately, as a premise"}}
    git = lambda *x: subprocess.run(["git", *x], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    frozen = git("log", "-1", "--format=%ci", "v2-frozen")
    files = []
    for f in sorted((ROOT / V).glob("specs_v21_heldout*.json")):
        rel = V + f.name
        added = git("log", "--diff-filter=A", "--format=%ci|%h", "--", rel).splitlines()[-1].split("|")
        model, run = re.match(r"specs_v21_heldout_(.+)_r(\d)\.json", f.name).groups()
        fmt = "%Y-%m-%d %H:%M:%S %z"
        files.append({"file": rel, "model": model, "run": int(run), "added": added[0], "commit": added[1],
                      "after_freeze": datetime.strptime(added[0], fmt) > datetime.strptime(frozen, fmt)})
    INPUTS.add(V + "cost_R6_gemma3-12b.jsonl")
    c = {"v2-frozen_commit_date": frozen, "note": "dates are first-commit dates, not run timestamps", "files": files,
         "gemma_heldout_compile_calls_logged": len((ROOT / V / "cost_R6_gemma3-12b.jsonl").read_text(encoding="utf-8").splitlines())}
    systems = {}
    for r in (0, 1):
        specs = load(V + f"specs_v21_transfer_deepseek-flash_r{r}.json")
        for arm in ("none", "reject", "full"):
            systems[f"deepseek-flash contract {arm} r{r}"] = S.answers(T, contracts(T, specs, arm))
    df = load(V + "results_p13b_docs_first_qa.json#preds")
    systems["deepseek-flash direct docs-first"] = df
    systems["NLI"] = load(V + "preds_b25_nli_transfer_deepseek-flash.json")
    systems["deepseek-flash direct plain"] = load("experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json")
    d = {}
    for n, p in systems.items():
        d[n] = {}
        for reg in T.regimes:
            x = p[reg]
            fs = {k for k in gold if x.get(k) == "AVAILABLE" and gold[k][reg] != "AVAILABLE"}
            fc = {k for k in gold if x.get(k) in ("AVAILABLE", "UNAVAILABLE") and gold[k][reg] == "UNRESOLVED"}
            d[n][reg] = {"false_safe": len(fs), "false_certification": len(fc), "both": len(fs & fc)}
    return {"a_gemma_practical_available_recall_transfer": a, "b_conventions": b, "c_heldout_specs": c, "d_fs_fc_overlap_transfer": d}


def main():
    r1, r2 = b1(), b2()
    r3, missing = b3()
    r4 = b4()
    res = {"note": "ARIS Opus R13 Set B; zero calls; DEVELOPMENT; splits: transfer (B1, B2, B3, B4) and heldout (B3, B4c), stamped 'transfer' "
                   "by repo convention for multi-split files; cue rule is post hoc; factorised access/permission labels are marked DRAFT in their file",
           "splits": ["transfer", "heldout"], "cue_rule": {"precedence": ORDER, "see": "CUES in experiments/v2/r13_setb.py"},
           "B1": r1, "B2": r2, "B3": r3, "B3_not_stored": missing, "B4": r4}
    write_result(ROOT / V / "results_r13_setb.json", res, stamp("R13-setB", "transfer", sorted(INPUTS), model="mixed", prompt_id="COMPILER_V2_1"))
    for reg, x in r1.items():
        print("== B1", reg, x["n_false_safe"], x["gold"], x["by_route"])
        for cue, t in x["table"].items():
            print(f" {cue}: primary {t['nli_fs_primary']} any {t['nli_fs_any_cue']} gold {t['gold']} fails {t['gold_fails_on']}")
            for n, c in t["contract"].items():
                print(f"    {n}: ans {c['answers']} ok {c['correct']} mod {c['modality']}")
    for reg, x in r2.items():
        print("== B2", reg, x["points"])
        for n, t in x["systems"].items():
            print(" ", n, {k: v for k, v in t.items() if k != "list"})
    for split, regs in r3.items():
        for reg, t in regs.items():
            print("== B3", split, reg, "(definitive/n, selective_ok/definitive, FS, AV ok/gold)")
            for n, row in t.items():
                print(f" {n:34s} " + " | ".join(f"{f[:8]} {m['definitive']}/{m['n']} {m['definitive_correct']}/{m['definitive']} {m['false_safe']} {m['available_correct']}/{m['gold_available']}" for f, m in row.items()))
    print("missing", missing)
    print(json.dumps(r4["a_gemma_practical_available_recall_transfer"]))
    print(r4["c_heldout_specs"]["v2-frozen_commit_date"], [(f["model"], f["run"], f["added"], f["after_freeze"]) for f in r4["c_heldout_specs"]["files"]], r4["c_heldout_specs"]["gemma_heldout_compile_calls_logged"])
    for n, v in r4["d_fs_fc_overlap_transfer"].items():
        print(n, v)


if __name__ == "__main__":
    main()
