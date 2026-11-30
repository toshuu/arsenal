---
type: CODING
time: 2026-11-29T10:15:00+05:30
summary: Add indian-accent mode and test TTS settings with 4 s voice clips.
paths: /kaggle/working/29-nov.md; /kaggle/working/arsenal_translit_sidecar/runtime/normalize.py; /kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py; /kaggle/working/arsenal_translit_sidecar/build/build_accent_map.py; /kaggle/working/arsenal_translit_sidecar/data/accent_hi.json.gz; /kaggle/working/arsenal_translit_sidecar/data/accent_mr.json.gz
related: IDEA-0011
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use `BatchedStream` as the tested inference path.
- Use the first 4 s of a reference clip for new tests.
- Keep TF off. TF caused no EOS and repeated phrases at the end.
- Use sentence settings with `max_tokens=50` and a 224 frame cap for the clean flow test.
- Use `max_tokens=120` with a 576 frame cap when a larger token budget is needed.
- Keep the `indian-accent` mode separate from `original`, `indic-lite`, and `indic`.
- Build the accent map offline. Keep runtime work to one dict lookup per word.

## Outcomes

- Wrote `29-nov.md` with the full session record in simple English.
- Added mode `indian-accent` to the transliteration sandbox.
- Added an audit pane to the HTML playground.
- Fixed three bad spellings: `योर`, `व्हेयर`, and `हियर`.
- Added a sound check for English words that end in vowel plus `r`.
- Served the page on port 8092 through a Cloudflare quick tunnel.
- Wrote WAV files for refs PTT16, mspk14, mspk15, 1ket, and 11mo.
- Long WAV files are listed in `29-nov.md` with settings and duration.

## Verification

- `python -m py_compile` passed for the three changed Python files.
- `node --check` passed for the served JavaScript.
- `GET /health` returned the four modes and three languages.
- `POST /normalize` returned `व्हेदर यू आर लुकिंग फॉर थिस ओर that.` for the test sentence.

## Later work in the same session

- Built mode `indian-accent-hybrid`.
- Used CMUdict and the local IndicXlit model. Used no manual word list.
- Wrote `build/build_hybrid_map.py`, `data/hybrid_hi.json.gz`, and `data/hybrid_mr.json.gz`.
- Kept 21,322 Hindi entries and 22,346 Marathi entries.
- Kept English phrases in Latin script. Changed only high confidence words.
- The audit pane now covers both accent modes.
- `GET /health` lists five modes.

## Follow-up

- Improve hybrid spellings such as `इंड्स` before wide use.
- Listen to hybrid TTS output before changing the map rules.
- Keep runtime latency equal to the current mode.
