---
type: PROBE
time: "2026-12-01T23:11:37+05:30"
summary: A CPU-int complete_kv patch is exact but saves only 3.7 percent on cond at B=64, below the 5 percent gate. Stop the CUDA graph direction.
paths: Code/tools/graph_probe.py; .stageset/runs/20261201-231137-RUN.md; .stageset/facts.md; situation-nov-30-1024.md
related: FACT-0296; FACT-0297; 20261201-231137-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Patch `complete_kv` in the probe only. No serving change.
- Limit the patch to flow_lm. The mimi decoder has different offset semantics, so
  it keeps the original path.
- Wrap the model calls in `torch.no_grad()`, as serving does.
- Verify audio with a fresh mimi state per path. The shared mimi state keeps
  stale conv state.
- Stop at the 5% gate. Do not try capture.

## Outcomes

- Patch is exact: cond, first latent, first audio, and mel distance all 0.0.
- All six flow_lm layers share one offset (error 0, row spread 0).
- B=64 p50: cond 14.750 to 14.199 ms, first 19.260 to 18.745 ms. Saved 0.551 ms
  on cond (3.7%) and 0.515 ms on first (2.7%), 1.066 ms total (3.1%).
- Gate is below 5%. Stop. The graph path is not worth it.
- The earlier 31.347 ms cond and 57.5% gap are invalid: that probe did not use
  `torch.no_grad()`.
- Next host sync if capture were tried: `attention.py:110`,
  `bool((pad > 0).any())`.
- No serving code changed. All apps were stopped.

## Follow-up

- Close CHECK-T4-GRAPH-01 and keep the shipped T4 path at B=512.
- Do not redesign the KV cache.
- No commit and no push were made in this session.
