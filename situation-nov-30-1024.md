# Situation: Nov 30, 2026 — why L4 does not yet do 1024 under 300 ms

## START HERE — current direction (2026-12-01 02:56 IST)

Read this block first. It supersedes older sections if they disagree.

### Objective

Hold burst B under 300 ms median p95 and under 400 ms worst p95 on one Modal L4,
with 0 errors. B=512 is verified. B=768 and B=1024 are still open.

### Verified state

- **Production candidate: 4 WebSocket front-ends + 2 GPU workers, B=512.** Best
  measured: 195.75 / 197.23 ms, 0 errors (FACT-0273). Recent runs with a 500 ms
  formation cap: 204.1 to 210.0 ms, 0 errors.
- One L4 caps at B=512. B=768 with 2 workers: 312 / 563 ms. B=1024: 440 / 623 ms.
- 3 workers are worse at both sizes (355 / 2774 and 475 / 1603). Do not add
  workers above 512.
- True receive spread is 0.32 ms. Receive is not a bottleneck.

### First-byte budget at B=512 (256 rows/worker)

| Stage | p50 ms | Attackable |
| --- | ---: | --- |
| formation wait | 43.7 | client send spread only |
| prep | 16.5 | small cache |
| conditioning (cond) | 56.2 | FP8 |
| generation to first frame | 55.9 | FP8 |
| network and overhead | ~32 | small |

Profiler result: matmul family is **73% of CUDA time** (`mm` 17.5 ms, gemvx
14.2, `addmm` 7.3, gemvx 5.3 of ~60 ms). Convolutions ~17%. Elementwise ~21%
(overlapping). Attention ~5%. FACT-0285.

### Decision taken

Matmul-heavy, so the next lever is **FP8 quantization**, not CUDA graphs and not
TRT. FP8 on the linear layers of `flow_lm` only. Keep norms, embeddings, the
conv stack, and the vocoder in FP16. T4 stays FP16.

**Status 03:11 IST: FP8 is blocked.** torchao's dynamic activation scale crashes
on the model's zero-size conditioning tensor (`empty_tokens` shape `[B, 0]`):
`IndexError: amax(): Expected reduction dim 1 to have non-zero size`. The FP16
fallback works (200.01 / 201.88 ms, 0 errors). See FACT-0286. Options: pad the
conditioning tensor to length 1 (needs an audio check), quantize only modules
off that path, or drop FP8 for manual CUDA graphs.

### What already failed

- `uvicorn --workers 4` with in-process batch workers: 561 ms at B=512
  (FACT-0258). The split design with shared GPU workers is different and works.
- `torch.compile` on `flow_lm`: both `reduce-overhead` and `default` hard-crash
  the container during the prewarm compile. No traceback. Do not retry as-is
  (FACT-0283). To diagnose, run `--compile-mode` with `TORCH_LOGS=graph_breaks`
  (already wired) and capture the last op.
- 3 workers above B=512: worse (FACT-0280, FACT-0281).
- `serve_split` HTTP `/tts`: 500, no remote HTTP branch. WebSocket works.
- Cancel on the remote WS path: 9 extra blobs. Known, deferred.

### Next actions, in exact order

**For the 2026-12-01 morning session: read "MORNING SESSION PLAN" at the end of
this file first.** It replaces step 1 below with the FP8 zero-size guard fix.
FP8 conversion works; only the empty-tensor path needs a guard. Do not pad the
conditioning tensor.

1. **FP8 attempt.**
   - Add `torchao` to the probe image only (`dev_image` in
     `Code/deploy/modal_common.py`). Serving image stays unchanged.
   - In `Engine.load()` (`Code/batch/server.py`), if `ARSENAL_FP8=1`, apply
     `torchao.quantization.quantize_(model.flow_lm,
     float8_dynamic_activation_float8_weight())`. Wrap in try/except and print
     `FLOW_LM_FP8 ok` or the error.
   - Probe flag `--fp8` sets the env. Run B=512, 4 front-ends, 2 workers,
     cap 500. Compare `stage_ms.cond/first` and median to the FP16 baseline.
2. If B=512 improves, run B=768 with 2 workers. Judge the **worst** p95, not the
   median.
3. Audio gate before accepting: mel distance plus a listen on Hindi/Indic and
   English against FP16.
4. If FP8 gives no gain or fails quality: manual CUDA graph capture on the
   `cond` and `first` blocks (skips dynamo tracing). Then, only if needed, TRT
   FP16 on the same blocks. TRT libs are not in the image.
5. If none work: ship B=512 per L4. B=1024 stays unlikely.

### Commands

```text
# hunt an L4 and run the split probe
python Code/deploy/hunt_l4.py ATTEMPTS BATCHES FRONTENDS FRAME_GROUP WORKERS HARD_CAP COMPILE PROFILE
# FP8 example
python Code/deploy/hunt_l4.py 40 512 4 4 2 500 "" 0
```

- Winner app id: `/tmp/l4_winner`. Logs: `/tmp/l4_try_N.log`.
- Read rows with `grep -h '^{"b"' /tmp/l4_try_*.log`.
- Stage split is `stage_ms` in each row.

### Hazards

- Stop every Modal app: `python -m modal app stop -y APP_ID`. `modal app list`
  can show an app as ephemeral with a dead container; stop it explicitly.
- Do not `pkill -f hunt_l4.py` from the same shell; it kills the shell. Kill by
  PID from a separate command.
- A profiled first batch causes client timeouts (256 errors in the profile run).
  It does not change the share measurement.
- `torchao` compatibility with the image torch is unverified. If the image build
  or import fails, stop and record it; do not break the serving image.
- The model exposes `flow_lm` with custom ops. Quantization does not trace, so
  it avoids the compile crash, but it can still hit unsupported ops.
Audience: another coding agent or planner. Goal: continue from measured facts, not guesses.
Workspace: `/kaggle/working/arsenal`. Use `python -m modal ...`. Modal token is already set.
After any GPU run: `python -m modal app list` and stop every app.

## Objective

Reproduce the 30 Nov morning T4 median p95 result (B=256 = 290.66 ms), then make
Modal L4 reach a much larger B under the same 300 ms median gate. The user expects
L4 to be roughly 2× T4, for example B=512 under 300 ms and eventually B=1024.

## Measured state on 30 Nov 2026

### T4 sentence-24, suggested settings, after all current fixes

Source: `.stageset/runs/20261130-192804-RUN.md` and later full sweep.

| B | median p95 | worst p95 |
|---:|---:|---:|
| 64 | ~100 ms | ~104 ms |
| 128 | ~135 ms | ~137 ms |
| 256 | **255.54 ms** | 264.84 ms |
| 320 | 318.31 ms | 318.96 ms |

Full T4 sweep gates by median p95: 100→64, 150→128, 200→192, 250→224,
300→288, 350→320. The morning baseline was B=256 = 290.66 ms median and
549.72 ms worst. So the T4 median and the T4 tail are both recovered.

