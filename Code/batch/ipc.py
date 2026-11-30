"""Front-end to GPU-worker IPC.

One persistent Unix socket per front-end process. Jobs are multiplexed by
integer id. The GPU side sends int16 PCM back: the first frame alone, then
groups of ``ARSENAL_IPC_FRAME_GROUP`` frames as one blob.
"""

from __future__ import annotations

import asyncio
import json
import os
import queue
import socket
import struct
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np

from batch.job_classes import JobClass


def _send_msg(sock: socket.socket, obj: dict, payload: bytes = b"",
              lock: threading.Lock | None = None) -> None:
    hdr = json.dumps(obj, separators=(",", ":")).encode()
    data = struct.pack("!II", len(hdr), len(payload)) + hdr + payload
    if lock is None:
        sock.sendall(data)
    else:
        with lock:
            sock.sendall(data)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("socket closed")
        buf.extend(chunk)
    return bytes(buf)


def _recv_msg(sock: socket.socket) -> tuple[dict, bytes]:
    lens = _recv_exact(sock, 8)
    hl, pl = struct.unpack("!II", lens)
    hdr = json.loads(_recv_exact(sock, hl))
    payload = _recv_exact(sock, pl) if pl else b""
    return hdr, payload


def _to_int16(frames: list[np.ndarray]) -> bytes:
    arr = frames[0] if len(frames) == 1 else np.concatenate(frames)
    return (np.clip(arr, -1.0, 1.0) * 32767).astype("<i2").tobytes()


@dataclass
class RemoteJob:
    texts: list[str]
    max_frames: int | None
    profile_id: str | None
    priority: int
    job_class: JobClass
    mode: str
    stream_mode: str
    seq: int
    created_at: float = field(default_factory=time.monotonic)
    cancelled: bool = False
    future: asyncio.Future | None = None


