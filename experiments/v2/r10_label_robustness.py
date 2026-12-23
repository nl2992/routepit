"""R10 (zero calls, DEVELOPMENT): label robustness. Accuracy (a) on the 119 double-annotated items against current gold,
(b) on the cells where the original and second annotator agreed, (c) against the second annotator's labels, (d) on all
items against pre-adjudication and current gold; and, per system, whether each adjudicated label change moved toward or
against the system's answer. Reads labels, writes none. Splits: pilot, heldout, transfer, perturb, perturb2 (modality in
(d) only, it has no double annotation or adjudication). Stamped "transfer" by repository convention for multi-split files."""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
sys.path.insert(0, str(ROOT / "experiments/analysis"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
import null_contract as NC  # noqa: E402  (main() is guarded)
from routepit.v2.provenance import stamp, write_result  # noqa: E402

SPLITS = ("pilot", "heldout", "transfer", "perturb", "perturb2", "modality")
SP = {n: v2_splits.get(n) for n in SPLITS}


def js(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def rows(p):
    return list(csv.DictReader((ROOT / p).open(encoding="utf-8")))


DIRECT = {("gpt-6-luna direct", "pilot"): "experiments/llm/preds_pilot_llm_qa_docs.json",
          ("gpt-6-luna direct", "heldout"): "experiments/heldout/preds_heldout_llm_qa_docs.json",
          ("gpt-6-luna direct", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs.json",
          ("gpt-6-luna direct", "perturb"): "experiments/perturb/preds_perturb_llm_qa_docs.json",  # not in r4/r7; same QA_DOCS runner
          ("gpt-6-luna direct", "perturb2"): "experiments/perturb/preds_perturb_p2_llm_qa_docs.json",
          ("deepseek-flash direct", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
          # results_r3_docsfirst_r1.json is excluded: the run stopped on HTTP 402 (19 of 95 invalid), incomplete, not analysed
          ("deepseek-flash docs-first", "transfer"): "experiments/v2/results_p13b_docs_first_qa.json",
          ("gemma3:12b direct", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json",
          ("gemma3:12b direct", "heldout"): "experiments/v2/results_r6_heldout_direct_gemma3-12b.json"}
CONTRACTS = [("deepseek-flash contracts", "deepseek v2.1", ("none", "full")), ("gpt-6-luna contracts", "luna v2.1", ("full",)),
             ("gemma3:12b contracts", "gemma v2.1", ("full",))]


def systems():
    """{system: {split: {regime: {id: answer}}}}; a split with no stored run is absent."""
    P = {}
    for n, s in SP.items():
        P.setdefault("null contract", {})[n] = S.answers(s, S.contracts(s, {}, "none"))
        P.setdefault("always UNRESOLVED", {})[n] = {g: {i["id"]: "UNRESOLVED" for i in s.items} for g in s.regimes}
        for name, m, arms in CONTRACTS:
            pfx, tg = S.MODELS[m]
            for cfg in arms:
                for r in (0, 1):
                    f = ROOT / f"experiments/v2/{pfx}_{n}{tg}_r{r}.json"
                    if f.exists():
                        P.setdefault(f"{name} {cfg} r{r}", {})[n] = S.answers(s, S.contracts(s, json.loads(f.read_text(encoding="utf-8")), cfg))
    for (name, n), f in DIRECT.items():
        if (ROOT / f).exists():
            d = js(f)
            d = d.get("preds", d)
            P.setdefault(name, {})[n] = {"doc": d} if SP[n].regimes == ("doc",) else {g: d[g] for g in SP[n].regimes}  # perturb files are flat {id: label}
        else:
            print("MISSING", f)
    # the paper's pilot / held-out null contract is the v1 one (experiments/analysis/null_contract.py)
    import run_heldout as H
    from build_heldout import assumption_for
    for n, fn, asm in (("pilot", NC.null_pilot, lambda i: NC.ASSUMPTIONS.get(i["query"]["route"])),
                       ("heldout", lambda i: H.build_contract(i, NC.UNK, [], "null"), assumption_for)):
        P.setdefault("null contract (v1, as in paper)", {})[n] = NC.run(SP[n].items, fn, asm)
    P["null contract (v1, as in paper)"]["transfer"] = js("experiments/transfer/preds_transfer_null_contract.json")
    v1 = P.pop("null contract (v1, as in paper)")
    assert all(v1[n][g][k] == P["null contract"][n][g][k] for n in v1 for g in v1[n] for k in P["null contract"][n][g]), "v1 and v2 null differ"
    return P


def main():
    P = systems()
    cur = {(n, i["id"], g): i["labels"][g] for n, s in SP.items() for i in s.items for g in s.regimes}
    byq = {(n, i["question"]): i["id"] for n, s in SP.items() for i in s.items}
    # adjudicated cells; 'pairs' rows carry pair ids, matched by question as in scripts/apply_adjudication.py
    adj = {}
    for r in rows("benchmarks/adjudication/sheet.csv"):
        if not r["adjudicated_label"]:
            continue
        iid = r["id"] if (r["split"], r["id"], r["regime"]) in cur else byq[(r["split"], r["question"])]
        k = (r["split"], iid, r["regime"])
        val = (r["label_original"], r["adjudicated_label"])
        if k in adj:
            assert adj[k]["val"] == val, (k, adj[k], val)
            adj[k]["sources"].append(r["source"])
        else:
            adj[k] = {"val": val, "sources": [r["source"]]}
        assert cur[k] == val[1], (k, cur[k], val)
    # Pre-adjudication labels come from the label_status notes written by apply_adjudication.py, NOT from the sheet's
    # label_original: the sheet was rebuilt after applying, so its "consistency" rows show the post-adjudication label there.
    changed = {}
    for n, s in SP.items():
        for i in s.items:
            for g, old, new in re.findall(r"ADJUDICATED (\w+): (\w+) -> (\w+)", i.get("label_status", "")):
                k = (n, i["id"], g)
                assert k not in changed and cur[k] == new and k in adj, k
                changed[k] = {"val": (old, new), "sources": adj[k]["sources"]}
    stale = [k for k, v in adj.items() if k not in changed and v["val"][0] != v["val"][1]]
    assert not stale and all(adj[k]["val"][0] in (v["val"][0], v["val"][1]) for k, v in changed.items()), stale
    pre = dict(cur) | {k: v["val"][0] for k, v in changed.items()}
    # second annotator
    key = {r["id"]: r for r in rows("benchmarks/second_annotator/key.csv")}
    sheet = {r["id"]: r for r in rows("benchmarks/second_annotator/sheet.csv")}
    orig, second = {}, {}
    for iid, r in key.items():
        for g in ("strict", "practical", "doc"):
            if r[f"gold_{g}"]:
                k = (r["split"], iid, g)
                orig[k], second[k] = r[f"gold_{g}"], sheet[iid][f"label_{g}"].strip().upper()
    assert len(key) == 119 and all(pre[k] == v for k, v in orig.items()), "reconstructed pre-adjudication labels != key.csv"

    def acc(name, n, g, ids, gold):
        if not ids:
            return None
        p = P[name][n][g]
        k = sum(p.get(i) == gold[(n, i, g)] for i in ids)
        return {"correct": k, "n": len(ids), "acc": round(k / len(ids), 4),
                "fs": sum(p.get(i) == "AVAILABLE" and gold[(n, i, g)] != "AVAILABLE" for i in ids)}

    tables = {t: {} for t in ("a_119_current", "b_agreed", "c_second", "d_all_pre", "d_all_current")}
    for n, s in SP.items():
        for g in s.regimes:
            dbl = [k[1] for k in orig if k[0] == n and k[2] == g]
            agreed = [i for i in dbl if orig[(n, i, g)] == second[(n, i, g)]]
            every = [i["id"] for i in s.items]
            for name in P:
                if n not in P[name]:
                    continue
                for t, ids, gold in (("a_119_current", dbl, cur), ("b_agreed", agreed, cur), ("c_second", dbl, second),
                                     ("d_all_pre", every, pre), ("d_all_current", every, cur)):
                    v = acc(name, n, g, ids, gold)
                    if v:
                        tables[t].setdefault(f"{n} {g}", {})[name] = v

    direction = {}
    for name in P:
        for (n, iid, g), v in changed.items():
            if n not in P[name]:
                continue
            old, new = v["val"]
            a = P[name][n][g].get(iid)
            d = "toward" if a == new else "against" if a == old else "neither"
            for slot in (f"{n} {g}", f"{n} {g} [{'sample/pairs' if set(v['sources']) & {'sample', 'pairs'} else 'consistency'}]", "all"):
                direction.setdefault(name, {}).setdefault(slot, {"toward": 0, "against": 0, "neither": 0})[d] += 1

    cells = {f"{n} {g} {src}": sum(1 for k, v in adj.items() if (k[0], k[2]) == (n, g) and src in v["sources"]) for n, _, g in adj for src in ("sample", "pairs", "consistency")}
    counts = {"adjudicated_cells": len(adj), "changed_cells": len(changed),
              "changed_cells_in_119_sample": sum(k in orig for k in changed),
              "changed_cells_by_source": {src: sum(src in v["sources"] for v in changed.values()) for src in ("sample", "pairs", "consistency")},
              "changed_items": len({k[:2] for k in changed}),
              "changed_by_split_regime": {f"{n} {g}": sum((k[0], k[2]) == (n, g) for k in changed) for n, _, g in sorted(changed)},
              "adjudicated_by_split_regime_source": {k: v for k, v in sorted(cells.items()) if v},
              "sample119_cells": len(orig), "sample119_disagreeing_cells": sum(orig[k] != second[k] for k in orig),
              "sample119_disagreeing_items": len({k[:2] for k in orig if orig[k] != second[k]}),
              "sample119_cells_changed_by_adjudication": sum(orig[k] != cur[k] for k in orig)}
    changes = [{"split": k[0], "id": k[1], "regime": k[2], "old": v["val"][0], "new": v["val"][1], "sources": v["sources"]} for k, v in sorted(changed.items())]

    for t, tab in tables.items():
        print(f"\n== {t}")
        for slot, row in tab.items():
            print(f"-- {slot} (n={next(iter(row.values()))['n']})")
            for name, v in row.items():
                print(f"   {name:36s} {v['correct']:3d} {v['acc']:.3f} fs={v['fs']}")
    print("\n== direction (toward/against/neither)")
    for name, d in direction.items():
        print(f"   {name:36s} " + "  ".join(f"{k} {v['toward']}/{v['against']}/{v['neither']}" for k, v in d.items()))
    print(json.dumps(counts, indent=1))
    for c in changes:
        print(c["split"], c["regime"], c["id"], c["old"], "->", c["new"], c["sources"])
    invalid = {f"{name} {n}": {g: sum(P[name][n][g].get(i["id"]) not in ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED") for i in SP[n].items)
                               for g in SP[n].regimes} for name, n in DIRECT if name in P and n in P[name]}
    print("invalid or missing direct answers", invalid)
    write_result(ROOT / "experiments/v2/results_r10_label_robustness.json",
                 {"note": "zero calls, DEVELOPMENT; label robustness over splits pilot, heldout, transfer, perturb, perturb2, modality. Pre-adjudication labels come from the label_status notes in cases.jsonl, not "
                  "from label_original in the adjudication sheet (post-adjudication in its consistency rows)",
                  "counts": counts, "invalid_direct_answers": invalid, "changes": changes, "tables": tables, "direction": direction},
                 stamp("R10-label-robustness", "transfer", ["benchmarks/adjudication/sheet.csv", "benchmarks/second_annotator/sheet.csv",
                       "benchmarks/second_annotator/key.csv"] + [f"benchmarks/{n}/cases.jsonl" for n in SPLITS], model="mixed", prompt_id="COMPILER_V2_1"))


if __name__ == "__main__":
    main()
