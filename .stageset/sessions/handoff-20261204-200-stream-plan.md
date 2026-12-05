---
type: MAINTENANCE
time: PENDING
summary: Handoff for the 200-stream/one-T4 work. Full chronology from 4 Dec 2026: accepted decisions, code changes, GPU measurements, failed probes, open blockers, and the next commands. GPU clean.
paths: solution-to-ask.md; Code/batch/server.py; Code/batch/p2_stream.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_common.py; .stageset/facts.md
related: FACT-0466; FACT-0467; FACT-0468; FACT-0469; FACT-0470; FACT-0471; FACT-0472; FACT-0473; FACT-0474; FACT-0475; 20261204-194334-RUN; 20261204-194850-RUN; 20261204-195433-RUN; 20261204-195809-RUN; 20261204-201114-RUN
commit: -
remote: -
branch: -
---

# Handoff: 200 streams, 100% duty, one T4 (4 Dec 2026)

## Frozen ask

200 active streams, 100% duty, TTFA < 250 ms to first sound, no audio gap,
pre-established WS (no handshake or RTT), sentence tier default, `first_frames=24`,
conditioned voice profile, FP16, no teacher forcing, max tokens 120, **one T4
only** (split rejected by the owner). Source: `solution-to-ask.md`.

## Decisions

- Use `solution-to-ask.md` as the active plan. Do not start a new plan file.
- CPU first. GPU only for what CPU cannot answer.
- One container per GPU test. Detached process. Poll every 12-20 s. Watchdog.
  Kill app and container at the end. Fail fast. Never wait on a dead GPU.
- No commit.
- Burst TTFA near B=192 is under 200 ms; B=512 is under 300 ms but not 250 ms.
  Burst TTFA does not prove gapless continuity.
- 512 streams at 100% duty needs 6400 frames/s; one T4 measures 4522 at S=256.
  So 512 gapless on one T4 is impossible. Gate stays at 200.
- One T4 only. No split fallback. Overload must shed (G8), not scale out.

## Chronology

### Baseline (earlier sessions)
- P2 closed S=128 step p50 39.15 ms; S=256 56.61 / 63.52 ms (FACT-0461).
- R0 found per-row D2H + CPU int16 as the main host cost (FACT-0456/0457).
- Prep stacked-op rewrite measured: prep 0.04-0.06 ms, step 32.94 / 58.35 ms,
  EOS barrier 25.5 ms exposed (FACT-0465).
- Sustained P2 at N=16 had continuation admission p95 2694 ms (FACT-0452).
- Burst gate B=512 p95 285-295 ms (FACT-0386).

### Initial state of this work
- Modal token was missing. Installed locally with `modal token set`. Never add
  the token to the repo.
- CPU G0 check (run 20261204-194334): admitted-vs-idle diff 0. Solo-vs-admitted
  1 LSB on rows admitted after step 0; row-0 first step 2-3 LSB, no growth.
  `ARSENAL_P2_IDLE_RESET_EVERY=1` changes nothing. The smoke `batched-vs-solo`
  313-329 LSB is a probe artifact (whole-sequence decode). Amended gate:
  admitted-vs-idle 0, solo-vs-admitted <=1 LSB, row-0 first step <=3 LSB.

### G1: first-chunk wait
- Added `BatchWorker._collect_first_nowait`, opt-in `ARSENAL_WS_FAST_FIRST`
  (default 0), so the B=512 burst gate is unchanged. Harness flag `fast_first`.
- Env audit in container (run 20261204-194850, facts 0468/0469): effective
  `BATCH_WINDOW_MS=150`, `QUIET=50`, `HARD_CAP=300`, `GRACE=20`,
  `WS_FAST_FIRST=1`, `MAX_TOKENS=120`, `sentence`. The old `0` fallbacks in
  `server.py` are not the deployed values.
- 3-rep repeat (run 20261204-195433, fact 0470):
  - Old path N=1: TTFA 34.2-36.5 ms, first-chunk admission 0.13-0.15 ms.
    Stable and PASS.
  - Old path N=2: 2 of 3 reps have first-chunk admission 229-272 ms. Cause open.
  - P2 N=1: TTFA 113.6-115.8 ms but 22-24 underruns and `min_lead_ms` about
    -235 ms. P2 N=2: TTFA p95 927-929 ms and lead about -1000 ms.

### G2: EOS and emit
- Moved EOS `.tolist()` to immediately after the flow step. One batch `.cpu()`
  per step; callbacks get CPU views, so the relay `.cpu()` is a no-op.
  R0 harness gained a `d2h` key.