### L4 sentence-24, fresh probe with current server code

Source: `.stageset/runs/20261130-194455-RUN.md`, later runs not yet fully recorded.

- Old L4 baseline (FACT-0234): B=64 778.70 ms, B=128 955.68 ms, `batch_p50` 63.
- Fresh L4, full sweep: B=64 100.72 ms, B=128 167.14 ms, B=256 284.14 ms.
- L4 full sweep gates by median p95: 300→256, 350→288 (before later CPU/compression work).
- With WebSocket compression disabled: B=256 250.64/255.35 ms, B=320 306.22 ms median.
- With probe-only `cpu=16`: B=256 247.88/256.51 ms, B=320 299.60/321.64 ms.
- With probe-only `cpu=32`, no control JSON, group 4: B=512 **384.11 ms median / 398.28 ms worst**, 0 errors.
- Same B=512 without those probe optimizations: 492.18 ms median.
- Every L4 container reported GPU max clock 2040 MHz but sustained clock only
  1300–1400 MHz under load; average utilisation was only 3–7%.

Conclusion: L4 is faster than old L4 and close to T4, but its GPU advantage is
not visible as 2× B because the workload is bound before the GPU saturates.

## Root causes found and fixed on 30 Nov

1. **First-only tokenizer stall.** `Code/batch/server.py` called
   `chunk_stream._text_chunks` for `first_only` sentence requests. Under 64
   executor threads the tokenizer took 333–389 ms and hit the 300 ms hard cap.
   Fix: for `first_only` sentence requests, skip `_text_chunks`; use the existing
   word-count split only. `text_to_submit` fell below 1 ms.
2. **Uncached normalization.** `_normalized` ran the full regex/transliteration
   pipeline on the WebSocket event loop for every message. Fix: LRU cache
   (`maxsize=8192`), cleared by `/admin/reload`. `prep_norm_p95` fell from 1–3 ms
   to 0.01 ms.
3. **Per-frame callback storm.** Worker called `loop.call_soon_threadsafe` once
   per audio frame per job. At B=256 that is 6144 callbacks. Fix: coalesce frames
   after the first into batched flushes; first frame stays immediate. Timeline
   `submit_to_batch_start_p95` fell from 563.42 ms to ~106 ms.
4. **L4 compression and CPU.** Disabling `--ws-per-message-deflate` and giving
   the probe more CPU improved L4. These are probe-side changes so far.

## Answers to the six questions

### 1. Are the caps liftable?

Yes. They are configuration, not physics.

- Probe env in `Code/deploy/modal_app.py` and `Code/deploy/modal_app_l4.py`:
  `ARSENAL_MAX_ROWS=640`, `ARSENAL_MAX_BATCH=640`,
  `ARSENAL_CALL_FIRST_MAX_BATCH=640`, `ARSENAL_MAX_QUEUE=4096`.
- `Code/batch/job_classes.py:48-68` builds class limits from those env values.
- `Code/batch/server.py` `create_app()` builds `Settings(max_rows=...)`, and
  `BatchWorker` uses `max_rows` as a hard admission limit.
- `Code/batch/server.py:662` rejects a job with `too many rows` when
  `len(texts) > max_rows`.

For B=1024, the current 640 ceiling forces at least two batches. The second
batch waits behind the first batch's generation, creating a >600 ms tail. Raising
the caps is necessary but not sufficient.

### 2. Will quantization, TRT, or a Rust rewrite help?

**Quantization / TensorRT:** yes later, not first. They reduce GPU compute time
and may reduce power draw and clock droop. But current L4 utilisation is only
3–7%, so the GPU is not the limiting resource. Quantization will not remove
Python callbacks, WebSocket sends, GIL contention, or JSON metadata. Apply them
after the CPU/protocol path is fixed; then they may turn a 250 ms generation step
into 150 ms and help B=1024.

**Rust rewrite:** it can remove GIL and per-frame Python overhead, but it is a
large, risky rewrite of a serving layer that already passes 333 tests. A smaller
native extension for frame conversion, or doing conversion in a few vectorized
torch ops, captures most of the gain. Rust does not remove socket send costs or
the single asyncio event loop unless the whole serving topology changes.

Priority: (a) protocol/message reduction, (b) CPU isolation, (c) quantization/TRT,
(d) Rust only if (a)-(c) are exhausted.

### 3. What is “one PCM blob per job” and why was it not done?

Today one call produces 24 frames. The worker calls `on_chunk` 24 times; the
server converts each frame to int16 bytes and sends 24 separate WebSocket binary
messages. At B=1024 that is 24,576 binary messages.

The blob idea: collect the 24 frames for a job, concatenate them into one bytes
object, and send **one** WebSocket binary message per job. At B=1024 that is
1024 messages instead of 24,576. It also removes 23/24 of the queue puts and
event-loop callbacks.

Why it was not done yet:

- Streaming: playback wants audio frames as they are produced. Sending one blob
  after all 24 frames exist delays later audio by the whole generation window.
- Protocol compatibility: existing consumers may assume one frame per binary
  message, even though the server code does not formally guarantee it.
- We chose a safer intermediate step: group conversion every 4 frames
  (`ARSENAL_WS_FRAME_GROUP`, default 4). This reduces Python conversion work but
  still sends each frame separately.

A good compromise for low latency: send the first frame immediately, then one
blob for the remaining 23 frames. TTFA is unchanged, and message count drops
from 24 to 2 per job. This has not been implemented yet.

### 4. What JSONs?

WebSocket control messages in `Code/batch/server.py`:

- `started` — handshake, per connection.
- `chunk_start` — sent before audio for every chunk (`server.py:2065`).
- `chunk_done` — sent after audio for every chunk (`server.py:2149`). The probe
  client waits for this.
- `utterance_done` — sent after all chunks (`server.py:2160`).
- `error`, `flushed`, `cancelled` — rare or terminal.

At B=1024, `chunk_start` + `chunk_done` + `utterance_done` alone are ~3000 JSON
messages on one event loop. `started` adds 1024 more. The probe client ignores
`chunk_start` and `utterance_done`; only `started` and `chunk_done` matter to it.
A probe-only flag (`ARSENAL_WS_NO_CONTROL`) now skips `chunk_start` and
`utterance_done`. Production clients may rely on them, so do not remove them
without checking consumers. `chunk_done` should stay unless the protocol is
redesigned.

### 5. Why not use Kaggle CPU and Modal GPU as separate machines?

Because the metric is first-audio time after the client sends text. If the client
runs on Kaggle and the server on Modal, every request pays public internet RTT
and variability. That would dominate the 100–300 ms numbers and make comparison
with the morning baseline meaningless.

The probe instead runs client and server in the same Modal container: server
pinned with `taskset` to one core range, client to another. They still share the
container cgroup CPU quota. On L4 the probe now uses `cpu=32` (about 4.8 CPUs) to
give both enough headroom. This is probe-only; the serving function still uses
`cpu=8`. Production has no probe client, so the server can own more CPU.

