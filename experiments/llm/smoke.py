"""L0 smoke test (cap 2): does gpt-6-luna answer through codex exec and give parseable JSON?"""
import json
from routepit.llm.codex_chat import Codex, parse_json

cx = Codex(max_calls=2)
r = cx.ask('Return exactly this JSON and nothing else: {"ok": true, "n": 3}')
print(repr(r), parse_json(r), json.dumps(cx.summary()))
