---
type: MAINTENANCE
time: 2026-12-03T13:32:15+05:30
summary: Document the 3 Dec T4 sustained-concurrency direction after fixing the remote-frontend utterance_done bug, converting the load client to persistent live-call connections, and hitting T4 capacity scarcity. Measured result: 1FE+2W with a 3000 ms prebuffer gives 192 concurrent short turns with zero underruns; p200/p500/p1000 fail at N=64; p3000 at N=256 has a 3.8 s p95 first-byte tail.
paths: Code/deploy/modal_t4_sustained.py; Code/tools/kaggle_t4_ws_load.py; Code/batch/server.py; Code/deploy/hunt_t4.py
related: FACT-0360; FACT-0361; FACT-0362; FACT-0363; FACT-0364; FACT-0351; FACT-0359
commit: -
remote: -
branch: -
---

# 3 Dec 2026: T4 sustained concurrency direction

## Scope and rule

- Today is Modal T4 only. Do not use Kaggle T4, L4, A10, or L40S.
- Credits are tight. All GPU work runs detached in the background. Poll often,
  sleep at most 20 s per check, and stop idle apps at once.
- Project root is `/kaggle/working/arsenal`. Work is limited to this folder.
- The next approved order is sustained concurrency on T4. Stability and the
  server-client API contract come after that.

## Past: verified baseline carried into today

- 2026-12-02 T4 split 4 frontends plus 2 GPU workers: B=512 p95 290 ms passes,
  B=640 p95 360 ms fails. Max passing B is 512.
- First-byte at B=512: prep 11 ms, cond 97 ms, first 78 ms. Cond is the top
  term.
- RTF from S3 step ms: B64 47.35 (RTF 0.59), B128 61.25 (0.766), B256 103.26
  (1.291). RTF crosses 1.0 near B=191 per worker. Two workers are about 382 at
  RTF 1.0 and 222 at RTF 0.7.
- The voice-prefix KV is already cached and cloned (FACT-0356/0358). The only
  remaining cond lever is the text-cond cache, design only at
  `Code/docs/cond_prep_cache.md`.
- Burst 512 is not sustained 512. Live-call concurrency is gated by RTF.
- The N=16 IPC stall was fixed on 2026-12-02 (FACT-0342, missing
  `utterance_done`). `HANDOFF-2DEC-ITEMS-2-7.md` is stale on this point.
- Today's five probes requested by the user:
  1. Print Mimi dtype and module dtypes.
  2. Re-run `set_sync_debug_mode` on this tree and list remaining syncs with
     `file:line`.
  3. Probe an ONNX Mimi decoder through ORT CUDA/TensorRT at 128 and 256 rows,
     per-frame ms versus torch Mimi, with parity.
  4. Sustained test with prebuffer 200/500/1000 ms: max N with zero underruns.
  5. Prebuffer trades TTFA for more streams, up to about 190-240 short turns.

## Today so far, times in UTC

### 07:20-07:40: sustained probe and dtype/sync diagnostics

- Added `Code/deploy/modal_t4_sustained.py` with `diag()` and `sustained()`.
  It starts 4 frontends plus 2 GPU workers, sweeps N and prebuffer, samples
  GPU state, and prints one `SUSTAINED` JSON row per cell.
- `diag()` results on T4:
  - `flow_lm.transformer` all float16 (36 tensors); `flow_lm.flow_net` all
    float32 (34); `flow_lm.conditioner` float16; flow_lm is mixed 40 fp16 and
    35 fp32.
  - `mimi.decoder`, `mimi.decoder_transformer`, `mimi.upsample` all float16.
    `mimi.encoder` all float32. `mimi.quantizer` float32.
  - Sync warnings: 214 over 8 steps at B=128. Python sites: `attention.py:14`
    (70, `complete_kv` host offset), `batched_stream.py:656/658` (8/8,
    `_read_nd`), `batched_stream.py:343` (1, `pad.max`), `batched_stream.py:202`
    (1, host offset).
  - The S3 host-offset patch is probe-only in
    `Code/tools/kaggle_t4_faststep.py::install_d`; it is not wired into serving.

