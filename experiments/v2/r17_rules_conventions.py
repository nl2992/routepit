"""D-169 (R16 W2): documentation-first direct prompt + v2.1 modality rules + the four conventions, on transfer and held-out.
DEVELOPMENT. Usage: r17_rules_conventions.py --split transfer|heldout --max-calls N [--dry-run]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import p13b_docs_first_qa as P  # noqa: E402
import r16_modality_rubric as R  # noqa: E402  (main guarded; gives RUBRIC, OLD)
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

CONV = ("Apply these four conventions: a route with no applicable policy is treated as permitted; each source has a designated anchor clock "
        "(EDGAR acceptance, scheduled release time, publication or vintage date) to which offsets and practical assumptions refer and which, "
        "where it is a publication clock, bounds public routes from below; a stated usual release time (\"normally at 9:30am\", \"releasing at 7:00am\") "
        "is taken as a lower bound, so nothing is available on that route before it, while it gives no upper bound; and a date with no time, "
        "stated for a route, is read as a guarantee for that day.")
NEW = ("Before answering, classify when this recipient first HOLDS the record through this route.\n" + R.RUBRIC + "\n\n" + CONV + "\n\n"
       'Reply with only this JSON: {"modality": "<one of the modalities above>", "strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["transfer", "heldout"], required=True)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.split == "transfer":
        items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
        todo = P.build(items)
    else:
        items, todo = P.build_split("heldout")
    todo = [(i, p.replace(R.OLD, NEW)) for i, p in todo]
    assert all(NEW in p for _, p in todo), "reply line not found"
    out = ROOT / f"experiments/v2/results_r17_rules_conventions_{a.split}.json"
    if not a.dry_run and out.exists():
        sys.exit(f"refusing to overwrite {out}")
    print(f"{len(todo)} calls planned (cap {a.max_calls})")
    if a.dry_run:
        print(todo[0][1][-2500:])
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
            except Exception as e:
                if "HTTP 402" in str(e):
                    sys.exit("STOP: HTTP 402 (balance); stage incomplete, not analysed")
                raw[i["id"]] = {"error": f"{type(e).__name__}: {e}"[:300]}
            if len(raw) % 20 == 0:
                print(f"{len(raw)}/{len(todo)} live={cx.live}", flush=True)
    except (BudgetExceeded, UsageLimit) as e:
        (ROOT / f"experiments/v2/log_r17_rules_conventions_{a.split}.txt").write_text(f"CAP/USAGE STOP: {e}; {len(raw)} answers; not analysed\n", encoding="utf-8")
        raise
    preds = {reg: {k: (v.get(reg) if v.get(reg) in P.VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
    res = {"note": f"D-169; DEVELOPMENT; docs-first + v2.1 modality rules + four conventions on {a.split}", "budget": cx.summary(), "raw": raw, "preds": preds}
    write_result(out, res, stamp("D-169", a.split, [f"benchmarks/{a.split}/cases.jsonl"], model="deepseek-flash",
                                 prompt_id="QA_DOCS docs-first + COMPILER_V2_1 STEP 1 + conventions", calls=cx.live))
    print(json.dumps(res["budget"]))


if __name__ == "__main__":
    main()
