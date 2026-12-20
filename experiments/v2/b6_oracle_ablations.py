"""B6 (ROADMAP_V2): oracle ablations, zero model calls. DEVELOPMENT analysis (D-040).

Cached legacy compiler outputs (v0/v1 specs, gpt-6-luna; Qwen v1 on set 2) are rebuilt into contracts exactly as in the
original runs, bridged to ContractV2, and resolved with the v2 resolver under five conditions:
  pred        compiled contract as is (checked against the original v1-resolver predictions)
  pred+rep    deterministic verifier repair (verify.py, 'repair' mode; no quote-existence check for synthetic docs)
  goldT+predP gold timing (route possession + publication clock) with the compiled policies
  predT+goldP compiled timing with the gold policies
  gold        gold contract (ceiling check: must be 1.00)
Gold contracts: pilot hand contracts (adapters/pilot.py, labels human-verified D-013) and the perturbation-set hand
contracts (scripts/build_perturb*.py, the source of those labels). Transfer has no hand contract (B6b)."""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "experiments/perturb"))
sys.argv = [sys.argv[0]]
import build_perturb as BP  # noqa: E402
import build_perturb2 as BP2  # noqa: E402
import run_perturb as RP  # noqa: E402
from routepit.adapters.pilot import ASSUMPTIONS, contract_for  # noqa: E402
from routepit.compilation.llm_compiler import compile_item_llm  # noqa: E402
from routepit.resolution.resolver import resolve as resolve_v1  # noqa: E402
from routepit.v2.contract_v2 import ContractV2  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

CONDS = ["pred", "pred+rep", "goldT+predP", "predT+goldP", "gold"]


def swap(pred: ContractV2, gold: ContractV2, timing: bool) -> ContractV2:
    p, g = pred.model_dump(mode="python"), gold.model_dump(mode="python")
    if timing:
        gp = {(r["route_id"], tuple(r["recipients"]["values"])): r["possession"] for r in g["routes"]}
        for r in p["routes"]:
            r["possession"] = gp.get((r["route_id"], tuple(r["recipients"]["values"])), r["possession"])
        p["publication"], p["anchor"] = g["publication"], g["anchor"] or p["anchor"]
    else:
        p["policies"] = g["policies"]
    return ContractV2.model_validate(p)


def run(items, pred_fn, gold_fn, regs):
    """regs: list of (regime name, label key, assumption fn)."""
    ok = {f"{r}:{c}": 0 for r, *_ in regs for c in CONDS}
    fs = {f"{r}:{c}": 0 for r, *_ in regs for c in CONDS}
    v1_agree = 0
    for i in items:
        q = i["query"]
        t = datetime.fromisoformat(q["cutoff"])
        pv1 = pred_fn(i)
        pred, gold = from_v1(pv1), from_v1(gold_fn(i))
        cs = {"pred": pred, "pred+rep": verify(pred, "repair").contract, "goldT+predP": swap(pred, gold, True),
              "predT+goldP": swap(pred, gold, False), "gold": gold}
        for reg, key, afn in regs:
            asm = afn(q)
            g = i["labels"][key]
            for c, con in cs.items():
                a = resolve(con, q["route"], q["recipient"], q["purpose"], t, asm).final
                ok[f"{reg}:{c}"] += a == g
                fs[f"{reg}:{c}"] += a == "AVAILABLE" and g != "AVAILABLE"
            v1_agree += resolve_v1(pv1, q["route"], q["recipient"], q["purpose"], t, asm) == resolve(pred, q["route"], q["recipient"], q["purpose"], t, asm).final
    n = len(items)
    return {"n": n, "bridge_agrees_with_v1_resolver": f"{v1_agree}/{n * len(regs)}",
            "accuracy": {k: round(v / n, 3) for k, v in ok.items()}, "false_safe": {k: round(v / n, 3) for k, v in fs.items()}}


def hand_contracts(split, T):
    m = {}
    for t in T:
        for ri, a in enumerate(t["records"]):
            rec = {"source": t["provider"], "record_id": f"{t['tid']}_rec{ri + 1}", "synthetic": True, **t["record_fields"](a)}
            for vid in t["variants"]:
                c = BP.contract(t, rec, a, vid)
                for qid, *_ in t["queries"]:
                    m[f"{t['tid']}__rec{ri + 1}__{vid}__{qid}"] = c
    return m


def main():
    out = {"note": "DEVELOPMENT analysis (D-040); zero model calls", "splits": {}}
    # ---------------------------------------------------------------------------------------------------- pilot ------
    pilot = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    regs = [("strict", "strict", lambda q: None), ("practical", "practical", lambda q: ASSUMPTIONS.get(q["route"]))]
    for r, ver in (("r0", "v0"), ("r1", "v0"), ("r2", "v0"), ("v1_r0", "v1"), ("v1_r1", "v1")):
        specs = json.loads((ROOT / f"experiments/llm/specs_llm_compiler_{r}.json").read_text(encoding="utf-8"))
        out["splits"][f"pilot/{r}"] = run(pilot, lambda i: compile_item_llm(i, specs, ver), contract_for, regs)

    # ------------------------------------------------------------------------------------------- perturbation sets ---
    for split, T, runs in (("perturb", BP.T, [("perturb_llm_compiler_r0", "v0"), ("perturb_llm_compiler_r1", "v0"),
                                              ("perturb_v1_llm_compiler_r0", "v1"), ("perturb_v1_llm_compiler_r1", "v1")]),
                           ("perturb2", BP2.T2, [("perturb_p2_llm_compiler_r0", "v0"), ("perturb_p2_llm_compiler_r1", "v0"),
                                                 ("perturb_p2_v1_llm_compiler_r0", "v1"), ("perturb_p2_v1_llm_compiler_r1", "v1"),
                                                 ("perturb_p2_v1_qwen3-8b_llm_compiler_r0", "v1"), ("perturb_p2_v1_qwen3-8b_llm_compiler_r1", "v1")])):
        RP.B = ROOT / f"benchmarks/{split}"
        RP.META = json.loads((RP.B / "templates.json").read_text(encoding="utf-8"))
        items = [json.loads(l) for l in (RP.B / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
        H = hand_contracts(split, T)
        for r, ver in runs:
            specs = json.loads((ROOT / f"experiments/perturb/specs_{r}.json").read_text(encoding="utf-8"))
            out["splits"][f"{split}/{r}"] = run(items, lambda i: RP.llm_contract(i, specs.get(i["doc_id"], {}), ver), lambda i: H[i["id"]],
                                                [("doc", "doc", lambda q: None)])

    for k, v in out["splits"].items():
        acc = v["accuracy"]
        regs_ = sorted({x.split(":")[0] for x in acc})
        for reg in regs_:
            print(f"{k:45s} {reg:9s} " + "  ".join(f"{c} {acc[f'{reg}:{c}']:.2f}/{v['false_safe'][f'{reg}:{c}']:.2f}" for c in CONDS), "| bridge", v["bridge_agrees_with_v1_resolver"])
    ins = ["benchmarks/pilot/cases.jsonl", "benchmarks/perturb/cases.jsonl", "benchmarks/perturb2/cases.jsonl"]
    write_result(ROOT / "experiments/v2/results_b6_oracle.json", out, stamp("B6", "pilot", ins))


if __name__ == "__main__":
    main()
