---
type: MAINTENANCE
time: 2026-11-26T22:34:26+05:30
summary: Replace demo examples with English-to-Hindi indic-lite cases.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py
related: IDEA-0011; 20261126-223426-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- All examples use English input.
- All examples set language to Hindi.
- All examples run in `indic-lite`.

## Outcomes

- Removed mixed-language examples.
- Added 20 English-to-Hindi examples with Indian names and places.
- Hindi language and `indic-lite` are the defaults.

## Follow-up

- Owner clicks examples and reports any wrong spoken text.
