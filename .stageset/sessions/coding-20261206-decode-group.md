---
type: CODING
time: 2026-12-06T00:17:26+05:30
summary: Added P2 decode grouping behind ARSENAL_P2_DECODE_GROUP, proved CPU parity, and found the ring must be 288 for K=2 and 320 for K=4.
paths: Code/batch/p2_stream.py; Code/probes/check_decode_group_parity.py; Code/deploy/modal_dec5_probe.py; Code/experiments/p2_stream_smoke.py; Code/experiments/p2_stream_bench.py; deepseek-sprint2dec5-plan.md
related: IDEA-0018; FACT-0085; 20261206-001725-RUN; 20261206-001726-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep decode grouping default off. It falls back to 1 when standby, pipeline,
  fastlane, r0, or mimi compact/prefix is enabled.
- Do not trust the plan's `ARSENAL_MIMI_RING=272` for grouping. The ring must be
  at least `context + K*mimi_steps - 1`: 281 for K=2, 313 for K=4.

## Outcomes

- CPU parity: K=2 ring 288 gives 116.52 dB, K=4 ring 320 gives 115.47 dB.
- Ring 272 with K=2 gives 14.59 dB. Ring 272 with K=8 gives 1.96 dB.
- End-to-end CPU smoke matches `decode_solo` at int16 max abs diff 1 for K=2
  and K=4.
- Added `group_ab` to the Modal probe and per-frame metrics to the bench.
- GPU A/B is BLOCKED here: no `modal` package and no GPU.

## Follow-up

- Owner runs `group_ab` and the cap-200 bench A/B. Keep grouping only if Mimi
  time per frame and step p95 fall, and parity stays at the FP16 floor.
- If grouping wins, handle standby before production use.
