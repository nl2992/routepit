"""D-181 (R20 W8): the documentation-first direct QA baseline on the modality split with neutral document headers
(run_v2_compiler.neutralise, unchanged). Same model and settings as K-M1 (D-161). DEVELOPMENT.
The clause-level NLI baseline (b25) sends no document header or document id: --check proves it from the reply cache.
Usage: r21_neutral_headers.py --check | --max-calls 129"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b25_clause_nli as B  # noqa: E402  (main is guarded)
import p13b_docs_first_qa as P  # noqa: E402
import v2_splits  # noqa: E402
from routepit.llm.codex_chat import CACHE, BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from run_v2_compiler import neutralise  # noqa: E402

V = ROOT / "experiments/v2"
OUT, RAW = V / "results_r21_neutral_headers.json", V / "raw_r21_neutral_headers_deepseek-flash.json"
ID = re.compile(r"m\d_\w+__\w+")


def cached(prompt):
    k = hashlib.sha256(json.dumps(["deepseek-flash", "deepseek max_tokens=16000", prompt]).encode("utf-8")).hexdigest()
    return (CACHE / f"{k}.json").exists()


def nli_prompts():
    s = v2_splits.get("modality")
    units = {u["unit_id"]: u for u in s.units()}
    out = []
    for i in s.items:
        q, u = i["query"], units[i["doc_id"]]
        cl = "\n".join(f"[{c}] {t}" for c, t in B.clauses(u["docs"], s.docs.__getitem__))
        out.append(B.PROMPT.format(record=json.dumps(i["record"], ensure_ascii=False), route_desc=u["prompt_kw"]["route_desc"],
                                   recipient=q["recipient"], purpose=q["purpose"], cutoff=q["cutoff"], clauses=cl))
    return out


def build():
    items, orig = P.build_split("modality")
    todo = [(i, neutralise(p, [i["doc_id"]])) for i, p in orig]
    for (_, a), (i, b) in zip(orig, todo):
        assert not ID.search(b), i["id"]
        assert b == a.replace(f"=== {i['doc_id']} ===", "=== document 1 ==="), i["id"]
    return items, todo


def fs_table(preds, items):
    by = {i["id"]: i for i in items}
    out = {}
    for reg, p in preds.items():
        bad = [k for k, v in p.items() if v == "AVAILABLE" != by[k]["labels"]["doc"]]
        out[reg] = dict(sorted(Counter(f"{by[k]['template']}/{by[k]['variant']}" for k in bad).items()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-calls", type=int)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    items, todo = build()
    nli = nli_prompts()
    nli_info = {"prompts": len(nli), "with_header_or_doc_id": sum(bool(ID.search(p)) or "===" in p for p in nli),
                "byte_identical_to_sent_prompt_in_cache": sum(map(cached, nli))}
    check = {"docs_first_prompts": len(todo), "unique": len({p for _, p in todo}), "already_cached": sum(cached(p) for _, p in todo), "nli": nli_info}
    print(json.dumps(check, indent=1))
    if a.check:
        print(todo[0][1][:200])
        return
    if OUT.exists() or RAW.exists():
        sys.exit("refusing to overwrite r21 outputs")
    from routepit.llm.deepseek_chat import DeepSeek
    cx = DeepSeek(max_calls=a.max_calls, model="deepseek-flash")
    raw = {}
    try:
        for i, p in todo:  # any error or empty reply stops the stage: nothing is scored as INVALID
            v = parse_json(cx.ask(p))
            assert v.get("strict") in P.VALID and v.get("practical") in P.VALID, (i["id"], v)
            raw[i["id"]] = v
            RAW.write_text(json.dumps(raw, indent=1, ensure_ascii=False), encoding="utf-8")
            if len(raw) % 20 == 0:
                print(f"{len(raw)}/{len(todo)} live={cx.live}", flush=True)
    except (Exception, BudgetExceeded, UsageLimit) as e:
        (V / "log_r21_neutral_headers.txt").write_text(f"STOP: {type(e).__name__}: {e}; {len(raw)} answers, live={cx.live}; not analysed\n", encoding="utf-8")
        raise
    finally:
        print(cx.summary())
    preds = {reg: {k: v[reg] for k, v in raw.items()} for reg in ("strict", "practical")}
    lab = {i["id"]: i["labels"]["doc"] for i in items}

    def score(pr):
        return {reg: {"correct": sum(p[k] == lab[k] for k in p), "false_safe": sum(p[k] == "AVAILABLE" != lab[k] for k in p),
                      "false_certifications": sum(lab[k] == "UNRESOLVED" and p[k] in ("AVAILABLE", "UNAVAILABLE") for k in p),
                      "invalid": sum(v == "INVALID" for v in p.values())} for reg, p in pr.items()}

    pairs = [json.loads(x) for x in (ROOT / "benchmarks/modality/pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    n_pairs = sum(x["gold_differs"] for x in pairs)

    def pair_score(pr):
        return {reg: "{}/{}".format(sum(p[x["a"]] == lab[x["a"]] and p[x["b"]] == lab[x["b"]] for x in pairs if x["gold_differs"]), n_pairs)
                for reg, p in pr.items()}

    old = json.loads((V / "results_p13b_docs_first_qa_modality.json").read_text(encoding="utf-8"))["preds"]
    nli_old = json.loads((V / "preds_b25_nli_modality_deepseek-flash.json").read_text(encoding="utf-8"))
    res = {"note": "D-181; DEVELOPMENT; neutral document headers", "check": check, "budget": cx.summary(),
           "docs_first_neutral": {"score_of_126": score(preds), "differing_pairs": pair_score(preds), "false_safe_by_cell": fs_table(preds, items)},
           "docs_first_variant_headers": {"score_of_126": score(old), "differing_pairs": pair_score(old), "false_safe_by_cell": fs_table(old, items)},
           "clause_nli_header_free_stored": {"score_of_126": score(nli_old), "differing_pairs": pair_score(nli_old),
                                             "false_safe_by_cell": fs_table(nli_old, items)},
           "preds": preds}
    write_result(OUT, res, stamp("D-181", "modality", ["benchmarks/modality/cases.jsonl", "benchmarks/modality/pairs.jsonl",
                                 "experiments/v2/results_p13b_docs_first_qa_modality.json",
                                 "experiments/v2/preds_b25_nli_modality_deepseek-flash.json"], model="deepseek-flash",
                                 prompt_id="QA_DOCS docs-first, neutral headers", calls=cx.live))
    print(json.dumps({k: v for k, v in res.items() if k != "preds"}, indent=1))


if __name__ == "__main__":
    main()
