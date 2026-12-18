"""One-shot chat calls through the local Codex CLI (`codex exec`), with a hard call budget and a disk cache.

No API keys: calls use the ChatGPT-plan Codex quota (decision_log D-011). Each call is a read-only, ephemeral
`codex exec` in an empty temp dir. Cached by sha256(model, effort, prompt) under experiments/llm_cache/ (gitignored),
so re-running a stage costs nothing. Empty output raises: never record a blank reply as an answer.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CACHE = ROOT / "experiments" / "llm_cache"
MODEL, EFFORT = "gpt-6-luna", "low"
PREAMBLE = ("You are used as a plain text-completion API inside an evaluation harness. Do not run commands, "
            "do not read or write files, do not use tools. Reply with only the requested output.\n\n")


class BudgetExceeded(RuntimeError):
    pass


class UsageLimit(RuntimeError):
    pass


def _codex_bin() -> str:
    if os.environ.get("CODEX_BIN"):
        return os.environ["CODEX_BIN"]
    # WindowsApps cannot be listed, so ask the package manager where the Codex app lives.
    loc = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                          "(Get-AppxPackage OpenAI.Codex | Sort-Object Version | Select-Object -Last 1).InstallLocation"],
                         capture_output=True, text=True).stdout.strip()
    exe = Path(loc) / "app" / "resources" / "codex.exe"
    if not loc or not exe.exists():
        raise FileNotFoundError("codex.exe not found; set CODEX_BIN")
    os.environ["CODEX_BIN"] = str(exe)
    return str(exe)


class Codex:
    def __init__(self, max_calls: int, model: str = MODEL, effort: str = EFFORT, timeout_s: int = 600):
        self.max_calls, self.model, self.effort, self.timeout_s = max_calls, model, effort, timeout_s
        self.live, self.hits, self._lock = 0, 0, threading.Lock()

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
        text = self._run(PREAMBLE + prompt)
        if not text.strip():
            raise RuntimeError("empty model output")
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": self.model, "effort": self.effort, "prompt": prompt, "response": text,
                                    "time": time.time()}, ensure_ascii=False), encoding="utf-8")
        return text

    def _run(self, prompt: str) -> str:
        with tempfile.TemporaryDirectory(prefix="routepit_codex_") as tmp:
            out = Path(tmp) / "last.txt"
            cmd = [_codex_bin(), "exec", "-m", self.model, "-c", f"model_reasoning_effort={self.effort}",
                   "--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config",
                   "-C", tmp, "-o", str(out), "-"]
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=self.timeout_s)
            log = (proc.stdout or "") + (proc.stderr or "")
            if "usage limit" in log.lower():
                raise UsageLimit(log.strip().splitlines()[-1])
            text = out.read_text(encoding="utf-8").strip() if out.exists() else ""
            if proc.returncode != 0 and not text:
                raise RuntimeError(f"codex exec failed ({proc.returncode}): {log[-800:]}")
            return text

    def summary(self) -> dict:
        return {"model": self.model, "effort": self.effort, "max_calls": self.max_calls,
                "live_calls": self.live, "cache_hits": self.hits}


def parse_json(text: str) -> dict:
    """Parse the first JSON object in a reply (tolerates ``` fences). Raises on failure."""
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1].rsplit("```", 1)[0]
    i, j = s.find("{"), s.rfind("}")
    if i < 0 or j < i:
        raise ValueError(f"no JSON object in reply: {text[:200]!r}")
    return json.loads(s[i:j + 1])
