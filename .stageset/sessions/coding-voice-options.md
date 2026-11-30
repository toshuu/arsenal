---
type: CODING
time: "2026-11-30T00:45:00+05:30"
summary: Add per-request voice reference and profile selection to the serving layer.
paths: Code/batch/server.py; Code/probes/check_voice_options.py; docs/voice-profiles.md; Code/batch/VOICE_PROFILES.md; Ideas/IDEA-0014-per-request-voice-options.md; Skeletons/Code/batch/server.py
related: IDEA-0014; CHECK-SERVER-16
commit: -
remote: -
branch: -
---

# Session notes

## Outcomes

- `voice_profile` uses the conditioned path.
- `voice` uses a registered reference WAV on the normal path.
- Both fields work on HTTP and WebSocket. Unknown ids return 400.
- The probe passed. All existing gates passed.

## Follow-up

- Run GPU load gates on the deployed app.
