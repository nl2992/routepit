"""B7 runner: v2 compiler (prompts_v2.COMPILER_V2) over the development splits. One call per compile unit per repeat;
hard cap; parse failures recorded, never retried; a lock file stops a second launch; per-call cost log for D3
(wall time, prompt and reply length; cache hits excluded). Outputs experiments/v2/specs_v2_<split><tag>_r<k>.json and
experiments/v2/cost_<stage><tag>.jsonl."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import v2_splits  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.llm.ollama_chat import make_client, tag  # noqa: E402
from routepit.v2 import prompts_v2  # noqa: E402

OUT = ROOT / "experiments/v2"


def neutralise(prompt: str, docs: list[str]) -> str:
    """Replace document headers that name the document (and may encode its variant) with neutral ones."""
    for k, d in enumerate(docs, 1):
        assert f"=== {d} ===" in prompt, d
        prompt = prompt.replace(f"=== {d} ===", f"=== document {k} ===")
    return prompt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--splits", nargs="+", default=["pilot", "transfer", "perturb", "perturb2", "modality"])
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--model", default=None)
    ap.add_argument("--prompt", default="COMPILER_V2", choices=["COMPILER_V2", "COMPILER_V2_1"])
    ap.add_argument("--dry-run", action="store_true", help="build prompts and count units; no calls")
    ap.add_argument("--neutral-doc-ids", action="store_true",
                    help="ROADMAP_V3 06b: show documents as '=== document k ===' instead of their ids; outputs get suffix _neutral")
    a = ap.parse_args()
    COMPILER_V2 = getattr(prompts_v2, a.prompt)
    pfx = "specs_v2" if a.prompt == "COMPILER_V2" else "specs_v21"
    splits = [v2_splits.get(s) for s in a.splits]
    n_units = sum(len(s.units()) for s in splits) * a.repeats
    print(f"{n_units} compile calls planned (cap {a.max_calls})")
    if a.dry_run:
        for s in splits:
            u = s.units()
            print(s.name, len(u), "units; longest prompt chars", max(len(COMPILER_V2.format(**x["prompt_kw"])) for x in u))
        return
    lock = OUT / f"RUNNING_{a.stage}.lock"
    if lock.exists():
        sys.exit(f"{lock} exists: stage already running or crashed; inspect before relaunching")
    lock.write_text(str(os.getpid()))
    cx = make_client(a.max_calls, a.model)
    t = tag(a.model)
    cost = (OUT / f"cost_{a.stage}{t}.jsonl").open("a", encoding="utf-8")
    try:
        for r in range(a.repeats):
            for s in splits:
                specs = {}
                for u in s.units():
                    p = COMPILER_V2.format(**u["prompt_kw"]) + (f"\n(run {r})\n" if r else "")
                    if a.neutral_doc_ids:
                        p = neutralise(p, u["docs"])
                    live0, t0 = cx.live, time.time()
                    raw = ""
                    try:
                        raw = cx.ask(p)
                        spec = parse_json(raw)
                    except (BudgetExceeded, UsageLimit):
                        raise
                    except Exception as e:  # recorded, not retried
                        spec = {"parse_error": f"{type(e).__name__}: {e}"[:300], "raw": raw[:800]}
                    if cx.live > live0:
                        cost.write(json.dumps({"stage": a.stage, "split": s.name, "unit": u["unit_id"], "repeat": r, "wall_s": round(time.time() - t0, 2),
                                               "prompt_chars": len(p), "reply_chars": len(raw)}) + "\n"); cost.flush()
                    specs[u["unit_id"]] = spec
                (OUT / f"{pfx}_{s.name}{t}{'_neutral' if a.neutral_doc_ids else ''}_r{r}.json").write_text(json.dumps(specs, indent=1, ensure_ascii=False), encoding="utf-8")
                print(f"r{r} {s.name}: {len(specs)} units, parse errors {sum('parse_error' in x for x in specs.values())}", flush=True)
    except (BudgetExceeded, UsageLimit) as e:
        print("STOPPED:", e, "- do not analyse partial results", flush=True)
    finally:
        cost.close()
        print(cx.summary(), flush=True)
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
