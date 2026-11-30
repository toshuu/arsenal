---
type: MAINTENANCE
time: 2026-11-26T21:51:04+05:30
summary: Add Mumbai and Yavatmal to the transliteration lite map.
paths: /kaggle/working/arsenal_translit_sidecar/data/observed_failures.json; /kaggle/working/arsenal_translit_sidecar/build/build_maps.py
related: IDEA-0011; 20261126-214054-RUN; 20261126-215104-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- `indic-lite` stays selective. It transliterates observed named entities only.
- `indic` stays full by design. Do not change it.
- Add named entities to the observed map when the owner reports a miss.

## Outcomes

- Added `mumbai` to Hindi and Marathi maps as `मुंबई`.
- Added `yavatmal` as `यवतमाल` for Hindi and `यवतमाळ` for Marathi.
- Demo server and public URL pass the owner sample.

## Follow-up

- Owner tests more named entities in `indic-lite`.
