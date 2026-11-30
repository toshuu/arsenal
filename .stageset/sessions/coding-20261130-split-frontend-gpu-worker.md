---
type: CODING
time: "2026-12-01T00:43:06+05:30"
summary: Build the 2 front-end plus 1 shared GPU worker split, fix IPC message and chunk_done defects, and test on Modal L4.
paths: Code/batch/ipc.py; Code/batch/server.py; Code/batch/worker_service.py; Code/deploy/modal_app_l4.py; Code/tests/test_ipc_split.py; .stageset/runs/20261201-004846-RUN.md
related: FACT-0259; FACT-0260; FACT-0261; 20261201-004846-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Do not use plain `uvicorn --workers N`. Each worker has its own batch worker and
  splits the burst.
- Use 2 WebSocket front-end processes and 1 shared GPU batch worker.
- Use one persistent Unix socket for each front-end. Multiplex jobs by integer id.
- Send int16 PCM back from the GPU worker: first frame alone, then groups of
  `ARSENAL_IPC_FRAME_GROUP` frames.
- Pin cores: GPU worker, each front-end, and the probe client get separate core
  sets. The probe client gets its own share.
- Keep the single-process path as the default.

## Outcomes

- `Code/batch/ipc.py` was replaced. It had one thread and one socket for each
  job. It now has one socket and one reader thread for each front-end.
- The GPU worker now converts each frame to int16 once. The front-end forwards
  the bytes. There is no second float conversion.
- `/metrics` on a front-end merges local `ws_*` timings with GPU worker metrics.
- `/debug/reset` also resets the shared GPU worker metrics.
- `Settings.from_env` is shared by `create_app` and `worker_service`.
- Two defects were found:
  - `threading.Lock | None` failed on the container Python. Fixed with
    `from __future__ import annotations`.
  - A call start sent a control reply with `id: null`, and the reader called
    `int(None)`. That dropped the link. Fixed.
  - The split path did not send `chunk_done`. The probe waited 180 s for each
    burst. Fixed, with a regression test.
- Local suite: 335 tests pass, including 2 new IPC tests.

## Follow-up

- First L4 split run (`.stageset/runs/20261201-005553-RUN.md`) reached
  `READY split=2` but no burst result arrived after 75 s. The container stayed
  alive. The stall point is not known. The run was stopped.
- The probe now prints a B=1 `SMOKE` result and each `BSTART`. The split client
  timeout is 30 s. Run it and read `SMOKE rc=` first.
- `Code/deploy/hunt_l4.py` is a local helper. It retries the L4 probe every 5 s
  and stops every other L4 app when one gets a container. It writes the winner
  app id to `/tmp/l4_winner`. Start it with:
  `setsid nohup python Code/deploy/hunt_l4.py 40 > /tmp/l4_hunt.log 2>&1 &`
- After a run: `python -m modal app list` and stop every L4 app.
- Do not rerun `--workers N`.
