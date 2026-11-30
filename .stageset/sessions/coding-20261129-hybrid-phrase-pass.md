---
type: CODING
time: 2026-11-29T12:09:20+05:30
summary: Keep English phrases in hybrid and transliterate isolated English words.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/normalize.py; /kaggle/working/arsenal/workspace_hybrid_1ket_mt120_v3.wav; /kaggle/working/arsenal/workspace_hybrid_11mo_mt120_v3.wav; /kaggle/working/arsenal/workspace_hybrid_final_text_v3.txt
related: IDEA-0011; 20261129-120919-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep a run of two or more consecutive English words in Latin script.
- Send a single isolated English word through full lookup without the sound gate.
- Keep the v2 sound gate and all voice and token settings.
- Write new WAVs with a `_v3` suffix for A/B comparison.

## Outcomes

- `Looking for a premium`, `where you find the`, `your professional`, `to the next`, `from two thousand`, and `and find the right` stay in English.
- `Your`, `here`, `and`, and `Connect` become Devanagari.
- `workspace_hybrid_1ket_mt120_v3.wav` is 29.28 s.
- `workspace_hybrid_11mo_mt120_v3.wav` is 28.72 s.
- The final text is in `workspace_hybrid_final_text_v3.txt`.

## Verification

- `python -m py_compile` passed for `normalize.py`.
- The four other modes printed unchanged output.
- Both model runs finished without an early stop.
- The chunker warned about 171 tokens against 120 tokens. The 576 frame cap let generation finish.

## Follow-up

- Owner listens to v1, v2, and v3 WAV files and picks the best level.
- If isolated function words must stay English, add them to the keep-English set.
- Keep the base API unchanged until the listening gate passes.
