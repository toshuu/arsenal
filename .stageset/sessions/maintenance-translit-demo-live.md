---
type: MAINTENANCE
time: 2026-11-26T21:40:54+05:30
summary: Open the text-only transliteration demo for owner testing.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py
related: IDEA-0011; 20261126-204618-RUN; 20261126-214054-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use the existing sandbox demo server. Do not change base Arsenal code.
- Keep the demo text only. No audio and no GPU.

## Outcomes

- Installed `indic-numtowords` 1.1.0 in the fresh session.
- Server runs on port 8092. Health and normalize checks pass.
- Temporary public URL: https://watched-mls-drawing-instead.trycloudflare.com

## Follow-up

- Owner tests the three modes in the browser.
- If accepted, write a StageSet skeleton for main API integration.
