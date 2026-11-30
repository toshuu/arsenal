"""Read and write the persistent voice registry.

The registry is a small JSON file on a Modal Volume. It lets the serving
process discover new voices without a code change. The image defaults remain in
``ARSENAL_VOICE_PROFILES`` and ``ARSENAL_VOICE_REFS`` for backward
compatibility.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

VOICE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


def registry_path() -> Path:
    return Path(os.getenv("ARSENAL_VOICE_REGISTRY", "/cache/voice_registry.json"))


def max_entries() -> int:
    return max(1, int(os.getenv("ARSENAL_MAX_VOICE_ENTRIES", "64")))


def _clean_map(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    out: dict[str, str] = {}
    for name, path in value.items():
        if isinstance(name, str) and isinstance(path, str) and name and path:
            out[name] = path
    return out


def load_registry(path: Path | None = None) -> dict[str, Any]:
    target = Path(path) if path is not None else registry_path()
    if not target.exists():
        return {"version": 1, "profiles": {}, "refs": {}}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"version": 1, "profiles": {}, "refs": {}}
    return {
        "version": int(data.get("version", 1)),
        "profiles": _clean_map(data.get("profiles")),
        "refs": _clean_map(data.get("refs")),
    }


def write_registry(data: dict[str, Any], path: Path | None = None) -> Path:
    target = Path(path) if path is not None else registry_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": int(data.get("version", 1)),
        "profiles": _clean_map(data.get("profiles")),
        "refs": _clean_map(data.get("refs")),
    }
    fd, tmp = tempfile.mkstemp(prefix=target.name, dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, target)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
    return target


def enforce_limit(data: dict[str, Any], limit: int | None = None) -> dict[str, Any]:
    """Keep a deterministic subset so the GPU cache has a hard upper bound."""
    cap = max_entries() if limit is None else max(1, int(limit))
    profiles = data.get("profiles", {})
    refs = data.get("refs", {})
    if len(profiles) + len(refs) <= cap:
        return data
    keep_profiles = min(len(profiles), cap)
    kept = {
        "version": data.get("version", 1),
        "profiles": {key: profiles[key] for key in sorted(profiles)[:keep_profiles]},
        "refs": {},
    }
    remaining = cap - keep_profiles
    kept["refs"] = {key: refs[key] for key in sorted(refs)[:remaining]}
    return kept
