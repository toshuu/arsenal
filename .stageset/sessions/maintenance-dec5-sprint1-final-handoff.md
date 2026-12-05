---
type: MAINTENANCE
time: 2026-12-05T16:41:54+05:30
summary: Final dec5-sprint1 handoff: full chronology, best config, gate verdicts, rejected levers, remaining gaps, reproduce commands.
paths: Ideas/IDEA-0017-dec5-sprint1-mimi-decoder.md; claude-situation-explain-mimi-dec5sprint1.md; Code/batch/p2_stream.py; Code/batch/p2_runtime.py; Code/batch/mimi_patch.py; Code/batch/server.py; Code/batch/ipc.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_dec5_probe.py; Code/tools/kaggle_t4_ws_load.py; outputs/standby_vs_fresh; outputs/standby_vs_fresh_cpu
related: IDEA-0017; FACT-0488; FACT-0489; FACT-0490; FACT-0491; FACT-0492; FACT-0493; FACT-0494; FACT-0495; FACT-0496; FACT-0497; FACT-0498; FACT-0499; FACT-0500; FACT-0501; FACT-0502; FACT-0503; FACT-0504; FACT-0505; FACT-0506; FACT-0507
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Single T4 only (owner). Split GPU is dropped. Original ask allowed split; later owner instruction overrides.
- 8 kHz output acceptable as switchable (`ARSENAL_EMIT_DIV=3` boxcar decimation in both emit paths). Default 1 (24 kHz). Bandwidth only; no GPU gain.
- Gate shape: G-A ramp (10-20 streams/s to 200, then hold) is pass/fail. G-B cold burst is info only. Pre-established WS; no handshake/RTT in TTFA.
- Quality gate: strict parity vs production FP16 floor (SNR/LSD), no listening regression. Owner listening PASS on CPU temp=0.3 standby pairs (FACT-0506).
- Modal ship defaults ON in `common_env`: pipe2, admit worker, standby, Mimi compile blocks, GC off, EOS grace 12, cap 200, fast-first, sender thread, frame group 1, cohort 80/16, K=16. Code-level defaults stay safe-off outside Modal except proven pure optimizations (batch emit, fade mask default on in code).
- No commit. No push. No GPU container is running.

## Outcomes

### Chronology (one row per GPU run with a report)

| Run | What | Verdict | Key numbers |
| --- | --- | --- | --- |
| 20261205-120720 | P0 Mimi profile | PASS | decode @200 = 42.4 ms; transformer 25.2 (SDPA 17.1), conv 15.9 |
| 20261205-121504 | Window attempt 1 | FAIL (probe OOM) | parity captured pre-OOM |
| 20261205-121557 | Bounded window | PASS | 39.29 -> 25.85 ms; SNR 56.35 dB |
| 20261205-121758 | Gate 1 | FAIL | 300 ms pre-submit wait active; TTFA p95 944 ms |
| 20261205-122016 | Gate 2 | FAIL | fast-first+sender: step 96.8 ms @200 |
| 20261205-122306 | CUDA graph | FAIL (dropped) | replay = eager; parity broke (offset drift in test) |
| 20261205-125730 | Option B (batch emit + fade mask) | FAIL (improved) | fade 26.2->0.12 ms, emit 33.7->20.1 ms, step 87.8 ms |
| 20261205-130512 | Pipe2 side-stream admit | FAIL | step 73.9 ms but TTFA p50 297 ms (install lag) |
| 20261205-131323 | Worker gate 1 | FAIL (killed) | warmup 0/8; worker died silently (no device setup) |
| 20261205-131717 | Worker attempt 2 | FAIL | step-loop GIL spin (203886 steps); prefix throws lost cohorts |
| 20261205-134224 | Worker gate | FAIL (host solved) | admit 54.4->4.25 ms; GPU total 71.5 ms p50 |
| 20261205-135208 | G-A ramp + chlast | FAIL | step p95 82.6 ms; chlast 34.02 vs 33.7 ms (no gain) |
| 20261205-135934 | G-A hold metrics | FAIL | window ON verified; causes 90% late-step then |
| 20261205-140519 | Slope sweep K=4 | FAIL | slope 0.25-0.28 ms/row; live caps ~110 (K=4 starves) |
| 20261205-140910 | K=16 probe | FAIL | TTFA p95 1331->315 ms; slope est. later refuted |
| 20261205-141839 | Fixed-live probe | PASS | true GPU @200 live: cap256 44.4 / cap208 37.0 / cap200 36.3 ms |
| 20261205-142241 | Cap=200 gate | FAIL | step p95 175 ms (install spikes at higher live) |
| 20261205-150406 | Standby gate (best) | FAIL (closest) | step 61.8/76.0 ms, GPU 54.7/69.8, TTFA 181/258 ms, duty pass |
| 20261205-152035 | Pre-send 0.35 s | FAIL (regressed) | step p95 157 ms; rejected |
| 20261205-153721 | Priority lane A/B | FAIL (neutral) | TTFA p95 255.7 vs 258.0 ms off; lane kept off by default |
| 20261205-163121 | Voice-cache gate | FAIL (no gain) | d_prefix 98.4 vs 94.9 ms; rejected |