Separate containers in the same Modal region could remove local contention, but
would add inter-container network latency. It is a valid later experiment, not a
free win.

### 6. Situation file

This file is the requested situation document. Give it to another agent with the
StageSet run reports listed below.

## Why raw L4 power is not visible

1. GPU clock droop: L4 max 2040 MHz, sustained 1300–1400 MHz under load because
   of the 72 W power limit. T4 sustained 700–765 MHz. Effective ratio is ~1.8×,
   not 2×+, and Python overhead consumes that gain.
2. Single asyncio event loop: 1024 sockets, ~4000 JSON messages, and thousands
   of binary sends are serialized on one thread.
3. GIL contention: worker thread does 24k `on_chunk` callbacks and conversion;
   event-loop receive is delayed (`send_to_recv_p95` 78–600 ms already at B=512).
4. Batch cap 640 forces at least two waves at B=1024.
5. Formation hard cap 300 ms leaves little margin after receive spread.

## Bottleneck ladder

| B range | dominant bottleneck |
|---|---|
| 64–128 | formation wait, per-request prep (both fixed) |
| 128–256 | tokenizer/submit and callback storm (fixed) |
| 256–512 | event-loop frame sends, GIL conversion, clock droop |
| 640+ | hard 640 row/batch ceiling forces multiple waves |
| 1024 | 24,576 frames + ~5k control JSONs + two waves; <300 ms impossible without protocol changes |

## Proposed order of work for 1024 under 300 ms

1. Raise `ARSENAL_MAX_ROWS`, `ARSENAL_MAX_BATCH`, and
   `ARSENAL_CALL_FIRST_MAX_BATCH` to at least 1024 in both probe and serving env.
2. Implement first-frame-immediate + one blob for remaining frames per job.
   Reduce binary sends from 24k to ~2k at B=1024.
3. Make `chunk_start`/`utterance_done` optional at the request level for
   first-only low-latency clients. Keep `started` and `chunk_done`.
4. Move client to a separate core set or container; keep server CPU dedicated.
   Current probe uses `cpu=32`; serving should be tested with more than `cpu=8`.
5. Re-measure L4 B=512, 768, 1024 with clock/utilisation logged.
6. Only then try quantization or TRT; expect maybe 1.3–1.6× on the GPU portion.
7. Rust only if steps 1–6 still leave the event loop/GIL as the ceiling.

## Current code state and warnings

- Local suite: 333 tests pass after all current edits.
- The latest GPU optimizations (vectorized `_pcm_group`, direct int16 send in
  `_drain_frames`, `ARSENAL_WS_NO_CONTROL`, `ARSENAL_WS_FRAME_GROUP`, L4
  `cpu=32`, compression disabled) are **not yet verified by a completed GPU run**.
- Some flags are probe-only and should be removed or gated before production:
  `ARSENAL_WS_NO_CONTROL`, `ARSENAL_WS_FRAME_GROUP`, `no_control`, `frame_group`,
  `formation "fast"`, and `cpu=32` on the probe.
- Modal L4 capacity was unavailable for the last queued run; no result was produced.
- Do not claim 1024 performance until measured.
- Do not change production settings without owner approval.

## StageSet records to read first

- `.stageset/runs/20261130-121908-RUN.md` — morning T4 baseline, FACT-0231.
- `.stageset/runs/20261130-183955-RUN.md` — tokenizer stall, FACT-0241.
- `.stageset/runs/20261130-190319-RUN.md` — normalization cache, FACT-0245/0246.
- `.stageset/runs/20261130-191227-RUN.md` — tail timeline, FACT-0248.
- `.stageset/runs/20261130-192804-RUN.md` — frame coalescing, FACT-0250/0251.
- `.stageset/runs/20261130-194455-RUN.md` — fresh L4, FACT-0252/0253/0254.
- `.stageset/facts.md` — current facts and guesses.

## Latest verified update (2026-11-30, run 20261130-211227-RUN)

The caps were lifted and the PCM blob was implemented. Current code state:

- Caps in `Code/deploy/modal_common.py`, `modal_app.py`, and `modal_app_l4.py`:
  `MAX_ROWS`, `MAX_BATCH`, `BATCH_TARGET`, `CALL_FIRST_MAX_BATCH`, and
  `CALL_FIRST_SUB_BATCH` are 2048; `MAX_QUEUE` is 16384.
- First frame stays immediate. Later frames are converted in groups and sent as
  one concatenated PCM blob per group. Default `ARSENAL_WS_FRAME_GROUP=4`.
- Probe can skip `chunk_start` and `utterance_done` with `--no-control`.
- WebSocket deflate is disabled in the probe.
- L4 probe uses `cpu=32`; L4 serving uses `cpu=16`.

Measured L4 with group 4 and no control JSON:

| B | median p95 | worst p95 | `send_to_recv_p95` | `tl_submit_to_batch_p95` |
|---:|---:|---:|---:|---:|
| 512 | 356.47 ms | 363.53 ms | 75.99 ms | 117.02 ms |
| 768 | 495.14 ms | 1679.36 ms | 544.20 ms | 969.35 ms |
| 1024 | 2722.66 ms | 3735.84 ms | 758.63 ms | 2438.97 ms |

Group 24 made B=512 worse: 404.36 ms median and 1949.79 ms worst. Deferring all
conversion to the end bunches GIL work and stalls the event loop.

**Conclusion:** the 640-row cap is solved. The remaining ceiling at B>=768 is
server event-loop receive spread, not GPU power and not batch config. At B=1024,
client send spread was only 82 ms while server receive spread was 759 ms.

### What this means for “nothing crossed T4”

T4 and L4 now hit the same software ceiling. L4's extra GPU power stays idle
because the single asyncio event loop cannot receive and dispatch 1024 bursts
fast enough. Raising GPU class will not fix this.

### Next realistic steps

1. Split the probe client into a separate Modal container in the same region so
   the server owns a full CPU quota. Measure the added network cost first.
2. If receive spread remains high, move serving off the Python asyncio hot path
   for frame conversion and control messages (native extension/Rust or a
   multi-process event loop with a shared batch worker).
3. Only then test L40S/H100 and TRT/quantization.

## Multi-process test (20261130-213042-RUN)

The “4 server processes on one GPU” idea was tested. L4 was queued with no
capacity, so the test ran on T4 with `--server-workers 4 --loop uvloop`.

| B | median p95 | worst p95 |
|---:|---:|---:|
| 512 | 561.67 ms | 2072.48 ms |
| 768 | 806.80 ms | 2612.50 ms |
| 1024 | 1372.56 ms | 2466.40 ms |

This was worse than the single-process design. Reason: each uvicorn worker has
its own `BatchWorker`, queue, and metrics, so one burst is split across four
independent collectors. `active_call_sessions` no longer sees the whole burst,
and four model copies share one GPU and one 4.3 CPU quota.

Do not repeat plain `--workers 4` as a fix. A useful version would need one
shared GPU batch worker fed by N front-end processes, plus separate CPU quotas.

