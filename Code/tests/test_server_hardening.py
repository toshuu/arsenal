from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient

from batch.server import Settings, create_app
from batch.voice_registry import enforce_limit


class FakeStream:
    def __init__(self) -> None:
        self.last_truncated_rows: list[int] = []

    def _text_ids(self, text: str) -> list[int]:
        return list(range(max(1, len(text.split()))))

    def _text_chunks(self, text: str) -> list[str]:
        return [text]


class FakeEngine:
    def __init__(self) -> None:
        self.ready = True
        self.prewarm_ms = 0.0
        self.profiles = {"v1": __file__}
        self.voice_refs = {"default": __file__}
        self.max_voice_entries = 64
        self._stream = FakeStream()

    def load(self) -> None:
        self.ready = True

    def has_profile(self, profile_id: str) -> bool:
        return True

    def _stream_for(self, profile_id: str | None) -> FakeStream:
        return self._stream

    def _mode_stream(self, profile_id: str | None, mode: str) -> FakeStream:
        return self._stream

    def chunks_for(self, text: str, profile_id: str | None = None) -> list[str]:
        return [text]

    def synthesize(self, texts, max_frames=None, stop=None, profile_id=None, **kwargs):
        out = []
        on_chunk = kwargs.get("on_chunk")
        for row, _text in enumerate(texts):
            arr = np.zeros(480, dtype=np.float32)
            if on_chunk is not None:
                on_chunk(row, arr, 0.0)
            out.append(arr)
        return out


def _client() -> TestClient:
    engine = FakeEngine()
    app = create_app(engine=engine, settings=Settings(), start_engine=True)
    return TestClient(app)


def test_call_mode_without_max_frames_returns_audio() -> None:
    with _client() as client:
        response = client.post("/tts?mode=call", json={"text": "Hello there."})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/wav")


def test_call_stream_without_max_frames_returns_audio() -> None:
    with _client() as client:
        response = client.post("/tts/stream?mode=call", json={"text": "Hello there."})
    assert response.status_code == 200
    assert len(response.content) > 0


def test_health_has_build_and_assets() -> None:
    with _client() as client:
        response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["ready"] is True
    assert data["version"]
    assert data["assets"]["normalize_ok"] is True
    assert data["assets"]["transliteration_ok"] is True


def test_admin_reload_is_hidden_without_token() -> None:
    with _client() as client:
        response = client.post("/admin/reload")
    assert response.status_code == 404


def test_registry_limit_is_deterministic() -> None:
    data = {
        "version": 1,
        "profiles": {f"p{i}": f"/p/{i}.pt" for i in range(10)},
        "refs": {f"r{i}": f"/r/{i}.wav" for i in range(10)},
    }
    limited = enforce_limit(data, 5)
    assert len(limited["profiles"]) + len(limited["refs"]) == 5
    assert list(limited["profiles"]) == ["p0", "p1", "p2", "p3", "p4"]
