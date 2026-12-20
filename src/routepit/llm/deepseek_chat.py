"""One-shot chat calls to the DeepSeek API (D2, approved D-041), same interface as codex_chat.Codex.

Key only from the DEEPSEEK_API_KEY environment variable, never logged or echoed. Hard call cap, shared disk cache,
loud failure on empty output or a truncated reply (finish_reason 'length'). deepseek-flash spends tokens on reasoning,
so max_tokens is large (memory rule). Token usage is cached with each reply for the D3 cost table."""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request

from routepit.llm.codex_chat import CACHE, PREAMBLE, BudgetExceeded

URL = "https://api.deepseek.com/chat/completions"


class DeepSeek:
    def __init__(self, max_calls: int, model: str = "deepseek-flash", max_tokens: int = 16000, timeout_s: int = 900):
        self.max_calls, self.model, self.max_tokens, self.timeout_s = max_calls, model, max_tokens, timeout_s
        self.live, self.hits, self._lock = 0, 0, threading.Lock()
        self.effort = f"deepseek max_tokens={max_tokens}"
        self.tokens = {"prompt": 0, "completion": 0}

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
        api_key = os.environ.get("DEEPSEEK_API_KEY", "")
        if not api_key:
            raise RuntimeError("DEEPSEEK_API_KEY is not set in the environment")
        body = json.dumps({"model": self.model, "max_tokens": self.max_tokens,
                           "messages": [{"role": "user", "content": PREAMBLE + prompt}]}).encode("utf-8")
        req = urllib.request.Request(URL, data=body, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                d = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"DeepSeek HTTP {e.code}") from None  # never echo headers or the key
        ch = d["choices"][0]
        u = d.get("usage") or {}
        text = (ch["message"].get("content") or "").strip()
        if ch.get("finish_reason") == "length":
            raise RuntimeError(f"DeepSeek reply truncated at max_tokens={self.max_tokens}")
        if not text:
            raise RuntimeError("empty model output")
        with self._lock:
            self.tokens["prompt"] += u.get("prompt_tokens", 0)
            self.tokens["completion"] += u.get("completion_tokens", 0)
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": self.model, "effort": self.effort, "prompt": prompt, "response": text,
                                    "usage": u, "time": time.time()}, ensure_ascii=False), encoding="utf-8")
        return text

    def summary(self) -> dict:
        return {"model": self.model, "effort": self.effort, "max_calls": self.max_calls, "live_calls": self.live,
                "cache_hits": self.hits, "tokens": self.tokens}
