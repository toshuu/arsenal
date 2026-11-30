---
type: CODING
time: 2026-11-29T11:39:30+05:30
summary: Limit hybrid mode to accent-critical words and keep safe English phrases.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/normalize.py; /kaggle/working/arsenal_translit_sidecar/build/build_accent_map.py; /kaggle/working/arsenal_translit_sidecar/data/accent_hi.json.gz; /kaggle/working/arsenal_translit_sidecar/data/accent_mr.json.gz
related: IDEA-0011; 20261129-113930-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the three-layer lookup from the earlier fix.
- Remove the function words and number words from the curated lexicon.
- Remove the `you're` override, single-letter lookup, and protected-span replacement.
- Keep `with` as a curated entry. It has the Hindi-absent `th` sound.
- Leave safe English phrases in Latin script.

## Outcomes

- Hybrid now changes content words and proper names only.
- `ends` gives `एंड्स`. The weak `इंड्स` spelling stays gone.
- Function words and number words stay in Latin script.
- Curated maps hold 1223 Hindi entries and 1224 Marathi entries.

## Verification

- `python -m py_compile` passed for both changed Python files.
- The build reported no sound-check rejections.
- All four owner texts were printed with changed tokens and left tokens.

## Follow-up

- Owner listening decides if any function word or number phrase must change.
- Keep the base API unchanged until the listening gate passes.
