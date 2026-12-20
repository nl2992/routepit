"""D3: cost of the frozen v2 compiler vs per-question direct QA, from logged data only (zero model calls).
Compile cost: experiments/v2/cost_V2.jsonl (live calls of the frozen v2.1 stage: wall time, prompt and reply chars).
QA cost: the cached gpt-6-luna direct-QA calls (prompt and reply chars; the cache stores no latency).
Characters are the token proxy (Codex CLI reports no token counts here); the deterministic verifier and resolver cost
is measured locally. Break-even questions per route and document version: N* = C_c / (C_q - C_r)."""
import glob
import json
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b7_eval as E  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

cost = [json.loads(l) for l in (ROOT / "experiments/v2/cost_V2.jsonl").read_text(encoding="utf-8").splitlines()]
comp = defaultdict(list)
for c in cost:
    comp[(c["split"], c["unit"])].append(c)

out = {"note": "characters as token proxy; QA latency not logged by the cache", "splits": {}}
for name in ("pilot", "transfer"):
    s = v2_splits.get(name)
    descs = {u["unit_id"] for u in s.units()}
    q2u = {i["question"]: s.item_unit(i) for i in s.items if s.item_unit(i)}
    qa = defaultdict(list)
    for f in glob.glob(str(ROOT / "experiments/llm_cache/*.json")):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        p = d["prompt"]
        if d.get("model") != "gpt-6-luna" or not p.startswith("Question: "):
            continue
        u = q2u.get(p[len("Question: "):].split("\n", 1)[0].strip())
        if u:
            qa[u].append(len(p) + len(d["response"]))
    rows = {}
    for u in descs:
        cc = comp[(name, u)]
        if not cc or not qa[u]:
            continue
        Cc = mean(x["prompt_chars"] + x["reply_chars"] for x in cc)
        Cq = mean(qa[u])
        rows[u] = {"compile_chars": round(Cc), "compile_wall_s": round(mean(x["wall_s"] for x in cc), 1), "qa_chars_per_question": round(Cq),
                   "qa_calls_logged": len(qa[u]), "break_even_questions": round(Cc / Cq, 2)}
    # deterministic part: verifier + resolver time per question
    specs = json.loads((ROOT / f"experiments/v2/specs_v21_{name}_r0.json").read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    C, _, _ = E.contracts(s, specs)
    for i in s.items:
        q = i["query"]
        resolve(C[i["id"]]["repair"], q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]))
    det_ms = (time.perf_counter() - t0) / len(s.items) * 1000
    qs_per_unit = defaultdict(int)
    for i in s.items:
        if s.item_unit(i):
            qs_per_unit[s.item_unit(i)] += 1
    tot_c = sum(r["compile_chars"] for r in rows.values())
    tot_q = sum(r["qa_chars_per_question"] * qs_per_unit[u] for u, r in rows.items())
    out["splits"][name] = {"routes": rows, "deterministic_ms_per_question (convert+verify x2 arms+resolve)": round(det_ms, 2),
                           "questions_per_route": dict(qs_per_unit), "total_compile_chars": tot_c, "total_qa_chars_for_benchmark": tot_q,
                           "compile_over_qa_ratio": round(tot_c / tot_q, 3) if tot_q else None,
                           "median_break_even": median(r["break_even_questions"] for r in rows.values()) if rows else None}
    print(name, json.dumps(out["splits"][name], indent=1))
write_result(ROOT / "experiments/v2/results_d3_cost.json", out, stamp("D3", "transfer", ["experiments/v2/cost_V2.jsonl", "benchmarks/transfer/cases.jsonl", "benchmarks/pilot/cases.jsonl"], model="gpt-6-luna", prompt_id="COMPILER_V2_1"))
