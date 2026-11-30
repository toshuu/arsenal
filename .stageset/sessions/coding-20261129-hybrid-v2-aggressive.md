---
type: CODING
time: 2026-11-29T12:00:57+05:30
summary: Make hybrid transliteration slightly more aggressive and regenerate both WAVs.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/normalize.py; /kaggle/working/arsenal_translit_sidecar/runtime/gen_hybrid_tts.py; /kaggle/working/arsenal/workspace_hybrid_1ket_mt120_v2.wav; /kaggle/working/arsenal/workspace_hybrid_11mo_mt120_v2.wav; /kaggle/working/arsenal/workspace_hybrid_final_text_v2.txt
related: IDEA-0011; 20261129-120057-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Add `AO`, `ER`, and `EY` to the hybrid sound gate.
- Keep the keep-English set for function words.
- Keep the voice, token, and frame settings from the first generation.
- Write new WAVs with a `_v2` suffix so the owner can compare v1 and v2.

## Outcomes

- Changed tokens per paragraph rose from 3/4/5/3 to 6/9/8/6.
- `workspace_hybrid_1ket_mt120_v2.wav` is 28.72 s.
- `workspace_hybrid_11mo_mt120_v2.wav` is 28.0 s.
- Both files are 24 kHz mono PCM 16 and are in `/kaggle/working/arsenal/`.
- The final text is in `workspace_hybrid_final_text_v2.txt`.

## Verification

- `python -m py_compile` passed for `normalize.py`.
- Both model runs finished without an early stop.
- The chunker warned about 169 tokens against 120 tokens. The 576 frame cap let generation finish.

## Follow-up

- Owner listens to v1 and v2 WAVs and picks the better accent level.
- If v2 is too strong, remove `EY` from the gate and regenerate.
- Keep the base API unchanged until the listening gate passes.
