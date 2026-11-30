---
type: CODING
time: 2026-11-29T11:29:21+05:30
summary: Fix hybrid mode so it transliterates all English words with safe spellings.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/normalize.py; /kaggle/working/arsenal_translit_sidecar/build/build_accent_map.py; /kaggle/working/arsenal_translit_sidecar/data/accent_hi.json.gz; /kaggle/working/arsenal_translit_sidecar/data/accent_mr.json.gz
related: IDEA-0011; 20261129-112917-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the curated accent map as the first layer in hybrid lookup.
- Use the Aksharantar full map at confidence 20.0 or more as the second layer.
- Use the IndicXlit map as the last layer.
- Add function words and number words to the curated lexicon.
- Map `you're` to `योर` with a post-build override. The sound check rejects the CMUdict vowel form.
- Apply protected-span token replacement only in the two accent modes.

## Outcomes

- `ends` now gives `एंड्स`. The weak `इंड्स` spelling is gone.
- Both accent modes leave no Latin token in the four owner texts.
- `original`, `indic-lite`, and `indic` are unchanged.
- Curated maps hold 1239 Hindi entries and 1240 Marathi entries.
- Warm latency stays near 0.5 ms per sentence.

## Verification

- `python -m py_compile` passed for both changed Python files.
- The build reported no sound-check rejections.
- All five modes were printed and compared.
- The bad-spelling check returned `False`.

## Follow-up

- Generate A/B WAVs with the fixed hybrid text and send them to the owner.
- Keep the listening gate open before any base API change.
