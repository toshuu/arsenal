---
type: MAINTENANCE
time: 2026-12-05T15:30:00+05:30
summary: dec5-sprint1 complete handoff: chronology, best config, gate numbers, remaining gaps, reproduce commands.
paths: Ideas/IDEA-0017-dec5-sprint1-mimi-decoder.md; Code/batch/p2_stream.py; Code/batch/p2_runtime.py; Code/batch/mimi_patch.py; Code/batch/server.py; Code/batch/ipc.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_dec5_probe.py; Code/tools/kaggle_t4_ws_load.py
related: IDEA-0017; FACT-0488; FACT-0489; FACT-0490; FACT-0491; FACT-0492; FACT-0493; FACT-0494; FACT-0495; FACT-0496; FACT-0497; FACT-0498; FACT-0499; FACT-0500; FACT-0501
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Single T4 only (owner). Split GPU is dropped.
- 8 kHz output is acceptable as a switchable option (`ARSENAL_EMIT_DIV=3`). Default stays 24 kHz. Bandwidth only.
- Gate shape: G-A ramp (pass/fail) + G-B cold burst (info only). Pre-established WS; no handshake or RTT in the TTFA clock.
- Modal defaults ON for the proven stack in `common_env`: `ARSENAL_P2_PIPE2`, `ARSENAL_P2_ADMIT_WORKER`, `ARSENAL_P2_STANDBY`, `ARSENAL_MIMI_COMPILE_BLOCKS`, `ARSENAL_P2_GC_OFF`, plus window, batch emit, fade mask, fast-first, sender thread via gate flags. Code-level defaults stay safe-off outside Modal.
- No commit. No push. No GPU container is running.

## Outcomes

### Chronology (run report per row)

| Run | What | Verdict | Key numbers |
| --- | --- | --- | --- |
| 20261205-120720 | P0 Mimi profile | PASS | decode 42.4 ms @200; transformer 25.2 (SDPA 17.1), conv 15.9 |
| 20261205-121504 | Window attempt 1 | FAIL (OOM in probe) | parity captured before OOM |
| 20261205-121557 | Window attempt 2 | PASS | decode 39.29 -> 25.85 ms; SNR 56.35 dB |
| 20261205-121758 | Gate attempt 1 | FAIL | 300 ms pre-submit wait active; TTFA p95 944 ms @200 |
| 20261205-122016 | Gate attempt 2 | FAIL | fast-first+sender: step 96.8 ms, TTFA p50 155 ms |
| 20261205-122306 | CUDA graph | FAIL (dropped) | replay 25.7 vs eager 25.85 ms; parity broke (test flaw: offset drift) |
| 20261205-125730 | Option B gate | FAIL (improved) | fade 26.2->0.12 ms, emit 33.7->20.1 ms, step 87.8 ms |
| 20261205-130512 | Pipe2 side-stream gate | FAIL | step 73.9 ms but TTFA p50 297 ms (install lag) |
| 20261205-131323 | Worker gate attempt 1 | FAIL (killed) | warmup 0/8; worker died silently (no device setup/guard) |
| 20261205-131717 | Worker attempt 2 | FAIL | step-loop GIL spin (203886 steps); prefix throws lost cohorts |
| 20261205-134224 | Worker gate | FAIL (host solved) | admit 54.4->4.25 ms; GPU total 71.5 ms p50 |
| 20261205-135208 | G-A ramp + chlast | FAIL | step p95 82.6 ms; chlast no gain (34.02 vs 33.7 ms) |
| 20261205-135934 | G-A hold metrics | FAIL | window ON verified; causes 90% late-step; clock 1440 MHz |
| 20261205-140519 | Slope sweep K=4 | FAIL | slope 0.25-0.28 ms/row; live caps ~110 (K=4 starves turnover) |
| 20261205-140910 | K=16 probe | FAIL | TTFA p95 1331->315 ms; GPU@200 est 95-102 ms (later refuted) |
| 20261205-141839 | Fixed-live probe | PASS | true GPU @200 live: cap256 44.4 / cap208 37.0 / cap200 36.3 ms |
| 20261205-142241 | Cap=200 gate | FAIL | step p95 175 ms (install spikes at higher live) |
| 20261205-150406 | Standby gate (best) | FAIL (closest) | step 61.8/76.0 ms, GPU 54.7/69.8, TTFA first 181/258 ms, duty pass |
| 20261205-152035 | Pre-send gate | FAIL (regressed) | step p95 157 ms; pre-send rejected, stays off |

