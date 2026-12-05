---
type: CODING
time: 2026-12-05T13:45:01+05:30
summary: True admit worker works in full server. Host solved (admit 4 ms). GPU busy 71.5 ms is now the wall. Gate still fails on burst TTFA and step p95.
paths: Code/batch/p2_stream.py; Code/batch/server.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_dec5_probe.py
related: IDEA-0017; 20261205-131323-RUN; 20261205-131717-RUN; 20261205-134224-RUN; FACT-0492
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Single T4 only. Split GPU is dropped by owner decision.
- `ARSENAL_P2_ADMIT_WORKER` and `ARSENAL_P2_PIPE2` stay default off until compute cuts land. Burst TTFA regresses with pipelining; steady duty improves.
- Keep batch emit, fade mask, Mimi window, fast-first, sender thread as the proven base config.

## Outcomes

- Two integration bugs found and fixed: step-loop GIL spin when worker owns pending (idle sleep), and lost cohorts when batched prefix throws (per-row fallback).
- Worker admit in full server: warmup 8/8, both cells 0 errors. Admit bucket 54.4 -> 4.25 ms at N=200.
- Step at N=200: p50 71.7 ms, p95 95.7 ms. GPU busy p50 71.5 ms. The step is GPU-bound now.
- TTFA burst at N=200: p50 376 ms, p95 1319 ms. Duty 0.939, frames/s 2348. Underruns 38848. Gate FAIL.

## Follow-up

- Confirm gate shape with owner: cold burst vs ramp (10-20 streams/s). Burst TTFA < 250 ms for 200 simultaneous prefills is likely impossible on one T4.
- Compute cuts next: channels_last + cudnn.benchmark on Mimi convs, torch.compile conv stack only, TensorRT conv stack if needed.
- Next-sentence lookahead to lift duty to 0.98+.
- If gate still fails after compute cuts, measure the real single-T4 ceiling N (likely 150-170) and ship G8 shed policy at that N.
- No GPU container is running.
