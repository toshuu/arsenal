---
type: CODING
time: 2026-12-05T12:59:55+05:30
summary: Option B host path done: batch int16 emit and fade mask default on. N=200 step 87.8 ms; gate still fails. GPU clean.
paths: Code/batch/p2_stream.py; Code/batch/server.py; Code/batch/p2_stream.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py
related: IDEA-0017; 20261205-125730-RUN; FACT-0490
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Skip CUDA graph retry and TensorRT/Triton install. Host path had larger known costs.
- Batch int16 emit (`ARSENAL_P2_BATCH_EMIT`) and fade mask (`ARSENAL_P2_FADE_MASK`) are now default on in `p2_stream.py` and `common_env`. CPU parity is proven bit-identical for both.
- Next lever choice is open: admission off step thread, split GPU, or shed policy. No GPU container is running.

## Outcomes

- Fade: 26.2 ms -> 0.116 ms p50. Prep: 26.3 -> 0.179 ms at N=200.
- Emit: 33.7 -> 20.1 ms p50 at N=200. D2H bucket now carries the 26.6 ms GPU wait.
- Step p50 at N=200: 96.8 -> 87.8 ms. Duty 0.83, frames/s 2074. Gate still FAIL: TTFA p95 968 ms, underruns 40560.
- CPU tests pass: compile, int16 conversion parity, pcm passthrough, fade mask equality.

## Follow-up

- Choose next: admission off step thread (19.7 ms term), emit overlap with next GPU step, split GPU, or G8 shed policy.
- Keep GPU discipline: CPU first, one container, poll at most 20 s, hard timeout, kill and verify.
