"""One-shot chat calls to a local Ollama model (second model family, D-032), same interface as codex_chat.Codex.

Local, no API keys. Hard call cap, disk cache keyed by (model, options, prompt), loud failure on empty output or on a
prompt that fills the context window (Ollama truncates silently otherwise).
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
import urllib.request

from routepit.llm.codex_chat import CACHE, PREAMBLE, BudgetExceeded

URL = "http://localhost:11434/api/chat"


class Ollama:
    def __init__(self, max_calls: int, model: str = "qwen3:8b", num_ctx: int = 16384, think: bool = False,
                 timeout_s: int = 900):
        self.max_calls, self.model, self.num_ctx, self.think, self.timeout_s = max_calls, model, num_ctx, think, timeout_s
        self.live, self.hits, self._lock = 0, 0, threading.Lock()
        self.effort = f"ollama num_ctx={num_ctx} think={think}"
        self.max_prompt_tokens = 0

    def ask(self, prompt: str) -> str:
        key = hashlib.sha256(json.dumps([self.model, self.effort, prompt]).encode("utf-8")).hexdigest()
        path = CACHE / f"{key}.json"
        if path.exists():
            with self._lock:
                self.hits += 1
            return json.loads(path.read_text(encoding="utf-8"))["response"]
        with self._lock:
            if self.live >= self.max_calls:
                raise BudgetExceeded(f"hard cap of {self.max_calls} live calls reached")
            self.live += 1
        body = {"model": self.model, "stream": False, "think": self.think,
                "options": {"num_ctx": self.num_ctx, "num_predict": 4096},
                "messages": [{"role": "user", "content": PREAMBLE + prompt}]}
        req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
        with self._lock:  # one request at a time on a single laptop GPU
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                out = json.loads(r.read().decode("utf-8"))
        n_in, n_out = out.get("prompt_eval_count", 0), out.get("eval_count", 0)
        self.max_prompt_tokens = max(self.max_prompt_tokens, n_in)
        if n_in + n_out >= self.num_ctx - 8:
            raise RuntimeError(f"context window full ({n_in}+{n_out} of {self.num_ctx}); prompt was truncated")
        text = out["message"]["content"].strip()
        if not text:
            raise RuntimeError("empty model output")
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": self.model, "effort": self.effort, "prompt": prompt, "response": text,
                                    "prompt_tokens": n_in, "time": time.time()}, ensure_ascii=False), encoding="utf-8")
        return text

    def summary(self) -> dict:
        return {"model": self.model, "effort": self.effort, "max_calls": self.max_calls, "live_calls": self.live,
                "cache_hits": self.hits, "max_prompt_tokens": self.max_prompt_tokens}


def make_client(max_calls: int, model: str | None):
    """None -> the frozen Codex default (gpt-6-luna, low); 'ollama:<name>' -> local Ollama model."""
    if not model:
        from routepit.llm.codex_chat import Codex
        return Codex(max_calls=max_calls)
    if model.startswith("deepseek:"):
        from routepit.llm.deepseek_chat import DeepSeek
        return DeepSeek(max_calls=max_calls, model=model.split(":", 1)[1])
    if model.startswith("ollama:"):
        return Ollama(max_calls=max_calls, model=model.split(":", 1)[1])
    raise ValueError(f"unknown model spec {model!r}")


def tag(model: str | None) -> str:
    return "" if not model else "_" + model.split(":", 1)[1].replace(":", "-").replace(".", "")
