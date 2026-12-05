---
type: CODING
time: PENDING
summary: Started the plan in solution-to-ask.md. Completed the CPU G0 gate, confirmed the P2 loop free-runs, added an opt-in no-wait first-chunk collector, and found that 100% duty needs no new client code. GPU work remains blocked by a missing Modal token.
paths: solution-to-ask.md; Code/batch/server.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py; .stageset/runs/20261204-194334-RUN.md; .stageset/facts.md
related: FACT-0466; FACT-0467; 20261204-194334-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: start the 200-stream plan

## Decisions

- Use `solution-to-ask.md` as the active plan.
- Do CPU work first. No GPU run until the Modal token is restored.
- G1 is opt-in behind `ARSENAL_WS_FAST_FIRST` so the B=512 burst gate stays
  unchanged.
- Do not use `p2_stream_smoke.py` for PCM parity. It decodes the whole sequence,
  not one frame per Mimi call (FACT-0420).
- Do not block on the row-0 first-step divergence of 2-3 LSB. It does not grow.

## Outcomes

- G0 CPU check done. Report `.stageset/runs/20261204-194334-RUN.md`.
  Admitted-vs-idle diff is 0. Solo-vs-admitted is 1 LSB on rows admitted after
  step 0 and 2-3 LSB on row 0 at the first step. Resetting idle slots every step
  does not change it.
- G1 code added: `BatchWorker._collect_first_nowait` drains the `CALL_FIRST`
  queue with no quiet window, hard cap, or batch window. Default off. A CPU unit
  check passes. Harness exposes `fast_first` on `sustained()` and `decomp()`.
- G6 needs no code. Use `--pacing always --always-think-s 0` for 100% duty.
- E0c loop audit done: `_p2_step_loop` calls `p2.step()` with no sleep, so the
  engine free-runs.
- Changed files compile. `batch.server` imports after `indic_numtowords` and
  `cmudict` were installed locally.
- Facts 0466 and 0467 recorded. `solution-to-ask.md` status lines updated.

## Follow-up

- Restore the Modal token.
- Log effective env and first-chunk wait in the container.
- Run E0b, then G2b/G2/G1b, then G9 run-ahead.
- Then E3 on one T4 with 100% duty and the new gates.
- No commit.

## Update 2026-12-04 19:48: first GPU check

Modal token set in local config only. One short T4 container for `decomp` with
`--fast-first 1`, N=1/2, 8 s, one frontend, one worker. Poll every 12-18 s.
Stopped app and container at once; both lists are empty.

- ENV_AUDIT confirmed 50/300/20, window 150, WS_FAST_FIRST=1.
- Old path N=1: `adm_first` 0.15 ms, client TTFA p50/p95 35.3/35.3 ms, 0 errors,
  0 underruns. G1 PASS at N=1.
- N=2: p95 258 ms from one first-call outlier. Need 3 reps and a P2 cell.
- `d_formation` remains about 150 ms on continuation, not the first chunk.
- The load client already reports `min_lead_ms` (14-15 ms). No new G9 metric
  code needed.
- Run `.stageset/runs/20261204-194850-RUN.md`; facts 0468/0469.
- `solution-to-ask.md` G1/G9/next-actions updated.

## Update 2026-12-04 19:54: G1 repeat and G2 code

G1 repeat, 3 reps, both paths, one T4 (app stopped, GPU clean):
- Old path N=1 stable: TTFA 34-37 ms, first-chunk admission 0.13-0.15 ms.
- Old path N=2 has a 229-272 ms first-chunk wait in 2 of 3 reps. Cause open.
- P2 N=1 TTFA 113-116 ms but 22-24 underruns and min_lead about -235 ms.
  P2 N=2 TTFA p95 927 ms and min_lead about -1000 ms. Continuity is the
  blocker.

G2 code applied: EOS read moved before Mimi; one batch `.cpu()` per step and
CPU views to callbacks. R0 harness has a `d2h` key. CPU parity unchanged
(FACT-0471). Run `.stageset/runs/20261204-195433-RUN.md`; facts 0470/0471.
Next: measure r0p2 on GPU, then G1b voice cache and G9 run-ahead.

## Update 2026-12-04 19:58: G2 measured

One T4 container, r0p2 S=256, 2 reps, 32 frames. Step p50 48.2-48.3 ms (was
58.4), p95 49.2-49.4. EOS read 0.04 ms (was 25.5), emit 4.2 ms (was 14.1),
D2H 26.8 ms is now the largest host term. Flow GPU 11.3, Mimi GPU 31.9.
CPU parity unchanged. App completed, 0 containers. Run
`.stageset/runs/20261204-195809-RUN.md`; fact 0472. S=128 not measured.
Next: G1b voice cache, then G9 run-ahead.

## Update 2026-12-04 20:0x: G1b voice cache

Added `ARSENAL_P2_VOICE_CACHE` (default 0). The voice-only flow state is cached
once and expanded to each cohort; text-only conditioning is appended at offset
`vlen`. Harness exposes `voice_cache`. CPU `--stream-parity` with the flag on
is identical to baseline. GPU measurement pending. Fact 0473. GPU clean.

## Update 2026-12-04 20:11: G9 prefetch probe and voice-cache fix

- Voice cache had a real bug: the cached KV sequence length `vlen` was expanded
  to `vlen+nmax`. Fixed by copying into `dst[:, :, :vlen]`. CPU churn and parity
  pass with `ARSENAL_P2_VOICE_CACHE=1`.
- `ARSENAL_REMOTE_PREFETCH=1` does not fix P2 continuity. After the fix, one T4,
  N=1: P2 underruns 20 and min_lead -214 ms; old path 0 underruns and lead 9 ms.
  G9 needs real next-chunk submission before the slot hits `max_frames`.
- Two short GPU containers used and stopped; GPU clean. Run
  `.stageset/runs/20261204-201114-RUN.md`; facts 0474/0475.
