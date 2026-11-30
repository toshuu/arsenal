# Transliteration and accent policy

## Rule

`indic-lite` is normalization. It runs on every request. It converts Indian
place names and person names into native script. The caller cannot turn it off.

Accent is a separate choice. The caller sends `accent` in the request payload.

## Accent values

| `accent` | Use case | Behavior |
| --- | --- | --- |
| `none` | US-English or neutral English | indic-lite only. Names change. Common English words stay in Latin script. |
| `indian-accent` | Indian English | Curated accent spellings on top of indic-lite. More words change. |
| `indian-accent-hybrid` | Indian accent with smoother English | Sound gate and phrase pass on top of indic-lite. English runs stay in Latin script. |

`none` means no accent layer. It does not mean no normalization.

## API

The transliteration demo serves `POST /normalize`.

```json
{
  "text": "Looking for a premium office in Mumbai.",
  "lang": "hi",
  "accent": "none"
}
```

- `accent` is optional. The default is `none`.
- `lang` accepts `en`, `hi`, and `mr`.
- An unknown `accent` returns HTTP 400.
- The response has `output`, `accent`, `lang`, and `indic_lite: true`.
- The response adds `details` when the accent is not `none`.
- `GET /health` lists `accents`, legacy `modes`, `languages`, and `indic_lite_always_on`.

The old `mode` field still works for A/B listening tests. It calls the five old
modes: `original`, `indic-lite`, `indic`, `indian-accent`, and
`indian-accent-hybrid`. Do not use `mode` in production calls. Use `accent`.

## Processing order

1. Base text normalization runs first. It handles numbers, currency, dates, and units.
2. Language detection reads the raw input before base normalization.
3. `indic-lite` converts place names and person names.
4. The selected accent layer runs on the result.
5. The server returns the spoken text. TTS runs after this step.

## Examples

Input: `Looking for a premium office space in Mumbai, Pune and Yavatmal. Your search ends here.`

- `accent=none`: `Looking for a premium office space in मुंबई, पुणे and यवतमाल. Your search ends here.`
- `accent=indian-accent`: `लुकिंग फॉर a प्रीमिअम ऑफिस स्पेस in मुंबई, पुणे एंड यवतमाल. योर सर्च एंड्स हियर.`
- `accent=indian-accent-hybrid`: `Looking for a premium ऑफिस स्पेस in मुंबई, पुणे and यवतमाल. Your सर्च एंड्स हियर.`

## Production API

The production TTS server uses the same policy. `accent` works on `/tts`,
`/tts/stream`, `/tts/batch`, and `/ws/tts`.

```json
{
  "text": "Looking for an office in Mumbai.",
  "lang": "hi",
  "accent": "indian-accent-hybrid"
}
```

- `indic-lite` runs before chunking on every request. It cannot be turned off.
- The default accent is `ARSENAL_ACCENT` or `none`.
- An unknown accent returns HTTP 422. A WebSocket start with an unknown accent
  returns an error event.
- `/metrics` reports `accent` and `indic_lite_always_on`.
- Maps load at boot. Lookup is cached by `(text, lang, accent)`.

The static maps are in `Code/batch/transliteration/data`. The Modal image ships
them and installs `cmudict==1.1.3`.

## Scope note

The demo and the production server now follow the same policy. The legacy
`mode` field remains only in the demo for A/B listening tests. StageSet tracks
the decision in `Ideas/IDEA-0013-accent-selection-policy.md`.

## Related files

- `Ideas/IDEA-0011-transliteration-modes-sandbox.md`
- `Ideas/IDEA-0013-accent-selection-policy.md`
- `/kaggle/working/arsenal_translit_sidecar/runtime/normalize.py`
- `/kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py`
