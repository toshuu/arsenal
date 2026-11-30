---
id: IDEA-0014
title: Per-request voice reference and profile selection
status: IMPLEMENTED
priority: P1
created_at: "2026-11-30T00:45:00+05:30"
updated_at: "2026-11-30T00:45:00+05:30"
created_in: .stageset/sessions/ideation-voice-options.md
updated_in: .stageset/sessions/ideation-voice-options.md
related_ideas: [IDEA-0013]
related_skeletons: [Skeletons/Code/batch/server.py]
---

# Per-request voice reference and profile selection

## Summary

A request can select a conditioned voice profile with `voice_profile`, or a
registered reference WAV with `voice`. Both options work on HTTP and WebSocket.

## Problem

The server exposed `voice_profile` only. A normal-path reference voice was fixed
at boot. High-concurrency callers could not choose a reference voice per request.

## Decisions

| Decision | Reason | Date | Event file |
| --- | --- | --- | --- |
| Add `voice` to `/tts`, `/tts/stream`, `/tts/batch`, and `/ws/tts`. | Let callers select a normal-path reference. | 2026-11-30 | `.stageset/sessions/ideation-voice-options.md` |
| Use `ARSENAL_VOICE_REFS` to map ids to WAV files. | Avoid client-supplied file paths. | 2026-11-30 | `.stageset/sessions/ideation-voice-options.md` |
| Let `voice_profile` win when both fields are set. | Keep one clear rule. | 2026-11-30 | `.stageset/sessions/ideation-voice-options.md` |
| Mark reference ids with `ref:` in the scheduler. | Keep conditioned and normal paths separate. | 2026-11-30 | `.stageset/sessions/ideation-voice-options.md` |

## Requirements

- A profile id uses the conditioned fast path.
- A reference id uses the normal voice path with its own WAV.
- An unknown id returns 400.
- `/metrics` lists `voice_profiles` and `voice_refs`.
- Mixed reference ids use the existing mixed-voice normal path.

## Acceptance criteria

- `python Code/probes/check_voice_options.py` returns `{"ok": true}`.
- All existing fake-engine checks still pass.

## Related files

- `docs/voice-profiles.md`
- `Code/batch/server.py`
- `Code/probes/check_voice_options.py`
