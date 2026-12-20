"""Documentation-disjoint evaluation (tracker 12; D-009, D-015). Frozen systems only: the rule lexicon v0 and the LLM
compiler v0 prompt are imported unchanged. What is new here is plumbing: which documents belong to which held-out route,
the route descriptions and anchors given to the LLM compiler (written before any call), and per-record instantiation.

  --systems base     scalar, route-agnostic, rules (no model calls)
  --systems compiler LLM compiler v0, 3 repeats (L4, cap 30)
  --systems qa       direct LLM QA with docs (L5, cap 90)
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from build_heldout import assumption_for  # noqa: E402

from routepit.compilation import rule_compiler as R  # noqa: E402  (frozen lexicon v0)
from routepit.compilation.llm_compiler import _quote_check, spec_to_tv, spec_to_tv_v1  # noqa: E402
from routepit.contract import TemporalContract  # noqa: E402
from routepit.evaluation.metrics import cluster_bootstrap, mcnemar_exact, point_metrics  # noqa: E402
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, Codex, UsageLimit, parse_json  # noqa: E402
from routepit.resolution.resolver import resolve  # noqa: E402
from routepit.legacy_evidence import evidence  # noqa: E402
from routepit.legacy_evidence import register_store as _reg_ev  # noqa: E402
from routepit.v2.evidence import DocStore as _EvStore  # noqa: E402
_reg_ev(_EvStore(Path(__file__).resolve().parents[2] / "data/heldout_documents/manifest.jsonl", Path(__file__).resolve().parents[2]))

OUT = ROOT / "experiments/heldout"
ET, CET = ZoneInfo("America/New_York"), ZoneInfo("Europe/Luxembourg")
VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}

# route -> (family, docs, channel, recipient, description for the LLM compiler)
ROUTES = {
    "tic_press_release": ("TREASURY_TIC", ["treasury_tic_release_dates"], "website", "public", "the Treasury TIC monthly press release on the Treasury website"),
    "tic_data_files": ("TREASURY_TIC", ["treasury_tic_release_dates"], "website", "public", "the TIC data files (series tables) posted on the TIC Homepage"),
    "census_website": ("CENSUS", ["census_calendar_2026"], "website", "public", "the public Census Bureau website release of an economic indicator"),
    "eurostat_website": ("EUROSTAT", ["eurostat_release_calendar", "eurostat_impartiality_protocol", "eurostat_dissemination"], "website", "public", "the public Eurostat website release"),
    "eurostat_prerelease_ecb": ("EUROSTAT", ["eurostat_release_calendar", "eurostat_impartiality_protocol", "eurostat_dissemination"], "other", "authorised_prerelease", "Eurostat pre-release access for designated recipients at the European Central Bank"),
    "eurostat_prerelease_nsi": ("EUROSTAT", ["eurostat_release_calendar", "eurostat_impartiality_protocol", "eurostat_dissemination"], "other", "authorised_prerelease", "Eurostat pre-release access for the heads of communication units of national statistical institutes"),
    "av_realtime": ("ALPHAVANTAGE", ["alphavantage_realtime_policy"], "api", "subscriber", "Alpha Vantage realtime US market data entitlement"),
    "av_delayed15": ("ALPHAVANTAGE", ["alphavantage_realtime_policy"], "api", "subscriber", "Alpha Vantage 15-minute delayed US market data entitlement"),
}
ANCHOR = {"TREASURY_TIC": "the scheduled release time on the official release-date table",
          "CENSUS": "the scheduled release time on the official indicator calendar",
          "EUROSTAT": "00:00 Europe/Luxembourg on the publication date",
          "ALPHAVANTAGE": "the time of the trade print (the market event)"}


def doc_text(doc_id: str) -> str:
    rows = [json.loads(l) for l in (ROOT / "data/heldout_documents/manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    row = next(r for r in rows if r["doc_id"] == doc_id and r.get("path"))
    t = (ROOT / row["path"]).read_text(encoding="utf-8", errors="ignore")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def anchor_of(item) -> datetime:
    r = item["record"]
    if item["family"] in ("TREASURY_TIC", "CENSUS"):
        return datetime.fromisoformat(r["scheduled_release_et"])
    if item["family"] == "EUROSTAT":
        d = date.fromisoformat(r["publication_date"])
        return datetime(d.year, d.month, d.day, tzinfo=CET)
    return datetime.fromisoformat(r["event_time_utc"])


def clocks_of(item):
    a = anchor_of(item)
    if item["family"] == "ALPHAVANTAGE":
        return {"source_publication": {"state": "exact", "value": a.isoformat(), "precision": "second"}}
    return {"scheduled_release": {"state": "scheduled", "value": a.isoformat()}}


def build_contract(item, tv, policies, by):
    route = item["query"]["route"]
    fam, docs, channel, recip, _ = ROUTES[route]
    return TemporalContract.model_validate({
        "record": {"source": fam, "dataset": "x", "record_id": item["record"]["record_id"], "version": "first_release"},
        "clocks": clocks_of(item),
        "access": [{"route": {"provider": fam, "channel": channel, "endpoint": route}, "recipient_class": recip,
                    "view_mode": "current", "route_availability": tv}],
        "policy": policies, "provenance": {"compiled_by": by, "label_status": "model_output", "documents": []}})


# ---------------------------------------------------------------- frozen rule lexicon, generic plumbing ----------------
def rule_tv(item):
    route = item["query"]["route"]
    _, docs, *_ = ROUTES[route]
    a = anchor_of(item)
    tv, pol = None, []
    for d in docs:
        for s in R.sentences(doc_text(d), [""]):  # no route keywords exist for unseen providers
            if (m := R.P_AHEAD.search(s)):
                tv = {"state": "typical", "lower": (a - timedelta(minutes=int(m.group(1)))).isoformat(), "typical_latency": m.group(0), "evidence": R._ev(d, s)}
            elif R.P_NOT_BEFORE.search(s) and tv is None:
                tv = {"state": "typical", "lower": a.isoformat(), "typical_latency": "not before release", "evidence": R._ev(d, s)}
            elif (R.P_RANGE_MIN.search(s) or R.P_DELAY.search(s) or R.P_NIGHTLY.search(s)) and tv is None:
                tv = {"state": "typical", "typical_latency": s[:120], "evidence": R._ev(d, s)}
            elif R.P_NOTS.search(s) and tv is None:
                tv = {"state": "unknown", "unknown_reason": s[:200], "evidence": R._ev(d, s)}
            if R.P_NO_EXT.search(s) and not pol:
                pol.append({"policy_id": "no_external", "effective_from": "2000-01-01T00:00:00+00:00", "effective_to": a.isoformat(),
                            "applies_to": {"recipient_classes": ["authorised_prerelease"]}, "rule": "no_external_use_before_release", "evidence": R._ev(d, s)})
    return tv or {"state": "unknown", "unknown_reason": "no temporal statement matched"}, pol


# ---------------------------------------------------------------- LLM compiler v0 (frozen prompt) ----------------------
def compiler_prompt(route, repeat, version="v0"):
    fam, docs, _ch, recip, desc = ROUTES[route]
    block = "\n\n".join(f"=== {d} ===\n{doc_text(d)}" for d in docs)
    kw = dict(family=fam, route_desc=desc, recipient=recip, anchor_desc=ANCHOR[fam], docs=block)
    p = prompts.COMPILER.format(**kw) if version == "v0" else prompts.COMPILER_V1.format(tz="Europe/Luxembourg" if fam == "EUROSTAT" else "America/New_York", **kw)
    return (p + f"\n(run {repeat})\n" if repeat else p), " ".join(doc_text(d) for d in docs)


def compile_specs(cx, repeat, version="v0"):
    specs = {}
    for route in ROUTES:
        p, full = compiler_prompt(route, repeat, version)
        raw = ""
        try:
            raw = cx.ask(p)
            spec = parse_json(raw)
        except (BudgetExceeded, UsageLimit):
            raise
        except Exception as e:
            spec = {"parse_error": f"{type(e).__name__}: {e}"[:300], "raw": raw[:500]}
        spec["quotes_verbatim"] = _quote_check(spec, full)
        specs[route] = spec
    return specs


def llm_contract(item, spec, version="v0"):
    a = anchor_of(item)
    route = item["query"]["route"]
    doc = ROUTES[route][1][0]
    tv = spec_to_tv(spec, a, doc) if version == "v0" else spec_to_tv_v1(spec, a, doc, CET if ROUTES[route][0] == "EUROSTAT" else ET)
    pol = []
    for k, p in enumerate(spec.get("policies") or []):
        if p.get("rule") not in ("embargo_until_public_release", "no_external_use_before_release", "licence_restricted"):
            continue
        pol.append({"policy_id": f"llm_{k}", "effective_from": "2000-01-01T00:00:00+00:00",
                    "effective_to": a.isoformat() if p.get("effective_until") == "anchor" else None,
                    "applies_to": {"recipient_classes": [x for x in p.get("recipient_classes") or [] if isinstance(x, str)],
                                   "purposes": [x for x in p.get("purposes") or [] if isinstance(x, str)]},
                    "rule": p["rule"], "evidence": evidence(doc, p.get("evidence_quote"))})
    return build_contract(item, tv, pol, "llm_compiler_v0")


# ---------------------------------------------------------------- scoring -------------------------------------------
def resolve_all(items, contract_fn):
    preds = {"strict": {}, "practical": {}}
    for i in items:
        q, c = i["query"], contract_fn(i)
        t = datetime.fromisoformat(q["cutoff"])
        preds["strict"][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], t)
        preds["practical"][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], t, assumption_for(i))
    return preds


def scalar(i):
    return "AVAILABLE" if datetime.fromisoformat(i["query"]["cutoff"]) >= datetime.fromisoformat(i["scalar_ts"]) else "UNAVAILABLE"


def route_agnostic(i):
    t, s = datetime.fromisoformat(i["query"]["cutoff"]), datetime.fromisoformat(i["scalar_ts"])
    if i["scalar_precision"] == "second":
        return "AVAILABLE" if t >= s else "UNAVAILABLE"
    return "UNAVAILABLE" if t <= s else "AVAILABLE" if t >= s + timedelta(days=1) else "UNRESOLVED"


def metrics(items, preds, ra):
    out = {}
    for reg, p in preds.items():
        m = point_metrics(items, p, reg)
        m["ci95"] = cluster_bootstrap(items, p, reg)
        if ra is not None:
            m["mcnemar_vs_route_agnostic"] = dict(zip(("b", "c", "p"), mcnemar_exact(items, p, ra[reg], reg)))
        out[reg] = m
    return out


def show(name, res):
    print(name, {reg: {k: round(v, 3) for k, v in m.items() if isinstance(v, float)} for reg, m in res.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", choices=["base", "compiler", "qa"], required=True)
    ap.add_argument("--max-calls", type=int, default=0)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--version", choices=["v0", "v1"], default="v0")
    a = ap.parse_args()
    items = [json.loads(l) for l in (ROOT / "benchmarks/heldout/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    ra_path = OUT / "preds_heldout_route_agnostic.json"
    if a.systems == "base":
        systems = {"scalar": {r: {i["id"]: scalar(i) for i in items} for r in ("strict", "practical")},
                   "route_agnostic": {r: {i["id"]: route_agnostic(i) for i in items} for r in ("strict", "practical")},
                   "rule_compiler": resolve_all(items, lambda i: build_contract(i, *rule_tv(i), "rule_compiler_v0"))}
        res = {"status": "DRAFT labels (held-out)", "systems": {}}
        for n, p in systems.items():
            (OUT / f"preds_heldout_{n}.json").write_text(json.dumps(p, indent=0), encoding="utf-8")
            res["systems"][n] = metrics(items, p, systems["route_agnostic"])
            show(n, res["systems"][n])
        (OUT / "results_heldout_base.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        return
    ra = json.loads(ra_path.read_text())
    cx = Codex(max_calls=a.max_calls)
    if a.systems == "compiler":
        sfx = "" if a.version == "v0" else "_v1"
        runs = []
        for rep in range(a.repeats):
            specs = compile_specs(cx, rep, a.version)
            preds = resolve_all(items, lambda i: llm_contract(i, specs[i["query"]["route"]], a.version))
            m = metrics(items, preds, ra)
            qs = [x for s in specs.values() for x in s.get("quotes_verbatim", [])]
            runs.append({"repeat": rep, "resolution": m, "evidence_quotes_verbatim": sum(qs) / len(qs) if qs else None,
                         "parse_errors": sum("parse_error" in s for s in specs.values())})
            (OUT / f"specs_heldout_llm_compiler{sfx}_r{rep}.json").write_text(json.dumps(specs, indent=1, ensure_ascii=False), encoding="utf-8")
            (OUT / f"preds_heldout_llm_compiler{sfx}_r{rep}.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
            show(f"llm_compiler r{rep}", m)
        (OUT / f"results_heldout_llm_compiler{sfx}.json").write_text(json.dumps({"status": "DRAFT labels (held-out)", "stage": "L4", "budget": cx.summary(), "runs": runs}, indent=2), encoding="utf-8")
    else:
        asm = json.loads((ROOT / "benchmarks/heldout/assumptions.json").read_text(encoding="utf-8"))
        ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))

        def one(i):
            rec = {k: v for k, v in i["record"].items()}
            docs = "\n\n".join(f"=== {d} ===\n{doc_text(d)}" for d in ROUTES[i["query"]["route"]][1])
            p = prompts.QA_DOCS.format(question=i["question"], record=json.dumps(rec), query=json.dumps(i["query"]), assumption_block=ablock, docs=docs)
            try:
                return i["id"], parse_json(cx.ask(p))
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:
                return i["id"], {"error": f"{type(e).__name__}: {e}"[:300]}

        with ThreadPoolExecutor(a.workers) as ex:
            raw = dict(ex.map(one, items))
        preds = {reg: {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
        m = metrics(items, preds, ra)
        (OUT / "raw_heldout_llm_qa_docs.json").write_text(json.dumps(raw, indent=0, ensure_ascii=False), encoding="utf-8")
        (OUT / "preds_heldout_llm_qa_docs.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
        (OUT / "results_heldout_llm_qa_docs.json").write_text(json.dumps({"status": "DRAFT labels (held-out)", "stage": "L5", "budget": cx.summary(),
                                                                           "n_invalid": {r: sum(v == "INVALID" for v in p.values()) for r, p in preds.items()},
                                                                           "resolution": m}, indent=2), encoding="utf-8")
        show("llm_qa_docs", m)
    print(json.dumps(cx.summary()))


if __name__ == "__main__":
    main()