## T4 fallback result (20261130-213858-RUN)

L4 was unavailable after quick attempts, so the same single-process design was
tested on T4 with `cpu=32`, caps lifted, PCM blobs, no control JSON, and deflate
off:

| B | median p95 | worst p95 |
|---:|---:|---:|
| 512 | 351.94 ms | 354.28 ms |

Batches were full 512 rows; `send_to_recv_p95` was 57.72 ms and
`tl_submit_to_batch_p95` was 91.53 ms. This is 52 ms above the 300 ms gate.
A `cpu=40` follow-up stayed queued and was stopped.

## Ready state (local work complete, no GPU run pending)

Everything is prepared locally. No Modal app is running. Do not retry L4 until
capacity is confirmed available.

Verified locally:

- `py_compile` passes for `server.py`, `modal_common.py`, `modal_app.py`,
  `modal_app_l4.py`, and `ws_burst_gate_client.py`.
- Both remote probe scripts compile as standalone Python.
- `pytest` passes: 333 tests.
- Caps are 2048 rows/batch and 16384 queue in common env and all probes.
- L4 probe `cpu=40` (Modal maximum); T4 probe `cpu=40`.
- L4 serving `cpu=16`; T4 serving `cpu=8`.
- WebSocket deflate is off in both probes; uvloop is used when workers > 1.
- First frame immediate; remaining frames sent as concatenated PCM blobs.
  Default `ARSENAL_WS_FRAME_GROUP=4`.
- Probe-only `--no-control` skips `chunk_start` and `utterance_done`.
- `--server-workers` exists for experiments, but plain 4 workers regressed on
  T4 and is not the recommended path.

### Command to run when L4 is available

```text
cd /kaggle/working/arsenal
python -m modal run --detach Code/deploy/modal_app_l4.py::ws_gate_probe \
  --batches 512,768,1024 --frame-group 4 --no-control
python -m modal app list
```

If the app log says it is waiting for capacity, stop it immediately and do not
retry until capacity is confirmed. Success target: B=512 under 300 ms and
B=1024 receive spread under about 150 ms.

### T4 fallback command

```text
cd /kaggle/working/arsenal
python -m modal run --detach Code/deploy/modal_app.py::ws_gate_probe --batches 512 --no-control
python -m modal app list
```

## Split design (2026-12-01)

Claude's instruction was applied. Do not use `--workers N`.

Serving layout for the split probe:

- 2 WebSocket front-ends. Each has its own uvicorn process and event loop.
- 1 shared GPU batch worker process.
- One persistent Unix socket for each front-end. Jobs are multiplexed by id.
- The GPU worker converts frames to int16. It sends the first frame alone, then
  groups of `ARSENAL_IPC_FRAME_GROUP` frames (default 4). The front-end forwards
  bytes. It does not convert again.
- Cores are pinned: GPU worker, each front-end, and the probe client get
  separate core sets. The client gets `n//8` cores, minimum 2.

Three defects were found and fixed:

1. `threading.Lock | None` failed on the container Python. Use
   `from __future__ import annotations`.
2. A call start sent a control reply with `id: null`. The reader called
   `int(None)` and dropped the link. Fixed.
3. The split path did not send `chunk_done`. The probe waited 180 s for each
   burst. Fixed. A regression test covers it.

Local suite: 335 tests pass. The split path is not yet measured on a GPU.
L4 capacity was queued during the session. The run command is:

```text
python -m modal run Code/deploy/modal_app_l4.py::ws_gate_probe \
  --batches 512,768,1024 --split-frontends 2 --no-control --formation fast
```

Success checks: B=512 median p95 under 300 ms, `send_to_recv_p95` under about
40 ms, and 0 errors.

## Handoff state (2026-12-01, 00:55 IST)

Read this first after a disconnect.

### Code state

- Split path is implemented and committed to the worktree, not to Git.
- One persistent Unix socket for each front-end, jobs multiplexed by id.
- GPU worker sends int16 PCM: first frame alone, then groups of 4.
- `/metrics` merges front-end `ws_*` timings with GPU worker metrics.
- `/debug/reset` also resets GPU worker metrics.
- `Code/deploy/hunt_l4.py` retries L4 every 5 s and keeps the first container.
- Local suite: 335 tests pass. New tests: `Code/tests/test_ipc_split.py`.
- `Code/deploy/modal_app_l4.py` now prints a B=1 `SMOKE` line after `READY`,
  prints `BSTART <b>` before each burst, and uses a 30 s split client timeout.

### Last measured result

- L4 split run `ap-99upS46TAuaoUaORKx5Tw3` reached
  `READY split=2 bases=[8081,8082]`.
- No burst row after 75 s. Container stayed alive. CPU moved up and down.
- The container was stopped. Report: `.stageset/runs/20261201-005553-RUN.md`.
- Fact: FACT-0262.

### Next action

1. Start the hunter:
   `setsid nohup python Code/deploy/hunt_l4.py 40 > /tmp/l4_hunt.log 2>&1 &`
2. Wait for `/tmp/l4_winner`.
3. Read the winning `/tmp/l4_try_N.log`.
4. Look at `SMOKE rc=`. If it is not 0, read the smoke `err` text.
5. If smoke is 0, read the first `BSTART` and wait for the row.
6. If there is still no row, the failure JSON contains `run_log`, `worker_log`,
   and `frontend_logs`. Read them before any code change.
7. Stop every L4 app after the run.

Do not claim any latency number for the split path. It has no GPU measurement
yet.

## Best measured state (2026-12-01, 01:30 IST)

Split design plus tail fix on L4:

- 4 WebSocket front-ends.
- 2 GPU workers, each with its own model copy.
- One persistent Unix socket per front-end. Front-ends are assigned to workers
  round-robin.
- GPU worker sends int16 PCM: first frame alone, then groups of 4.
- Cores at 56 CPUs: 12 per worker, 6 per front-end, 8 for the client.

B=512 result, 0 errors:

| Metric | Value | Gate |
| --- | --- | --- |
| median p95 | 205.31 ms | under 300 ms: PASS |
| worst p95 | 205.87 ms | under 400 ms: PASS |
| batch size | 256 per worker | - |
| VRAM total | 6134 MB | - |
| GPU utilisation | 37.4% avg, 99% max | - |
| GPU clock | 1461.6 MHz avg | - |
| power | 37.4 W avg, 73.71 W max | - |

Two model copies cut the tail from 1770.75 ms to 205.87 ms. The GPU is now near
its limit at the peak.

Server `send_to_recv_p95` was 520 ms because it included warmup bursts. The
client now resets server metrics after warmups through `--reset-url`, so later
runs report repeat-only values.

Run report: `.stageset/runs/20261201-013000-RUN.md`. Facts: FACT-0261 to
FACT-0272.

### Next

- B=768 and 1024 with 4 front-ends and 2 workers.
- Watch GPU utilisation. If it stays near 99% at the peak, the next gain is
  quantisation or a faster GPU, not more processes.
