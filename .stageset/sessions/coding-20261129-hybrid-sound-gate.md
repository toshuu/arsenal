---
type: CODING
time: 2026-11-29T11:47:46+05:30
summary: Keep most English in hybrid and change only accent-critical words.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/normalize.py
related: IDEA-0011; 20261129-114746-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Add a sound gate before hybrid lookup.
- Change proper names and words with Hindi-absent sounds only.
- Keep function words in Latin script through a keep-English set.
- Keep the three lookup layers and curated spellings from the earlier fix.

## Outcomes

- Most words stay in Latin script. Each owner text changes three to five tokens.
- `ends` gives `एंड्स`. `have` gives `हैव`. `business` gives `बिज़नेस`.
- `the`, `your`, `you're`, `looking`, `office`, `premium`, and number words stay in Latin script.

## Verification

- `python -m py_compile` passed.
- All four owner texts were printed with changed tokens.

## Follow-up

- Owner listening decides if any gated word must stay in Latin script or any kept word must change.
- Keep the base API unchanged until the listening gate passes.
