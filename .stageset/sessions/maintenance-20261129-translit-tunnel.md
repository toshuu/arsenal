---
type: MAINTENANCE
time: "2026-11-29T23:41:09+05:30"
summary: Restart the transliteration web experiment on a Cloudflare quick tunnel.
paths: -
related: 20261129-233916-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the demo server outside the base repository.

## Outcomes

- The demo listens on `127.0.0.1:8092`.
- The public URL is `https://puzzles-theoretical-believe-singing.trycloudflare.com`.
- `/health` returns all five modes and three languages.

## Follow-up

- The URL stays live only while both detached processes run.
