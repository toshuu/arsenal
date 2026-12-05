---
type: CODING
time: 2026-12-06T01:05:30+05:30
summary: Admission install vectorization passed CPU parity but the GPU A/B was inconclusive; owner stopped the confirmation to save GPU. Reverted.
paths: Code/batch/p2_stream.py; Code/deploy/modal_t4_sustained.py; deepseek-sprint2dec5-plan.md
related: IDEA-0018; FACT-0517; FACT-0518; 20261206-005540-RUN; 20261206-010530-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Revert the vectorized admission install. No clear GPU win; the admit bucket
  is only ~2 ms.
- Stop GPU use. Do not run more GPU without a new owner permission.
- Next item-1 step is a CPU-only audit of emit/`set_end`/fade loops.

## Outcomes

- CPU parity passed (`.stageset/runs/20261206-005540-RUN.md`).
- GPU A/B: arm 0a throttled outlier; clean arm 0b step 46.36/55.87 ms, TTFA
  168.97/213.88 ms, hold underruns 5, admit 2.142 ms; arm 1 step
  47.49/76.80 ms, TTFA 160.30/217.27 ms, hold underruns 49, admit 1.675 ms.
  The admit gain was 0.47 ms; step p95/underruns were worse at a higher live
  count. Inconclusive.
- Owner aborted the confirmation to save GPU. Stopped the active container;
  no containers remain.
- Restored `p2_stream.py` and `modal_t4_sustained.py` from
  `.stageset/backups/20261205-adm-install/`; deleted the probe; `py_compile`
  passes; no `adm_install_vec` refs remain.

## Follow-up

- CPU-only emit/`set_end`/fade audit if the owner asks. No GPU.
