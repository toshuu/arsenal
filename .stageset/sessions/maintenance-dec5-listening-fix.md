---
type: MAINTENANCE
time: 2026-12-05T15:40:00+05:30
summary: Listening WAVs regenerated with natural boundaries. Standby joins smooth (SNR 63-999 dB). Best config stands; strict gate still fails on underruns + TTFA p95.
paths: Code/deploy/modal_dec5_probe.py; outputs/standby_vs_fresh
related: FACT-0500; FACT-0502; 20261205-150406-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- The abrupt stop in the first WAV set was a diagnostic artifact: chunk 1 was capped at 16 frames mid-sentence. Regenerated with one short sentence per chunk 1 (cap 64, EOS-triggered continuation).
- No code change to serving paths. Only the diagnostic texts/cap changed.

## Outcomes

- Local analysis of the first set: no dropout (longest silence 24-39 ms), boundary jump at/below global p99.9. The defect was semantic (mid-sentence cut), not audio corruption.
- Regenerated pairs: standby vs fresh durations/RMS/max-jump match per pair; boundary SNR 63-999 dB; global corr 1.0. WAVs in `outputs/standby_vs_fresh/` (14 files) for owner listening at the marked boundaries (48000-69120 samples).
- Goal status unchanged: strict G-A still fails (hold underruns 7603, TTFA first p95 258 ms). Step, GPU, duty, throughput, and TTFA p50 pass at N=200 on one T4.

## Follow-up

- Owner listens to regenerated pairs at boundaries.
- Ship decision: accept best config with documented residuals, or fund utterance-start latency work (first-frame path) for a strict pass.
- No GPU container is running.
