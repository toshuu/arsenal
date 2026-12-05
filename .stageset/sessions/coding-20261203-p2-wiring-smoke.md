---
type: CODING
time: 2026-12-03T20:00:00+05:30
summary: Wire P2 serving through ws_split_probe (p2 param + ARSENAL_P2 env inject), fix relay signature bug (_synthesize_p2 make_chunk now calls on_chunk(row, frame, elapsed)), add host admission stamps (t_admit/t_first_frame/t_first_blob/t_first_byte/admit-to-*) to server + load client + sustained whitelist, and run step56/step56b P2 sustained smoke (0 errors/underruns, ttfa_steady_p50 ~969 ms, admission ~877 ms; new stamp keys still null -> plumbing not yet confirmed).
paths: Code/deploy/modal_split_probe.py; Code/batch/server.py; Code/tools/kaggle_t4_ws_load.py; Code/deploy/modal_t4_sustained.py; SUMMARY-FOR-CLAUDE.md; .stageset/facts.md
related: FACT-NOTE; FACT-0445; FACT-0446; FACT-0447; FACT-0448
commit: -
remote: -
branch: -
---

# 3 Dec 2026: P2 serving wiring fixed, host admission stamps added

## P2 serving wire (step4)

- `Code/deploy/modal_split_probe.py::ws_split_probe` gained `p2: int = 0`. When
  set, injects `ARSENAL_P2=1`, `ARSENAL_P2_CAP=256`,
  `ARSENAL_P2_COHORT_CAP_MS=80`, `ARSENAL_P2_COHORT_MAX=16`, `ARSENAL_ND_LAG=0`.
- Bug found+fixed: `Code/batch/server.py` `_synthesize_p2` make_chunk called
  `on_chunk(frame, elapsed)`; batch relay expects `on_chunk(row, frame, elapsed)`,
  so every P2 stream died with `P2_STEP_ERROR TypeError(...missing
  'elapsed')`. Fixed to `on_chunk(row, frame, elapsed)`.
- Runs: ws_split_probe split_frontends=2 gpu_workers=1 batches=1 p2=1
  formation=prod -> post-fix SMOKE rc=0 errors=0 (pre-fix errors=1 with the
  TypeError). b=1 p95 send_to_first_byte ~2029 ms (~24-frame first blob,
  ~1.92 s audio), batch_wait ~0.5-0.9 s, vram ~13.2 GB, ok=true.

## Host admission stamps (steps 5/6)

- Server `Code/batch/server.py`: `_mark_blob` sets `job.t["first_blob_ready"]`
  when samples >= first_frames*1920; called from `_send_pcm`/`_drain_frames`.
  Inline `chunk_timing` now sent after `chunk_done` in the chunk loop
  (t_admit_ns/t_first_frame_ns/t_first_blob_ready_ns/t_first_byte_sent_ns,
  admit_to_*_ms, batch_wait_ms + index).
- Client `Code/tools/kaggle_t4_ws_load.py` `read_utterance`: appends ALL
  chunk_timing (removed batch_wait_ms filter), computes adm_all/adm_cont from
  t_first_frame - t_admit, sets `t_first_byte_at_client_ns` (idx==0) and
  `admit_to_client_byte_ms`.
- `Code/deploy/modal_t4_sustained.py`: `p2` param injects ARSENAL_P2=1/CAP=256/
  COHORT_CAP_MS=80/COHORT_MAX=16; SUSTAINED whitelist extended with new stamp keys.

## Step56 / step56b GPU results

- P2 path healthy: 0 errors, 0 underruns, duty 0.38, frames/s 76.8 (n=16 cell),
  ttfa_steady_p50 ~969 ms, batch_wait/admission_p50 ~877 ms, adm_first_p50 ~479 ms.
- New stamp keys surfaced null and `stamp_samples`=0 -> client/server stamp
  plumbing NOT yet confirmed in-flight; adm_cont still null (likely turns emit no
  continuation chunks, or event delivery gap).

## Open items / blockers

- P2 row0 parity FAIL (-4.5 dB vs prod first 4 frames).
- Churn step p95 88-91 ms > 80 ms budget (admission cost) at cohort 80.
- T_cap >31 s policy not implemented.
- adm_cont unmeasurable (null).
- syncs/step for P2 churn not measured.

All apps stopped, 0 live containers, no commit.
