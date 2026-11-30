---
type: CODING
time: 2026-11-29T12:50:06+05:30
summary: Generate the hybrid WAV with the 9sat voice at 8 s conditioning.
paths: /kaggle/working/arsenal/workspace_hybrid_9sat_mt120.wav; Ideas/IDEA-0011-transliteration-modes-sandbox.md; /kaggle/working/29-nov.md
related: IDEA-0011; 20261129-125006-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use `/kaggle/working/arsenal/9sat.wav` as the only reference voice.
- Use the first 8.0 s of that source.
- Keep the v5 text, seed, token limit, frame cap, and join gap.

## Outcomes

- `workspace_hybrid_9sat_mt120.wav` is 27.2 s.
- The file is 24 kHz mono PCM 16 and is in `/kaggle/working/arsenal/`.
- IDEA-0011 and `29-nov.md` record the build.

## Verification

- No chunk warning appeared. The run finished without an early stop.
- `--validate` passed after sync.

## Follow-up

- Owner listens to the 9sat WAV.
- Keep the base API unchanged until the listening gate passes.
