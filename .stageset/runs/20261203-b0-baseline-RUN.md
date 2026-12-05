---
id: 20261203-b0-baseline-RUN
type: MEASUREMENT
time: 2026-12-03T16:40:00+05:30
result: PASS
skeleton: -
check_id: T4-SUSTAINED-B0
attempt: 1
spec_revision: 0
command: "modal run Code/deploy/modal_split_probe.py::ws_split_probe --batches 448,512,576 --split-frontends 4 --gpu-workers 2 --hard-cap-ms 150"
---

# B0 run report: burst baseline re-run on the current tree

## Goal

The previous session reported that the historical B=512 gate (median < 300 ms,
worst < 400 ms) did not reproduce: it measured 1704 ms at 4FE+2W. That number
came from the sustained harness, which uses a different client, a different
formation window, and a different latency definition. This run re-tests the
historical probe exactly, then widens to B=448 and B=576 for margin.

## Commands

```text
# Run 1, historical config (quiet 20, cap 150, grace 0), B=512.
modal run Code/deploy/modal_split_probe.py::ws_split_probe \
  --batches 512 --split-frontends 4 --gpu-workers 2 --hard-cap-ms 150

# Runs 2 and 3, same config, margin sweep, n=3 at B=512 with run 1.
modal run Code/deploy/modal_split_probe.py::ws_split_probe \
  --batches 448,512,576 --split-frontends 4 --gpu-workers 2 --hard-cap-ms 150

# Run 4, the current server defaults (quiet 50, cap 300, grace 20), B=512.
modal run Code/deploy/modal_split_probe.py::ws_split_probe \
  --batches 512 --formation default --hard-cap-ms 300
```

Fixed: Modal T4, 4 front-ends + 2 GPU workers, sentence mode, 24 first frames,
voice `v1`, 2 warmups + 4 repeats per B, 512 distinct texts, same client send
spread. `ARSENAL_BURST_LOG=1` was on.

## Observed output

| Run | Config | B | p50 ms | median p95 | worst p95 | errors | batch p50 | send spread p95 |
|---|---|---|---|---|---|---|---|---|
| 1 | historical | 512 | 272.6 | 285.7 | 287.4 | 0 | 256 | 31.5 |
| 2 | historical | 448 | 237.6 | 249.1 | 250.2 | 0 | 224 | 26.3 |
| 2 | historical | 512 | 273.6 | 287.5 | 338.5 | 0 | 256 | 30.4 |
| 2 | historical | 576 | 306.9 | 319.4 | 321.0 | 0 | 288 | 34.0 |
| 3 | historical | 448 | 244.8 | 254.9 | 257.2 | 0 | 224 | 28.7 |
| 3 | historical | 512 | 284.3 | 295.2 | 304.1 | 0 | 256 | 30.6 |
| 3 | historical | 576 | 315.9 | 328.4 | 2065.1 | 0 | 288 | 36.8 |
| 4 | defaults | 512 | 274.6 | 288.7 | 288.9 | 0 | 256 | 30.6 |

Stage times at B=512, run 1: prep 9.75, cond 95.96, first 77.17 ms. Batch wall
p95 3681 ms per 24-frame chunk. VRAM peak 2896 MB.

## Result

- **B=512 passes on the current tree, n=3: medians 285.7 / 287.5 / 295.2 ms,
  worst 338.5 ms, 0 errors.** The historical 289/291 record holds.
- **The current server defaults also pass at B=512: median 288.7, worst 288.9.**
  The formation window (150 ms), first-chunk cap (300 ms), quiet (50 ms) and
  grace (20 ms) do not break the gate at this burst size.
- **B=448 passes** (medians 249.1 / 254.9).
- **B=576 fails the median gate** (319.4 / 328.4) and in run 3 one repeat
  produced a 2065 ms outlier, so the worst-case margin at 576 is not safe.
- Max passing B with 4FE+2W on this tree stays **512**.

## What formation actually did (BATCHLOG)

At 448 and 512 the two front-ends that share worker 0 did not always deliver
their rows in the same instant. Observed per-batch sequences on worker 0:

```text
448: jobs=112 wall 1026 ms; jobs=112 wall 1533 ms; then jobs=224 wall 3226 ms
512: jobs=128 wall 2562 ms; jobs=128 wall 1981 ms; then jobs=256 wall 3520 ms
```

So a worker can still split a burst into two cohorts of 112 or 128 rows when
the second front-end's job arrives after the first has started. Every row is
still served in the same formation window, and the per-message gate stays under
300 ms because each cohort emits its first frame before its full wall. The
split is not the cause of the earlier 1.7 s number; that number was measured
with the sustained client and the playback model (first frame after buffering),
not with this probe's send-to-receive p95.

## Default diff, HEAD (8c023cf, 2026-11-30 tree) against the current work tree

| Knob | At the 289/291 run | Current tree | Flag / default |
|---|---|---|---|
| `ARSENAL_BATCH_WINDOW_MS` | 150 | 150 | unchanged |
| `ARSENAL_CALL_FIRST_QUIET_MS` | 50 (probe used 20) | 50 | unchanged |
| `ARSENAL_CALL_FIRST_HARD_CAP_MS` | 300 (probe used 150) | 300 | unchanged |
| `ARSENAL_CALL_FIRST_GRACE_MS` | 20 (probe used 0) | 20 | unchanged |
| `ARSENAL_MAX_FRAMES` | 192 | 192 | unchanged |
| `ARSENAL_CALL_FIRST_MAX_FRAMES` | 24 | 24 | unchanged |
| `pcm_group_bytes` (4-frame egress group) | absent | present | unconditional; byte-identical in the earlier check |
| `ARSENAL_WS_PREFETCH` / depth | absent | 1 / 1 | default ON |
| `countdown_async` (pinned-host countdown copy) | absent (sync read) | True | default ON |
| cuDNN bucket policy (`apply_bucket_policy`) | absent | on every batch | unconditional |
| Chunker split rules | base chunks | + `cap_first_chunk_tokens` | env-gated OFF (`ARSENAL_CALL_FIRST_MAX_TOKENS=0`) |

The two behavioural changes can only make the first chunk cheaper (prefetch,
async countdown), never add a formation step. The four values that decide
formation are unchanged. That is why the gate reproduces.

New, default OFF, in this tree: `ARSENAL_BURST_COHORT` (cohort pin, 0),
`ARSENAL_ND_LAG` (sync-free countdown read, 0), `ARSENAL_SYNC_COUNT` (0),
`ARSENAL_BURST_LOG` (0).

## Smallest repro

```text
modal run Code/deploy/modal_split_probe.py::ws_split_probe \
  --batches 512 --split-frontends 4 --gpu-workers 2 --hard-cap-ms 150
# Expect p50 ~273 ms, median p95 ~286 ms, 0 errors, batch p50 256.
```
