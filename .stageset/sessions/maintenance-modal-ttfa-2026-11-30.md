---
type: MAINTENANCE
time: "2026-11-30T01:28:09+05:30"
summary: Deploy current code to Modal T4, test endpoints, run WS TTFA gates, and stop GPU.
paths: Code/deploy/modal_app.py; Reports/modal-ttfa-2026-11-30.md; .stageset/runs/20261130-012809-RUN.md
related: IDEA-0015; 20261130-012809-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Outcomes

- Deployed current code to `arsenal-tts-t4` on one T4.
- All HTTP endpoint tests passed.
- 50 ms WS gate was not met. Worst p95 100 ms at B=8; 120-350 ms at B=16.
- Median p95 100 ms at B=32; 120-350 ms at B=48.
- GPU stopped after tests. Six polls showed zero tasks.

## Follow-up

- Confirm the B>=64 cliff with timeline metrics.
- Repeat with the client on a separate host.
