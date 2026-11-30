<!--
@stageset version: 2
@stageset kind: PROBE
@stageset target: -
@stageset source_idea: IDEA-0013
@stageset status: DONE
@stageset priority: P1
@stageset spec_revision: 1
@stageset implemented_revision: 1
@stageset planned_in: .stageset/sessions/ideation-accent-selection-policy.md
@stageset last_updated_in: .stageset/sessions/ideation-accent-selection-policy.md
@stageset implemented_in: .stageset/sessions/ideation-accent-selection-policy.md
@stageset blocker_ref: -
@stageset resolution_of: -
-->

# Probe: Accent selection policy

## Goal

Verify that `indic-lite` is always on and that the `accent` field selects only the accent layer.

## Probe instructions

- Run a small, read-only HTTP probe against the transliteration demo.
- Do not change files, services, databases, or external state.
- Do not expose secrets or credentials.
- Record the exact command and output in a `PROBE` run report.

## Commands

```bash
python /kaggle/working/arsenal_translit_sidecar/runtime/check_accent_policy.py
```

## Expected observations

- The health route lists `none`, `indian-accent`, and `indian-accent-hybrid`.
- The health route sets `indic_lite_always_on` to true.
- `accent=none` converts place names and keeps common English words in Latin script.
- `accent=indian-accent` adds curated accent spellings.
- `accent=indian-accent-hybrid` adds accent spellings and keeps English runs.
- An unknown `accent` returns HTTP 400.
- The old `mode` field still works for A/B probes.

## Checks

### CHECK-TRANSIT-ACCENT-01 — Accent selection policy

- Command: `python /kaggle/working/arsenal_translit_sidecar/runtime/check_accent_policy.py`
- Predicted output: `{"ok": true}`
- Pass condition: every observation in this probe is true.
- Fail condition: any observation is false.

## Safety boundary

The probe sends only the fixed sample text. It does not write project files.

## References

- `Ideas/IDEA-0013-accent-selection-policy.md`
- `docs/transliteration-policy.md`
- `/kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py`
