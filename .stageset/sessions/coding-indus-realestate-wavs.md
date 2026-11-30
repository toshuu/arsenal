---
type: CODING
time: 2026-11-26T23:04:28+05:30
summary: Generate four real-estate WAVs with Indus TTS only.
paths: /kaggle/working/arsenal_hybrid_sidecar/indus/gen_realestate_indus.py; /kaggle/working/arsenal_hybrid_sidecar/indus/out/indus_realestate_1.wav
related: 20261126-230428-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use the Indus folder only. Do not mix models or normalizers from other folders.
- Use the bundled Inaya voice.

## Outcomes

- Four WAVs: 4.84 s, 7.88 s, 9.24 s, 5.0 s.
- All are 24 kHz mono PCM in the Indus `out` folder.

## Follow-up

- Owner listens to the four WAVs.
