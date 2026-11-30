---
type: CODING
time: "2026-11-30T19:08:00+05:30"
summary: Restore the 30 Nov T4 median p95 at B=256 by caching WebSocket text normalization and add client send timing to the probe.
paths: Code/batch/server.py; Code/deploy/modal_app.py; Code/probes/ws_burst_gate_client.py; .stageset/runs/20261130-190319-RUN.md; .stageset/facts.md
related: IDEA-0016; FACT-0231; FACT-0241; FACT-0245; FACT-0246; FACT-0247; 20261130-190319-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the IDEA-0016 suggested settings for all probes.
- Keep the production formation unchanged.
- Cache normalized text. The input is deterministic. `/admin/reload` clears
  the cache.

## Outcomes

- Added an LRU cache for `_normalized` in `Code/batch/server.py`.
- `prep_norm_p95` fell from 1-3 ms to 0.01 ms.
- Two standalone B=256 runs gave median p95 263.59 ms and 239.42 ms, both
  below the 290.66 ms morning target, with 0 errors.
- Full sweep B=256 was 449.12 ms median p95. The cause is not proved.
- Added client send-start and send-done timing to the probe client. Client
  send spread was 20-22 ms at B=256.
- Removed an orphaned clock-lock line from the probe script.
- Local suite passes at 333 tests. All Modal apps were stopped and polled.

## Follow-up

- Decide if the full sweep must also meet 290.66 ms at B=256.
- Investigate the worst per-rep tail, which is above 1100 ms in standalone
  runs and 2486 ms in the full sweep.
- Do not claim production readiness until the full sweep is stable.