### 07:45-08:00: two real defects found and fixed

1. Remote-frontend `utterance_done` was suppressed by `ARSENAL_WS_NO_CONTROL=1`.
   The remote branch in `Code/batch/server.py` sent `chunk_done` but skipped
   `utterance_done` when control messages were off. Every load-client utterance
   then waited out its deadline.
   - Evidence: N=16, prebuffer 500, one cell: 16 utterances, 16 errors, all
     `timeout`. N=64: 64/64 errors.
   - Fix: send `utterance_done` unconditionally in the remote branch; keep only
     `chunk_start` gated by `skip_control`.
   - Verified after fix: N=16, prebuffer 500, duration 10 s, 4FE+2W: 37/37
     completed, 0 errors, TTFA p50 840.5 ms, p95 2073.3 ms, underruns 2 streams
     and 34 frames (cold start).
2. The sustained load client opened a new WebSocket for every utterance. That
   repeats voice resolution and call setup and does not model a live call.
   - Warmup evidence: 9 calls, prebuffer 1000 ms, TTFA p50 1178 ms.
   - Fix: one persistent WebSocket per stream, multiple `text` messages over
     the same connection, and short turns of 3-6 s. This is the live-call model.

### 08:00: capacity and CPU findings

- A T4 container was granted with an 8-vCPU mask. With 4FE+2W each worker got
  one core. N=64 at prebuffer 200 gave TTFA p50 1752 ms and 17/214 past
  utterances with underruns. This run used the old reconnect-per-utterance
  client, so treat it as a CPU-starvation warning, not a final RTF point.
- A later T4 container had a 24-vCPU mask. With 1FE+2W each worker got five
  cores and warmup TTFA fell to 1178 ms. The mask is not stable across
  launches even with `cpu=8`.
- The probe now prints `n` and the cgroup quota in `READY`.
- T4 capacity has queued for more than 11 minutes. Queued apps cost no GPU
  credits until they schedule.

## Results, 08:10-08:55 UTC

Environment: one T4 container, cgroup mask n=24, 1 frontend plus 2 GPU
workers, 5 cores per worker, 3-6 s turns, 15 s window. All cells: 0 errors.

| prebuffer | N   | turns | TTFA p50 | TTFA p95 | underrun streams | underrun frames | clean |
| --------- | --- | ----- | -------- | -------- | ---------------- | --------------- | ----- |
| 1000      | 64  | 358   | 692      | 1413     | 58 / 64          | 445             | no    |
| 1000      | 256 | 962   | 1385     | 2430     | 248 / 256        | 12197           | no    |
| 3000      | 64  | 366   | 636      | 1327     | 0                | 0               | yes   |
| 3000      | 128 | 618   | 900      | 1641     | 0                | 0               | yes   |
| 3000      | 192 | 798   | 1188     | 2002     | 0                | 0               | yes   |
| 3000      | 256 | 839   | 1631     | 3796     | 71 / 256         | 1593            | no    |

- Max N with zero underruns: p200 0, p500 0, p1000 0, p3000 192.
- The delay is server-side. `chunk_done.fe_first_byte_ms` p50 equals TTFA p50
  within 1 ms. At p3000 it is 635, 943, 1214, and 1658 ms for N=64, 128, 192,
  256. Burst first-byte compute is about 186 ms.
- Each affected stream loses about one blob on one turn, not a continuous
  stream. The bound is per-turn admission behind an in-flight chunk, not
  steady RTF.
- `underruns()` had used a global `t0_ref`. That made the first persistent-call
  run invalid. It now uses the per-utterance `t0`.
- The hunter kept six attempts, picked the first T4 container, and stopped the
  other five. One poll saw two containers; the loser was stopped within 5 s.

