import json
from pathlib import Path

from routepit.compilation.rule_compiler import compile_item

ITEMS = [json.loads(l) for l in (Path(__file__).parents[1] / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]


def test_compiles_every_item_with_queried_route():
    for i in ITEMS:
        c = compile_item(i)
        assert any(a.route.endpoint == i["query"]["route"] for a in c.access), i["id"]
        assert c.provenance.label_status == "model_output"


def test_sec_website_never_exact():  # SEC records no website timestamp; the compiler must not invent one
    for i in ITEMS:
        if i["query"]["route"] == "sec_website":
            a = compile_item(i).access[0]
            assert a.route_availability.state in ("typical", "unknown")