Diagnostics without separate reports (folded into gate reports): kernel profile (attention + unfused elementwise dominate; `torch.compile` whole decoder fails `KeyError('decoder.model.0')`), compile A/B (Mimi resnet blocks -2.1 ms SNR 59.9 dB kept; flow FF slower rejected), worker/ensure/IPC diagnostics (standby verified standalone; two server bugs found: step-loop wait ignored worker-queued rows, `_synthesize_p2` referenced undefined `owners`).

### Best measured config (20261205-150406)

- Code: Mimi bounded K/V window (`ARSENAL_MIMI_ATTN_WINDOW`), persistent `_live_gpu` mask, device fade mask (`ARSENAL_P2_FADE_MASK`), GPU int16 batch emit + pinned double-buffer delivery thread (`ARSENAL_P2_BATCH_EMIT`, `ARSENAL_P2_PIPE2`), true admit worker thread K=16 with batched profile prefix (`ARSENAL_P2_ADMIT_WORKER`, `ARSENAL_P2_ADMIT_K=16`), standby continuation (`ARSENAL_P2_STANDBY`), Mimi resnet-block compile (`ARSENAL_MIMI_COMPILE_BLOCKS`), RoPE trig table cache (`p2_runtime`, `mimi_patch`), GC off + pin (`ARSENAL_P2_GC_OFF`), fast-first collector (`ARSENAL_WS_FAST_FIRST`), sender thread (`ARSENAL_P2_SENDER_THREAD`), exact-fit cap 200 (`ARSENAL_P2_CAP=200`).
- Gate G-A numbers: step p50 61.77 / p95 75.95 ms (pass), GPU total p50 54.69 / p95 69.83 ms (pass), TTFA first p50 181.4 ms (pass) / p95 258.0 ms (fail by 8 ms), hold duty 1.092 and 2731 frames/s (pass; duty >1 is a hold-window counting artifact), hold underruns 7603 frames (fail; 91% idle-gap at utterance starts), errors 0.
- Rejected: CUDA graphs (no gain), channels_last/cudnn benchmark (no gain), flow FF compile (slower), client pre-send (regresses), TensorRT/Triton install (never installed; expected gain small vs slope), LM K/V window (context is None; slice already END-bounded).

### Remaining gaps

1. Utterance-start idle underruns: first-frame latency ~181 ms p50 vs 80 ms client prebuffer. About 9 underrun frames per utterance start in this synthetic pacing model (client sends next text at playback end, think=0).
2. TTFA first p95 258 ms vs 250 ms line (8 ms over; run variance matters).
3. Standby seam audio parity vs fresh-prefix baseline is unverified. A listening gate is required before trusting standby audio quality.
4. Event-window GPU numbers in sustained runs include host lock-wait inflation. Pure compute (fixed-live probe) is 36-44 ms at 200 live.

## Follow-up

- Reproduce best gate: `python -m modal run Code/deploy/modal_t4_sustained.py::sustained --ns 200 --prebuffers 80 --duration-s 40 --frontends 1 --workers 1 --max-frames 24 --voice v1 --p2 1 --pacing always --always-think-s 0 --mimi-window 1 --fast-first 1 --sender-thread 1 --batch-emit 1 --fade-mask 1 --pipe2 1 --admit-worker 1 --ramp-per-s 15 --p2-cap 200 --mimi-compile 1 --gc-off 1 --standby 1`
- Next options: (A) first-chunk fast path for utterance starts, (B) ceiling sweep 160/180/200 with the best config + G8 shed at measured ceiling, (C) listening gate for standby seams.
- GPU rules stay: CPU first, one container, poll at most 20 s, hard timeout, kill and verify empty.
