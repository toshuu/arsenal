---
type: IDEATION
time: 2026-11-26T22:05:56+05:30
summary: Align transliteration sandbox with the written Claude plan.
paths: /kaggle/working/chat-claude-transliterate-suggesiton.txt; Ideas/IDEA-0011-transliteration-modes-sandbox.md
related: IDEA-0011; 20261126-220556-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Follow the written per-word logic exactly.
- Use all AK-NEI pairs as the name list. Do not grow a failure list.
- Read all Aksharantar splits. `test` holds the place pairs.
- Use CMUdict to guard common English words in `indic-lite`.
- Keep curated proper names as override only.
- Keep only high-confidence offline fill.

## Outcomes

- Rebuilt maps: 300,003 full entries and 1,183/1,184 names.
- `Pune`, `Mumbai`, `Nagpur`, `Yavatmal`, `Nashik`, and `Ladakh` work without manual entries.
- `in`, `and`, `offices`, `premium`, `office`, and `space` stay English in `indic-lite`.
- Warm lookup is 0.24 to 0.29 ms per sentence after a 0.871 s map load.

## Follow-up

- Regenerate the nine A/B WAVs before the listening gate.
- Add the API field only after owner acceptance.
