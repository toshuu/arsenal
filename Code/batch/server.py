"""HTTP serving layer for one bounded T4 batch worker."""

from __future__ import annotations

import asyncio
import base64
import copy
import hmac
import inspect
import io
import itertools
import logging
import os
import queue
import re
import threading
import time
import wave
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Callable

import numpy as np
import torch
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response, StreamingResponse

from batch.call_chunker import CALL_MODE, ChunkCache, estimate_first_max_frames, first_chunk_words, split_by_frame_budget, split_call_text
from batch import text_normalize as text_normalize_module
from batch.text_normalize import normalize as normalize_text, resolve_lang
from batch.transliteration import normalize as translit_module
from batch.transliteration.normalize import (
    ACCENTS,
    DEFAULT_ACCENT,
    prewarm as prewarm_transliteration,
    transliterate_spoken,
)
from batch.audio_join import join_chunks, smooth_chunk
from batch.pause_compress import StreamPauseCompressor, compress_long_pauses
from batch.voice_registry import enforce_limit, load_registry, max_entries, registry_path
from batch.job_classes import (
    PRIORITY,
    Config,
    JobClass,
    load_class_config,
    normal_limits,
    select_class,
)
from pydantic import BaseModel, Field


class QueueFull(Exception):
    pass


BUILD_VERSION = os.getenv("ARSENAL_BUILD_VERSION", "dev")


_CHUNK_THREADS = max(
    4, min(64, int(os.getenv("ARSENAL_CHUNK_THREADS", "64")))
)
_CHUNK_POOL = ThreadPoolExecutor(max_workers=_CHUNK_THREADS)

CALL_STREAM_MODES = ("sentence", "utterance", "latency")
CALL_STREAM_SETTINGS = {
    "sentence": {
        "max_first_tokens": None,
        "max_allowed_frames": 224,
        "max_tokens": 120,
    },
    "utterance": {
        "max_first_tokens": None,
        "max_allowed_frames": 512,
        "max_tokens": 512,
    },
    "latency": {
        "max_first_tokens": 16,
        "max_allowed_frames": 192,
        "max_tokens": 50,
    },
}


def resolve_call_stream_mode(value: Any = None) -> str:
    raw = value if value is not None else os.getenv("ARSENAL_CALL_STREAM_MODE", "sentence")
    raw = str(raw).strip().lower()
    if raw in CALL_STREAM_MODES:
        return raw
    raise ValueError(f"unknown stream mode {raw!r}")


def quality_stream_raw(mode: str) -> bool:
    return mode in ("sentence", "utterance")


@dataclass
class Job:
    texts: list[str]
    max_frames: int | None
    profile_id: str | None = None
    on_chunk: Callable[..., None] | None = None
    future: Future = field(default_factory=Future)
    stop: threading.Event = field(default_factory=threading.Event)
    cancelled: bool = False
    created_at: float = field(default_factory=time.monotonic)
    priority: int = 0
    seq: int = 0
    job_class: JobClass = JobClass.NORMAL
    mode: str = "normal"
    stream_mode: str = "normal"
    started_at: float | None = None
    first_chunk_at: float | None = None
    pcm: bytes | None = None
    t: dict[str, int] = field(default_factory=dict)
    cap_hit: bool = False
    chunk_texts: list[str] = field(default_factory=list)


@dataclass
class Settings:
    max_batch: int = 224
    max_queue: int = 256
    max_rows: int = 224
    max_frames: int = 192
    timeout_s: float = 30.0
    max_texts: int = 32
    max_chars: int = 4000
    sample_rate: int = 24000

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            max_batch=int(os.getenv("ARSENAL_MAX_BATCH", "224")),
            max_queue=int(os.getenv("ARSENAL_MAX_QUEUE", "256")),
            max_rows=int(os.getenv("ARSENAL_MAX_ROWS", "224")),
            max_frames=int(os.getenv("ARSENAL_MAX_FRAMES", "192")),
            timeout_s=float(os.getenv("ARSENAL_TIMEOUT_S", "30")),
            max_texts=int(os.getenv("ARSENAL_MAX_TEXTS", "32")),
            max_chars=int(os.getenv("ARSENAL_MAX_CHARS", "4000")),
            sample_rate=int(os.getenv("ARSENAL_SAMPLE_RATE", "24000")),
        )


