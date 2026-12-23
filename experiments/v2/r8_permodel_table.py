"""ARIS Opus R8 (zero model calls, DEVELOPMENT; transfer, 95 items): per model, the checked v2.1 contracts against that
model's best stored direct prompt. All cells are recomputed from stored predictions/specs against the current labels.
Best direct = most correct answers summed over strict and practical among the complete stored direct runs (runs stopped
by HTTP 402, D-132, are not candidates)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

V, T, REG, DEF = ROOT / "experiments/v2", ROOT / "experiments/transfer", ("strict", "practical"), ("AVAILABLE", "UNAVAILABLE")
s = v2_splits.get("transfer")
lab = {i["id"]: i["labels"] for i in s.items}


def load(path, key=None):
    d = json.loads(path.read_text(encoding="utf-8"))
    return d[key] if key else d


def metrics(p, reg):
    assert set(p[reg]) == set(lab), "prediction ids differ from the split"
    pairs = [(p[reg][k], lab[k][reg]) for k in lab]
    tp = sum(a == g == "AVAILABLE" for a, g in pairs)
    pred, gold = sum(a == "AVAILABLE" for a, _ in pairs), sum(g == "AVAILABLE" for _, g in pairs)
    c = sum(a == g for a, g in pairs)
    return {"correct": c, "acc": round(c / len(pairs), 2), "false_safe": pred - tp,
            "false_cert": sum(a in DEF and g == "UNRESOLVED" for a, g in pairs),
            "av_pred": pred, "av_gold": gold, "av_tp": tp,
            "av_precision": round(tp / pred, 2) if pred else None, "av_recall": round(tp / gold, 2) if gold else None}


both = lambda p: {reg: metrics(p, reg) for reg in REG}
plain = lambda suffix: T / f"preds_transfer_llm_qa_docs{suffix}.json"

DIRECT = {
    "deepseek-flash": {"plain": (plain("_deepseek-flash"),), "plain, second run": (V / "results_r3_plain_r1.json", "preds"),
                       "docs first": (V / "results_p13b_docs_first_qa.json", "preds"),
                       "decomposed v3": (T / "preds_transfer_llm_qa_decomposed_v3_deepseek-flash.json",),
                       "evidence-quoting, before checks": (V / "preds_b26_direct_verified_transfer_deepseek-flash.json",)},
    "gpt-6-luna": {"plain": (plain(""),), **{f"decomposed {v}": (T / f"preds_transfer_llm_qa_decomposed{'' if v == 'v1' else '_' + v}.json",) for v in ("v1", "v2", "v3")}},
    "gemma3:12b": {"plain": (plain("_gemma3-12b"),)},
    "deepseek-v4-pro": {"plain": (plain("_deepseek-v4-pro"),)},
}
CONTRACT = {"deepseek-flash": ("_deepseek-flash", "none"), "gpt-6-luna": ("", "full"), "gemma3:12b": ("_gemma3-12b", "full"),
            "deepseek-v4-pro": ("_deepseek-v4-pro", "none")}


def predictions(path, key=None):
    d = load(path, key)
    d = d.get("preds", d) if isinstance(d, dict) else d
    if "unchecked strict" in d or "unchecked" in d:  # b26 file layout: keep the answers before the checks
        d = d.get("unchecked", {reg: d.get(f"unchecked {reg}") for reg in REG})
    return {reg: d[reg] for reg in REG}


out = {"models": {}, "reference": {}}
for m in ("deepseek-flash", "gpt-6-luna", "gemma3:12b", "deepseek-v4-pro"):
    tg, cfg = CONTRACT[m]
    runs = [both(S.answers(s, S.contracts(s, load(V / f"specs_v21_transfer{tg}_r{r}.json"), cfg))) for r in (0, 1)]
    cand = {n: both(predictions(*src)) for n, src in DIRECT[m].items()}
    best = max(cand, key=lambda n: sum(cand[n][reg]["correct"] for reg in REG))
    out["models"][m] = {"arm": {"none": "no verifier", "full": "repair"}[cfg], "contract_runs": runs, "direct_candidates": cand, "best_direct": best}
for name, f in (("Scalar gate", "scalar"), ("Null contract", "null_contract")):
    out["reference"][name] = both(predictions(T / f"preds_transfer_{f}.json"))


def rng(vals, fmt):
    lo, hi = min(vals), max(vals)
    return fmt(lo) if lo == hi else f"{fmt(lo)}--{fmt(hi)}"


def cells(runs):
    f2 = lambda x: "--" if x is None else f"{x:.2f}"
    out_ = []
    for reg in REG:
        for k in ("acc", "false_safe", "false_cert") + (("av_precision", "av_recall") if reg == "practical" else ()):
            vals = [r[reg][k] for r in runs]
            out_.append("--" if None in vals else rng(vals, f2 if k in ("acc", "av_precision", "av_recall") else str))
    return " & ".join(out_)


tex = [r"\begin{tabular}{lcccccccc}", r"\toprule",
       r" & \multicolumn{3}{c}{Strict} & \multicolumn{5}{c}{Practical} \\",
       r"System & Acc & FS & FC & Acc & FS & FC & P & R \\", r"\midrule"]
tex += [f"{n} & {cells([v])} \\\\" for n, v in out["reference"].items()]
for m, d in out["models"].items():
    tex += [r"\midrule", rf"\multicolumn{{9}}{{l}}{{\textit{{{m}}} ({d['arm']}; best prompt: {d['best_direct']})}} \\",
            f"Contracts & {cells(d['contract_runs'])} \\\\",
            f"Best direct & {cells([d['direct_candidates'][d['best_direct']]])} \\\\"]
tex += [r"\bottomrule", r"\end{tabular}"]
out["latex"] = "\n".join(tex)

# cross-checks against the full table and the stored v4-pro result
M = out["models"]
assert [r["practical"]["correct"] for r in M["deepseek-flash"]["contract_runs"]] in ([72, 82], [82, 72])
assert M["deepseek-flash"]["best_direct"] == "docs first"
assert [M["deepseek-flash"]["direct_candidates"]["docs first"][reg]["correct"] for reg in REG] == [80, 86]
w7 = load(V / "results_w7_transfer_v21_deepseek-v4-pro.json")["runs"]["transfer/r0"]["score"]
assert all(abs(M["deepseek-v4-pro"]["contract_runs"][0][reg]["correct"] / 95 - w7[f"{reg}:none"]["acc"]) < 1e-3 for reg in REG)

for m, d in M.items():
    for n, v in d["direct_candidates"].items():
        print(m, "|", n, "|", {reg: (v[reg]["correct"], v[reg]["false_safe"]) for reg in REG})
    print(m, "best:", d["best_direct"], "| contracts correct", [[r[reg]["correct"] for reg in REG] for r in d["contract_runs"]])
print(out["latex"])
write_result(V / "results_r8_permodel_table.json", {"note": "zero calls, DEVELOPMENT; transfer, 95 items", **out},
             stamp("R8-permodel-table", "transfer", ["benchmarks/transfer/cases.jsonl"], model="mixed", prompt_id="COMPILER_V2_1"))