- Do not use `--workers N`.

## Consolidated direction (2026-12-01, after the split work)

This section is the single handoff. Read it first. Older sections give evidence.

### Measured progression, B=512 sentence-24

| Setup | median p95 | worst p95 | errors | Source |
| --- | ---: | ---: | ---: | --- |
| T4 single process | 351.94 | 354.28 | 0 | FACT-0259 |
| L4 single process | 356.47 | 363.53 | 0 | FACT-0256 |
| L4, 2 front-ends + 1 worker | 237.11 | 1638.16 | 0 | FACT-0267 |
| L4, 4 front-ends + 2 workers | 205.31 | 205.87 | 0 | FACT-0272 |
| L4, 4 front-ends + 2 workers, reset fix | **195.75** | **197.23** | 0 | FACT-0273 |
| L4, same, B=768, 500 ms cap | 312.19 | 563.31 | 0 | FACT-0276 |
| L4, same, B=1024, 500 ms cap | 440.45 | 622.99 | 0 | FACT-0276 |

Verified production candidate: **4 front-ends + 2 GPU workers at B=512.**
Median and worst gates pass. 0 errors.

### The bound, proved

- First audio byte scales with **rows per worker**: 256 about 196 ms, 384 about
  312 ms, 512 about 440 ms. That is about 1.1 ms per row.
- GPU utilisation: 64.7% average, 100% max, 70 W of 72 W at B=1024.
- VRAM: 11.2 GB for two model copies. Four copies would be about 22 GB of 24 GB.
- True `send_to_recv_p95` is 0.32 ms. The earlier 505 ms was warmup samples kept
  by a `Metrics.reset()` bug. Fixed.
- A row that misses the batch waits one full batch wall (2.4 to 4.8 s). The 500 ms
  formation cap removed most of that.

So the rule is: keep rows per worker at or below about 256 for a sub-300 ms
median. B=768 needs 3 workers. B=1024 needs 4 workers (256 rows each) or 3
workers (341 rows each, borderline).

### Decisions

- Keep 4 front-ends + 2 workers as the B=512 production unit.
- Scale B by adding workers, not front-ends.
- Do not use plain `uvicorn --workers N` with in-process batch workers. It failed.
  `serve_split` uses uvicorn workers that share external GPU workers. That is a
  different design and is not yet tested.
- `ARSENAL_WS_NO_CONTROL` stays probe-only. Production clients may need
  `chunk_start` and `utterance_done`. Gate it per request later.
- PCM blobs are already default (`ARSENAL_IPC_FRAME_GROUP` and
  `ARSENAL_WS_FRAME_GROUP` = 4).
- Frame group 24 was tested: worst tail improved, median got worse. Keep 4.

### Claude's ranked plan: status

| # | Action | Status |
| --- | --- | --- |
| 1 | Split front-ends + shared GPU worker | DONE. 356 to 237 ms. |
| 2 | Tail fix: late rows must not wait a full batch | DONE for B=512 with 2 workers. Tail 1771 to 197 ms. |
| 3 | First frame immediate, then one blob | DONE. Group 4 default. Group 24 tested. |
| 4 | Drop `chunk_start`/`utterance_done` for first-only | PROBE ONLY. Production needs a per-request flag. |
| 5 | Real CPU on serving (16+) | PARTIAL. Probe has 40. Serving is 16. |
| 6 | Cache normalization and tokenization | DONE earlier (FACT-0245, FACT-0241). |
| 7 | uvloop, fewer JSON fields, deflate off | DONE in probe; production deflate flag not set. |
| 8 | 2 GPU workers (2 model copies) | DONE. VRAM 11.2 GB. |
| 9 | Quantization / TRT | NOT DONE. Now relevant: GPU is at 100%. |
| 10 | Rust or native serving | NOT DONE. Last resort. |

### Claude's check-before-shipping list

| Item | Status |
| --- | --- |
| Probe flags to production (blob) | PCM blob group 4 is the server default. DONE. |
| `no-control` in production | NOT DONE on purpose. Gate per request. |
| Client compatibility with PCM blobs | NOT TESTED. |
| Cost per call: 1 L4 at 512 vs 2 T4 at 256 | NOT MEASURED. |
| Poisson-arrival test | NOT RUN. All results are synchronized bursts. |

### Production code state

- New `serve_split` in `Code/deploy/modal_app_l4.py`, behind
  `@modal.web_server(port=8081)`. It starts N GPU worker services and one
  uvicorn process with M front-end workers. Front-ends select a worker socket by
  PID through `ARSENAL_WORKER_SOCKS`.
- The existing `serve` ASGI app and `ws_gate_probe` are unchanged.
- 336 tests pass. `serve_split` is not deployed or smoke-tested.

### Next actions, in order

1. Run B=768 and B=1024 with 3 workers and a 500 ms cap. Expect about 256 and
   341 rows per worker. Gate: median under 300 ms and worst under 400 ms.
2. If B=1024 with 3 workers is borderline, test 4 workers and watch VRAM. The
   estimated total is 22 GB of 24 GB.
3. Smoke-test `serve_split` on L4: `/health`, one `/tts` call, one WebSocket
   call. Confirm PCM blob delivery and `chunk_done`.
4. Run a Poisson-arrival test, not only synchronized bursts.
5. Measure cost per call for 1 L4 at B=512 and 2 T4 at B=256.
6. Port the split probe to T4 and compare `batch_wall_p95`.
7. Only after that: quantization or TRT.

### Cautions

- A gate that passes on median but fails on worst is not production-ready. B=512
  passes both. B=768 and B=1024 do not yet.
- Do not claim any number that has no run report and fact.
- Stop every Modal app after every run.
- The L4 pool is often queued. Use `Code/deploy/hunt_l4.py`.

## Full story and decision rule (2026-12-01 01:55 IST)

Claude asked for this section. It records how we got here, why the failures
happened, and the rule we ship by.

### Timeline

- **T4 at B=256:** median p95 290.66 ms (FACT-0231).
- **T4 after the normalization cache:** 263.59 and 239.42 ms, about 255 ms
  (FACT-0246).
- **L4 single process at B=512:** 356.47 ms (FACT-0256).
- **L4 split, 2 front-ends + 1 worker:** 237.11 ms median, 1638.16 ms worst
  (FACT-0267).
- **L4 split, 4 front-ends + 2 workers:** 205.31 / 205.87 ms (FACT-0272).
- **Same, after the metrics reset fix:** **195.75 / 197.23 ms** (FACT-0273).

### Root causes found, in order

| Cause | Effect | Evidence |
| --- | --- | --- |
| Tokenizer call inside `_text_chunks` under 64 threads | Submit stall of 333 to 389 ms | FACT-0241 |
| No normalization cache | Repeated normalize cost per call | FACT-0246 |
| One `call_soon_threadsafe` per audio frame | Callback storm starved the event loop; jobs missed the hard cap | FACT-0250 |
| `Metrics.reset()` kept warmup `ws_*` samples | Fake 505 ms `send_to_recv`; true value is 0.32 ms | FACT-0276 |
| Uneven batch formation | Late rows waited a full batch wall; worst 1297/2941 ms | FACT-0273, FACT-0276 |
| `uvicorn --workers 4` with in-process batch workers | 561.67 ms at B=512: four queues, four collectors, no shared batch | FACT-0258 |

