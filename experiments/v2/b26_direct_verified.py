"""ROADMAP_V3 26: direct QA with an equivalent verifier (D-064; post-freeze baseline, DEVELOPMENT).

Direct answers (same inputs as T3: question, record, query, assumptions H6-H8, route documentation) that must also
give, for each regime answered AVAILABLE, the verbatim quote that establishes access timing, its modality, the
named assumption used (practical only) and any permission quote relied on. Deterministic checks then downgrade an
unsupported AVAILABLE to UNRESOLVED, mirroring the compiler verifier's quote and guarantee rules:
  - access quote missing or not found in the route documents (DocStore.locate) -> UNRESOLVED;
  - modality 'guaranteed' whose quote lacks guarantee wording (evidence.supports('guaranteed_bound')) -> treated as
    scheduled/typical;
  - strict: AVAILABLE needs modality guaranteed (supported), observed or date_only; scheduled/typical/none -> UNRESOLVED;
  - practical: as strict, or the named assumption equals the item's applicable assumption (H6/H7/H8);
  - a permission quote that is given but not found -> UNRESOLVED.
UNAVAILABLE and UNRESOLVED answers are never changed. Labels are never shown."""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import v2_splits  # noqa: E402
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.llm.ollama_chat import make_client, tag  # noqa: E402
from routepit.v2.evidence import supports  # noqa: E402

QA_VERIFIABLE = """Question: {question}

Record metadata (JSON): {record}
Query (JSON): {query}

{assumption_block}

Use the documentation below for this route.

For every regime you answer AVAILABLE you must also show your evidence, which will be checked mechanically:
- access_quote: the sentence from the documentation, copied verbatim, that establishes when this recipient holds the record on this route;
- access_modality: guaranteed (the text commits to the time), observed (the text reports it happened), date_only (the text gives the day only), scheduled (a planned time), typical (a usual or approximate time), or none;
- assumption: for practical, the named assumption you rely on (H6, H7 or H8), or null;
- permission_quote: the sentence, verbatim, of any permission or exception you rely on, or null if no restriction applies.
An AVAILABLE answer whose quote is not verbatim, or that rests only on a scheduled or typical time without a named assumption, will be changed to UNRESOLVED.

Reply with only this JSON: {{"strict": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "practical": "AVAILABLE|UNAVAILABLE|UNRESOLVED", "access_quote": "...", "access_modality": "guaranteed|observed|date_only|scheduled|typical|none", "assumption": "H6|H7|H8|null", "permission_quote": "... or null", "reason": "<= 25 words"}}

Documentation:
{docs}
"""
VALID = ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED")


def check(r, reg, item, s, docs):
    a = r.get(reg)
    if a not in VALID:
        return "INVALID", "invalid"
    if a != "AVAILABLE":
        return a, "unchanged"
    q = str(r.get("access_quote") or "")
    if not q or s.store.locate(q, docs) is None:
        return "UNRESOLVED", "access_quote_not_found"
    pq = r.get("permission_quote")
    if pq and str(pq).lower() not in ("null", "none") and s.store.locate(str(pq), docs) is None:
        return "UNRESOLVED", "permission_quote_not_found"
    m = str(r.get("access_modality") or "none").lower()
    if m == "guaranteed" and not supports("guaranteed_bound", q):
        m = "scheduled"
    if m in ("guaranteed", "observed", "date_only"):
        return a, "supported"
    if reg == "practical":
        asm = s.assumption(item, "practical")
        if asm is not None and str(r.get("assumption")) == asm.name:
            return a, "supported_by_assumption"
    return "UNRESOLVED", f"unsupported_modality:{m}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    asm = json.loads((ROOT / "benchmarks/transfer/assumptions.json").read_text(encoding="utf-8"))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))
    t = tag(a.model)
    raw_f = ROOT / f"experiments/v2/raw_b26_direct_verified_transfer{t}.json"

    def prompt(i):
        return QA_VERIFIABLE.format(question=i["question"], record=json.dumps(i["record"]), query=json.dumps(i["query"]), assumption_block=ablock,
                                    docs=units[i["query"]["route"]]["prompt_kw"]["docs"])

    print(f"{len(s.items)} calls planned (cap {a.max_calls}); longest prompt {max(len(prompt(i)) for i in s.items)} chars")
    if a.dry_run:
        return
    raw = json.loads(raw_f.read_text(encoding="utf-8")) if raw_f.exists() else {}
    todo = [i for i in s.items if i["id"] not in raw]
    if todo:
        cx = make_client(a.max_calls, a.model)

        def one(i):
            try:
                return i["id"], parse_json(cx.ask(prompt(i)))
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:
                return i["id"], {"error": f"{type(e).__name__}: {e}"[:300]}
        try:
            with ThreadPoolExecutor(a.workers) as ex:
                for k, v in ex.map(one, todo):
                    raw[k] = v
        except (BudgetExceeded, UsageLimit) as e:
            print("STOPPED:", e, "- do not analyse partial results")
            return
        finally:
            raw_f.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
            print(cx.summary())
    assert len(raw) == len(s.items)
    from s1_salvage import E
    res, P = {"n_errors": sum("error" in v for v in raw.values())}, {}
    for stage in ("unchecked", "checked"):
        P[stage] = {}
        for reg in s.regimes:
            P[stage][reg], why = {}, {}
            for i in s.items:
                r = raw[i["id"]]
                ans, w = check(r, reg, i, s, units[i["query"]["route"]]["docs"]) if stage == "checked" else ((r.get(reg) if r.get(reg) in VALID else "INVALID"), "")
                P[stage][reg][i["id"]] = ans; why[w] = why.get(w, 0) + 1
            pr = E.transfer_pairs(s, {f"{reg}:x": P[stage][reg]})[f"{reg}:x"]
            res[f"{stage} {reg}"] = {"correct": sum(P[stage][reg][i["id"]] == i["labels"][reg] for i in s.items),
                                     "fs": sum(P[stage][reg][i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE" for i in s.items),
                                     "pairs": pr, "check_outcomes": why if stage == "checked" else None}
    (ROOT / f"experiments/v2/preds_b26_direct_verified_transfer{t}.json").write_text(json.dumps(P, indent=0), encoding="utf-8")
    (ROOT / f"experiments/v2/results_b26_direct_verified_transfer{t}.json").write_text(json.dumps({"note": "DEVELOPMENT; D-064", "results": res}, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