Full report: `.stageset/runs/20261203-134836-RUN.md`.

## Present: what the hunter does

- Historical method: keep several Modal attempts in flight; the first app that
  gets a T4 container is the winner; stop the rest before they burn credits.
- `Code/deploy/hunt_l4.py` already implements this pattern. `Code/deploy/hunt_t4.py`
  adapts it to the sustained probe.
- `hunt_t4.py`:
  - Holds a window of attached `modal run` attempts (default 6).
  - Checks `modal container list --json` every 5 s.
  - The first app with a T4 container wins.
  - Stops every other attempt by app id and terminates its local client.
  - Writes `/tmp/t4_winner` and a status file, and leaves the winner running.
- The winning attempt runs the full matrix, not a dummy hold. Losers are
  cancelled in one poll.

## Full plan and order

1. Restore a valid T4 sustained baseline with the fixed server and the
   persistent-call client. Matrix: N 64, 128, 192, 256; prebuffer 200, 500,
   1000 ms; one frontend plus two workers; short turns 3-6 s; duration 20 s.
2. Record the max N with zero underruns and zero errors per prebuffer. Also
   record TTFA p50/p95, underrun frames, and GPU util.
3. If two workers are CPU-starved, repeat the compact matrix with 1 worker and
   with 2 frontends. Keep the best topology for the same 8-vCPU allocation.
4. Measure INT8 weight-only flow_lm on T4: step ms at B=64/128/256 and WAV
   parity against FP16. Keep INT8 only if audio holds.
5. Measure the ONNX Mimi decoder on ORT CUDA at 128 and 256 rows. Export our
   own decoder because our `DummyQuantizer` is not the BMekiker integer-code
   model. Compare per-frame ms and parity against torch Mimi.
6. Re-run the sustained matrix with the best combination. Target about
   190-240 concurrent short turns at RTF at or below 1.0.
7. Write the run report and facts, update this tracker, then stop all apps.
8. Only after sustained work: stability pass, then the server-client API
   contract.

## Future levers, in order

1. Prebuffer policy per load. Prebuffer trades TTFA for fewer underruns.
2. Text-conditioning cache (design only today). Expected cond 97 ms to near 0
   on a hit, so first-byte compute could fall from 186.6 to 89.4 ms.
3. INT8 weight-only flow_lm, gated on WAV parity.
4. ONNX Mimi decoder, gated on parity and per-frame time.
5. Worker count and CPU split. Two workers need enough cores; one core per
   worker is not viable.
6. Only then consider graph capture or TensorRT. Both were below the gain gate
   in earlier T4 probes.

## Immediate commands

```bash
# hunter, background
python Code/deploy/hunt_t4.py --window 6 --ns 64,128,192,256 \
  --prebuffers 200,500,1000 --duration-s 20 --frontends 1 --workers 2

# winner log
cat /tmp/t4_winner

# container check
python -m modal container list

# stop everything
python -m modal app stop -y <app-id>
```

## Risks and guards

- Multiple attempts can schedule within one 5 s poll. The hunter stops all but
  the first immediately. Brief over-spawn is the known cost of this method.
- The CPU mask changes per launch. Always read `n` in `READY` before comparing
  runs.
- Do not edit `DIGEST.md` by hand; it is generated.
- Do not commit or push unless the user asks.

## Work this session, 08:20-08:40 UTC (2026-12-03, interrupted mid-run)

Timing plumbing (all in `Code/batch/`):
- `ipc.py`: the worker now sends `result` with a `timing` dict
  (`created_at`, `started_at`, `submit_ns`, `batch_start_ns`,
  `first_emit_ns`, `batch_wait_ms` = `started_at - created_at`). The reader
  stores it on the job entry and `_finish` returns it as the future result.
- `server.py`: the remote WS branch reads `job.future.result()` and emits
  `worker_batch_wait_ms` plus the existing `fe_first_byte_ms` on `chunk_done`;
  `utterance_done` still goes out unconditionally.
