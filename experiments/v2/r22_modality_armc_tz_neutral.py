"""K-M7 (D-183): r18 (Arm C prompt + time zone, modality) rerun with document headers neutralised by run_v2_compiler.neutralise (R20 W8 caveat). DEVELOPMENT."""
"""D-173 (R17 W8): Arm C prompt (D-169) + provider time zone on the modality split. DEVELOPMENT.
Usage: r18_modality_armc_tz.py --max-calls 130 [--dry-run]"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import p13b_docs_first_qa as P  # noqa: E402
import r16_modality_rubric as R  # noqa: E402
import r17_rules_conventions as C  # noqa: E402
import v2_splits  # noqa: E402
from run_v2_compiler import neutralise  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    M = v2_splits.get("modality")
    items, todo = P.build_split("modality")
    todo = [(i, p.replace(R.OLD, f"Time zone for clock times in the documentation: {M.T[i['template']]['tz']}\n\n" + C.NEW)) for i, p in todo]
    todo = [(i, neutralise(p, [i["doc_id"]])) for i, p in todo]
    assert all(C.NEW in p for _, p in todo)
    out = ROOT / "experiments/v2/results_r22_modality_armc_tz_neutral.json"
    if not a.dry_run and out.exists():
        sys.exit(f"refusing to overwrite {out}")
    print(f"{len(todo)} calls planned (cap {a.max_calls}); zones: {Counter(M.T[i['template']]['tz'] for i, _ in todo)}")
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
            except Exception as e:
                if "HTTP 402" in str(e):
                    sys.exit("STOP: HTTP 402 (balance); stage incomplete, not analysed")
                raw[i["id"]] = {"error": f"{type(e).__name__}: {e}"[:300]}
    except (BudgetExceeded, UsageLimit) as e:
        (ROOT / "experiments/v2/log_r22_modality_armc_tz_neutral.txt").write_text(f"CAP/USAGE STOP: {e}; {len(raw)} answers; not analysed\n", encoding="utf-8")
        raise
    preds = {reg: {k: (v.get(reg) if v.get(reg) in P.VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
    lab = {i["id"]: i["labels"]["doc"] for i in items}
    var = {i["id"]: i["variant"] for i in items}
    score = {reg: {"correct": sum(p[k] == lab[k] for k in p), "false_safe": sum(p[k] == "AVAILABLE" and lab[k] != "AVAILABLE" for k in p),
                   "invalid": sum(v == "INVALID" for v in p.values())} for reg, p in preds.items()}
    wrong = {k: {"variant": var[k], "gold": lab[k], "strict": preds["strict"][k], "practical": preds["practical"][k], "reason": raw[k].get("reason")}
             for k in raw if preds["strict"][k] != lab[k] or preds["practical"][k] != lab[k]}
    res = {"note": "D-183; DEVELOPMENT; Arm C prompt + time zone on modality, neutral document headers", "budget": cx.summary(), "score_of_126": score, "wrong": wrong,
           "raw": raw, "preds": preds}
    write_result(out, res, stamp("D-183", "modality", ["benchmarks/modality/cases.jsonl"], model="deepseek-flash",
                                 prompt_id="Arm C (v2-arm-c) + tz, neutral headers", calls=cx.live))
    print(json.dumps({k: v for k, v in res.items() if k not in ("raw", "preds")}, indent=1))


if __name__ == "__main__":
    main()
