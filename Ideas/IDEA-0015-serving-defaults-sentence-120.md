---
id: IDEA-0015
title: Serving defaults - sentence mode with 120 tokens
status: IMPLEMENTED
priority: P0
created_at: "2026-11-30T01:05:00+05:30"
updated_at: "2026-11-30T01:05:00+05:30"
created_in: .stageset/sessions/coding-serving-defaults.md
updated_in: .stageset/sessions/coding-serving-defaults.md
related_ideas: [IDEA-0010]
related_skeletons: [Skeletons/Code/batch/server.py]
---

# Serving defaults - sentence mode with 120 tokens

## Summary

The serving engine defaults to sentence mode. It uses a 4 s reference when a
voice WAV is supplied, 120 tokens per text chunk, and no teacher forcing.

## Decisions

| Decision | Reason | Date | Event file |
| --- | --- | --- | --- |
| Keep `sentence` as the default stream mode. | It has lower first-frame time than `utterance`. | 2026-11-30 | `.stageset/sessions/coding-serving-defaults.md` |
| Set `sentence` max tokens to 120. | Match the accepted hybrid builds. | 2026-11-30 | `.stageset/sessions/coding-serving-defaults.md` |
| Keep `ARSENAL_VOICE_SECONDS=4.0` for reference WAVs. | The accepted builds use 4 s conditioning. | 2026-11-30 | `.stageset/sessions/coding-serving-defaults.md` |
| Keep teacher forcing off. | No base code enables it. | 2026-11-30 | `.stageset/sessions/coding-serving-defaults.md` |

## Acceptance criteria

- `python Code/probes/check_server_modes.py` returns `{"ok": true}`.
- All other fake-engine gates pass.

## Related files

- `Code/batch/server.py`
- `Code/deploy/modal_app.py`
- `Code/probes/check_server_modes.py`
