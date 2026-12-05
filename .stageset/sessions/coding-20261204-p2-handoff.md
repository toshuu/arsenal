---
type: CODING
time: PENDING
summary: Fix the P2 chunk handoff and measure 100% duty. N=1 and N=16 pass with zero underruns; N=64 and above fail on step p95. GPU clean.
paths: Code/batch/server.py; Code/batch/job_classes.py; Code/deploy/modal_t4_sustained.py; solution-to-ask.md
related: FACT-0478; FACT-0479; FACT-0480; 20261204-210357-RUN; 20261204-212518-RUN
commit: -
remote: -
branch: -
---

# Coding: P2 handoff fix and 100% duty sweep

## Done

- Added `always_think_s` to the sustained harness. Value 0 gives 100% duty.
- Added P2 step timing to `p2_stats()` and the harness report.
- Set call-class `window_ms` to 0 in P2 mode. This removes the 150 ms batch
  wait.
- Added `ARSENAL_P2_ASYNC_JOBS`. Each P2 row now resolves its job future on
  `on_done`, so the batch thread accepts new work while audio streams.
- Open the next chunk gate when the current chunk emits its last frame.
- Set IPC and WS frame group to 1 in P2 mode. Frames go to the client one at
  a time.

## Result

- Old path at N=200 fails badly: TTFA p95 1097 ms and 16387 underrun frames.
- P2 N=1 P=80: TTFA 77.7 ms, 0 underruns, lead +15.4 ms.
- P2 N=16 P=120: TTFA p95 175.6 ms, 0 underruns, lead +18.8 ms. PASS.
- P2 N=64/128/200: underruns 6444/18883/28916 at P=120. Step p95 is
  110-115 ms against an 80 ms frame budget. FAIL.

## Next

- Cut step p95 below 80 ms at N=200, or split the T4 work. The owner allows a
  split T4.
- Then repeat E3 at N=128/160/200 with `--pacing always --always-think-s 0`.

## Rules kept

- CPU compile checks before each GPU run.
- One container per test. Poll every 20-22 s. Verify no container at the end.
- No commit.