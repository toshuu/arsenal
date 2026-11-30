"""Check accent selection in the production server without a GPU."""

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


class CaptureEngine:
    ready = True
    seen: list[str] = []

    def has_profile(self, profile_id):
        return False

    def _stream_for(self, profile_id):
        return FakeStream()

    def chunks_for(self, text, profile_id=None):
        return [text]

    def batch_key(self, text, profile_id=None):
        return len(text.split())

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
        type(self).seen.append(texts[0])
        if on_chunk is not None:
            for row, _ in enumerate(texts):
                on_chunk(row, np.zeros(2400, dtype=np.float32), 0.0)
        return [np.zeros(2400, dtype=np.float32) for _ in texts]


def main() -> int:
    os.environ["ARSENAL_TEXT_LANG"] = "en"
    os.environ["ARSENAL_ACCENT"] = "none"
    CaptureEngine.seen = []
    settings = Settings(max_batch=8, max_queue=16, timeout_s=5)
    app = create_app(engine=CaptureEngine(), settings=settings, start_engine=False)
    client = TestClient(app)
    text = "Looking for an office in Mumbai."

    plain = client.post("/tts", json={"text": text})
    plain_text = CaptureEngine.seen[-1] if plain.status_code == 200 else ""

    full = client.post("/tts", json={"text": text, "accent": "indian-accent"})
    full_text = CaptureEngine.seen[-1] if full.status_code == 200 else ""

    hybrid = client.post("/tts", json={"text": text, "accent": "indian-accent-hybrid"})
    hybrid_text = CaptureEngine.seen[-1] if hybrid.status_code == 200 else ""

    bad = client.post("/tts", json={"text": text, "accent": "bad"})

    stream = client.post("/tts/stream", json={"text": text, "accent": "indian-accent"})
    stream_text = CaptureEngine.seen[-1] if stream.status_code == 200 else ""

    batch = client.post(
        "/tts/batch",
        json={"texts": [text, text], "accent": "indian-accent"},
    )
    batch_texts = CaptureEngine.seen[-2:] if batch.status_code == 200 else ["", ""]

    with client.websocket_connect("/ws/tts") as ws:
        ws.send_json({"type": "start", "accent": "indian-accent"})
        ws.receive_json()
        ws.send_json({"type": "text", "text": text})
        ws.receive_json()
        ws.receive_bytes()
        ws.receive_json()
        ws.receive_json()
        ws_text = CaptureEngine.seen[-1]
        ws.send_json({"type": "cancel"})
        ws.receive_json()

    with client.websocket_connect("/ws/tts") as ws:
        ws.send_json({"type": "start", "accent": "bad"})
        ws_error = ws.receive_json()
        ws.send_json({"type": "cancel"})

    result: dict[str, object] = {
        "always_on": "मुंबई" in plain_text and "office" in plain_text,
        "accent_full": "ऑफिस" in full_text and "लुकिंग" in full_text,
        "accent_hybrid": "ऑफिस" in hybrid_text and hybrid_text.startswith("Looking"),
        "bad_rejected": bad.status_code == 422,
        "stream_override": "ऑफिस" in stream_text,
        "batch_override": all("ऑफिस" in item for item in batch_texts),
        "ws_override": "ऑफिस" in ws_text,
        "ws_bad_rejected": ws_error.get("detail") == "unsupported accent",
    }
    result["ok"] = all(value is True for key, value in result.items() if key != "ok")

    out = Path(__file__).resolve().parent / "out" / "check_server_accent.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"ok": bool(result["ok"])}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
