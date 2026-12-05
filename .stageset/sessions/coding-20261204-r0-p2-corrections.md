---
type: CODING
time: 2026-12-04T03:25:00+05:30
summary: R0 is accepted (per-row D2H plus CPU int16 is the step cost), with two corrections. R0 ran on BatchedStream, but P2Stream is the shipped path, so the breakdown must repeat on P2Stream and its emit path. The step timer must be wall time between step starts and must include the pre-flush block, so earlier P2 step numbers need a re-check. Recorded fixes a-d and the gates.
paths: Code/batch/p2_stream.py; Code/batch/batched_stream.py; Code/batch/server.py; Code/deploy/modal_t4_sustained.py; .stageset/facts.md; .stageset/runs/20261204-032000-RUN.md
related: FACT-0456; FACT-0457; FACT-0458; FACT-0459; 20261204-032000-RUN; 20261204-025800-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: R0 accepted + P2Stream corrections

## What R0 found (accepted)

Per-row D2H plus CPU int16 convert is the host cost inside the step. At S=128:
D2H 11.8 ms/step, convert 2.3 ms/step. At S=256: D2H 25.7, convert 4.2. About
one sync per row. The emit work runs in the async pre-flush block before the
step timer in `BatchedStream`, so the old `step_host` undercounted.

## Correction 1: wrong stream

R0 ran `BatchedStream`. The product ships `P2Stream` (`Code/batch/p2_stream.py`).
So the breakdown must repeat on `P2Stream` with its own emit path. Do not quote
the BatchedStream numbers as the P2 baseline.

P2 emit facts, current code:

- `P2Stream.step()` returns `time.perf_counter() - t_start`, where `t_start` is
  before `_admit_cohort`. So the P2 step wall already includes admission and the
  per-row emit loop.
- Per live slot, `step()` calls `r.on_chunk(r.rid, audio[slot], elapsed)`.
  This is one Python callback per row per step. The server relay then does the
  int16 convert and D2H.
- EOS is already one `is_eos.reshape(-1).tolist()` for the whole batch. No
  per-slot `.item()` in the EOS path. Keep it that way.
- First-frame fade is a vectorized indexed update on `audio`. It is not the
  cost.
- `last_flow_ms` and `last_mimi_ms` cover only the model calls. At S=256 the
  reported flow is 11.6 ms and Mimi 5.8 ms. The rest of the step wall is
  admission, emit, and callbacks.

## Correction 2: step timer

The step timer must be wall time between consecutive step starts. It must
include the pre-flush block (`emit_frame`/`on_chunk`), not start after it.

- In `BatchedStream`, the async pre-flush block sits at the top of the loop
  before `_st`. The `step_host` in R0 missed it. Fix the timer and re-check
  earlier P2 step numbers for undercount.
- In `P2Stream`, `step()` already starts the timer before admission and emits
  inside the step. Confirm the server stores this value as `step_ms`. If it uses
  a different clock or excludes the callback, fix that before the next A/B.

## Stop rule (standing)

Only change an item if it costs >=3 ms per step at S=256 or it cuts step p95.
When the step gates are met (S=256 wall p50 <=30 ms, p95 <=35 ms; S=128 <=18
ms), stop micro-optimizing and move to the 300 ms pre-submit wait, bucketed
steps, and admission work. Do not keep tuning inside the step after the gate.

## Fix order (re-measure after each)

a) GPU: int16 conversion plus first-frame fade on the whole `[S, samples]`
   tensor in one kernel. Double-buffered preallocated pinned buffer. ONE
   `non_blocking` D2H per step plus one event. Flush the previous step's buffer
   one step later. Reuse the async countdown design.
b) No per-row Python callbacks on the step thread. One handoff per step
   (pinned buffer view, live-row list, frame idx) to a sender thread. The sender
   slices numpy views per row into per-connection queues. Compare 1 sender
   thread vs inline on 4 vCPU. Report host CPU %.
c) Count syncs with `set_sync_debug_mode`. Target <=3 per step outside model
   internals (was 157/285).
d) Gates: PCM bit-identical to the current path on the same inputs.
   Admitted-vs-idle diff 0. S=256 wall p50 <=30 ms (p95 <=35). S=128 <=18 ms.
   Report breakdown (flow, Mimi, D2H, convert, emit, sender, admission), GPU
   busy %, kernels/step, host CPU %, VRAM at S=256.

## Why this matters

The step period sets sustained stream count and underruns. Per-row D2H and a
per-row callback on the step thread put host work on the critical path and add
one sync per row. Moving int16 to one GPU kernel, one pinned D2H, and a sender
thread should cut S=256 from ~61 ms to <=30 ms and remove the syncs. Without
this, bucketed steps and more workers only add cost on top of a host-bound step.

## After the fixes (unchanged order)

Remove the 300 ms pre-submit wait (`CALL_FIRST` uses
`ARSENAL_BATCH_WINDOW_MS=150`; a chunk that lands after a step waits step plus
window; expose `ARSENAL_FIRST_CHUNK_WORDS`). Then bucketed active steps,
prewarm, first frames in the admission batch, voice-state cache, standby-slot
continuation, duty-cycle load test (ncalls 100/200/300 at 45% and
N=100/200/256 always-on, P=100/160/300).

Rules: admission inside step wall, one container per test, kill orphans,
update SUMMARY/facts, no commit.

## GPU state

Clean. All apps stopped, 0 active containers. No commit.
