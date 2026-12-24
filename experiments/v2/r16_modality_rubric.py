"""D-165 (R15 W2): K-M1 documentation-first direct prompt on the modality split, plus the frozen v2.1 compiler's STEP 1
modality rubric verbatim. DEVELOPMENT. Usage: r16_modality_rubric.py --max-calls 130 [--dry-run]"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import p13b_docs_first_qa as P  # noqa: E402  (main() is guarded)
from routepit.v2.prompts_v2 import COMPILER_V2_1  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

a0 = COMPILER_V2_1.index('First choose "modality"')
a1 = COMPILER_V2_1.index("STEP 2.")
RUBRIC = COMPILER_V2_1[a0:a1].strip().replace("{{", "{").replace("}}", "}")
OLD = 'Reply with only this JSON: {"strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}'
NEW = ("Before answering, classify when this recipient first HOLDS the record through this route.\n" + RUBRIC + "\n\n"
       'Reply with only this JSON: {"modality": "<one of the modalities above>", "strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "reason": "<= 25 words"}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    items, todo = P.build_split("modality")
    todo = [(i, p.replace(OLD, NEW)) for i, p in todo]
    assert all(NEW in p for _, p in todo), "reply line not found"
    out = ROOT / "experiments/v2/results_r16_modality_rubric.json"
    if not a.dry_run and out.exists():
        sys.exit(f"refusing to overwrite {out}")
    print(f"{len(todo)} calls planned (cap {a.max_calls})")
    if a.dry_run:
        print(todo[0][1])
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
        (ROOT / "experiments/v2/log_r16_modality_rubric.txt").write_text(f"CAP/USAGE STOP: {e}; {len(raw)} answers; not analysed\n", encoding="utf-8")
        raise
    V = P.VALID
    preds = {reg: {k: (v.get(reg) if v.get(reg) in V else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
    lab = {i["id"]: i["labels"]["doc"] for i in items}
    var = {i["id"]: i["variant"] for i in items}
    score = {reg: {"correct": sum(p[k] == lab[k] for k in p), "false_safe": sum(p[k] == "AVAILABLE" and lab[k] != "AVAILABLE" for k in p),
                   "invalid": sum(v == "INVALID" for v in p.values())} for reg, p in preds.items()}
    by_var = {reg: {vv: {"n": sum(var[k] == vv for k in p), "correct": sum(var[k] == vv and p[k] == lab[k] for k in p),
                         "false_safe": sum(var[k] == vv and p[k] == "AVAILABLE" and lab[k] != "AVAILABLE" for k in p)}
                    for vv in sorted(set(var.values()))} for reg, p in preds.items()}
    gold_mod = {i["id"]: i["factorised"]["modality"] for i in items}
    mod_agree = sum(str(raw[k].get("modality")) == gold_mod[k] for k in raw)
    res = {"note": "D-165; DEVELOPMENT; K-M1 prompt + v2.1 modality rubric", "budget": cx.summary(), "score_of_126": score,
           "by_variant": by_var, "modality_label_agreement": mod_agree,
           "modality_pred_by_variant": {vv: dict(Counter(str(raw[k].get("modality")) for k in raw if var[k] == vv)) for vv in sorted(set(var.values()))},
           "raw": raw, "preds": preds}
    write_result(out, res, stamp("D-165", "modality", ["benchmarks/modality/cases.jsonl"], model="deepseek-flash",
                                 prompt_id="QA_DOCS docs-first + COMPILER_V2_1 STEP 1", calls=cx.live))
    print(json.dumps({k: v for k, v in res.items() if k not in ("raw", "preds")}, indent=1))


if __name__ == "__main__":
    main()
