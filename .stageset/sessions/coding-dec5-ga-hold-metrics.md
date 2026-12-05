---
type: CODING
time: 2026-12-05T14:01:54+05:30
summary: G-A rerun with hold metrics: window on, causes 90% late-step, clock 1440 MHz. GPU 70.7 ms is the wall. Compile blocked. GPU clean.
paths: Code/tools/kaggle_t4_ws_load.py; Code/batch/p2_stream.py; Code/batch/server.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_dec5_probe.py
related: IDEA-0017; 20261205-135208-RUN; 20261205-135934-RUN; FACT-0494
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Gate G-A (ramp, hold-window metrics) is the pass/fail shape. G-B burst is info only.
- Mimi window flag is verified on. Slow sustained Mimi time is load, not configuration.
- `torch.compile` on stateful decoder/stack is blocked by state-dict key errors. Do not retry without a stateless refactor plan.
- Worker admit and pipe2 stay default off pending a steady-state decision. Batch emit, fade mask and Mimi window stay default on.

## Outcomes

- Hold-window: duty 0.776, frames/s 1939, underruns 36232. Causes: late-step 90%, idle-gap 10%.
- GPU total p50 70.7 ms / p95 82.1 ms at duty below 1.0. Targets are 65 / 78 ms at duty 1.0. Gap is 8+ ms.
- Kernel profile: attention, unfused elementwise, KV scatter/gather, GEMM, layout conversions. No single fix identified.
- Clock/power averages do not prove throttling (1440.7 MHz, 62.5 W including ramp).

## Follow-up

- Options: (A) manual RoPE trig caching and elementwise fusion, (B) ceiling-N ramp sweep 160/180/200 with G8 shed at measured ceiling, (C) next-sentence lookahead after compute cuts.
- No GPU container is running.
