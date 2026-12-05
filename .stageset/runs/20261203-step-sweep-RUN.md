# RUN 2026-12-03: step-ms sweep — INVALID instrumentation

Container `ap-YnJghh1egkYRmcGUrKKuin`, one T4, n=14 (`fe=4 w=2`), burst
B=64/128/256/384/512, 24 frames, conditioned `v1`, 0 request errors.
Verdict: **the step numbers are not usable.** Do not gate on them.

## What happened

`ARSENAL_STEP_LOG=1` was added to `Code/batch/server.py`: `BatchedStream` is
built with `profile_steps=True`, and after each synth call the worker prints
`STEPLOG` with rows, steps, step_ms, flow_ms, mimi_ms, emit_ms, loop_ms.

Observed:

| B | rows/worker | TTFA p50 | TTFA p95 | step_ms p50 | wall_ms p50 | mimi_ms p50 | samples |
|---|---|---|---|---|---|---|---|
| 64 | 32 | 991.4 | 996.0 | 68.95 | 103.6 | 5048.2 | 2 |
| 128 | 64 | 737.9 | 743.5 | 68.95 | 103.6 | 5048.2 | 2 |
| 256 | 128 | 1248.8 | 1275.9 | 68.95 | 103.6 | 5048.2 | 2 |
| 384 | 192 | 1722.5 | 1753.5 | 68.95 | 103.6 | 5048.2 | 2 |
| 512 | 256 | 1248.7 | 1271.1 | 68.95 | 103.6 | 5048.2 | 2 |

Three independent signs of corruption:

1. `step_ms`, `wall_ms`, `mimi_ms` are bit-identical across 32 to 258 rows.
   A real step must scale with rows (prior T4 work: 47 ms at 64, 61 at 128,
   103 at 256). The per-cell log read is returning the same records.
2. `mimi_ms` (5048 ms) is larger than `wall_ms` (103.6 ms) for the same call.
   The event pairs cannot both belong to one synth call.
3. Burst TTFA is 0.74-1.75 s where the standing gate measures 0.29 s at
   B=512 on the same tree. TTFA is also non-monotonic in B, so the burst path
   in this probe is not the gate path.

## Best explanation

The `STEPLOG` read uses byte offsets into `/tmp/rtf_worker_*.log` taken before
each burst. The worker log is opened by the parent with `open(path, "w")` and
inherited as an fd, so `os.path.getsize` can lag the child's writes; the same
two records are then re-read for every cell. The `elapsed_time` values are also
aggregated across event pairs that were not recorded in the same call, which
explains `mimi_ms > wall_ms`.

## What is trustworthy here

- 0 request errors at every B.
- The fact that `profile_steps=True` slows the path enough to move burst TTFA
  from 0.29 s to 0.74-1.75 s is a warning: do not leave step profiling on in a
  measured burst run.

## Fix before the next run

- Print `STEPLOG` with a per-process monotonic sequence number and the synth
  call id, and stamp each line with `time.time_ns()`.
- Read the log from a fresh `open()` after the burst, filter by timestamp
  window, not by a pre-computed offset.
- Keep `profile_steps` off for TTFA/burst gates; measure step ms in a separate
  pass and report both.
- Re-check `loop_ms` vs `mimi_ms` consistency before trusting a cell.

Source: `/tmp/t4step_app.log` (winner `ap-YnJghh1egkYRmcGUrKKuin`, stopped).
