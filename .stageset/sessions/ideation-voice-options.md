---
type: IDEATION
time: "2026-11-30T00:45:00+05:30"
summary: Plan per-request voice reference and conditioned profile selection.
paths: Ideas/IDEA-0014-per-request-voice-options.md; Skeletons/Code/batch/server.py; docs/voice-profiles.md
related: IDEA-0014
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the conditioned profile path for `voice_profile`.
- Add `voice` for registered reference WAVs on the normal path.
- Use `ref:` as the internal id prefix for references.
- The profile wins when both fields are supplied.

## Outcomes

- Skeleton revision 15 for `server.py` is planned.

## Follow-up

- Implement and run the fake-engine gates.
