---
type: PROBE
time: "2026-12-01T22:47:36+05:30"
summary: Measure the T4 cond/first gap at B=64 and test a cond CUDA graph. The gap estimate is 57.5 percent. Graph capture fails with cudaErrorStreamCaptureInvalidated.
paths: Code/tools/graph_probe.py; .stageset/runs/20261201-224736-RUN.md; .stageset/facts.md; situation-nov-30-1024.md
related: FACT-0292; FACT-0293; 20261201-224736-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Measure the gap with a standalone probe, not the serving path.
- Use `model._run_flow_lm_and_increment_step`. The method is not on `model.flow_lm`.
- Remove the two inclusive `record_function` rows from the kernel sum.
- Stop after the graph capture failure. Do not chain workarounds.

## Outcomes

- B=64: `cond` wall p50 31.347 ms, `first` wall p50 42.812 ms, total 74.159 ms.
- GPU kernel busy for `cond` plus `first` is about 31.49 ms.
- Gap estimate is 57.5% at B=64. This is above the 30% gate.
- The probe VRAM is inflated by the profiler. B=256 hit OOM in the probe.
- CUDA graph capture of `cond` fails with
  `AcceleratorError: cudaErrorStreamCaptureInvalidated`.
- No serving code changed. All apps were stopped.

## Follow-up

- The planner must choose one diagnosis for the capture error:
  `capture_error_mode="relaxed"`, `CUDA_LAUNCH_BLOCKING=1` with per-op logging,
  or capture only the non-zero-size part of `cond`.
- Re-measure the gap on the real worker path before a graph decision at B=256.
- No commit and no push were made in this session.
