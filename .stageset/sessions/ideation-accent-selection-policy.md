---
type: IDEATION
time: "2026-11-29T23:56:10+05:30"
summary: Define and implement the accent selection policy with indic-lite always on.
paths: Ideas/IDEA-0013-accent-selection-policy.md; Ideas/IDEA-0011-transliteration-modes-sandbox.md; docs/transliteration-policy.md; Skeletons/Probes/probe_translit_accent_policy.md
related: IDEA-0013; IDEA-0011
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- `indic-lite` runs on every request. It is normalization, not an accent.
- The `accent` field accepts `none`, `indian-accent`, and `indian-accent-hybrid`.
- `none` means no accent layer. It does not mean no normalization.
- The old `mode` field stays for A/B probes only.
- The base server stays unchanged until the owner listening gate closes.

## Outcomes

- Added `normalize_for_accent` to the sidecar runtime.
- Updated the demo API, health output, and web page.
- Added a probe skeleton and a user-facing policy document.

## Follow-up

- Run the accent policy probe. Save the run report.
- Wire the `accent` field into the base server only after owner approval.
