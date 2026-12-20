"""D1 matched baselines + D4 provider-clustered robustness (zero model calls). DEVELOPMENT numbers (D-040); v2.1 is
in-sample (D-047). All systems use gpt-6-luna at low effort except the deterministic ones. Every system is scored on the
same items with the same labels. D4: bootstrap over providers (families), 2000 resamples, and leave-one-provider-out."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b7_eval as E  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

LEG = {"transfer": {
    "null contract (all unknown)": "experiments/transfer/preds_transfer_null_contract.json",
    "always UNAVAILABLE": "experiments/transfer/preds_transfer_always_unavailable.json",
    "scalar timestamp": "experiments/transfer/preds_transfer_scalar.json",
    "route-agnostic": "experiments/transfer/preds_transfer_route_agnostic.json",
    "direct QA + docs": "experiments/transfer/preds_transfer_llm_qa_docs.json",
    "factorised QA (decomposed v1)": "experiments/transfer/preds_transfer_llm_qa_decomposed.json",
    "factorised QA + deterministic combination (decomposed v2)": "experiments/transfer/preds_transfer_llm_qa_decomposed_v2.json",
    "v0 compiler r0": "experiments/transfer/preds_transfer_llm_compiler_r0.json",
    "v0 compiler r1": "experiments/transfer/preds_transfer_llm_compiler_r1.json",
    "v1 compiler r0": "experiments/transfer/preds_transfer_llm_compiler_v1_r0.json",
    "v1 compiler r1": "experiments/transfer/preds_transfer_llm_compiler_v1_r1.json",
    "direct QA + docs [qwen3-8b]": "experiments/transfer/preds_transfer_llm_qa_docs_qwen3-8b.json",
    "direct QA + docs [deepseek-flash]": "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
    "direct QA + docs [gemma3-12b]": "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json",
}, "pilot": {
    "scalar timestamp": "experiments/baselines/preds_pilot_scalar.json",
    "route-agnostic": "experiments/baselines/preds_pilot_route_agnostic.json",
    "rule compiler": "experiments/baselines/preds_pilot_rule_compiler.json",
    "direct QA closed-book": "experiments/llm/preds_pilot_llm_qa_closed.json",
    "direct QA + docs": "experiments/llm/preds_pilot_llm_qa_docs.json",
    "v0 compiler r0": "experiments/llm/preds_pilot_llm_compiler_r0.json",
    "v1 compiler r0": "experiments/llm/preds_pilot_llm_compiler_v1_r0.json",
    "v1 compiler r1": "experiments/llm/preds_pilot_llm_compiler_v1_r1.json",
}}
NOT_RUN = {"CoT direct QA": "not run: no CoT stage was declared before the freeze; adding one now is optional (declare + cap) and would be a new baseline, not a change to v2"}


def v2_preds(s, prefix, r, arm, tag=""):
    specs = json.loads((ROOT / f"experiments/v2/{prefix}_{s.name}{tag}_r{r}.json").read_text(encoding="utf-8"))
    C, _, _ = E.contracts(s, specs)
    P = E.answers(s, C)
    return {reg: P[f"{reg}:{arm}"] for reg in s.regimes}


def metrics(items, p, reg):
    n = len(items)
    acc = sum(p[i["id"]] == i["labels"][reg] for i in items) / n
    fs = sum(p[i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE" for i in items) / n
    return acc, fs


def main():
    res = {"note": "DEVELOPMENT numbers (D-040); v2.1 in-sample (D-047); gold contract = 1.00 by the B6b gate", "not_run": NOT_RUN, "splits": {}}
    rng = random.Random(0)
    for name in ("transfer", "pilot"):
        s = v2_splits.get(name)
        items = s.items
        systems = {}
        for k, f in LEG[name].items():
            if not (ROOT / f).exists():
                continue
            d = json.loads((ROOT / f).read_text(encoding="utf-8"))
            systems[k] = {reg: d[reg] for reg in s.regimes if reg in d}
        for prefix, lab in (("specs_v2", "v2 V1"), ("specs_v21", "v2.1 frozen")):
            for r in (0, 1):
                systems[f"{lab} r{r}, no verifier (structured extraction)"] = v2_preds(s, prefix, r, "none")
                systems[f"{lab} r{r}, verify+repair"] = v2_preds(s, prefix, r, "repair")
        for tg in ("_deepseek-flash", "_gemma3-12b"):
            if (ROOT / f"experiments/v2/RUNNING_{'G1' if 'gemma' in tg else 'K1'}.lock").exists():
                continue  # stage still running: no rows from partial runs
            for r in (0, 1):
                if (ROOT / f"experiments/v2/specs_v21_{name}{tg}_r{r}.json").exists():
                    systems[f"v2.1 frozen [{tg[1:]}] r{r}, no verifier"] = v2_preds(s, "specs_v21", r, "none", tg)
                    systems[f"v2.1 frozen [{tg[1:]}] r{r}, verify+repair"] = v2_preds(s, "specs_v21", r, "repair", tg)
        fams = sorted({i["family"] for i in items})
        table = {}
        for k, P in systems.items():
            row = {}
            for reg in s.regimes:
                if reg not in P or any(i["id"] not in P[reg] for i in items):
                    continue
                acc, fs = metrics(items, P[reg], reg)
                boots = []
                for _ in range(2000):
                    pick = [rng.choice(fams) for _ in fams]
                    sub = [i for f in pick for i in items if i["family"] == f]
                    boots.append(metrics(sub, P[reg], reg)[0])
                boots.sort()
                lopo = {f: round(metrics([i for i in items if i["family"] != f], P[reg], reg)[0], 3) for f in fams}
                by = {f: round(metrics([i for i in items if i["family"] == f], P[reg], reg)[0], 3) for f in fams}
                row[reg] = {"acc": round(acc, 3), "false_safe": round(fs, 3), "provider_bootstrap_95": [round(boots[50], 3), round(boots[1949], 3)],
                            "leave_one_provider_out": lopo, "by_provider": by}
            if row:
                table[k] = row
        res["splits"][name] = {"n": len(items), "providers": fams, "systems": table}
        print(f"== {name} (n={len(items)}, providers {fams})")
        for k, row in table.items():
            print(f"  {k:62s} " + "  ".join(f"{reg} {v['acc']:.2f} [{v['provider_bootstrap_95'][0]:.2f},{v['provider_bootstrap_95'][1]:.2f}] FS {v['false_safe']:.2f}" for reg, v in row.items()))
    write_result(ROOT / "experiments/v2/results_d1_d4.json", res,
                 stamp("D1+D4", "transfer", [f for d in LEG.values() for f in d.values() if (ROOT / f).exists()], model="gpt-6-luna", prompt_id="mixed"))


if __name__ == "__main__":
    main()
