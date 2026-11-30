---
id: IDEA-0013
title: Accent selection policy - indic-lite always on
status: IMPLEMENTED
priority: P1
created_at: "2026-11-29T23:56:10+05:30"
updated_at: "2026-11-29T23:59:00+05:30"
created_in: .stageset/sessions/ideation-accent-selection-policy.md
updated_in: .stageset/sessions/ideation-production-accent-integration.md
related_ideas: [IDEA-0011, IDEA-0012]
related_skeletons: [Skeletons/Probes/probe_translit_accent_policy.md, Skeletons/Code/batch/transliteration/normalize.py, Skeletons/Code/batch/server.py]
---

# Accent selection policy - indic-lite always on

## Summary

`indic-lite` is a normalization step. It runs on every request. It converts
Indian place names and person names to native script. The caller selects one
accent layer through the `accent` field. The three values are `none`,
`indian-accent`, and `indian-accent-hybrid`.

## Problem

The old API exposed five flat modes. A caller could turn off name conversion.
That produced wrong place names such as `Pune` spoken with an English accent.
The old API also mixed two ideas in one field: name normalization and accent
selection.

## Goal

Make name normalization compulsory. Let the caller choose only the accent
layer. Give each accent a clear use case.

## Use cases

| Accent value | Use case | Result |
| --- | --- | --- |
| `none` | US-English or neutral English | indic-lite only. Names change. Common English words stay in Latin script. |
| `indian-accent` | Indian English | Curated accent spellings on top of indic-lite. More words change. |
| `indian-accent-hybrid` | Indian accent with smoother English | Sound gate and phrase pass on top of indic-lite. English runs stay in Latin script. |

## Decisions

| Decision | Reason | Date | Event file |
| --- | --- | --- | --- |
| Run `indic-lite` before any accent layer. | Place and person names must be right in every case. | 2026-11-29 | `.stageset/sessions/ideation-accent-selection-policy.md` |
| Use `accent` as the API field. | It separates accent choice from normalization. | 2026-11-29 | `.stageset/sessions/ideation-accent-selection-policy.md` |
| Use `none` for US-English. | It means no accent layer, not no normalization. | 2026-11-29 | `.stageset/sessions/ideation-accent-selection-policy.md` |
| Keep the old `mode` field for A/B probes only. | The owner still needs the five old modes for listening tests. | 2026-11-29 | `.stageset/sessions/ideation-accent-selection-policy.md` |
| Keep the base server unchanged in this session. | The owner listening gate is still open. | 2026-11-29 | `.stageset/sessions/ideation-accent-selection-policy.md` |
| Wire `accent` into the production server on owner request. | High-concurrency production must use the same text path. | 2026-11-29 | `.stageset/sessions/ideation-production-accent-integration.md` |
| Preload maps at boot and cache by `(text, lang, accent)`. | Avoid cold-map cost in the request path. | 2026-11-29 | `.stageset/sessions/ideation-production-accent-integration.md` |

## API contract

`POST /normalize` on the transliteration demo accepts:

```json
{"text": "Looking for a premium office in Mumbai.", "lang": "hi", "accent": "none"}
```

- `accent` is optional. The default is `none`.
- `accent` accepts `none`, `indian-accent`, `indian-accent-hybrid`.
- An unknown `accent` returns 400.
- The response includes `indic_lite: true`.
- The response includes `details` when the accent is not `none`.
- A `mode` field still calls the old five-mode path. It is for A/B probes only.
- `/health` lists `accents`, legacy `modes`, `languages`, and `indic_lite_always_on`.

## Verified behavior

For the text `Looking for a premium office space in Mumbai, Pune and Yavatmal. Your search ends here.` with `lang=hi`:

- `none` gives `Looking for a premium office space in मुंबई, पुणे and यवतमाल. Your search ends here.`
- `indian-accent` gives `लुकिंग फॉर a प्रीमिअम ऑफिस स्पेस in मुंबई, पुणे एंड यवतमाल. योर सर्च एंड्स हियर.`
- `indian-accent-hybrid` gives `Looking for a premium ऑफिस स्पेस in मुंबई, पुणे and यवतमाल. Your सर्च एंड्स हियर.`

## Scope

### Included

- Sidecar runtime function `normalize_for_accent`.
- Demo API `accent` field and updated web page.
- Production runtime at `Code/batch/transliteration/normalize.py`.
- `accent` on all four production API paths.
- Boot prewarm and cached lookup.
- This decision record and the user-facing document.

### Not included

- Accent selection from the text. The caller sets `accent`.
- Hindi versus Marathi language detection from spelling. The caller sets `lang`.

## Open questions

- Run the GPU HTTP and WebSocket load gates on the deployed app. CPU cost is measured. GPU load cost is not.

## Acceptance criteria

- `python /kaggle/working/arsenal_translit_sidecar/runtime/check_accent_policy.py` returns `{"ok": true}`.
- The demo web page shows the three accent values.

## Related files

- `docs/transliteration-policy.md`
- `/kaggle/working/arsenal_translit_sidecar/runtime/normalize.py`
- `/kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py`
- `Ideas/IDEA-0011-transliteration-modes-sandbox.md`