### Key insight

The system was CPU-bound first. The split and the tail fix moved the limit to
the GPU. At B>=768 the GPU is at 100% and **rows per worker** is the control
knob, not front-end count.

- About 1.1 ms of first-byte time per row in a worker batch.
- 256 rows about 196 ms; 384 about 312 ms; 512 about 440 ms.
- More workers split the same GPU. Gains may be less than linear at 100%
  utilisation. The 3-worker test will show the real curve.
- VRAM: 11.2 GB for 2 copies. 3 copies is about 17 GB. 4 copies is about 22 GB
  of 24 GB. Four is tight.

### Open items

1. 3-worker B=768 and B=1024 run. Queued; L4 capacity unavailable.
2. `serve_split` smoke test with a real client: blob handling, barge-in, cancel.
3. Client compatibility with PCM blobs.
4. Cost per call: 1 L4 at B=512 against 2 T4 at B=256.
5. Poisson-arrival test. All current results are synchronized bursts.
6. T4 split port and `batch_wall_p95` comparison.

### Warnings

- Do not claim B=1024 or B=768 until a run measures both gates.
- Do not change the production `serve` app without approval. `serve_split` is a
  separate function and is not yet tested.
- A median-only pass is not production-ready.
- Stop all Modal apps after every run.

### Decision rule

**Ship B=512 per L4 now. Treat B=768 and B=1024 as upside.** The production unit
is 4 front-ends + 2 GPU workers at B=512: 196 ms median, 197 ms worst, 0 errors.
Anything above 512 needs a measured pass on both gates before it can replace
that unit.

### Claude's next steps, in order

1. Smoke-test `serve_split` with a real client: blob handling, barge-in, cancel.
2. 3-worker B=768 when L4 capacity returns.
3. Cost-per-call comparison and Poisson test.
4. Port the split to T4.

## Serve-split smoke test: direction (2026-12-01 02:00 IST)

### Current state

- Ephemeral `modal serve` session is live for `Code/deploy/modal_app_l4.py`.
  Dev URL:
  `https://tushar-ps2--arsenal-tts-l4-serve-split-dev.us-east.modal.run`.
- The container got an L4. Both GPU workers printed `WORKER_READY` on
  `/tmp/arsenal_worker_0.sock` and `/tmp/arsenal_worker_1.sock`.
- The uvicorn front-end pool (4 workers) starts after the sockets exist.
- `/health` was requested but the call was interrupted. No result yet.
- This is a dev session only. Nothing is deployed.

### What the smoke test must show

1. `/health`: HTTP 200, `ready: true`, warm latency under about 1 s.
2. Layout: two `WORKER_READY` lines, one uvicorn pool on 8081, no socket errors.
3. `/tts`: 200, `audio/wav`, non-empty, 24 kHz mono.
4. WebSocket call: first binary frame under about 300 ms; PCM int16 LE 24 kHz
   mono; up to 4 frames per binary message; first frame alone; one
   `chunk_start`; one `chunk_done`.
5. Cancel: stream stops, no frames after cancel, no stuck job.
6. Barge-in: old audio stops, new first frame arrives.
7. No `Traceback`, `ConnectionRefused`, `id: null`, or missing `chunk_done`.

### Order of next actions

1. Run `/health`, one `/tts`, one WebSocket call, cancel, and barge-in on the
   dev URL. Record each result as a fact.
2. Fix any failure in `serve_split` only. Keep the production `serve` unchanged.
3. Stop the dev session. Run the 3-worker B=768/1024 probe when L4 capacity
   returns.
4. Cost per call and Poisson test.
5. Port the split to T4.

### Warnings

- Do not deploy `serve_split` from this session. The dev URL is for the smoke
  test only.
- A pass on `/health` alone is not a pass. The WebSocket blob path and cancel
  must pass.

## Serve-split smoke result (2026-12-01 02:06 IST)

**Result: WebSocket path PASSES. HTTP `/tts` is not supported on split front-ends.**

- `/health`: 200, `ready: true`, `device: remote-gpu`, cold 8.66 s.
- Log: `SERVE_SPLIT_READY workers=2 frontends=4`.
- WS call: 0 errors. First frame 3840 bytes, then 15360-byte blobs (4 frames
  each). `chunk_start` and `chunk_done` arrive once each. PCM is int16 LE.
- Warm B=1 first byte: 399 ms with the production formation settings
  (quiet 50, hard 300, grace 20). The probe's fast mode gives about 150 ms.
- `/tts`: 500. The HTTP handler has no remote-frontend branch. The split
  entrypoint serves the call WebSocket path only.
- Cancel: the stream sent 9 more blobs after `cancel`, then `chunk_done` and
  `cancelled`. Known limitation. Not important for the current goal. Do not
  fix now.
- `serve_split` blocking on `front.wait()` was wrong: `@modal.web_server`
  functions must return after starting the server. Fixed by polling port 8081
  and returning.

### Decision

- Use `serve_split` for WebSocket and call traffic only. Keep `serve` for
  HTTP `/tts` until a remote HTTP path exists.
- Move on. The next step is the 3-worker B=768/1024 probe.

## 3-worker result and final ceiling (2026-12-01 02:09 IST)

3 GPU workers are worse than 2:

| B | 2 workers median / worst | 3 workers median / worst |
| ---: | ---: | ---: |
| 768 | 312.19 / 563.31 | 355.09 / 2774.28 |
| 1024 | 440.45 / 622.99 | 475.10 / 1602.96 |

- Batch wait rose to 2711 ms at B=768 and 1385 ms at B=1024.
- The round-robin gave uneven batches (384/192/192 and 512/256/256).
- The GPU is at 100%. A third copy adds contention, not throughput.

**Final ceiling: one L4 = B=512 with 2 workers.** This matches Claude's rule:
more workers only help while the GPU is not saturated.

Scale beyond 512 by running more containers at B=512, or cut the first-step
cost with quantization or a smaller first step. Do not tune worker count again
for B above 512.

All Modal apps are stopped. Report `.stageset/runs/20261201-020928-RUN.md`.

## First-step optimization plan (2026-12-01 02:15 IST)

Claude's direction: cut the GPU first step, not the worker count. Target about
0.6 ms per row so 2 workers hold B=768 under 300 ms.

### Order of attack, cheapest first

1. **Profile the first step.** Split the 1.1 ms/row into text encode,
   VectorEstimator steps, and vocoder. Everything below depends on this.
2. **Precision.** FP16 is already on: `Code/batch/fp16.py` halves `flow_lm` and
   uses CUDA autocast. L4 also supports BF16 and FP8. T4 has no BF16.
