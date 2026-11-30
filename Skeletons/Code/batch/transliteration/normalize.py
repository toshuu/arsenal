<!--
@stageset version: 2
@stageset kind: IMPLEMENTATION
@stageset target: Code/batch/transliteration/normalize.py
@stageset source_idea: IDEA-0013
@stageset status: DONE
@stageset priority: P1
@stageset spec_revision: 1
@stageset implemented_revision: 1
@stageset planned_in: .stageset/sessions/ideation-production-accent-integration.md
@stageset last_updated_in: .stageset/sessions/ideation-production-accent-integration.md
@stageset implemented_in: .stageset/sessions/ideation-production-accent-integration.md
@stageset blocker_ref: -
@stageset resolution_of: -
-->

# transliteration/normalize.py

## Purpose

Apply `indic-lite` on every request and then one optional accent layer.

## Contract

- `ACCENTS` is `none`, `indian-accent`, `indian-accent-hybrid`.
- `prewarm()` loads all maps before readiness.
- `transliterate_spoken(text, lang, accent)` takes already normalized text.
- The function is cached by `(text, lang, accent)`.
- `indic-lite` converts place and person names to native script.
- `none` keeps common English words in Latin script.
- An unknown `accent` raises `ValueError`.

## Structure

- `_load_gz`, `_english`, `_maps`, `_accent`, `_hybrid` load static maps.
- `_lookup` applies the `indic-lite` name and map layers.
- `_accent_lookup` applies the curated accent map.
- `_hybrid_lookup` applies the sound gate and phrase pass.
- `normalize_for_accent` runs `indic-lite` first, then the chosen accent.
- `transliterate_spoken` skips base normalization. The server already ran it.

## Checks

### CHECK-TRANSIT-BASE-01 — Production accent path

- Command: `python Code/probes/check_server_accent.py`
- Predicted output: `{"ok": true}`
- Pass condition: indic-lite is always on and each accent changes the expected words on all four API paths.
- Fail condition: any other result.

### CHECK-TRANSIT-BASE-02 — Boot cost and request cost

- Command: paired microbenchmark of `prewarm()` and `normalize()` plus `transliterate_spoken()` on 2000 unique texts.
- Predicted output: added cost below 0.2 ms per text and boot cost below 3 s.
- Pass condition: both values stay below the predicted limits.
- Fail condition: either value exceeds the limit.

## References

- `Ideas/IDEA-0013-accent-selection-policy.md`
- `docs/transliteration-policy.md`
