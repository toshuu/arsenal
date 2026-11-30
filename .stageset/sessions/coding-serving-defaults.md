---
type: CODING
time: "2026-11-30T01:05:00+05:30"
summary: Set serving defaults to sentence mode, 120 tokens, 4 s reference, no teacher forcing.
paths: Code/batch/server.py; Code/deploy/modal_app.py; Code/probes/check_server_modes.py; Ideas/IDEA-0015-serving-defaults-sentence-120.md; Skeletons/Code/batch/server.py
related: IDEA-0015; CHECK-SERVER-17
commit: -
remote: -
branch: -
---

# Session notes

## Outcomes

- `sentence` stays the default stream mode.
- `sentence` max tokens is 120.
- Reference voices use 4.0 s by default.
- No teacher-forcing path exists in base code. It stays off.
- All fake-engine gates passed.

## Follow-up

- Deploy to Modal and test the deployed app.