Diagnostics without separate reports (folded into gate reports above): kernel profile (attention + unfused elementwise dominate; whole-decoder compile `KeyError`), compile A/B (Mimi blocks -2.1 ms SNR 59.9 dB kept; flow FF slower rejected), worker/ensure/IPC diagnostics (standby verified standalone; two server bugs found and fixed), listening WAV generations (GPU temp=0 artifact diagnosed; CPU temp=0.3 pairs owner-passed).

### Best measured config (standby gate, 20261205-150406)

Flags: `--mimi-window 1 --fast-first 1 --sender-thread 1 --batch-emit 1 --fade-mask 1 --pipe2 1 --admit-worker 1 --ramp-per-s 15 --p2-cap 200 --mimi-compile 1 --gc-off 1 --standby 1` (plus EOS grace 12 added later; code/env default now 12).

| Metric | Best gate | Line | Verdict |
| --- | --- | --- | --- |
| Step p50 / p95 | 61.77 / 75.95 ms | < 80 ms | PASS |
| GPU total p50 / p95 | 54.69 / 69.83 ms | <= 65 / 78 ms | PASS |
| TTFA first p50 | 181.4 ms | <= 250 ms | PASS |
| TTFA first p95 | 258.0 ms | <= 250 ms | FAIL by 8 ms |
| Hold duty / frames/s | 1.092 / 2731 | >= 0.98 / >= 2500 | PASS (>1 duty is counting artifact) |
| Hold underruns | 7603 frames | 0 | FAIL (91% idle at utterance starts) |
| Errors | 0 | 0 | PASS |

### Bugs found and fixed during the sprint

1. Step-loop GIL spin when the admit worker owns pending rows (idle sleep + wait condition includes `_adm_queued`/`_adm_cur`).
2. `_synthesize_p2` referenced undefined `owners` for stream keys (explicit `stream_keys`/`first_chunks` plumbing fixed it).
3. IPC worker converted int16 batch-emit frames through float (saturation). Int16 passthrough added in `ipc.py` and server pcm helpers.
4. Mid-word EOS truncation in FP16 batched generation (both modes). EOS grace frames (default 12) fix joins; owner listening PASS on CPU temp=0.3 pairs.

## Follow-up

- Owner choice stands: ship best config with honest residuals, or fund utterance-start latency work (first-frame path) for a strict zero-gap pass under think=0 pacing.
- Soak (3x10 min) was skipped by owner decision; readings already captured cover step/GPU/TTFA distributions.
- Remaining levers not done, with reasons: TensorRT (small gain vs stateful export effort), INT8 convs (calibration/parity risk), KV ring buffer (1-3 ms est.), mid-step installs (complexity), true 8 kHz head (needs training; decimation shipped instead).
- FACT-0503 grace=6 sufficiency text is superseded by FACT-0504/0505 (grace=12 at production temp is the verified fix). FACT order in file is non-monotonic around 0502-0504 from appends; IDs are unique.
- No GPU container is running. No commit or push made.
