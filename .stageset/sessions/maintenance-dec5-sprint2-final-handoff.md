---
type: MAINTENANCE
time: 2026-12-05T19:35:00+05:30
summary: Final dec5-sprint2 handoff: ceiling sweep verdicts, sharding ship config, rejected levers, remaining strict-gate residuals.
paths: Ideas/IDEA-0018-dec5-sprint2-capacity.md; claude-update-dec5s1.md
related: IDEA-0018; IDEA-0017; FACT-0512; FACT-0513; FACT-0514; FACT-0515; FACT-0516
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Ship config (defaults on in `common_env`): 2 worker processes x cap=100 on one T4, priority prefix stream, standby continuation, Mimi ring 272, resnet-block compile, EOS grace 12, GC off, window/batch-emit/fade-mask/fast-first/sender thread, frame group 1, cohort 80/16. Modal app already spawns 2 workers by default.
- Rejected after measurement: async EOS (step p95 worse, delayed frees), fast lane (both buggy first run and fixed rerun regress step/gaps), client pre-send 0.1 s and 0.35 s (no improvement / regression), voice cache (no gain), first-priority lane at 1x200 (neutral; priority *stream* is the kept variant inside sharding), INT8 (SNR 12-15 dB dynamic; weight-only saves ~1-3 ms), TRT (untested; entry condition not met — sharded 256 passes step, fails TTFA only).
- No distillation, no BPO cache, no split GPU, no soak (owner skipped; readings exist). No commit or push made.

## Outcomes

### Ceiling sweep (think=0, prebuffer 80 ms, ramped)

| Streams | Step p50/p95 | TTFA first p50/p95 | Hold gaps (b)+(c) | Verdict |
| --- | --- | --- | --- | --- |
| 200 (2x100 + priority) | 49.0 / 59.7 ms | 172.5 / 224.2 ms | 11 frames | Best synthetic config |
| 200 (2x100 + priority, realistic pacing) | 46.6 / 55.3 ms | 171.6 / 219.2 ms | **0 frames** | PASS under realistic pacing |
| 224 (2x112) | 50.7 / 60.5 ms | 191.0 / 238.4 ms | 53 frames | Passes step+TTFA |
| 256 (2x128) | 54.4 / 64.0 ms | 227.7 / 273.3 ms | 24 frames | Fails TTFA p95 only |
| 300 (3x100, ring on) | 63.5 / 76.9 ms | (p95 370.1 ms) | 4777 frames | Fails TTFA+gaps; allocates with ring |
| 320 (1x320) | — | — | — | OOM at init (pre-ring layout) |

### Bugs found and fixed in sprint 2

1. Step-loop wait ignored worker-queued rows (deadlock by condition) — wait condition now includes `_adm_queued`/`_adm_cur`.
2. `_synthesize_p2` referenced undefined `owners` for stream keys — explicit `stream_keys`/`first_chunks` plumbing.
3. Fast-lane slice guard checked cache dim 0 instead of dim 1 (aliased full cache). Fixed; fixed rerun still regresses and is rejected.
4. `_ensure_state` race (second thread proceeding mid-init, `_adm_ready_q` None) — init lock + inline-admit fallback.
5. IPC worker converted int16 batch-emit frames through float (saturation). Int16 passthrough added.

## Follow-up

- Owner choice stands: ship best config with documented residuals (strict think=0: 11 gap frames/40 s, TTFA p95 224 ms at 200 sharded), or fund first-frame latency work for a strict zero.
- If >256 is ever required: memory shrink is done (ring); next wall is TTFA queueing at 256+ and step p95 thermal drift. TRT/INT8 remain parked per FACT-0513/0516.
- No GPU container is running.
