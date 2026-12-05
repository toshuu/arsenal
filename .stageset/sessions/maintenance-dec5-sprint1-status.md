---
type: MAINTENANCE
time: 2026-12-05T12:52:00+05:30
summary: dec5-sprint1 status: Mimi attention window implemented and measured; full 200-stream gate still fails; CUDA graph dropped.
paths: Ideas/IDEA-0017-dec5-sprint1-mimi-decoder.md; Code/batch/mimi_patch.py; Code/batch/p2_stream.py; Code/deploy/modal_common.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_dec5_probe.py
related: IDEA-0017; 20261205-120720-RUN; 20261205-121557-RUN; 20261205-121758-RUN; 20261205-122016-RUN; 20261205-122306-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- dec5-sprint1 remains in build mode. Quality parity is strict (no measured loss vs production FP16 floor; SNR 56.35 dB vs floor 22.64 dB).
- Continue whole plan: P1-A0 done; P1-B dropped; P1-C/TensorRT blocked by missing dependency; P1-D/Triton blocked by missing dependency.

## Outcomes

- P0 done: Mimi decode at cap 200 is 42.4 ms p50 GPU. Cost split: decoder_transformer 25.2 ms (SDPA two calls = 17.1 ms), decoder_conv 15.9 ms, upsample 1.2 ms, kv_append 0.3 ms. State length is 3136 subframes; config context is 250.
- P1-A0 done: bounded K/V window in `Code/batch/mimi_patch.py`, flag `ARSENAL_MIMI_ATTN_WINDOW`, wired into `P2Stream` and `modal_t4_sustained.py`. Key/value sets identical to full path (CPU check). Parity: max_abs 0.00119, mean 4.42e-05, corr 0.999998842, SNR 56.354 dB.
- P1-A0 timing: decode 39.29 ms -> 25.85 ms p50 at cap 200 (-34%).
- Integrated flag into serving harness; added `ARSENAL_MIMI_ATTN_WINDOW` to `common_env` with default 0.
- N=200 gate with --fast-first --sender-thread --mimi-window: TTFA p50 155.4 ms (pass), TTFA p95 1448.9 ms (fail), step p50 96.8 ms / p95 148.5 ms vs 80 ms budget (fail), underruns 33026 frames (fail), duty 0.678 (fail), row_frames_per_s 1694 vs 2500 needed (fail). Container stopped. No container remains.
- P1-B CUDA graph dropped: replay 25.7 ms vs eager 25.85 ms (no gain); parity max_abs 0.443 (break). Recorded as FAIL.
- P1-C TensorRT: not installed locally; Modal dependency check produced no visible tensorrt/triton import, so blocked unless pip installed (spends credits).
- P1-D Triton: not installed locally; blocked unless installed.

## Follow-up

- Write FACT rows FACT-0488 and FACT-0489 for P0 and P1-A0 results.
- Run `--sync` and `--validate`.
- Remaining work: either install triton/tensorrt and test P1-C/P1-D, or accept Mimi-only lever is not enough (step still 97 ms because emit/python callback prep/fade dominate) and move remaining emit/admission work to a separate sprint. No GPU container is running.
