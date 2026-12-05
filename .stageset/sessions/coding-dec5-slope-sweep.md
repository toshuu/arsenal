---
type: CODING
time: 2026-12-05T14:12:17+05:30
summary: Slope measured: 0.27 ms/row, GPU@200 ~95 ms. K=16 fixes TTFA queue but GPU at true live still exceeds budget. Ceiling decision needed.
paths: Code/batch/p2_stream.py; Code/batch/server.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_common.py; Code/tools/kaggle_t4_ws_load.py
related: IDEA-0017; 20261205-140519-RUN; 20261205-140910-RUN; FACT-0495; FACT-0496
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Admit K default is 16 (code and `common_env`). K=4 starved chunk turnover: live rows capped near 110, admit depth grew to 73.
- Worker admit and pipe2 stay default off pending the ceiling decision. K=16 in worker mode gives TTFA first p50 243 ms at N=200 ramp.
- No new features in the sweep run. Instrumentation only: live histogram, GPU slope, admit depth, hold clocks/throttle.

## Outcomes

- GPU cost slope is 0.25-0.32 ms per live row across cells. GPU@200 estimate is 92-102 ms. Measured GPU at 180-201 live rows is 86.4 ms p50.
- Throttle-reason flags are active in ~100% of hold samples. Clock holds near 1400 MHz at 62-66 W. Sustained power-cap throttling is likely part of the gap vs isolated bursts.
- Underruns are late-step dominant at every N. Idle-gap share is 10-30%.
- Gate verdict: N=200 at 100% duty does not fit on one T4 at the current GPU split. Required cuts are 8-15 ms.

## Follow-up

- Planner choice: (A) compute cuts (RoPE trig cache, KV ring buffer with index_copy, compile pure pieces) plus lookahead, then re-sweep; or (B) ship G8 shed at a measured ceiling near 150-170 with honest reporting.
- Ceiling sweep with lookahead is still missing. Without lookahead, live rows cycle and duty stays below 1.0 at every N.
- No GPU container is running.
