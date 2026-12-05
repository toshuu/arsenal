---
type: CODING
time: 2026-12-03T15:35:00+05:30
summary: Run P0-lite on one T4 with the new buffer-fill playback model (6 cells, 3 reps): every sustained cell fails Tier A, admission p95 of 1.4-2.0 s equals one 24-frame chunk, post-start underruns appear only at N=192; the first step-ms sweep is invalid due to a log/read defect and is reported as such.
paths: Code/tools/kaggle_t4_ws_load.py; Code/deploy/modal_t4_sustained.py; Code/deploy/hunt_t4.py; Code/batch/server.py; SUMMARY-FOR-CLAUDE.md
related: FACT-0379; FACT-0380; FACT-0381; FACT-0382
commit: -
remote: -
branch: -
---

# 3 Dec 2026: P0-lite and the admission finding

## What ran

- One Modal T4, n=14, 1FE+2W, conditioned `v1`, 500 ms prebuffer, 24 first
  frames, 3 reps x 30 s per cell, 0 errors.
- Cells: N=64/128/192 x pacing closed/always.
- Client now uses the buffer-fill model and reports TTFA, fill, start latency,
  admission p50/p95, post-start underruns, min lead, duty, row-frames/s.

## Result

- Tier A fails on all three terms at N=192: TTFA p95 2023 ms, start p95
  2297 ms, 87-126 late streams.
- Zero post-start underruns at N<=128.
- Admission p95 1469-2037 ms equals 24 * 61-85 ms, i.e. one in-flight first
  chunk. GPU util 58% at N=64 shows the GPU is idle behind chunk boundaries.
- Closed-loop pacing does not lower the p95 versus always-talking.

## Step sweep

- Added `STEPLOG` (`ARSENAL_STEP_LOG=1`) and a burst sweep B=64..512 with 1/2
  workers. First run is invalid: step_ms is bit-identical at 32-258 rows and
  mimi_ms exceeds wall_ms. Recorded in `20261203-step-sweep-RUN.md`; no gate
  uses these numbers.
- Burst TTFA in that probe was 0.74-1.75 s instead of 0.29 s, so the probe
  path is not the gate path. Re-run the gate before quoting it.

## Decisions

- P2 continuous batching stays the main work. Chunk-granular admission cannot
  meet Tier A with a 24-frame first chunk.
- Text-cond cache stays after P2.
- Step profiling must be off during burst gates.

## Follow-up

- Fix STEPLOG sequencing/timestamp filtering, then measure step ms and batch
  wall at 64/128/256/384/512 for 1 and 2 workers.
- Re-run burst B=512 with batch wall beside first-byte p95.
- Then P2.

All apps stopped, 0 live containers, no commit.
