---
type: CODING
time: 2026-11-26T23:00:20+05:30
summary: Generate four TTS WAVs from the owner mixed-language text with 4 s reference.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/gen_requested_wavs.py; /kaggle/working/arsenal_translit_sidecar/out/main_tts_indic_4s_1.wav
related: IDEA-0011; 20261126-230020-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use main Arsenal TTS, not a new model.
- Use the 4 s `1ket` reference.
- Split long text into parts and join with a short pause.
- Keep base Arsenal unchanged.

## Outcomes

- Four WAVs: `main_tts_indic_4s_1.wav` 4.24 s, `_2.wav` 6.30 s, `_3.wav` 8.95 s, `_4.wav` 4.08 s.
- All are 24 kHz mono PCM.

## Follow-up

- Owner listens to the four WAVs.
