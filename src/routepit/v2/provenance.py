"""Provenance stamp for every v2 result file (ROADMAP_V2 A1b, D-040).

Each result records the tracker item, split, whether it is a development number, the schema version, the model and
prompt ids (or "none" for zero-call analyses), the git commit it was produced from, and the SHA-256 of its inputs."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOCKED_SPLITS = {"routepit_hard"}
# Development splits = the existing benchmark folders (D-040); listed from disk so this module names no split.
DEV_SPLITS = {d.name for d in (ROOT / "benchmarks").iterdir() if d.is_dir() and any(d.glob("*.jsonl"))} - LOCKED_SPLITS
SCHEMA_VERSION = "v1"  # bumped when contract_v2 lands


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def stamp(item: str, split: str, inputs: list[str | Path], model: str = "none", prompt_id: str = "none",
          schema_version: str = SCHEMA_VERSION, calls: int = 0) -> dict:
    if split not in DEV_SPLITS | LOCKED_SPLITS:
        raise ValueError(f"unknown split {split!r}")
    paths = [Path(p) if Path(p).is_absolute() else ROOT / p for p in inputs]
    return {
        "tracker_item": item,
        "split": split,
        "number_status": "DEVELOPMENT (D-040)" if split in DEV_SPLITS else "LOCKED TEST",
        "schema_version": schema_version,
        "model": model,
        "prompt_id": prompt_id,
        "model_calls": calls,
        "git_commit": _commit(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inputs": {str(p.relative_to(ROOT)).replace("\\", "/"): _sha(p) for p in paths},
    }


def write_result(path: str | Path, result: dict, provenance: dict) -> None:
    path = Path(path)
    path.write_text(json.dumps({"provenance": provenance, **result}, indent=1), encoding="utf-8")
