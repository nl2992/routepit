"""ARIS Opus R3 (declared D-129): three capped deepseek-flash direct-answer runs on the transfer split. DEVELOPMENT.
  plain_r1      frozen QA_DOCS with a run marker (second plain run)
  docsfirst_r1  the documentation-first prompt of p13b with a trailing run marker (second documentation-first run)
  plain_conv    QA_DOCS with the three modelling conventions (verbatim from QA_DECOMPOSED_V2) after the assumptions
  docsfirst_r2  (D-161) as docsfirst_r1 with marker (run 2)
Usage: r3_direct_runs.py --variant plain_r1 --max-calls 97 [--dry-run]"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in ("experiments/transfer", "experiments/v2"):
    sys.path.insert(0, str(ROOT / d))
_argv, sys.argv = sys.argv, [sys.argv[0]]
import run_transfer as RT  # noqa: E402
import p13b_docs_first_qa as DF  # noqa: E402
sys.argv = _argv
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402

CONV = prompts.QA_DECOMPOSED_V2[prompts.QA_DECOMPOSED_V2.index("Modelling conventions"):]
CONV = CONV[: CONV.index("\n\n")]
VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}


def prompt(variant, i, ablock):
    docs = "\n\n".join(f"=== {d} ===\n{RT.doc_text(d)}" for d in RT.ROUTES[i["query"]["route"]][1])
    kw = dict(question=i["question"], record=json.dumps(dict(i["record"])), query=json.dumps(i["query"]), assumption_block=ablock, docs=docs)
    if variant == "plain_r1":
        return prompts.QA_DOCS.format(**kw) + "\n(run 1)\n"
    if variant == "docsfirst_r1":
        return DF.DOCS_FIRST.format(**kw) + "(run 1)\n"
    if variant == "docsfirst_r2":
        return DF.DOCS_FIRST.format(**kw) + "(run 2)\n"
    if variant == "plain_conv":
        return prompts.QA_DOCS.format(**{**kw, "assumption_block": ablock + "\n\n" + CONV})
    raise ValueError(variant)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["plain_r1", "docsfirst_r1", "docsfirst_r2", "plain_conv"], required=True)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    asm = json.loads((ROOT / "benchmarks/transfer/assumptions.json").read_text(encoding="utf-8"))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))
    todo = [(i, prompt(a.variant, i, ablock)) for i in items]
    assert "Modelling conventions" in CONV and len(CONV.splitlines()) == 4
    print(f"{a.variant}: {len(todo)} calls planned (cap {a.max_calls})")
    if a.dry_run:
        print(todo[0][1][-700:])
        return
    from routepit.llm.deepseek_chat import DeepSeek
    out_path = ROOT / f"experiments/v2/results_r3_{a.variant}.json"
    if out_path.exists():
        sys.exit(f"refusing to overwrite {out_path}")
    cx = DeepSeek(max_calls=a.max_calls, model="deepseek-flash")

    def one(ip):
        i, p = ip
        try:
            return i["id"], parse_json(cx.ask(p))
        except (BudgetExceeded, UsageLimit):
            raise
        except Exception as e:  # recorded, not retried
            if "HTTP 402" in str(e):
                raise UsageLimit("HTTP 402 (balance); stage incomplete, not analysed")
            return i["id"], {"error": f"{type(e).__name__}: {e}"[:300]}
    with ThreadPoolExecutor(4) as ex:
        raw = dict(ex.map(one, todo))
    preds = {reg: {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
    lab = {i["id"]: i["labels"] for i in items}
    score = {reg: {"correct": sum(p[k] == lab[k][reg] for k in p), "false_safe": sum(p[k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in p),
                   "invalid": sum(v == "INVALID" for v in p.values())} for reg, p in preds.items()}
    out = {"note": f"D-129/D-161; DEVELOPMENT; {a.variant}", "budget": cx.summary(), "score_of_95": score, "raw": raw, "preds": preds}
    out_path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("raw", "preds")}))


if __name__ == "__main__":
    main()
