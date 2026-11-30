---
type: MAINTENANCE
time: 2026-11-26T21:57:44+05:30
summary: Add 20 clickable indic-lite examples to the transliteration demo.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py
related: IDEA-0011; 20261126-215744-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Default mode is `indic-lite`.
- Every example click sets mode to `indic-lite`.
- `original` and `indic` stay selectable.

## Outcomes

- Added 20 examples that cover named entities, numbers, currency, email, domain, and square footage.
- Tested each example text through `normalize()` before adding it.
- Public URL serves the updated page.

## Follow-up

- Owner clicks examples and reports any wrong spoken text.