class RemoteBatchWorker:
    """Front-end proxy: one socket, multiplexed jobs and control calls."""

    def __init__(self, sock_path: str, metrics: Any = None) -> None:
        self.sock_path = sock_path
        self.metrics = metrics
        self._seq = 0
        self._conn: socket.socket | None = None
        self._conn_lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._tx: queue.Queue = queue.Queue()
        self._state_lock = threading.Lock()
        self._jobs: dict[int, dict] = {}
        self._controls: dict[int, tuple[threading.Event, dict]] = {}
        self._local_depth = 0
        self._calls = 0
        self._closed = False

    @property
    def depth(self) -> int:
        return self._local_depth

    @property
    def active_call_sessions(self) -> int:
        return self._calls

    def _next_id(self) -> int:
        with self._state_lock:
            self._seq += 1
            return self._seq

    # ---- connection -------------------------------------------------
    def _ensure(self) -> socket.socket:
        if self._conn is not None:
            return self._conn
        with self._conn_lock:
            if self._conn is not None:
                return self._conn
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.connect(self.sock_path)
            s.settimeout(None)
            self._conn = s
            self._closed = False
            threading.Thread(target=self._reader, args=(s,), daemon=True).start()
            threading.Thread(target=self._writer, args=(s,), daemon=True).start()
            return s

    def _writer(self, sock: socket.socket) -> None:
        while True:
            obj = self._tx.get()
            try:
                _send_msg(sock, obj, lock=self._send_lock)
            except Exception as exc:
                self._drop(sock, f"worker link lost: {exc}")
                return

    def _drop(self, sock: socket.socket, reason: str) -> None:
        with self._conn_lock:
            if self._conn is sock:
                self._conn = None
                self._closed = True
        with self._state_lock:
            jobs = list(self._jobs.values())
            self._jobs.clear()
            controls = list(self._controls.values())
            self._controls.clear()
        for job in jobs:
            self._finish(job, error=RuntimeError(reason))
        for ev, holder in controls:
            holder["reply"] = {"error": reason}
            ev.set()

    def _reader(self, sock: socket.socket) -> None:
        try:
            while True:
                hdr, payload = _recv_msg(sock)
                typ = hdr.get("type")
                if typ in ("pcm", "chunk"):
                    with self._state_lock:
                        job = self._jobs.get(int(hdr.get("id", -1)))
                    if job is None:
                        continue
                    if typ == "pcm":
                        cb = job.get("on_pcm")
                        if cb is not None and not job["cancelled"]:
                            cb(payload)
                    else:
                        cb = job.get("on_chunk")
                        if cb is not None and not job["cancelled"]:
                            frame = np.frombuffer(payload, dtype="<i2").astype(np.float32) / 32768.0
                            cb(frame, float(hdr.get("elapsed", 0.0)))
                elif typ == "result":
                    self._pop_finish(hdr.get("id"), None)
                elif typ == "error":
                    self._pop_finish(hdr.get("id"), RuntimeError(hdr.get("error", "remote error")))
                elif typ == "control":
                    cid = hdr.get("id")
                    if cid is None:
                        continue
                    with self._state_lock:
                        item = self._controls.pop(int(cid), None)
                    if item is not None:
                        item[1]["reply"] = hdr
                        item[0].set()
        except Exception as exc:
            self._drop(sock, f"worker link lost: {exc}")

    def _pop_finish(self, jid: Any, error: Exception | None) -> None:
        with self._state_lock:
            job = self._jobs.pop(int(jid), None)
        if job is None:
            return
        self._local_depth = max(0, self._local_depth - 1)
        self._finish(job, error=error)

    def _finish(self, job: dict, error: Exception | None = None) -> None:
        loop = job.get("loop")
        fut = job.get("future")
        if fut is None or loop is None:
            return
        def _set() -> None:
            if fut.done():
                return
            if error is not None:
                fut.set_exception(error)
            else:
                fut.set_result(True)
        try:
            loop.call_soon_threadsafe(_set)
        except RuntimeError:
            pass

    def _send(self, obj: dict) -> None:
        self._ensure()
        self._tx.put(obj)

    # ---- control ----------------------------------------------------
    def _control(self, obj: dict, timeout_s: float = 10.0) -> dict:
        cid = self._next_id()
        ev = threading.Event()
        holder: dict = {}
        with self._state_lock:
            self._controls[cid] = (ev, holder)
        try:
            self._send({**obj, "cid": cid})
        except Exception as exc:
            with self._state_lock:
                self._controls.pop(cid, None)
            return {"error": str(exc)}
        ev.wait(timeout_s)
        with self._state_lock:
            self._controls.pop(cid, None)
        return holder.get("reply", {"error": "control timeout"})

    def enter_call(self) -> None:
        self._calls += 1
        try:
            self._send({"op": "enter_call"})
        except Exception:
            pass

    def exit_call(self) -> None:
        self._calls = max(0, self._calls - 1)
        try:
            self._send({"op": "exit_call"})
        except Exception:
            pass

    def reload_config(self) -> None:
        self._control({"op": "reload_config"})

    def reset_metrics(self) -> dict:
        return self._control({"op": "reset"})

    def remote_health(self) -> dict:
        return self._control({"op": "health"})

    def remote_metrics(self) -> dict:
        return self._control({"op": "metrics"})

    def stop(self, timeout_s: float = 5.0) -> None:
        try:
            self._control({"op": "shutdown"}, 1.0)
        except Exception:
            pass
        with self._conn_lock:
            sock, self._conn = self._conn, None
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass

    # ---- jobs -------------------------------------------------------
    def submit(
        self,
        texts: list[str],
        max_frames: int | None,
        profile_id: str | None = None,
        on_chunk: Callable[..., None] | None = None,
        priority: int | None = None,
        job_class: JobClass | str = JobClass.NORMAL,
        mode: str = "normal",
        stream_mode: str = "normal",
        on_pcm: Callable[[bytes], None] | None = None,
    ) -> RemoteJob:
        cls = job_class if isinstance(job_class, JobClass) else JobClass(job_class)
        job = RemoteJob(
            texts=texts,
            max_frames=max_frames,
            profile_id=profile_id,
            priority=0 if priority is None else priority,
            job_class=cls,
            mode=mode,
            stream_mode=stream_mode,
            seq=self._next_id(),
        )
        try:
            loop = asyncio.get_running_loop()
            job.future = loop.create_future()
        except RuntimeError:
            loop = None
            job.future = None
        jid = self._next_id()
        entry = {
            "loop": loop,
            "future": job.future,
            "on_pcm": on_pcm,
            "on_chunk": on_chunk,
            "cancelled": False,
        }
        with self._state_lock:
            self._jobs[jid] = entry
        self._local_depth += 1
        try:
            self._send({
                "op": "submit",
                "id": jid,
                "texts": texts,
                "max_frames": max_frames,
                "profile_id": profile_id,
                "priority": job.priority,
                "job_class": cls.value,
                "mode": mode,
                "stream_mode": stream_mode,
            })
        except Exception as exc:
            with self._state_lock:
                self._jobs.pop(jid, None)
            self._local_depth = max(0, self._local_depth - 1)
            if job.future is not None and loop is not None:
                loop.call_soon_threadsafe(job.future.set_exception, exc)
        return job


class _Out:
    """Per-job outbound PCM grouping on the GPU side."""

    __slots__ = ("lock", "buf", "first", "closed")

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.buf: list[np.ndarray] = []
        self.first = True
        self.closed = False


