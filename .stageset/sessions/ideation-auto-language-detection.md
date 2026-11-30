---
type: IDEATION
time: "2026-11-29T23:41:09+05:30"
summary: Plan majority language detection on raw input with a manual API override.
paths: Ideas/IDEA-0012-auto-language-detection.md; Skeletons/Code/batch/text_normalize.py; Skeletons/Code/batch/server.py
related: IDEA-0009; IDEA-0011
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Detect the request language from the raw input text before normalization.
- Use a word-level majority vote over script families. Do not use a character count.
- Map Devanagari to the default language when the default is `hi` or `mr`. Otherwise map it to `hi`.
- A tie or no script signal uses the default language from `ARSENAL_TEXT_LANG`.
- Keep the existing `lang` payload field as the manual override. A supplied `lang` overrides detection.
- Run detection before normalization so normalized number words cannot bias the vote.
- Do not wire transliteration into the base server in this session.

## Outcomes

- Skeletons for `text_normalize.py` and `server.py` move to the next revision.

## Follow-up

- Implement the skeletons. Run the checks. Save run reports.
