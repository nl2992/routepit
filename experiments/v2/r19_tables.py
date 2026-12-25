"""R19 (zero model calls, DEVELOPMENT): from stored outputs only, (1) the cells of the main results table on transfer and
held-out, (2) transfer label sensitivity (5 contested items, 12 usual-time negatives) for v2 contracts and prompts,
(3) headline systems under pre-adjudication, adjudicated and second-annotator labels, and without the 12 purpose variants.
Reads labels, writes none."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
import w5_second_annotator_rank as W5  # noqa: E402  (main is guarded)
from routepit.v2 import verify as VF  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

V, T = ROOT / "experiments/v2", ROOT / "experiments/transfer"
USED = set()
LABS = ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED")


def load(p, key=None):
    USED.add(str(p.relative_to(ROOT)).replace("\\", "/"))
    d = json.loads(p.read_text(encoding="utf-8"))
    return d[key] if key else d


def direct(p):
    d = load(p)
    return d.get("preds", d)


def per_question(s):
    specs = load(V / "specs_b24_query_transfer_deepseek-flash.json")
    units = {u["unit_id"]: u for u in s.units()}
    out = {}
    for cfg in ("none", "full"):
        C = {}
        for i in s.items:
            base, pub = s.base(i)
            sp = {} if "parse_error" in specs[i["id"]] else specs[i["id"]]
            tz, cal = s.ctx(i)
            docs = units[i["query"]["route"]]["docs"]
            c = compile_contract(sp, base, i["query"]["route"], s.store, docs, tz, cal, pub)
            if cfg != "none":
                with S.config(cfg):
                    c = VF.verify(c, "repair", s.store, docs).contract
            C[i["id"]] = c
        out[cfg] = S.answers(s, C)
    return out


def systems(split):
    """{row: [run answers]}, each run {regime: {id: answer}}."""
    s = v2_splits.get(split)
    P = {"null contract": [S.answers(s, S.contracts(s, {}, "none"))],
         "always UNRESOLVED": [{g: {i["id"]: "UNRESOLVED" for i in s.items} for g in s.regimes}]}
    for name, pfx, tg, cfg in (("contracts none", "specs_v21", "_deepseek-flash", "none"), ("contracts repair", "specs_v21", "_deepseek-flash", "full"),
                               ("luna contracts repair", "specs_v21", "", "full"), ("gemma contracts repair", "specs_v21", "_gemma3-12b", "full")):
        for r in (0, 1):
            f = V / f"{pfx}_{split}{tg}_r{r}.json"
            if f.exists():
                P.setdefault(name, []).append(S.answers(s, S.contracts(s, load(f), cfg)))
    P["rules prompt"] = [direct(V / f"results_r17_rules_conventions_{split}.json")]
    if split == "transfer":
        P["plain"] = [direct(T / "preds_transfer_llm_qa_docs_deepseek-flash.json"), direct(V / "results_r3_plain_r1.json")]
        P["docs first"] = [direct(V / "results_p13b_docs_first_qa.json"), direct(V / "results_r3_docsfirst_r2.json")]
        P["clause NLI"] = [direct(V / "preds_b25_nli_transfer_deepseek-flash.json")]
        pq = per_question(s)
        P["per-question none"], P["per-question repair"] = [pq["none"]], [pq["full"]]
        P["luna plain"] = [direct(T / "preds_transfer_llm_qa_docs.json")]
        P["gemma plain"] = [direct(T / "preds_transfer_llm_qa_docs_gemma3-12b.json")]
    else:
        P["plain"] = [direct(V / "results_r6_heldout_direct_deepseek-flash.json")]
        P["docs first"] = [direct(V / "results_p13b_docs_first_qa_heldout.json")]
        P["luna plain"] = [direct(ROOT / "experiments/heldout/preds_heldout_llm_qa_docs.json")]
        P["gemma plain"] = [direct(V / "results_r6_heldout_direct_gemma3-12b.json")]
    return s, P


def metrics(p, gold, ids):
    a = [(p.get(i), gold[i]) for i in ids]
    d = [(x, g) for x, g in a if x in ("AVAILABLE", "UNAVAILABLE")]
    return {"n": len(a), "correct": sum(x == g for x, g in a), "false_safe": sum(x == "AVAILABLE" != g for x, g in a),
            "false_certifications": sum(g == "UNRESOLVED" for _, g in d), "coverage": round(len(d) / len(a), 3),
            "available_correct": sum(x == g == "AVAILABLE" for x, g in a), "gold_available": sum(g == "AVAILABLE" for _, g in a),
            "invalid_or_missing": sum(x not in LABS for x, _ in a)}


def main():
    data = {n: systems(n) for n in ("transfer", "heldout")}
    main_table = {}
    for n, (s, P) in data.items():
        ids = [i["id"] for i in s.items]
        main_table[n] = {row: {g: [metrics(p[g], {i["id"]: i["labels"][g] for i in s.items}, ids) for p in runs] for g in s.regimes}
                         for row, runs in P.items()}
    # regression against published cells
    r17 = load(V / "results_r17_score.json")
    for n in ("transfer", "heldout"):
        for row, key in (("rules prompt", "rules+conventions (K-RC)"), ("null contract", "null contract")):
            for g in ("strict", "practical"):
                assert main_table[n][row][g][0] == r17[n]["table"][key][g], (n, row, g)
    assert [main_table["transfer"]["per-question none"][g][0]["correct"] for g in ("strict", "practical")] == [86, 79]

    # (2) label sensitivity on transfer
    s, P = data["transfer"]
    ids = [i["id"] for i in s.items]
    cur = {g: {i["id"]: i["labels"][g] for i in s.items} for g in s.regimes}
    contested = [f"usda_0{k}__purpose:trading_decision:1000" for k in (1, 2, 3)] + [f"ons_0{k}__route:ons_prerelease:0815" for k in (1, 2)]
    usual = ([f"dbt_0{k}__{v}" for k in (1, 2, 3) for v in ("web:0900", "route:dbt_website:prev1500")] +
             [f"ons_0{k}__web:0650" for k in (1, 2, 3, 4)] + ["ons_03", "ons_04"])
    assert len(contested) == 5 and len(usual) == 12 and set(contested + usual) <= set(ids)
    keep = [i for i in ids if i not in contested]
    alt = dict(cur["strict"]) | {i: "UNRESOLVED" for i in usual}
    sens = {"contested": contested, "usual_time_negatives": {i: cur["strict"][i] for i in usual}, "systems": {}}
    for row, runs in P.items():
        sens["systems"][row] = {"practical_without_5_contested": [metrics(p["practical"], cur["practical"], keep) for p in runs],
                                "strict_12_usual_time_unresolved": [metrics(p["strict"], alt, ids) for p in runs]}
    assert sens["systems"]["null contract"]["practical_without_5_contested"][0]["correct"] == 45
    assert sens["systems"]["null contract"]["strict_12_usual_time_unresolved"][0]["correct"] == 53
    assert sens["systems"]["luna plain"]["practical_without_5_contested"][0]["correct"] == 50
    assert sens["systems"]["luna plain"]["strict_12_usual_time_unresolved"][0]["correct"] == 64

    # (3) label states
    purpose = [json.loads(line)["id"] for line in (ROOT / "benchmarks/factorised/transfer.jsonl").read_text(encoding="utf-8").splitlines()
               if json.loads(line)["strict"]["permission_rests_on_unnamed_scope"]]
    assert len(purpose) == 12
    second = {"transfer": W5.ann_labels(), "heldout": {g: {} for g in ("strict", "practical")}}
    for x in csv.DictReader(open(ROOT / "benchmarks/second_annotator/sheet.csv", encoding="utf-8")):
        if x["split"] == "heldout":
            for g in ("strict", "practical"):
                second["heldout"][g][x["id"]] = x[f"label_{g}"].strip().upper()
    states = {}
    for n, (s, P) in data.items():
        ids = [i["id"] for i in s.items]
        for g in s.regimes:
            adj = {i["id"]: i["labels"][g] for i in s.items}
            pre = dict(adj)
            for i in s.items:
                for reg, old, new in re.findall(r"ADJUDICATED (\w+): (\w+) -> (\w+)", i.get("label_status", "")):
                    if reg == g:
                        assert adj[i["id"]] == new
                        pre[i["id"]] = old
            sec = second[n][g]
            views = [("pre_adjudication", pre, ids), ("adjudicated", adj, ids), ("second_annotator", sec, list(sec)),
                     ("adjudicated_same_items_as_second", adj, list(sec))]
            if n == "transfer":
                views.append(("adjudicated_without_purpose_variants", adj, [i for i in ids if i not in purpose]))
            for view, gold, sel in views:
                states.setdefault(f"{n} {g}", {})[view] = {"n": len(sel), "changed_from_adjudicated": sum(gold[i] != adj[i] for i in sel),
                                                           "systems": {row: [metrics(p[g], gold, sel) for p in runs] for row, runs in P.items()}}
    write_result(V / "results_r19_tables.json", {"note": "zero calls; DEVELOPMENT; see module docstring", "main_table": main_table,
                                                  "label_sensitivity": sens, "label_states": states},
                 stamp("R19-tables", "transfer", sorted(USED) + ["benchmarks/heldout/cases.jsonl", "benchmarks/transfer/cases.jsonl",
                       "benchmarks/second_annotator/sheet.csv", "benchmarks/pair_adjudication/sheet.csv"], model="mixed", prompt_id="COMPILER_V2_1", calls=0))

    def cell(m, k):
        v = [x[k] for x in m]
        return str(v[0]) if min(v) == max(v) else f"{min(v)}-{max(v)}"
    for n, t in main_table.items():
        for row, regs in t.items():
            print(n, f"{row:24s}", " | ".join(f"{g[0]} c{cell(m,'correct')} fs{cell(m,'false_safe')} fc{cell(m,'false_certifications')} "
                  f"cov{cell(m,'coverage')} av{cell(m,'available_correct')}" for g, m in regs.items()), f"runs{len(regs['strict'])}")
    print("usual", sens["usual_time_negatives"])
    for row, v in sens["systems"].items():
        print("sens", f"{row:24s}", " | ".join(f"{k[:6]} c{cell(m,'correct')}/{m[0]['n']} fs{cell(m,'false_safe')}" for k, m in v.items()))
    for slot, views in states.items():
        for view, x in views.items():
            print("state", slot, view, x["n"], "changed", x["changed_from_adjudicated"], "; ".join(
                f"{r}={cell(m,'correct')}/fs{cell(m,'false_safe')}" for r, m in x["systems"].items()))


if __name__ == "__main__":
    main()
