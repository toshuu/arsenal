---
type: CODING
time: 2026-11-29T12:39:15+05:30
summary: Generate the hybrid WAV with the g_excited_009 reference voice.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/gen_hybrid_tts.py; /kaggle/working/arsenal/workspace_hybrid_g_excited_009_mt120.wav; Ideas/IDEA-0011-transliteration-modes-sandbox.md; /kaggle/working/29-nov.md
related: IDEA-0011; 20261129-123915-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use `/kaggle/working/arsenal/g_excited_009.mp3` as the only reference voice.
- Keep the v5 text, seed, token limit, frame cap, and join gap.
- Add an `ARSENAL_TTS_REF` override to the generation script.

## Outcomes

- `workspace_hybrid_g_excited_009_mt120.wav` is 26.83 s.
- The file is 24 kHz mono PCM 16 and is in `/kaggle/working/arsenal/`.
- The source MP3 is 4.532 s, 44.1 kHz, mono. `BatchedStream` used its first 4.0 s.
- IDEA-0011 and `29-nov.md` record the custom-voice build.

## Verification

- No chunk warning appeared. The run finished without an early stop.
- `--validate` passed after sync.

## Follow-up

- Owner listens to the custom-voice WAV.
- If a repeat is heard, change the seed or shorten the failing text unit and regenerate.
- Keep the base API unchanged until the listening gate passes.
