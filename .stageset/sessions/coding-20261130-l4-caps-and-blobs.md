---
type: CODING
time: "2026-11-30T21:20:00+05:30"
summary: Lift L4 batch caps, send PCM blobs, document why high B still stalls on the event loop, and record verified B=512/768/1024 results.
paths: Code/batch/server.py; Code/deploy/modal_common.py; Code/deploy/modal_app.py; Code/deploy/modal_app_l4.py; situation-nov-30-1024.md; .stageset/runs/20261130-211227-RUN.md; .stageset/facts.md
related: FACT-0255; FACT-0256; FACT-0257; 20261130-211227-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Lift batch caps to 2048 in probe and serving config.
- Send one concatenated PCM blob per frame group; keep group default at 4.
- Keep first frame immediate.
- Keep `chunk_done` and `started`; skip only `chunk_start` and `utterance_done`
  in the probe.
- Document the remaining event-loop ceiling instead of buying a larger GPU.

## Outcomes

- Caps were lifted. The forced 640-row split is gone.
- Group-4 blob run on L4: B=512 356.47 ms median p95, B=768 495.14 ms,
  B=1024 2722.66 ms, 0 errors.
- Group-24 blob was worse at B=512 (404.36 ms) because conversion was bunched
  at the end.
- At B=1024, client send spread was 82 ms while server receive spread was
  759 ms. The remaining ceiling is the server event loop.
- Situation document updated. Local suite passes at 333 tests. App stopped.

## Follow-up

- Split client and server into separate Modal containers in the same region.
- If receive spread stays, move serving off the Python asyncio hot path.
- Only then test L40S/H100 with TRT or quantization.

## Root cause

L4's extra GPU power stays idle because the single asyncio event loop cannot
receive and dispatch 1024 bursts fast enough. CPU/protocol work, not GPU FLOPs,
is the ceiling.
