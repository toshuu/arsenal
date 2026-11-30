---
type: MAINTENANCE
time: "2026-12-01T01:55:34+05:30"
summary: Add Claude's full-story section to the handoff, with timeline, root causes, the failed uvicorn --workers attempt, the GPU-bound insight, open items, warnings, and the ship-B=512 decision rule. Then start the serve_split smoke test.
paths: situation-nov-30-1024.md; Code/deploy/modal_app_l4.py; Code/probes/ws_burst_gate_client.py; docs/l4-split-test-howto.md
related: FACT-0231; FACT-0241; FACT-0246; FACT-0250; FACT-0258; FACT-0267; FACT-0273; FACT-0276
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Ship B=512 per L4 now. Treat B=768 and B=1024 as upside. A larger B needs a
  measured pass on the median and the worst gate before it replaces the unit.
- Do not change the production `serve` ASGI app without approval. `serve_split`
  is a separate function and stays untested until the smoke test passes.
- Smoke-test `serve_split` before spending more L4 time on the 3-worker probe.

## Outcomes

- `situation-nov-30-1024.md` now has the full story: timeline, six root causes
  with facts, the failed `uvicorn --workers 4` attempt and why it failed, the
  move from CPU-bound to GPU-bound, the open items, the warnings, and the
  decision rule.
- Claude's next steps are recorded in priority order: serve_split smoke test,
  3-worker B=768, cost per call and Poisson, T4 split port.
- The 3-worker probe is still queued; no L4 container was available.

## Follow-up

1. Smoke-test `serve_split` on L4: `/health`, one `/tts`, one WebSocket call with
   PCM blob frames, then cancel and barge-in.
2. Run 3 workers at B=768 and B=1024 with the 500 ms cap.
3. Measure cost per call and run a Poisson-arrival test.
4. Port the split to T4.
