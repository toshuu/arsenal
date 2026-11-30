---
type: MAINTENANCE
time: 2026-11-26T22:01:33+05:30
summary: Add Nagpur and remove low-confidence IndicXlit fill entries.
paths: /kaggle/working/arsenal_translit_sidecar/build/fill_with_indicxlit.py; /kaggle/working/arsenal_translit_sidecar/data/observed_failures.json
related: IDEA-0011; 20261126-220133-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep IndicXlit fill only when n-best margin is at least 0.5.
- Keep `indic` mode full. It uses the Aksharantar full map, so common English words can become Indic words.
- Keep `indic-lite` selective.

## Outcomes

- `in` no longer becomes `आइएन` in `indic` mode.
- `nagpur` becomes `नागपूर` in both modes.
- `offices` still becomes `आफिसेज` in `indic` mode from Aksharantar.

## Follow-up

- Owner uses `indic-lite` for selective output.
