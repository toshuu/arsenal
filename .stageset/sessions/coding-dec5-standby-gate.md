---
type: CODING
time: 2026-12-05T15:23:27+05:30
summary: Standby gate is best config: step p95 76 ms, duty pass, TTFA p50 pass. Underruns at utterance starts and TTFA p95 remain. Pre-send regresses; defaults flipped on for proven stack.
paths: Code/batch/p2_stream.py; Code/batch/server.py; Code/batch/ipc.py; Code/batch/p2_runtime.py; Code/batch/mimi_patch.py; Code/tools/kaggle_t4_ws_load.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_dec5_probe.py
related: IDEA-0017; 20261205-150406-RUN; 20261205-152035-RUN; FACT-0500; FACT-0501
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Single T4 only (owner). Split GPU is dropped.
- 8 kHz is acceptable as a switchable option. `ARSENAL_EMIT_DIV=3` decimates emit to 8 kHz (boxcar average, both emit paths). Default 1 (24 kHz). Bandwidth only; no GPU gain.
- Client pre-send stays default off. It regresses every gate metric (`20261205-152035-RUN`).
- Modal defaults ON for the proven stack: pipe2, admit worker, standby, Mimi compile blocks, GC off (all in `common_env`). Code-level defaults stay off outside Modal.
- Mimi resnet-block compile kept (behind flag, -2.1 ms, SNR 59.9 dB). Flow FF compile rejected (slower). Whole-decoder compile fails on state keys.

## Outcomes

- Best measured config (standby gate): step p50 61.8 / p95 76.0 ms, GPU p50 54.7 / p95 69.8 ms, TTFA first p50 181.4 ms, hold frames/s 2731. All pass except TTFA first p95 (258.0 ms) and hold underruns (7603, 91% idle-gap at utterance starts).
- Two integration bugs fixed: step-loop wait ignored worker-queued rows (deadlock by condition), and `_synthesize_p2` referenced undefined `owners` for stream keys.
- Standby audio parity vs fresh-prefix baseline is not verified. A listening gate is required before default-on in production beyond Modal defaults.

## Follow-up

- Remaining gap is utterance-start latency (181 ms p50) vs 80 ms client prebuffer. Options: larger prebuffer (breaks TTFA budget), first-chunk fast path, or accept ~9 underrun frames per utterance start in this synthetic pacing model.
- Ceiling sweep with the best config (160/180/200) would bound honest G8 shed numbers if 200 must ship soon.
- No GPU container is running. No commit or push made.
