"""ROADMAP_V4 P1.3b-ii (declared D-083): cache-friendly direct QA on transfer. The frozen T3 QA_DOCS prompt with the
documentation block moved to the front; every other part's text is unchanged (including its wording "below").
Questions ordered by route, 1 worker, hard cap. Usage per call is read back from the reply cache. DEVELOPMENT.
Usage: p13b_docs_first_qa.py --max-calls 97 [--split transfer|heldout|modality] [--dry-run]
--split (added D-161): heldout and modality write results_p13b_docs_first_qa_<split>.json; transfer is unchanged."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in ("experiments/transfer", "experiments/v2"):
    sys.path.insert(0, str(ROOT / d))
_argv, sys.argv = sys.argv, [sys.argv[0]]
import run_transfer as RT  # noqa: E402
sys.argv = _argv
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

TAIL = "\n\nDocumentation:\n{docs}\n"
assert prompts.QA_DOCS.endswith(TAIL)
DOCS_FIRST = "Documentation:\n{docs}\n\n" + prompts.QA_DOCS[: -len(TAIL)] + "\n"
VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}


def build(items):
    asm = json.loads((ROOT / "benchmarks/transfer/assumptions.json").read_text(encoding="utf-8"))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))
    out = []
    for i in sorted(items, key=lambda i: (i["query"]["route"], i["id"])):
        docs = "\n\n".join(f"=== {d} ===\n{RT.doc_text(d)}" for d in RT.ROUTES[i["query"]["route"]][1])
        out.append((i, DOCS_FIRST.format(question=i["question"], record=json.dumps(dict(i["record"])), query=json.dumps(i["query"]),
                                         assumption_block=ablock, docs=docs)))
    return out


def build_split(split):
    """D-161: same DOCS_FIRST template on the held-out and modality splits."""
    items = [json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    if split == "heldout":
        import v2_splits
        RH = v2_splits.get("heldout").RH
        asm = json.loads((ROOT / "benchmarks/heldout/assumptions.json").read_text(encoding="utf-8"))
        lines = "\n".join(f"  {k}: {v}" for k, v in asm.items())
        docs_of = lambda i: "\n\n".join(f"=== {d} ===\n{RH.doc_text(d)}" for d in RH.ROUTES[i["query"]["route"]][1])
    else:
        lines = "  (none for this question set)"
        docs_of = lambda i: f"=== {i['doc_id']} ===\n" + (ROOT / f"benchmarks/modality/docs/{i['doc_id']}.txt").read_text(encoding="utf-8").strip()
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions=lines)
    return items, [(i, DOCS_FIRST.format(question=i["question"], record=json.dumps(dict(i["record"])), query=json.dumps(i["query"]),
                                         assumption_block=ablock, docs=docs_of(i)))
                   for i in sorted(items, key=lambda i: (i["query"]["route"], i["id"]))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--split", choices=["transfer", "heldout", "modality"], default="transfer")
    a = ap.parse_args()
    if a.split == "transfer":
        items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
        todo = build(items)
    else:
        items, todo = build_split(a.split)
    sfx = "" if a.split == "transfer" else f"_{a.split}"
    out_path = ROOT / f"experiments/v2/results_p13b_docs_first_qa{sfx}.json"
    if not a.dry_run and out_path.exists():
        sys.exit(f"refusing to overwrite {out_path}")
    print(f"{len(todo)} calls planned (cap {a.max_calls}); first prompt starts: {todo[0][1][:60]!r}")
    if a.dry_run:
        return
    from routepit.llm.deepseek_chat import DeepSeek
    cx = DeepSeek(max_calls=a.max_calls, model="deepseek-flash")
    raw = {}
    try:
        for i, p in todo:
            try:
                raw[i["id"]] = parse_json(cx.ask(p))
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:  # recorded, not retried
                if "HTTP 402" in str(e):
                    sys.exit("STOP: HTTP 402 (balance); stage incomplete, not analysed")
                raw[i["id"]] = {"error": f"{type(e).__name__}: {e}"[:300]}
            if len(raw) % 10 == 0:
                print(f"{len(raw)}/{len(todo)} live={cx.live}", flush=True)
    except (BudgetExceeded, UsageLimit) as e:
        (ROOT / f"experiments/v2/log_p13b_docs_first{sfx}.txt").write_text(f"CAP/USAGE STOP: {e}; {len(raw)} answers; not analysed\n", encoding="utf-8")
        raise
    preds = {reg: {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
    usage = {}
    want = {p: i["id"] for i, p in todo}
    for f in (ROOT / "experiments/llm_cache").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("prompt") in want and d.get("model", "").startswith("deepseek"):
            usage[want[d["prompt"]]] = d.get("usage") or {}
    lab = {i["id"]: i["labels"] if "strict" in i["labels"] else dict.fromkeys(("strict", "practical"), i["labels"]["doc"]) for i in items}
    score = {reg: {"correct": sum(p[k] == lab[k][reg] for k in p), "false_safe": sum(p[k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in p),
                   "invalid": sum(v == "INVALID" for v in p.values())} for reg, p in preds.items()}
    n = max(1, len(usage))
    tok = {k: round(sum(u.get(k, 0) for u in usage.values()) / n) for k in ("prompt_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "completion_tokens")}
    res = {"note": "D-083; DEVELOPMENT; docs-first QA_DOCS", "budget": cx.summary(), ("score_of_95" if a.split == "transfer" else f"score_of_{len(items)}"): score, "tokens_per_question": tok,
           "usage_found": len(usage), "raw": raw, "preds": preds}
    if a.split != "transfer":
        res["note"] = f"D-161; DEVELOPMENT; docs-first QA_DOCS on {a.split}"
    write_result(out_path, res,
                 stamp("V4-P1.3b-ii" if a.split == "transfer" else "D-161", a.split, [f"benchmarks/{a.split}/cases.jsonl"], model="deepseek-flash", prompt_id="QA_DOCS docs-first", calls=cx.live))
    print(json.dumps({k: v for k, v in res.items() if k not in ("raw", "preds")}, indent=1))


if __name__ == "__main__":
    main()
