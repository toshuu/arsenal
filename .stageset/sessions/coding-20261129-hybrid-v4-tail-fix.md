---
type: CODING
time: 2026-11-29T12:15:09+05:30
summary: Remove the repeated final sentence from both hybrid TTS WAVs.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/gen_hybrid_tts.py; /kaggle/working/arsenal/workspace_hybrid_1ket_mt120_v4.wav; /kaggle/working/arsenal/workspace_hybrid_11mo_mt120_v4.wav; /kaggle/working/arsenal/workspace_hybrid_final_text_v4.txt
related: IDEA-0011; 20261129-121509-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the accepted v3 hybrid text and all voice and token settings.
- Send each paragraph as its own stream item.
- Join the four outputs with a 90 ms pause.
- Write new WAVs with a `_v4` suffix.

## Outcomes

- `workspace_hybrid_1ket_mt120_v4.wav` is 26.74 s.
- `workspace_hybrid_11mo_mt120_v4.wav` is 28.84 s.
- Both files are 24 kHz mono PCM 16 and are in `/kaggle/working/arsenal/`.
- The final text is in `workspace_hybrid_final_text_v4.txt`.
- No chunk warning appeared.

## Verification

- Non-overlapping tail correlation dropped for both voices.
- Both runs finished without an early stop.

## Follow-up

- Owner listens to both v4 WAV files and confirms the tail is not repeated.
- If the pause sounds too long, change `pause_ms` in the join step.
- Keep the base API unchanged until the listening gate passes.
