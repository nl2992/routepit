"""Split adapters for the v2 compiler (ROADMAP_V2 B7): compile units (one per route or document), the metadata base
contract for each item, and the practical-regime assumption. DEVELOPMENT splits only (D-040)."""
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
for d in ("scripts", "experiments/transfer", "experiments/perturb"):
    sys.path.insert(0, str(ROOT / d))
_argv, sys.argv = sys.argv, [sys.argv[0]]
import build_transfer as BT  # noqa: E402
import run_perturb as RP  # noqa: E402
import run_transfer as RT  # noqa: E402
sys.argv = _argv
from routepit.adapters.pilot import ASSUMPTIONS  # noqa: E402
from routepit.compilation import llm_compiler as LC  # noqa: E402
from routepit.v2.contract_v2 import ContractV2  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.evidence import DocStore  # noqa: E402

CAL = {"SEC": "us_federal", "BLS": "us_federal", "BEA": "us_federal", "FRED": "us_federal",
       "FEDREG": "us_federal", "USDA": "us_federal", "UK_DBT": "uk_england", "UK_ONS": "uk_england"}


def _items(split):
    return [json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines()]


class Split:
    name: str

    def units(self):  # -> list of dict(unit_id, prompt_kw, docs)
        raise NotImplementedError

    def item_unit(self, i) -> str | None:
        raise NotImplementedError


class Pilot(Split):
    name = "pilot"

    def __init__(self):
        self.items = _items("pilot")
        self.store = DocStore(ROOT / "data/raw_documents/manifest.jsonl", ROOT)

    def units(self):
        out = []
        for fam, route in LC.COMPILER_ROUTES:
            _f, _r, recip, _ch, _k = LC.ROUTES[(fam, route)]
            block, _ = LC.docs_block(fam, route)
            out.append({"unit_id": f"{fam}|{route}", "docs": LC.route_docs(fam, route),
                        "prompt_kw": dict(provider=fam, route_desc=LC.ROUTE_DESC[(fam, route)], recipient=recip, anchor_desc=LC.ANCHOR_DESC[fam],
                                          tz="America/New_York", calendar=CAL[fam], docs=block)})
        return out

    def item_unit(self, i):
        return None if i["query"]["route"] == "local_store" else f"{i['family']}|{i['query']['route']}"

    def base(self, i):
        c = from_v1(LC.compile_item_llm(i, {}, "v0"))
        if i["family"] == "FRED":  # anchor as in llm_compiler: 00:00 ET on the vintage / release day
            from datetime import date, datetime
            day = i["record"]["revised_vintage"] if i["query"].get("version") == "revised" else i["record"]["release_day_et"]
            d = date.fromisoformat(day)
            c = c.model_copy(update={"anchor": datetime(d.year, d.month, d.day, tzinfo=ZoneInfo("America/New_York"))})
        return c, i["family"] == "FRED"

    def ctx(self, i):
        return "America/New_York", CAL[i["family"]]

    def assumption(self, i, reg):
        return ASSUMPTIONS.get(i["query"]["route"]) if reg == "practical" else None

    regimes = ("strict", "practical")


class Transfer(Split):
    name = "transfer"
    regimes = ("strict", "practical")

    def __init__(self):
        self.items = _items("transfer")
        self.store = DocStore(ROOT / "data/transfer_documents/manifest.jsonl", ROOT)

    def units(self):
        out = []
        for route, (fam, docs, _ch, recip, desc) in RT.ROUTES.items():
            block = "\n\n".join(f"=== {d} ===\n{RT.doc_text(d)}" for d in docs)
            out.append({"unit_id": route, "docs": docs,
                        "prompt_kw": dict(provider=fam, route_desc=desc, recipient=recip, anchor_desc=RT.ANCHOR[fam], tz=str(RT.TZ[fam]),
                                          calendar=CAL[fam], docs=block)})
        return out

    def item_unit(self, i):
        return i["query"]["route"]

    def base(self, i):
        return from_v1(RT.build_contract(i, RT.null_tv(i), [], "v2-base")), False

    def ctx(self, i):
        return str(RT.TZ[i["family"]]), CAL[i["family"]]

    def assumption(self, i, reg):
        return BT.assumption_for(i) if reg == "practical" else None


