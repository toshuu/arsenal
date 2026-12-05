---
type: CODING
time: 2026-12-04T03:32:00+05:30
summary: Repeated the R0 breakdown on the shipped P2Stream, closed all-S at S=128/256. P2 step p50 is 39.2/56.6 ms, p95 40.7/63.5. At S=256 prep (offset/pad torch.where loop) is 26.1 ms, emit 14.1 ms, flow 10.8, Mimi host 5.3, D2H 8.6, convert 4.0. P2 step wall already includes emit and admission, so the P2 timer is correct; earlier flow+Mimi-only P2 step numbers were undercounts.
paths: Code/batch/p2_stream.py; Code/deploy/modal_t4_sustained.py; .stageset/facts.md; .stageset/runs/20261204-033200-RUN.md; SUMMARY-FOR-CLAUDE.md
related: FACT-0461; FACT-0462; 20261204-033200-RUN; 20261204-032000-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: P2Stream R0 baseline

## Decision

Correction 1 and 2 are now measured on the shipped stream. R0 on
`BatchedStream` is not the product baseline. Use this run for P2 work.

## What changed

- `p2_stream.py`: `ARSENAL_R0=1` records per-step host stamps (admit, flow,
  Mimi, prep, EOS, emit, step) and CUDA events for flow and Mimi. No effect
  unless the env is set.
- `modal_t4_sustained.py::r0p2`: closed all-S on `P2Stream`, cap=S, one cohort
  admits all rows, sink mirrors the relay D2H+int16.

## Results, median, steady steps 1..31

| S | step p50 | step p95 | wall/step | flow | Mimi host | prep | EOS | emit | Mimi GPU | flow GPU |
|---|---|---|---|---|---|---|---|---|---|---|
| 128 | 39.15 | 40.71 | 48.13 | 13.42 | 6.63 | 9.77 | 0.05 | 9.01 | 16.06 | 13.32 |
| 256 | 56.61 | 63.52 | 72.89 | 10.82 | 5.29 | 26.13 | 0.04 | 14.05 | 31.11 | 10.71 |

D2H/convert: 5.35/2.60 ms at S=128, 8.59/4.01 at S=256. `prep` is fade plus
age plus the per-module offset/pad `torch.where` loop. GPU busy 28.5/38.2%.
Kernels/step 1405/1862. Sync warnings 168/328 per step. VRAM 7614/7915 MB.

## Timer answer

`P2Stream.step()` starts at `t_start` before `_admit_cohort` and returns after
the emit loop. The P2 step wall is correct and includes emit and admission.
Earlier P2 "step" values that used only flow+Mimi were undercounts. Use steady
step p50/p95, not `wall/step`, because `wall/step` includes step 0 admission.

## Why it matters

At S=256 the step is 56.6 ms while flow is 10.8 and Mimi host is 5.3. Host
prep (26.1) and emit (14.1) are most of the rest. The gates are S=256 p50 <=30
and S=128 <=18. Fix (a) removes most of the D2H/convert; the offset/pad
`torch.where` loop is a second >=3 ms target. Do not touch items below 3 ms.

## Limits

- `cap=S` here. Production uses fixed `cap=256`, so the S=128 number is not yet
  the production 256-slot step.
- The sink is the relay shape, not a socket. Queue and admission tails are
  separate work.

## Next

Fix (a) as written in `coding-20261204-r0-p2-corrections.md`, then re-measure.
Then (b) sender thread, (c) sync count, (d) gates. Stop rule stands.

GPU clean, 0 containers. No commit.
