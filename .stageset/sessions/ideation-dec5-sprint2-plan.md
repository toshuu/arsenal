---
type: IDEATION
time: 2026-12-05T18:55:28+05:30
summary: dec5-sprint2 plan: capacity sweep 2x112/2x128, conditional 3x100 and TRT/INT8 spike, memory shrink deferred. No distill, no cache, single T4.
paths: Ideas/IDEA-0018-dec5-sprint2-capacity.md
related: IDEA-0018; IDEA-0017; FACT-0511; FACT-0512; FACT-0514
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- This is dec5-sprint2. It follows dec5-sprint1 (IDEA-0017), which is complete.
- Single T4 only. No split GPU. No MPS (not available assumed until proven).
- No distillation (owner decision). No BPO phrase/template cache (owner decision).
- 8 kHz: switchable decimation only (`ARSENAL_EMIT_DIV=3`, already shipped, default off). It does not increase capacity. A true 8 kHz head needs training and is out of scope.
- TRT/INT8: conditional spike only, after the ceiling sweep. Kill criteria: export fails, engine gain < 10%, or parity SNR < 50 dB.
- Memory shrink (Mimi ring buffer, smaller flow tcap): deferred. Build only if the sweep passes step budget at 256+ but VRAM blocks allocation.
- Soak (3x10 min) is optional ship confirmation, not a sprint gate. Owner already skipped it once; readings exist.
- Ceiling sweep first: 2x112 and 2x128 (sharded, exact-fit caps). 3x100 only if 2x128 passes.

## Outcomes

- Plan written in `Ideas/IDEA-0018-dec5-sprint2-capacity.md`. No code change in this event. No GPU run in this event.

## Follow-up

- Execute step 1 (ceiling sweep) when owner says go. One mini gate per size, poll at most 20 s, kill GPU after each run.
- Gates: step p95 < 80 ms, TTFA first p95 <= 250 ms, gaps (b)+(c) reported by type, errors 0.
- Write one run report per gate. Update facts only from run reports.
