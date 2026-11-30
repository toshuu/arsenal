---
type: MAINTENANCE
time: "2026-12-01T02:56:00+05:30"
summary: Pin a START HERE block at the top of the handoff with the verified B=512 state, the 73% matmul profile, the FP8 decision, exact next steps, commands, and hazards, so the direction cannot drift.
paths: situation-nov-30-1024.md; Code/deploy/modal_common.py; Code/batch/server.py; Code/deploy/modal_app_l4.py; Code/deploy/hunt_l4.py
related: FACT-0273; FACT-0280; FACT-0281; FACT-0283; FACT-0285; 20261201-025319-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- The next lever is FP8 quantization of `flow_lm` linear layers, not CUDA
  graphs and not TRT. The profiler shows 73% of CUDA time is matmul.
- Keep norms, embeddings, the conv stack, and the vocoder in FP16.
- T4 stays FP16. It gets little from quantization.
- One L4 remains B=512 with 2 workers. Do not add workers.
- If FP8 fails or the gain is too small, try manual CUDA graph capture on the
  `cond` and `first` blocks. TRT is last. Ship B=512 if none work.

## Outcomes

- `situation-nov-30-1024.md` now starts with a **START HERE** block. It holds
  the objective, verified state, first-byte budget, profile result, decision,
  failed attempts, exact next actions, commands, and hazards.
- The block explicitly supersedes older sections on conflict.
- It records the FP8 implementation steps, the B=768 follow-up, the audio gate,
  and the fallback order.
- No Modal app is running.

## Follow-up

1. Add `torchao` to the probe image only.
2. Gate FP8 in `Engine.load()` with `ARSENAL_FP8=1`; probe `--fp8`.
3. Run B=512 and compare `stage_ms` and median to the FP16 baseline.
4. If it improves, run B=768 and judge worst p95.
5. Audio gate on Hindi/Indic and English.
