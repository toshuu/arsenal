---
type: MAINTENANCE
time: "2026-11-30T01:50:11+05:30"
summary: Probe one 200 ms sentence-tier case with 24 frames and conditioned profile v1 on Modal.
paths: Code/deploy/modal_app.py; Reports/modal-sentence24-2026-11-30.md; .stageset/runs/20261130-015011-RUN.md
related: 20261130-015011-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Outcomes

- B=128, profile v1, sentence tier, 24 frames, pre-established WS.
- First run failed the 200 ms gate: worst p95 746.19 ms, wait p95 567.86 ms.
- A/B with StageSet formation passed: 169.77 ms with the same pinning, 198.78 ms with local pinning. Batch p50 was 128 in both.
- Cause is batch formation. The original quiet 3 ms, hard cap 40 ms, and grace 10 ms cut the burst early.
- GPU stopped. Five polls showed zero tasks.

## Follow-up

- Decide whether `common_env` should use the StageSet formation values for production.
