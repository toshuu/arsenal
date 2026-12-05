---
type: IDEATION
time: 2026-12-05T12:07:28+05:30
summary: dec5-sprint1. Improve only the Mimi decoder. Profile it, then test four inference levers in order.
paths: Ideas/IDEA-0017-dec5-sprint1-mimi-decoder.md
related: IDEA-0017; 20261204-stepcut-attempts-RUN; FACT-0484; FACT-0485; FACT-0486
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- The sprint name is `dec5-sprint1`.
- Scope is the Mimi decoder only. Do not change the language model, the tokenizer, the voice path, or the client.
- Quality gate is strict parity with the production FP16 path. Do not accept a measured SNR or LSD loss.
- Run all four levers. Stop one lever only after its gate result is recorded.
- One T4 is the default. A split T4 is allowed by the owner but is not needed for this sprint.
- GPU credit rule: one detached container per test. Poll at most 20 s. Use a hard watchdog. Fail fast. Kill the container at the end and verify that no container remains.

## Outcomes

- The plan is written in `Ideas/IDEA-0017-dec5-sprint1-mimi-decoder.md`.
- No code or GPU run is part of this event.

## Follow-up

- Set the Modal token.
- Run P0, then P1-A, P1-B, P1-C, P1-D, then P3.
- Write one run report per check. Add facts only after a run proves them.
