---
type: CODING
time: 2026-11-29T12:53:08+05:30
summary: Remove the pause after Kharadi in the 9sat hybrid WAV.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/gen_hybrid_tts.py; /kaggle/working/arsenal/workspace_hybrid_9sat_mt120.wav; Ideas/IDEA-0011-transliteration-modes-sandbox.md; /kaggle/working/29-nov.md
related: IDEA-0011; 20261129-125308-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Split only at sentence periods before a capital letter and at commas before a subject word.
- Keep `खराडी, पुणे?` in one text unit.
- Keep the clause split before `we हैव ...` as the repeat guard.
- Regenerate the 9sat WAV with the same seed and settings.

## Outcomes

- `workspace_hybrid_9sat_mt120.wav` is now 26.33 s.
- The file is 24 kHz mono PCM 16 and is in `/kaggle/working/arsenal/`.
- IDEA-0011 and `29-nov.md` record the change.

## Verification

- The printed normalized text shows `खराडी, पुणे?` in one unit.
- No chunk warning appeared. The run finished without an early stop.
- `--validate` passed after sync.

## Follow-up

- Owner listens to the WAV and confirms the phrase is smooth.
- Keep the base API unchanged until the listening gate passes.