class Metrics:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.accepted = 0
        self.rejected = 0
        self.completed = 0
        self.failed = 0
        self.cancelled = 0
        self.slow_clients = 0
        self.last_errors: list[str] = []
        self.queue_ms: list[float] = []
        self.first_ms: list[float] = []
        self.request_first_ms: list[float] = []
        self.total_ms: list[float] = []
        self.chunk_ms: list[float] = []
        self.batch_size: list[float] = []
        self.batch_spread_ms: list[float] = []
        self.batch_wait_ms: list[float] = []
        self.batch_wall_ms: list[float] = []
        self.stage_ms: dict[str, list[float]] = {
            name: [] for name in ("prep", "cond", "first", "total")
        }
        self.arrival_ms: list[float] = []
        self.bursts: dict[str, list[float]] = {}
        self.burst_t0: dict[str, float] = {}
        self.handler_offset_ms: list[float] = []
        self.validate_offset_ms: list[float] = []
        self.chunks_offset_ms: list[float] = []
        self.submit_offset_ms: list[float] = []
        self.validate_ms: list[float] = []
        self.vram_alloc_before_mb: list[float] = []
        self.vram_alloc_after_mb: list[float] = []
        self.vram_peak_mb: list[float] = []
        self.vram_reserved_mb: list[float] = []
        self.timeline: dict[str, list[float]] = {} if os.getenv("ARSENAL_TIMELINE") == "1" else None
        self.call_first_ms: list[float] = []
        self.call_first_wait_ms: list[float] = []
        self.call_wait_behind_normal_ms: list[float] = []
        self.class_first_ms: dict[str, list[float]] = {
            cls.value: [] for cls in JobClass
        }
        self.last_normal_end = 0.0
        self.active_calls = 0
        self.underruns = 0
        self.batch_classes: list[str] = []
        self.ws_text_to_submit_ms: list[float] = []
        self.ws_text_to_first_byte_ms: list[float] = []
        self.ws_send_to_recv_ms: list[float] = []
        self.ws_job_wait_ms: list[float] = []
        self.ws_pcm_ms: list[float] = []
        self.ws_send_ms: list[float] = []
        self.ws_after_emit_ms: list[float] = []
        self.ws_prep_norm_ms: list[float] = []
        self.ws_prep_stream_ms: list[float] = []
        self.ws_prep_est_ms: list[float] = []
        self.ws_prep_chunk_ms: list[float] = []
        self.ws_prep_submit_ms: list[float] = []

    def add(self, name: str, value: int = 1) -> None:
        with self.lock:
            setattr(self, name, getattr(self, name) + value)

    def add_error(self, message: str) -> None:
        with self.lock:
            self.last_errors.append(message)
            del self.last_errors[:-20]

    @staticmethod
    def _stats(values: list[float]) -> dict[str, float]:
        if not values:
            return {"count": 0, "p50": 0.0, "p95": 0.0, "max": 0.0}
        data = sorted(values)
        return {
            "count": len(data),
            "p50": round(data[len(data) // 2], 2),
            "p95": round(data[min(len(data) - 1, int(len(data) * 0.95))], 2),
            "max": round(data[-1], 2),
        }

    def record(self, queue_ms: float, first_ms: float | None, total_ms: float) -> None:
        with self.lock:
            self.queue_ms.append(queue_ms)
            if first_ms is not None:
                self.first_ms.append(first_ms)
            self.total_ms.append(total_ms)
            for items in (self.queue_ms, self.first_ms, self.total_ms):
                del items[:-1000]

    def reset(self) -> None:
        with self.lock:
            self.accepted = 0
            self.rejected = 0
            self.completed = 0
            self.failed = 0
            self.cancelled = 0
            self.slow_clients = 0
            self.last_errors = []
            self.queue_ms = []
            self.first_ms = []
            self.request_first_ms = []
            self.total_ms = []
            self.chunk_ms = []
            self.batch_size = []
            self.batch_spread_ms = []
            self.batch_wait_ms = []
            self.batch_wall_ms = []
            self.stage_ms = {name: [] for name in self.stage_ms}
            self.arrival_ms = []
            self.ws_text_to_submit_ms = []
            self.ws_text_to_first_byte_ms = []
            self.ws_send_to_recv_ms = []
            self.ws_job_wait_ms = []
            self.ws_pcm_ms = []
            self.ws_send_ms = []
            self.ws_after_emit_ms = []
            self.ws_prep_norm_ms = []
            self.ws_prep_stream_ms = []
            self.ws_prep_est_ms = []
            self.ws_prep_chunk_ms = []
            self.ws_prep_submit_ms = []
            self.call_first_ms = []
            self.call_first_wait_ms = []
            self.call_wait_behind_normal_ms = []
            self.class_first_ms = {cls.value: [] for cls in JobClass}
            self.underruns = 0
            self.batch_classes = []
            self.bursts = {}
            self.burst_t0 = {}
            self.handler_offset_ms = []
            self.validate_offset_ms = []
            self.chunks_offset_ms = []
            self.submit_offset_ms = []
            self.validate_ms = []
            self.vram_alloc_before_mb = []
            self.vram_alloc_after_mb = []
            self.vram_peak_mb = []
            self.vram_reserved_mb = []
            if self.timeline is not None:
                self.timeline = {}

    def record_arrival(self, sent_at_ns: int, burst_id: str | None) -> None:
        now_ns = time.time_ns()
        latency = (now_ns - sent_at_ns) / 1e6
        with self.lock:
            self.arrival_ms.append(latency)
            del self.arrival_ms[:-2000]
            if burst_id:
                self.bursts.setdefault(burst_id, []).append(time.monotonic() * 1000.0)
                if len(self.bursts) > 500:
                    for key in list(self.bursts)[: len(self.bursts) - 500]:
                        del self.bursts[key]
                        self.burst_t0.pop(key, None)

    def record_stage_offsets(
        self,
        burst_id: str | None,
        handler_ns: int,
        validate_ns: int,
        chunks_ns: int,
        submit_ns: int,
    ) -> None:
        if not burst_id:
            return
        h = handler_ns / 1e6
        with self.lock:
            t0 = self.burst_t0.get(burst_id)
            if t0 is None or h < t0:
                self.burst_t0[burst_id] = h
                t0 = h
            self.handler_offset_ms.append(h - t0)
            self.validate_offset_ms.append(validate_ns / 1e6 - t0)
            self.chunks_offset_ms.append(chunks_ns / 1e6 - t0)
            self.submit_offset_ms.append(submit_ns / 1e6 - t0)
            self.validate_ms.append((validate_ns - handler_ns) / 1e6)
            for lst in (
                self.handler_offset_ms,
                self.validate_offset_ms,
                self.chunks_offset_ms,
                self.submit_offset_ms,
                self.validate_ms,
            ):
                del lst[:-2000]

    def record_vram(self, before: float, after: float, peak: float, reserved: float) -> None:
        with self.lock:
            self.vram_alloc_before_mb.append(before)
            self.vram_alloc_after_mb.append(after)
            self.vram_peak_mb.append(peak)
            self.vram_reserved_mb.append(reserved)
            for lst in (self.vram_alloc_before_mb, self.vram_alloc_after_mb, self.vram_peak_mb, self.vram_reserved_mb):
                del lst[:-1000]

    def record_batch(self, size: int, spread_ms: float, wait_ms: float) -> None:
        with self.lock:
            self.batch_size.append(float(size))
            self.batch_spread_ms.append(spread_ms)
            self.batch_wait_ms.append(wait_ms)
            del self.batch_size[:-1000]
            del self.batch_spread_ms[:-1000]
            del self.batch_wait_ms[:-1000]

    def record_batch_wall(self, wall_ms: float) -> None:
        with self.lock:
            self.batch_wall_ms.append(wall_ms)
            del self.batch_wall_ms[:-1000]

    def record_stages(self, t: dict[str, int]) -> None:
        """Record the per-batch first-step split, in ms.

        prep: text/prefix build. cond: conditioning pass. first: generation to
        first frame. total: batch start to synth end.
        """
        pairs = (
            ("prep", "synth_start", "prep_done"),
            ("cond", "prep_done", "cond_done"),
            ("first", "cond_done", "first_emit"),
            ("total", "batch_start", "synth_end"),
        )
        with self.lock:
            for name, start, end in pairs:
                a, b = t.get(start), t.get(end)
                if a is None or b is None or b < a:
                    continue
                values = self.stage_ms.setdefault(name, [])
                values.append((b - a) / 1e6)
                del values[:-1000]

    def record_chunk(self, value_ms: float) -> None:
        with self.lock:
            self.chunk_ms.append(value_ms)
            del self.chunk_ms[:-1000]

    def record_request_first(self, value_ms: float) -> None:
        with self.lock:
            self.request_first_ms.append(value_ms)
            del self.request_first_ms[:-1000]

    def record_timeline(self, data: dict[str, int], first_only: bool = False) -> None:
        if self.timeline is None or not data:
            return
        # continuation chunks have large handler-to-submit gap and no first_byte_sent from request
        if first_only and not data.get("ws") and "submit" in data and "handler" in data:
            if (data["submit"] - data["handler"]) / 1e6 > 500:
                return
        order = [
            "handler", "chunks_done", "submit", "batch_start", "stream_start",
            "prep_done", "cond_done", "flow0_done", "mimi0_done", "first_emit",
            "loop_delivered", "first_byte_sent",
        ]
        vals: dict[str, float] = {}
        prev = None
        for name in order:
            if name in data:
                if prev is not None and prev in data:
                    vals[f"{prev}_to_{name}_ms"] = (data[name] - data[prev]) / 1e6
                prev = name
        if "handler" in data and "first_byte_sent" in data:
            vals["handler_to_first_byte_ms"] = (data["first_byte_sent"] - data["handler"]) / 1e6
        with self.lock:
            for k, v in vals.items():
                arr = self.timeline.setdefault(k, [])
                arr.append(v)
                del arr[:-2000]

    def set_active_calls(self, value: int) -> None:
        with self.lock:
            self.active_calls = value

    def record_call_first(self, value_ms: float) -> None:
        with self.lock:
            self.call_first_ms.append(value_ms)

    def record_call_wait(self, value_ms: float) -> None:
        with self.lock:
            if value_ms >= 0:
                self.call_first_wait_ms.append(value_ms)

    def record_first_class(self, name: str, value_ms: float) -> None:
        with self.lock:
            self.class_first_ms.setdefault(name, []).append(value_ms)

    def note_normal_end(self, when: float) -> None:
        with self.lock:
            self.last_normal_end = max(self.last_normal_end, when)

    def record_call_wait_behind_normal(self, created_at: float, value_ms: float) -> None:
        with self.lock:
            if created_at < self.last_normal_end and value_ms >= 0:
                self.call_wait_behind_normal_ms.append(value_ms)

    def record_batch_class(self, name: str) -> None:
        with self.lock:
            self.batch_classes.append(name)
            del self.batch_classes[:-200]

    def record_ws_timing(self, to_submit: float | None, to_first: float | None, send_to_recv: float | None) -> None:
        with self.lock:
            if to_submit is not None:
                self.ws_text_to_submit_ms.append(to_submit)
                del self.ws_text_to_submit_ms[:-2000]
            if to_first is not None:
                self.ws_text_to_first_byte_ms.append(to_first)
                del self.ws_text_to_first_byte_ms[:-2000]
            if send_to_recv is not None:
                self.ws_send_to_recv_ms.append(send_to_recv)
                del self.ws_send_to_recv_ms[:-2000]

    def record_ws_prep(self, norm: float, stream: float, est: float, chunk: float, submit: float) -> None:
        with self.lock:
            for name, value in (
                ("ws_prep_norm_ms", norm),
                ("ws_prep_stream_ms", stream),
                ("ws_prep_est_ms", est),
                ("ws_prep_chunk_ms", chunk),
                ("ws_prep_submit_ms", submit),
            ):
                values = getattr(self, name)
                values.append(value)
                del values[:-2000]

    def record_ws_phase(self, job_wait: float, pcm: float, send: float, after_emit: float | None) -> None:
        with self.lock:
            self.ws_job_wait_ms.append(job_wait)
            self.ws_pcm_ms.append(pcm)
            self.ws_send_ms.append(send)
            del self.ws_job_wait_ms[:-2000]
            del self.ws_pcm_ms[:-2000]
            del self.ws_send_ms[:-2000]
            if after_emit is not None:
                self.ws_after_emit_ms.append(after_emit)
                del self.ws_after_emit_ms[:-2000]

    def add_underrun(self) -> None:
        with self.lock:
            self.underruns += 1

    def snapshot(self) -> dict[str, object]:
        with self.lock:
            out = {
                "accepted": self.accepted,
                "rejected": self.rejected,
                "completed": self.completed,
                "failed": self.failed,
                "cancelled": self.cancelled,
                "slow_clients": self.slow_clients,
                "last_errors": self.last_errors[-5:],
                "queue_ms": self._stats(self.queue_ms),
                "first_chunk_ms": self._stats(self.first_ms),
                "request_first_chunk_ms": self._stats(self.request_first_ms),
                "total_ms": self._stats(self.total_ms),
                "chunk_ms": self._stats(self.chunk_ms),
                "batch_size": self._stats(self.batch_size),
                "batch_spread_ms": self._stats(self.batch_spread_ms),
                "batch_wait_ms": self._stats(self.batch_wait_ms),
                "batch_wall_ms": self._stats(self.batch_wall_ms),
                "stage_ms": {name: self._stats(values) for name, values in self.stage_ms.items()},
                "arrival_ms": self._stats(self.arrival_ms),
                "burst_spread_ms": self._stats(
                    [max(v) - min(v) for v in self.bursts.values() if len(v) > 1]
                ),
                "handler_offset_ms": self._stats(self.handler_offset_ms),
                "validate_offset_ms": self._stats(self.validate_offset_ms),
                "chunks_offset_ms": self._stats(self.chunks_offset_ms),
                "submit_offset_ms": self._stats(self.submit_offset_ms),
                "validate_ms": self._stats(self.validate_ms),
                "vram_alloc_before_mb": self._stats(self.vram_alloc_before_mb),
                "vram_alloc_after_mb": self._stats(self.vram_alloc_after_mb),
                "vram_peak_mb": self._stats(self.vram_peak_mb),
                "vram_reserved_mb": self._stats(self.vram_reserved_mb),
                "call_first_ms": self._stats(self.call_first_ms),
                "call_first_wait_ms": self._stats(self.call_first_wait_ms),
                "call_first_wait_behind_normal_ms": self._stats(
                    self.call_wait_behind_normal_ms
                ),
                "first_chunk_ms_by_class": {
                    name: self._stats(values)
                    for name, values in self.class_first_ms.items()
                },
                "ws_text_to_submit_ms": self._stats(self.ws_text_to_submit_ms),
                "ws_text_to_first_byte_ms": self._stats(self.ws_text_to_first_byte_ms),
                "ws_send_to_recv_ms": self._stats(self.ws_send_to_recv_ms),
                "ws_job_wait_ms": self._stats(self.ws_job_wait_ms),
                "ws_pcm_ms": self._stats(self.ws_pcm_ms),
                "ws_send_ms": self._stats(self.ws_send_ms),
                "ws_after_emit_ms": self._stats(self.ws_after_emit_ms),
                "ws_prep_norm_ms": self._stats(self.ws_prep_norm_ms),
                "ws_prep_stream_ms": self._stats(self.ws_prep_stream_ms),
                "ws_prep_est_ms": self._stats(self.ws_prep_est_ms),
                "ws_prep_chunk_ms": self._stats(self.ws_prep_chunk_ms),
                "ws_prep_submit_ms": self._stats(self.ws_prep_submit_ms),
                "active_call_sessions": self.active_calls,
                "underruns": self.underruns,
                "batch_classes": list(self.batch_classes[-20:]),
            }
            if self.timeline is not None:
                out["timeline_p95"] = {k: self._stats(v)["p95"] for k, v in self.timeline.items()}
                out["timeline_p50"] = {k: self._stats(v)["p50"] for k, v in self.timeline.items()}
            return out


class BatchWorker:
    def __init__(
        self,
        engine: Any,
        max_batch: int,
        max_queue: int,
        max_rows: int,
        metrics: Metrics,
    ) -> None:
        self.engine = engine
        try:
            self.has_stream_mode_arg = "stream_mode" in inspect.signature(engine.synthesize).parameters
        except (TypeError, ValueError):
            self.has_stream_mode_arg = False
        self.max_batch = max_batch
        self.max_rows = max_rows
        self.metrics = metrics
        self.cfg: Config = load_class_config()
        self.queues: dict[JobClass, queue.PriorityQueue] = {
            cls: queue.PriorityQueue(maxsize=max_queue) for cls in JobClass
        }
        self.cond = threading.Condition()
        self.seq = itertools.count()
        self.active_call_sessions = 0
        self.last_enqueue = {cls: 0.0 for cls in JobClass}
        self.stopping = False
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @property
    def depth(self) -> int:
        return sum(q.qsize() for q in self.queues.values())

    def enter_call(self) -> None:
        with self.cond:
            self.active_call_sessions += 1
            self.metrics.set_active_calls(self.active_call_sessions)
            self.cond.notify_all()

    def exit_call(self) -> None:
        with self.cond:
            self.active_call_sessions = max(0, self.active_call_sessions - 1)
            self.metrics.set_active_calls(self.active_call_sessions)
            self.cond.notify_all()

    def reload_config(self) -> None:
        self.cfg = load_class_config()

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
    ) -> Job:
        cls = job_class if isinstance(job_class, JobClass) else JobClass(job_class)
        if self.stopping:
            self.metrics.add("rejected")
            raise QueueFull("worker is shutting down")
        if cls is not JobClass.NORMAL and max_frames is None:
            max_frames = self.cfg.classes[cls].max_frames
        job = Job(
            texts=texts,
            max_frames=max_frames,
            profile_id=profile_id,
            on_chunk=on_chunk,
            priority=PRIORITY[cls] if priority is None else priority,
            job_class=cls,
            mode=mode,
            stream_mode=stream_mode,
            seq=next(self.seq),
        )
        if len(texts) > self.max_rows:
            self.metrics.add("rejected")
            raise QueueFull("too many rows")
        try:
            self.queues[cls].put_nowait((job.priority, job.seq, job))
        except queue.Full as exc:
            self.metrics.add("rejected")
            raise QueueFull("queue is full") from exc
        with self.cond:
            self.last_enqueue[cls] = time.monotonic()
            self.cond.notify_all()
        self.metrics.add("accepted")
        return job

    def stop(self, timeout_s: float = 5.0) -> None:
        with self.cond:
            self.stopping = True
            self.cond.notify_all()
        self.thread.join(timeout=max(0.0, timeout_s))

    def _run(self) -> None:
        while True:
            with self.cond:
                if self.stopping and self.depth == 0:
                    return
                cls = select_class(self.queues, self.active_call_sessions)
                if cls is None:
                    self.cond.wait(timeout=0.25)
                    continue
            batch = self._collect(cls)
            if not batch:
                continue
            if cls is JobClass.NORMAL and self.active_call_sessions > 0:
                q_wait = float(os.getenv("ARSENAL_CALL_FIRST_QUIET_MS", "0"))
                last_cf = self.last_enqueue.get(JobClass.CALL_FIRST, 0.0)
                call_pending = (
                    not self.queues[JobClass.CALL_FIRST].empty()
                    or not self.queues[JobClass.CALL_CONT].empty()
                    or (q_wait > 0 and (time.monotonic() - last_cf) * 1000.0 < q_wait)
                )
                if call_pending:
                    for job in batch:
                        self.queues[cls].put_nowait((job.priority, job.seq, job))
                    with self.cond:
                        self.cond.wait(timeout=0.005)
                    continue
            batches = [batch]
            if cls is JobClass.CALL_FIRST:
                # absorb late arrivals once before first GPU step
                q = self.queues[cls]
                for _ in range(8):
                    while True:
                        try:
                            _, _, job = q.get_nowait()
                        except queue.Empty:
                            break
                        if job.cancelled:
                            job.future.set_exception(asyncio.CancelledError())
                            self.metrics.add("cancelled")
                            continue
                        batch.append(job)
                    if q.empty():
                        break
                batches = [batch]
            for b in batches:
                created = [job.created_at for job in b]
                self.metrics.record_batch(
                    len(b),
                    (max(created) - min(created)) * 1000.0 if len(created) > 1 else 0.0,
                    (time.monotonic() - min(created)) * 1000.0,
                )
                self.metrics.record_batch_class(cls.value)
                t_exec = time.monotonic()
                self._execute(b)
                self.metrics.record_batch_wall((time.monotonic() - t_exec) * 1000.0)
                if b:
                    self.metrics.record_stages(b[0].t)
            if cls is JobClass.NORMAL:
                self.metrics.note_normal_end(time.monotonic())

    def _collect(self, cls: JobClass) -> list[Job]:
        cfg = self.cfg.classes[cls]
        limit = min(cfg.max_batch, self.max_batch, self.max_rows)
        if cls is JobClass.CALL_FIRST:
            limit = min(
                int(os.getenv("ARSENAL_CALL_FIRST_MAX_BATCH", str(limit))),
                self.max_batch,
                self.max_rows,
            )
            q_ms = float(os.getenv("ARSENAL_CALL_FIRST_QUIET_MS", "0"))
            h_ms = float(os.getenv("ARSENAL_CALL_FIRST_HARD_CAP_MS", "0"))
            if os.getenv("ARSENAL_CALL_POISSON") == "1":
                h_ms = min(h_ms, 10.0) if h_ms > 0 else 10.0
            if q_ms > 0 or h_ms > 0:
                return self._collect_call_first_quiet(cls, limit, q_ms, h_ms)
            sub_limit = min(
                int(os.getenv("ARSENAL_CALL_FIRST_SUB_BATCH", str(limit))), limit
            )
            limit = sub_limit
        if cls is JobClass.NORMAL:
            limit, _ = normal_limits(self.cfg, self.active_call_sessions)
            limit = min(limit, self.max_batch, self.max_rows)
        target = min(int(os.getenv("ARSENAL_BATCH_TARGET", str(limit))), limit, self.max_rows)
        deadline = time.monotonic() + cfg.window_ms / 1000.0
        batch: list[Job] = []
        rows = 0
        while len(batch) < limit and rows < self.max_rows:
            try:
                _, _, job = self.queues[cls].get_nowait()
            except queue.Empty:
                if len(batch) >= target:
                    break
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                with self.cond:
                    self.cond.wait(timeout=remaining)
                try:
                    _, _, job = self.queues[cls].get_nowait()
                except queue.Empty:
                    break
            if job.cancelled:
                job.future.set_exception(asyncio.CancelledError())
                self.metrics.add("cancelled")
                continue
            if rows + len(job.texts) > self.max_rows:
                self.queues[cls].put_nowait((job.priority, job.seq, job))
                break
            batch.append(job)
            rows += len(job.texts)
        return batch

    def _frame_bucket(self, job: Job) -> int:
        mf = int(job.max_frames or 48)
        for b in (24, 48, 96, 192):
            if mf <= b:
                return b
        return 192

    def _collect_call_first_quiet(
        self, cls: JobClass, limit: int, q_ms: float, h_ms: float
    ) -> list[Job]:
        q = self.queues[cls]
        batch: list[Job] = []
        start: float | None = None
        grace_ms = float(os.getenv("ARSENAL_CALL_FIRST_GRACE_MS", "0"))
        use_buckets = os.getenv("ARSENAL_CALL_FIRST_BUCKETS", "1") == "1"
        while True:
            drained = False
            while True:
                try:
                    _, _, job = q.get_nowait()
                except queue.Empty:
                    break
                drained = True
                if job.cancelled:
                    job.future.set_exception(asyncio.CancelledError())
                    self.metrics.add("cancelled")
                    continue
                batch.append(job)
                if start is None:
                    start = time.monotonic()
                if len(batch) >= limit:
                    break
            if not batch:
                with self.cond:
                    self.cond.wait(timeout=0.25)
                continue
            if len(batch) >= limit:
                break
            min_early = int(os.getenv("ARSENAL_CALL_FIRST_MIN_EARLY", "32"))
            if self.active_call_sessions > 0 and len(batch) >= max(self.active_call_sessions, min_early):
                break
            now = time.monotonic()
            last = self.last_enqueue.get(cls, start)
            quiet = q_ms <= 0 or (now - last) * 1000.0 >= q_ms
            hard = h_ms > 0 and (now - start) * 1000.0 >= h_ms
            if hard or (quiet and not drained and len(batch) >= min_early):
                if not hard and grace_ms > 0:
                    with self.cond:
                        self.cond.wait(timeout=grace_ms / 1000.0)
                for _ in range(8):
                    while True:
                        try:
                            _, _, job = q.get_nowait()
                        except queue.Empty:
                            break
                        if job.cancelled:
                            job.future.set_exception(asyncio.CancelledError())
                            self.metrics.add("cancelled")
                            continue
                        batch.append(job)
                    if q.empty():
                        break
                break
            if drained:
                continue
            waits = []
            if q_ms > 0:
                waits.append(max(0.0, q_ms / 1000.0 - (now - last)))
            if h_ms > 0:
                waits.append(max(0.0, h_ms / 1000.0 - (now - start)))
            wait = min(waits) if waits else 0.001
            with self.cond:
                self.cond.wait(timeout=min(max(wait, 0.0), 0.01))
        if not use_buckets or len(batch) <= 1:
            return batch
        # form batch within one bucket; requeue rest
        groups: dict[int, list[Job]] = {}
        for j in batch:
            groups.setdefault(self._frame_bucket(j), []).append(j)
        # pick bucket with most rows, tie by smallest bucket (lower latency)
        pick = sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))[0][0]
        chosen = groups[pick][:limit]
        rest = [j for b, js in groups.items() for j in (js if b != pick else js[limit:])]
        for j in rest:
            self.queues[cls].put_nowait((j.priority, j.seq, j))
        with self.cond:
            self.cond.notify_all()
        return chosen

    def _execute(self, batch: list[Job]) -> None:
        active = [job for job in batch if not job.cancelled]
        for job in batch:
            if job.cancelled:
                job.future.set_exception(asyncio.CancelledError())
                self.metrics.add("cancelled")
        if not active:
            return
        keys = {job.profile_id for job in active}
        profile_id = next(iter(keys)) if len(keys) == 1 else None
        self._execute_group(active, profile_id)
        if os.getenv("ARSENAL_EMPTY_CACHE") == "1":
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass

    def _execute_group(self, jobs: list[Job], profile_id: str | None) -> None:
        texts = [text for job in jobs for text in job.texts]
        owners = [job for job in jobs for _ in job.texts]
        frames = [job.max_frames for job in jobs]
        max_frames = None if any(f is None for f in frames) else max(frames)
        stop = jobs[0].stop if len(jobs) == 1 else None
        for job in jobs:
            job.started_at = time.monotonic()
            job.t["batch_start"] = time.perf_counter_ns()

        def relay(row: int, frame: Any, elapsed: float) -> None:
            job = owners[row]
            now = time.monotonic()
            if job.first_chunk_at is None:
                job.first_chunk_at = now
                job.t.setdefault("first_emit", time.perf_counter_ns())
            if job.on_chunk is not None:
                job.on_chunk(frame, elapsed)

        def on_stage(row: int, name: str, at: float) -> None:
            ns = int(at * 1e9)
            if row < 0:
                for j in jobs:
                    j.t.setdefault(name, ns)
            else:
                owners[row].t[name] = ns

        try:
            profile_ids = [
                job.profile_id for job in jobs for _ in job.texts
            ]
            vram = None
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.synchronize()
                    torch.cuda.reset_peak_memory_stats()
                    a0 = torch.cuda.memory_allocated() / (1024 * 1024)
                    r0 = torch.cuda.memory_reserved() / (1024 * 1024)
                    vram = (a0, r0)
            except Exception:
                vram = None
            for j in jobs:
                j.t["synth_start"] = time.perf_counter_ns()
            modes = {j.stream_mode for j in jobs}
            stream_mode = next(iter(modes)) if len(modes) == 1 else "normal"
            synth_kwargs: dict[str, Any] = {
                "texts": texts,
                "max_frames": max_frames,
                "stop": stop,
                "profile_id": profile_id,
                "profile_ids": profile_ids,
                "on_chunk": relay,
                "on_stage": on_stage,
            }
            if self.has_stream_mode_arg:
                synth_kwargs["stream_mode"] = stream_mode
            prof = None
            if os.getenv("ARSENAL_PROFILE") == "1" and not getattr(self, "_profiled", False):
                from torch.profiler import ProfilerActivity, profile

                self._profiled = True
                prof = profile(
                    activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA],
                    record_shapes=False,
                )
                prof.__enter__()
            try:
                audio = self.engine.synthesize(**synth_kwargs)
            finally:
                if prof is not None:
                    prof.__exit__(None, None, None)
                    print(
                        "PROFILE_TABLE\n"
                        + prof.key_averages().table(
                            sort_by="cuda_time_total", row_limit=30
                        ),
                        flush=True,
                    )
            for j in jobs:
                j.t["synth_end"] = time.perf_counter_ns()
            _stream_for = getattr(self.engine, "_stream_for", None)
            quality = getattr(self, "has_stream_mode_arg", False) and quality_stream_raw(stream_mode)
            if _stream_for is not None and (profile_id is not None or len({j.profile_id for j in jobs}) == 1):
                if quality and hasattr(self.engine, "_mode_stream"):
                    _trunc_stream = self.engine._mode_stream(profile_id, stream_mode)
                else:
                    _trunc_stream = _stream_for(profile_id)
            else:
                _trunc_stream = getattr(self.engine, "mixed_stream", None)
            trunc = list(getattr(_trunc_stream, "last_truncated_rows", []) or []) if _trunc_stream is not None else []
            if trunc:
                for r in trunc:
                    if 0 <= r < len(owners):
                        owners[r].cap_hit = True
            if vram is not None:
                try:
                    import torch
                    torch.cuda.synchronize()
                    a1 = torch.cuda.memory_allocated() / (1024 * 1024)
                    r1 = torch.cuda.memory_reserved() / (1024 * 1024)
                    p1 = torch.cuda.max_memory_allocated() / (1024 * 1024)
                    self.metrics.record_vram(vram[0], a1, p1, r1)
                except Exception:
                    pass
        except Exception as exc:
            if vram is not None:
                try:
                    import torch
                    torch.cuda.synchronize()
                    a1 = torch.cuda.memory_allocated() / (1024 * 1024)
                    p1 = torch.cuda.max_memory_allocated() / (1024 * 1024)
                    r1 = torch.cuda.memory_reserved() / (1024 * 1024)
                    self.metrics.record_vram(vram[0], a1, p1, r1)
                except Exception:
                    pass
            self.metrics.add("failed")
            self.metrics.add_error(str(exc))
            for job in jobs:
                if not job.future.done():
                    job.future.set_exception(exc)
            return
        offset = 0
        for job in jobs:
            count = len(job.texts)
            part = audio[offset : offset + count]
            offset += count
            now = time.monotonic()
            started = job.started_at or now
            first = None
            if job.first_chunk_at is not None:
                first = (job.first_chunk_at - job.created_at) * 1000.0
            self.metrics.record(
                (started - job.created_at) * 1000.0, first, (now - job.created_at) * 1000.0
            )
            if first is not None:
                self.metrics.record_first_class(job.job_class.value, first)
            if job.job_class is JobClass.CALL_FIRST:
                if first is not None:
                    self.metrics.record_call_first(first)
                wait = (started - job.created_at) * 1000.0
                self.metrics.record_call_wait(wait)
                self.metrics.record_call_wait_behind_normal(job.created_at, wait)
            self.metrics.record_timeline(job.t, first_only=True)
            if job.cancelled:
                job.future.set_exception(asyncio.CancelledError())
                self.metrics.add("cancelled")
            else:
                if (
                    job.mode == CALL_MODE
                    and job.job_class is JobClass.CALL_CONT
                    and len(part) == 1
                ):
                    job.pcm = pcm_bytes(part[0])
                job.future.set_result(part)
                self.metrics.add("completed")


