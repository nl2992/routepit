"""ROADMAP_V3 T3b / 28b-ii: dense cutoff grid, compiled contracts vs repeated direct QA (D-065; DEVELOPMENT).

The 14 transfer base questions are asked at 9 decision times around their cutoff (-48h, -24h, -6h, -1h, 0, +1h, +6h,
+24h, +48h). deepseek-flash direct QA (the frozen T3 QA_DOCS prompt; only the time in the question and query changes)
answers each point once; the 0h point is asked twice more with a run marker to measure repeat consistency. The
deepseek-flash v2.1 contracts (two runs, no verifier and repair; zero calls) are resolved at the same points.
Measures (no gold needed): non-monotone sequences along UNAVAILABLE < UNRESOLVED < AVAILABLE for questions whose
contracts meet Proposition 3's condition, answer changes along the grid, agreement of the three 0h answers, and
wall time per answer. Accuracy at the original cutoff only is reported separately in the paper."""
import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.llm.ollama_chat import make_client  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

OFFSETS = [-48, -24, -6, -1, 0, 1, 6, 24, 48]
REPEATS = 2  # extra asks at 0h
ORD = {"UNAVAILABLE": 0, "UNRESOLVED": 1, "AVAILABLE": 2}
QRE = re.compile(r" at (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (\S+)\?$")


def shifted(i, h):
    t = datetime.fromisoformat(i["query"]["cutoff"]) + timedelta(hours=h)
    m = QRE.search(i["question"]); assert m, i["id"]
    q = dict(i["query"], cutoff=t.isoformat())
    return QRE.sub(f" at {t.strftime('%Y-%m-%d %H:%M')} {m.group(2)}?", i["question"]), q, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    base = [i for i in s.items if i["variant_dim"] is None]
    asm = json.loads((ROOT / "benchmarks/transfer/assumptions.json").read_text(encoding="utf-8"))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))
    jobs = []
    for i in base:
        for h in OFFSETS:
            for rep in range(1 + (REPEATS if h == 0 else 0)):
                qt, q, _ = shifted(i, h)
                p = prompts.QA_DOCS.format(question=qt, record=json.dumps(i["record"]), query=json.dumps(q), assumption_block=ablock,
                                           docs=units[i["query"]["route"]]["prompt_kw"]["docs"]) + (f"\n(run {rep})\n" if rep else "")
                jobs.append((f"{i['id']}|{h}|{rep}", p))
    print(f"{len(jobs)} direct calls planned (cap {a.max_calls}; the 14 0h/rep0 prompts may be cache hits only if identical to T3)")
    print(jobs[0][1][:400])
    if a.dry_run:
        return
    raw_f = ROOT / "experiments/v2/raw_t3b_grid_deepseek-flash.json"
    raw = json.loads(raw_f.read_text(encoding="utf-8")) if raw_f.exists() else {}
    todo = [j for j in jobs if j[0] not in raw]
    if todo:
        cx = make_client(a.max_calls, "deepseek:deepseek-flash")

        def one(j):
            t0 = time.time()
            try:
                r = parse_json(cx.ask(j[1]))
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:
                r = {"error": f"{type(e).__name__}: {e}"[:200]}
            r["_wall_s"] = round(time.time() - t0, 2)
            return j[0], r
        try:
            with ThreadPoolExecutor(4) as ex:
                for k, v in ex.map(one, todo):
                    raw[k] = v
        except (BudgetExceeded, UsageLimit) as e:
            print("STOPPED:", e, "- do not analyse partial results"); return
        finally:
            raw_f.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8"); print(cx.summary())
    assert len(raw) == len(jobs)
    res = {}
    # compiled contracts on the same grid
    cond = {}
    for r in (0, 1):
        specs = json.loads((ROOT / f"experiments/v2/specs_v21_transfer_deepseek-flash_r{r}.json").read_text(encoding="utf-8"))
        for cfg in ("none", "full"):
            C = S.contracts(s, specs, cfg)
            st = {"sequences": 0, "non_monotone": 0, "changes": 0, "ms_per_answer": None}
            t0, n = time.perf_counter(), 0
            for i in base:
                c, q = C[i["id"]], i["query"]
                ok = not any((p.effect == "prohibit" and p.active_from is not None) or (p.effect == "permit" and p.active_until is not None) for p in c.policies)
                cond[(i["id"], r, cfg)] = ok
                for reg in s.regimes:
                    seq = [ORD[resolve(c, q["route"], q["recipient"], q["purpose"], shifted(i, h)[2], s.assumption(i, reg)).final] for h in OFFSETS]
                    n += len(seq)
                    st["sequences"] += 1; st["changes"] += sum(x != y for x, y in zip(seq, seq[1:]))
                    st["non_monotone"] += any(y < x for x, y in zip(seq, seq[1:]))
            st["ms_per_answer"] = round((time.perf_counter() - t0) * 1000 / n, 3)
            res[f"compiler r{r} {cfg}"] = st
    # direct QA
    for reg in s.regimes:
        st = {"sequences": 0, "non_monotone": 0, "changes": 0, "invalid": 0, "repeat_disagree": 0, "repeat_sets": 0}
        for i in base:
            seq = [raw[f"{i['id']}|{h}|0"].get(reg) for h in OFFSETS]
            st["invalid"] += sum(x not in ORD for x in seq)
            v = [ORD.get(x, 1) for x in seq]
            st["sequences"] += 1; st["changes"] += sum(x != y for x, y in zip(seq, seq[1:]))
            st["non_monotone"] += any(y < x for x, y in zip(v, v[1:]))
            reps = {raw[f"{i['id']}|0|{k}"].get(reg) for k in range(1 + REPEATS)}
            st["repeat_sets"] += 1; st["repeat_disagree"] += len(reps) > 1
        res[f"direct {reg}"] = st
    walls = [v["_wall_s"] for v in raw.values() if v.get("_wall_s")]
    res["direct_wall_s"] = {"mean": round(sum(walls) / len(walls), 2), "median": sorted(walls)[len(walls) // 2], "n": len(walls)}
    res["questions_meeting_condition_all_contract_sets"] = sum(all(cond[(i["id"], r, c)] for r in (0, 1) for c in ("none", "full")) for i in base)
    (ROOT / "experiments/v2/results_t3b_dense_grid.json").write_text(json.dumps({"note": "DEVELOPMENT; D-065", "offsets_h": OFFSETS, "results": res}, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
