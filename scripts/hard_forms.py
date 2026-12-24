"""Shared pieces of the RoutePIT-Hard forms and importers: choices, page style, file helpers."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARD = ROOT / "benchmarks/routepit_hard"
DOCS = ROOT / "data/hard_documents"
FORMS = ROOT / "human_tasks"
LABELS = ["AVAILABLE", "UNAVAILABLE", "UNRESOLVED"]
# form code -> words shown on the forms (codes are the compiler's values except RECIPIENT_VALUE)
RECIPIENTS = {"public": "General public", "registered_api_user": "Registered API user", "subscriber": "Subscriber",
              "authorised_prerelease": "Approved early (pre-release) recipient", "internal_process": "Own organisation's internal process"}
RECIPIENT_VALUE = {k: k for k in RECIPIENTS} | {"internal_process": "internal_system"}
PURPOSES = {"research_backtest": "Research or backtest", "trading_decision": "Trading decision",
            "publication": "Publication", "internal_review": "Internal review"}
DOMAINS = {"finance_statistics": "Financial disclosures and official statistics", "science_repositories": "Scientific data repositories",
           "weather_environment": "Weather and environmental data", "public_sector": "Public-sector registries, gazettes, procurement",
           "data_distribution": "Software / API data distribution"}
KINDS = {"explicit": "explicit (the documentation says it)", "assumption": "assumption (rests on a stated assumption)",
         "interpretation": "interpretation (a reading the text does not state outright)"}

CSS = """*{box-sizing:border-box}
body{margin:0;font:14px/1.5 "Segoe UI",Arial,sans-serif;background:#f7f7f5;color:#1d1d1f}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #e3e3e0;padding:10px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
main{max-width:900px;margin:0 auto;padding:20px}
h2{font-size:17px;margin:22px 0 8px}
.card{background:#fff;border:1px solid #e3e3e0;border-radius:10px;padding:14px 16px;margin-bottom:12px}
.card.done{border-left:4px solid #1f8a4c}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:8px 12px}
.wide{grid-column:1/-1}
label{font-size:12px;color:#6b6b70;display:block}
label.opt{display:inline-block;margin-right:14px;color:#1d1d1f;font-size:13px}
select,input[type=text],input[type=date],input[type=datetime-local],textarea{width:100%;padding:5px 7px;border:1px solid #e3e3e0;border-radius:6px;font:inherit;background:#fff}
textarea{min-height:52px;resize:vertical}
button{border:1px solid #e3e3e0;background:#fff;padding:6px 12px;border-radius:6px;cursor:pointer;font:inherit}
button.pri{background:#2f5fd0;color:#fff;border-color:#2f5fd0;margin-left:auto}
.del{float:right;color:#b00;border:0;background:none;padding:0;font-size:12px}
.info{background:#eef3fd;border:1px solid #cfdcf7;border-radius:8px;padding:10px 12px;margin:0 0 12px}
.q{font-size:15px;margin:4px 0 8px}
.kv{font-size:12px;color:#6b6b70;margin:4px 0;overflow-wrap:anywhere}
.kv b{color:#1d1d1f;font-weight:600}
table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}
td,th{border:1px solid #e3e3e0;padding:4px 6px;vertical-align:top;text-align:left}"""


def conventions() -> str:
    """The conventions and answer definitions, verbatim from the earlier forms."""
    t = (ROOT / "scripts/human_tasks_template.html").read_text(encoding="utf-8")
    return re.search(r"const CONV = `(.*?)`;", t, re.S).group(1)


def embed(data) -> str:
    return json.dumps(data).replace("</", "<\\/")


def read_jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def write_jsonl(p, rows):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    tmp.replace(p)


def shown_hash(c) -> str:
    """Hash of what an annotator sees, so answers cannot attach to a case that changed afterwards."""
    keys = ("question", "record", "query", "anchor_desc", "route_desc", "route_recipients", "doc_ids", "practical_assumption")
    return hashlib.sha256(json.dumps([c.get(k) for k in keys], sort_keys=True).encode()).hexdigest()[:12]


def disagrees(c) -> bool | None:
    """True/False for two complete annotations; None if fewer than two or any answer is missing."""
    a = c.get("annotations") or []
    if len(a) != 2 or any(x.get(k) not in LABELS for x in a for k in ("strict", "practical")):
        return None
    return any(a[0][k] != a[1][k] for k in ("strict", "practical"))
