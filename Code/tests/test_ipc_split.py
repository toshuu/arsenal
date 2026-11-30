from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import Future
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from batch.ipc import RemoteBatchWorker, WorkerService


class StubJob:
    def __init__(self) -> None:
        self.future: Future = Future()


class StubWorker:
    frames = 9
    active_call_sessions = 0
    depth = 0
    engine = None
    metrics = None

    def submit(self, texts, max_frames, profile_id=None, on_chunk=None, **kwargs):
        job = StubJob()

        def run() -> None:
            for i in range(self.frames):
                arr = np.full(120, (i + 1) / 32.0, dtype=np.float32)
                on_chunk(arr, i * 80.0)
            job.future.set_result(True)

        threading.Thread(target=run, daemon=True).start()
        return job

    def enter_call(self) -> None:
        self.active_call_sessions += 1

    def exit_call(self) -> None:
        self.active_call_sessions = max(0, self.active_call_sessions - 1)

    def reload_config(self) -> None:
        pass


def _run(sock: str, group: int) -> tuple[bytes, int]:
    os.environ["ARSENAL_IPC_FRAME_GROUP"] = str(group)
    worker = StubWorker()
    svc = WorkerService(worker, sock)
    thread = threading.Thread(target=svc.serve_forever, daemon=True)
    thread.start()
    for _ in range(100):
        if os.path.exists(sock):
            break
        time.sleep(0.01)
    proxy = RemoteBatchWorker(sock, metrics=None)
    blobs: list[bytes] = []

    async def go() -> None:
        proxy.enter_call()
        first = proxy.submit(["hello"], 24, on_pcm=blobs.append)
        second = proxy.submit(["again"], 24, on_pcm=blobs.append)
        await asyncio.gather(
            asyncio.wrap_future(first.future), asyncio.wrap_future(second.future)
        )
        proxy.exit_call()

    asyncio.run(asyncio.wait_for(go(), 5.0))
    svc.stop()
    thread.join(timeout=2.0)
    return b"".join(blobs), len(blobs)


class _FakeRemoteWorker:
    depth = 0
    active_call_sessions = 0

    def enter_call(self) -> None:
        pass

    def exit_call(self) -> None:
        pass

    def stop(self, timeout_s: float = 5.0) -> None:
        pass

    def remote_health(self) -> dict:
        return {"ready": True}

    def remote_metrics(self) -> dict:
        return {"metrics": {}}

    def submit(self, texts, max_frames, profile=None, on_pcm=None, **kwargs):
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        if on_pcm is not None:
            on_pcm(b"\x01\x00" * 240)
        loop.call_soon(fut.set_result, True)
        job = StubJob()
        job.future = fut
        return job


def test_remote_ws_sends_chunk_done(monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from batch.server import Settings, create_app

    class _Engine:
        ready = True

    import batch.ipc as ipc_mod

    monkeypatch.setenv("ARSENAL_WORKER_SOCK", "/tmp/does-not-exist.sock")
    monkeypatch.setenv("ARSENAL_DEBUG", "1")
    monkeypatch.setattr(
        ipc_mod, "RemoteBatchWorker", lambda sock, metrics=None: _FakeRemoteWorker()
    )
    app = create_app(_Engine(), Settings(max_frames=192), start_engine=False)
    with TestClient(app) as client:
        with client.websocket_connect("/ws/tts") as ws:
            ws.send_json({"type": "start", "stream_mode": "sentence"})
            assert ws.receive_json()["event"] == "started"
            ws.send_json({"type": "text", "text": "hello", "first_only": True, "max_frames": 24})
            total = 0
            while True:
                message = ws.receive()
                if message.get("bytes"):
                    total += len(message["bytes"])
                    continue
                if "chunk_done" in message.get("text", ""):
                    done = message
                    break
            assert total == 480
            assert "chunk_done" in done["text"]
            assert '"samples":240' in done["text"]


def test_metrics_reset_clears_ws_timings() -> None:
    from batch.server import Metrics

    metrics = Metrics()
    metrics.record_ws_timing(5.0, 6.0, 7.0)
    metrics.record_batch(8, 1.0, 2.0)
    metrics.reset()
    snap = metrics.snapshot()
    assert snap["ws_send_to_recv_ms"]["count"] == 0
    assert snap["ws_text_to_submit_ms"]["count"] == 0
    assert snap["batch_size"]["count"] == 0
    assert snap["batch_wall_ms"]["count"] == 0
    assert snap["stage_ms"]["first"]["count"] == 0


def test_metrics_record_stages() -> None:
    from batch.server import Metrics

    metrics = Metrics()
    metrics.record_stages(
        {
            "batch_start": 1_000_000,
            "synth_start": 2_000_000,
            "prep_done": 3_000_000,
            "cond_done": 5_000_000,
            "first_emit": 9_000_000,
            "synth_end": 20_000_000,
        }
    )
    snap = metrics.snapshot()
    assert snap["stage_ms"]["prep"]["p50"] == 1.0
    assert snap["stage_ms"]["cond"]["p50"] == 2.0
    assert snap["stage_ms"]["first"]["p50"] == 4.0
    assert snap["stage_ms"]["total"]["p50"] == 19.0


def test_ipc_pcm_round_trip_and_grouping() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        sock = str(Path(tmp) / "worker.sock")
        pcm, blobs = _run(sock, 4)
    one = b"".join(
        (np.clip(np.full(120, (i + 1) / 32.0), -1, 1) * 32767).astype("<i2").tobytes()
        for i in range(StubWorker.frames)
    )
    assert pcm == one + one
    # per job: first frame alone, then groups of 4
    assert blobs == 6
