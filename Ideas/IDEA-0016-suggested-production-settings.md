---
id: IDEA-0016
title: Suggested production settings for AI voice calling
status: DECIDED
priority: P0
created_at: "2026-11-30T16:20:00+05:30"
updated_at: "2026-11-30T16:20:00+05:30"
created_in: .stageset/sessions/coding-20261130-production-settings-a10.md
updated_in: .stageset/sessions/coding-20261130-production-settings-a10.md
related_ideas: [IDEA-0015]
related_skeletons: []
---

# Suggested production settings for AI voice calling

## Summary

This is the best production candidate from the 30 Nov T4 evidence and the later
hardening work. It is not yet proven on current code across GPUs. It must be
measured on T4 and A10 with the same settings before a serving decision.

The target is high reliability at the highest safe batch size, not only the
best median p95. Voice calls need low first-chunk latency and a bounded tail.

## Decisions

| Setting | Value | Reason |
| --- | --- | --- |
| Stream mode | `sentence` | Lower first-frame time than `utterance`. |
| First chunk | `24` frames | Best 30 Nov sentence-tier result. |
| Voice | profile `v1`, 4.0 s conditioning | Accepted voice path and lower TTFA. |
| Max tokens | `120` | Matches accepted hybrid builds. |
| Max frames | `192` | Current serving cap. |
| Call-first quiet | `50` ms | Forms batches quickly after a short quiet. |
| Call-first hard cap | `300` ms | Bounds first-chunk wait. |
| Call-first grace | `20` ms | Absorbs late arrivals without long delay. |
| Call-first buckets | `1` | Keeps frame-class bucketing on. |
| Call-first max batch | `640` | No avoidable batch ceiling. |
| Call-first sub-batch | `640` | Matches the measured formation path. |
| Batch window | `150` ms | Current normal-job collection window. |
| Max queue / rows | `4096` / `640` | Existing bounded admission. |
| Chunk threads | `64` | Restored to the 30 Nov working value; 8 starved job submission. |
| Prewarm | `1`, B=`192` | Removes cold-start cost. |
| Serving debug | `0` | No debug routes in production. |
| Timeline | `0` | No timeline overhead in production. |
| Containers | min `0`, max `1` | Serverless wake with one container only. |
| Shutdown drain | `20` s | Completes active work before GPU stop. |

## Operating point

- Target B: `160`.
- Hard ceiling until matched retest: `192`.
- Select max B only when worst p95 is at or below `250` ms and errors are `0`.
- Break ties by lowest median p95.

Do not use the diagnostic quiet/hard/grace `0` settings in production. They
switch to the generic collector and add first-chunk wait.

## Probe rules

- Probe may use `ARSENAL_DEBUG=1` for `/metrics` and `/debug/drain`.
- Serving must use `ARSENAL_DEBUG=0`.
- Use 2 warmups and 4 measured reps with the first-sound clock.
- Use the same B grid: 64, 96, 128, 160, 192, 224, 256, 288, 320.
- Stop the GPU immediately after the probe result.

## Bottleneck notes

- FACT-0041 and FACT-0063: steady frame cost is about 60% Mimi decode, about
  13 ms flow, about 26-32 ms Mimi, and 8-10 ms Python/EOS/compaction.
- FACT-0065: VRAM has headroom; voice state is only 1.2 MB. Memory is not the
  primary limit at the current operating point.
- FACT-0068 and FACT-0080: decoder cache grows with `max_frames`; the decoder
  only needs a 250-frame context, so the current allocation is inefficient.
- FACT-0230 and FACT-0231: batch formation changes tail latency more than the
  GPU model path.
- A10 and L4 probes: high B fails through queue wait and small effective
  batches before GPU throughput is the limit.

Working hypothesis: the main production bottleneck is serving-layer batch
formation and job admission, then Mimi decode. It is not voice-state memory or
model weight size.

## Blocker

The matched T4 control did not pass. Current hardened code gave B=96 median
p95 685.72 ms with GPU utilisation averaging 7.6%. Several fixes did not
restore the 30 Nov baseline. See FACT-0240 and `20261130-172456-RUN`.
Do not use these settings as proven until the regression is fixed.

## Acceptance criteria

- Matched T4 and A10 runs use these settings and current code.
- Chosen B has 0 errors and worst p95 at or below 250 ms.
- A10 GPU is stopped after the run.

## Related files

- `Code/batch/server.py`
- `Code/deploy/modal_common.py`
- `Code/deploy/modal_app.py`
- `Code/deploy/modal_app_l4.py`
- `Code/deploy/modal_app_a10.py`
