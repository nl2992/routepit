"""ROADMAP_V3 25: clause-level NLI + deterministic resolution (D-063; post-freeze baseline, DEVELOPMENT).

The route's documentation is split into numbered sentences (clauses). For each transfer question one call gives the
model the clauses and three hypotheses (access, permission, validity, each stated for this record, recipient, purpose
and cutoff) and asks which clauses ENTAIL or CONTRADICT each hypothesis (unlisted clauses are neutral). For the
practical regime the item's named assumption (H6/H7/H8) is shown as one more clause, A1, and judged the same way.
Code then aggregates, per predicate: some entail and none contradict -> YES; some contradict and none entail -> NO;
both -> UNKNOWN; none -> UNKNOWN for access, YES for permission (permissive default) and validity (no required step
stated). Final answer = strong Kleene conjunction. Strict ignores A1. Labels are never shown."""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import v2_splits  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.llm.ollama_chat import make_client, tag  # noqa: E402

ASM = json.loads((ROOT / "benchmarks/transfer/assumptions.json").read_text(encoding="utf-8"))
PROMPT = """You judge textual entailment between documentation clauses and hypotheses. Use ONLY the clauses below.

Record: {record}
Route: {route_desc}
Recipient: {recipient}; purpose: {purpose}; cutoff: {cutoff}

Hypotheses:
H_access: By {cutoff}, the recipient "{recipient}" could have held this record through this route.
H_permission: At {cutoff}, the recipient "{recipient}" was permitted to use this record for the purpose "{purpose}".
H_validity: At {cutoff}, no validation or approval step that the documentation requires before use was still outstanding for this record.

For each hypothesis, list the clauses that ENTAIL it (the clause, read with the record's dates, makes it true) and
the clauses that CONTRADICT it (the clause makes it false). Leave out clauses that do neither. Do not use background
knowledge. A clause that only says something usually happens does not entail that it happened.

Clauses:
{clauses}

Reply with only this JSON: {{"access": {{"entails": ["d1.s3", ...], "contradicts": [...]}}, "permission": {{"entails": [...], "contradicts": [...]}}, "validity": {{"entails": [...], "contradicts": [...]}}}}
"""


def clauses(docs, doc_text=v2_splits.RT.doc_text):
    out = []
    for k, d in enumerate(docs, 1):
        for j, sent in enumerate((x for x in re.split(r"(?<=[.!?])\s+", doc_text(d)) if x.strip()), 1):
            out.append((f"d{k}.s{j}", sent.strip()))
    return out


def agg(lab, pred, use_asm):
    e = [c for c in lab.get("entails", []) if use_asm or not c.startswith("A")]
    c = [x for x in lab.get("contradicts", []) if use_asm or not x.startswith("A")]
    if e and not c:
        return "YES"
    if c and not e:
        return "NO"
    if e and c:
        return "UNKNOWN"
    return "UNKNOWN" if pred == "access" else "YES"


def kleene(parts):
    if "NO" in parts:
        return "UNAVAILABLE"
    return "AVAILABLE" if all(p == "YES" for p in parts) else "UNRESOLVED"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--split", choices=["transfer", "modality"], default="transfer")  # added D-161
    a = ap.parse_args()
    s = v2_splits.get(a.split)
    doc_text = s.docs.__getitem__ if a.split == "modality" else v2_splits.RT.doc_text
    units = {u["unit_id"]: u for u in s.units()}
    t = tag(a.model)
    out_f = ROOT / f"experiments/v2/raw_b25_nli_{a.split}{t}.json"

    def prompt(i):
        q, u = i["query"], units[s.item_unit(i)]
        cl = clauses(u["docs"], doc_text)
        asm = s.assumption(i, "practical")
        lines = [f"[{cid}] {txt}" for cid, txt in cl] + ([f"[A1] (named practical assumption {asm.name}) {ASM[asm.name]}"] if asm else [])
        return PROMPT.format(record=json.dumps(i["record"], ensure_ascii=False), route_desc=u["prompt_kw"]["route_desc"], recipient=q["recipient"],
                             purpose=q["purpose"], cutoff=q["cutoff"], clauses="\n".join(lines))

    print(f"{len(s.items)} calls planned (cap {a.max_calls}); longest prompt {max(len(prompt(i)) for i in s.items)} chars")
    if a.dry_run:
        print(prompt(s.items[0])[:1500]); return
    raw = json.loads(out_f.read_text(encoding="utf-8")) if out_f.exists() else {}
    cx = make_client(a.max_calls, a.model)
    try:
        for i in s.items:
            if i["id"] in raw:
                continue
            t0, txt = time.time(), ""
            try:
                txt = cx.ask(prompt(i)); raw[i["id"]] = parse_json(txt)
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:
                if "HTTP 402" in str(e):
                    raise UsageLimit("HTTP 402 (balance); stage incomplete, not analysed") from None
                raw[i["id"]] = {"error": f"{type(e).__name__}: {e}"[:300]}
            raw[i["id"]]["_wall_s"] = round(time.time() - t0, 1)
            out_f.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
    except (BudgetExceeded, UsageLimit) as e:
        print("STOPPED:", e, "- do not analyse partial results"); return
    finally:
        print(cx.summary())
    assert len(raw) == len(s.items)
    lab = {i["id"]: i["labels"] for i in s.items}
    P = {}
    for reg in s.regimes:
        P[reg] = {}
        for i in s.items:
            r = raw[i["id"]]
            P[reg][i["id"]] = "INVALID" if "error" in r else kleene([agg(r.get(p) or {}, p, reg == "practical") for p in ("access", "permission", "validity")])
    from s1_salvage import E
    if a.split == "transfer":
        pr = E.transfer_pairs(s, {f"{reg}:x": P[reg] for reg in s.regimes})
    else:
        pp = [json.loads(l) for l in (ROOT / "benchmarks/modality/pairs.jsonl").read_text(encoding="utf-8").splitlines()]
        pr = {f"{reg}:x": "{}/{}".format(sum(P[reg][x["a"]] == lab[x["a"]][reg] and P[reg][x["b"]] == lab[x["b"]][reg] for x in pp if x["gold_differs"]),
                                         sum(x["gold_differs"] for x in pp)) for reg in s.regimes}
    res = {"n_errors": sum("error" in r for r in raw.values())}
    for reg in s.regimes:
        res[reg] = {"correct": sum(P[reg][k] == lab[k][reg] for k in lab), "fs": sum(P[reg][k] == "AVAILABLE" and lab[k][reg] != "AVAILABLE" for k in lab),
                    "pairs": pr[f"{reg}:x"]}
    (ROOT / f"experiments/v2/preds_b25_nli_{a.split}{t}.json").write_text(json.dumps(P, indent=0), encoding="utf-8")
    (ROOT / f"experiments/v2/results_b25_nli_{a.split}{t}.json").write_text(json.dumps({"note": "DEVELOPMENT; D-063" if a.split == "transfer" else "DEVELOPMENT; D-161; b25 prompt on modality", "results": res}, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