class HeldOut(Split):
    """86-item held-out split (four providers in no other split), never run with v2 before ARIS-W1 (D-116).
    Built like Transfer from experiments/heldout/run_heldout.py's route table; Eurostat uses a weekends-only calendar."""
    name = "heldout"
    regimes = ("strict", "practical")
    CALS = {"TREASURY_TIC": "us_federal", "CENSUS": "us_federal", "EUROSTAT": None, "ALPHAVANTAGE": "us_federal"}

    def __init__(self):
        sys.path.insert(0, str(ROOT / "experiments/heldout"))
        _a, sys.argv = sys.argv, [sys.argv[0]]
        import run_heldout as RH
        from build_heldout import assumption_for
        sys.argv = _a
        self.RH, self._asm = RH, assumption_for
        self.items = _items("heldout")
        self.store = DocStore(ROOT / "data/heldout_documents/manifest.jsonl", ROOT)

    def tz(self, fam):
        return "Europe/Luxembourg" if fam == "EUROSTAT" else "America/New_York"

    def units(self):
        out = []
        for route, (fam, docs, _ch, recip, desc) in self.RH.ROUTES.items():
            block = "\n\n".join(f"=== {d} ===\n{self.RH.doc_text(d)}" for d in docs)
            out.append({"unit_id": route, "docs": docs,
                        "prompt_kw": dict(provider=fam, route_desc=desc, recipient=recip, anchor_desc=self.RH.ANCHOR[fam], tz=self.tz(fam),
                                          calendar=self.CALS[fam] or "weekends only", docs=block)})
        return out

    def item_unit(self, i):
        return i["query"]["route"]

    def base(self, i):
        return from_v1(self.RH.build_contract(i, {"state": "unknown", "unknown_reason": "null contract"}, [], "v2-base")), False

    def ctx(self, i):
        return self.tz(i["family"]), self.CALS[i["family"]]

    def assumption(self, i, reg):
        return self._asm(i) if reg == "practical" else None


class Perturb(Split):
    regimes = ("doc",)

    def __init__(self, name):
        self.name = name
        self.items = _items(name)
        self.meta = json.loads((ROOT / f"benchmarks/{name}/templates.json").read_text(encoding="utf-8"))
        self.docs = {p.stem: p.read_text(encoding="utf-8").strip() for p in (ROOT / f"benchmarks/{name}/docs").glob("*.txt")}
        self.store = DocStore.from_texts(self.docs)
        self.tmpl = {i["doc_id"]: i["template"] for i in self.items}

    def units(self):
        out = []
        for doc_id in sorted(self.docs):
            m = self.meta[self.tmpl[doc_id]]
            out.append({"unit_id": doc_id, "docs": [doc_id],
                        "prompt_kw": dict(provider=m["provider"], route_desc=m["route_desc"], recipient=m["recipient"], anchor_desc=m["anchor_desc"],
                                          tz="America/New_York", calendar="none (weekends only)", docs=f"=== {doc_id} ===\n{self.docs[doc_id]}")})
        return out

    def item_unit(self, i):
        return i["doc_id"]

    def base(self, i):
        RP.B, RP.META = ROOT / f"benchmarks/{self.name}", self.meta
        c = from_v1(RP.contract(i, {"state": "unknown", "unknown_reason": "base"}, [], "v2-base"))
        return c.model_copy(update={"anchor": RP.anchor_of(i)}), False  # anchor as in run_perturb (record metadata)

    def ctx(self, i):
        return "America/New_York", None

    def assumption(self, i, reg):
        return None


class Modality(Split):
    name = "modality"
    regimes = ("doc",)

    def __init__(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_modality as BM
        self.T = {t["tid"]: t for t in BM.TEMPLATES}
        self.items = _items("modality")
        self.docs = {p.stem: p.read_text(encoding="utf-8").strip() for p in (ROOT / "benchmarks/modality/docs").glob("*.txt")}
        self.store = DocStore.from_texts(self.docs)

    def units(self):
        out = []
        for doc_id in sorted(self.docs):
            t = self.T[doc_id.split("__")[0]]
            out.append({"unit_id": doc_id, "docs": [doc_id],
                        "prompt_kw": dict(provider=t["provider"], route_desc=t["route_desc"], recipient=t["recipient"],
                                          anchor_desc="00:00 local time on the record's release date", tz=t["tz"], calendar="none (weekends only)",
                                          docs=f"=== {doc_id} ===\n{self.docs[doc_id]}")})
        return out

    def item_unit(self, i):
        return i["doc_id"]

    def base(self, i):
        from datetime import date, datetime
        t = self.T[i["template"]]
        d = date.fromisoformat(i["record"]["release_date"])
        a = datetime(d.year, d.month, d.day, tzinfo=ZoneInfo(t["tz"]))
        return ContractV2.model_validate({"record_id": i["record"]["record_id"], "anchor": a, "compiled_by": "v2-base",
                                          "routes": [{"route_id": t["route"], "provider": t["provider"], "channel": t["channel"],
                                                      "recipients": {"kind": "listed", "values": [t["recipient"]]},
                                                      "possession": {"modality": "none", "unknown_reason": "base"}}]}), False

    def ctx(self, i):
        return self.T[i["template"]]["tz"], None

    def assumption(self, i, reg):
        return None


def get(name):
    if name == "routepit_hard":  # ROADMAP_V4 P0.4d: locked split; scoring it is C3 only
        import hard_split
        return hard_split.Hard()
    return {"pilot": Pilot, "transfer": Transfer, "modality": Modality, "heldout": HeldOut}.get(name, lambda: Perturb(name))() if name not in ("perturb", "perturb2") else Perturb(name)
