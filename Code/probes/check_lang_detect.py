"""Check raw-input language detection and the manual language override."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from batch.server import Settings, create_app  # noqa: E402
from batch.text_normalize import detect_lang, resolve_lang  # noqa: E402


class CaptureEngine:
    ready = True
    seen: list[str] = []

    def has_profile(self, profile_id):
        return False

    def chunks_for(self, text, profile_id=None):
        return [text]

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
    CaptureEngine.seen = []
    settings = Settings(max_batch=8, max_queue=16, timeout_s=5)
    app = create_app(engine=CaptureEngine(), settings=settings, start_engine=False)
    client = TestClient(app)

    mixed = "पुणे में Mr. Sharma आया"
    auto = client.post("/tts", json={"text": mixed})
    auto_text = CaptureEngine.seen[-1] if auto.status_code == 200 else ""

    forced_en = client.post("/tts", json={"text": mixed, "lang": "en"})
    en_text = CaptureEngine.seen[-1] if forced_en.status_code == 200 else ""

    forced_hi = client.post("/tts", json={"text": mixed, "lang": "hi"})
    hi_text = CaptureEngine.seen[-1] if forced_hi.status_code == 200 else ""

    english = client.post("/tts", json={"text": "Mr. Sharma came to Pune"})
    en_auto_text = CaptureEngine.seen[-1] if english.status_code == 200 else ""

    stream = client.post("/tts/stream", json={"text": mixed, "lang": "en"})
    stream_ok = stream.status_code == 200 and "Mister" in CaptureEngine.seen[-1]

    batch = client.post(
        "/tts/batch",
        json={"texts": [mixed, "Mr. Sharma came to Pune"], "lang": "en"},
    )
    batch_texts = CaptureEngine.seen[-2:] if batch.status_code == 200 else ["", ""]

    result: dict[str, object] = {
        "unit_detect": detect_lang(mixed, "en") == "hi",
        "unit_override": resolve_lang(mixed, "en", "en") == "en",
        "auto_hi": "मिस्टर" in auto_text,
        "override_en": "Mister" in en_text,
        "override_hi": "मिस्टर" in hi_text,
        "auto_en": "Mister" in en_auto_text,
        "stream_override": stream_ok,
        "batch_override": all("Mister" in text for text in batch_texts),
    }
    result["ok"] = all(value is True for key, value in result.items() if key != "ok")

    out = Path(__file__).resolve().parent / "out" / "check_lang_detect.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({"ok": bool(result["ok"])}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
