"""Container-side helpers for adding voices and syncing assets."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from batch.voice_registry import VOICE_ID_RE, load_registry, max_entries, write_registry


def add_voice(
    voice_id: str,
    wav_bytes: bytes,
    suffix: str = ".wav",
    kind: str = "profile",
    root: str | Path = "/cache",
) -> dict:
    if not VOICE_ID_RE.match(voice_id or ""):
        raise ValueError("invalid voice id")
    if kind not in ("profile", "ref"):
        raise ValueError("kind must be profile or ref")
    if not suffix.lower().startswith("."):
        suffix = ".wav"
    root = Path(root)
    incoming = root / "incoming"
    incoming.mkdir(parents=True, exist_ok=True)
    suffix = suffix.lower()
    if suffix not in (".wav", ".flac", ".mp3", ".ogg", ".m4a"):
        suffix = ".wav"
    source = incoming / f"{voice_id}{suffix}"
    source.write_bytes(wav_bytes)

    registry = load_registry(root / "voice_registry.json")
    if kind == "profile":
        target = root / "profiles" / f"{voice_id}.pt"
        target.parent.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ)
        env.setdefault("ARSENAL_MODEL_DIR", "/root/arsenal/Code/model")
        subprocess.run(
            [
                "python",
                "Code/batch/build_voice_profiles.py",
                str(target.parent),
                f"{voice_id}={source}",
            ],
            cwd="/root/arsenal",
            env=env,
            check=True,
        )
        registry["profiles"][voice_id] = str(target)
    else:
        target = root / "voices" / f"{voice_id}{suffix}"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        registry["refs"][voice_id] = str(target)

    if len(registry["profiles"]) + len(registry["refs"]) > max_entries():
        raise ValueError("voice registry is full")
    write_registry(registry, root / "voice_registry.json")
    return {
        "id": voice_id,
        "kind": kind,
        "path": str(target),
        "profiles": len(registry["profiles"]),
        "refs": len(registry["refs"]),
    }


def sync_assets(
    normalize_bytes: bytes | None = None,
    translit_files: dict[str, bytes] | None = None,
    root: str | Path = "/cache",
) -> dict:
    root = Path(root)
    written: list[str] = []
    if normalize_bytes is not None:
        target = root / "assets" / "normalize_tables.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp")
        tmp.write_bytes(normalize_bytes)
        os.replace(tmp, target)
        written.append(str(target))
    for name, data in (translit_files or {}).items():
        safe = Path(name).name
        target = root / "assets" / "transliteration" / safe
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, target)
        written.append(str(target))
    return {"written": written}
