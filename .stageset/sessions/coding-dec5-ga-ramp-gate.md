---
type: CODING
time: 2026-12-05T13:54:36+05:30
summary: G-A ramp gate done. Step p95 82.6 ms, GPU flow 36 + Mimi 34 ms. Gate still fails on underruns and duty. GPU clean.
paths: Code/tools/kaggle_t4_ws_load.py; Code/batch/p2_stream.py; Code/batch/server.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py
related: IDEA-0017; 20261205-135208-RUN; FACT-0493
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Gate definition adopted: G-A ramp is pass/fail; G-B cold burst is info only. Pre-established WS is assumed; handshake and RTT are excluded.
- `ARSENAL_MIMI_CHLAST` stays default off. No measurable Mimi gain.
- Admit K default is now 4 in code and `common_env`.
- LM bounded window is rejected with evidence: flow context is None and the P2 slice is END-bounded. Windowing would change output.
- Worker admit and pipe2 stay default off pending TTFA/steady confirmation. Batch emit, fade mask and Mimi window stay default on.

## Outcomes

- Ramp support added to the load client (`--ramp-per-s`) and harness (`ramp_per_s`).
- Prefill GPU events added. Null for v1 profile (voice None; per-row prefix on step thread).
- G-A at N=200: step p50 72.3 / p95 82.6 ms; GPU flow 36.1 + Mimi 34.0 = 69.8 ms p50. First TTFA p50 252.7 ms.
- Underruns persist (38001). Duty 0.621 includes ramp-up. Gate FAIL.

## Follow-up

- Options in order: torch.compile Mimi conv stack; next-sentence lookahead (standby continuation); ceiling-N ramp sweep (160/180/200) with G8 shed policy at the measured ceiling.
- Confirm whether G-A duty/frames-per-second should exclude the ramp window. Current harness numbers include it.
- No GPU container is running.
