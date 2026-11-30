"""Check reference voice and conditioned profile selection in the serving layer."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from batch.server import Settings, create_app  # noqa: E402


class FakeStream:
    def _fits_frame_budget(self, text, limit=None):
        return True

    def _text_chunks(self, text):
        return [text]


class FakeEngine:
    ready = True
    profiles = {"v1": "/tmp/v1.pt"}
    voice_refs = {"alba": "/tmp/alba.wav"}
    seen: list[str | None] = []

    def has_profile(self, profile_id):
        text = str(profile_id)
        if text.startswith("ref:"):
            return text[4:] in self.voice_refs
        return text in self.profiles

    def _stream_for(self, profile_id):
        return FakeStream()

    def chunks_for(self, text, profile_id=None):
        return [text]

    def batch_key(self, text, profile_id=None):
        return None

    def synthesize(
        self,
        texts,
        max_frames=None,
        stop=None,
        profile_id=None,
        profile_ids=None,
        on_chunk=None,
        on_stage=None,
    ):
        type(self).seen.append(profile_id)
        if on_chunk is not None:
            for row, _ in enumerate(texts):
                on_chunk(row, np.zeros(2400, dtype=np.float32), 0.0)
        return [np.zeros(2400, dtype=np.float32) for _ in texts]


def main() -> int:
    os.environ["ARSENAL_TEXT_LANG"] = "en"
    os.environ["ARSENAL_ACCENT"] = "none"
    FakeEngine.seen = []
    settings = Settings(max_batch=8, max_queue=16, timeout_s=5)
    app = create_app(engine=FakeEngine(), settings=settings, start_engine=False)
    client = TestClient(app)

    profile = client.post(
        "/tts", json={"text": "Hi.", "voice_profile": "v1"}
    )
    profile_id = FakeEngine.seen[-1] if profile.status_code == 200 else None

    ref = client.post("/tts", json={"text": "Hi.", "voice": "alba"})
    ref_id = FakeEngine.seen[-1] if ref.status_code == 200 else None

    both = client.post(
        "/tts", json={"text": "Hi.", "voice": "alba", "voice_profile": "v1"}
    )
    both_id = FakeEngine.seen[-1] if both.status_code == 200 else None

    bad = client.post("/tts", json={"text": "Hi.", "voice": "missing"})

    batch = client.post(
        "/tts/batch", json={"texts": ["Hi.", "Hello."], "voice": "alba"}
    )
    batch_id = FakeEngine.seen[-1] if batch.status_code == 200 else None

    with client.websocket_connect("/ws/tts") as ws:
        ws.send_json({"type": "start", "voice": "alba"})
        ws.receive_json()
        ws.send_json({"type": "text", "text": "Hi."})
        ws.receive_json()
        ws.receive_bytes()
        ws.receive_json()
        ws.receive_json()
        ws_id = FakeEngine.seen[-1]
        ws.send_json({"type": "cancel"})
        ws.receive_json()

    metrics = client.get("/metrics").json()
    result: dict[str, object] = {
        "profile_ok": profile_id == "v1",
        "ref_ok": ref_id == "ref:alba",
        "profile_wins": both_id == "v1",
        "bad_rejected": bad.status_code == 400,
        "batch_ref_ok": batch_id == "ref:alba",
        "ws_ref_ok": ws_id == "ref:alba",
        "metrics_lists": (
            "v1" in metrics["voice_profiles"] and "alba" in metrics["voice_refs"]
        ),
    }
    result["ok"] = all(value is True for key, value in result.items() if key != "ok")

    out = Path(__file__).resolve().parent / "out" / "check_voice_options.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"ok": bool(result["ok"])}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
