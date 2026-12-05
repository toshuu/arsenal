---
type: MAINTENANCE
time: 2026-12-05T16:08:52+05:30
summary: EOS grace=6 fixes mid-word truncation at chunk joins. WAVs regenerated and verified locally. Goal status: close, strict gate still fails on underruns/TTFA p95.
paths: Code/batch/p2_stream.py; Code/deploy/modal_common.py; Code/deploy/modal_dec5_probe.py; outputs/standby_vs_fresh
related: FACT-0499; FACT-0500; FACT-0502; FACT-0503
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- EOS grace default is now 6 frames (`ARSENAL_P2_EOS_GRACE=6` in code and `common_env`). Grace frames emit after EOS before the row frees or continues.
- The truncation defect affected fresh and standby modes equally. It is an FP16 EOS-timing issue, not standby-specific.

## Outcomes

- CPU isolation: FP32 solo and batched generation both complete the hi2 sentence (31 frames, quiet tail). GPU FP16 cut loud mid-word at the same frame count.
- With grace=6, regenerated pairs show decay to near-silence before each join (hi2 RMS 1730 -> 161 -> 48 across the boundary). Standby vs fresh still match (corr 1.0).
- WAVs updated in `outputs/standby_vs_fresh/` (14 files) for owner listening.

## Follow-up

- Owner listens to regenerated pairs at joins.
- Strict gate status unchanged: best config passes step/GPU/duty/throughput/TTFA-p50; fails TTFA p95 (258 ms) and hold underruns (7603, mostly utterance-start idle gaps) under think=0 pacing with 80 ms prebuffer.
- Optional confirmation gate run with grace=6 (about 4 min GPU) if strict numbers with the final config are required.
- No GPU container is running.
