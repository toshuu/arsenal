---
type: CODING
time: 2026-12-03T16:10:00+05:30
summary: Replace per-step CUDA-event timing with monotonic host counters exposed by a control op, add per-chunk admission split in the load client, and re-run the B=512 burst gate; the counters work at batch level but per-cell deltas return zero, and the 290 ms burst gate does not reproduce because formation splits the wave.
paths: Code/batch/batched_stream.py; Code/batch/ipc.py; Code/batch/server.py; Code/tools/kaggle_t4_ws_load.py; Code/deploy/modal_t4_sustained.py; Code/deploy/hunt_t4.py; SUMMARY-FOR-CLAUDE.md
related: FACT-0383; FACT-0384; FACT-0385
commit: -
remote: -
branch: -
---

# 3 Dec 2026: host counters and the burst-gate surprise

## Step timing

- Removed `profile_steps`/`STEPLOG` from the measured path.
- Added per-process counters in `BatchedStream`: rows, steps, step_ms_sum,
  batch_wall_ms_sum, batches. Host clocks only, no sync, no CUDA events.
- Exposed through `BatchWorker.step_stats` -> IPC `step_stats` ->
  `RemoteWorkerPool` -> `GET /debug/step_stats`.
- Raw read after warmup: 3268 ms batch wall per 24-frame batch, which matches
  the 3604 ms baseline. So batch wall is usable.
- Per-cell deltas are zero: the post-burst stats read blocks behind queued jobs
  and returns an empty worker list. `rows` also counts an internal expanded
  batch (~440 for 16 utterances), not requested rows.

## Burst gate

- 4FE+2W, B=512: TTFA p50 1704 / p95 1714 ms. 1FE+2W: 4349 / 6285 ms.
- The p50 is one whole chunk. 512 texts spread over the 150 ms formation window
  split into 2-4 chunks per worker and run in series.
- The 290 ms record needs one batch per worker; formation must be pinned before
  the gate is quoted again.

## Admission

- Client now splits per chunk: `adm_first_*`, `adm_cont_*`,
  `late_frames_first/cont`, `turns_with_cont_late`, `cont_gap_events`.
- Explanation for adm p50 684 > TTFA p50 358 at N=64: the admission median is
  over all chunks including continuations; TTFA only covers chunk 0.
  Unit-checked on a synthetic stream, not yet measured on T4.

## P2

- Not started. No code change. One attempt at P2 would need a live-slot
  scheduler, so it was not started while the burst baseline is unresolved.

All apps stopped, 0 live containers, no commit.