- CPU parity unchanged (fact 0471).
- GPU r0p2 S=256, 2 reps (run 20261204-195809, fact 0472): step p50 48.2-48.3
  ms (was 58.4), EOS read 0.04 ms (was 25.5), emit 4.2 ms (was 14.1), D2H
  26.8 ms (now largest host term), flow GPU 11.3, Mimi GPU 31.9. S=128 not
  measured.

### G1b: voice-prefix cache
- Added `ARSENAL_P2_VOICE_CACHE` (default 0). A voice-only flow state is cached
  once and expanded to a cohort; text-only conditioning is appended at offset
  `vlen`. Harness flag `voice_cache`.
- First version had a bug: it expanded the cached KV cache from `vlen` to
  `vlen+nmax`, causing P2 timeouts. CPU traceback showed shape
  `[2,1,82,16,64]` expanded to `[2,6,276,16,64]`.
- Fixed: copy into `dst[:, :, :vlen]` and expand only over batch. CPU churn and
  stream parity pass with the flag on (fact 0474). GPU gain not measured yet.

### G9: run-ahead / prefetch
- Existing `ARSENAL_REMOTE_PREFETCH=1` was tested with the voice cache.
- With the bug present: P2 warmup 8 errors, then `P2 request timed out`.
- After the fix (run 20261204-201114, fact 0475), N=1: old path TTFA 34.6 ms,
  0 underruns, lead +9.2 ms; P2 TTFA 129.2 ms, 20 underruns, lead -214.4 ms.
- Prefetch is NOT a G9 solution. Serving P2 `gen_p50` is **75 ms** against an
  80 ms frame budget. The r0p2 probe step is 48 ms, so about 27 ms is lost in
  the serving relay/sender path. The old path keeps positive lead.

### Latest code (not yet GPU-measured)
- `ARSENAL_P2_SENDER_THREAD` (default 0) added to `modal_common.py`.
  In `BatchWorker._execute_group`, a single daemon sender thread drains a
  `queue.Queue`; `relay` only stamps `first_emit` and puts `(row, frame, elapsed)`.
  The queue is closed and joined after synthesis, and on exception.
- Harness flag `sender_thread` added to `sustained()` and `decomp()`.
- Goal: move per-row `on_chunk` conversion and WS send work off the step thread.
- CPU import and compile pass. GPU measurement pending.

## Open blockers

1. P2 continuity: underruns and negative `min_lead_ms`. Must be fixed before
   E3. Root signal: serving `gen_p50` 75 ms vs 80 ms budget.
2. Old path N=2 first-chunk wait 229-272 ms in 2 of 3 reps. Cause open.
3. G1b voice cache GPU gain not measured.
4. S=128 step gate not re-measured after G2.
5. G8 backpressure/shed policy not implemented.
6. G9 real next-chunk submission before slot reaches `max_frames` not
   implemented. Existing prefetch does not work.

## Next commands

```
python -m modal run Code/deploy/modal_t4_sustained.py::decomp --ns 1 \
  --prebuffers 80 --duration-s 8 --frontends 1 --workers 1 --max-frames 24 \
  --voice v1 --reps 1 --fast-first 1 --sender-thread 1
```

Check P2 underruns, `min_lead_ms`, and `gen_p50`. If `gen_p50` drops under
80 ms and lead becomes positive, repeat at N=2/16, then N=200 with
`--pacing always --always-think-s 0` (100% duty, no code needed).

If the sender thread does not help, stop GPU work and profile the serving
P2 relay on CPU; do not spend more credits on blind config probes.

## GPU state at handoff

0 containers, 0 ephemeral apps. No commit. Token is local only in
`~/.modal.toml`; never put it in the repo.

## Update 2026-12-04 20:26: sender thread measured

`ARSENAL_P2_SENDER_THREAD=1` added and measured on one T4, N=1, 8 s.
Old path: TTFA 36.1 ms, 0 underruns, lead +13.5 ms.
P2: TTFA 76.4 ms, 9 underruns, lead -173.5 ms. Baseline P2 was 22-24 underruns
and lead about -235 ms. Improvement, not gapless. App stopped, GPU clean.
Run `.stageset/runs/20261204-202611-RUN.md`; fact 0476.
Next: real next-chunk submission before the slot reaches `max_frames`.

## Update 2026-12-04 20:33: combo probe fails; stop GPU probes

Combo (fast_first + voice_cache + remote_prefetch + sender_thread) at N=1:
TTFA 117.6 ms, 25 underruns, lead -233.8 ms, gen_p50 73.9 ms. NOT fixed.
Stop spending credits on config probes; next implementation task is real
run-ahead: submit all chunks of a turn to one P2Stream job so rows live
concurrently (or add standby continuation to append text to a live slot).
Run `.stageset/runs/20261204-203306-RUN.md`; fact 0477. GPU clean.
