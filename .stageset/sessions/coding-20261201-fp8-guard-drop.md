---
type: CODING
time: "2026-12-01T21:03:31+05:30"
summary: Add the FP8 zero-size guard to server.py, measure B=512 on one L4, and drop FP8 because it is about 30% slower than FP16.
paths: Code/batch/server.py; .stageset/runs/20261201-210331-RUN.md; .stageset/facts.md; situation-nov-30-1024.md
related: FACT-0285; FACT-0286; FACT-0287; FACT-0288; 20261201-030838-RUN; 20261201-210331-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Add `_ZeroSafeLinear`. It returns an empty output when the input has zero elements. Otherwise it calls the inner linear.
- Wrap every linear-like module. Container torchao 0.18.0 uses `Float8Tensor`, so a name-only match fails.
- Delegate `bias` and other attributes to the inner module.
- Keep `input_linear` and `out_eos` in FP16. This holds the existing FP16 dtype path.
- Drop FP8. The B=512 gain is negative. Ship B=512 at FP16.

## Outcomes

- The guard removes the `amax` crash. The worker printed `FLOW_LM_FP8 ok torchao=0.18.0 wrapped=52`.
- FP8 B=512: median p95 264.20 ms, worst p95 274.68 ms, 0 errors.
- FP16 B=512: 195.75 / 197.23 ms (FACT-0273) and 200.01 / 201.88 ms (FACT-0286).
- FP8 is about 30% slower. Cond and first are each about 1.7-1.8x slower.
- The soft hunter used 3 parallel attempts. All apps were stopped after the run.

## Follow-up

- Keep the product at B=512 on one L4 with 4 front-ends and 2 workers.
- Do not tune FP8 further. If more throughput is needed, scale containers at B=512.
- No commit and no push were made in this session.
