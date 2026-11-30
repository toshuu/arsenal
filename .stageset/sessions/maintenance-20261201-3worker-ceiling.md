---
type: MAINTENANCE
time: "2026-12-01T02:09:28+05:30"
summary: The 3-worker probe made B=768 and B=1024 worse. One L4 caps at B=512 with 2 workers. Record the negative scaling result, the final ceiling, and the serve_split smoke outcome.
paths: situation-nov-30-1024.md; Code/deploy/hunt_l4.py; Code/deploy/modal_app_l4.py
related: FACT-0279; FACT-0280; FACT-0281; 20261201-020928-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- One L4 serves B=512 with 2 GPU workers. Do not tune worker count for B above
  512.
- Scale beyond 512 with more containers at B=512, or cut the first-step cost
  with quantization or a smaller first step.
- `serve_split` serves the WebSocket and call path only. Keep `serve` for HTTP
  `/tts` until a remote HTTP branch exists.
- Cancel and barge-in are not required for the current goal. Documented as a
  known limitation.

## Outcomes

- 3 workers at B=768: 355.09 / 2774.28 ms. At B=1024: 475.10 / 1602.96 ms.
  Both are worse than 2 workers. Batch wait reached 2711 ms.
- Round-robin gave uneven batches: 384/192/192 and 512/256/256.
- The L4 was at 100% GPU, so the third copy added contention, not throughput.
- `serve_split` smoke test passed on the WebSocket path: health 200, 2 workers
  and 4 front-ends ready, correct PCM blobs, warm first byte 399 ms.
- `POST /tts` returned 500 on a split front-end. No remote HTTP branch.
- All Modal apps are stopped. No container is running.

## Follow-up

1. Cost per call: 1 L4 at B=512 against 2 T4 at B=256.
2. Poisson-arrival test at B=512.
3. Port the split to T4.
4. If a larger B is needed, test quantization or a smaller first step. Do not
   add workers.
