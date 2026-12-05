---
id: 20261203-admission-split-RUN
type: MEASUREMENT
time: 2026-12-03T19:05:00+05:30
result: PARTIAL
skeleton: -
check_id: T4-SUSTAINED-ADM-SPLIT
attempt: 1
spec_revision: 0
command: "modal run Code/deploy/modal_t4_sustained.py::p0lite --cells '[[128,500,24,\"closed\"],[192,500,24,\"closed\"]]' --duration-s 30 --frontends 1 --workers 2 --voice v1 --reps 1"
---

# Admission split run report

## Goal

Report admission separately for the first chunk and for continuation chunks
(`adm_first_*`, `adm_cont_*`, `late_frames_first/cont`, `cont_gap_events`) from
one real T4 cell.

## Fixed test conditions

Modal T4, 1 front-end + 2 GPU workers, sentence mode, voice `v1`, prebuffer
500 ms, closed pacing, 1 rep. **cgroup n = 24** in these cells, not the n=14 of
the earlier P0-lite run, so the absolute numbers are not directly comparable.

## Observed output

| N | request cap | utt len | duration | utt | errors | TTFA p50/p95 | start p95 | adm_first p50/p95 | late frames first | GPU % | duty |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 128 | 24 | 3-6 s | 30 s | 566 | 0 | 1051.5 / 1569.1 | 1787.5 | 503.6 / 1515.7 | 0 | 62.7 | 0.5 |
| 192 | 24 | 3-6 s | 30 s | 598 | 69 | 981.3 / 1512.3 | 1716.8 | 485.1 / 1473.4 | 0 | 69.6 | 0.3 |
| 128 | 192 | 3-6 s | 20 s | 270 | 0 | 1156.5 / 3246.9 | 3538.8 | 198.0 / 3172.2 | 3553 | 69.2 | 0.4 |
| 192 | 192 | 3-6 s | 20 s | 9473 | 9172 | - | - | - | 34 | 46.4 | 0.3 |
| 128 | 96 | 9-12 s | 20 s | 256 | 0 | 1506.8 / 2868.7 | 3215.2 | 198.9 / 2608.8 | 8934 | 64.8 | 0.9 |

`adm_cont_p50/p95`, `late_frames_cont`, `turns_with_cont_late` and
`cont_gap_events` are **null or zero in every cell**.

## Result

- **First-chunk admission is bimodal.** p50 is 199-504 ms; p95 is 1.47-3.17 s.
  A first chunk that lands while a chunk is in flight waits for that chunk,
  which is exactly the chunk-granular admission problem. Longer requests
  (cap 96/192) make the tail worse and produce late frames (3553 and 8934),
  because each turn holds a worker longer.
- **Continuation admission is not observable.** Across five cells, including
  9-12 s multi-sentence text, no `chunk_timing` event with `index > 0` reached
  the client. Consequence: the cont columns are zero by construction, not by
  measurement, and must not be quoted as a result.
- The 192/192 cell is invalid: 9473 turns and 9172 errors in 20 s, a client
  spin after failures. Not a result.

## Defect found and fixed: late-frame attribution crashed

`Code/tools/kaggle_t4_ws_load.py` builds `bounds` from `chunk_done` entries,
which the split work changed to triples `(now, idx, event)`, but the late-frame
loop still unpacked pairs (`for t_done, idx in bounds`). It only runs when a
frame is late, so:
- every cell with late frames raised `ValueError('too many values to unpack')`
  per utterance - this is the real cause of the 69 and 101 "errors" in the
  recent N=192 cells, not a serving failure;
- older P0-lite numbers predate that change and are unaffected.

Fixed to index `bound[0]` / `bound[1]`. The `adm_cont` collection was also
extended to read per-chunk `chunk_timing` events (index + `batch_wait_ms`)
instead of only `chunk_done`, which is sent once per utterance.

## Why continuations do not appear

Two candidate causes, not yet separated:
1. The server emits `chunk_timing` for the first job only in this path, so a
   continuation job's timing never reaches the client.
2. The harness's turns run as a single job (`max_frames` cap on the request plus
   one sentence chunk), so no continuation job exists.

Next step: log the `index` of every `chunk_timing` event the client receives for
one 12 s turn, and confirm whether continuation jobs are submitted at all.

## Smallest repro

```text
modal run Code/deploy/modal_t4_sustained.py::p0lite \
  --cells '[[128,500,24,"closed"]]' --duration-s 30 --frontends 1 --workers 2 \
  --voice v1 --reps 1
# Expect adm_first_p50 ~500 ms, adm_first_p95 ~1.5 s, adm_cont null.
```
