"""ROADMAP_V3 24: query-specific extraction + deterministic resolution (D-061; post-freeze baseline, DEVELOPMENT).

One extraction call per transfer question instead of one per route: the frozen COMPILER_V2_1 prompt for the item's
route, followed by the question (record, route, recipient, purpose, cutoff) and an instruction to extract the contract
fields that matter for it, in the same JSON format, without answering it. The reply is compiled and resolved by the same
deterministic code as the per-route compiler (verifier arms none and repair). Labels are never shown."""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.llm.ollama_chat import make_client, tag  # noqa: E402
from routepit.v2 import prompts_v2, verify as VF  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

QUERY_FOCUS = """
---
THE QUESTION THIS CONTRACT IS FOR:
{question}
Record: {record}
Route: {route}; recipient: {recipient}; purpose: {purpose}; cutoff: {cutoff}

Extract the contract for this route with this question in mind: report the possession timing, the policies and the
validation step that bear on this record, recipient and purpose, quoting the documentation verbatim. Do not answer the
question and do not reason about the cutoff; the contract is resolved by code. Use exactly the JSON format above.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--score-only", action="store_true")
    a = ap.parse_args()
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    t = tag(a.model)
    out_f = ROOT / f"experiments/v2/specs_b24_query_transfer{t}.json"

    def prompt(i):
        q = i["query"]
        return prompts_v2.COMPILER_V2_1.format(**units[q["route"]]["prompt_kw"]) + QUERY_FOCUS.format(
            question=i["question"], record=json.dumps(i["record"], ensure_ascii=False), route=q["route"], recipient=q["recipient"], purpose=q["purpose"], cutoff=q["cutoff"])

    print(f"{len(s.items)} calls planned (cap {a.max_calls}); longest prompt {max(len(prompt(i)) for i in s.items)} chars")
    if a.dry_run:
        return
    if not a.score_only:
        specs = json.loads(out_f.read_text(encoding="utf-8")) if out_f.exists() else {}
        cx = make_client(a.max_calls, a.model)
        cost = (ROOT / f"experiments/v2/cost_b24{t}.jsonl").open("a", encoding="utf-8")
        try:
            for i in s.items:
                if i["id"] in specs:
                    continue
                t0, raw = time.time(), ""
                try:
                    raw = cx.ask(prompt(i)); spec = parse_json(raw)
                except (BudgetExceeded, UsageLimit):
                    raise
                except Exception as e:  # recorded, not retried; compiles to safe defaults
                    spec = {"parse_error": f"{type(e).__name__}: {e}"[:300], "raw": raw[:800]}
                specs[i["id"]] = spec
                cost.write(json.dumps({"item": i["id"], "wall_s": round(time.time() - t0, 2), "reply_chars": len(raw)}) + "\n"); cost.flush()
                out_f.write_text(json.dumps(specs, indent=1, ensure_ascii=False), encoding="utf-8")
        except (BudgetExceeded, UsageLimit) as e:
            print("STOPPED:", e, "- do not analyse partial results")
            return
        finally:
            cost.close(); print(cx.summary())
    specs = json.loads(out_f.read_text(encoding="utf-8"))
    assert len(specs) == len(s.items), "incomplete run: not analysed"
    res = {"n_parse_errors": sum("parse_error" in v for v in specs.values())}
    for cfg in ("none", "full"):
        C = {}
        for i in s.items:
            base, pub = s.base(i)
            sp = {} if "parse_error" in specs[i["id"]] else specs[i["id"]]
            tz, cal = s.ctx(i)
            docs = units[i["query"]["route"]]["docs"]
            c = compile_contract(sp, base, i["query"]["route"], s.store, docs, tz, cal, pub)
            if cfg != "none":
                with S.config(cfg):
                    c = VF.verify(c, "repair", s.store, docs).contract
            C[i["id"]] = c
        P = S.answers(s, C)
        pr = S.E.transfer_pairs(s, {f"{reg}:x": P[reg] for reg in s.regimes})
        res[cfg] = {reg: {"correct": sum(P[reg][i["id"]] == i["labels"][reg] for i in s.items),
                          "fs": sum(P[reg][i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE" for i in s.items),
                          "pairs": pr.get(f"{reg}:x")} for reg in s.regimes}
    (ROOT / f"experiments/v2/results_b24_query_transfer{t}.json").write_text(json.dumps({"note": "DEVELOPMENT; D-061", "results": res}, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
