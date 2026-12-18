"""Null-contract control (D-016). A contract that keeps the record's anchor clock but says nothing about the route
(availability 'unknown', no policies) and is resolved with the same named assumptions. Whatever it gets right needs no
reading of the documentation. Items it gets wrong form the 'documentation-dependent' subset, defined independently of
every evaluated system; we report each system's accuracy on that subset."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "experiments/heldout"))

from routepit.adapters.pilot import ASSUMPTIONS  # noqa: E402
from routepit.compilation.rule_compiler import compile_item  # noqa: E402
from routepit.contract import TemporalContract  # noqa: E402
from routepit.evaluation.metrics import point_metrics  # noqa: E402
from routepit.resolution.resolver import resolve  # noqa: E402

UNK = {"state": "unknown", "unknown_reason": "null contract"}


def null_pilot(i):
    d = compile_item(i).model_dump(mode="json", exclude_none=True)
    for a in d["access"]:
        if a["route"]["endpoint"] != "local_store":  # local receipt log is record metadata, not documentation
            a["route_availability"] = UNK
    d["policy"] = []
    if i["family"] == "FRED":
        d["clocks"] = {}
    return TemporalContract.model_validate(d)


def run(items, contract_fn, asm_fn):
    out = {"strict": {}, "practical": {}}
    for i in items:
        q, c = i["query"], contract_fn(i)
        t = datetime.fromisoformat(q["cutoff"])
        out["strict"][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], t)
        out["practical"][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], t, asm_fn(i))
    return out


def subset_table(items, null, systems):
    res = {}
    for reg in ("strict", "practical"):
        dep = [i for i in items if null[reg][i["id"]] != i["labels"][reg]]
        row = {"n_items": len(items), "null_accuracy": 1 - len(dep) / len(items), "n_doc_dependent": len(dep)}
        for name, p in systems.items():
            row[name] = sum(p[reg][i["id"]] == i["labels"][reg] for i in dep) / len(dep) if dep else None
            row[name + "_false_safe"] = sum(p[reg][i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE" for i in dep) / len(dep) if dep else None
        res[reg] = row
    return res


def controls(items, null):
    const = {r: {i["id"]: "UNRESOLVED" for i in items} for r in ("strict", "practical")}
    keep = ("accuracy", "false_safe_rate", "fcr", "route_swap_accuracy", "same_answer_when_gold_differs")
    return {name: {reg: {k: point_metrics(items, p[reg], reg)[k] for k in keep} for reg in ("strict", "practical")}
            for name, p in (("null_contract", null), ("always_unresolved", const))}


def load(p):
    return json.loads(Path(p).read_text())


def main():
    out = {}
    pil = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    null_p = run(pil, null_pilot, lambda i: ASSUMPTIONS.get(i["query"]["route"]))
    sp = {"route_agnostic": load(ROOT / "experiments/baselines/preds_pilot_route_agnostic.json"),
          "rule_compiler": load(ROOT / "experiments/baselines/preds_pilot_rule_compiler.json"),
          **{f"llm_compiler_r{k}": load(ROOT / f"experiments/llm/preds_pilot_llm_compiler_r{k}.json") for k in range(3)},
          "llm_qa_docs": load(ROOT / "experiments/llm/preds_pilot_llm_qa_docs.json"),
          "llm_qa_closed": load(ROOT / "experiments/llm/preds_pilot_llm_qa_closed.json")}
    out["pilot"] = subset_table(pil, null_p, sp)
    out["pilot_controls"] = controls(pil, null_p)

    import run_heldout as H  # noqa: E402
    from build_heldout import assumption_for  # noqa: E402
    ho = [json.loads(l) for l in (ROOT / "benchmarks/heldout/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    null_h = run(ho, lambda i: H.build_contract(i, UNK, [], "null"), assumption_for)
    hd = ROOT / "experiments/heldout"
    sh = {n: load(hd / f"preds_heldout_{n}.json") for n in ("route_agnostic", "rule_compiler")}
    for k in range(3):
        if (hd / f"preds_heldout_llm_compiler_r{k}.json").exists():
            sh[f"llm_compiler_r{k}"] = load(hd / f"preds_heldout_llm_compiler_r{k}.json")
    if (hd / "preds_heldout_llm_qa_docs.json").exists():
        sh["llm_qa_docs"] = load(hd / "preds_heldout_llm_qa_docs.json")
    out["heldout"] = subset_table(ho, null_h, sh)
    out["heldout_controls"] = controls(ho, null_h)
    comp = {}
    for i in ho:
        if null_h["practical"][i["id"]] != i["labels"]["practical"]:
            comp[i["family"]] = comp.get(i["family"], 0) + 1
    out["heldout_doc_dependent_practical_by_family"] = comp
    comp = {}
    for i in pil:
        if null_p["practical"][i["id"]] != i["labels"]["practical"]:
            comp[i["family"]] = comp.get(i["family"], 0) + 1
    out["pilot_doc_dependent_practical_by_family"] = comp
    (ROOT / "experiments/analysis/results_null_contract.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    for split in ("pilot", "heldout"):
        for reg, row in out[split].items():
            print(split, reg, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items() if not k.endswith("_false_safe")})
        for name, regs in out[split + "_controls"].items():
            print(" ", split, name, {reg: {k: round(v, 2) for k, v in m.items() if v == v} for reg, m in regs.items()})
    print("doc-dependent by family", out["pilot_doc_dependent_practical_by_family"], out["heldout_doc_dependent_practical_by_family"])


if __name__ == "__main__":
    main()
