---
type: CODING
time: 2026-12-04T02:58:00+05:30
summary: Step-1 control plus decomposition in one T4 container (old vs P2, N=1/2/16, P=500). P2 glue after batch_start is under 100 ms, but a ~300 ms pre-batch wait exists in both paths; P2 step0 is 61-74 ms at fixed S=256; P2 N=16 tail is worse than old (836 vs 265 late frames). Recorded the exact next order (find the 300 ms first) for a fresh agent.
paths: Code/deploy/modal_t4_sustained.py; Code/batch/server.py; Code/batch/p2_stream.py; Code/batch/ipc.py; Code/tools/kaggle_t4_ws_load.py; .stageset/facts.md; .stageset/runs/20261204-025800-RUN.md
related: FACT-0453; FACT-0454; FACT-0455; 20261204-025800-RUN; 20261204-023400-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: step-1 decomposition and the next order

## Context for a fresh agent

- Project: `/kaggle/working/arsenal`. Product: Arsenal TTS on Modal T4 for AI
  voice calling. Goal: max sustained concurrency, lowest TTFA, pure streaming
  WS, sentence mode, `first_frames=24`, conditioned voice `v1`, FP16, no
  teacher forcing, max tokens 120.
- Use ASD-STE100. Short, direct. Fail fast on GPU. One container per test.
  Kill orphans. Poll often. No commit.
- Modal: use `python -m modal` (not on PATH). `modal 1.7.0`. Token already set.
- Current state: all apps stopped, 0 active containers. No GPU job is running.
- Latest run report: `.stageset/runs/20261204-025800-RUN.md`.
- Do NOT run the continuous-admission test or the 2-worker test yet. Do the
  seven steps below in order.

## What we did in this session

1. Added `d_*` decomposition keys and `d_samples` to the `SUSTAINED` print
   whitelist in `Code/deploy/modal_t4_sustained.py`.
2. Added `decomp()` to run old (`p2=0`) then P2 (`p2=1`) in one container with
   the same cells.
3. Fixed stamps:
   - `server.py`: `submit` set at `BatchWorker.submit` entry; `on_stamp` kwarg
     guarded by signature.
   - `p2_stream.py`: first-frame stamp fired after `r.frames += 1`, so it never
     set. Now `if "t_first_frame" not in r.stamp`.
   - `ipc.py`: worker-side `submit` fallback stamp.
4. Ran N=1/2/16, P=500, 18 s, 1FE+1W, v1, max_frames 24, old then P2.

## Results (ms)

| Path | N | TTFA p50/p95 | pre-batch | boundary | prefix | step0 | model | late |
|---|---|---|---|---|---|---|---|---|
| old | 1 | 335/335 | 300 (formation) | - | - | - | 32 | 0 |
| old | 2 | 334/335 | 299 | - | - | - | 32 | 0 |
| old | 16 | 348/816 | 291 | - | - | - | 465 | 265 |
| P2 | 1 | 415/416 | 301 (submit) | 0.6 | 12.9 | 61.1 | 75 | 0 |
| P2 | 2 | 415/2575 | 300 | 0.6 | 12.9 | 61.4 | 75 | 0 |
| P2 | 16 | 465/1150 | 301 | 0.8 | 17.6 | 74.5 | 92 | 836 |

- P2 formation prints -0.4 ms because the submit and batch-start stamps cross
  by <1 ms. The ~300 ms is one pre-batch wall wait, not two costs.
- step0 = 61 ms at N=1 and 74 ms at N=16. P2 step is fixed at S=256 regardless
  of live rows, so padding waste dominates step0.
- P2 N=16 is worse than old: late 836 vs 265, TTFA p95 1150 vs 816.
- N=2 P2 p95 2575 ms and N=16 pre-batch p95 1504 ms are not explained yet.
  Log every step >150 ms with a cause.

## Next order (do in this order)

Update 2026-12-04T03:20+05:30: R0 host-overhead work is now priority 1.
Do `.stageset/sessions/coding-20261204-r0-host.md` before this list.

1. Find the ~300 ms pre-batch wait.
   - Add stamps: `t_ws_recv`, `t_chunker_in`, `t_chunker_out`, `t_submit`.
   - Grep the remote/chunk path for `sleep`, window/linger waits, `min_words`,
     `first_chunk`, and any fixed deadline.
   - Remove every time wait. Keep only a small first-clause word rule, exposed
     as `ARSENAL_FIRST_CHUNK_WORDS` (env, default small).
   - Report N=1/2/16 TTFA p50/p95 before and after. Target N=1 P2 <=150 ms.
   - Candidate already visible (not yet changed): `BatchWorker` batch window is
     `ARSENAL_BATCH_WINDOW_MS=150` (`server.py` ~812/2190). `CALL_FIRST` still
     uses that window, so a first chunk that lands just after a step can wait
     one step plus one 150 ms window (~300 ms). `ARSENAL_CALL_FIRST_QUIET_MS`
     and `ARSENAL_CALL_FIRST_HARD_CAP_MS` default 0, so the quiet collector is
     off. Test a 0 or few-ms first-chunk window before deeper changes.
