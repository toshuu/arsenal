---
type: CODING
time: 2026-12-03T14:52:00+05:30
summary: Run the T4 lane-split A/B in one container, find and fix the single-socket probe defect that starved worker 1, and show that lane cuts TTFA 3.3x but nearly triples frame loss per turn.
paths: Code/deploy/modal_t4_sustained.py; Code/deploy/hunt_t4.py; .stageset/facts.md; .stageset/runs/20261203-085836-RUN.md
related: FACT-0372; FACT-0373; FACT-0374; 20261203-085836-RUN
commit: -
remote: -
branch: -
---

# 3 Dec 2026: T4 lane-split A/B

## What changed

- `modal_t4_sustained.py`: new `_run_matrix` helper, `sustained_ab` (plain then
  lane, one container), `sustained_sweep` (max_frames sweep, plain route).
  The client script now records `worker_busy_pct` per cell from
  `/proc/<pid>/stat` around each cell.
- `hunt_t4.py`: new `--entry` flag, so the hunter can drive either function.

## Defect found

The probe set only `ARSENAL_WORKER_SOCK` (one socket) per frontend. Worker 1
was idle (0.9% and 0.2% busy), and lane routing never engaged. `server.py`
needs `ARSENAL_WORKER_SOCKS` with more than one item to build a
`RemoteWorkerPool`. Fix: set the plural list for every frontend. Verified:
plain worker busy 86.1/81.7%.

## Result (n=14, N=64, p500, MF=24, 1FE+2W, 10 s, 0 errors)

| cell  | TTFA p50 | TTFA p95 | batch wait p50 | underrun frames | frames/utt |
| ----- | -------- | -------- | -------------- | --------------- | ---------- |
| plain | 1097.1   | 1805.2   | 1057.4         | 2118            | 10.4       |
| lane  | 333.8    | 741.2    | 317.8          | 3974            | 32.6       |

Lane lowers first-byte time and raises audio loss. It is not a clean win. The
next step is the frame-cap sweep at 16/24/32, plain route.

## Open risk

The lane join has no WAV parity or join-jump check yet. Do not default it on.
