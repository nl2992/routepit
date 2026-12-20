"""Generic RoutePIT-Hard split adapter (ROADMAP_V4 P0.4d). Same interface as the development adapters in v2_splits.py
(units / item_unit / base / ctx / assumption, plus items, store, regimes), so b7-style runners and the direct-QA
baselines can score a locked Hard split without split-specific code. Reads case metadata and snapshot documents only;
labels are read by the scorer, never by the compiler prompt.

Compile unit = (route, document set): one compilation per route and documentation version, shared by every question
on that route whatever its recipient, purpose or cutoff (the reuse the method claims).
Base contract = record metadata only: anchor, the queried route with recipients from `route_recipients` and no
possession claim, no policies. Everything else comes from the compiler.
Practical regime = the case's structured `practical_assumption_spec` ({name, lower_minutes, upper_minutes,
route_tolerance_minutes}, minutes relative to the record anchor, any may be null); none -> strict reading."""
import json
from datetime import datetime, timedelta
from pathlib import Path

from routepit.resolution.resolver import Assumption
from routepit.v2.contract_v2 import ContractV2
from routepit.v2.evidence import DocStore

ROOT = Path(__file__).resolve().parents[2]


def unit_id(c) -> str:
    return f"{c['query']['route']}@{'+'.join(sorted(c['doc_ids']))}"


def assumption_from_spec(spec):
    if not spec:
        return None
    lo, hi, tol = (spec.get(k) for k in ("lower_minutes", "upper_minutes", "route_tolerance_minutes"))
    return Assumption(str(spec.get("name") or "hard_practical"),
                      lambda a: (a + timedelta(minutes=lo) if lo is not None else None, a + timedelta(minutes=hi) if hi is not None else None),
                      timedelta(minutes=tol) if tol is not None else None)


class Hard:
    name = "routepit_hard"
    regimes = ("strict", "practical")

    def __init__(self, d: Path = ROOT / "benchmarks/routepit_hard", manifest: Path = ROOT / "data/hard_documents/manifest.jsonl"):
        f = Path(d) / "cases.jsonl"
        self.items = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.exists() else []
        self.manifest = Path(manifest)
        self.store = DocStore(self.manifest, ROOT) if self.manifest.exists() else None
        self._paths = {}
        if self.manifest.exists():
            for l in self.manifest.read_text(encoding="utf-8").splitlines():
                if l.strip():
                    r = json.loads(l)
                    self._paths[r["doc_id"]] = ROOT / r["path"]

    def doc_text(self, doc_id: str) -> str:
        return self._paths[doc_id].read_text(encoding="utf-8")

    def units(self):
        out, seen = [], set()
        for c in self.items:
            u = unit_id(c)
            if u in seen:
                continue
            seen.add(u)
            docs = sorted(c["doc_ids"])
            block = "\n\n".join(f"=== {d} ===\n{self.doc_text(d)}" for d in docs)
            out.append({"unit_id": u, "docs": docs,
                        "prompt_kw": dict(provider=c["provider"], route_desc=c["route_desc"], recipient=", ".join(c["route_recipients"]),
                                          anchor_desc=c["anchor_desc"], tz=c["tz"], calendar=c.get("calendar"), docs=block)})
        return out

    def item_unit(self, i):
        return unit_id(i)

    def base(self, i):
        q = i["query"]
        c = ContractV2.model_validate({
            "record_id": i["record"].get("record_id", i["base_id"]), "anchor": datetime.fromisoformat(i["record"]["anchor"]),
            "routes": [{"route_id": q["route"], "provider": i["provider"], "channel": q["route"],
                        "recipients": {"kind": "listed", "values": list(i["route_recipients"])},
                        "possession": {"modality": "none", "unknown_reason": "base: no reading yet"}}],
            "compiled_by": "hard-base", "label_status": "model_output"})
        return c, False

    def ctx(self, i):
        return i["tz"], i.get("calendar")

    def assumption(self, i, reg):
        return assumption_from_spec(i.get("practical_assumption_spec")) if reg == "practical" else None