class WorkerService:
    """GPU-side service: owns BatchWorker, serves front-ends over UDS."""

    def __init__(self, worker: Any, sock_path: str) -> None:
        self.worker = worker
        self.sock_path = sock_path
        self._stop = threading.Event()
        self._group = max(1, int(os.getenv("ARSENAL_IPC_FRAME_GROUP", "4")))
        self._server: socket.socket | None = None

    def serve_forever(self) -> None:
        if os.path.exists(self.sock_path):
            os.unlink(self.sock_path)
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(self.sock_path)
        os.chmod(self.sock_path, 0o666)
        srv.listen(128)
        srv.settimeout(1.0)
        self._server = srv
        while not self._stop.is_set():
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._serve_conn, args=(conn,), daemon=True).start()
        srv.close()
        try:
            os.unlink(self.sock_path)
        except Exception:
            pass

    def stop(self) -> None:
        self._stop.set()
        if self._server is not None:
            try:
                self._server.close()
            except Exception:
                pass

    def _serve_conn(self, conn: socket.socket) -> None:
        send_lock = threading.Lock()
        outs: dict[int, _Out] = {}

        def send(obj: dict, payload: bytes = b"") -> bool:
            try:
                _send_msg(conn, obj, payload, send_lock)
                return True
            except Exception:
                return False

        try:
            while not self._stop.is_set():
                hdr, _ = _recv_msg(conn)
                op = hdr.get("op")
                cid = hdr.get("cid")
                if op == "submit":
                    self._start_job(hdr, outs, send)
                    continue
                if op == "enter_call":
                    self.worker.enter_call()
                    if cid is not None:
                        send({"type": "control", "id": cid, "ok": True})
                elif op == "exit_call":
                    self.worker.exit_call()
                    if cid is not None:
                        send({"type": "control", "id": cid, "ok": True})
                elif op == "reload_config":
                    self.worker.reload_config()
                    if cid is not None:
                        send({"type": "control", "id": cid, "ok": True})
                elif op == "reset":
                    m = getattr(self.worker, "metrics", None)
                    if m is not None:
                        m.reset()
                    send({"type": "control", "id": cid, "ok": True})
                elif op == "health":
                    eng = getattr(self.worker, "engine", None)
                    m = getattr(self.worker, "metrics", None)
                    send({
                        "type": "control",
                        "id": cid,
                        "ok": True,
                        "ready": bool(getattr(eng, "ready", False)),
                        "metrics": m.snapshot() if m else {},
                        "queue_depth": getattr(self.worker, "depth", 0),
                        "active_call_sessions": getattr(self.worker, "active_call_sessions", 0),
                    })
                elif op == "metrics":
                    m = getattr(self.worker, "metrics", None)
                    eng = getattr(self.worker, "engine", None)
                    send({
                        "type": "control",
                        "id": cid,
                        "ok": True,
                        "metrics": m.snapshot() if m else {},
                        "queue_depth": getattr(self.worker, "depth", 0),
                        "active_call_sessions": getattr(self.worker, "active_call_sessions", 0),
                        "voice_profiles": sorted(getattr(eng, "profiles", {})),
                        "voice_refs": sorted(getattr(eng, "voice_refs", {})),
                    })
                elif op == "shutdown":
                    self._stop.set()
                    send({"type": "control", "id": cid, "ok": True})
                else:
                    send({"type": "control", "id": cid, "ok": False, "error": f"unknown op {op}"})
        except EOFError:
            pass
        except Exception:
            pass
        finally:
            for out in list(outs.values()):
                out.closed = True
            outs.clear()
            try:
                conn.close()
            except Exception:
                pass

    def _start_job(self, hdr: dict, outs: dict[int, _Out], send: Callable[..., bool]) -> None:
        jid = int(hdr.get("id", -1))
        out = _Out()
        outs[jid] = out
        group = self._group

        def flush(out: _Out, final: bool = False) -> None:
            if out.closed or not out.buf:
                return
            frames = out.buf[:]
            out.buf.clear()
            payload = _to_int16(frames)
            if not send({"type": "pcm", "id": jid, "bytes": len(payload)}, payload):
                out.closed = True

        def on_chunk(frame: Any, elapsed: float) -> None:
            if out.closed:
                return
            if hasattr(frame, "detach"):
                arr = frame.detach().float().cpu().numpy()
            else:
                arr = np.asarray(frame, dtype=np.float32)
            arr = np.asarray(arr, dtype=np.float32).reshape(-1)
            with out.lock:
                if out.first:
                    out.first = False
                    payload = _to_int16([arr])
                    if not send({"type": "pcm", "id": jid, "bytes": len(payload)}, payload):
                        out.closed = True
                    return
                out.buf.append(arr)
                if len(out.buf) >= group:
                    flush(out)

        try:
            job = self.worker.submit(
                hdr.get("texts", []),
                hdr.get("max_frames"),
                hdr.get("profile_id"),
                on_chunk=on_chunk,
                priority=hdr.get("priority"),
                job_class=hdr.get("job_class", JobClass.NORMAL.value),
                mode=hdr.get("mode", "normal"),
                stream_mode=hdr.get("stream_mode", "normal"),
            )
        except Exception as exc:
            outs.pop(jid, None)
            send({"type": "error", "id": jid, "error": str(exc)})
            return

        fut = job.future

        def _done(f: Any) -> None:
            with out.lock:
                flush(out, final=True)
            outs.pop(jid, None)
            if f.cancelled():
                send({"type": "error", "id": jid, "error": "cancelled"})
                return
            exc = f.exception()
            if exc is not None:
                send({"type": "error", "id": jid, "error": str(exc)})
            else:
                send({"type": "result", "id": jid, "ok": True})

        try:
            fut.add_done_callback(_done)
        except Exception:
            outs.pop(jid, None)
