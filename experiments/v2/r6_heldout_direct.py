"""ARIS Opus R6 W1 (declared D-138): direct answers with documentation (frozen QA_DOCS, as in run_heldout.py --systems qa)
on the 86-item held-out split with a local Ollama model, so the held-out contracts of the same model have a same-model
direct baseline. DEVELOPMENT. Writes experiments/v2/results_r6_heldout_direct_<tag>.json; never touches the luna files.
Usage: r6_heldout_direct.py --model ollama:gemma3:12b --max-calls 88 [--dry-run]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/heldout"))
_argv, sys.argv = sys.argv, [sys.argv[0]]
import run_heldout as RH  # noqa: E402
sys.argv = _argv
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.llm.ollama_chat import make_client, tag  # noqa: E402

VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    items = [json.loads(l) for l in (ROOT / "benchmarks/heldout/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    asm = json.loads((ROOT / "benchmarks/heldout/assumptions.json").read_text(encoding="utf-8"))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))

    def prompt(i):
        docs = "\n\n".join(f"=== {d} ===\n{RH.doc_text(d)}" for d in RH.ROUTES[i["query"]["route"]][1])
        return prompts.QA_DOCS.format(question=i["question"], record=json.dumps(dict(i["record"])), query=json.dumps(i["query"]), assumption_block=ablock, docs=docs)
    todo = [(i, prompt(i)) for i in items]
    print(f"{len(todo)} calls planned (cap {a.max_calls}); longest prompt chars {max(len(p) for _, p in todo)}", flush=True)
    if a.dry_run:
        return
    cx = make_client(a.max_calls, a.model)
    raw = {}
    for n, (i, p) in enumerate(todo, 1):
        try:
            raw[i["id"]] = parse_json(cx.ask(p))
        except (BudgetExceeded, UsageLimit):
            print("CAP OR USAGE LIMIT HIT: partial run, not analysed", flush=True)
            raise
        except Exception as e:  # recorded, not retried
            if "HTTP 402" in str(e):
                sys.exit("STOP: HTTP 402 (balance); stage incomplete, not analysed")
            raw[i["id"]] = {"error": f"{type(e).__name__}: {e}"[:300]}
        if n % 10 == 0:
            print(f"{n}/{len(todo)}", flush=True)
    preds = {reg: {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
    lab = {i["id"]: i["labels"] for i in items}
    score = {reg: {"correct": sum(p[k] == lab[k][reg] for k in p), "false_safe": sum(p[k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in p),
                   "invalid": sum(v == "INVALID" for v in p.values())} for reg, p in preds.items()}
    out = {"note": f"D-138 script (D-161 for deepseek); DEVELOPMENT; held-out direct QA_DOCS {a.model}", "budget": cx.summary(), "score_of_86": score, "raw": raw, "preds": preds}
    (ROOT / f"experiments/v2/results_r6_heldout_direct{tag(a.model)}.json").write_text(json.dumps(out, indent=0, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("note", "budget", "score_of_86")}), flush=True)


if __name__ == "__main__":
    main()
