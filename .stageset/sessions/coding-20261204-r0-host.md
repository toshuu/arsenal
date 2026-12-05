---
type: CODING
time: 2026-12-04T03:20:00+05:30
summary: Re-ordered the work so host overhead inside the step is priority 1, added R0 instrumentation and a Modal r0 entrypoint, and measured S=128/256 on the wired TTSEngine path. Per-row D2H plus CPU int16 convert costs 11.8+2.3 ms at S=128 and 25.7+4.2 ms at S=256; this is the main "unexplained" step cost. No fixes applied yet.
paths: Code/deploy/modal_t4_sustained.py; Code/batch/batched_stream.py; .stageset/facts.md; .stageset/runs/20261204-032000-RUN.md; SUMMARY-FOR-CLAUDE.md
related: FACT-0456; FACT-0457; 20261204-032000-RUN; 20261204-025800-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: R0 host overhead inside the step

## Decision

New priority 1: host overhead inside the step. The earlier order (find the
300 ms, bucketed steps, prewarm, ...) stays after this R0 work.

## What was added

- `batched_stream.py`: `ARSENAL_R0=1` collects per-step host stamps for flow,
  EOS, flush, step, emit, Mimi; per-step CUDA events for flow and Mimi. No
  effect unless the env is set.
- `modal_t4_sustained.py::r0`: one function per S, wired
  `TTSEngine`/`BatchedStream`, closed all-S, sink mirrors the WS per-row
  `pcm_bytes` path. Profiler micro-run reports GPU busy and kernel count. Sync
  debug run reports an upper-bound sync count.
- Harness must set `max_first_tokens=1000`, `max_allowed_frames=1024`, and clear
  the chunk cache so one text chunk fills all `frames` steps with all rows
  live. `sink_calls = frames * S` is the check.

## Results, median of 3 reps

| S | wall/step | flow host | EOS | flush | Mimi GPU | flow GPU | D2H/step | convert/step |
|---|---|---|---|---|---|---|---|---|
| 128 | 36.0 | 11.7 | 0.15 | 0.04 | 13.6 | 11.7 | 11.8 | 2.3 |
| 256 | 60.9 | 13.3 | 0.15 | 0.05 | 26.4 | 13.3 | 25.7 | 4.2 |

GPU: S=128 39.0% busy, 24.5 busy ms/step, 1048 kernels/step. S=256 48.7% busy,
47.3 busy ms/step, 1186 kernels/step. Raw sync warnings: 157.5/285.5 per step
(upper bound, not clean).

## Cause of the gap

`emit_frame` and the per-row `on_chunk` run in the async pre-flush block at the
top of the next loop iteration, before the step timer starts. `step_host` is
therefore only the flow launch plus EOS. The D2H and convert cost is real but
lands outside that window. This is why earlier numbers showed ~44 ms
"unexplained" at S=256.

## Next order

1. Fix (a): GPU int16, one preallocated pinned buffer, one D2H per step.
   Re-measure S=128/256.
2. Fix (b): vector EOS and live mask, no per-slot `.item()`/`tolist()`.
3. Fix (c): per-row emit by numpy views of the pinned buffer, one sender
   thread, no per-row Python objects on the step thread.
4. Fix (d): remove remaining syncs outside model internals.
5. Fix (e): CUDA graph per bucket only if launch-bound.
Gates: PCM bit-identical, admitted-vs-idle diff 0, everything else <=8 ms at
S=256 (step <=26 ms), p95 <=30 ms. Report syncs/step.

Then the earlier order: find/remove the 300 ms (`CALL_FIRST` uses
`ARSENAL_BATCH_WINDOW_MS=150`; remove the P2 time wait, expose
`ARSENAL_FIRST_CHUNK_WORDS`), bucketed active steps, prewarm, first frames in
the admission batch, voice cache, standby continuation, duty-cycle load at
P=100/160/300. Rules unchanged: admission inside step wall, one container per
test, kill orphans, no commit.

## Corrections after review

R0 is accepted. But this run used `BatchedStream`, not the shipped `P2Stream`,
and the `BatchedStream` step timer misses the async pre-flush block. Repeat the
breakdown on `P2Stream` and fix the timer. See
`.stageset/sessions/coding-20261204-r0-p2-corrections.md`.

## GPU state

Clean. All apps stopped, 0 active containers. No commit.
