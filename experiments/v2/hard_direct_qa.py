"""Direct-QA baselines on RoutePIT-Hard (ROADMAP_V4 P0.4f; C3 only). Same prompts as the development baselines
(routepit.llm.prompts QA_DOCS = plain direct QA, QA_DECOMPOSED_V3 = decomposed direct QA, the strongest development
variant per the D-072 protocol amendment); documents come from the Hard adapter (route x document set), the
assumption block lists the case's own practical assumption. One call per question per repeat; hard cap (D-072:
questions x repeats + 2%, max 1,250); errors scored INVALID, never retried. Refuses to make calls unless
benchmarks/routepit_hard/LOCK.json exists. --dry-run counts calls and prompt sizes with zero calls.
Usage: hard_direct_qa.py --system qa|qa_decomposed_v3 --model M --max-calls N [--repeats 1] [--workers 4] [--dry-run]"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import hard_split  # noqa: E402
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402

VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}
SYSTEMS = {"qa": "QA_DOCS", "qa_decomposed_v3": "QA_DECOMPOSED_V3"}
CAP_MAX = 1250


def build_prompt(h, i, system):
    docs = "\n\n".join(f"=== {d} ===\n{h.doc_text(d)}" for d in sorted(i["doc_ids"]))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions=f"  H: {i.get('practical_assumption') or 'none stated'}")
    rec = {k: v for k, v in i["record"].items()}
    return getattr(prompts, SYSTEMS[system]).format(question=i["question"], record=json.dumps(rec), query=json.dumps(i["query"]),
                                                    assumption_block=ablock, docs=docs)


def cap_for(n_items, repeats):
    return min(CAP_MAX, n_items * repeats + max(1, (2 * n_items * repeats + 99) // 100))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True, choices=sorted(SYSTEMS))
    ap.add_argument("--model", default=None)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    h = hard_split.Hard()
    n = len(h.items) * a.repeats
    allowed = cap_for(len(h.items), a.repeats)
    print(f"{n} calls planned; D-072 cap {allowed}; requested --max-calls {a.max_calls}")
    if a.max_calls > allowed:
        sys.exit("--max-calls above the D-072 cap")
    if a.dry_run:
        if h.items:
            print("longest prompt chars", max(len(build_prompt(h, i, a.system)) for i in h.items))
        return 0
    if not (ROOT / "benchmarks/routepit_hard/LOCK.json").exists():
        sys.exit("RoutePIT-Hard is not locked: no calls before C3")
    from routepit.llm.ollama_chat import make_client, tag
    cx = make_client(a.max_calls, a.model)
    out = {}
    for r in range(a.repeats):
        def one(i):
            p = build_prompt(h, i, a.system) + (f"\n(run {r})\n" if r else "")
            try:
                return i["id"], parse_json(cx.ask(p))
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:  # recorded, not retried
                return i["id"], {"error": f"{type(e).__name__}: {e}"[:300]}
        with ThreadPoolExecutor(a.workers) as ex:
            raw = dict(ex.map(one, h.items))
        out[f"r{r}"] = {"raw": raw, "preds": {reg: {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()}
                                              for reg in ("strict", "practical")}}
    (ROOT / f"experiments/v2/hard_{a.system}{tag(a.model)}.json").write_text(
        json.dumps({"budget": cx.summary(), "runs": out}, indent=0, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(cx.summary()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
