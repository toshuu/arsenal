---
type: CODING
time: 2026-12-05T14:30:53+05:30
summary: Batched profile prefix + RoPE cache in. Duty 0.998 and TTFA p50 pass; step p95 and underruns still fail. Standby lookahead is next.
paths: Code/batch/p2_stream.py; Code/batch/p2_runtime.py; Code/batch/mimi_patch.py
related: IDEA-0017; 20261205-142751-RUN; FACT-0499
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Single T4 only (owner). Split GPU is dropped.
- 8 kHz output is acceptable as a switchable option. `ARSENAL_EMIT_DIV=3` decimates emit to 8 kHz. It saves bandwidth, not GPU time. Default stays 1 (24 kHz).
- Next build is standby continuation (lookahead): keep the slot and KV across chunk boundaries for the same stream.

## Outcomes

- Batched profile prefix works in the full server (no fallback, 0 errors). Per-row prefix forwards on the step thread are gone from the worker path.
- RoPE trig table is bit-identical on CPU. Gate TTFA first p50 improves to 205.3 ms.
- Gate G-A at cap=200: duty 0.998 pass, frames/s 2493.9 near-pass, step p95 92.4 ms fail, underruns 59431 fail.

## Follow-up

- Build standby continuation: frontend already submits chunks sequentially per WS stream; P2 must accept a continuation that appends text prefix to the live slot instead of free+re-admit.
- After lookahead, rerun G-A. Target: step p95 < 80 ms, underruns 0, duty >= 0.98.
- If still failing, ceiling-N sweep with G8 shed at the measured ceiling.
- No GPU container is running.
