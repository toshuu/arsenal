---
type: CODING
time: "2026-11-29T23:59:00+05:30"
summary: Wire accent selection and compulsory indic-lite into the production server.
paths: Code/batch/server.py; Code/batch/transliteration/normalize.py; Code/batch/transliteration/__init__.py; Code/batch/transliteration/data; Code/probes/check_server_accent.py; Code/requirements.txt; Code/deploy/modal_app.py; Ideas/IDEA-0013-accent-selection-policy.md; Skeletons/Code/batch/server.py; Skeletons/Code/batch/transliteration/normalize.py
related: IDEA-0013; CHECK-SERVER-15; CHECK-TRANSIT-BASE-01; CHECK-TRANSIT-BASE-02
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Implemented skeleton revision 14 for `server.py`.
- Implemented skeleton revision 1 for `transliteration/normalize.py`.

## Outcomes

- `indic-lite` now runs on every production request.
- `accent` works on `/tts`, `/tts/stream`, `/tts/batch`, and `/ws/tts`.
- Maps load at boot. Lookup is cached by text, language, and accent.
- Modal image ships the maps and installs `cmudict`.
- All fake-engine checks passed.

## Follow-up

- Run the HTTP and WebSocket load gates on GPU after deployment.
