---
type: CODING
time: "2026-11-29T23:41:09+05:30"
summary: Add majority language detection on raw input with a manual lang override.
paths: Code/batch/text_normalize.py; Code/batch/server.py; Code/tests/test_text_normalize.py; Code/probes/check_lang_detect.py; Ideas/IDEA-0012-auto-language-detection.md; Skeletons/Code/batch/text_normalize.py; Skeletons/Code/batch/server.py
related: IDEA-0012; 20261129-233914-RUN; 20261129-233915-RUN; 20261129-233915-RUN-02; 20261129-233915-RUN-03
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Implemented skeleton revision 2 for `text_normalize.py`.
- Implemented skeleton revision 13 for `server.py`.

## Outcomes

- Added `detect_lang` and `resolve_lang` to `Code/batch/text_normalize.py`.
- Detection uses one word-level vote per script family. A tie uses the default.
- HTTP and WebSocket paths now detect language from raw text before normalization.
- A supplied `lang` overrides detection.
- All four checks passed. See the linked run reports.

## Follow-up

- The owner can keep the transliteration sandbox outside the base server until the listening gate closes.
