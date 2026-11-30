# L4 split serving test: how to use it

## What it tests

The split serving design:

- 2 WebSocket front-end processes. Each has its own uvicorn worker and event loop.
- 1 shared GPU batch worker process.
- One persistent Unix socket for each front-end. Jobs use integer ids.
- The GPU worker sends int16 PCM back: first frame alone, then groups of
  `ARSENAL_IPC_FRAME_GROUP` frames.
- Cores are pinned: GPU worker, each front-end, and the probe client get
  separate core sets.

The metric is TTFA: the time from the client text send to the first audio byte.

## Files

| File | Role |
| --- | --- |
| `Code/deploy/modal_app_l4.py` | L4 app. `ws_gate_probe` starts the stack and runs the bursts. |
| `Code/probes/ws_burst_gate_client.py` | Burst client. Opens B sockets, sends `start`, then one burst of `text`. |
| `Code/batch/ipc.py` | Front-end to GPU worker protocol. |
| `Code/batch/worker_service.py` | GPU worker entry point. |
| `Code/batch/server.py` | HTTP and WebSocket server. Remote path starts at `ARSENAL_WORKER_SOCK`. |
| `Code/deploy/hunt_l4.py` | Local helper. Retries L4 every 5 s and keeps the first container. |
| `.stageset/runs/` | One run report for each probe. |
| `.stageset/facts.md` | Verified facts only. |

## Run it

### 1. Get an L4 container

L4 capacity is often queued. The hunter retries every 5 s.

```bash
cd /kaggle/working/arsenal
rm -f /tmp/l4_try_*.log /tmp/l4_winner
setsid nohup python Code/deploy/hunt_l4.py 40 > /tmp/l4_hunt.log 2>&1 &
```

It writes the winning app id to `/tmp/l4_winner`. It stops every other L4 app
when it gets a container. The winning probe log is the `/tmp/l4_try_N.log` file
that contains the winner id.

### 2. Or run one probe directly

```bash
python -m modal run Code/deploy/modal_app_l4.py::ws_gate_probe \
  --batches 512,768,1024 --split-frontends 2 --no-control --formation fast
```

Options:

| Option | Meaning |
| --- | --- |
| `--batches 1,2,8,512` | Burst sizes. Always start with `1,2,8` after a code change. |
| `--split-frontends 2` | Use the split design. `0` uses one process. |
| `--frame-group N` | WebSocket group and IPC group. Default 4. |
| `--no-control` | Skip `chunk_start` and `utterance_done`. `chunk_done` is always sent. |
| `--formation fast` | First-call formation: 20 ms quiet, 150 ms hard cap. |

### 3. Stop every app

```bash
python -m modal app list
python -m modal app stop -y <app-id>
```

## Read the output

The probe prints these lines:

```text
ENVDIAG {... "server_sha": "...", "split_frontends": 2}
READY split=2 bases=["http://127.0.0.1:8081", "http://127.0.0.1:8082"]
SMOKE rc=0 out={"b": 1, "p95": 814.0, "errors": 0}
BSTART 512
{"b": 512, "p50": ..., "median_p95": ..., "p95": ..., "errors": 0, ...}
```

`SMOKE` is a B=1 call on front-end 0. If it fails, the stack is broken. Stop and
read the error text. If `SMOKE` passes but `BSTART` has no row, the burst is
stalled or slow.

Each row has these fields:

| Field | Meaning |
| --- | --- |
| `median_p95` | Median of the per-burst p95 values. Use this for the gate. |
| `p95` | Worst p95 across bursts. |
| `errors` | Must be 0. |
| `send_to_recv_p95` | Server receive spread. Target under about 40 ms. |
| `send_spread` | Client send spread. |
| `tl_submit_to_batch_p95` | Queue and formation before the GPU starts. |
| `batch_p50`, `batch_p95` | Rows per GPU batch. |
| `batch_wait_p95` | Wait in the batch queue. |
| `prep_norm_p95`, `prep_chunk_p95` | Text prep cost. |
| `gpu_samples` | Utilisation, clock, and power summary. |
| `parts` | Per-front-end sub-burst results. |

For the split path, `send_to_recv_p95` is the maximum p95 across the two
front-ends. `ws_*` metrics come from the front-end. Batch metrics come from the
GPU worker.

## Success checks

- B=512 `median_p95` under 300 ms.
- `send_to_recv_p95` under about 40 ms.
- `errors` is 0.
- `batch_p50` near B, not a small fraction.

## Diagnose a missing row

1. Check `SMOKE rc=`.
2. Check the last `BSTART`. No row after 3 min means a stall.
3. The probe reads results from `/tmp/ws_gate_results.json`. If it is missing,
   the returned JSON has `run_log`, `worker_log`, and `frontend_logs`.
4. In the container, the logs are:
   `/tmp/ws_gate_worker.log`, `/tmp/ws_gate_fe0.log`, `/tmp/ws_gate_fe1.log`,
   `/tmp/ws_gate_run.log`.
5. To see them from the local machine, run the probe and read its final JSON.

Known failure from 2026-12-01: `READY split=2`, `SMOKE rc=0` at 814 ms, then no
B=512 row. See `.stageset/runs/20261201-005553-RUN.md`.

## Small-B rule

Always test `1,2,8` before `512`. A B=1 failure is a protocol or IPC bug. A B=1
success with a B=512 stall is a queue, concurrency, or backpressure bug.

## Record the result

Use StageSet:

```bash
python scripts/stageset-status.py --new-run-id
```

Write the report in `.stageset/runs/<id>.md`, then delete the `.reserve` file.
Add a fact only after a PASS run. Run `--sync` and `--validate`.

## Workers, caps, and metric reset (2026-12-01)

New options:

| Option | Meaning |
| --- | --- |
| `--gpu-workers N` | Start N GPU worker services, each with its own model copy. Front-ends select a worker in round-robin. |
| `--hard-cap-ms N` | Set `ARSENAL_CALL_FIRST_HARD_CAP_MS` in the probe. Use 500 for B>=768. |

`hunt_l4.py` argument order:

```text
python Code/deploy/hunt_l4.py ATTEMPTS BATCHES FRONTENDS FRAME_GROUP WORKERS HARD_CAP
```

Example for B=768 and 1024 with 3 workers:

```text
python Code/deploy/hunt_l4.py 40 768,1024 4 4 3 500
```

The client resets server metrics after warmups (`--reset-url`). `Metrics.reset()`
now clears the `ws_*` lists, so `send_to_recv_p95` is a repeat-only value.

Measured bound: first audio byte grows about 1.1 ms per row in a worker batch.

| Rows per worker | First-byte median |
| ---: | ---: |
| 256 | about 196 ms |
| 384 | about 312 ms |
| 512 | about 440 ms |

Keep rows per worker at or below about 256 for a sub-300 ms median. The GPU is
the limit: 64.7% average and 100% max, at about 70 W of 72 W.
