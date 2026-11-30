---
type: CODING
time: 2026-11-26T23:31:37+05:30
summary: Blind accent reference test for Arsenal English.
paths: /kaggle/working/arsenal_hybrid_sidecar/gen_accent_ref_test.py; /kaggle/working/arsenal_hybrid_sidecar/out/accent_ref_test/manifest.csv
related: 20261126-233137-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use Latin English text. No transliteration.
- Keep Arsenal base unchanged.
- Test 8 reference clips and 4 Indus controls.

## Outcomes

- 36 blind WAVs: `T001.wav` to `T036.wav`.
- Mapping is in `manifest.csv`.
- Owner listening is next.

## Follow-up

- If a natural Indian English reference passes, build accent-tagged voice profiles.
- If it fails, source natural Indian English speech and train a small LoRA adapter on a Kaggle GPU.
