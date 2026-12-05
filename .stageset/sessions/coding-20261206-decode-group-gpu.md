---
type: CODING
time: 2026-12-06T00:24:54+05:30
summary: GPU decode grouping: isolated Mimi drops 15% (K=2) and 23% (K=4) with 52.7 dB parity, but the full 200-live step drops only 2.5-2.8%. Recommend park.
paths: Code/deploy/modal_dec5_probe.py; Code/batch/p2_stream.py; Code/probes/check_decode_group_parity.py; Code/experiments/p2_stream_smoke.py; Code/experiments/p2_stream_bench.py; deepseek-sprint2dec5-plan.md
related: IDEA-0018; FACT-0085; FACT-0421; FACT-0489; 20261206-001725-RUN; 20261206-001726-RUN; 20261206-002454-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Recommend park for decode grouping. The isolated Mimi gain is real, but the
  full step gain is only 2.5-2.8% at 200 live, and `standby=1` disables it.
- Keep `ARSENAL_P2_DECODE_GROUP` default off. Do not wire it into the ship
  config.
- The ring must be 281 for K=2 and 313 for K=4, not 272.

## Outcomes

- GPU parity: K=2 52.84 dB, K=4 52.66 dB (floor 22.64 dB).
- Isolated Mimi per frame: 25.99 -> 22.60 (K=2) -> 21.15 ms (K=4).
- Full step at 200 live: 36.50 -> 35.61 -> 35.53 ms/frame; fps 5479 -> 5617
  -> 5630.
- All Modal apps stopped; 0 tasks remain.

## Follow-up

- Move to Tier 1 item 1 (sync/lock removal). Re-test grouping only after the
  step is no longer host-bound, and only with standby handled.
