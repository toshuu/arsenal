---
type: IDEATION
time: PENDING
summary: Wrote solution-to-ask.md for 200 streams at 100% duty with TTFA < 250 ms on T4. Frozen the ask, computed the capacity and TTFA budgets, listed six gaps and fixes in order, and defined the single-T4 and split-2xT4 gates. No GPU run. Modal token is missing in this environment.
paths: solution-to-ask.md; SUMMARY-FOR-CLAUDE.md
related: FACT-0441; FACT-0443; FACT-0452; FACT-0453; FACT-0454; FACT-0461; FACT-0462; FACT-0463; FACT-0465; 20261204-033200-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: solution to the 200-stream ask

## Decisions

- Freeze the ask in one file: `solution-to-ask.md`.
- Throughput fits one T4. 200 streams at 100% duty is 2500 frames/s. Measured
  P2 is 4522 frames/s at S=256.
- TTFA < 250 ms is not reachable until the ~300 ms pre-submit wait is removed.
- Seamless 100% duty is not reachable until admission is bounded and emit/prep
  are cut.
- Primary shape: single T4 with P2 continuous batching, cap 256. Fallback and
  safe product shape: 2x T4 split, 100 streams per GPU.
- Fix order: G1 300 ms wait, G2 emit, G3 prep measure, G4 admission, G5 standby
  continuation, G6 100% duty harness.
- Do not use two workers on one T4 for this gate.

## Outcomes

- `solution-to-ask.md` has the frozen spec, verdict, capacity math, TTFA
  budget, evidence table, gaps, target architecture, experiment plan, gates,
  risks, and evidence pointers.
- No GPU run. The Modal token is missing. `python -m modal` fails with
  "Token missing" in this environment.

## Follow-up

- Restore the Modal token.
- Run E0 (prep re-measure), then E1 (emit), then E2 (300 ms wait). Do not run
  the 200-stream gate until E2 passes.
- Update facts and SUMMARY after each run. No commit.

## Update 2026-12-04 19:12: external review

Read `ChatGPT-Reduce Processing Time-20261204-1912.md`. Its step, Mimi, EOS,
and emit figures match FACT-0461/0465. Added to `solution-to-ask.md`:
- G2b async EOS (about 25.5 ms, very high priority).
- G2c Flow/Mimi pipeline.
- G7 external options: RAVEN graph rewrites, ONNX Runtime CUDA Graphs,
  TensorRT execution provider, Triton fused ConvTranspose, stateful Mimi ONNX,
  persistent voice KV. Skip TurboQuant and Strata.
- G6b step milestones 40-45 and 30-35 ms.
- Experiments E1b, E1c, E1d with audio-quality gates.
No GPU run. Modal token still missing.

## Update 2026-12-04: Inkling review

Read `solution-of-ask-inkling.md`. Took the sound points:
- New G0 correctness gate (verify the applied prep stack change first).
- New G1b voice-prefix cache and cohort serialization at 200 starts.
- Corrected G4: bucketing does not lower a full 256-row step; it helps burst
  and launch overhead only.
- New G8 backpressure and shed policy.
- Client buffer and 2x T4 fault-isolation notes.
- Section 13 records accepted and rejected points.
Rejected a fixed 160-240 ms client buffer against a 250 ms TTFA budget; keep
P=80 ms default. No GPU run. Modal token still missing.

## Update 2026-12-04: owner constraints

Owner clarifications:
- Burst TTFA already meets the 300 ms gate at B=512 (FACT-0386: p95
  285.7/287.5/295.2). Distinguish TTFA (first sound) from continuity after the
  first sound. The unproven part is gapless sustained playback at 200 rows and
  100% duty. Updated Section 2 of `solution-to-ask.md`.
- Only one T4 is allowed. Removed the 2x T4 split plan and the split gate. The
  single T4 must pass or shed load cleanly (G8).
- GPU policy: CPU first. Fail fast. Poll every 20 s. Kill on stall. No waiting
  on a dead GPU. One container per test. Added to Section 8.

## Update 2026-12-04: burst vs gapless

Owner facts: burst TTFA at B about 192 is under 200 ms; at B=512 it is under
300 ms but not under 250 ms. Continuity is the ultimate aim and is not met.

Added Section 3b to `solution-to-ask.md`. Burst TTFA does not imply gapless
continuity. At 512 streams and 100% duty the need is 6400 frames/s. One T4
measures 4522 frames/s at S=256 and the implied 512-row step is over 100 ms
against an 80 ms deadline. So 512 gapless on one T4 is not possible. Keep the
gate at 200 streams, 100% duty. Use 512 only as a TTFA burst regression check.

## Update 2026-12-04: run-ahead review

Verified a third review against the tree and facts. Accepted:
- Run-ahead lead buffer is the big lever. `_p2_step_loop` already free-runs, so
  add a lead cap, continuation prefetch at a lead threshold, `min_lead_ms`, and
  barge-in flush. New Section 3c and G9.
- Prep fix is measured (FACT-0465): prep 0.04-0.06 ms, step p50 32.94/58.35 ms.
  Removed the stale "not measured" line.
- Fix impossible gates: S=256 gate is now 40-45 ms, not 30.
- `common_env` sets QUIET=50/HARD_CAP=300/GRACE=20/BATCH_WINDOW=150. The
  server.py zeros are only fallbacks. Fixed G1 and added E0c audit.
- E3 gate now uses underruns=0, min_lead_ms>0, TTFA p95, frames/s. Step p99 is
  a diagnostic.
- Separate ramp and cold-burst cases.
- Add Mimi profile first, 8 kHz head, script audio cache. L4/A10G out.
Section 14 records the full review. No GPU run. Modal token still missing.
