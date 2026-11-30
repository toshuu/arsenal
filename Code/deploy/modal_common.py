"""Shared Modal image, volume, and environment for T4 and L4 apps."""

from __future__ import annotations

import modal

CODE_DIR = "/root/arsenal/Code"
CACHE_DIR = "/cache"
PROFILES = f"{CACHE_DIR}/profiles"
VOICE_CACHE = f"{CACHE_DIR}/voice_cache"
VOICES_DIR = f"{CACHE_DIR}/voices"
ASSETS_DIR = f"{CACHE_DIR}/assets"
REGISTRY = f"{CACHE_DIR}/voice_registry.json"
BUILD_VERSION = "2026-11-30-stable-1"

_deps = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libsndfile1")
    .pip_install(
        "pocket-tts==4.0.1",
        "indic-numtowords==1.1.0",
        "num2words>=0.5.13",
        "cmudict==1.1.3",
        "fastapi>=0.100",
        "uvicorn[standard]>=0.13",
        "httpx",
        "websockets",
    )
)

_base = _deps.add_local_dir(
    "Code/batch", remote_path=f"{CODE_DIR}/batch"
).add_local_dir("Code/model", remote_path=f"{CODE_DIR}/model")

serve_image = _base
dev_image = (
    _deps.pip_install("torchao>=0.10")
    .add_local_dir("Code/batch", remote_path=f"{CODE_DIR}/batch")
    .add_local_dir("Code/model", remote_path=f"{CODE_DIR}/model")
    .add_local_dir("Code/probes", remote_path=f"{CODE_DIR}/probes")
)

cache = modal.Volume.from_name("arsenal-tts-cache", create_if_missing=True)

common_env = {
    "PYTHONUNBUFFERED": "1",
    "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
    "ARSENAL_BUILD_VERSION": BUILD_VERSION,
    "ARSENAL_MODEL_DIR": f"{CODE_DIR}/model",
    "ARSENAL_VOICE_CACHE": VOICE_CACHE,
    "ARSENAL_VOICE_PROFILE": f"{PROFILES}/v1.pt",
    "ARSENAL_VOICE_PROFILES": f"v1={PROFILES}/v1.pt;v2={PROFILES}/v2.pt",
    "ARSENAL_VOICE_REGISTRY": REGISTRY,
    "ARSENAL_VOICES_DIR": VOICES_DIR,
    "ARSENAL_MAX_VOICE_ENTRIES": "64",
    "ARSENAL_NORMALIZE_TABLES": f"{ASSETS_DIR}/normalize_tables.json",
    "ARSENAL_TRANSIT_DATA": f"{ASSETS_DIR}/transliteration",
    "ARSENAL_MAX_BATCH": "2048",
    "ARSENAL_MAX_ROWS": "2048",
    "ARSENAL_MAX_QUEUE": "16384",
    "ARSENAL_MAX_FRAMES": "192",
    "ARSENAL_MAX_TOKENS": "120",
    "ARSENAL_VOICE_SECONDS": "4.0",
    "ARSENAL_ACCENT": "none",
    "ARSENAL_BATCH_WINDOW_MS": "150",
    "ARSENAL_BATCH_TARGET": "2048",
    "ARSENAL_CALL_STREAM_MODE": "sentence",
    "ARSENAL_CALL_FIRST_QUIET_MS": "50",
    "ARSENAL_CALL_FIRST_HARD_CAP_MS": "300",
    "ARSENAL_CALL_FIRST_GRACE_MS": "20",
    "ARSENAL_CALL_FIRST_MAX_BATCH": "2048",
    "ARSENAL_CALL_FIRST_SUB_BATCH": "2048",
    "ARSENAL_CALL_FIRST_MAX_FRAMES": "24",
    "ARSENAL_PREWARM": "1",
    "ARSENAL_PREWARM_B": "192",
    "ARSENAL_TIMELINE": "0",
    "ARSENAL_DEBUG": "0",
    "ARSENAL_SHUTDOWN_DRAIN_S": "20",
}