def concat_audio(parts: list[Any]) -> Any:
    if len(parts) == 1:
        return parts[0]
    arrays = []
    for part in parts:
        if hasattr(part, "detach"):
            part = part.detach().float().cpu().numpy()
        arrays.append(np.asarray(part, dtype="float32"))
    return np.concatenate(arrays)



def _norm_text(s: str) -> str:
    import re
    return re.sub(r"\s+", " ", " ".join(re.findall(r"[a-z0-9']+", (s or "").lower()))).strip()


def _assert_text_integrity(input_text: str, chunk_texts: list[str]) -> None:
    a = _norm_text(input_text)
    b = _norm_text(" ".join(chunk_texts))
    if a != b:
        raise HTTPException(status_code=500, detail=f"text integrity failed: in={a!r} out={b!r}")

def pcm_bytes(samples: Any) -> bytes:
    if hasattr(samples, "detach"):
        samples = samples.detach().float().cpu().numpy()
    data = np.clip(np.asarray(samples, dtype="float32"), -1.0, 1.0)
    return (data * 32767.0).astype("<i2").tobytes()


def wav_bytes(samples: Any, sample_rate: int) -> bytes:
    if hasattr(samples, "detach"):
        samples = samples.detach().float().cpu().numpy()
    data = np.clip(np.asarray(samples, dtype="float32"), -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm)
    return buf.getvalue()


