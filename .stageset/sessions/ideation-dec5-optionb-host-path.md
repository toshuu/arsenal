---
type: IDEATION
time: 2026-12-05T12:54:45+05:30
summary: dec5 Option B host path: batch int16 emit, fade mask, overlapped sender. Skip CUDA graph and TensorRT.
paths: Ideas/IDEA-0017-dec5-sprint1-mimi-decoder.md
related: IDEA-0017; 20261205-122016-RUN; 20261205-122306-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Skip CUDA graph retry. Best case saves launch overhead only (1-2 ms). Compute is unchanged. It cannot close a 17+ ms gap.
- Skip TensorRT/Triton install for now. Conv stack is about 16 ms; best case saves 4-6 ms. Not worth GPU credits before host path is fixed.
- Do Option B in order: (1) batch int16 emit on GPU with one D2H and row views; (2) keep sender thread overlap; (3) replace indexed fade with a device bool mask and where; (4) rerun the N=128/200 gate.
- New flags, default off until gate passes: `ARSENAL_P2_BATCH_EMIT`, `ARSENAL_P2_FADE_MASK`. Existing `ARSENAL_MIMI_ATTN_WINDOW` stays.
- CPU tests first. One Modal container for the gate. Poll at most 20 s. Hard timeout. Kill app and container at end. Verify no container remains.

## Outcomes

- Evidence: N=200 step p50 96.8 ms vs 80 ms budget. Emit ~34 ms, prep/fade ~26 ms, flow 11.6 ms, Mimi ~26 ms GPU (+6 host), admit ~13.5 ms. Mimi-only fix is done; host path is the bottleneck.

## Follow-up

- Implement fade mask and batch emit behind flags.
- Run CPU compile and parity tests.
- Run one gate: `--ns 128,200 --prebuffers 80 --mimi-window 1 --fast-first 1 --sender-thread 1 --batch-emit 1`.
- Write run report and facts. If gate still fails, split-GPU and shed policy are the next levers.
