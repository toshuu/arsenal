---
type: PROBE
time: "2026-12-01T22:53:34+05:30"
summary: Name the op that aborts the T4 cond CUDA graph. It is the host sync in complete_kv, attention.py:12, from cuStreamSynchronize.
paths: Code/tools/graph_probe.py; .stageset/runs/20261201-225334-RUN.md; .stageset/facts.md; situation-nov-30-1024.md
related: FACT-0294; FACT-0295; 20261201-225334-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Split the zero-size conditioner out of the graph, as the plan states.
- Use `capture_error_mode="relaxed"` first.
- If relaxed fails, rerun with `CUDA_LAUNCH_BLOCKING=1` and print the traceback.
- Stop after the op is named. Do not change model code in a probe.

## Outcomes

- Split plus relaxed still fails with `cudaErrorStreamCaptureInvalidated`.
- The static scan found `int(offset.view(-1)[0].item())` in `complete_kv`.
- `CUDA_LAUNCH_BLOCKING=1` named the first op: `attention.py:12`,
  `not torch.all(...)`, which syncs the host. Driver error
  `CUDA_ERROR_STREAM_CAPTURE_UNSUPPORTED` from `cuStreamSynchronize`.
- Capture of `cond` needs a model-side change. The zero-size path is not the
  cause.
- No serving code changed. All apps were stopped.

## Follow-up

- Decide if a graph-safe `complete_kv` is worth a model change. It is not part of
  the current serving plan.
- Re-measure the gap on the real worker path at 256 rows per worker before any
  graph decision.
- No commit and no push were made in this session.