2. Bucketed active steps.
   - Lowest-free-slot allocation (min-heap).
   - Step runs on bucket in {16,32,64,128,256} where bucket >= highest live
     index+1. Compact when occupancy falls below half the bucket.
   - One CUDA graph per bucket (static shapes), behind a flag. Compare graph
     vs eager.
   - Gates: admitted-vs-idle PCM diff 0 across bucket switches; step p50/p95
     per bucket (expect ~17/33/61 ms at 32/128/256).
   - Re-run N=16 control vs P2: late frames must be <= old.
3. Prewarm at startup.
   - All bucket shapes x cohort sizes 1..16 x prefix lengths in use; cudnn
     policy for non-bucket shapes.
   - Run each cell twice in the same container. Log every step >150 ms with a
     cause.
   - Explain the N=2 p95 2575 ms and N=16 pre-batch p95 1504 ms.
4. First frames of new rows inside the admission batch (cohort-only first
   step), then fold into the big step. Report TTFA split: remaining step /
   prefix / first-frame mini-step / send.
5. Voice-state cache per voice, and standby-slot continuation.
   - Key: voice id + ref hash + dtype. Init copies cached state. Gate:
     admitted-vs-idle diff 0; report prefix ms/row.
   - Standby: while sentence k generates, prefill k+1 into a standby slot, not
     stepping. Activate at EOS. Report `adm_cont` at N=16/64/128.
   - Independent sentences default. Append-in-slot only as a flag with CER and
     5 A/B wavs. Keep `ARSENAL_REMOTE_PREFETCH=0`.
6. Playback.
   - Report the minimum gap-free prebuffer at each load from step p99.
   - Run cells at P=100/160/300, not only 500.
7. Load model: calls and streams.
   - Add duty cycle (agent speaking share, default 45%) to the load client.
   - Run ncalls=100/200/300 at duty 45% (~45/90/135 active streams) and
     N=100/200/256 always-on streams.
   - Report client TTFA p50/p95, time to audible, late frames, step p50/p95 per
     bucket, GPU %, host CPU %.

Gates after the seven steps:
- N=1-16: TTFA p95 <=150 ms server / <=250 ms client, 0 late frames.
- 200 calls at duty 45%: TTFA p95 <=250 ms, 0 underruns.

After all gates: T_cap, soak, burst ON/OFF, R0 profile.

## Key files for the next agent

- `Code/batch/server.py`
  - `BatchWorker.submit` ~665; `submit` stamp ~694.
  - Remote chunk branch ~3235-3300: `t_recv_ns`, `t_submit_ns`, `chunk_timing`
    sender. Lines 3254 and 3292 are where submit/admit are attached.
  - `_synthesize_p2` ~1334; `synthesize` ~1828.
- `Code/batch/p2_stream.py`: P2 request stamps, `req_stamp`, `_admit_cohort`,
  `step`, slot free/pop.
- `Code/batch/ipc.py`: `_start_job` ~660; `result.timing` ~735-745.
- `Code/tools/kaggle_t4_ws_load.py`: `d_ipc`/`d_*` ~419-451; row output ~532.
- `Code/deploy/modal_t4_sustained.py`: `decomp()` ~772; `SUSTAINED` whitelist
  near line 501; `_run_matrix`, `sustained`, `p0lite`, `stepsweep`.
- `SUMMARY-FOR-CLAUDE.md` section 16.

## Flags and defaults to keep

- `ARSENAL_REMOTE_CHUNK=1`
- `ARSENAL_REMOTE_PREFETCH=0`
- `ARSENAL_P2_TURN=0`
- `ARSENAL_P2_CAP=256`, `TCAP=512`, `COHORT_MAX=16`, `COHORT_CAP_MS=20`,
  `DEADLINE_S=0.5`, prefix priors 2.0/8.0 (check `p2_stream.py` before change).

## Gotchas

- `RemoteJob` has no `.t`; the remote chunk branch uses local `wt` timing. Do
  not apply the non-remote `job.t` merge there.
- `t_submit`/`batch_start` can cross by <1 ms. Do not split the pre-batch wait
  until the new stamps land.
- `stageset-status.py --validate` has old unrelated failures. Run
  `python scripts/stageset-status.py` after edits to regenerate
  `sessions-tracker.md` and `DIGEST.md`.
- GPU state at end: clean, 0 containers, no commit.