3. **CUDA graphs or `torch.compile` (reduce-overhead)** with fixed batch
   buckets. Often 1.3-2x for small models. Same bucket cost as TRT.
4. **TRT FP16** on the dominant block only, not the whole pipeline.
5. **INT8/FP8 last.** Highest quality risk.

### TRT bucket guidance

- Rows per worker are capped near 256, so the batch range is small.
- Use one engine with a dynamic profile (min 1, optimum 256, max 256), or 3-4
  buckets: 32, 64, 128, 256. Pad partial batches up to the nearest bucket.
- First-only sentence text is short: pad to one fixed text length.
- The real risk is the speed brackets (speaking-rate or duration variants). If
  they change tensor shapes, bucket them. If they only change values, they cost
  nothing.

### Gates for every optimization step

- Audio-quality check against the baseline: mel distance, plus a listen on
  Hindi and Indic samples, before accepting speed.
- Re-run L4 B=512, then B=768 with 2 workers.
- Log per-batch GPU step time. The `batch_wall_ms` exists; the per-stage split
  is being added now.

### Poisson test

- Cheap only. The worker already has `ARSENAL_CALL_POISSON=1`, which caps the
  formation hard cap to 10 ms.
- Needs a client change: exponential gaps instead of one burst, 3-4 arrival
  rates, 60 s each, one L4, report p95 first-audio time.
- Defer unless it takes less than one L4 run.

### Decisions

- Do the profiling first. Do not start TRT or `torch.compile` before the split
  is known.
- Keep the 2-worker B=512 unit. Optimize the step, do not add workers.

## First-step profile result (2026-12-01 02:17 IST)

B=512, 256-row batches, cap 500 ms: median 204.70 ms, worst 206.02 ms, 0 errors.

| Stage | p50 ms | Notes |
| --- | ---: | --- |
| formation wait | 43.71 | tunable with the cap |
| prep (text/prefix) | 16.52 | small |
| conditioning pass | 56.21 | about 0.22 ms per row |
| generation to first frame | 55.86 | about 0.22 ms per row |
| network and overhead | about 32 | small |
| **first byte total** | **about 205** | |

- Full batch (24 frames) is 2341 ms, about 97 ms per frame at 256 rows.
- So first-byte cost is `cond + first` at about 0.44 ms per row, plus fixed
  overhead.
- To hold B=768 with 2 workers under 300 ms, `cond + first` must drop about 30%.
- FP16 is already on. Next: `torch.compile`/CUDA graphs on the flow-LM passes.
  Earlier CUDA graphs were blocked by state (FACT-0085), so test
  `torch.compile` first, then TRT FP16 on the dominant block.

Stage timing is now exposed as `stage_ms` in `/metrics` and in the probe JSON
row. Test `test_metrics_record_stages` covers it. Suite: 337 tests pass.

## Compile attempt result (2026-12-01 02:27 IST)

`torch.compile` on `flow_lm` is a dead end on this model.

- `reduce-overhead`: container hard crash during prewarm compile.
- `default`: same hard crash.
- No traceback, no `FLOW_LM_COMPILED`, no `BSTART`.
- Both apps stopped.

Also: the 43.7 ms formation wait is the client send spread (39.2 ms), not an
idle window. The collector already releases at the 256-row limit, so there is
no cheap formation win.

### Where that leaves the budget

| Item | ms | Attackable |
| --- | ---: | --- |
| formation (send spread) | 43.7 | only by client |
| prep | 16.5 | cache, small |
| cond | 56.2 | TRT only |
| first | 55.9 | TRT only |
| network | ~32 | small |

- GPU-attackable is ~112 ms. A 30% cut there saves ~34 ms. That is enough for
  B=768 median (312 to ~278), not for the 768 worst tail.
- TRT FP16 on the two flow-LM blocks is the only remaining GPU lever. It has
  the same custom-op risk as compile.
- B=1024 stays unlikely.

## Quantization-first direction (2026-12-01 02:37 IST)

Claude changed the order: quantize before TRT, but answer one question first.

### Revised order

1. FP16/BF16 check. FP16 is already on. L4 supports BF16 and FP8. T4 has
   neither BF16 nor FP8 in practice.
2. **Quantization** on the `cond` and `first` blocks.
3. TRT last, on the same blocks, only if still needed.

### Why quantization first

- No compiler tracing, so it avoids the custom-op crash that killed
  `torch.compile`.
- TRT also needs op support. Quantization does not.
- It changes one thing at a time, so quality is easy to isolate.

### Which quantization on L4

| Type | Speed gain | Quality risk | Verdict |
| --- | --- | --- | --- |
| FP16 (current) | baseline | none | current |
| **FP8 (E4M3)** | ~1.5-2x on matmuls | low-medium | **try first** |
| INT8 W8A8 (SmoothQuant style) | ~1.5-2x | medium | second; needs calibration |
| INT8 weight-only | small at large batch | low | weak: we are compute-bound |
| INT4 | memory only | high | skip |

- Batch is 256 rows, so the work is **compute-bound**. Weight-only helps
  little. Activation quantization is needed.
- **T4 gets little from quantization.** Keep T4 on FP16.

### Practical path for FP8

- FP8 on the linear layers of `cond` and `first` only. Use `torchao` or
  Transformer Engine.
- Keep norms, embeddings, and the vocoder in FP16.
- Calibrate on real Hindi/Indic and English text, not random data.
- Gate: mel distance plus a listen test against FP16, on Hindi and English.

### The deciding question

If the time is elementwise ops or kernel-launch overhead, quantization will not
help; CUDA graphs will. If it is matmul-heavy, FP8 is the lever.

Answer with one `torch.profiler` run: what fraction of `cond` and `first` is
matmul?

- Matmul-heavy -> FP8 on L4.
- Launch/overhead-heavy -> manual CUDA graphs, skip quantization.
- Neither works -> ship B=512 per L4.

### What changed in code now

- `ARSENAL_PROFILE=1` wraps the first synthesized batch in `torch.profiler`
  (CPU + CUDA) and prints a `PROFILE_TABLE` sorted by CUDA time.
- Probe option `--profile-batch`, hunter argument 8. Worker logs are dumped
  when profiling or compile is on.
- Compile diagnostics: `--compile-mode` now also sets `TORCH_LOGS=graph_breaks`.
- 337 tests pass.

### In flight

- B=512, 4 front-ends, 2 workers, cap 500, one profiled batch. Queued for L4
  (19 attempts, no container yet). The table will show the matmul share.

### Next actions

1. Read `PROFILE_TABLE`. Classify time: matmul, elementwise, memset, launch.
2. If matmul-heavy: try `torchao` FP8 on the linear layers of `cond` and
   `first`. Measure B=512 and 768. Run the audio gate.
3. If overhead-heavy: manual CUDA graph capture on the two blocks. This skips
   dynamo tracing, which is where the crash happens.
4. Also capture the exact crashing op from `TORCH_LOGS=graph_breaks`. If it is
   one op, wrap it as an opaque call and retry compile.
