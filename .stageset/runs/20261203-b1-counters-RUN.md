---
id: 20261203-b1-counters-RUN
type: MEASUREMENT
time: 2026-12-03T17:20:00+05:30
result: PARTIAL
skeleton: -
check_id: T4-SUSTAINED-B1-B2
attempt: 1
spec_revision: 0
command: "modal run Code/deploy/modal_t4_sustained.py::stepsweep --frontends 4 --workers {1,2} --rows 32,64,96,128,192,256 --bench-frames 8 --gate-b 64"
---

# B1/B2 run report: worker counters, step ms, and the sync-free countdown

## Goal

B1: make per-cell counter deltas real, report requested and expanded rows
separately, and measure step ms at 32-256 rows for 1 and 2 workers. B2: remove
the per-step countdown sync from the step path behind a flag and count syncs
per step at B=128.

## B1 - the counters work now. Two defects had made every delta zero.

1. **Each per-mode stream had its own counters.** `TTSEngine._mode_stream`
   builds a stream with `copy.copy(source)`, and the counters were plain
   attributes (`stat_rows`, ...). The copy froze a snapshot at copy time. The
   worker's `step_stats()` also read only `engine.stream`, which never serves a
   call. Deltas were therefore always 0.
   Fix: one mutable dict `self.stat` per stream, shared by `copy.copy`, plus a
   worker-side aggregation over every distinct `stat` dict in `engine.stream`,
   `profile_streams`, `voice_ref_streams`, `mode_streams`, `fallback_streams`,
   deduped by `id()`.
2. **`/debug/step_stats` returned the raw IPC envelope** for a single
   `RemoteWorker` (`{"type":"control","ok":true,"stats":{...}}`), so the harness
   saw no `workers` list. Fix: normalize the endpoint to `{"workers":[...]}`,
   and have the harness query all four front-ends and dedupe by socket.

Row semantics are now explicit: `req_rows` counts texts submitted,
`exp_rows` counts chunk rows actually streamed. Measured expansion is 2.8x
(e.g. 16 requests -> 45.1 stream rows), because one call utterance is split
into its first chunk plus continuations.

## Observed output - step ms from monotonic host counters

One worker, `bench_frames=8`, 0 errors in every cell:

| rows/worker (req) | exp rows/batch | step ms | batch wall ms | RTF (step/80) |
|---|---|---|---|---|
| 32 | 22.2 | 30.63 | 233.4 | 0.383 |
| 64 | 44.8 | 26.88 | 209.8 | 0.336 |
| 96 | 67.8 | 43.51 | 328.7 | 0.544 |
| 128 | 90.2 | 49.61 | 376.1 | 0.620 |
| 192 | 135.0 | 67.74 | 508.3 | 0.847 |
| 256 | 180.8 | 84.64 | 635.0 | 1.058 |

Two workers on the same T4 (`b` is the total burst):

| total b | rows/worker | step ms | batch wall ms | RTF |
|---|---|---|---|---|
| 64 | 32 | 48.56 | 368.6 | 0.607 |
| 128 | 64 | 48.48 | 374.4 | 0.606 |
| 192 | 96 | 86.51 | 656.4 | 1.081 |
| 256 | 128 | 109.01 | 820.0 | 1.363 |
| 384 | 192 | 150.93 | 1136.0 | 1.887 |
| 512 | 256 | 208.18 | (split, 8 batches) | 2.603 |

Caveats: 8-frame requests pay the fixed cond/first cost over one frame group
instead of three, so these step numbers are an upper bound for a 24-frame
chunk. With 2 workers the same rows/worker costs about 1.8-2.5x the 1-worker
step, because both workers share one T4. At B=512 the formation split into
8 batches of 64 requested rows, so the "256 rows/worker" label is the cell
load, not the batch size.

## B2 - sync-free countdown: fixed, measured, and the target is not reachable here

`ARSENAL_ND_LAG=1` (default 0) replaces the per-step `nd_ev.synchronize()` with
`query()` reads, so the step path never blocks for the countdown.
`ARSENAL_SYNC_COUNT=1` (default 0) enables `set_sync_debug_mode("warn")`, a
warnings hook, a `complete_kv` call counter, and a counter of our own nd syncs.

First failure: "list index out of range", 64/128 requests. Cause: in lag mode
the read replaced only `pending[-1]`, so earlier pending frames still carried an
empty mask and `emit_frame` indexed `[]`. Fix: a ring of `decode_group` pinned
countdown buffers (one per pending step) and `_read_nd_ring()`, which fills
every mask whose copy has completed and never blocks; an unknown mask is
treated as not-done, so a row can lose at most one group of tail audio.

After the fix, B=128, 2 workers, `nd_lag=1`, `sync_count=1`, 0 errors, 128/128:

| cell | steps | batches | sync warnings | per step | `complete_kv` calls | per step | nd syncs |
|---|---|---|---|---|---|---|---|
| 24-frame gate | 184 | 8 | 12759 | 69.3 | 1536 | 8.35 | 8 |
| 8-frame bench | 56 | 8 | 4087 | 73.0 | 512 | 9.1 | 8 |

Interpretation: the explicit nd sync is gone from the step path (8 left = one
final read per batch), but the total is still ~69 host syncs per step, and most
of them are inside the model (`complete_kv` accounts for ~17 by the 2-syncs-per-
call model, so ~52 per step come from other syncing ops). **The "<1 sync per
step" target cannot be met without the model-side patch; it is not a scheduler
problem.** Step ms did not move (53.36 with lag against 53.46 without), because
the countdown sync overlapped GPU work anyway.

## Result

PASS for B1. B2 is built, now correct, and measured: the nd sync is out of the
step path, but the total stays ~69 syncs/step from model-internal ops, so the
"<1" target is a model-side job, not a scheduler one. Both new flags default
to 0, so the burst path is unchanged (the B0 gate re-ran clean with this tree).
Parity of `ARSENAL_ND_LAG=1` against 0 (int16 PCM) has not been run yet; an
unknown mask can drop at most one 80 ms group of tail audio.

## Smallest repro

```text
modal run Code/deploy/modal_t4_sustained.py::stepsweep \
  --frontends 4 --workers 2 --rows 64 --gate-b 128 --bench-frames 8 \
  --voice v1 --sync-count 1 --nd-lag 1
# Expect: errors 0. Observed: "list index out of range".
```
