---
type: CODING
time: 2026-12-06T00:49:34+05:30
summary: EOS-overlap A/B on the 2x100 ship config. Step p50 fell 11.5%, but admission starvation doubled TTFA and throughput did not change. Flop. Reverted.
paths: Code/batch/p2_stream.py; Code/deploy/modal_t4_sustained.py; deepseek-sprint2dec5-plan.md
related: IDEA-0018; FACT-0514; FACT-0517; 20261206-004934-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Reject the main-thread EOS overlap. Restore `Code/batch/p2_stream.py` and
  `Code/deploy/modal_t4_sustained.py` from
  `.stageset/backups/20261205-item1/`.
- Do not retry the same shape. A retry must use a separate stream or an
  off-step harvest that does not block admission.
- Next item-1 sub-lever: admission install churn, emit Python loops, `set_end`
  loop, and fade/increment overhead. CPU audit first; GPU only with permission.

## Outcomes

- Baseline arm 0 matched FACT-0514: step p50/p95 47.02/57.61 ms, TTFA first
  p50/p95 165.55/210.77 ms, hold frames/s 2753.8.
- Arm 1: step p50/p95 41.62/53.23 ms, but TTFA first p50/p95 327.52/430.10 ms,
  adm_cont p50 52.83 ms (was 0.177), hold frames/s 2754.3, underruns 69 (was
  51). Flop on TTFA and throughput.
- r0p2 A/B at cap 200 OOM'd before measurement (cohort 200 + stream leak).
- The batched-prefix `apply_rope` fallback errors occurred in both arms and did
  not fail the run (`errors: 0`); they are pre-existing.
- Reverted code; `py_compile` passes; no `EOS_OVERLAP`/`eos_overlap` refs in
  `Code/`. No Modal containers remain.

## Follow-up

- Ask the owner which next lever to take: admission/emit/set_end audit or a
  separate-stream EOS harvest. No GPU without permission.
