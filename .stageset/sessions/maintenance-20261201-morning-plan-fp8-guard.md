---
type: MAINTENANCE
time: "2026-12-01T03:14:00+05:30"
summary: Write the plan for the 2026-12-01 morning session. FP8 conversion works; add a zero-size guard around the quantized linears, rerun B=512, compare stage_ms, gate audio, then B=768 worst. No code change made.
paths: situation-nov-30-1024.md; Code/batch/server.py; Code/deploy/hunt_l4.py
related: FACT-0285; FACT-0286; 20261201-030838-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- The morning session starts with Claude's fix #2: a zero-size wrapper guard
  around the quantized linears. The path is a no-op, so it cannot change audio.
- Do not use fix #3 (pad to length 1). It changes conditioning math.
- Skip weight-only FP8. It gains little at 256 rows.
- Drop FP8 if the B=512 gain is under about 10%. Ship B=512.
- FP8 stays probe-only. The serving image does not change.
- No code was changed tonight. This session only writes the plan.

## Outcomes

- `situation-nov-30-1024.md` now has a "MORNING SESSION PLAN — FP8 zero-size
  guard" section, and the START HERE block points to it.
- The plan has: the cause, Claude's ranking, the wrapper code sketch, the module
  type check, the divisible-by-16 filter, the exact B=512 command, the
  `stage_ms` comparison against 56.2 / 55.9 ms, the 10% drop rule, the audio
  gate, the B=768 worst-p95 step, the risks, and a definition of done.
- Serving state unchanged: B=512, 200.01 / 201.88 ms, 0 errors. No Modal app
  running.

## Follow-up for the morning session

1. Implement the guard inside `ARSENAL_FP8=1`.
2. Run `hunt_l4.py 40 512 4 4 2 500 "" 0 1`.
3. Compare `stage_ms` to the FP16 baseline and apply the 10% rule.
4. Audio gate: mel distance plus Hindi/Indic and English listen.
5. If it passes, B=768 with 2 workers and judge worst p95.
6. Record a run report, facts, and sync/validate.
