# RUN 2026-12-03: burst B=512 on the current tree + step counters

Two containers, one T4 each, conditioned `v1`, 24 first frames, 0 errors.

1. `ap-J8VC8Nq1Oz5k3nMz4njXyK`: 4 frontends, 2 workers, B=512 gate + bench
   rows 32-256 (8 frames). n=14.
2. `ap-8K7TjTocRzSQ8GSIUiB3O1`: 1 frontend, 2 workers, B=512 gate + bench
   rows 32-128. n=24.

## Burst B=512 — does not reproduce the 290 ms gate

| Layout | TTFA p50 | TTFA p95 | start p95 | errors |
|---|---|---|---|---|
| 4 FE + 2 W (n=14) | 1704.0 | 1713.6 | 1761.0 (n/a) | 0 |
| 1 FE + 2 W (n=24) | 4349.1 | 6284.6 | 6796.9 | 0 |

The 4-FE value is one full first chunk beyond the formation window: 512 jobs
are split into several 24-frame chunks per worker and served in series.
The p50 lands in the second chunk, so TTFA is one chunk wall, not one step.

Cause: formation. The 290 ms figure requires all 512 rows to coalesce into one
batch per worker. With 512 WebSocket texts arriving over the 150 ms window and
a 300 ms first-chunk hard cap, the collector splits into 2-4 batches per
worker. This is a measurement/config issue first and a throughput issue second;
the gate cannot be quoted until formation is pinned.

## Step counters

`BatchedStream` now has monotonic counters `rows`, `steps`, `step_ms_sum`,
`batch_wall_ms_sum`, `batches`, incremented from host clocks only (no
synchronize, no CUDA events, no per-step events). They are exposed by
`BatchWorker.step_stats` -> IPC op `step_stats` -> `RemoteWorkerPool` ->
`GET /debug/step_stats`. `ARSENAL_STEP_LOG` is set to 0 in the probe.

Working: a raw read after warmup returned, per worker,
`rows 3521, steps 42, step_ms_sum 23520, batch_wall_ms_sum 26148, batches 8`.
Batch wall is 3268 ms per batch, which matches the 3604 ms T4 baseline for a
24-frame chunk. So the batch-wall counter is usable.

Not working yet:

- Per-cell deltas are zero. The stats read right after a burst blocks behind
  the worker's queued jobs and returns an empty worker list; `pre` and `post`
  then differ by nothing. Fix: retry with a settle delay, or use the next
  cell's pre-read as this cell's post-read (counters are monotonic).
- `rows` does not match the request: 3521 rows over 8 warmup batches is about
  440 rows per batch for 16 utterances. The counter adds the internal
  `batch_size`, which is larger than the request count. The semantics must be
  pinned (requested rows vs expanded/padded rows) before step ms is quoted.

Therefore no step-ms or RTF number is claimed from this run.

## What is trustworthy

- Batch wall per 24-frame chunk: 3268 ms at ~16-440 internal rows.
- Burst TTFA on this tree with the current formation: 1.7 s p95 at 4FE+2W.
- The formation-window explanation for the gap versus 290 ms.

Source: `/tmp/t4step2_app.log`, `/tmp/t4step3_app.log`; both apps stopped.