- `ipc.py` lane route: `_pick(job_class)` sends `CALL_FIRST`/`NORMAL` to
  worker 0 and `CALL_CONT` to worker 1 when `ARSENAL_WORKER_ROUTE=lane` and
  there are >=2 sockets; `submit` passes `job_class` through.
- `server.py` lane branch: text is split with `split_by_frame_budget(text, 16)`;
  the first part goes to `CALL_FIRST` capped at `min(max_frames, 16)` frames
  and the rest to `CALL_CONT` at `max_frames`; both jobs are submitted before
  either queue drains, so the first lane streams first then continuation, with
  one `chunk_done`/`utterance_done` and per-lane batch-wait timing.
- `modal_t4_sustained.py`/`hunt_t4.py`: new flags `--max-frames`,
  `--log-turns`, `--lane`; probe adds `TURNSTAT` (batch-wait p50/p95, fe p50/p95,
  late-turn buckets) and `ncpu` in the result; client adds `--log-turns`,
  `turns` rows, and `admission_wait_p50_ms`.
- Env: `ARSENAL_WORKER_ROUTE` is `lane` when `--lane lane`, else `least`;
  `ARSENAL_LANE_FIRST_FRAMES=16`.

Diagnostic run, N=64 / prebuffer 500 / MF=24 / 1FE+2W / duration 10 s
(`/tmp/t4_app.log`, winner `ap-hDYlCYy2VDrwABdJRfQkXp`):
- `READY fe=1 w=2 n=24 quota=? cores=10-20 client=21-23` — this container is
  24 vCPU, not the 8-vCPU pin.
- 68 visible `TURN` turns (Modal log cap hides the rest; full rows are in the
  client JSON): `batch_wait_ms` p50 1067 / p95 1607 ms; `fe_first_byte_ms` p50
  1142 / p95 1663 ms; TTFA p50 1142 / p95 1663 ms. Batch wait equals TTFA within
  ~80 ms, so admission behind an in-flight batch is the dominant tail.
- 43/68 visible turns had batch wait > 500 ms; 36 had > 1000 ms.
- Cell summary: 220 utterances, 0 errors, TTFA p50 927 ms / p95 1649 ms,
  underrun streams 62/64, underrun frames 1795, `batch_wait_p50_ms` 1015 ms.
- p500 zero-underrun N is 0 at N=64 (the lane split may change this; its RESULT
  was not read before interruption).

Lane split run, same config with `--lane lane`: launched via `hunt_t4.py`,
winner scheduled at 08:31 UTC, `READY fe=1 w=2 n=24`, warmup line seen, RESULT
not yet read when work paused.

## Plan now (next steps, in order)

1. Read the lane-split RESULT (`ap-hDYlCYy2VDrwABdJRfQkXp` / `/tmp/t4_app.log`);
   compare batch-wait p50/p95, underrun streams/frames, and TTFA against the
   non-lane N=64/p500 cell.
2. Frame-cap sweep with 2 normal workers (`--lane ""`): max_frames 16 / 24 / 32
   at N=64 / 128 / 192, prebuffer 500 and 1000; record TTFA p50/p95, underrun
   streams, and max N with zero underruns per prebuffer.
3. Repeat the best config pinned to 8 vCPU; read `n` and quota in `READY` and
   compare against the n=24 baseline.
4. Write run report + facts (FACT-0369..0371 already added), stop all Modal
   apps, do not commit.

Open risk: the n=24 container's cgroup quota is unknown (`quota=?`), so the
effective CPU share is unclear; the 8-vCPU pin step is needed before any final
concurrency claim.

## Decisions

- The remote `utterance_done` fix stays. It is required for live calls with
  control messages off.
- The sustained client uses persistent connections. Per-utterance reconnect is
  not a live-call model.
- T4 only today. If capacity stays scarce, keep the hunter queued; do not
  silently switch GPU type.
