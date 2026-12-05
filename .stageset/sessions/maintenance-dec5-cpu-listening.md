---
type: MAINTENANCE
time: 2026-12-05T16:22:51+05:30
summary: CPU temp=0.3 listening pairs join cleanly (silence before boundary). GPU temp=0 diag artifact identified. Goal unchanged: strict gate still fails underruns/TTFA p95.
paths: outputs/standby_vs_fresh_cpu; Code/batch/p2_stream.py
related: FACT-0503; FACT-0504; FACT-0505
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Listening diagnostics at production temperature only. Temp=0 GPU WAVs are not representative.
- No GPU run for this fix (owner instruction: CPU only). The aborted GPU solo diagnostic was killed; no container remains.

## Outcomes

- CPU FP32 temp=0.3 pairs (hi1/hi2/en1, fresh and standby) in `outputs/standby_vs_fresh_cpu/`: pre-boundary 50 ms RMS 5-12 in all six files. Joins are clean.
- GPU temp=0 hi2 cut is attributable to greedy EOS timing at temp=0 in FP16 batched mode. Production temp is 0.3.
- EOS grace default remains 12.

## Follow-up

- Owner listens to CPU pairs, especially hi2 at about 3.4 s.
- Strict gate status unchanged: best config passes step/GPU/duty/throughput/TTFA-p50; fails TTFA p95 (258 ms) and utterance-start underruns under think=0 pacing.
- No GPU container is running.
