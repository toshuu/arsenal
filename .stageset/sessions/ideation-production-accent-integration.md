---
type: IDEATION
time: "2026-11-29T23:59:00+05:30"
summary: Approve accent selection and compulsory indic-lite in the production server.
paths: Ideas/IDEA-0013-accent-selection-policy.md; Skeletons/Code/batch/server.py; Skeletons/Code/batch/transliteration/normalize.py; Code/deploy/modal_app.py
related: IDEA-0013
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Run `indic-lite` on every production request before text chunking.
- Add `accent` to `/tts`, `/tts/stream`, `/tts/batch`, and `/ws/tts`.
- Keep `none` as the default accent. It means no accent layer, not no normalization.
- Reject an unknown `accent` with HTTP 422 or a WS error event.
- Preload the maps at boot so cold requests do not pay the load cost.
- Cache transliteration by `(text, lang, accent)`.

## Outcomes

- The owner gate for base integration is closed by explicit owner request.

## Follow-up

- Implement the revised skeletons and save run reports.
