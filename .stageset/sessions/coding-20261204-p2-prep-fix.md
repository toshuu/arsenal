---
type: CODING
time: 2026-12-04T03:38:00+05:30
summary: Fix order after accepted P2 baseline, biggest first. Applied the prep fix (skip the per-module offset/pad resets when all slots are live; idle slots reset every 16 steps); not yet measured. Next is emit: one GPU int16+fade kernel, double-buffered pinned buffer, one D2H per step, then a sender thread. Stop rule stands.
paths: Code/batch/p2_stream.py; Code/deploy/modal_t4_sustained.py; .stageset/facts.md; .stageset/runs/20261204-033200-RUN.md; SUMMARY-FOR-CLAUDE.md
related: FACT-0461; FACT-0462; FACT-0463; FACT-0464; TASK-FIX-ORDER; 20261204-033200-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: fix order after accepted P2 baseline

## State at this point

P2 baseline measured and accepted (run `.stageset/runs/20261204-033200-RUN.md`):

| S | step p50 | p95 | flow | Mimi host | prep | EOS | emit |
|---|---|---|---|---|---|---|---|
| 128 | 39.15 | 40.71 | 13.42 | 6.63 | 9.77 | 0.05 | 9.01 |
| 256 | 56.61 | 63.52 | 10.82 | 5.29 | 26.13 | 0.04 | 14.05 |

GPU busy 28.5/38.2%, kernels/step 1405/1862, sync warnings 168/328, VRAM
7614/7915 MB. `P2Stream.step()` wall includes emit and admission; use steady
step p50/p95, not `wall/step` (includes step-0 admission).

## Fix order by size (re-measure after each)

1. **prep (26.1 ms at S=256, 9.8 at S=128) — applied, not measured.**
   In `p2_stream.py`, the per-module `torch.where(offset/pad)` reset loop is
   now skipped when every slot is live, and runs at most every
   `ARSENAL_P2_IDLE_RESET_EVERY` steps (default 16) otherwise. `_free()` still
   resets offset=0/pad=tcap on free, admitted slots are reset in `copy_prefix`,
   so periodic reset is enough to keep idle offsets inside `T_cap`. Fade and
   `age` untouched for now.
   - Risk to verify: admitted-vs-idle diff 0 and PCM bit-identical.
   - Gate: prep <=3 ms.
   - If skip is not enough, stack offsets/pads into one tensor and do one
     `torch.where` / index step, then unstack.
2. **emit (14.1 ms at S=256, 9.0 at S=128). Fix (a):**
   - One GPU kernel: int16 convert plus first-frame fade on `[S, samples]`.
   - Double-buffered preallocated pinned buffer.
   - ONE `non_blocking` D2H per step plus one event.
   - Flush the previous step's buffer one step later, like the async countdown.
   - Then **fix (b)**: one handoff per step (pinned view, live-row list, frame
     idx) to a sender thread; sender slices numpy views into per-connection
     queues. Compare 1 sender thread vs inline on 4 vCPU; report host CPU %.
   - Target: emit <=4 ms.
3. **syncs:** count with `set_sync_debug_mode`; target <=3 per step outside
   model internals (was 168/328).
4. **Re-profile.** If GPU busy still <60% and kernels/step >1000, try CUDA
   graphs per bucket (static shapes) behind a flag; report the gain.

Gates unchanged: S=256 wall p50 <=30 ms, p95 <=35; S=128 p50 <=18. PCM
bit-identical; admitted-vs-idle diff 0. Stop rule: only change >=3 ms/step at
S=256 or items that cut step p95. Once the gates pass, stop step micro-optimizing.

## Re-measure

```
python -m modal run Code/deploy/modal_t4_sustained.py::r0p2 --s 128 --frames 32 --reps 3
python -m modal run Code/deploy/modal_t4_sustained.py::r0p2 --s 256 --frames 32 --reps 3
```

## After the gates pass (unchanged order)

Remove the 300 ms pre-submit wait (`CALL_FIRST` uses `ARSENAL_BATCH_WINDOW_MS=150`;
chunk landing after a step waits step + window; expose `ARSENAL_FIRST_CHUNK_WORDS`),
bucketed active steps, prewarm, first frames in the admission batch, voice-state
cache, standby-slot continuation, duty-cycle load test (ncalls 100/200/300 at
45% and N=100/200/256 always-on, P=100/160/300).

Rules: admission inside step wall, one container per test, kill orphans, update
SUMMARY/facts, no commit.

## Note on production cap

This R0 uses `cap=S`. Production `ARSENAL_P2_CAP=256`. Treat the S=128 numbers
as cap=128; re-check with fixed 256 after the gates.

## GPU state

No GPU run in this session yet for the prep fix. 0 containers before it.