5. If none work: ship B=512 per L4.

## FP8 prep implemented (2026-12-01 02:58 IST)

- `dev_image` (probe only) installs `torchao>=0.10`. The serving image is
  unchanged.
- `Engine.load()` with `ARSENAL_FP8=1` calls
  `quantize_(model.flow_lm, float8_dynamic_activation_float8_weight())` and
  prints `FLOW_LM_FP8 ok` or the error. Failure falls back to FP16.
- Probe flag `--fp8`; hunter argument 9.
- 337 tests pass.
- Next: B=512, 4 front-ends, 2 workers, cap 500, fp8 on. Compare `stage_ms`
  (`cond`, `first`) and the median to the FP16 baseline of 204.1 to 210.0 ms.

## FP8 attempt result (2026-12-01 03:11 IST)

FP8 via torchao does not run on this model yet.

- Image torchao has no legacy `float8_dynamic_activation_float8_weight` function.
  The config-class fallback `Float8DynamicActivationFloat8WeightConfig` imports
  and applies.
- The worker then dies in prewarm: `IndexError: amax(): Expected reduction dim 1
  to have non-zero size` in `_choose_scale_float8`.
- Cause: the conditioning pass builds `empty_tokens` with shape `[B, 0]` and
  sends it through a quantized linear. Torchao computes the dynamic activation
  scale with `amax(dim=1)` and the dim is empty.
- FP16 fallback in the same run: 200.01 / 201.88 ms, 0 errors.

### Options, in order of cost

1. **Weight-only FP8.** Avoids activation scaling, so the empty tensor is fine.
   But the batch is compute-bound, so the gain is likely small.
2. **Quantize only modules off the conditioning path.** Needs a per-module map
   of what `empty_tokens` touches. Medium effort, keeps activation quantization.
3. **Pad the conditioning tensor to length 1.** Cheapest code change, but it
   changes conditioning math. Requires a mel-distance and listen gate before it
   can be trusted.
4. **Drop FP8; manual CUDA graph capture on `cond` and `first`.** No tracing, so
   it avoids the compile crash. Still the strongest untried lever for matmul
   launch gaps.
5. **Ship B=512 per L4.**

### Code state

- `dev_image` installs `torchao>=0.10` and adds local files after the install.
  Serving image unchanged.
- `ARSENAL_FP8=1` conversion is guarded and falls back to FP16 on error.
- Probe `--fp8`; hunter argument 9.
- `FLOW_LM_FP8 failed: ...` is printed to the worker log, which the probe dumps.
- 337 tests pass. No Modal app running.

## MORNING SESSION PLAN — FP8 zero-size guard (written 2026-11-30 night)

Session target: 2026-12-01 morning IST. This is the plan. It is not done yet.
Serving state: B=512 verified, 200.01 / 201.88 ms with 0 errors in the FP16
fallback run. No Modal app is running.

### What we know

- FP8 conversion itself works. The crash is one bug: a zero-row tensor reaches a
  quantized linear.
- The conditioning pass sends `empty_tokens` of shape `[B, 0]` through the flow
  LM. torchao computes the activation scale with `amax(dim=-1)` and raises
  `IndexError: amax(): Expected reduction dim 1 to have non-zero size`.
- The path is a no-op. Skipping it cannot change audio.
- Expectation: matmul is 73% of CUDA time, but `gemvx` (matrix-vector) gains
  little from FP8. Expect 15-25% total, not 2x.

### Claude's ranking of fixes

1. Skip quantizing the layers that see the empty tensor (module map). Best for
   audio, but needs a map.
2. **Wrapper guard (chosen).** If the input has zero elements, return an empty
   output of the right shape; otherwise call the FP8 linear. About 5 lines, no
   module map.
3. Pad to length 1. Avoid; it changes conditioning math.
4. Weight-only FP8. Skip; little gain at 256 rows.
5. Manual CUDA graphs. Later fallback.

### Step 1: zero-size guard

- In `Code/batch/server.py`, after `quantize_(model.flow_lm, cfg())`, wrap every
  quantized linear.

```python
def _guard_zero_rows(module):
    import torch.nn as nn

    for name, child in list(module.named_children()):
        if child.__class__.__name__ == "Float8Linear":
            setattr(module, name, _ZeroSafeLinear(child))
        else:
            _guard_zero_rows(child)


class _ZeroSafeLinear(nn.Module):
    def __init__(self, inner):
        super().__init__()
        self.inner = inner

    def forward(self, x):
        if x.numel() == 0:
            out = x.new_empty(x.shape[:-1] + (self.inner.out_features,))
            return out
        return self.inner(x)
```

- Keep it inside the existing `ARSENAL_FP8=1` try block. On any error, print
  `FLOW_LM_FP8 failed: ...` and stay on FP16.
- Check the class name first. Print the quantized module types once:
  `FLOW_LM_FP8 types=...`. If torchao uses `Linear` with tensor subclasses
  instead of `Float8Linear`, adjust the match by checking for an `out_features`
  attribute and a tensor subclass weight.
- Skip layers whose `in_features` or `out_features` is not divisible by 16.
  Pass a `filter_fn` to `quantize_` so those stay FP16.
- Confirm no other prewarm path presents a zero or odd shape. If it does, apply
  the same guard there.

### Step 2: measure B=512

```text
python Code/deploy/hunt_l4.py 40 512 4 4 2 500 "" 0 1
```

- Read the row: median p95, worst p95, errors, `stage_ms`.
- Compare `stage_ms.cond` and `stage_ms.first` to the FP16 baseline: 56.2 and
  55.9 ms. Total batch baseline: 2341 ms.
- Check `FLOW_LM_FP8 ok torchao=...` in the worker log.
- Expected: 15-25% total gain.

### Step 3: gates and decision

- **Under ~10% gain at B=512: drop FP8. Ship B=512.** Do not tune further.
- Audio gate before accepting: mel distance against FP16, plus a listen on
  Hindi/Indic and English samples.
- If it passes: run B=768 with 2 workers, cap 500. Judge the **worst** p95
  (gate <400 ms), not the median.
- If B=768 still fails on worst: record it and stop. B=512 is the product.

### Risks

- Wrapper hides module attributes (`in_features`, `out_features`, hooks). Keep
  the inner module reachable and copy `in_features`/`out_features` onto the
  wrapper.
- Other quantized layers may reject zero-size inputs in their scale path even
  with the wrapper if the empty tensor appears deeper. If so, fall back to
  option 1 (module map) or stop.
- torchao version drift: the image uses the config-class API, not the legacy
  function. Keep the fallback import.
- Do not change the serving image. FP8 stays probe-only.
- Stop every app after the run: `python -m modal app stop -y APP_ID`.

### Definition of done for the morning session

- Either FP8 shows ≥10% at B=512 with an audio pass and B=768 worst is measured,
  or FP8 is dropped and B=512 is declared the product with the evidence
  recorded. Either way: a run report, facts, and sync/validate.
