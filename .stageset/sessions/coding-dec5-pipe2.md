---
type: CODING
time: 2026-12-05T13:07:33+05:30
summary: Pipe2 done: non-blocking emit works, step p50 73.9 ms at N=200, but TTFA p50 regresses to 297 ms. Flag stays off. GPU clean.
paths: Code/batch/p2_stream.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py
related: IDEA-0017; 20261205-130512-RUN; FACT-0491
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- `ARSENAL_P2_PIPE2` stays default off. It improves step p50/p95 but regresses TTFA p50 past the 250 ms limit.
- Fade mask and batch emit stay default on. They are proven and do not regress TTFA.
- Next lever is a planner choice: true admit worker thread, split GPU, or G8 shed policy.

## Outcomes

- Emit overlap works: step-thread `d2h` 0.118 ms, `emit` 0.877 ms at N=200. Delivery thread owns wait and callbacks; deferred `on_done` shows no loss (0 errors).
- Step at N=200: p50 73.9 ms, p95 108.9 ms. Still fails the 80 ms budget at p95.
- TTFA at N=200: p50 296.7 ms (fail), p95 832.7 ms (fail). Underruns 38873. Duty 0.838.
- Admit bucket is 54.4 ms: CPU tokenization and install copies still run on the step thread. Side-stream pipelining is not a worker thread.

## Follow-up

- Option A: true admit worker thread. Check thread safety of concurrent flow-LM forward first.
- Option B: split GPU. Flow on T4 #1, Mimi on T4 #2, pipelined across GPUs.
- Option C: G8 shed/backpressure above measured N as production safety net.
- No GPU container is running.