def _stats_list(values: list[float]) -> dict[str, float]:
    if not values:
        return {"count": 0, "p50": 0.0, "p95": 0.0, "max": 0.0}
    data = sorted(values)
    return {
        "count": len(data),
        "p50": round(data[len(data) // 2], 2),
        "p95": round(data[min(len(data) - 1, int(len(data) * 0.95))], 2),
        "max": round(data[-1], 2),
    }


def _vram_mb() -> dict[str, float]:
    try:
        import torch
        if torch.cuda.is_available():
            return {
                "alloc": round(torch.cuda.memory_allocated() / 1e6, 1),
                "reserved": round(torch.cuda.memory_reserved() / 1e6, 1),
            }
    except Exception:
        pass
    return {"alloc": 0.0, "reserved": 0.0}


class TTSEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.stream = None
        self.model = None
        self.profiles: dict[str, str] = {}
        self.voice_refs: dict[str, str] = {}
        self.voice_ref_streams: dict[str, Any] = {}
        self.profile_streams: dict[str, Any] = {}
        self.mode_streams: dict[tuple[str | None, str], Any] = {}
        self.fallback_streams: dict[Any, Any] = {}
        self.mixed_stream: Any = None
        self.profile_voices: dict[str, Any] = {}
        self.default_is_profile = False
        self.prewarm_ms = 0.0
        self.ready = False
        self._voice_lock = threading.RLock()
        self._env_profiles: dict[str, str] = {}
        self._env_refs: dict[str, str] = {}
        self.registry_path = registry_path()
        self.registry_mtime = 0.0
        self._last_registry_check = 0.0
        self.max_voice_entries = max_entries()

    def load(self) -> None:
        import logging
        import sys
        from pathlib import Path

        import torch

        code_root = Path(__file__).resolve().parents[1]
        model_dir = Path(os.getenv("ARSENAL_MODEL_DIR", code_root / "model"))
        sys.path.insert(0, str(code_root))
        extra = os.getenv("ARSENAL_POCKET_TTS")
        if extra:
            sys.path.insert(0, extra)
        old = os.getcwd()
        os.chdir(model_dir)
        logging.disable(logging.CRITICAL)
        try:
            nt = os.getenv("ARSENAL_TORCH_THREADS")
            if nt:
                torch.set_num_threads(max(1, int(nt)))
            from pocket_tts import TTSModel

            from batch.batched_stream import BatchedStream
            from batch.fp16 import enable_fp16_backbone
            from batch.fp16_weights import load_fp16_weights

            model = TTSModel.load_model(config="config.yaml").to("cuda").eval()
            enable_fp16_backbone(model, mimi_fp16=True)
            weights = Path("fp16_weights.pt")
            if weights.exists():
                load_fp16_weights(model, weights)
            if os.getenv("ARSENAL_FP8") == "1":
                try:
                    import torchao
                    from torchao.quantization import quantize_

                    try:
                        from torchao.quantization import (
                            float8_dynamic_activation_float8_weight as _cfg,
                        )
                    except ImportError:
                        from torchao.quantization import (
                            Float8DynamicActivationFloat8WeightConfig as _cfg,
                        )
                    quantize_(model.flow_lm, _cfg())
                    print(
                        f"FLOW_LM_FP8 ok torchao={torchao.__version__}", flush=True
                    )
                except Exception as exc:
                    print(f"FLOW_LM_FP8 failed: {exc}", flush=True)
            compile_mode = os.getenv("ARSENAL_COMPILE", "").strip()
            if compile_mode:
                torch._dynamo.config.suppress_errors = True
                model.flow_lm = torch.compile(model.flow_lm, mode=compile_mode)
                logging.disable(logging.NOTSET)
                print(f"FLOW_LM_COMPILED mode={compile_mode}", flush=True)
                logging.disable(logging.CRITICAL)
            kwargs: dict[str, Any] = {
                "model": model,
                "max_tokens": int(os.getenv("ARSENAL_MAX_TOKENS", "120")),
                "max_first_tokens": int(os.getenv("ARSENAL_FIRST_TOKENS", "16")),
                "max_allowed_frames": int(os.getenv("ARSENAL_MAX_FRAMES", "192")),
            }
            profile = os.getenv("ARSENAL_VOICE_PROFILE")
            if profile:
                kwargs["voice_profile"] = profile
            else:
                voice = os.getenv(
                    "ARSENAL_VOICE",
                    str(code_root / "probes" / "ref" / "voice.wav"),
                )
                kwargs["voice"] = voice
                kwargs["voice_seconds"] = float(os.getenv("ARSENAL_VOICE_SECONDS", "4.0"))
                self.voice_refs["default"] = voice
            self.stream = BatchedStream(**kwargs)
            self.stream.stream(["Ready."], max_frames=1)
            self.model = model
            self._cls = BatchedStream
            self.default_is_profile = bool(profile)
            raw = os.getenv("ARSENAL_VOICE_PROFILES", "")
            for part in raw.replace(",", ";").split(";"):
                if "=" not in part:
                    continue
                name, path = part.split("=", 1)
                if name.strip() and path.strip():
                    self._env_profiles[name.strip()] = path.strip()
            raw_refs = os.getenv("ARSENAL_VOICE_REFS", "")
            for part in raw_refs.replace(",", ";").split(";"):
                if "=" not in part:
                    continue
                name, path = part.split("=", 1)
                if name.strip() and path.strip():
                    self._env_refs[name.strip()] = path.strip()
            self._apply_voice_registry(force=True)
            from batch.boot import maybe_prewarm

            prewarm_transliteration()
            n = int(os.getenv("ARSENAL_PREWARM_B", "192"))
            try:
                torch.cuda.synchronize()
                print(f"VRAM load alloc={torch.cuda.memory_allocated()/1024**2:.0f}MB reserved={torch.cuda.memory_reserved()/1024**2:.0f}MB", flush=True)
            except Exception:
                pass
            self.prewarm_ms = maybe_prewarm(self.stream, ["Ready."] * max(1, n))
            torch.cuda.synchronize()
            try:
                print(f"VRAM prewarm alloc={torch.cuda.memory_allocated()/1024**2:.0f}MB reserved={torch.cuda.memory_reserved()/1024**2:.0f}MB peak={torch.cuda.max_memory_allocated()/1024**2:.0f}MB", flush=True)
            except Exception:
                pass
            self.ready = True
        finally:
            os.chdir(old)

    def _registry_timestamp(self) -> float:
        try:
            return self.registry_path.stat().st_mtime
        except OSError:
            return 0.0

    def _apply_voice_registry(self, force: bool = False) -> None:
        import logging

        data = load_registry(self.registry_path)
        combined_profiles = dict(self._env_profiles)
        combined_refs = dict(self._env_refs)
        combined_profiles.update(data["profiles"])
        combined_refs.update(data["refs"])
        merged = {"profiles": combined_profiles, "refs": combined_refs}
        limited = enforce_limit(merged, self.max_voice_entries)
        if len(limited["profiles"]) + len(limited["refs"]) < len(combined_profiles) + len(combined_refs):
            logging.getLogger(__name__).warning(
                "voice registry capped at %s entries", self.max_voice_entries
            )
        with self._voice_lock:
            self.profiles = limited["profiles"]
            self.voice_refs = {"default": self.voice_refs.get("default", "")} if self.voice_refs.get("default") else {}
            self.voice_refs.update(limited["refs"])
            self.voice_refs = {k: v for k, v in self.voice_refs.items() if v}
            self.registry_mtime = self._registry_timestamp()

    def maybe_reload_voices(self) -> None:
        now = time.monotonic()
        if now - self._last_registry_check < 2.0:
            return
        self._last_registry_check = now
        if self._registry_timestamp() != self.registry_mtime:
            self._apply_voice_registry()

    def clear_voice_streams(self, empty_cache: bool = True) -> None:
        with self._voice_lock:
            self.profile_streams.clear()
            self.voice_ref_streams.clear()
            self.mode_streams.clear()
            self.fallback_streams.clear()
            self.profile_voices.clear()
            self.mixed_stream = None
        try:
            from batch import batched_stream

            batched_stream._VOICE_MEM.clear()
        except Exception:
            pass
        if empty_cache:
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass

    def reload_assets(self, clear_streams: bool = False) -> dict[str, Any]:
        text_normalize_module.reload_tables()
        translit_module.reload()
        self._apply_voice_registry(force=True)
        if clear_streams:
            self.clear_voice_streams()
        return {
            "profiles": len(self.profiles),
            "voice_refs": len(self.voice_refs),
            "voice_registry": str(self.registry_path),
        }

    def has_profile(self, profile_id: str) -> bool:
        import os as _os

        text = str(profile_id)
        if text.startswith("ref:"):
            path = self.voice_refs.get(text[4:])
        else:
            path = self.profiles.get(text)
        return bool(path and _os.path.exists(path))

    def _profile_stream(self, profile_id: str) -> Any:
        with self._voice_lock:
            if not self.has_profile(profile_id):
                raise ValueError(f"unknown voice profile {profile_id!r}")
            stream = self.profile_streams.get(profile_id)
            if stream is None:
                stream = self._cls(
                    self.model,
                    voice_profile=self.profiles[profile_id],
                    max_tokens=int(os.getenv("ARSENAL_MAX_TOKENS", "120")),
                    max_first_tokens=int(os.getenv("ARSENAL_FIRST_TOKENS", "16")),
                    max_allowed_frames=int(os.getenv("ARSENAL_MAX_FRAMES", "192")),
                )
                self.profile_streams[profile_id] = stream
            return stream

    def _is_conditioned(self, profile_id: str | None) -> bool:
        if profile_id is None:
            return self.default_is_profile
        return not str(profile_id).startswith("ref:")

    def _voice_ref_stream(self, voice_id: str) -> Any:
        key = f"ref:{voice_id}"
        with self._voice_lock:
            stream = self.voice_ref_streams.get(key)
            if stream is None:
                path = self.voice_refs.get(voice_id)
                if not path or not os.path.exists(path):
                    raise ValueError(f"unknown voice reference {voice_id!r}")
                stream = self._cls(
                    self.model,
                    voice=path,
                    voice_seconds=float(os.getenv("ARSENAL_VOICE_SECONDS", "4.0")),
                    max_tokens=int(os.getenv("ARSENAL_MAX_TOKENS", "120")),
                    max_first_tokens=int(os.getenv("ARSENAL_FIRST_TOKENS", "16")),
                    max_allowed_frames=int(os.getenv("ARSENAL_MAX_FRAMES", "192")),
                )
                self.voice_ref_streams[key] = stream
            return stream

    def _stream_for(self, profile_id: str | None) -> Any:
        if profile_id is None:
            return self.stream
        text = str(profile_id)
        if text.startswith("ref:"):
            return self._voice_ref_stream(text[4:])
        return self._profile_stream(text)

    def _mode_stream(self, profile_id: str | None, mode: str) -> Any:
        key = (profile_id, mode)
        with self._voice_lock:
            stream = self.mode_streams.get(key)
            if stream is None:
                source = self._stream_for(profile_id)
                settings = CALL_STREAM_SETTINGS[mode]
                stream = copy.copy(source)
                stream.max_first_tokens = settings["max_first_tokens"]
                stream.max_allowed_frames = settings["max_allowed_frames"]
                stream.max_tokens = settings["max_tokens"]
                stream._chunk_cache = {}
                stream._ids_cache = dict(source._ids_cache)
                stream.last_truncated_rows = []
                self.mode_streams[key] = stream
            return stream

    def _normal_stream(self, profile_id: str | None) -> Any:
        key = ("default",) if profile_id is None else profile_id
        with self._voice_lock:
            stream = self.fallback_streams.get(key)
            if stream is None:
                source = self._stream_for(profile_id)
                stream = copy.copy(source)
                stream.voice_state = None
                stream._ids_cache = dict(source._ids_cache)
                stream._chunk_cache = dict(getattr(source, "_chunk_cache", {}))
                stream.last_truncated_rows = []
                self.fallback_streams[key] = stream
            return stream

    def _profile_voice(self, profile_id: str) -> Any:
        with self._voice_lock:
            voice = self.profile_voices.get(profile_id)
            if voice is None:
                text = str(profile_id)
                if text.startswith("ref:"):
                    voice = self._voice_ref_stream(text[4:]).voice[0]
                else:
                    import torch

                    data = torch.load(
                        self.profiles[text], map_location="cpu", weights_only=True
                    )
                    voice = data["voice_emb"][0].to(self.stream.voice.device)
                self.profile_voices[profile_id] = voice
            return voice

    def _mixed_stream(self) -> Any:
        with self._voice_lock:
            if self.mixed_stream is None:
                self.mixed_stream = self._cls(
                    self.model,
                    voices=[],
                    max_tokens=int(os.getenv("ARSENAL_MAX_TOKENS", "120")),
                    max_first_tokens=int(os.getenv("ARSENAL_FIRST_TOKENS", "16")),
                    max_allowed_frames=int(os.getenv("ARSENAL_MAX_FRAMES", "192")),
                )
            return self.mixed_stream

    def chunks_for(self, text: str, profile_id: str | None = None) -> list[str]:
        if self.stream is None:
            raise RuntimeError("engine is not loaded")
        return self._stream_for(profile_id)._text_chunks(text)

    def batch_key(self, text: str, profile_id: str | None = None) -> Any:
        conditioned = self._is_conditioned(profile_id)
        if not conditioned:
            return None
        stream = self._stream_for(profile_id)
        first = stream._text_chunks(text)[0]
        return len(stream._text_ids(first))

    def synthesize(
        self,
        texts: list[str],
        max_frames: int | None = None,
        stop: Any = None,
        profile_id: str | None = None,
        profile_ids: list[str | None] | None = None,
        on_chunk: Callable[..., None] | None = None,
        on_stage: Callable[..., None] | None = None,
        stream_mode: str = "normal",
    ) -> list[Any]:
        if self.stream is None:
            raise RuntimeError("engine is not loaded")
        if profile_ids is not None and len(set(profile_ids)) > 1:
            stream = self._mixed_stream()
            stream.voices = [
                self._profile_voice(pid) if pid is not None else self.stream.voice[0]
                for pid in profile_ids
            ]
            return stream.stream(
                texts, max_frames=max_frames, stop=stop, on_chunk=on_chunk, on_stage=on_stage
            )
        stream = self._stream_for(profile_id)
        if quality_stream_raw(stream_mode):
            stream = self._mode_stream(profile_id, stream_mode)
        conditioned = self._is_conditioned(profile_id)
        if conditioned and len(texts) > 1:
            keys = {self.batch_key(text, profile_id) for text in texts}
            if len(keys) > 1:
                stream = self._normal_stream(profile_id)
        return stream.stream(
            texts, max_frames=max_frames, stop=stop, on_chunk=on_chunk, on_stage=on_stage
        )


class TTSRequest(BaseModel):
    text: str = Field(min_length=1)
    max_frames: int | None = Field(default=None, ge=1)
    voice_profile: str | None = None
    voice: str | None = None
    lang: str | None = None
    accent: str | None = None


class BatchRequest(BaseModel):
    texts: list[str] = Field(min_length=1)
    max_frames: int | None = Field(default=None, ge=1)
    voice_profile: str | None = None
    voice: str | None = None
    lang: str | None = None
    accent: str | None = None


def _check_accent(value: str | None) -> str:
    accent = value or os.getenv("ARSENAL_ACCENT", DEFAULT_ACCENT)
    if accent not in ACCENTS:
        raise HTTPException(status_code=422, detail="unsupported accent")
    return accent


@lru_cache(maxsize=8192)
def _normalized_cached(
    text: str, lang: str | None, default: str, chosen: str
) -> str:
    resolved = resolve_lang(text, lang, default)
    spoken = normalize_text(text, resolved)
    return transliterate_spoken(spoken, resolved, chosen)


def _normalized(text: str, lang: str | None = None, accent: str | None = None) -> str:
    default = os.getenv("ARSENAL_TEXT_LANG", "en")
    chosen = accent or os.getenv("ARSENAL_ACCENT", DEFAULT_ACCENT)
    if chosen not in ACCENTS:
        raise HTTPException(status_code=422, detail="unsupported accent")
    return _normalized_cached(text, lang, default, chosen)


def create_app(
    engine: Any | None = None,
    settings: Settings | None = None,
    start_engine: bool = True,
) -> FastAPI:
    settings = settings or Settings.from_env()
    metrics = Metrics()
    worker_sock = os.getenv("ARSENAL_WORKER_SOCK", "").strip()
    worker_socks = os.getenv("ARSENAL_WORKER_SOCKS", "").strip()
    if worker_socks:
        items = [item.strip() for item in worker_socks.split(",") if item.strip()]
        if items:
            worker_sock = items[os.getpid() % len(items)]
    worker_mode = os.getenv("ARSENAL_WORKER_MODE", "").strip().lower()
    remote_frontend = bool(worker_sock) and worker_mode != "gpu"
    if remote_frontend:
        from batch.ipc import RemoteBatchWorker

        engine = engine or TTSEngine(settings)
        worker = RemoteBatchWorker(worker_sock, metrics)
    else:
        engine = engine or TTSEngine(settings)
        worker = BatchWorker(
            engine, settings.max_batch, settings.max_queue, settings.max_rows, metrics
        )
    app = FastAPI(title="arsenal-tts")
    app.state.engine = engine
    app.state.worker = worker
    app.state.metrics = metrics
    app.state.settings = settings
    app.state.start_engine = start_engine and not remote_frontend
    app.state.chunk_cache = ChunkCache()
    app.state.remote_frontend = remote_frontend
    app.state.worker_sock = worker_sock

    app.state.started_at = time.monotonic()

    @app.on_event("startup")
    def load_engine() -> None:
        app.state.started_at = time.monotonic()
        if app.state.start_engine and hasattr(engine, "load"):
            try:
                engine.load()
            except Exception:
                engine.ready = False

    @app.on_event("shutdown")
    async def shutdown_engine() -> None:
        drain_s = float(os.getenv("ARSENAL_SHUTDOWN_DRAIN_S", "20"))
        try:
            await _wait_drained(timeout_s=drain_s, empty_cache=True)
        finally:
            worker.stop(timeout_s=5.0)

    def _resolve_voice(voice_profile: str | None, voice: str | None) -> str | None:
        getattr(engine, "maybe_reload_voices", lambda: None)()
        if voice_profile:
            return voice_profile
        if voice:
            ref = f"ref:{voice}"
            if getattr(engine, "has_profile", lambda _: False)(ref):
                return ref
            return voice
        return None

    def validate(
        texts: list[str], profile_id: str | None = None, max_frames: int | None = None
    ) -> None:
        if len(texts) > settings.max_texts:
            raise HTTPException(status_code=413, detail="too many texts")
        for text in texts:
            if not text.strip():
                raise HTTPException(status_code=422, detail="empty text")
            if len(text) > settings.max_chars:
                raise HTTPException(status_code=413, detail="text is too long")
        if max_frames is not None and max_frames > settings.max_frames:
            raise HTTPException(status_code=413, detail="max_frames is too large")
        if profile_id is not None:
            if not getattr(engine, "has_profile", lambda _: False)(profile_id):
                raise HTTPException(status_code=400, detail="unknown voice profile")

    def _note_arrival(request: Request) -> None:
        sent = request.headers.get("x-sent-at")
        if not sent:
            return
        try:
            metrics.record_arrival(int(sent), request.headers.get("x-burst-id"))
        except Exception:
            pass

    async def wait_for(job: Job, request: Request) -> list[Any]:
        wrapped = asyncio.wrap_future(job.future)
        deadline = time.monotonic() + settings.timeout_s
        while True:
            if await request.is_disconnected():
                job.cancelled = True
                job.stop.set()
                metrics.add("cancelled")
                raise HTTPException(status_code=499, detail="client disconnected")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                job.cancelled = True
                job.stop.set()
                metrics.add("cancelled")
                raise HTTPException(status_code=504, detail="request timed out")
            done, _ = await asyncio.wait({wrapped}, timeout=min(0.1, remaining))
            if done:
                try:
                    return wrapped.result()
                except asyncio.CancelledError as exc:
                    raise HTTPException(status_code=499, detail="request cancelled") from exc
                except ValueError as exc:
                    raise HTTPException(status_code=413, detail=str(exc)) from exc
                except Exception:
                    logging.getLogger(__name__).exception("tts job failed")
                    raise HTTPException(status_code=500, detail="internal error") from None

    def _asset_status() -> dict[str, Any]:
        norm_default = os.path.join(os.path.dirname(__file__), "normalize_tables.json")
        transit_default = os.path.join(os.path.dirname(__file__), "transliteration", "data")
        norm_env = os.getenv("ARSENAL_NORMALIZE_TABLES")
        transit_env = os.getenv("ARSENAL_TRANSIT_DATA")
        norm = norm_env if norm_env and os.path.exists(norm_env) else norm_default
        transit = transit_env if transit_env and os.path.isdir(transit_env) else transit_default
        reg = str(getattr(engine, "registry_path", registry_path()))
        return {
            "normalize_path": norm,
            "normalize_ok": os.path.exists(norm),
            "transliteration_path": transit,
            "transliteration_ok": os.path.isdir(transit),
            "voice_registry_path": reg,
            "voice_registry_ok": os.path.exists(reg),
        }

    @app.get("/health")
    def health() -> JSONResponse:
        assets = _asset_status()
        remote = getattr(app.state, "remote_frontend", False)
        if remote:
            rh = worker.remote_health() if hasattr(worker, "remote_health") else {}
            ready = bool(rh.get("ready")) and assets["normalize_ok"] and assets["transliteration_ok"]
            payload = {
                "ready": ready,
                "version": BUILD_VERSION,
                "model": os.getenv("ARSENAL_MODEL_DIR", "unknown"),
                "device": "remote-gpu",
                "gpu": None,
                "uptime_s": round(time.monotonic() - app.state.started_at, 1),
                "voice_profiles": 0,
                "voice_refs": 0,
                "max_voice_entries": 0,
                "assets": assets,
                "queue_depth": rh.get("queue_depth", worker.depth),
                "max_queue": settings.max_queue,
                "prewarm_ms": 0.0,
                "metrics": rh.get("metrics", metrics.snapshot()),
                "active_call_sessions": rh.get("active_call_sessions", 0),
            }
            return JSONResponse(payload, status_code=200 if ready else 503)
        ready = bool(getattr(engine, "ready", False)) and assets["normalize_ok"] and assets["transliteration_ok"]
        payload = {
            "ready": ready,
            "version": BUILD_VERSION,
            "model": os.getenv("ARSENAL_MODEL_DIR", "unknown"),
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "uptime_s": round(time.monotonic() - app.state.started_at, 1),
            "voice_profiles": len(getattr(engine, "profiles", {})),
            "voice_refs": len(getattr(engine, "voice_refs", {})),
            "max_voice_entries": int(getattr(engine, "max_voice_entries", 0)),
            "assets": assets,
            "queue_depth": worker.depth,
            "max_queue": settings.max_queue,
            "prewarm_ms": round(float(getattr(engine, "prewarm_ms", 0.0)), 1),
            "metrics": metrics.snapshot(),
        }
        return JSONResponse(payload, status_code=200 if ready else 503)

    @app.post("/admin/reload")
    async def admin_reload(request: Request) -> dict[str, Any]:
        token = os.getenv("ARSENAL_ADMIN_TOKEN", "")
        supplied = request.headers.get("x-admin-token", "")
        if not token or not hmac.compare_digest(token, supplied):
            raise HTTPException(status_code=404, detail="not found")
        getattr(engine, "maybe_reload_voices", lambda: None)()
        _normalized_cached.cache_clear()
        clear = request.query_params.get("clear_streams") == "1"
        reload_fn = getattr(engine, "reload_assets", None)
        if reload_fn is not None:
            result = reload_fn(clear_streams=clear)
        else:
            result = {"profiles": len(getattr(engine, "profiles", {}))}
        return {"ok": True, **result}

    @app.get("/metrics")
    def metrics_view() -> dict[str, Any]:
        remote = getattr(app.state, "remote_frontend", False)
        local = metrics.snapshot()
        if remote and hasattr(worker, "remote_metrics"):
            rm = worker.remote_metrics()
            merged = dict(rm.get("metrics") or {})
            for key, value in local.items():
                if key.startswith("ws_"):
                    merged[key] = value
            return {
                "version": BUILD_VERSION,
                "metrics": merged,
                "frontend_metrics": local,
                "queue_depth": rm.get("queue_depth", worker.depth),
                "active_call_sessions": rm.get("active_call_sessions", worker.active_call_sessions),
                "max_batch": settings.max_batch,
                "max_rows": settings.max_rows,
                "max_queue": settings.max_queue,
                "max_frames": settings.max_frames,
                "batch_window_ms": int(os.getenv("ARSENAL_BATCH_WINDOW_MS", "150")),
                "accent": os.getenv("ARSENAL_ACCENT", DEFAULT_ACCENT),
                "indic_lite_always_on": True,
                "voice_profiles": rm.get("voice_profiles", []),
                "voice_refs": rm.get("voice_refs", []),
            }
        getattr(engine, "maybe_reload_voices", lambda: None)()
        return {
            "version": BUILD_VERSION,
            "metrics": metrics.snapshot(),
            "queue_depth": worker.depth,
            "max_batch": settings.max_batch,
            "max_rows": settings.max_rows,
            "max_queue": settings.max_queue,
            "max_frames": settings.max_frames,
            "batch_window_ms": int(os.getenv("ARSENAL_BATCH_WINDOW_MS", "150")),
            "accent": os.getenv("ARSENAL_ACCENT", DEFAULT_ACCENT),
            "indic_lite_always_on": True,
            "voice_profiles": sorted(getattr(engine, "profiles", {})),
            "voice_refs": sorted(getattr(engine, "voice_refs", {})),
        }

    @app.get("/debug/reset")
    def debug_reset() -> dict[str, Any]:
        if os.getenv("ARSENAL_DEBUG") != "1":
            raise HTTPException(status_code=404, detail="not found")
        metrics.reset()
        if getattr(app.state, "remote_frontend", False) and hasattr(worker, "reset_metrics"):
            worker.reset_metrics()
        return {"ok": True}

    @app.post("/tts")
    async def tts(body: TTSRequest, request: Request) -> Response:
        t0 = time.perf_counter_ns()
        _note_arrival(request)
        accent = _check_accent(body.accent)
        voice_id = _resolve_voice(body.voice_profile, body.voice)
        body.text = _normalized(body.text, body.lang, accent)
        validate([body.text], voice_id, body.max_frames)
        t_validate = time.perf_counter_ns()
        call_mode = request.query_params.get("mode") == "call"
        if call_mode:
            stream = engine._stream_for(voice_id)
            requested = int(request.query_params.get("first_max_frames", "0") or 0)
            est = estimate_first_max_frames(stream, body.text)
            audio_cap = body.max_frames or settings.max_frames
            first_frames = requested if requested > 0 else int(os.getenv("ARSENAL_CALL_FIRST_MAX_FRAMES", "24"))
            first_frames = max(16, min(first_frames, audio_cap))
            cache: ChunkCache = app.state.chunk_cache
            chunks = await asyncio.get_running_loop().run_in_executor(
                _CHUNK_POOL, cache.get_or_split, (body.text, first_frames),
                lambda: split_call_text(stream, body.text, first_frames),
            )
        else:
            chunks = await asyncio.get_running_loop().run_in_executor(
                _CHUNK_POOL, engine.chunks_for, body.text, voice_id
            )
        t1 = time.perf_counter_ns()
        metrics.record_chunk((t1 - t_validate) / 1e6)
        parts: list[Any] = []
        chunk_logs=[]
        call_mode = request.query_params.get("mode") == "call"
        for i, chunk in enumerate(chunks):
            mf = body.max_frames
            if call_mode:
                est = estimate_first_max_frames(engine._stream_for(voice_id), chunk)
                mf = max(24, min(int(est), body.max_frames or settings.max_frames))
            try:
                job = worker.submit([chunk], mf, voice_id, priority=0, mode=CALL_MODE if call_mode else "normal",
                                    job_class=JobClass.CALL_FIRST if call_mode and i==0 else (JobClass.CALL_CONT if call_mode else JobClass.NORMAL))
            except QueueFull as exc:
                raise HTTPException(status_code=503, detail="queue is full") from exc
            t_sub = time.perf_counter_ns()
            if i == 0:
                metrics.record_stage_offsets(request.headers.get("x-burst-id"), t0, t_validate, t1, t_sub)
            job.t.setdefault("handler", t0); job.t.setdefault("chunks_done", t1); job.t.setdefault("submit", t_sub)
            audio = await wait_for(job, request)
            arr = audio[0].detach().float().cpu().numpy() if hasattr(audio[0], 'detach') else np.asarray(audio[0], dtype=np.float32)
            parts.append(arr)
            chunk_logs.append({"index":i,"text":chunk,"frames_cap":mf,"cap_hit":bool(getattr(job,'cap_hit',False)),"audio_sec":len(arr)/settings.sample_rate})
            if getattr(job,'cap_hit',False):
                logging.getLogger(__name__).warning(
                    "CAP_HIT /tts chunk=%s frames=%s chars=%s", i, mf, len(chunk)
                )
        if call_mode:
            _assert_text_integrity(body.text, [c["text"] for c in chunk_logs])
            if len(parts) == 1:
                joined = parts[0]
            else:
                joined = join_chunks(parts, sr=settings.sample_rate, pause_ms=100)
                joined = compress_long_pauses(joined, sr=settings.sample_rate)
            data = wav_bytes(torch.from_numpy(joined), settings.sample_rate)
        else:
            data = wav_bytes(concat_audio([torch.from_numpy(p) if not hasattr(p,'dtype') or str(p.dtype).startswith('float') else torch.from_numpy(p.astype('float32')) for p in parts]), settings.sample_rate)
        return Response(content=data, media_type="audio/wav")

    @app.post("/tts/stream")
    async def tts_stream(body: TTSRequest, request: Request) -> StreamingResponse:
        request_start = time.monotonic()
        t_handler = time.perf_counter_ns()
        _note_arrival(request)
        accent = _check_accent(body.accent)
        voice_id = _resolve_voice(body.voice_profile, body.voice)
        body.text = _normalized(body.text, body.lang, accent)
        validate([body.text], voice_id, body.max_frames)
        t_validate = time.perf_counter_ns()
        call_mode = request.query_params.get("mode") == "call"
        if call_mode:
            stream = engine._stream_for(voice_id)
            requested = int(request.query_params.get("first_max_frames", "0") or 0)
            est = estimate_first_max_frames(stream, body.text)
            audio_cap = body.max_frames or settings.max_frames
            first_frames = requested if requested > 0 else int(os.getenv("ARSENAL_CALL_FIRST_MAX_FRAMES", "24"))
            first_frames = max(16, min(first_frames, audio_cap))
            cont_frames = min(
                int(os.getenv("ARSENAL_CALL_CONT_MAX_FRAMES", "192")), audio_cap
            )
            cache: ChunkCache = app.state.chunk_cache
            chunks = await asyncio.get_running_loop().run_in_executor(
                _CHUNK_POOL,
                cache.get_or_split,
                (body.text, first_frames),
                lambda: split_call_text(stream, body.text, first_frames),
            )
        else:
            first_frames = body.max_frames
            cont_frames = body.max_frames
            chunks = await asyncio.get_running_loop().run_in_executor(
                _CHUNK_POOL, engine.chunks_for, body.text, voice_id
            )
        t_chunks = time.perf_counter_ns()
        metrics.record_chunk((t_chunks - t_validate) / 1e6)
        loop = asyncio.get_running_loop()
        chunks_out: asyncio.Queue[bytes | None] = asyncio.Queue(maxsize=64)
        holder: dict[str, Any] = {}
        state: dict[str, Any] = {"index": 0, "job": None, "error": None}
        done = asyncio.Event()

        def put(data: bytes | None) -> None:
            job = holder.get("job")
            if job is not None:
                job.t.setdefault("loop_delivered", time.perf_counter_ns())
            try:
                chunks_out.put_nowait(data)
            except asyncio.QueueFull:
                if job is not None:
                    job.cancelled = True
                    job.stop.set()
                metrics.add("slow_clients")

        def on_chunk(frame: Any, elapsed: float) -> None:
            data = pcm_bytes(frame)
            if data:
                loop.call_soon_threadsafe(put, data)

        def submit_next() -> asyncio.Future[Any]:
            index = state["index"]
            text = chunks[index]
            priority = 0 if index == 0 else 1
            state["index"] = index + 1
            frames = first_frames if index == 0 else cont_frames
            if call_mode:
                cls = JobClass.CALL_FIRST if index == 0 else JobClass.CALL_CONT
                kwargs: dict[str, Any] = {"job_class": cls, "mode": CALL_MODE}
            else:
                kwargs = {"priority": priority}
            try:
                job = worker.submit(
                    [text],
                    frames,
                    voice_id,
                    on_chunk=on_chunk,
                    **kwargs,
                )
            except QueueFull as exc:
                state["error"] = HTTPException(status_code=503, detail="queue is full")
                done.set()
                raise
            t_sub = time.perf_counter_ns()
            job.t.setdefault("handler", t_handler)
            job.t.setdefault("chunks_done", t_chunks)
            job.t.setdefault("submit", t_sub)
            if index == 0:
                metrics.record_stage_offsets(
                    request.headers.get("x-burst-id"), t_handler, t_validate, t_chunks, t_sub
                )
            state["job"] = job
            holder["job"] = job
            done.clear()

            def finished(future: asyncio.Future[Any]) -> None:
                try:
                    future.result()
                except BaseException as exc:
                    state["error"] = exc
                loop.call_soon_threadsafe(done.set)

            wrapped = asyncio.wrap_future(job.future)
            wrapped.add_done_callback(finished)
            return wrapped

        first_wait = submit_next()
        first_task = asyncio.create_task(chunks_out.get())
        done_first, _ = await asyncio.wait(
            {first_task, first_wait},
            timeout=settings.timeout_s,
            return_when=asyncio.FIRST_COMPLETED,
        )
        if not done_first:
            job = state["job"]
            if job is not None:
                job.cancelled = True
                job.stop.set()
            first_task.cancel()
            metrics.add("cancelled")
            raise HTTPException(status_code=504, detail="request timed out")
        if first_wait in done_first and state["error"] is not None:
            first_task.cancel()
            exc = state["error"]
            if isinstance(exc, HTTPException):
                raise exc
            if isinstance(exc, ValueError):
                raise HTTPException(status_code=413, detail=str(exc)) from exc
            logging.getLogger(__name__).exception("tts stream failed")
            raise HTTPException(status_code=500, detail="internal error") from None
        first = await first_task
        if first is None:
            raise HTTPException(status_code=500, detail="no audio")
        fj = state.get("job")
        if fj is not None:
            fj.t.setdefault("first_byte_sent", time.perf_counter_ns())
        metrics.record_request_first((time.monotonic() - request_start) * 1000.0)

        async def generate():
            try:
                job = state["job"]
                yield first
                while True:
                    if await request.is_disconnected():
                        job = state.get("job")
                        if job is not None:
                            job.cancelled = True
                            job.stop.set()
                        metrics.add("cancelled")
                        break
                    if done.is_set():
                        if state["error"] is not None:
                            break
                        if state["index"] >= len(chunks):
                            while not chunks_out.empty():
                                rest = chunks_out.get_nowait()
                                if rest is not None:
                                    yield rest
                            break
                        submit_next()
                        job = state["job"]
                    try:
                        item = await asyncio.wait_for(chunks_out.get(), 0.05)
                    except asyncio.TimeoutError:
                        continue
                    if item is not None:
                        yield item
            finally:
                job = state.get("job")
                if job is not None:
                    job.stop.set()
                if call_mode:
                    worker.exit_call()

        if call_mode:
            worker.enter_call()
        return StreamingResponse(
            generate(),
            media_type="audio/L16",
            headers={
                "X-Sample-Rate": str(settings.sample_rate),
                "X-Channels": "1",
                "Cache-Control": "no-store",
                "X-Accel-Buffering": "no",
            },
        )

    @app.websocket("/ws/tts")
    async def ws_tts(ws: WebSocket) -> None:
        await ws.accept()
        loop = asyncio.get_running_loop()
        skip_control = os.getenv("ARSENAL_WS_NO_CONTROL") == "1"
        cache: ChunkCache = app.state.chunk_cache
        state: dict[str, Any] = {
            "profile": None,
            "started": False,
            "cancelled": False,
            "lang": None,
            "accent": None,
            "stream_mode": resolve_call_stream_mode(),
        }
        try:
            while True:
                msg = await ws.receive_json()
                action = msg.get("type") or msg.get("action")
                if action == "start":
                    if state["started"]:
                        await ws.send_json({"event": "error", "detail": "already started"})
                        continue
                    try:
                        mode = resolve_call_stream_mode(msg.get("stream_mode") or msg.get("mode"))
                    except ValueError as exc:
                        await ws.send_json({"event": "error", "detail": str(exc)})
                        continue
                    profile = _resolve_voice(
                        msg.get("voice_profile"), msg.get("voice")
                    )
                    if (
                        profile is not None
                        and not getattr(app.state, "remote_frontend", False)
                        and not getattr(engine, "has_profile", lambda _: False)(profile)
                    ):
                        await ws.send_json(
                            {"event": "error", "detail": "unknown voice profile"}
                        )
                        continue
                    state["profile"] = profile
                    state["lang"] = msg.get("lang") or state["lang"]
                    requested_accent = msg.get("accent") or os.getenv(
                        "ARSENAL_ACCENT", DEFAULT_ACCENT
                    )
                    if requested_accent not in ACCENTS:
                        await ws.send_json({"event": "error", "detail": "unsupported accent"})
                        continue
                    state["accent"] = requested_accent
                    state["stream_mode"] = mode
                    state["started"] = True
                    state["cancelled"] = False
                    worker.enter_call()
                    await ws.send_json({"event": "started"})
                elif action == "text":
                    if not state["started"]:
                        await ws.send_json({"event": "error", "detail": "send start first"})
                        continue
                    t_arrive_ns = time.perf_counter_ns()
                    recv_spread = None
                    if msg.get("sent_ns"):
                        try:
                            recv_spread = (time.time_ns() - int(msg["sent_ns"])) / 1e6
                        except (TypeError, ValueError):
                            recv_spread = None
                    raw_text = str(msg.get("text") or "")
                    if len(raw_text) > settings.max_chars:
                        await ws.send_json({"event": "error", "detail": "text is too long"})
                        continue
                    text = _normalized(raw_text, state.get("lang"), state.get("accent"))
                    t_norm_ns = time.perf_counter_ns()
                    if not text:
                        await ws.send_json({"event": "error", "detail": "empty text"})
                        continue
                    if getattr(app.state, "remote_frontend", False):
                        frame_q: asyncio.Queue = asyncio.Queue()
                        metrics.record_ws_timing(None, None, recv_spread)

                        def _put_frame(data: bytes) -> None:
                            try:
                                frame_q.put_nowait(data)
                            except asyncio.QueueFull:
                                pass

                        samples = [0]

                        def on_pcm(data: bytes) -> None:
                            samples[0] += len(data) // 2
                            loop.call_soon_threadsafe(_put_frame, data)

                        try:
                            max_frames = max(1, min(int(msg.get("max_frames") or settings.max_frames), settings.max_frames))
                            job = worker.submit(
                                [text],
                                max_frames,
                                profile,
                                job_class=JobClass.CALL_FIRST,
                                mode=state["stream_mode"],
                                stream_mode=state["stream_mode"],
                                on_pcm=on_pcm,
                            )
                        except QueueFull:
                            await ws.send_json({"event": "error", "detail": "queue is full"})
                            continue
                        if not skip_control:
                            await ws.send_json({"event": "chunk_start", "index": 0, "frames": max_frames, "text": text, "stream_mode": state["stream_mode"]})
                        def _deliver_sentinel() -> None:
                            try:
                                frame_q.put_nowait(None)
                            except asyncio.QueueFull:
                                loop.call_later(0.01, _deliver_sentinel)
                        job.future.add_done_callback(lambda _f: loop.call_soon_threadsafe(_deliver_sentinel))
                        while True:
                            item = await frame_q.get()
                            if item is None:
                                break
                            if isinstance(item, (bytes, bytearray)):
                                await ws.send_bytes(item)
                            else:
                                await ws.send_json(item)
                        await ws.send_json({
                            "event": "chunk_done",
                            "index": 0,
                            "text": text,
                            "frames_cap": max_frames,
                            "cap_hit": False,
                            "eos_reached": True,
                            "audio_sec": round(samples[0] / float(settings.sample_rate), 4),
                            "samples": samples[0],
                        })
                        continue
                    profile = state["profile"]
                    try:
                        audio_cap = int(msg.get("max_frames") or settings.max_frames)
                    except (TypeError, ValueError):
                        audio_cap = settings.max_frames
                    audio_cap = max(1, min(audio_cap, settings.max_frames))
                    max_frames = audio_cap
                    first_only = bool(msg.get("first_only"))
                    t_recv_ns = time.perf_counter_ns()
                    sent_ns = msg.get("sent_ns")
                    send_to_recv = None
                    if sent_ns:
                        send_to_recv = (time.time_ns() - int(sent_ns)) / 1e6
                    mode = state["stream_mode"]
                    stream = engine._stream_for(profile)
                    if quality_stream_raw(mode) and hasattr(engine, "_mode_stream"):
                        chunk_stream = engine._mode_stream(profile, mode)
                    else:
                        chunk_stream = stream
                    t_stream_ns = time.perf_counter_ns()
                    quality_cap = CALL_STREAM_SETTINGS[mode]["max_allowed_frames"]
                    if quality_stream_raw(mode):
                        max_frames = max(max_frames, quality_cap)
                    requested = int(msg.get("first_max_frames") or 0)
                    if mode in ("sentence", "latency"):
                        est = 0
                        default_first = "24"
                    else:
                        est = estimate_first_max_frames(chunk_stream, text)
                        default_first = str(est)
                    t_est_ns = time.perf_counter_ns()
                    first_frames = requested if requested > 0 else int(os.getenv("ARSENAL_CALL_FIRST_MAX_FRAMES", default_first))
                    min_frames = int(os.getenv("ARSENAL_LATENCY_MIN_FRAMES", "8")) if mode == "latency" else 24
                    first_frames = max(min_frames, min(first_frames, max_frames))
                    cont_frames = min(
                        int(os.getenv("ARSENAL_CALL_CONT_MAX_FRAMES", "192")), max_frames
                    )
                    chunk_modes = [mode]
                    if mode == "utterance":
                        chunks = [text]
                    elif mode == "sentence":
                        if first_only:
                            chunks = [text]
                        else:
                            chunks = await loop.run_in_executor(_CHUNK_POOL, chunk_stream._text_chunks, text)
                        if chunks:
                            words = chunks[0].split()
                            per = first_chunk_words(chunks[0], first_frames)
                            if len(words) > per:
                                chunks = [" ".join(words[:per]), " ".join(words[per:])] + chunks[1:]
                    elif mode == "latency":
                        words = text.split()
                        per = first_chunk_words(text, audio_cap)
                        first_text = " ".join(words[:per])
                        rest_text = " ".join(words[per:])
                        chunks = [first_text]
                        if rest_text:
                            rest = await loop.run_in_executor(
                                _CHUNK_POOL, chunk_stream._text_chunks, rest_text
                            )
                            chunks.extend(rest)
                            chunk_modes.extend(["sentence"] * len(rest))
                    else:
                        chunks = await loop.run_in_executor(
                            _CHUNK_POOL,
                            cache.get_or_split,
                            (text, first_frames),
                            lambda: split_call_text(chunk_stream, text, first_frames),
                        )
                    t_chunk_ns = time.perf_counter_ns()
                    chunk_meta = []
                    total_samples = 0
                    for index, chunk in enumerate(chunks):
                        if state["cancelled"]:
                            break
                        chunk_mode = chunk_modes[index] if index < len(chunk_modes) else mode
                        cls = JobClass.CALL_FIRST if index == 0 else JobClass.CALL_CONT
                        if mode == "sentence" and index == 0:
                            frames = max(8, min(first_frames, max_frames))
                            est_chunk = 0
                        else:
                            est_chunk = estimate_first_max_frames(chunk_stream, chunk)
                            frames = max(min_frames, min(int(est_chunk), max_frames))
                            if mode == "utterance":
                                frames = min(max_frames, quality_cap)
                            elif mode == "sentence" or (mode == "latency" and chunk_mode == "sentence"):
                                frames = max(24, min(int(est_chunk), CALL_STREAM_SETTINGS["sentence"]["max_allowed_frames"]))
                        # tokens*3+16 policy - generous, no truncation
                        t_submit_ns = time.perf_counter_ns()
                        if index == 0:
                            metrics.record_ws_prep(
                                (t_norm_ns - t_arrive_ns) / 1e6,
                                (t_stream_ns - t_norm_ns) / 1e6,
                                (t_est_ns - t_stream_ns) / 1e6,
                                (t_chunk_ns - t_est_ns) / 1e6,
                                (t_submit_ns - t_chunk_ns) / 1e6,
                            )
                        frame_q: asyncio.Queue = asyncio.Queue(maxsize=512)
                        job_holder: dict[str, Any] = {}
                        frame_lock = threading.Lock()
                        frame_group: list[Any] = []
                        first_frame = True
                        group_size = max(1, int(os.getenv("ARSENAL_WS_FRAME_GROUP", "4")))

                        def _put_frame(data: bytes) -> None:
                            try:
                                frame_q.put_nowait(data)
                            except asyncio.QueueFull:
                                active = job_holder.get("job")
                                if active is not None:
                                    active.cancelled = True
                                    active.stop.set()
                                metrics.add("slow_clients")

                        def _put_blob(data: bytes) -> None:
                            _put_frame(data)

                        def _pcm_group(items: list[Any]) -> bytes:
                            if hasattr(items[0], "detach"):
                                stacked = torch.stack([item.float() for item in items])
                                pcm = torch.clamp(
                                    stacked * 32767.0, -32768.0, 32767.0
                                ).to(torch.int16).cpu().numpy()
                            else:
                                data = np.stack([np.asarray(item, dtype="float32") for item in items])
                                pcm = (np.clip(data, -1.0, 1.0) * 32767.0).astype("<i2")
                            return np.ascontiguousarray(pcm).astype("<i2", copy=False).tobytes()

                        def _flush_group() -> None:
                            with frame_lock:
                                pending = frame_group[:]
                                frame_group.clear()
                            if pending:
                                loop.call_soon_threadsafe(_put_blob, _pcm_group(pending))

                        def on_frame(frame: Any, elapsed: float, _q=frame_q) -> None:
                            nonlocal first_frame
                            if first_frame:
                                first_frame = False
                                loop.call_soon_threadsafe(_put_frame, pcm_bytes(frame))
                                return
                            with frame_lock:
                                frame_group.append(frame.detach() if hasattr(frame, "detach") else frame)
                                ready = len(frame_group) >= group_size
                                if ready:
                                    pending = frame_group[:]
                                    frame_group.clear()
                            if ready:
                                loop.call_soon_threadsafe(_put_blob, _pcm_group(pending))

                        try:
                            job = worker.submit(
                                [chunk], frames, profile,
                                job_class=cls, mode=CALL_MODE, stream_mode=chunk_mode,
                                on_chunk=on_frame,
                            )
                            job.t["handler"] = t_recv_ns
                            job.t["submit"] = t_submit_ns
                            job.t["ws"] = 1
                            job.chunk_texts = [chunk]
                            job_holder["job"] = job
                            if index == 0:
                                metrics.record_ws_timing((t_submit_ns - t_recv_ns) / 1e6, None, send_to_recv)
                        except QueueFull:
                            await ws.send_json({"event": "error", "detail": "queue is full"})
                            break
                        if not skip_control:
                            await ws.send_json({"event": "chunk_start", "index": index, "frames": frames, "text": chunk, "stream_mode": chunk_mode})
                        t_job_ns = time.perf_counter_ns()
                        def _deliver_sentinel(_q=frame_q):
                            try:
                                _q.put_nowait(None)
                            except asyncio.QueueFull:
                                loop.call_later(0.01, _deliver_sentinel, _q)
                        def _finish(_f):
                            _flush_group()
                            loop.call_soon_threadsafe(_deliver_sentinel)
                        job.future.add_done_callback(_finish)
                        samples = 0
                        first_sent_ns = None
                        comp = (
                            StreamPauseCompressor(
                                sr=settings.sample_rate,
                                holdback_ms=int(os.getenv("ARSENAL_CALL_HOLDBACK_MS", "50")),
                            )
                            if chunk_mode == "latency"
                            else None
                        )
                        async def _send_pcm(arr):
                            nonlocal first_sent_ns, samples
                            if arr.size == 0: return
                            pcm = (np.clip(arr,-1,1)*32767).astype('<i2').tobytes()
                            await ws.send_bytes(pcm)
                            if first_sent_ns is None:
                                first_sent_ns = time.perf_counter_ns()
                                job.t["first_byte_sent"] = first_sent_ns
                                emit_ns = job.t.get("first_emit")
                                after_emit = (first_sent_ns - emit_ns) / 1e6 if emit_ns else None
                                if index == 0:
                                    metrics.record_ws_phase((first_sent_ns - t_job_ns) / 1e6, 0.0, 0.0, after_emit)
                            samples += len(pcm) // 2
                        first_raw_sent = False

                        async def _drain_frames():
                            nonlocal first_raw_sent, first_sent_ns, samples
                            while True:
                                data = await frame_q.get()
                                if data is None:
                                    break
                                if comp is None:
                                    if not data:
                                        continue
                                    await ws.send_bytes(data)
                                    if first_sent_ns is None:
                                        first_sent_ns = time.perf_counter_ns()
                                        job.t["first_byte_sent"] = first_sent_ns
                                        emit_ns = job.t.get("first_emit")
                                        after_emit = (first_sent_ns - emit_ns) / 1e6 if emit_ns else None
                                        if index == 0:
                                            metrics.record_ws_phase((first_sent_ns - t_job_ns) / 1e6, 0.0, 0.0, after_emit)
                                    samples += len(data) // 2
                                    continue
                                arr = np.frombuffer(data, dtype='<i2').astype(np.float32) / 32768.0
                                if comp is not None and not first_raw_sent:
                                    first_raw_sent = True
                                    await _send_pcm(arr)
                                    continue
                                out = comp.push(arr, final=False) if comp is not None else arr
                                await _send_pcm(out)
                            if comp is not None:
                                tail = comp.push(np.zeros(0,dtype=np.float32), final=True)
                                await _send_pcm(tail)
                        sender = asyncio.create_task(_drain_frames())
                        audio = await asyncio.wrap_future(job.future)
                        await sender
                        if index == 0:
                            metrics.record_ws_timing(None, (time.perf_counter_ns() - t_recv_ns) / 1e6, None)
                        audio_sec = samples / float(settings.sample_rate)
                        cap_hit = bool(getattr(job, "cap_hit", False))
                        meta = {"index": index, "text": chunk, "frames_cap": frames, "cap_hit": cap_hit,
                                "eos_reached": not cap_hit, "audio_sec": round(audio_sec, 4), "samples": samples}
                        chunk_meta.append(meta)
                        total_samples += samples
                        if cap_hit:
                            logging.getLogger(__name__).warning(
                                "CAP_HIT ws chunk=%s frames=%s chars=%s",
                                index,
                                frames,
                                len(chunk),
                            )
                        await ws.send_json({"event": "chunk_done", **meta})
                        if first_only:
                            break
                    if not first_only:
                        try:
                            _assert_text_integrity(text, [m["text"] for m in chunk_meta])
                        except Exception:
                            await ws.send_json(
                                {"event": "error", "detail": "text integrity check failed"}
                            )
                            logging.getLogger(__name__).error("text integrity check failed")
                    if not skip_control:
                        await ws.send_json({"event": "utterance_done", "chunks": chunk_meta, "total_audio_sec": round(total_samples/float(settings.sample_rate),4), "stream_mode": mode})
                elif action == "flush":
                    await ws.send_json({"event": "flushed"})
                    await ws.close()
                    return
                elif action == "cancel":
                    state["cancelled"] = True
                    await ws.send_json({"event": "cancelled"})
                else:
                    await ws.send_json({"event": "error", "detail": "unknown action"})
        except WebSocketDisconnect:
            pass
        except Exception:
            logging.getLogger(__name__).exception("ws_tts error")
            try:
                await ws.send_json({"event": "error", "detail": "internal error"})
            except Exception:
                pass
        finally:
            if state.get("started"):
                state["started"] = False
                try:
                    worker.exit_call()
                except Exception:
                    logging.getLogger(__name__).exception("ws_tts exit_call failed")

    def _debug_guard() -> None:
        if os.getenv("ARSENAL_DEBUG") != "1":
            raise HTTPException(status_code=404, detail="not found")

    async def _wait_drained(timeout_s: float = 60.0, empty_cache: bool = False) -> dict[str, Any]:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if worker.depth == 0 and worker.active_call_sessions == 0:
                if empty_cache:
                    try:
                        import torch
                        if torch.cuda.is_available():
                            torch.cuda.empty_cache()
                    except Exception:
                        pass
                return {"drained": True, "queue_depth": 0, "active_call_sessions": 0}
            await asyncio.sleep(0.02)
        return {
            "drained": False,
            "queue_depth": worker.depth,
            "active_call_sessions": worker.active_call_sessions,
        }

    @app.get("/debug/drain")
    async def debug_drain(timeout: float = 60.0, empty_cache: int = 0) -> dict[str, Any]:
        _debug_guard()
        return await _wait_drained(timeout_s=timeout, empty_cache=bool(empty_cache))

    def _call_text() -> str:
        return (
            "Hello, this is a call from Arsenal. "
            "The quick brown fox jumps over the lazy dog. "
            "Pack my box with five dozen liquor jugs."
        )

    async def _one_call(
        profile: str | None,
        first_frames: int,
        cont_frames: int,
        cancel: bool = False,
        first_only: bool = False,
        text: str | None = None,
        stream_mode: str = "sentence",
    ) -> dict[str, Any]:
        loop = asyncio.get_running_loop()
        text = text or _call_text()
        mode = resolve_call_stream_mode(stream_mode)
        stream = engine._stream_for(profile)
        chunk_stream = engine._mode_stream(profile, mode) if quality_stream_raw(mode) and hasattr(engine, "_mode_stream") else stream
        cache: ChunkCache = app.state.chunk_cache
        if mode == "utterance":
            chunks = [text]
        elif mode == "sentence":
            chunks = await loop.run_in_executor(_CHUNK_POOL, chunk_stream._text_chunks, text)
        else:
            chunks = await loop.run_in_executor(
                _CHUNK_POOL,
                cache.get_or_split,
                (text, first_frames),
                lambda: split_call_text(chunk_stream, text, first_frames),
            )
        worker.enter_call()
        t0 = time.monotonic()
        t0_ns = time.perf_counter_ns()
        first_ms: float | None = None
        first_byte_ms: float | None = None
        timing: dict[str, Any] = {}
        try:
            for index, chunk in enumerate(chunks):
                if first_only and index > 0:
                    break
                cls = JobClass.CALL_FIRST if index == 0 else JobClass.CALL_CONT
                frames = first_frames if index == 0 else cont_frames
                got = {"t": None}

                def on_chunk(frame: Any, elapsed: float) -> None:
                    if got["t"] is None:
                        got["t"] = time.monotonic()

                job = worker.submit(
                    [chunk],
                    frames,
                    profile,
                    job_class=cls,
                    mode=CALL_MODE,
                    stream_mode=mode,
                    on_chunk=on_chunk,
                )
                if cancel and index == 0:
                    job.cancelled = True
                    job.stop.set()
                    try:
                        await asyncio.wrap_future(job.future)
                    except BaseException:
                        pass
                    return {"cancelled": True}
                await asyncio.wrap_future(job.future)
                if index == 0:
                    first_ms = (time.monotonic() - t0) * 1000.0
                    if got["t"] is not None:
                        first_byte_ms = (got["t"] - t0) * 1000.0
                    timing = {
                        "submit_ms": (job.t.get("submit", 0) - t0_ns) / 1e6 if job.t.get("submit") else None,
                        "batch_start_ms": (job.t.get("batch_start", 0) - t0_ns) / 1e6 if job.t.get("batch_start") else None,
                        "first_emit_ms": (job.t.get("first_emit", 0) - t0_ns) / 1e6 if job.t.get("first_emit") else None,
                    }
        finally:
            worker.exit_call()
        return {"first_ms": first_ms, "first_byte_ms": first_byte_ms, "timing": timing}

    async def _one_normal(profile: str | None, frames: int) -> float:
        t0 = time.monotonic()
        job = worker.submit(["normal load test"], frames, profile)
        await asyncio.wrap_future(job.future)
        return (time.monotonic() - t0) * 1000.0

    @app.get("/debug/callramp")
    async def debug_callramp(request: Request) -> dict[str, Any]:
        _debug_guard()
        qp = request.query_params
        b = int(qp.get("b", "224"))
        repeats = max(1, int(qp.get("repeats", "1")))
        first_frames = int(qp.get("first_max_frames", "0")) or int(os.getenv("ARSENAL_CALL_FIRST_MAX_FRAMES","24"))
        cont_frames = int(qp.get("cont_max_frames", "192"))
        profile = qp.get("profile") or None
        first_only = qp.get("first_only", "0") == "1"
        text = qp.get("text") or None
        stream_mode = qp.get("stream_mode", "sentence")
        window = qp.get("window")
        if window is not None:
            os.environ["ARSENAL_BATCH_WINDOW_MS"] = str(int(window))
        worker.reload_config()
        runs = []
        for _ in range(repeats):
            drained_before = await _wait_drained(timeout_s=120.0, empty_cache=True)
            before = _vram_mb()
            bs0 = list(metrics.batch_size)
            results = await asyncio.gather(
                *[
                    _one_call(
                        profile,
                        first_frames,
                        cont_frames,
                        first_only=first_only,
                        text=text,
                        stream_mode=stream_mode,
                    )
                    for _ in range(b)
                ],
                return_exceptions=True,
            )
            items = [r for r in results if isinstance(r, dict)]
            firsts = [r["first_ms"] for r in items if r.get("first_ms") is not None]
            bytes_ms = [
                r["first_byte_ms"] for r in items if r.get("first_byte_ms") is not None
            ]
            errors = sum(1 for r in results if isinstance(r, BaseException))
            def tstat(key):
                vals=[it.get("timing",{}).get(key) for it in items]
                vals=[v for v in vals if isinstance(v,(int,float))]
                return _stats_list(vals)
            runs.append(
                {
                    "first_chunk_ms": _stats_list(firsts),
                    "first_byte_ms": _stats_list(bytes_ms),
                    "timing_submit_ms": tstat("submit_ms"),
                    "timing_batch_start_ms": tstat("batch_start_ms"),
                    "timing_first_emit_ms": tstat("first_emit_ms"),
                    "batch_sizes": list(metrics.batch_size)[len(bs0):],
                    "errors": errors,
                    "vram_mb": {"before": before, "after": _vram_mb()},
                    "drained_before": drained_before,
                    "drained_after": await _wait_drained(timeout_s=120.0, empty_cache=True),
                }
            )
        return {"b": b, "runs": runs, "ok": all(r["errors"] == 0 for r in runs)}

    @app.get("/debug/callmixed")
    async def debug_callmixed(request: Request) -> dict[str, Any]:
        _debug_guard()
        qp = request.query_params
        calls = int(qp.get("call", "128"))
        normals = int(qp.get("normal", "32"))
        first_frames = int(qp.get("first_max_frames", "0")) or int(os.getenv("ARSENAL_CALL_FIRST_MAX_FRAMES","24"))
        cont_frames = int(qp.get("cont_max_frames", "192"))
        profile = qp.get("profile") or None
        first_only = qp.get("first_only", "1") == "1"
        drained_before = await _wait_drained(timeout_s=120.0, empty_cache=True)
        call_tasks = [
            _one_call(
                profile,
                first_frames,
                cont_frames,
                first_only=first_only,
            )
            for _ in range(calls)
        ]
        normal_tasks = [_one_normal(profile, cont_frames) for _ in range(normals)]
        results = await asyncio.gather(
            *call_tasks, *normal_tasks, return_exceptions=True
        )
        call_results = results[:calls]
        normal_results = results[calls:]
        call_items = [r for r in call_results if isinstance(r, dict)]
        call_first = [r["first_ms"] for r in call_items if r.get("first_ms") is not None]
        call_first_byte = [
            r["first_byte_ms"] for r in call_items if r.get("first_byte_ms") is not None
        ]
        normal_ms = [r for r in normal_results if isinstance(r, (int, float))]
        errors = sum(1 for r in results if isinstance(r, BaseException))
        return {
            "call_first_ms": _stats_list(call_first),
            "call_first_byte_ms": _stats_list(call_first_byte),
            "normal_ms": _stats_list(normal_ms),
            "errors": errors,
            "ok": errors == 0,
            "drained_before": drained_before,
            "drained_after": await _wait_drained(timeout_s=120.0, empty_cache=True),
        }

    @app.get("/debug/callcancel")
    async def debug_callcancel(request: Request) -> dict[str, Any]:
        _debug_guard()
        qp = request.query_params
        b = int(qp.get("b", "128"))
        cancel_frac = float(qp.get("cancel_frac", "0.5"))
        first_frames = int(qp.get("first_max_frames", "0")) or int(os.getenv("ARSENAL_CALL_FIRST_MAX_FRAMES","24"))
        cont_frames = int(qp.get("cont_max_frames", "192"))
        profile = qp.get("profile") or None
        cancelled = int(b * cancel_frac)
        drained_before = await _wait_drained(timeout_s=120.0, empty_cache=True)
        before = _vram_mb()
        await asyncio.gather(
            *[
                _one_call(
                    profile,
                    first_frames,
                    cont_frames,
                    cancel=index < cancelled,
                    first_only=True,
                )
                for index in range(b)
            ],
            return_exceptions=True,
        )
        after = _vram_mb()
        return {
            "active_call_sessions": worker.active_call_sessions,
            "queue_depth": worker.depth,
            "vram_mb": {"before": before, "after": after},
            "drained_before": drained_before,
            "drained_after": await _wait_drained(timeout_s=120.0, empty_cache=True),
            "ok": worker.active_call_sessions == 0 and worker.depth == 0,
        }

    @app.get("/debug/vram")
    def debug_vram() -> dict[str, Any]:
        if os.getenv("ARSENAL_DEBUG") != "1":
            raise HTTPException(status_code=404, detail="not found")
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.synchronize()
                return {
                    "allocated_mb": round(torch.cuda.memory_allocated() / (1024 * 1024), 1),
                    "reserved_mb": round(torch.cuda.memory_reserved() / (1024 * 1024), 1),
                    "max_allocated_mb": round(torch.cuda.max_memory_allocated() / (1024 * 1024), 1),
                }
        except Exception as e:
            return {"error": str(e)}
        return {"error": "no cuda"}

    @app.get("/debug/selfprobe")
    async def debug_selfprobe(
        b: int = 32,
        bursts: int = 3,
        window: int = 150,
        target: int = 224,
        profile: str | None = None,
        max_frames: int = 192,
        empty_cache: int = 0,
    ) -> dict[str, Any]:
        if os.getenv("ARSENAL_DEBUG") != "1":
            raise HTTPException(status_code=404, detail="not found")
        import httpx
        from httpx import ASGITransport

        def _pct(values: list[float], p: float) -> float | None:
            if not values:
                return None
            ordered = sorted(values)
            k = max(0, min(len(ordered) - 1, int(round((p / 100.0) * (len(ordered) - 1)))))
            return round(ordered[k], 2)

        os.environ["ARSENAL_BATCH_WINDOW_MS"] = str(window)
        os.environ["ARSENAL_BATCH_TARGET"] = str(target)
        texts = [
            "A short test line for the TTS benchmark.",
            "This is a longer line to keep the batch worker busy while we measure first byte timing under burst load.",
            "Another example sentence that should produce several audio frames and exercise the worker queue.",
            "Short one.",
        ]
        metrics.reset()
        transport = ASGITransport(app=app)
        all_first: list[float] = []
        errors = 0
        async with httpx.AsyncClient(transport=transport, base_url="http://self") as client:
            for bi in range(bursts):
                if empty_cache:
                    try:
                        import torch
                        if torch.cuda.is_available():
                            torch.cuda.empty_cache()
                    except Exception:
                        pass
                bid = f"self-{bi}-{b}-{time.time_ns()}"
                async def one(i: int, _bid: str = bid) -> tuple[int, float | None]:
                    body: dict[str, Any] = {"text": texts[i % len(texts)], "max_frames": max_frames}
                    if profile:
                        body["voice_profile"] = profile
                    headers = {"x-burst-id": _bid, "x-sent-at": str(time.time_ns())}
                    start = time.perf_counter()
                    first: float | None = None
                    try:
                        async with client.stream(
                            "POST", "/tts/stream", json=body, headers=headers, timeout=300.0
                        ) as r:
                            status = r.status_code
                            async for _ in r.aiter_bytes():
                                if first is None:
                                    first = (time.perf_counter() - start) * 1000.0
                            if status == 200 and first is None:
                                first = (time.perf_counter() - start) * 1000.0
                            return status, first
                    except Exception:
                        return 0, None

                results = await asyncio.gather(*(one(i) for i in range(b)))
                for status, first in results:
                    if status != 200 or first is None:
                        errors += 1
                    else:
                        all_first.append(first)
        snap = metrics.snapshot()
        return {
            "b": b,
            "bursts": bursts,
            "window": window,
            "target": target,
            "profile": profile,
            "max_frames": max_frames,
            "client": {
                "p50_ms": _pct(all_first, 50),
                "p95_ms": _pct(all_first, 95),
                "errors": errors,
                "n": len(all_first),
            },
            "server": snap,
        }

    @app.post("/tts/batch")
    async def tts_batch(body: BatchRequest, request: Request) -> JSONResponse:
        accent = _check_accent(body.accent)
        voice_id = _resolve_voice(body.voice_profile, body.voice)
        body.texts = [_normalized(text, body.lang, accent) for text in body.texts]
        validate(body.texts, voice_id, body.max_frames)
        try:
            job = worker.submit(body.texts, body.max_frames, voice_id)
        except QueueFull as exc:
            raise HTTPException(status_code=503, detail="queue is full") from exc
        audio = await wait_for(job, request)
        payload = [
            {
                "index": index,
                "samples": int(getattr(item, "numel", lambda: 0)()),
                "wav_base64": base64.b64encode(
                    wav_bytes(item, settings.sample_rate)
                ).decode("ascii"),
            }
            for index, item in enumerate(audio)
        ]
        return JSONResponse({"audio": payload})

    return app


app = create_app()
