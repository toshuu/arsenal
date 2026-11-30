---
type: CODING
time: 2026-11-29T12:32:30+05:30
summary: Make hybrid TTS deterministic and document the phrase-repeat bug and mitigation.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/gen_hybrid_tts.py; /kaggle/working/arsenal/workspace_hybrid_1ket_mt120_v5.wav; /kaggle/working/arsenal/workspace_hybrid_11mo_mt120_v5.wav; /kaggle/working/arsenal/workspace_hybrid_final_text_v5.txt; Ideas/IDEA-0011-transliteration-modes-sandbox.md; /kaggle/working/29-nov.md
related: IDEA-0011; 20261129-123230-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the accepted v3 hybrid text and phrase pass.
- Use a fixed Torch seed for every voice.
- Split text at commas and at sentence periods before a capital letter.
- Join text units with a 90 ms pause.
- Document the repeat bug and its mitigation in StageSet and in `29-nov.md`.

## Outcomes

- `workspace_hybrid_1ket_mt120_v5.wav` is 25.92 s.
- `workspace_hybrid_11mo_mt120_v5.wav` is 27.67 s.
- Two runs with the same seed gave identical WAV bytes for both voices.
- `sq. ft.` stays intact after the text split.
- IDEA-0011 and `29-nov.md` now describe the hybrid mode, all five builds, and the bug status.

## Verification

- SHA-256 hashes matched across two seeded runs.
- The printed normalized text contains `स्क्वायर फीट`.
- `--validate` passed after sync.

## Follow-up

- Owner listens to the v5 WAV files.
- If a repeat is still heard, change the seed or shorten the failing text unit and regenerate.
- Keep the base API unchanged until the listening gate passes.

## Unsolved item

- A spectral repeat check could not separate repeated speech from normal speech. It is not used as a gate.
- The owner listening gate is still open.
