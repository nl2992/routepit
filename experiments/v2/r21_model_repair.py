"""ROADMAP_V3 21: bounded targeted model repair (post-freeze development arm; D-059).

For each compiled unit whose contract has verifier findings with action 'model_repair' (quote_not_found,
invalid_expression, inverted_window), ask the same model once per flagged field to re-extract only that field, giving
it the original compile prompt, its earlier value and the verifier's reason. One round: the repaired spec is
recompiled and passed through the deterministic 'repair' verifier like every other arm; a field that is still flagged
is set to none by that verifier, as before. Frozen arms are untouched: outputs are new files
specs_v21_<split>[tag]_mrepair_r<k>.json. Only the model's documentation reading is asked for; no labels are shown."""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.llm.ollama_chat import make_client, tag  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.v2 import prompts_v2, verify as VF  # noqa: E402

SPLITS = ("pilot", "transfer", "perturb", "perturb2", "modality")
REASON = {"quote_not_found": "a quoted evidence span does not occur verbatim in the documentation",
          "invalid_expression": "a time expression cannot be evaluated (field {detail})",
          "inverted_window": "the earliest time is later than the latest time"}
REPAIR = """{compile_prompt}

---
REPAIR REQUEST. Your earlier reply gave this value for the field "{field}":
{old}

A deterministic check rejected it: {reason}. Re-read the documentation and give a corrected value for "{field}" only,
in exactly the same format as in your earlier reply. Quote evidence verbatim, character for character. If the
documentation does not support a value, use the format's way of saying the field is not stated.
Reply with only this JSON: {{"{field}": <corrected value>}}
"""


def spec_key(path: str):
    if path.endswith(".possession") or ".possession." in path:
        return "possession", None
    m = re.match(r"policies\[(\d+)\]", path)
    if m:
        return "policies", int(m.group(1))
    if path.startswith("validation"):
        return "validation", None
    return None, None


def flagged(s, specs, units):
    C = S.contracts(s, specs, "none")
    out = {}
    for i in s.items:
        u = s.item_unit(i)
        if u is None:
            continue
        for f in VF.verify(C[i["id"]], "verify", s.store, units[u]["docs"]).findings:
            if f.action == "model_repair":
                k, idx = spec_key(f.path)
                if k == "policies":  # contract index -> spec index via policy_id v2_<k> (quote-less policies are dropped)
                    pid = C[i["id"]].policies[idx].policy_id
                    idx = int(pid.split("_")[1]) if pid.startswith("v2_") else None
                    k = k if idx is not None else None
                out.setdefault((u, k, idx), set()).add((f.cls, f.detail))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    t = tag(a.model)
    plan = {}
    for sp in SPLITS:
        s = v2_splits.get(sp)
        units = {u["unit_id"]: u for u in s.units()}
        for r in (0, 1):
            f = ROOT / f"experiments/v2/specs_v21_{sp}{t}_r{r}.json"
            specs = json.loads(f.read_text(encoding="utf-8"))
            plan[(sp, r)] = (s, units, specs, flagged(s, specs, units))
    n = sum(len(v[3]) for v in plan.values())
    unmapped = [(k, x) for k, v in plan.items() for x in v[3] if x[1] is None or (x[1] == "policies" and x[2] >= len(v[2].get(x[0], {}).get("policies") or []))]
    print(f"{n} flagged fields -> {n} repair calls planned (cap {a.max_calls}); unmapped {len(unmapped)}")
    for (sp, r), v in plan.items():
        for (u, k, idx), why in v[3].items():
            print(" ", sp, f"r{r}", u, k, idx, sorted(why))
    if a.dry_run or n == 0:
        return
    cx = make_client(a.max_calls, a.model)
    log = []
    try:
        for (sp, r), (s, units, specs, fl) in plan.items():
            new = json.loads(json.dumps(specs))
            for (u, k, idx), why in fl.items():
                if k is None:
                    log.append({"split": sp, "r": r, "unit": u, "field": None, "status": "unmapped"}); continue
                sp_u = new[u]
                old = sp_u.get(k) if idx is None else (sp_u.get("policies") or [None] * (idx + 1))[idx]
                field = k if idx is None else f"policies[{idx}]"
                reason = "; ".join(REASON[c].format(detail=d) for c, d in sorted(why))
                p = REPAIR.format(compile_prompt=prompts_v2.COMPILER_V2_1.format(**units[u]["prompt_kw"]) + (f"\n(run {r})\n" if r else ""),
                                  field=field, old=json.dumps(old, ensure_ascii=False, indent=1), reason=reason)
                t0, raw = time.time(), ""
                try:
                    raw = cx.ask(p)
                    val = parse_json(raw)
                    val = val.get(field, val.get(k)) if isinstance(val, dict) else None
                    if val is None:
                        raise ValueError("reply has no value for the field")
                    if idx is None:
                        sp_u[k] = val
                    else:
                        sp_u["policies"][idx] = val
                    st = "replaced"
                except (BudgetExceeded, UsageLimit):
                    raise
                except Exception as e:  # recorded; the field keeps its old value and the deterministic verifier handles it
                    st = f"error: {type(e).__name__}: {e}"[:200]
                log.append({"split": sp, "r": r, "unit": u, "field": field, "reasons": sorted(why), "status": st,
                            "wall_s": round(time.time() - t0, 1), "reply_chars": len(raw)})
            (ROOT / f"experiments/v2/specs_v21_{sp}{t}_mrepair_r{r}.json").write_text(json.dumps(new, indent=1, ensure_ascii=False), encoding="utf-8")
    except (BudgetExceeded, UsageLimit) as e:
        print("STOPPED:", e, "- do not analyse partial results")
    finally:
        (ROOT / f"experiments/v2/log_r21_mrepair{t}.json").write_text(json.dumps({"budget": cx.summary(), "calls": log}, indent=1), encoding="utf-8")
        print(cx.summary())


if __name__ == "__main__":
    main()
