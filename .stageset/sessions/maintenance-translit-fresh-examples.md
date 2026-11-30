---
type: MAINTENANCE
time: 2026-11-26T22:43:23+05:30
summary: Replace demo examples with 20 new English sentences using unused names.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py
related: IDEA-0011; 20261126-224323-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- No repeated names or places from the earlier example sets.
- Pick names from AK-NEI, not from a failure list.
- Keep all input in English and all output in Hindi.

## Outcomes

- Added 20 new examples with 20 distinct AK-NEI names.
- Live page and API pass.

## Follow-up

- Owner tests the new examples and reports wrong spoken text.
