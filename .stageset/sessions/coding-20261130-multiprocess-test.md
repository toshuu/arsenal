---
type: CODING
time: "2026-11-30T21:35:00+05:30"
summary: Test four uvicorn workers on one GPU, record that it regresses high B, and update the 1024 situation document.
paths: Code/deploy/modal_app.py; Code/deploy/modal_app_l4.py; situation-nov-30-1024.md; .stageset/runs/20261130-213042-RUN.md; .stageset/facts.md
related: FACT-0258; 20261130-213042-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep single-process serving as the baseline.
- Treat plain `--workers 4` as rejected for this workload.
- Only pursue multi-process if a shared GPU batch worker is added.

## Outcomes

- Added a `server_workers` probe option to T4 and L4 probes.
- L4 attempt was queued with no capacity; it was stopped.
- T4 with 4 workers and uvloop gave median p95 561.67 ms at B=512 and
  1372.56 ms at B=1024, worse than single-process.
- Situation document updated. All Modal apps stopped.

## Follow-up

- Split client and server CPU quotas before further multi-process tests.
- Build a shared worker design if multi-process is still required.
