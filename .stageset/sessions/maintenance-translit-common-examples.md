---
type: MAINTENANCE
time: 2026-11-26T22:54:03+05:30
summary: Replace demo examples with 20 common-term English sentences, no places or names.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py
related: IDEA-0011; 20261126-225403-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- No place names and no person names in this example set.
- Use AK-NEI common terms that transliterate in `indic-lite`.
- Keep all input in English and all output in Hindi.

## Outcomes

- Added 20 new examples with 20 distinct common terms.
- Live page and API pass.

## Follow-up

- Owner tests the new examples and reports wrong spoken text.
