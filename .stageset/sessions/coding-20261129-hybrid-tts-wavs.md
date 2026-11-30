---
type: CODING
time: 2026-11-29T11:53:50+05:30
summary: Generate hybrid-accent TTS WAVs with 4 s 1ket and 11mo voices.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/gen_hybrid_tts.py; /kaggle/working/arsenal/workspace_hybrid_1ket_mt120.wav; /kaggle/working/arsenal/workspace_hybrid_11mo_mt120.wav
related: IDEA-0011; 20261129-114746-RUN; 20261129-115350-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use `BatchedStream` as the tested inference path.
- Use the first 4 s of `1ket` and `11mo` as voice prompts.
- Use `max_tokens=120` and a 576 frame cap.
- Keep teacher forcing off.
- Normalize the four paragraphs with `indian-accent-hybrid`.

## Outcomes

- `workspace_hybrid_1ket_mt120.wav` is 27.12 s.
- `workspace_hybrid_11mo_mt120.wav` is 27.52 s.
- Both files are 24 kHz mono PCM 16.
- Both files are in the sandbox `out/` folder and in `/kaggle/working/arsenal/`.
- No base Arsenal runtime file was changed.

## Verification

- Both model runs finished without an early stop.
- The chunker warned about 161 tokens against 120 tokens. The 576 frame cap let generation finish.
- Durations match the earlier 120-token tests.

## Follow-up

- Owner listens to both WAV files.
- If the sound gate needs changes, revise the sandbox map and regenerate.
- No base API change until the listening gate passes.
