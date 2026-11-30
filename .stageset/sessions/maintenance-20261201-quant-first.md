---
type: MAINTENANCE
time: "2026-12-01T02:37:29+05:30"
summary: Record Claude's quantization-first order (FP8 on L4), the matmul-vs-overhead decision rule, and the new torch.profiler instrumentation. One profiled B=512 batch is queued.
paths: Code/batch/server.py; Code/deploy/modal_app_l4.py; Code/deploy/hunt_l4.py; situation-nov-30-1024.md
related: FACT-0282; FACT-0283; FACT-0284; 20261201-021724-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Quantization before TRT. FP8 (E4M3) first on L4, INT8 W8A8 second, TRT last.
- Because the batch is 256 rows, the work is compute-bound: activation
  quantization is needed, not weight-only.
- T4 stays on FP16. It gets little from quantization.
- Do not pick FP8 or CUDA graphs until one profiler run shows the matmul share.
- If neither works, ship B=512 per L4.

## Outcomes

- Added `ARSENAL_PROFILE=1`: the first synthesized batch runs under
  `torch.profiler` (CPU + CUDA) and prints a `PROFILE_TABLE` by CUDA time.
- Probe `--profile-batch`; hunter argument 8; worker logs are dumped when
  profiling or compile is on.
- `--compile-mode` now also sets `TORCH_LOGS=graph_breaks` to catch the
  crashing op.
- 337 tests pass.
- A profiled B=512 run is queued: 19 attempts, no L4 container yet.

## Follow-up

1. Read `PROFILE_TABLE` and classify the time.
2. Matmul-heavy: torchao FP8 on the linear layers of `cond` and `first`; keep
   norms, embeddings, and vocoder in FP16. Measure B=512 and 768; run the audio
   gate on Hindi and English.
3. Overhead-heavy: manual CUDA graph capture on the two blocks.
4. Capture the exact crashing op from `graph_breaks`; wrap it as an opaque call
   and retry compile if it is a single op.
5. Otherwise ship B=512 per L4.
