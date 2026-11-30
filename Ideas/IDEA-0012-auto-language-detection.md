---
id: IDEA-0012
title: Majority language detection with manual API override
status: IMPLEMENTED
priority: P0
created_at: "2026-11-29T23:41:09+05:30"
updated_at: "2026-11-29T23:41:09+05:30"
created_in: .stageset/sessions/ideation-auto-language-detection.md
updated_in: .stageset/sessions/ideation-auto-language-detection.md
related_ideas: [IDEA-0009, IDEA-0011]
related_skeletons: [Skeletons/Code/batch/text_normalize.py, Skeletons/Code/batch/server.py]
---

# Majority language detection with manual API override

## Summary

Detect the request language from the raw input text before normalization.
The normalizer uses the detected language. A caller can set `lang` in the
request payload to override the detected value.

## Problem

The base server uses `ARSENAL_TEXT_LANG` for every request. The default is
`en`. Mixed Hindi and English text with Devanagari and Latin words therefore
uses English number words. The caller must set `lang` by hand.

## Goal

Let the normalizer observe the raw input and choose the majority language.
Keep a manual override in the API payload.

## Scope

### Included

- `detect_lang(text, default)` in `Code/batch/text_normalize.py`.
- `resolve_lang(text, lang, default)` in the same file.
- Detection on raw text before any normalization rule runs.
- `lang` override on `/tts`, `/tts/stream`, `/tts/batch`, and `/ws/tts`.
- Unit tests and a fake-engine probe.

### Not included

- Transliteration modes in the base server.
- Hindi versus Marathi detection from word choice. The two languages share a script.
- A new API field. The existing `lang` field is the override.

## Requirements

- `detect_lang` counts script families word by word. One word gets one vote.
- A word votes for the script that holds most of its letters.
- Devanagari votes for `default` when `default` is `hi` or `mr`. Otherwise it votes for `hi`.
- Latin votes for `en`. Tamil, Telugu, Kannada, and Malayalam vote for their own codes.
- Digits and punctuation cast no vote.
- A tie or no vote returns `default`.
- `resolve_lang` returns `lang` when `lang` is set. It calls `detect_lang` when `lang` is `None`.
- An unsupported explicit `lang` returns `en`.
- The HTTP layer passes raw text to `resolve_lang` before normalization.
- A WS `start` message may set `lang`. That value overrides detection.

## Decisions

| Decision | Reason | Date | Event file |
| --- | --- | --- | --- |
| Use a word-level majority vote. | It matches the idea of a majority language and ignores long-word bias. | 2026-11-29 | `.stageset/sessions/ideation-auto-language-detection.md` |
| Keep `lang` as the manual override. | The field already exists on all request types. No new payload field is needed. | 2026-11-29 | `.stageset/sessions/ideation-auto-language-detection.md` |
| Detect before normalization. | Normalized number words must not affect the vote. | 2026-11-29 | `.stageset/sessions/ideation-auto-language-detection.md` |
| Use default for ties and no signal. | It keeps current behavior for short or neutral text. | 2026-11-29 | `.stageset/sessions/ideation-auto-language-detection.md` |

## Facts

- The suite had 322 passed tests before this change. See the run report linked from the implementation session.

## Assumptions

- ASSUMPTION: A-12-01 — A Devanagari script cannot separate Hindi from Marathi by spelling alone. [UNVERIFIED, design limit]

## Open questions

- None.

## Risks and edge cases

- Short text with one word per script ties and uses the default.
- A bare number casts no vote and uses the default.
- A code-mixed word votes for its dominant script.
- Hindi and Marathi need the explicit `lang=mr` override when the default is `en`.

## Acceptance criteria

- `python -m pytest Code/tests/test_text_normalize.py -q` passes.
- `python Code/probes/check_lang_detect.py` returns `{"ok": true}`.
- `python Code/probes/check_server.py` returns `{"ok": true}`.
- `python Code/probes/check_call_ws.py` returns `{"ok": true}`.

## Related files

- `Code/batch/text_normalize.py`
- `Code/batch/server.py`
- `Code/tests/test_text_normalize.py`
- `Code/probes/check_lang_detect.py`
