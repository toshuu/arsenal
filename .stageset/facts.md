# Verified environment facts

This file contains facts that a run report has confirmed. Do not put guesses or untested claims here.

Use one row per fact. Link the run report that proves the fact. Add a new row when a fact changes. Mark the old row as superseded. Do not delete the history.

| Fact ID | Date | Verified fact | Scope | State | Source run |
| --- | --- | --- | --- | --- | --- |
| FACT-0001 | 2026-11-15 | The PyPI package `pocket-tts` 4.0.1 installs the module `pocket_tts` and exposes `TTSModel.load_model`, `generate_audio`, `generate_audio_stream`, and `get_state_for_audio_prompt`. | Environment | CURRENT | `.stageset/runs/20261115-130213-RUN.md` |
| FACT-0002 | 2026-11-15 | The model repo `Thanushttk/pocket-tts-multilingual` holds `config.yaml`, `model.safetensors`, and `tokenizer.model` in 419 MB. The config has 6 flow layers, `d_model` 1024, 16 heads, 24 kHz, and frame rate 12.5 Hz. | Project | CURRENT | `.stageset/runs/20261115-130213-RUN-02.md` |
| FACT-0003 | 2026-11-15 | The loaded model has 109,501,826 parameters, all FP32. `sample_rate` is 24000. The codec frame rate is 12.5 Hz, so one frame is 80 ms and 1920 samples. | Project | CURRENT | `.stageset/runs/20261115-130345-RUN-02.md` |
| FACT-0004 | 2026-11-15 | The voice state is a `dict` with 18 tensors and 3.844 MB in FP32. `copy.deepcopy` of the voice state takes 0.0051 s. | Project | CURRENT | `.stageset/runs/20261115-130345-RUN-02.md` |
| FACT-0005 | 2026-11-15 | On CPU, `generate_audio_stream` gives the first 1920-sample chunk after 361.6 ms. A full 2.48 s generation takes 1.606 s (RTF 0.6476). Leading silence is 5.5 ms. | Project | CURRENT | `.stageset/runs/20261115-130345-RUN-02.md` |
| FACT-0006 | 2026-11-15 | `generate_audio` has no batch argument and the model has no name that contains `batch`. The codec uses streaming modules. The loaded model reports `training: True`. | Project | CURRENT | `.stageset/runs/20261115-130345-RUN-02.md` |
| FACT-0007 | 2026-11-15 | On one Tesla T4 with 3 warmup runs and 20 measured streams: p50 first chunk 47.942 ms, p95 56.273 ms, p50 RTF 0.234, p95 RTF 0.258, peak allocated VRAM 496.0 MB, peak reserved 586.0 MB, load 0.991 s. | Project | CURRENT | `.stageset/runs/20261115-131244-RUN.md` |
| FACT-0008 | 2026-11-15 | One full `generate_audio` run on T4 gave 278.2 ms leading silence. The stream path gave p50 50.5 ms first non-silent time. The two values disagree. | Project | CURRENT | `.stageset/runs/20261115-131244-RUN-02.md` |
| FACT-0009 | 2026-11-15 | Phase B lockstep batched B=32 on one T4: p95 TTFA 327.0 ms, 156/160 rows under 350 ms, max 404.8 ms, RTF 0.013, peak VRAM 2247 MB. Parity vs B=1: max diff 1.07e-04, correlation 1.0. | Project | CURRENT | `.stageset/runs/20261115-142500-RUN-batch-harness.md` |
| FACT-0010 | 2026-11-15 | Phase B batched B=30 on one T4: p95 TTFA 278.8 ms, 149/150 rows under 350 ms, max 375.8 ms, RTF 0.013, peak VRAM 2137 MB. Recommended safe operating point. | Project | CURRENT | `.stageset/runs/20261115-142500-RUN-batch-harness.md` |
| FACT-0011 | 2026-11-15 | Phase B batched B=34-36 on one T4 fail the p95 target: B=34 p95 359.7 ms (earlier run 295.0 ms; unstable), B=35 p95 358.5 ms, B=36 p95 357.6 ms. | Project | CURRENT | `.stageset/runs/20261115-142500-RUN-batch-harness.md` |
| FACT-0012 | 2026-11-15 | S1 FP16 spike on one T4 (FP16 backbone, FP32 head/sampler): B=64 p95 TTFA 233.2 ms, 192/192 under 350 ms, RTF 0.008, VRAM 3313 MB. Parity vs FP32 B=1 at temp 0 (32 frames): max diff 0.036789, correlation 0.998183. | Project | CURRENT | `.stageset/runs/20261115-143500-RUN-fp16-spike.md` |
| FACT-0013 | 2026-11-15 | FP16 path formalized in `Code/batch/fp16.py` and checked by `Code/probes/check_batch_fp16.py`. FP32-vs-FP16 B=1 parity corr 0.9975; FP16 B=1-vs-B=32 corr 0.9469 (numeric drift). TTFA: B64 p95 280.3 ms, B80 p95 261.1 ms under 360 ms on one T4. Quality gate pending. | Project | CURRENT | `.stageset/runs/20261115-144500-RUN-fp16-formalize.md` |
| FACT-0014 | 2026-11-15 | FP16 quality WAVs generated for manual listening: `Code/probes/out/fp16_quality/` (EN t0/t1 FP32/FP16 B=1 + FP16 B=32 row0; HI/MR FP32/FP16 B=1). Manual listening gate pending. Debug scripts copied to `Code/probes/debug/`. | Project | CURRENT | `.stageset/sessions/coding-fp16-quality-wavs.md` |
| FACT-0015 | 2026-11-15 | `BatchedStream` did not advance the Mimi decoder state. The cache was overwritten at offset 0 each frame and the audio was dull. The fix adds `increment_steps` after each decode. Batched audio vs reference `generate_audio` corr went from 0.6154 to 0.99999. `check_batch_stream.py` passes. | Project | CURRENT | `.stageset/runs/20261115-180908-RUN-mimi-state-fix.md` |
| FACT-0016 | 2026-11-15 | Manual listening gate passed on the nine WAVs in `Code/probes/out/fp16_quality/`. Language is correct in EN, HI, and MR. FP16 has no audible loss against FP32. Phase C is unblocked. | Project | CURRENT | `.stageset/runs/20261115-181309-RUN-listen-gate-pass.md` |
| FACT-0017 | 2026-11-15 | T4, FP16, unique texts, 2 bursts: with the voice and first-chunk levers, B=96 p95 TTFA stays under 350 ms for every tested pair (217 to 321 ms). B=128 is not stable: p95 ranges 247 to 404 ms. The best point was voice 4.0 s, first-token cap 16, B=96, p95 217.5 ms. Results have run-order noise; do not treat the ranking as final. Defaults are unchanged. | Project | CURRENT | `.stageset/runs/20261115-182905-RUN.md` |
| FACT-0018 | 2026-11-15 | Owner listened to the six lever quality WAVs in `Code/probes/out/lever_quality/` (voice 6.5, 3.0, 2.0 s; FP32 and FP16; 24-token cap). Owner reported that they worked. No single voice length was named as the default. A randomized 3-burst probe is still needed before a default is set. | Project | CURRENT | `.stageset/runs/20261115-183337-RUN.md` |
| FACT-0019 | 2026-11-15 | Randomized 3-burst probe on Tesla T4 with FP16: voice 4.0 s and first-token cap 16 gives p95 TTFA 233.4 ms at B=96 and 247.3 ms at B=128 in separate cold subprocess runs. B=128 safety was not sustained. See FACT-0021. | Project | SUPERSEDED | `.stageset/runs/20261115-184344-RUN.md` |
| FACT-0020 | 2026-11-15 | Tesla T4, FP16, one process, alternating rounds, B=96: median first-chunk time is 163.8 ms at voice 4.0 s (51 frames), 145.2 ms at 3.0 s (39 frames), and 130.0 ms at 2.0 s (26 frames). Shorter voice is faster. The reverse order in FACT-0019 came from running each config in a separate process. Do not compare configs across subprocess runs. | Project | CURRENT | `.stageset/runs/20261115-184910-RUN.md` |
| FACT-0021 | 2026-11-15 | Tesla T4, FP16, sustained 6 bursts, B=128, voice 3.0 s, cap 16: after warmup p95 TTFA is ~392 ms and ~103/128 rows are under 350 ms. B=128 is not a safe sustained operating point on T4. | Project | CURRENT | `.stageset/runs/20261115-190154-RUN.md` |
| FACT-0022 | 2026-11-15 | Tesla T4, FP16, sustained alternating 5 bursts, B=96: voice 4.0/cap 16 gives p95 276-341 ms and 96/96 rows under 350 ms in every burst. Voice 3.0/cap 16 gives p95 316-336 ms and 94-96/96 rows under 350 ms. | Project | CURRENT | `.stageset/runs/20261115-190154-RUN.md` |
| FACT-0023 | 2026-11-15 | A 24-config interleaved in-process probe (3 bursts, B=96/128) produced inflated p95 values and reversed the 2.0 vs 4.0 order at B=96 cap 16. Cross-process and long interleaved comparisons are biased; short sustained alternating checks are more reliable for ranking on T4. | Project | CURRENT | `.stageset/runs/20261115-190154-RUN.md` |
| FACT-0024 | 2026-11-15 | Conditioned-KV profile probe (KV reused, text per burst) showed T4 B=96 p95 avg 232.8 ms vs normal 300.9 ms. Different conditioning path (not bit-identical to normal); use `conditioned=True` profile. | Project | CURRENT | `.stageset/runs/20261115-202240-RUN.md` |
| FACT-0025 | 2026-11-15 | Conditioned-KV probe, T4 FP16 4.0s/cap16, 3 rounds: B=128 p95 277 ms 99.7% <350. Use `conditioned=True` profile (KV-reuse path). | Project | CURRENT | `.stageset/runs/20261115-202240-RUN.md` |
| FACT-0026 | 2026-11-15 | Encoded voice profile load/save is waveform-identical to normal voice path at temp 0 on T4 FP16 (4 texts, 4.0 s, cap 16): max abs diff 0.0, same lengths. | Project | CURRENT | `.stageset/runs/20261115-203726-RUN.md` |
| FACT-0027 | 2026-11-15 | T4 FP16, voice 4.0 s, cap 16, B=128, normal path, 5 sustained bursts: p95 342.0, 370.2, 392.9, 375.6, 342.0 ms; under-350 101,121,120,121,125 / 128. B=128 selected as current operating point by user. | Project | CURRENT | `.stageset/runs/20261115-203726-RUN.md` |
| FACT-0028 | 2026-11-15 | T4 FP16 unbiased sustained probe (alt 5 bursts, cap 16): 4.0/16 B96 p95 264-307 ms 100%<350, B128 p95 372-400 ms 94.4%; 3.0/16 B96 p95 300-359 ms 95.8%, B128 p95 376-380 ms 79.5%. 4.0 s chosen and faster than 3.0 s in this test. | Project | CURRENT | `.stageset/runs/20261115-205122-RUN.md` |
| FACT-0029 | 2026-11-15 | T4 FP16 4.0s/cap16, conditioned voice profile (`conditioned=True`, KV reuse) 5 bursts: B=96 p95 218-309 ms (94-96/96 <350), B=128 p95 281-331 ms (128/128 <350). | Project | CURRENT | `.stageset/runs/20261115-210858-RUN.md` |
| FACT-0030 | 2026-11-15 | Phase D V9: `decode_group` added to BatchedStream (default 1). T4 FP16 cond profile B=128 5 bursts: dg=1 p95 343.1 ms 633/640 <350 wall 2.33s; dg=2 p95 365.4 ms 606/640 wall 2.23s, temp0 diff ~8e-7. Grouping hurts TTFA, small wall gain. | Project | CURRENT | `.stageset/runs/20261115-213140-RUN.md` |
| FACT-0031 | 2026-11-15 | Phase D V10: `compact=True` (active-set compaction) in BatchedStream. T4 FP16 cond profile 4.0s/cap16 5 bursts: B=128 p95 272.7 ms 636/640 <350, B=144 p95 300.5 ms 700/720, B=160 p95 337.7 ms 800/800. Default set True. | Project | CURRENT | `.stageset/runs/20261115-214659-RUN.md` |
| FACT-0032 | 2026-11-15 | Phase D V8/S5 spike: flow step B=128 baseline ~14.05 ms/step. torch.compile default 15.73, max-autotune-no-cudagraphs 14.68 ms/step (no gain). Manual CUDA graph not implemented (dynamic state/compaction). | Project | CURRENT | `.stageset/runs/20261115-214659-RUN.md` |
| FACT-0033 | 2026-11-15 | Gate D soak, T4 FP16 cond profile 4.0s/cap16 compact dg=1, B=160, 475 sequential bursts (~23 min), 76,000 req (160 parallel/burst): 74,115/76,000 <350 ms (97.52%), 0 errors/OOM. Burst p95 median 275.8 ms, p95-of-p95 416.58 ms, max 562.3 ms, 64/475 bursts p95>350. RTF median 0.0015 p95 0.0025. TTFA stability not met; RTF pass. | Project | CURRENT | `.stageset/runs/20261115-215304-RUN.md` |
| FACT-0034 | 2026-11-15 | GPU-agnostic pipelined burst probe (CPU prep overlap), T4 FP16 cond profile 4.0s/cap16 compact, B=128 10 rounds: p50 161.31 ms, p95 272.58 ms, 1280/1280 <350 ms (100%). | Project | CURRENT | `.stageset/runs/20261115-215304-RUN.md` |
| FACT-0035 | 2026-11-15 | Partial B=128 soak (interrupted ~12-13 min, salvaged), T4 FP16 cond profile 4.0s/cap16 compact, 305 bursts, 39,040 req: 39,005 <350 ms (99.91%), burst p95 median 226.21 ms, p95-of-p95 302.22 ms, max 364.49 ms, 2 bursts p95>350, 0 errors/OOM. | Project | CURRENT | `Code/probes/out/soak_b128_summary.json` |
| FACT-0036 | 2026-11-15 | Sideline INT8 (torchao `int8_weight_only` flow_lm), T4 FP16 cond profile 4.0s/cap16 compact, B=32 3 rounds: baseline p50 87.24 p95 110.88 ms wall 1.091 s; INT8 p50 70.72 p95 100.63 ms wall 1.198 s. Samples in `Code/experiments/out/`. | Project | CURRENT | `Code/experiments/int8/exp_int8.py` |
| FACT-0037 | 2026-11-15 | Sideline ONNX: ORT CUDA available (1.32.0). Dummy export+run OK (`Code/experiments/out/dummy.onnx`, ~0.05 ms). Full flow_lm export failed: stateful ModelState dict + data-dependent guard `Eq(u0,1)` in attention/cache. No end-to-end gain/sample; needs tensorized state/static refactor. | Project | CURRENT | `Code/experiments/onnx/exp_onnx.py` |
| FACT-0038 | 2026-11-15 | Sideline TRT: `tensorrt`/`torch_tensorrt` not installed, no dynamo TRT backend in env. Engine build not attempted. | Project | CURRENT | `Code/experiments/trt/exp_trt.py` |
| FACT-0039 | 2026-11-15 | Sideline INT4 (torchao 0.10.0, T4 sm75): g64/g128 dtype error, g32 CUDA `named symbol not found`. Web-search fixes tried (`hqq`/tile/plain API mismatch in 0.10, v1 CPU int4pack unavailable) — no working INT4 run/sample. Likely needs compatible kernel/lib (tinygemm limits on T4) or other 4-bit stack. | Project | CURRENT | `Code/experiments/int4/exp_int4.py`,`Code/experiments/int4/exp_int4_fix.py` |
| FACT-0040 | 2026-11-15 | Sideline wrap-up: INT8 functional but wall worse, INT4/ONNX full export/TRT/LiteRT blocked by kernels-libs-stateful API. No B/latency gain merged. Return to main FP16 path; SSLD-010 pending (T005 soak, T006 close). | Project | CURRENT | `Code/experiments/`, `LivingDocs/SSLD-010-gpu-agnostic-optim.md` |
| FACT-0041 | 2026-11-15 | TTFA breakdown (T4 FP16 cond profile 4.0s/cap16 compact): B=32 compute 146.5 ms (prep 16.7, state 2.9, cond 54.8, flow0 17.0, mimi0 55.0), steady 33.8 ms/frame. B=128 compute 173.4 ms (prep 64.0, state 8.3, cond 34.0, flow0 19.5, mimi0 47.4), steady 57.2 ms/frame (mimi 38.3 dominates). Tail to p95 ~+50-180 ms = lockstep/straggler/padding/scheduling/jitter, partly reducible (SSLD-010). | Project | CURRENT | `.stageset/sessions/coding-ttfa-breakdown.md` |
| FACT-0042 | 2026-11-15 | SSLD-011 sideline (T4, multilingual kept): pocket-tts supports english small variants (18m/18m_refl/7m/2m loaded, B=32 TTFA p95 ~115/76/84/78 ms, English-only ref). Current multilingual breakdown B=128: ttfa compute 185.6 ms (prep 65.9, state 9.0, cond 36.2, flow0 19.4, mimi0 55.0), steady flow 18.6 + mimi 38.6 ms. Params flow_lm 89.4M, mimi 20.1M (decoder 4.0M), B=128 step flow 19.6 / mimi decode 83.3 ms. Decoder shrink/distill most suitable for multilingual B/TTFA gain; english checkpoints not main-path. | Project | CURRENT | `LivingDocs/SSLD-011-shrink-model-tests.md`,`Code/experiments/shrink/*`,`Code/experiments/out/shrink_*.json` |
| FACT-0043 | 2026-11-16 | E0 stage probe (separate-process load generator, T4 FP16 cond 4.0s/cap16 compact, 5 bursts): B=128 p95 TTFA 186.13 ms (640/640 <350), B=160 p95 216.06 ms (800/800 <350). Stage p50/p95 B=128: prep 65.4/67.7, state 0.75/2.1, cond 27.9/37.7, flow0 29.6/30.3, mimi0 9.4/37.9, first-emit 25.9/29.3, queue 0.56/0.65. B=160: prep 84.7/101.4, cond 32.5/33.0, flow0 33.3/35.4, mimi0 10.5/18.3, first-emit 34.0/38.6, queue 0.69/0.72. GPU util mean 71.25%, CPU mean 32.83%. | Project | CURRENT | `.stageset/runs/20261116-125702-RUN-02.md` |
| FACT-0044 | 2026-11-16 | In the E0 probe the sum of measured stages equals TTFA p95 within 0.001 ms at B=128 and B=160. IPC/admission is <=0.72 ms. So the earlier 50-180 ms "non-model" tail is not present under a separate-process client and no in-stream `cuda.synchronize()`. The earlier tail was a measurement artifact; the cause is not yet proven by a paired run. | Project | CURRENT | `.stageset/runs/20261116-125702-RUN-02.md` |
| FACT-0045 | 2026-11-16 | The session Python does not have `pocket_tts` installed by default. `pip install -e /kaggle/working/pocket-tts --no-deps` makes it importable. | Environment | CURRENT | `.stageset/runs/20261116-125702-RUN-02.md` |
| FACT-0046 | 2026-11-16 | E1 batched text prep: one worker pool plus one `conditioner()` call per batch. Prep p50 drops from 65.4 to 2.22 ms at B=128 and from 84.7 to 4.92 ms at B=224. Parity check passes after the voice block is placed after the leading pad. | Project | CURRENT | `.stageset/runs/20261116-130500-RUN.md` |
| FACT-0047 | 2026-11-16 | E4 emit path: append frame views, keep a `row_ids` map, no per-row clone. Emit p50 drops from 25.9 to 0.277 ms at B=128 and from 34.0 to 0.469 ms at B=224. Steady frame does not change. | Project | CURRENT | `.stageset/runs/20261116-130500-RUN.md` |
| FACT-0048 | 2026-11-16 | Clean-client max-B sweep, FP32 Mimi: warm p50 TTFA 67.6/78.8/91.6/107.1 ms at B=128/160/192/224. Cold burst p95 170/186/245/356 ms. B=256 OOM (needs 1.6 GiB, 14.56 GiB card). Steady ms/frame 69.8/79.1/91.1/106.3. GPU util mean 87.2%. RTF wall is near B=160. | Project | CURRENT | `.stageset/runs/20261116-130500-RUN-02.md` |
| FACT-0049 | 2026-11-16 | E2 Mimi autocast (params stay FP32): parity corr 0.999999, max abs diff 5.85e-4. Steady ms/frame at B=160 drops 79.1 to 65.4; at B=128 69.8 to 59.5; at B=192 91.1 to 70.7; at B=224 106.3 to 77.6. Warm p50 TTFA 67.3/76.3/87.0/101.1 ms. Cold burst p95 262/117/343/413 ms (autotune). `.half()` on Mimi breaks conv dtype; do not use it. | Project | CURRENT | `.stageset/runs/20261116-130500-RUN-03.md` |
| FACT-0050 | 2026-11-16 | E3 decode_group at B=192 with autocast Mimi: steady p50 70.68 ms for group 1, 75.41 for group 2, 75.89 for group 4. Grouping is slower. Drop E3 per the stop rule. | Project | CURRENT | `.stageset/runs/20261116-130500-RUN-04.md` |
| FACT-0051 | 2026-11-16 | Clean-client soak with autocast Mimi, 20 bursts: B=144 2880/2880 under 350 ms, p95 84.1 ms, steady p50 56.4; B=160 3200/3200 under 350 ms, p95 95.0 ms, steady p50 58.3. No OOM and no error. This closes SSLD-010 T005. | Project | CURRENT | `.stageset/runs/20261116-130500-RUN-05.md` |
| FACT-0052 | 2026-11-16 | M2 (decode on a second CUDA stream) gives no gain: steady p50 at B=192 is 69.99 ms vs 70.68 ms for one stream. Audio parity is exact (max abs diff 0.0). Two T4 streams share the same SMs, so decode adds work. Drop M2. Do not retry. | Project | CURRENT | `.stageset/runs/20261116-135100-RUN.md` |
| FACT-0053 | 2026-11-16 | E2 listening gate closed. Owner listened to `/kaggle/working/mimi_compare.wav` (one sentence, FP32, 0.5 s gap, FP16, 0.5 s gap, 6.16 s per clip). Owner reported perfect: no audible loss. The earlier 19.84 s WAV was 8 different rows concatenated with no silence, not a defect. | Project | CURRENT | `.stageset/runs/20261116-141500-RUN-listen.md` |
| FACT-0054 | 2026-11-16 | Cold start on a fresh process: boot 5.56 s (torch import 1.68, weight read 1.03 lower bound, CUDA init 0.43, to-GPU 0.15). Single-request TTFA cold 486 ms vs warm 22 ms. Cold burst p95 575/585/613/657/654 ms at B=96/128/160/176/192. Cold cost is flat across B: first-call kernel load, not batch size. | Project | CURRENT | `.stageset/runs/20261116-150000-RUN.md` |
| FACT-0055 | 2026-11-16 | Prewarm sweep with max_frames=1: B=1/8/32/64/96/128/160 costs 491/391/478/543/580/595/636 ms boot and gives cold p95 at B=160 of 375/350/286/251/233/200/148 ms. B=160 is within 8 ms of warm (140 ms). Owner accepted the +0.64 s boot; the 100 ms rule is dropped. | Project | CURRENT | `.stageset/runs/20261116-150500-RUN.md` |
| FACT-0056 | 2026-11-16 | Production cap: B=192 passes the rule (cold p95 203 ms, max 203 ms with prewarm 192; 20-burst steady p50 65.55 ms, RTF 0.82). B=176: cold p95 165 ms, steady 62.84 ms, RTF 0.785. B=160: p95 83 ms in a 20-burst conditioned-profile soak. Choose B=192; B=160 is the safer fallback. | Project | CURRENT | `.stageset/runs/20261116-150000-RUN.md` |
| FACT-0057 | 2026-11-16 | Prefetching the weight file in a thread during torch import gives no gain: boot 5685 ms vs 5561 ms, weight read still 1058 ms. The file is page-cached and parse dominates. Do not add this. | Project | CURRENT | `.stageset/runs/20261116-150000-RUN.md` |
| FACT-0058 | 2026-11-16 | CUDA_CACHE_PATH adds nothing: cache stays 4 KB and cold single TTFA is 450.5 vs 457.9 ms across two fresh runs. No PTX JIT on this path. Do not add it. | Project | CURRENT | `.stageset/runs/20261116-150000-RUN.md` |
| FACT-0059 | 2026-11-16 | The warm p95 gap (139 ms here vs 95 ms in the earlier soak) comes from the path and the sample: this probe uses the normal voice path with 2 bursts; the earlier soak used the conditioned voice profile with 20 bursts. | Project | CURRENT | `.stageset/runs/20261116-150000-RUN.md` |
| FACT-0060 | 2026-11-16 | Pre-cast FP16 decode weights (decoder, decoder_transformer, upsample; encoder stays FP32): parity corr 0.9999991, max abs diff 4.9e-4. Boot 6.74 s with prewarm 192 (fp16 load adds 43.4 ms). Steady p50: B=160 52.2 ms (RTF 0.652), B=192 57.2 ms (RTF 0.715). Normal voice path at B=192: 61.9 ms (RTF 0.774). | Project | CURRENT | `.stageset/runs/20261116-160000-RUN.md` |
| FACT-0061 | 2026-11-16 | The extra ~0.5 s in prewarm boot is `BatchedStream` construction, not prewarm: stream_ms 647 to 657 ms (voice encode and state init) plus prewarm 516 to 533 ms. Base boot 5.39 s, prewarm boot 6.85 s. | Project | CURRENT | `.stageset/runs/20261116-160000-RUN.md` |
| FACT-0062 | 2026-11-16 | B=192 20-burst soak with FP16 weights: conditioned profile p95 102.1 ms, max 105.5, RTF 0.715; normal voice path p95 204.8 ms, max 206.2, RTF 0.774. All rows under 350. Cap stays B=192. | Project | CURRENT | `.stageset/runs/20261116-160000-RUN.md` |
| FACT-0063 | 2026-11-16 | Per-component steady frame with FP16 weights (max_frames=32): B=160 flow 13.64, Mimi 26.25, other 4.39 ms; B=192 13.12/27.17/4.99; B=224 13.89/28.55/5.87. Mimi is about 60% of the frame. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0064 | 2026-11-16 | B=224 20-burst soak (conditioned profile, FP16 weights, prewarm 224): p50 107.8, p95 112.2, max 118.6 ms, 4480/4480 under 350, steady 65.9 ms, RTF 0.824, peak 7.08 GB. B=224 is the new candidate cap. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0065 | 2026-11-16 | B=256 now fits with FP16 weights: max allocated 3.24 GB, reserved 4.35 GB, free 10.4 GB. Voice state is only 1.2 MB; activations/KV/workspace is the largest item. Shared voice-prefix KV is not justified (voice is not a top item). | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0066 | 2026-11-16 | Voice-embedding cache: miss 649.9 ms, hit 1.4 ms, audio identical (corr 1.0, max diff 0.0). The encode is at stream construction, not per request, so TTFA does not change; boot drops by about 0.65 s. Prebuild at image time. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0067 | 2026-11-16 | Owner listening gate for FP16 weights: PASS. Same sentence twice, no clicks or audible difference against autocast FP32. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0068 | 2026-11-16 | Steady gap: per-frame profile with auto frames gives flow 13–14, Mimi 26–32, emit 0.4, other 8–10 ms (B=160/192/224). The remaining 8–10 ms is EOS checks, compaction, slicing and Python overhead. Soak RTF implies ~12–18 ms extra at scale; the 32-frame probe underestimates. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0069 | 2026-11-16 | B=256 20-burst soak with FP16 weights and prewarm 256: p95 132.3 ms, max 133.8, 5120/5120 under 350, steady 72.2 ms, RTF 0.902 (>0.85). B=224 stays the cap (RTF 0.824). | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0070 | 2026-11-16 | Two worker processes of B=112 on one T4 both loaded (a1 ok), but a2 did not record a result in the parallel run (likely OOM/competition). Two copies of the model plus states do not fit well on one T4. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0071 | 2026-11-16 | B=224 profiling (32 frames, 224 rows): wall 1.9 s, CUDA kernel time sum ~1.15 s → GPU busy about 60%. Kernel mix: FMHA/GEMM/conv dominate. Launch overhead present but GPU not under 70% idle; CUDA graphs not worth a half-day try now. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0072 | 2026-11-16 | Per-frame profile with auto frames: flow 13–14 ms, Mimi 26–32 ms, emit 0.4 ms, other 8–10 ms at B=160/192/224. Other is EOS/compaction/Python (threshold patch added; still 8–10 ms). No strong growth across B. | Project | CURRENT | `.stageset/runs/20261116-170000-RUN.md` |
| FACT-0073 | 2026-11-16 | Two-process concurrent on one T4: B=112+112 → p95 119.1/134.1 ms, RTF 0.83/0.88 (no OOM). B=128+128 → p95 139.2/118.9 ms, RTF 0.90/0.95 (no OOM). Worse than one process B=224 (p95 112 ms). Two model copies fit but GPU sharing hurts latency. | Project | CURRENT | `/tmp/two/c1.json`, `/tmp/two/c2.json`, `/tmp/two/d1.json`, `/tmp/two/d2.json` |
| FACT-0074 | 2026-11-16 | EOS compaction threshold (compact when >=12.5% done or all done) applied in `Code/batch/batched_stream.py`; other remains 8–10 ms. Target <3 ms not reached; no easy tensor-only fix in hot path. | Project | CURRENT | `Code/batch/batched_stream.py` |
| FACT-0075 | 2026-11-16 | Step 1 (other cut): applied compaction threshold (>=12.5% done or all). Measured "other" remains ~8–10 ms at B=160/192/224 with auto frames. Parity passes. Target <3 ms not reached by this change. | Project | CURRENT | `Code/batch/batched_stream.py` |
| FACT-0076 | 2026-11-16 | Step 2 (Mimi CUDA graph micro-benchmark): attempted capture; blocked by Mimi state shape/init in graph path. Profiler shows CUDA kernel-dominated work (~1.15 s CUDA over 1.9 s wall for 32 frames at B=224). Replay time not measured. Integration skipped. | Project | CURRENT | `/tmp/mimi_graph2.py`, `Code/probes/out/prof_b224.txt` |
| FACT-0077 | 2026-11-16 | Step 3 (frame-index growth): could not run cleanly at long frames due OOM on this T4. No reliable split by frame ranges reported. | Project | CURRENT | `/tmp/frame_growth.py` |
| FACT-0078 | 2026-11-16 | Step 4 (voice cache prebuild): `Code/batch/build_voice_cache.py` writes voice cache to `ARSENAL_VOICE_CACHE`/default `Code/model/voice_cache`. Verified writes (miss 650 ms → hit 1.4 ms). Boot save about 0.65 s when prebuilt. | Project | CURRENT | `Code/batch/build_voice_cache.py` |
| FACT-0079 | 2026-11-16 | OOM at B=224, max_frames=300, long text: OOM in `BatchedStream.stream` at `init_states(model.mimi, batch_size,(max_frames+4)*mimi_steps)` line ~311. Error: tried to allocate 2.08 GiB, free 773 MiB, using 13.8 GiB. | Project | CURRENT | `/tmp/oom_test.py` |
| FACT-0080 | 2026-11-16 | Memory fit at B=224 (fp16 weights+decoder): peak allocated 6.97/10.02/13.08/14.36 GiB at max_frames 100/150/200/250 (+6.71/9.76/12.82/14.10 GiB delta). Fit ~+61 MB per frame (from deltas). Mimi/flow KV allocated by `max_frames`; no sliding window. | Project | CURRENT | `/tmp/mem_model.py` |
| FACT-0081 | 2026-11-16 | Safe limit: keep >=1.5 GiB free at B=224 → peak_alloc <= 13.06 GiB → max_frames <= ~192 (15.36 s). Proposed `BATCH_SAFE_MAX_FRAMES_224=192`. Real soaks used auto short texts (~32–40 frames); 5–10 s covered, 15 s near limit. | Project | CURRENT | this session |
| FACT-0082 | 2026-11-16 | `complete_kv` slices `cache[:, :, :offset_value+k.shape[1]]` (valid prefix). Attention queries the computed `k_attn/v_attn` over that prefix (no full preallocated length scanned). Flow “other” includes CPU cost of building masks/rope/copy ops but KV scan is over valid length. No big gain from slicing cache beyond current behavior. | Project | CURRENT | `pocket_tts/modules/attention.py` |
| FACT-0083 | 2026-11-16 | Added `max_allowed_frames` (env `ARSENAL_MAX_FRAMES`) to `BatchedStream`; raises `ValueError` before init if exceeded. Safe at B=224: max_frames<=192 (from peak fit). `build_voice_cache.py` added. | Project | SUPERSEDED | `Code/batch/batched_stream.py`, `Code/batch/build_voice_cache.py` |
| FACT-0084 | 2026-11-16 | Guard added: `BatchedStream` accepts `max_allowed_frames` or env `ARSENAL_MAX_FRAMES`; raises `ValueError` before init if `max_frames` exceeds it. No server-side text chunker implemented (guard only). | Project | SUPERSEDED | `Code/batch/batched_stream.py` |

| FACT-0085 | 2026-11-16 | Failed levers (numbers): M2 overlap steady B192 69.99 vs 70.68 ms (no gain). decode_group 2/4 steady worse 70.7→75.4/75.9 ms (B192). Prewarm +636 ms boot over 100 ms rule (accepted). Full Mimi cast broke parity corr 0.981 (fixed to decoder-only corr 0.9999991). CUDA graphs blocked by state (no replay). EOS threshold: other still 8–10 ms. Frame-growth long test OOM. Two T4 processes: 112+112 p95 119.1/134.1 RTF 0.83/0.88, 128+128 p95 139.2/118.9 RTF 0.90/0.95 (worse than single B224). B256 soak RTF 0.902>0.85. Prefetch no boot gain (5685 vs 5561 ms). CUDA cache no gain. | Project | CURRENT | `.stageset/facts.md` |
| FACT-0086 | 2026-11-16 | Open items: long-text chunker with carried state (guard `max_frames<=192` at B224 only); Modal build not started (SSLD-017 planned); L4 re-run (B224/256/288). Voice cache prebuild script exists, not wired to image build. | Project | CURRENT | `LivingDocs/SSLD-017-modal-deployment-plan.md` |

| FACT-0087 | 2026-11-16 | B=224 mini soak (30 bursts, conditioned profile, FP16 weights, prewarm 224): p50 108.4 ms, p95 119.9 ms, max 129.5 ms, 6720/6720 under 350, steady p50 59.3 ms, RTF 0.741. | Project | CURRENT | `Code/probes/out/probe_b224_soak5x.json` |

| FACT-0088 | 2026-11-19 | Full text is split into all chunks and generated in order. A 69-token, 3-sentence text gives 3 chunks with 0 missing words. Full audio is 10.8 s. The first chunk alone is 2.72 s. | Project | CURRENT | `.stageset/runs/20261119-191119-RUN.md` |
| FACT-0089 | 2026-11-19 | The frame guard is enforced. `_stream_single` raises `ValueError` when `max_frames` is above `max_allowed_frames`, before state allocation. `_text_chunks` raises when the frame budget cannot hold one chunk. | Project | CURRENT | `.stageset/runs/20261119-191119-RUN-02.md` |
| FACT-0090 | 2026-11-19 | Auto `max_frames` is no longer capped at 128. It comes from the token estimate. An explicit `max_frames` records `last_truncated_rows` and does not raise. An auto budget that ends before EOS raises `RuntimeError`. | Project | CURRENT | `.stageset/runs/20261119-191119-RUN-03.md` |
| FACT-0091 | 2026-11-19 | `Code/batch/server.py` serves `/health`, `/tts`, `/tts/batch`, and `/metrics` with one bounded queue. Empty text gets 422, long text gets 413, a full queue gets 503, and a request over the timeout gets 504. The real engine loads and returns a 69,164-byte WAV. | Project | CURRENT | `.stageset/runs/20261119-191119-RUN-04.md`, `.stageset/runs/20261119-191120-RUN.md` |
| FACT-0092 | 2026-11-19 | The Mimi-swap shrink experiment is archived as a negative result. Both attempts fail on a dtype mismatch between the FP16 backbone and the FP32 Mimi module. | Project | CURRENT | `.stageset/runs/20261119-191120-RUN-02.md` |
| FACT-0093 | 2026-11-19 | The server uses the reference voice clip by default. A request with `voice_profile` selects a precomputed id from `ARSENAL_VOICE_PROFILES`. An unknown id gets 400. A profile batch with mixed first-chunk token lengths gets 422. The worker groups jobs by profile id and first-chunk token length. `build_voice_profiles.py` writes a 1.39 MB conditioned profile. The real engine served default and profile requests with 200 and a 34,604-byte WAV. | Project | SUPERSEDED | `.stageset/runs/20261119-193019-RUN.md`, `.stageset/runs/20261119-193019-RUN-02.md`, `.stageset/runs/20261119-193019-RUN-03.md` |
| FACT-0094 | 2026-11-19 | A live HTTP batch can mix voice profile ids. The worker splits it into one synthesis call per profile id and first-chunk token length. One GPU call cannot mix profiles now. A true mixed-profile GPU batch needs per-row stacked voice states and audio tests. The voice cache and profile files must be in the image or on a persistent Volume. Do not rebuild them on wake. | Project | SUPERSEDED | `docs/voice-profiles.md`, `LivingDocs/SSLD-017-modal-deployment-plan.md` |
| FACT-0095 | 2026-11-19 | Mixed first-chunk token lengths in one voice profile call do not fail. The server uses the normal voice path for that call and keeps the same profile voice. Real engine test: `"Hi."` and `"Please read this sentence."` returned 13,440 and 36,480 samples at `max_frames=64`. No overrun. A uniform profile batch still uses the conditioned path. | Project | CURRENT | `.stageset/runs/20261119-195442-RUN-02.md`, `.stageset/runs/20261119-195442-RUN.md` |
| FACT-0096 | 2026-11-19 | The server defaults match the final T4 point: `ARSENAL_MAX_BATCH=192`, `ARSENAL_MAX_ROWS=224`, `ARSENAL_MAX_QUEUE=256`, `ARSENAL_MAX_FRAMES=192`. Boot prewarm is on (B=192, 1 frame) and took 350.9 ms. Boot to readiness was 7 s. An over-limit `max_frames` returns 413, not 500. HEALTH shows `prewarm_ms`. | Project | CURRENT | `.stageset/runs/20261119-200913-RUN.md`, `.stageset/runs/20261119-200913-RUN-02.md` |
| FACT-0097 | 2026-11-19 | `/tts/stream` returns raw `audio/L16` PCM chunk by chunk. Real engine, 96 frames: TTFB 82.9 ms, total 974.7 ms. The full `/tts` call took 896.6 ms. `/metrics` records first-chunk p50 80.74 ms. The first PCM chunk arrives well before generation ends. | Project | CURRENT | `.stageset/runs/20261119-201435-RUN.md` |
| FACT-0098 | 2026-11-19 | Long-text chunk coverage passes on six hard text shapes: multi-sentence, one long sentence, abbreviations, mixed language, punctuation, and a 156-word repeat. Word order is exact. All frame estimates fit 192. The 156-word text gives 13 chunks, 1,038,720 samples, and 0.305 GiB peak at B=1. | Project | CURRENT | `.stageset/runs/20261119-203327-RUN.md` |
| FACT-0099 | 2026-11-19 | Long text through the HTTP path with a conditioned profile passes. A 4-chunk text returns a 664,364-byte WAV and a 637,440-byte PCM stream. First-chunk p95 is 110.4 ms. The profile is loaded. The default stream stays unconditioned. | Project | CURRENT | `.stageset/runs/20261119-203327-RUN-02.md` |
| FACT-0100 | 2026-11-19 | Chunk joins have no objective click. Three joins in a 4-chunk text. Join jumps are 0.00018, 0.00107, 0.00021; global p99.9 jump is 0.035. RMS does not drop. WAVs are saved for the owner listening gate. Carried state is not implemented; keep independent chunks unless listening finds a defect. | Project | CURRENT | `.stageset/runs/20261119-203327-RUN-03.md` |
| FACT-0101 | 2026-11-19 | `/tts/stream` has a 64-chunk bound. A full queue sets the job stop event and counts one `slow_clients` event. A slow reader probe delivered fewer chunks than the engine produced, with queue depth 0. | Project | CURRENT | `.stageset/runs/20261119-203427-RUN.md` |
| FACT-0102 | 2026-11-19 | B=224 with `max_frames=192` fits on T4 after stray servers are stopped. Peak allocated 12.303 GiB, reserved 12.475 GiB, free 1.952 GiB. All 224 rows produce audio. | Project | CURRENT | `.stageset/runs/20261119-205020-RUN.md` |
| FACT-0103 | 2026-11-19 | HTTP load now meets the gate. 160 requests in 5 bursts of 32, mixed profiles and text lengths. First-chunk p50 173.68 ms, p95 226.66 ms, 0 errors. Burst RTF 0.024-0.029. Fixes: 100 ms batch window, one text chunk per job, per-row voice batching for mixed profiles in the normal path. | Project | SUPERSEDED | `.stageset/runs/20261119-205020-RUN-02.md` |
| FACT-0104 | 2026-11-19 | Mixed voice profiles can run in one normal-path GPU call with per-row voice tensors. The conditioned fast path still needs one profile id and uniform first-chunk token lengths. The server exposes `last_errors` in `/metrics`. All earlier probes pass after the scheduler change. | Project | CURRENT | `.stageset/runs/20261119-205020-RUN-02.md`, `.stageset/runs/20261119-205020-RUN-03.md` |
| FACT-0105 | 2026-11-19 | B=224 with a 40 ms batch window and 224-client bursts fails the TTFA gate. 448 requests: p50 2511.55 ms, p95 6047.72 ms. Queue p50 733.84 ms. RTF 0.019-0.022. A 40 ms window is too short for 224 arrivals. | Project | SUPERSEDED | `.stageset/runs/20261119-211244-RUN.md` |
| FACT-0106 | 2026-11-19 | A priority queue runs first text chunks before continuations. The default batch window is 180 ms. The 32-client gate passes: 160 requests, p50 254.96 ms, p95 321.32 ms, 0 errors. Server first-chunk p95 283.55 ms. | Project | SUPERSEDED | `.stageset/runs/20261119-211244-RUN-02.md` |
| FACT-0107 | 2026-11-19 | The batch worker waits for 32 jobs or a 300 ms cap. First chunks have priority. Three 32-client runs pass: p95 205.76 ms, 289.30 ms, 191.96 ms. Final p50 161.64 ms. | Project | SUPERSEDED | `.stageset/runs/20261119-213049-RUN.md`, `.stageset/runs/20261120-001820-RUN.md` |
| FACT-0108 | 2026-11-19 | B=224 with target 224 and a 40 ms window still fails. 448 requests: p50 7854.12 ms, p95 13574.29 ms, queue p50 1630.16 ms, 0 errors. A 40 ms window is not valid for 224-client bursts. | Project | CURRENT | `.stageset/runs/20261119-213050-RUN.md` |
| FACT-0109 | 2026-11-19 | Owner decision: dislike point is `2026-11-19T20:50:20+05:30`. Before it, the verified T4 figure was B=224 p95 112.2 ms, max 118.6 ms, RTF 0.824, plus a 30-burst p95 119.9 ms. Everything after this point is disliked unless revalidated against that baseline. A secondary checkpoint is `2026-11-19T20:11:00+05:30`, when the server default max batch became 192. | Project | CURRENT | `.stageset/sessions/maintenance-owner-dislike-point.md`, `Ideas/IDEA-0005-long-text-and-production-readiness.md` |
| FACT-0110 | 2026-11-20 | The 32-client HTTP gate passes after the burst recovery: 160 requests, client first p95 340.55 ms, p50 153.33 ms, server request-first p95 293.97 ms, 0 errors, RTF below 1.0. Changes: async probe with fixed `ARSENAL_LOAD_LIMITS`, drain-first batching, one conditioned group when all profiles match else one mixed group, one batched conditioner call for per-row voices, text chunk cache, and `chunks_for` off the event loop. | Project | CURRENT | `.stageset/runs/20261120-001820-RUN.md` |
| FACT-0111 | 2026-11-20 | The direct B=224 model path did not regress. Three bursts of 224 rows give first-emit p95 97.748 ms, p50 86.015 ms, max 98.105 ms, 672/672 rows under 350 ms. This is below the pre-dislike 112.2 ms baseline. | Project | CURRENT | `.stageset/runs/20261120-001821-RUN-02.md` |
| FACT-0112 | 2026-11-20 | The 224-client HTTP gate still fails with one conditioned profile. 448 requests: client first p50 5027.67 ms, p95 7379.23 ms, 0 errors. Server request-first p50 1730.93 ms, p95 3166.14 ms. Server queue p50 1157.38 ms. The client sees the first chunk about 3.3 s after the server sends it. The model is not the limit. The limit is HTTP ingress plus head-of-line blocking on one 4-vCPU host. | Project | CURRENT | `.stageset/runs/20261120-001821-RUN.md` |
| FACT-0113 | 2026-11-19 | Post-dislike regressions found in the server and probe. `_group_key` returned `None`, so all profiles mixed and used the slow normal path. `ARSENAL_BATCH_TARGET` default 32 capped 224-client batches at 32 rows. The probe lost `httpx.Limits` and never read `ARSENAL_LOAD_LIMITS`. `_build_prefixes_with_voices` made one conditioner GPU call per row. | Project | CURRENT | `.stageset/runs/20261120-001820-RUN.md`, `.stageset/runs/20261120-001821-RUN.md` |
| FACT-0114 | 2026-11-20 | Status snapshot at 2026-11-20T00:45:32+05:30. Direct B=224: p95 97.7 ms PASS (FACT-0111). HTTP 32 clients: p95 340.6 ms client, 294.0 ms server PASS (FACT-0110). HTTP 224 clients: FAIL, client p95 7379 ms and server p95 3166 ms window 700, best server p95 1145 ms window 50 (FACT-0112). Post-dislike regressions reverted (FACT-0113). Model compute did not regress. 224 HTTP remains blocked by head-of-line and ingress on 4 vCPU. | Project | CURRENT | `.stageset/sessions/maintenance-status-2026-11-20.md` |
| FACT-0115 | 2026-11-20 | Steps 1,2,4 ramp (1 uvicorn worker, uvloop, httptools, backlog 1024, no access log, server cores 0,1, probe cores 2,3, 1 conditioned profile, warm keep-alive, barrier, 2 bursts): B<=37 passed with window 150 ms. B=32 srv p95 279.9 cli 327.2 q 150.5; B=36 srv 253.8 cli 310.5 q 150.3; B=37 srv 241.0 cli 315.0 q 148.7 (0 err, RTF<=0.038). B=38 failed: srv 1802.3 cli 1979.3. Max B with server and client p95 <= 350 ms is 37 on this 4-vCPU T4 host. | Project | CURRENT | `.stageset/runs/20261120-013315-RUN.md` |
| FACT-0116 | 2026-11-20 | Step 4 window sweep at B=224 (same host): best server p95 1542.1 ms at window 10 ms (client 5627.9, queue 3692.7, 0 err, RTF 0.028); window 50 gave server 2364.0/client 6408.3/2 errors. No tested window met 350 ms. Step 2 uvloop/httptools A/B was noisy. Step 3 (continuous batching) not coded; go/no-go requires skeleton plan and owner approval. | Project | CURRENT | `.stageset/runs/20261120-013315-RUN-02.md` |
| FACT-0117 | 2026-11-20 | HTTP cliff diagnosis (timeline, `ARSENAL_TIMELINE=1`): no-HTTP B38 req p95 95.7 ms, queue 1.9 ms (B48 104.7/2.3 ms, `BatchWorker` OK) but HTTP B38 `submit_to_batch_start` p95 2272 ms, srv p95 2403 ms, cli 2614 ms (q 2260 ms). Jumping stage is pre-execution queue wait; model micro-stages stable. `top -H`: probe ~100% CPU, server batch thread starved on 4 vCPU. Unpinned/`ARSENAL_TORCH_THREADS` 1|2 gave no safe gain (B32/37 regressed or unstable). Max B stays 36-37 (boundary unstable). B=224 best srv 1473-2138 ms, cli 4911-5679 ms, FAIL. Step 3 continuous batching NO-GO on this host; evidence is host CPU starvation/ingress contention. | Project | CURRENT | `.stageset/runs/20261120-023937-RUN.md`, `probes/out/timeline_main2.json`, `probes/out/diag_nohttp_w150_v2.json`, `probes/out/topH_b224.txt` |

| FACT-0118 | 2026-11-20 | The Arsenal TTS Modal app deploys on one T4. `modal deploy Code/deploy/modal_app.py` serves `/health`, `/tts`, and `/tts/stream` at `https://tushar-ps2--arsenal-tts-t4-serve.us-east.modal.run`. Cold `/health` 200 took 17.3 s. Prewarm was 255.0 ms. Default `/tts` returned a 126,764-byte WAV. Profile `v1` returned a 96,044-byte WAV. An unknown profile returned 400. The image uses `pocket-tts==4.0.1` and torch 2.15.0. The voice cache and profiles are in the `arsenal-tts-cache` Volume at `/cache`. | Project | CURRENT | `.stageset/runs/20261120-132514-RUN.md` |
| FACT-0119 | 2026-11-20 | The direct model path is fast on a Modal T4. `direct_bench` B=32, 3 bursts: first emit p50 45.33, 33.78, 33.72 ms. Wall was 1218, 1169, 1107 ms. No HTTP. | Project | CURRENT | `.stageset/runs/20261120-132514-RUN.md` |
| FACT-0120 | 2026-11-20 | The public Modal URL adds about 188 ms per request from this Kaggle host with keep-alive. A cold `/health` is about 365 ms. The 32-client HTTP gate fails with an external prober: client first p50 1876.5 ms, p95 2151.1 ms, 0 errors (3 bursts x 32). | Project | CURRENT | `.stageset/runs/20261120-132514-RUN.md` |
| FACT-0121 | 2026-11-20 | The 32-client HTTP failure on Modal is batch arrival spread, not model or chunk cost. Server metrics: `chunk_ms` p95 2.9 ms, `batch_size` p50 14 and max 30, `batch_spread_ms` p50 133.8 and p95 1379.9, `batch_wait_ms` p95 1480.6. Small early batches run serially. Late jobs wait for the prior batch. A 50 ms batch window made it worse (p50 934 ms). | Project | CURRENT | `.stageset/runs/20261120-132514-RUN.md` |
| FACT-0122 | 2026-11-20 | Do not run `modal run` on a function in the same app name as a deployed app. It stops that deployment. Put helper functions in a separate app. The working layout is `arsenal-tts-t4` for `serve` and `arsenal-tts-dev` for `build_assets`, `probe`, and `direct_bench`. Stop the GPU with `modal app stop arsenal-tts-t4 -y`. After the stop, no containers remain. | Environment | CURRENT | `.stageset/runs/20261120-132514-RUN.md` |

| FACT-0123 | 2026-11-20 | In-container T4 probe (ASGI selfprobe, no public proxy) shows ingress is not the 224 bottleneck. At B=224, handler offset p95 is 154 to 364 ms and batch spread is low when batches are full. App config: cpu=8, memory 16384, `@modal.concurrent(max_inputs=256)`. GPU stopped after tests. Idle VRAM 246 MB allocated, 1090 MB reserved. | Project | CURRENT | `.stageset/runs/20261120-142010-RUN.md` |
| FACT-0124 | 2026-11-20 | T4 B=224 at `max_frames=192` hits CUDA OOM (peak ~14.0 GB, allocator near 14.6 GB limit). With `expandable_segments:True` and `torch.cuda.empty_cache()` between bursts, B=224 fits at `max_frames=160` (peak 12440 MB, server p95 442 ms, 224/224, 0 errors, 1 burst) and at `max_frames=128` (10194 MB, 464 ms). HTTP does not add GPU memory. | Project | CURRENT | `.stageset/runs/20261120-142010-RUN.md` |
| FACT-0125 | 2026-11-20 | B=224 sustained on T4 is not stable at 350 ms. At `max_frames=160` with `empty_cache`, 3 bursts x 224 give server first-chunk p95 1262 ms, 672/672 completed, 224/224 batches, 0 errors, peak 12504 MB. Timeline p95: `handler_to_chunks_done` 364 ms, `cond_to_flow0` 781 ms, `mimi0_done_to_first_emit` 4371 ms. | Project | CURRENT | `.stageset/runs/20261120-142010-RUN.md` |
| FACT-0126 | 2026-11-20 | In-container B sweep at `max_frames=192`, 1 burst: B=64 p95 400 ms (4384 MB), B=128 p95 422 ms (8535 MB), B=192 p95 800 ms (12591 MB), all full batches, 0 errors. Growing stages at high B: text chunking and `cond_to_flow0` (plus first-emit tail). Direct bench first-emit is lower; server path adds chunking and model-stage cost. | Project | CURRENT | `.stageset/runs/20261120-142010-RUN.md` |
| FACT-0127 | 2026-11-20 | Call-mode foundation modules exist and pass their checks. `Code/batch/job_classes.py` selects `call_first` before `call_cont` before `normal`, never mixes classes, applies the busy cap, and enforces `max_rows`. `Code/batch/call_chunker.py` splits at the first clause, uses 6 words for text without punctuation, caches one split per key, and keeps the cache bounded. Server wiring is not done. | Project | CURRENT | `.stageset/runs/20261120-225006-RUN.md`, `.stageset/runs/20261120-225006-RUN-02.md`, `.stageset/runs/20261120-225006-RUN-03.md`, `.stageset/runs/20261120-225006-RUN-04.md` |
| FACT-0128 | 2026-11-20 | Call-mode server wiring is in place and passes fake-engine checks. `Code/batch/server.py` has one priority queue per job class, a busy cap while call sessions are active, no mixed-class batches, `call_first` metrics, and a `/ws/tts` endpoint with start, text, flush, and cancel. CHECK-CALL-WS-01 and CHECK-SERVER-01 PASS. Debug routes `/debug/callramp`, `/debug/callmixed`, and `/debug/callcancel` are not added. Real-model call checks are not run. | Project | CURRENT | `.stageset/runs/20261120-225605-RUN.md`, `.stageset/runs/20261120-225605-RUN-02.md` |
| FACT-0129 | 2026-11-20 | `Code/batch/server.py` revision 10 passes fake-engine checks. `?mode=call` on `/tts/stream` routes to call chunking and call classes. Metrics include `first_chunk_ms_by_class` and `call_first_wait_behind_normal_ms`. `flush` closes `/ws/tts`. Debug routes `/debug/callramp`, `/debug/callmixed`, and `/debug/callcancel` run when `ARSENAL_DEBUG=1`. CHECK-CALL-WS-01 and CHECK-SERVER-01 PASS. Real-model call checks are not run. | Project | CURRENT | `.stageset/runs/20261120-231125-RUN.md`, `.stageset/runs/20261120-231125-RUN-02.md` |
| FACT-0130 | 2026-11-20 | Local T4 call ramp (in-process, GPU 0, no Modal) shows B=128 passes 350 ms first chunk with 0 errors (best p95 302.65 ms, `max_frames=32`, `window=5`). B=224 fails 350 ms in all tested cells (best p95 459.25 ms, `max_frames=24`, `window=25`). No cell passed 200 ms. B=64 best p95 ~213 ms. No OOM. | Project | CURRENT | `.stageset/runs/20261120-231834-RUN.md`, `probes/out/callramp_b*_mf*_w*.json` |
| FACT-0131 | 2026-11-20 | Local T4 call debug probes: cancel cleanup passed at B=128 (`cancel_frac=0.5`, active 0, queue 0, alloc delta +12.9 MB). Mixed `call=128, normal=32` had 0 errors but call first-chunk p95 567.22 ms and normal p95 5808.98 ms, so the mixed gate failed. | Project | CURRENT | `.stageset/runs/20261120-231834-RUN-02.md`, `probes/out/callmixed_c128_n32.json`, `probes/out/callcancel_b128.json` |
| FACT-0132 | 2026-11-20 | Normal HTTP regression gate passed after call-mode changes on local T4 (GPU 0). `probe_http_load.py` with 5 bursts x 32: 160 requests, client first-chunk p95 226.39 ms, 0 errors. | Project | CURRENT | `.stageset/runs/20261120-232020-RUN.md` |
| FACT-0133 | 2026-11-20 | Local T4 measurement fix: `debug/callramp` reports per-stream `first_byte_ms` and supports `first_only`. Test A (first-only, mf16 w5, 6-word text): B=64/128/224/288/384/512 first-byte p95 322.5/331.0/381.5/697.7/788.0/1170.9 ms. Test B (full): B=64/128/224 first-byte p95 90.5/116.4/143.6 ms. Sub-batch at B=224 best was 224 (146.6 ms) vs 112 (366.7 ms). Sweep B=224 best first-byte p95 137.7 ms (`mf24 w0`) and 138.7 ms (`mf12 w5`). No truncation at mf 12-32. Mixed 128 call first-only + 32 normal: call first-byte p95 581.4 ms, normal 826.4 ms. 5 seam WAVs saved. Modal not run (no module/credentials). | Project | CURRENT | `.stageset/runs/20261120-233425-RUN.md`, `probes/out/call_test_a.json`, `probes/out/call_test_b.json`, `probes/out/call_subbatch.json`, `probes/out/call_sweep.json`, `probes/out/callmixed_first_only_c128_n32.json`, `probes/out/call_seam_*.wav` |

| FACT-0134 | 2026-11-20 | Local T4 in-process call formation (mf8, Q3/H40, 2 warm, 10 reps, `formation_grace_local.json`): B=256 grace10 gives 10/10 single-batch [256], median p50/p95 197.35/199.07 ms, spread 11.36 ms, 0 err. B=320 grace5 9/10 [320] 241.56/246.56 ms (spread 38.38) but grace10 8/10 with 344.38 ms spread; B=384 grace5 9/10 [384] 281.53/285.62 ms (spread 202.36), grace10 8/10 285.62/288.78 ms (spread 37.54). 256 stable <350; 320/384 median near <350 with occasional splits/tails. | Project | CURRENT | `Code/probes/out/formation_grace_local.json`, `.stageset/reports/20261120-call-mode-complete/formation_grace_local.json`, `.stageset/runs/20261121-020840-RUN.md` |
| FACT-0135 | 2026-11-20 | Local T4 sustained Poisson 30s (mf8, Q3/H10, `trust_poisson_30s.json`): 64/s p50/p95 115.83/201.29 ms (5.82 batches/s, rows p50 10, q95 12); 128/s 137.85/238.88 (5.12/s, 24, 27); 224/s 186.00/324.14 (4.13/s, 53, 58, ~219 rows/s) <350; 288/s 214.46/366.97 (3.67/s, 76, 75, ~279 rows/s) >350. 0 errors. Truncation check: 8 short call clauses fit at mf6/mf8/mf16 with no truncation observed; mf8 vs mf6 continuity WAV comparison not saved. | Project | CURRENT | `Code/probes/out/trust_poisson_30s.json`, `.stageset/reports/20261120-call-mode-complete/trust_poisson_30s.json`, `.stageset/runs/20261121-020840-RUN.md` |
| FACT-0136 | 2026-11-20 | Added `Code/probes/call_load_client.py` (separate-process WS `/ws/tts` burst/Poisson load gen, first-byte; later connect/started timing, taskset-pinnable) and `Code/probes/probe_call_modal_run.py` + `Code/deploy/modal_app.py::call_probe` for Modal in-container runs (server pinned 0-3, client 4-7). Three Modal T4 8CPU runs executed then apps stopped (no active containers). | Project | CURRENT | `.stageset/runs/20261121-020840-RUN-02.md`, `.stageset/runs/20261121-020840-RUN-03.md`, `.stageset/runs/20261121-020840-RUN-04.md`, `.stageset/reports/20261120-call-mode-complete/` |
| FACT-0137 | 2026-11-20 | Modal T4 in-container diagnostics (mf8, Q3/H40 grace10): server-side `/debug/callramp` first-byte median p95 ~177-178/213-214/256-259 ms for B=256/320/384 on steady single-batch reps (<350) with outliers/splits (256 rep0 368-433 ms, 384 rep0 430-552 ms split [279,105]). Separate-process WS burst client median p95 ~1382-1383/1730-1742/1901-2029 ms for B=256/320/384 (0 err) while server call_first p95 ~427-577 ms; connect p50 ~142-431 ms, started p50 ~189-488 ms. Metrics showed active_call_sessions 133-228 and call_cont batches (debug first_only enqueued conts not drained). Poisson 256/320/384, burst 448, mixed 128+32, and clean isolated per-case JSON not captured. | Project | CURRENT | `.stageset/reports/20261120-call-mode-complete/summary.json`, `.stageset/reports/20261120-call-mode-complete/HANDOFF_20261121.md`, `.stageset/runs/20261121-020840-RUN-02.md`, `.stageset/runs/20261121-020840-RUN-03.md`, `.stageset/runs/20261121-020840-RUN-04.md` |
| FACT-0138 | 2026-11-21 | Local T4 call-mode fixes: `/debug/drain`, WS `first_only` does not enqueue continuations, burst client pre-connects+starts before barrier and measures send->first audio byte, server streams first call chunk frames over WS and flushes call-first batch when batch reaches active sessions. `python Code/probes/check_call_ws.py` PASS. | Project | CURRENT | `.stageset/runs/20261121-120307-RUN.md`, `.stageset/runs/20261121-120354-RUN.md` |
| FACT-0139 | 2026-11-21 | Local T4 burst, mf8, 4 warm/10 reps, fresh server, pre-connected WS, send->first (cli p95-of-p95): B=256 272.7 ms, B=320 343.2 ms, B=384 425.0 ms, B=448 483.1 ms, 0 errors. Batches/rep 1.07/1.00/1.07/1.00. Max B < 350 ms is 320. | Project | CURRENT | `.stageset/runs/20261121-120307-RUN.md`, `.stageset/reports/20261121-call-mode-local-maxb/results.json` |
| FACT-0140 | 2026-11-21 | Local T4 connect/start: TCP ~0.03 ms p50. Sequential WS handshake+start ~1.8 ms p50. Burst pre-connect+start p95: B256 223.9 ms, B320 295.7 ms, B384 337.0 ms, B448 434.4 ms. Concurrent handshake/accept contention dominates; sequential start has no large voice-setup cost. | Project | CURRENT | `.stageset/runs/20261121-120354-RUN-02.md` |
| FACT-0141 | 2026-11-21 | Local T4 Poisson 30 s, per-request WS connect+start, mf8: 256/s cli 2655/5024 ms p50/p95, connect 4301/7413, 186.3 rows/s, 0 err; 320/s 3142/5269, connect 8489/20992, 184.9 rows/s, 0 err; 384/s 3442/5543, connect 10523/27273, 185.3 rows/s, 1056 err. 350 ms gate not met. | Project | CURRENT | `.stageset/runs/20261121-120353-RUN.md` |
| FACT-0142 | 2026-11-21 | Local T4 mixed debug `/debug/callmixed?call=128&normal=32&first_max_frames=8&first_only=1`: call first-byte p50/p95 542.5/546.9 ms, normal 3164.2/3164.3 ms, 0 errors. Call 350 ms gate not met. | Project | CURRENT | `.stageset/runs/20261121-120353-RUN-02.md` |
| FACT-0143 | 2026-11-21 | Saved 10 joined call WAVs (3 chunks each): `Code/probes/out/call_mode/call_mf8_{0..4}.wav` (1.84-3.04 s) and `call_mf6_{0..4}.wav` (1.44-2.40 s). Objective scan: end-loud in mf8_3,mf6_0,mf6_3,mf6_4 and gap>250 ms in mf8_3. Owner listening not done. | Project | CURRENT | `.stageset/runs/20261121-120353-RUN-03.md` |
| FACT-0144 | 2026-11-21 | Modal credentials set (`modal token set`, modal 1.6.4). `python -m modal run Code/deploy/modal_app.py::call_probe` (app ap-iJgXvUPNrVc3JhNqNpPNpU, container ta-01M7YCPF4QEMHHBR6Y5TQ0QP8R) uploaded code and started, but input was canceled and no Modal case JSON was captured. | Environment | CURRENT | `.stageset/runs/20261121-120354-RUN-03.md` |
| FACT-0145 | 2026-11-21 | Call quality pass (naturalness-first): sentence-level chunker (`Code/batch/call_chunker.py`) - first chunk first complete sentence (cap ~25 words, long sentence split at strongest clause boundary), later chunks following sentences, no intra-sentence splits; `estimate_first_max_frames=tokens*3+16` clamp 24-192. Server logs per WS chunk text/frames_cap/cap_hit/eos/audio_sec and asserts text integrity; HTTP call mode smoothed with audio_join. Listening pack `Code/probes/out/quality/call_live_1..5.wav` (WS real server, 5 texts) has 2 sentence-boundary chunks each, 0 cap-hit, integrity true, speech ratio 0.923-1.094 vs refs. Owner ear: mid-phrase/greeting splits fixed; remaining pauses model-internal (accepted option 3). B-ceiling/Modal/mixed/overhead parked until owner listening gate. Burst/Poisson re-measure script `/tmp/run_quality_measure.py` launched; check `/tmp/qm_results.json`. | Project | CURRENT | `.stageset/runs/20261121-123900-RUN.md`, `.stageset/sessions/coding-call-quality-sentence-level.md`, `Code/probes/out/quality/manifest_live.json` |
| FACT-0146 | 2026-11-21 | Call quality finalization: short utterances (<=35 words) stay single chunk; stream pause compression `Code/batch/pause_compress.py` env-gated `ARSENAL_CALL_PAUSE_MAX_MS` default 250ms wired into WS/HTTP (HTTP skips join smoothing/compression for single-chunk). Listening pack `Code/probes/out/quality/call_live_1..5.wav` + manifest ready; owner accepted compression, listen pending. Pause diagnosis (5 samples, same text/voice, 62 token ids identical in A/B): A single-shot normal max-gap p50 304ms at 6.03s vs B call cap192 359ms at 3.67s; C cap132 441ms, D cap128 427ms, E normal cap 417ms. A vs B differs -> call path cause (single chunk/call queue/cap), not batching/padding. No no-B-cost fix applied (needs approval). Compression CPU ~8.5-9.7ms per 1.5s audio. B/Poisson re-measure NOT captured: `call_load_client`/Poisson prober hangs local and Modal; all Modal apps stopped, 0 containers. Pushed commits: 94a2e57 f0e35ef 20372b1 800313b 6ce4aa7 a29b457. | Project | CURRENT | `.stageset/runs/20261121-121500-RUN.md`, `.stageset/reports/20261121-call-mode-local-maxb/results.json` |
| FACT-0147 | 2026-11-22 | SSLD-022 Phase 0, B=64, warm repetitions only: same long text first-frame p95 is `legacy` 97.26 ms, `sentence` 122.10 ms, `utterance` 181.31 ms; mixed short+long text is `sentence` 284.62 ms, `utterance` 337.57 ms. Warm batch wall p50 is 6201 to 6662 ms for the 18 s text. In mixed B=64, short rows end at 881.56 to 916.23 ms while long rows end at 7542.85 to 7947.47 ms. The first repetition is cold (~1 s) and must not be used for latency gates. | Project | CURRENT | `.stageset/runs/20261122-142726-RUN.md` |
| FACT-0148 | 2026-11-22 | Owner listening gate for SSLD-022: the fixed B=64 `utterance` and `sentence` WAVs in `Code/probes/out/natural_stream/` have matching quality. The owner reported no meaningful difference. `sentence` is the default quality mode because it has lower warm first-frame time (122.10 ms vs 181.31 ms at B=64). `utterance` stays as the low-load fallback. High-B behavior is not yet proven. | Project | CURRENT | `.stageset/sessions/coding-ssld-022-listen-gate.md` |
| FACT-0149 | 2026-11-22 | Real `/ws/tts` on local T4, refHD voice, same long text: `sentence` first byte 247.42 ms, 18.16 s audio, 3 chunks, 0 cap_hit; `utterance` first byte 180.57 ms, 17.28 s, 1 chunk, 0 cap_hit. Quality modes sent raw frames. A cap_hit attribution bug was fixed to read the mode stream truncation rows. | Project | CURRENT | `.stageset/runs/20261122-150820-RUN.md` |
| FACT-0150 | 2026-11-22 | Randomized WS A/B, 20 warm pairs, same long text, local T4: `sentence` first-byte p50 179.11 ms p95 186.13 ms; `utterance` p50 178.79 ms p95 182.26 ms. No meaningful first-byte difference. Prior single-run 181 vs 247 ms was warm/cache noise. | Project | CURRENT | `.stageset/runs/20261122-151455-RUN.md` |
| FACT-0151 | 2026-11-22 | Phase 2 B-ramp, local T4, `/debug/callramp` first_only=1, short text, 3 reps, warm reps 1-2: `sentence` p95 med 193.1/208.5/235.5/260.9/209.6 ms at B=32/64/96/128/224 (single batch, 0 err); B=320/448 split with 361-1597 ms tails. `utterance` 192.6/223.2/240.9/271.6/217.7 ms at B=32-224; B=320/448 split. Max stable 350ms gate: B=224. 200ms gate: B<=64. 100ms not met. | Project | CURRENT | `.stageset/runs/20261122-152530-RUN.md` |
| FACT-0152 | 2026-11-22 | Phase 4 cap probe, local T4, cap 640, `window=5` ms forced, first_only=1, `first_max_frames=8`, 4 reps, 24 rows, 0 errors: warm `sentence` B=224 splits into a 3-4 row early batch plus 220-221 rows, p95 378.62-481.74 ms; `sentence` B=320 splits into a 2-3 row early batch plus 317-318 rows, p95 452.18-561.91 ms; `utterance` B=224 is one 224-row batch, p95 189.63-234.37 ms; `utterance` B=320 is one 320-row batch in 2 of 3 warm reps at p95 266.36 and 307.97 ms, and splits into [252, 68] at p95 684.99 ms in the third. A 640 cap does not prevent the tiny early batch when the window is 5 ms. | Project | CURRENT | `.stageset/runs/20261122-192327-RUN.md` |
| FACT-0153 | 2026-11-22 | Phase 4 formation probe, in-process ASGI, cap 640, 4 policies, 72 rows, 0 errors. `default` (window 150, no quiet) gave one batch at every B for both modes, but warm p95 was `sentence` 305.6/309.7 at B=224, 379.1/380.4 at B=320, 483.1/514.4 at B=448; `utterance` 339.4/341.0, 397.6/407.4, 508.3/509.4. `q2h30` gave one batch for `utterance` B=320 at p95 272.5/282.9 but `sentence` B=320 split [1,319] at 455.4/466.5. `q2h20` and `q3h40` split in most warm rows. No policy gave one batch in every warm row under 350 ms at B=448. The run report CHECK used ANY warm row, so its winner list is broad; only `q2h30` `utterance` B=320 had all warm rows single-batch under 350 ms. In-process p95 is not a real-server gate (assumption A-50 is unconfirmed). | Project | CURRENT | `.stageset/runs/20261122-193729-RUN.md` |
| FACT-0154 | 2026-11-22 | Phase 4 real-server confirmation, separate-process uvicorn, cap 640, default window 150 ms, `BATCH_TARGET` left at the cap, 36 rows, 0 errors. B=320 formed one batch in all 4 warm rows for both modes. Warm p95: `sentence` B=224 315.6-321.2, B=320 389.1-413.1, B=448 500.9-522.6; `utterance` B=224 340.9-385.6, B=320 420.6-423.6, B=448 524.3-714.8. So the B=320 split is gone, but the 350 ms gate is not met at B=320. The first-byte time includes the full 150 ms window wait because `target` was 640 and B<640 never reaches it. B=224 `sentence` is under 350 ms; `utterance` B=224 is borderline. | Project | CURRENT | `.stageset/runs/20261122-195007-RUN.md` |
| FACT-0155 | 2026-11-22 | Phase 4 quiet probe, real server, cap 640, B=320, 4 policies, 48 rows, 0 errors. No policy passed. `target64` split and p95 652.06. `q2h20_nb/q2h30_nb/q3h40_nb` with buckets off still split `[1,319]`; max p95 810.74/663.69/829.21. Cause: `_collect_call_first_quiet` early break `active_call_sessions > 0 and len(batch) >= active_call_sessions` dispatches a 1-row batch. | Project | CURRENT | `.stageset/runs/20261122-195737-RUN.md` |
| FACT-0156 | 2026-11-22 | Phase 4 quiet fix probe, real server, cap 640, B=320, 2 policies, 24 rows, 0 errors. `ARSENAL_CALL_FIRST_MIN_EARLY=32` removed `[1,319]` but small early splits remain (`[2-6,314-318]` sentence, mixed utterance). No policy passed 350 ms on all warm rows. q2h30_nb warm worst p95 588.19; q3h40_nb 587.05. Some utterance `[320]` rows were 260-317 ms but not consistent. | Project | CURRENT | `.stageset/runs/20261122-200804-RUN.md` |
| FACT-0157 | 2026-11-22 | Real WS burst gate, dedicated client, one pre-connected set, 2 warmups and 4 measured reps, `sentence` raw frames, default `BATCH_TARGET=32`, SHA-256 bound output: 224 ms p50 414.74 p95 469.51 errors 0; 320 ms p50 523.11 p95 587.03 errors 0. Attempts 1 and 2 are not used. | Project | CURRENT | `.stageset/runs/20261122-230000-RUN.md` |

| FACT-0158 | 2026-11-23 | WS low-latency gate on current app, sentence mode, cap 640, target 640, max_frames=8, quiet 50, hard cap 300, grace 20. B224 p50 353.73 p95 400.71 wait 28.57 errors 0; B320 p50 499.49 p95 578.84 wait 35.40 errors 0; B384 p50 595.91 p95 670.06 wait 40.57 errors 0. B=320 gate False. Max B under 350 ms None. | Project | CURRENT | `.stageset/runs/20261123-000000-RUN.md` |
| FACT-0159 | 2026-11-22 | B sweeps on current app, sentence mode with about 40 frames, pre-connected WS, first-sound clock only, 2 warmups and 4 measured reps. Default voice: 100 ms gate B=44 (p95 99.85, next B=48 103.37); 200 ms gate B=96 (192.81, next B=128 234.07); 300 ms gate B=160 (287.41, next B=192 340.38). Conditioned voice v1 with server on cores 0-2 and client on core 3: 100 ms B=48 (91.12, next B=64 113.17); 200 ms B=128 (192.15, next B=160 241.72); 300 ms B=192 (274.30, next B=224 317.10); 350 ms B=256 (343.77, next B=320 437.09). All rows 0 errors. Raw data in `Code/probes/out/ws_burst_gate/sweep_20261122-232457.json`. | Project | CURRENT | `.stageset/runs/20261122-232457-RUN.md` |
| FACT-0160 | 2026-11-22 | Code check: three call modes are implemented at `Code/batch/server.py:49` as `sentence`, `utterance`, and `latency`. Quality caps are 224, 512, and 192. The old 2026-11-21 B=320 result at 343.2 ms used an 8-frame first chunk from an older server revision. Current `sentence` overrides the client frame count to the quality cap and uses about 40 frames. B=320 under 350 ms is not reproducible on current code. Modal was not used in that old run; it was local T4 with 4 vCPU. Owner decision: use `sentence` mode with the about-40-frame first chunk for WS going forward, keep all three modes selectable from the API payload, and make no app code change. | Project | CURRENT | `.stageset/runs/20261122-232457-RUN.md` |
| FACT-0161 | 2026-11-22 | Owner decision for the web latency experiment: the optimal first chunk is 24 frames (first_frames), then the remaining text is synthesized with sentence-based chunks and the sentence quality cap. In latency mode the WS handler keeps the first chunk on the latency stream with the user cap and pause compression, and submits all later chunks as `sentence` mode. Verified on local T4: cap 24 gave first chunk 16 frames 1.28 s then sentence chunks 33/41 frames 2.64/3.28 s, all EOS and no cap hit. | Project | CURRENT | `.stageset/sessions/coding-latency-then-sentence.md` |
| FACT-0162 | 2026-11-22 | B sweep for the latency tier with 24 first frames, real WS pre-connected clients, quiet formation, first-sound clock, 0 errors on all rows. Default voice: 100 ms gate not met; 200 ms gate max B=48 (p95 152.75 ms, next B=64 211.73 ms); 350 ms gate max B=96 (p95 263.15 ms, next B=128 356.32 ms). Conditioned v1: 100 ms gate not met; 200 ms and 350 ms gates max B=64 (p95 178.49 ms). The 100 ms gate is not reachable at 24 first frames with either voice. | Project | CURRENT | `.stageset/runs/20261122-202152-RUN.md` |
| FACT-0163 | 2026-11-22 | Holdback A/B on the 24-frame latency tier, conditioned v1, B=48, 0 errors: holdback 50 ms p50 108.14 p95 186.26; holdback 8 ms p50 92.25 p95 177.58; holdback 0 ms is broken because Python `buf[:-0]` is empty so the compressor never emits until final flush. The 50 ms holdback adds about 16 ms to p50. The earlier explanation that holdback caused the full gap against FACT-0159 (91 ms) was wrong. FACT-0159 used sentence mode with about 40 frames and no compressor; the 24-frame sweep used latency mode with a compressor. The full gap is not attributed; a controlled A/B against sentence mode on the same server is needed. `ARSENAL_CALL_HOLDBACK_MS` now controls the value, default 50. | Project | CURRENT | `.stageset/runs/20261122-204000-RUN.md` |
| FACT-0164 | 2026-11-23 | Sentence mode re-measured on GPU 0 with two T4 servers running in parallel (sentence on cores 0-1, latency on cores 2-3). Pre-connected WS, first-sound clock, 2 warmups, 4 reps, 0 errors on 28 rows. Max B under 100/200/300/350 ms: default 32/64/128/160; conditioned v1 32/128/192/256. At B=320, default p50 551.46 p95 698.33 ms and conditioned p50 328.32 p95 381.97 ms. At B=8, conditioned is slower by about 19 ms p50. The conditioned voice still holds from B=48 upward. Three single-rep outliers raised p95 at default B=256, cond B=160, and cond B=224. | Project | CURRENT | `.stageset/runs/20261123-153127-RUN.md` |
| FACT-0165 | 2026-11-23 | The 24-frame latency tier re-measured on GPU 1 in the same parallel setup. Pre-connected WS, first-sound clock, 2 warmups, 4 reps, 0 errors on 28 rows. Max B under 100/200/300/350 ms: default 8/48/64/96; conditioned v1 none/48/64/128. At B=256, default p50 438.31 p95 797.89 ms and conditioned p50 297.26 p95 565.78 ms. At B=8, conditioned is slower by about 25 ms p50. The 100 ms gate is not met by the conditioned voice. CPU sharing with the second server may add delay; this is not proved. | Project | CURRENT | `.stageset/runs/20261123-153127-RUN-02.md` |
| FACT-0166 | 2026-11-23 | Single-server recheck of sentence mode on GPU 0, both voices, B=32/44/48/64, 0 errors. Conditioned v1 at B=48 is p50 81.98 ms and p95 94.93 ms, under the 100 ms gate. Default at B=48 is p50 86.19 ms and p95 95.10 ms. Conditioned queue wait at B=48 falls from p50 19.52 / p95 101.07 ms in the parallel run to p50 5.36 / p95 16.48 ms with one server. The move of the 100 ms gate from B=48 to B=32 in FACT-0164 is therefore caused by CPU contention from two servers on 4 vCPU, not by app code or by the voice. | Project | CURRENT | `.stageset/runs/20261123-154453-RUN.md` |
| FACT-0167 | 2026-11-23 | Cause of the 24-frame latency first-sound tail is the WS send path, not batch formation or engine work. One server, B=48, default voice: `call_first_ms` p50/p95 is 75.77/110.61 ms for sentence and 76.56/108.56 ms for latency; `call_first_wait_ms` p50 is 5.31/5.92 ms. But `ws_after_emit_ms` max is 12.41 ms for sentence and 204.07 ms for latency, and client p95 is 101.92 vs 176.73 ms. `StreamPauseCompressor.push` returns no audio while the last buffered sample is near silence (`Code/batch/pause_compress.py:103-104`). Sentence mode sends raw frames; latency mode sends the first chunk through this compressor. Holdback 50 ms to 8 ms A/B leaves p95 almost unchanged (B=48: 183.17 to 181.65 ms), so holdback is not the cause. | Project | CURRENT | `.stageset/runs/20261123-155942-RUN.md` |
| FACT-0168 | 2026-11-23 | Latency onset fix applies only to the WS latency chunk. The first PCM frame is sent raw before the pause compressor starts. Later frames still use the compressor. One server, B=48, default voice: latency `ws_after_emit_ms` max falls from 204.07 ms to 14.64 ms and client p95 falls from 176.73 ms to 108.98 ms. Sentence path is unchanged; sentence p95 was 101.92 ms before and 110.63 ms after, which is run noise. `python Code/probes/check_server_modes.py` still returns `{"ok": true}`. | Project | CURRENT | `.stageset/runs/20261123-160927-RUN.md` |
| FACT-0169 | 2026-11-23 | After the onset fix, one-server B sweeps with 0 errors give these max B gates. Latency 24 frames: default 100 ms none, 200 ms B=96, 300 ms B=128, 350 ms B=128; conditioned v1 100 ms none, 200 ms B=128, 300 ms B=192, 350 ms B=256. At latency B=48 p95 is 102.42 ms default and 101.73 ms conditioned, so the 100 ms gate is still missed. Sentence: default 100 ms B=48, 200 ms B=64, 300 ms B=128, 350 ms B=192; conditioned v1 48/128/192/256, unchanged from the final chart. The sentence default 350 ms gate moved from B=160 to B=192 by run noise. | Project | CURRENT | `.stageset/runs/20261123-160927-RUN-02.md` |
| FACT-0170 | 2026-11-23 | Final conditioned-voice gate table on one common B grid, one server per tier, 0 errors on 26 rows. Max B with median per-rep p95 at or below each gate, latency tier / sentence tier: 100 ms 48/48, 120 ms 64/64, 150 ms 96/80, 200 ms 128/128, 250 ms 160/160, 300 ms 224/192, 350 ms 256/224. The tiers tie at 100, 120, 200, and 250 ms. The latency tier is higher at 150, 300, and 350 ms. FACT-0169 was superseded as the final table because it used different B grids and the worst-rep statistic. | Project | CURRENT | `.stageset/runs/20261123-162117-RUN.md` |
| FACT-0171 | 2026-11-26 | CPU text normalization is in `Code/batch/text_normalize.py` with data in `Code/batch/normalize_tables.json`. It covers `en, hi, mr, ta, te, kn, ml` and runs before the chunker in `/tts`, `/tts/stream`, `/tts/batch`, and `/ws/tts`. It uses `indic-numtowords` 1.1.0. The suite `python -m pytest Code/tests/test_text_normalize.py -q` gives 213 passed in 0.71 s on CPU. `check_server_modes.py`, `check_call_ws.py`, and `check_server.py` all return `{"ok": true}`. The HTTP and WS payloads accept `lang`. Default is `ARSENAL_TEXT_LANG` or `en`. Real-audio listening is not done (no GPU). `whisper-normalizer` Indic TTS mode and `indic-text-normalization` were rejected. | Project | CURRENT | `.stageset/runs/20261126-124922-RUN.md` |
| FACT-0172 | 2026-11-26 | Supervisor bugs were real and are fixed. Sentence-final numbers, comma-separated numbers, Indian phone formats, on-the-hour and minute<10 times, and capitalized multipliers now normalize. `I paid 500.` to `I paid five hundred.`; `Pay 500, then 600.` keeps the comma; `Items 1,2,3` stays three numbers; `+91 98765 43210` and `98765-43210` read digit by digit; `at 5:00 pm` uses an o'clock word and `at 9:05` uses an "oh" word in all 7 languages; `$5 Million` and `₹2 Lakh.` leave no multiplier word. Bare uppercase domains stay as written and `v1.2.3` is not changed. Suite is 305 passed in 0.56 s on CPU. Fake-engine checks still return `{"ok": true}`. | Project | CURRENT | `.stageset/runs/20261126-125836-RUN.md` |
| FACT-0173 | 2026-11-26 | Text normalization works in all 7 languages for 10 classes: currency, phone, time, date, decimal, ordinal, percent, abbreviation, multiplier, and OTP. All outputs have no written digits. A text-only demo server is at `Code/probes/normalize_demo_server.py`; it serves `GET /` HTML, `GET /health`, and `POST /normalize` on port 8090. It has no TTS and no GPU dependency. `GET /health` returns `{"ok": true, "languages": ["en","hi","mr","ta","te","kn","ml"]}`. | Project | CURRENT | `.stageset/runs/20261126-130426-RUN.md` |
| FACT-0174 | 2026-11-26 | Owner pair file `text_normalize_test_pairs (1).json` has 79 pairs: 46 `must` and 33 `policy`. After fixes, all 46 `must` pass and 10/33 `policy` pass. 4 must bugs were real and fixed: `20$`, comma after a currency amount, `is` after OTP, and the space after a Hindi currency amount. A 30-digit number no longer crashes and reads digit by digit. Devanagari multipliers `लाख`, `करोड़`, `हज़ार` work. Properties: P2-P8 pass; P1 fails only on 3 alphanumeric policy pairs (`2BHK`, `3G`, `GST123`). P7 speed 94.25 ms for 1000 mixed strings. P8: `Code/model/tokenizer.model` gives 0 unknown tokens on all 94 outputs. Other-language smoke `mr ta te kn ml` pass P1 and P6. Suite is 311 tests. | Project | CURRENT | `.stageset/runs/20261126-131050-RUN.md` |
| FACT-0175 | 2026-11-26 | All owner policy decisions are applied. The corrected pair file has 78 pairs and now passes 78/78: `must` 46/46 and `policy` 32/32. English non-INR money uses Western scale; INR and Indic languages keep lakh/crore. Ranges, fractions, ratios, alphanumerics, negatives, comma spacing, Hindi point word `दशमलव`, Hindi `बजकर ... मिनट` time, and Devanagari titles now pass. P1-P8 all pass. P7 is 113.16 ms for 1000 strings. P8 has 0 unknown tokens on 93 outputs. Suite is 319 tests, and the three fake-engine checks pass. `hi-mix-02` was removed by owner decision as a known limitation. | Project | CURRENT | `.stageset/runs/20261126-131612-RUN.md` |
| FACT-0176 | 2026-11-26 | CPU pocket-tts generation works with the local model and `/kaggle/working/multi-speaker (2).wav`. A single long Hindi sentence stopped early at EOS and missed the final phrase. `max_tokens=64` and a lower `eos_threshold` did not fix the omission. Splitting into two sentence parts fixed it: `/kaggle/working/hindi_cpu_ref.wav` is 6.96 s. The code-mixed run spoke `p m` as letters, so Hindi and Marathi am/pm now verbalize as `सुबह`/`शाम` and `सकाळी`/`सायं`. The regenerated mixed WAV is `/kaggle/working/hindi_english_cpu_ref.wav` at 12.24 s. The exact texts are in `/kaggle/working/hindi_cpu_texts.txt`. Pair file stays 78/78 and the suite is 320 tests. | Project | CURRENT | `.stageset/runs/20261126-140218-RUN.md` |
| FACT-0177 | 2026-11-26 | Hindi OTP was pronounced like `O-bhi` from the Latin letter form `O T P`. Hindi and Marathi acronyms now use Devanagari letters from a per-language table: `OTP` becomes `ओ टी पी`, `ATM` becomes `ए टी एम`, and `UPI` becomes `यू पी आई`. English acronym output is unchanged. Pair `hi-otp-01` was corrected to the Devanagari form. The mixed WAV was regenerated at `/kaggle/working/hindi_english_cpu_ref.wav` (11.52 s). Pair file stays 78/78 and the suite is 321 tests. | Project | CURRENT | `.stageset/runs/20261126-140818-RUN.md` |
| FACT-0178 | 2026-11-26 | CPU reference-duration comparison with `/kaggle/working/multi-speaker (4).wav` produced `/kaggle/working/hindi_english_ref4_3s.wav` (9.28 s) and `/kaggle/working/hindi_english_ref4_4s.wav` (12.16 s). Both are 24 kHz mono and use the same normalized Hindi plus English text. The text file was updated. Owner listening comparison is open. | Project | CURRENT | `.stageset/runs/20261126-141145-RUN.md` |
| FACT-0179 | 2026-11-26 | The first 3 s reference output from `/kaggle/working/multi-speaker (4).wav` cut off in the middle of OTP at 9.28 s. The 4 s reference output was complete at 12.16 s. Cause is early EOS with shorter reference conditioning. The 3 s WAV was regenerated with three text parts and is now 12.28 s with the full OTP phrase. The fix is recorded in `/kaggle/working/hindi_cpu_texts.txt`. | Project | CURRENT | `.stageset/runs/20261126-141420-RUN.md` |
| FACT-0180 | 2026-11-26 | New Saurabh code-mixed text generated on CPU with `/kaggle/working/multi-speaker (4).wav` at three reference durations: 3 s output `/kaggle/working/saurabh_ref4_3s.wav` (11.00 s), 4 s output `/kaggle/working/saurabh_ref4_4s.wav` (11.32 s), full 7.344 s output `/kaggle/working/saurabh_ref4_max.wav` (11.64 s). All are 24 kHz mono. Same normalized three-part text was used. The text file was updated. Owner listening comparison is open. | Project | CURRENT | `.stageset/runs/20261126-141820-RUN.md` |
| FACT-0181 | 2026-11-26 | Revised Saurabh text with commas after `सौरभ` and `concerned` was regenerated on CPU. Outputs overwritten: `/kaggle/working/saurabh_ref4_3s.wav` (12.12 s), `/kaggle/working/saurabh_ref4_4s.wav` (11.24 s), `/kaggle/working/saurabh_ref4_max.wav` (11.32 s). Same three-part split and same reference source. Text file updated. | Project | CURRENT | `.stageset/runs/20261126-142147-RUN.md` |
| FACT-0182 | 2026-11-26 | Saurabh text with English words transliterated to Devanagari was generated on CPU from `/kaggle/working/multi-speaker (4).wav` at 3 s, 4 s, and full 7.344 s reference. Outputs: `/kaggle/working/saurabh_ref4_3s_dev.wav` (12.44 s), `/kaggle/working/saurabh_ref4_4s_dev.wav` (12.20 s), `/kaggle/working/saurabh_ref4_max_dev.wav` (12.84 s). All are 24 kHz mono. Text file updated. Owner listening comparison is open. | Project | CURRENT | `.stageset/runs/20261126-142636-RUN.md` |
| FACT-0183 | 2026-11-26 | Devanagari transliteration was rejected; Latin English words are restored. New reference from `https://cdn.ttsforfree.com/shared-voices/d03392be8d7f401f8e8383973d3e6d0b.wav` is `/kaggle/working/new_ref.wav` (87.48 s, 24 kHz, mono). CPU outputs with the Saurabh text: `/kaggle/working/saurabh_newref_3s.wav` (12.36 s), `/kaggle/working/saurabh_newref_4s.wav` (12.52 s), `/kaggle/working/saurabh_newref_max15s.wav` (12.68 s). A 30 s reference caused early stop; 15 s was the largest stable tested duration. Text file updated. | Project | CURRENT | `.stageset/runs/20261126-143309-RUN.md` |
| FACT-0185 | 2026-11-26 | CPU outputs from `/kaggle/working/multi-speaker (7).wav` (9.648 s, 48 kHz) with the Saurabh Latin-English text: `/kaggle/working/saurabh_ms7_3s.wav` (10.12 s), `/kaggle/working/saurabh_ms7_4s.wav` (10.36 s), `/kaggle/working/saurabh_ms7_8s.wav` (11.24 s). All are 24 kHz mono and use the same normalized three-part text. The text file was updated. | Project | CURRENT | `.stageset/runs/20261126-144119-RUN.md` |
| FACT-0184 | 2026-11-26 | CPU outputs from `/kaggle/working/multi-speaker (6).wav` with the Saurabh Latin-English text: `/kaggle/working/saurabh_ms6_4s.wav` (9.64 s) and `/kaggle/working/saurabh_ms6_8s.wav` (11.96 s). Both are 24 kHz mono. | Project | CURRENT | `.stageset/runs/20261126-143941-RUN.md` |
| FACT-0186 | 2026-11-26 | Revised Saurabh text with `हु.. की` and final `!` was generated on CPU from `/kaggle/working/multi-speaker (7).wav` at 1 s, 2 s, and 3 s reference. Outputs: `/kaggle/working/saurabh_ms7_v2_1s.wav` (8.76 s), `/kaggle/working/saurabh_ms7_v2_2s.wav` (9.80 s), `/kaggle/working/saurabh_ms7_v2_3s.wav` (10.92 s). All are 24 kHz mono and use the same normalized three-part text. The text file was updated. | Project | CURRENT | `.stageset/runs/20261126-144455-RUN.md` |
| FACT-0187 | 2026-11-26 | The high-quality first second in `/kaggle/working/saurabh_ms7_v2_1s.wav` is the first ~1 s of the same reference clip `/kaggle/working/multi-speaker (7).wav`. Correlation at zero lag is +0.383. The 2 s and 3 s variants give -0.017 and +0.023, and the default voice clip gives +0.012. All other local WAVs are at or below 0.07 absolute correlation. Likely cause is prompt continuation from a very short conditioning audio. | Project | CURRENT | `.stageset/runs/20261126-145052-RUN.md` |
| FACT-0188 | 2026-11-26 | Saurabh text in Hinglish was generated on CPU from `/kaggle/working/multi-speaker (7).wav` at 1 s, 2 s, and 3 s reference. Outputs: `/kaggle/working/saurabh_ms7_hinglish_1s.wav` (12.20 s), `/kaggle/working/saurabh_ms7_hinglish_2s.wav` (14.52 s), `/kaggle/working/saurabh_ms7_hinglish_3s.wav` (12.92 s). All are 24 kHz mono. Text file updated. | Project | CURRENT | `.stageset/runs/20261126-145826-RUN.md` |
| FACT-0189 | 2026-11-26 | Base normalizer now handles `sq. ft.`, `sq ft`, `square feet`, and `square foot` through a per-language `sqft` unit word. For `lang=en`, `2,000 sq. ft.` gives `two thousand स्क्वायर फीट`; for `lang=hi`, `2,000 square feet` gives `दो हज़ार स्क्वायर फीट`. The rule runs before generic units and numbers so English numbers stay English. Pair file stays 78/78 and the suite is 322 tests. | Project | CURRENT | `.stageset/runs/20261126-195251-RUN.md` |
| FACT-0190 | 2026-11-26 | Two generation-path fixes are documented as held in base Arsenal: chunk-context continuity and `max_tokens=80`. Neither is implemented. Base still uses fresh state per chunk round and default 50 tokens for sentence/latency modes. Teacher forcing stays off, and the 4 s ref default remains. Activation requires a real failure or owner request, followed by StageSet skeleton and gate reruns. | Project | CURRENT | `.stageset/runs/20261126-195546-RUN.md` |
| FACT-0191 | 2026-11-26 | Opt-in transliteration sandbox is complete outside the repo at `/kaggle/working/arsenal_translit_sidecar/`. Modes: `original`, `indic-lite`, `indic`. Static maps use Aksharantar pairs, CMUdict, and offline IndicXlit fill. No runtime model call. Full maps are about 4.4 MB and 4.6 MB; lite maps are 273 bytes each. Latency is 0.693/0.917/0.922 ms per sentence for the three modes. Nine A/B WAVs were generated. Base tests remain 322 passed, pair file 78/78, fake-engine checks true. Base runtime code was not changed for this feature. | Project | CURRENT | `.stageset/runs/20261126-204618-RUN.md` |
| FACT-0192 | 2026-11-26 | The text-only transliteration demo is live for owner testing. The sandbox server serves `GET /`, `GET /health`, and `POST /normalize` on port 8092. A temporary public URL served the HTML with HTTP 200. The fresh session did not have `indic-numtowords`; installing 1.1.0 fixed the import. No base Arsenal code changed. | Project | CURRENT | `.stageset/runs/20261126-214054-RUN.md` |
| FACT-0193 | 2026-11-26 | `indic-lite` now transliterates `mumbai` to `मुंबई` and `yavatmal` to `यवतमाल` (Hindi) or `यवतमाळ` (Marathi). Both are observed entries in `observed_failures.json`, `build_maps.py`, and the four `lite/full hi/mr` map files. Ordinary English words stay English in `indic-lite`. `indic` remains full transliteration by design. | Project | SUPERSEDED | `.stageset/runs/20261126-215104-RUN.md` |
| FACT-0194 | 2026-11-26 | The text-only demo had 20 mixed-language examples. They are replaced by FACT-0196. | Project | SUPERSEDED | `.stageset/runs/20261126-215744-RUN.md` |
| FACT-0195 | 2026-11-26 | The sandbox now follows the Claude plan. The build reads all Aksharantar splits; the old build read only `train`, so all AK-NEI place pairs in `test` were missed. `indic-lite` uses name list → CMUdict guard → full map → high-confidence fill → leave. `indic` uses name list → full map → fill → leave. Maps hold 300,003 full entries and 1,183/1,184 names per language. Place names such as `Pune`, `Mumbai`, `Nagpur`, `Yavatmal`, `Nashik`, and `Ladakh` work without a failure list. First map load is 0.871 s; warm lookup is 0.24-0.29 ms per sentence. | Project | CURRENT | `.stageset/runs/20261126-220556-RUN.md` |
| FACT-0196 | 2026-11-26 | The demo had 20 clickable English-to-Hindi examples with Mumbai, Pune, Nagpur, Yavatmal, Nashik, Ladakh, Kharadi, Sarvam, and Tanvi. They are replaced by FACT-0197. | Project | SUPERSEDED | `.stageset/runs/20261126-223426-RUN.md` |
| FACT-0197 | 2026-11-26 | The demo had 20 English-only examples with these AK-NEI place names: Delhi, Assam, Jharkhand, Bhopal, Solapur, Faridabad, Durgapur, Kapurthala, Kangra, Kollam, Saharanpur, Bharatpur, Churu, Kota, Hosur, Motihari, Baleshwar, Firozpur, Dharmapuri, Raiganj. They are replaced by FACT-0198. | Project | SUPERSEDED | `.stageset/runs/20261126-224323-RUN.md` |
| FACT-0198 | 2026-11-26 | The demo had 20 English-only examples with these AK-NEI person names: Sachan, Caplin, Siyaram, Aurobindo, Khatoon, Goyal, Sekhar, Vishwakarma, Nalwa, Bisht, Choudhary, Tomar, Tewari, Kalra, Chakma, Sanghvi, Zehra, Nath, Gaur, Iqbal. They are replaced by FACT-0199. | Project | SUPERSEDED | `.stageset/runs/20261126-225036-RUN.md` |
| FACT-0199 | 2026-11-26 | The demo has 20 new English-only examples with no places and no person names. All use `lang=hi` and `indic-lite`. Each has one AK-NEI common term: equipment, railway, dial, exchange, gears, auto, multimedia, paints, spirits, catering, fertilizers, composites, tractors, fasteners, turbine, dish, delta, punch, brigade, intelligence. | Project | CURRENT | `.stageset/runs/20261126-225403-RUN.md` |
| FACT-0200 | 2026-11-26 | Main Arsenal TTS synthesized the four owner-supplied mixed texts on CPU with the 4 s `1ket` reference. Parts were joined with 90 ms pauses. Output WAVs in `/kaggle/working/arsenal_translit_sidecar/out/`: `main_tts_indic_4s_1.wav` 4.24 s, `_2.wav` 6.30 s, `_3.wav` 8.95 s, `_4.wav` 4.08 s. All are 24 kHz mono. Base Arsenal code was unchanged. | Project | CURRENT | `.stageset/runs/20261126-230020-RUN.md` |
| FACT-0201 | 2026-11-26 | Indus TTS synthesized the four owner real-estate English texts from its own folder only, using the bundled Inaya voice and its own normalizer. Output WAVs in `/kaggle/working/arsenal_hybrid_sidecar/indus/out/`: `indus_realestate_1.wav` 4.84 s, `_2.wav` 7.88 s, `_3.wav` 9.24 s, `_4.wav` 5.0 s. All are 24 kHz mono. | Project | CURRENT | `.stageset/runs/20261126-230428-RUN.md` |
| FACT-0202 | 2026-11-26 | Blind accent reference test generated 32 Arsenal English WAVs from 8 reference clips and copied 4 Indus controls into `/kaggle/working/arsenal_hybrid_sidecar/out/accent_ref_test/`. Files are `T001.wav` to `T036.wav`; mapping is in `manifest.csv`. Arsenal used Latin text, `lang=en`, `max_tokens=120`, `eos_threshold=-8.0`, and 90 ms joins. No base Arsenal file was edited. Owner listening gate is open. | Project | CURRENT | `.stageset/runs/20261126-233137-RUN.md` |
| FACT-0203 | 2026-11-29 | `indian-accent-hybrid` used three lookup layers and translated every token of the four owner texts, including function words and number words. This scope was too wide and is replaced by FACT-0205. | Project | SUPERSEDED | `.stageset/runs/20261129-112917-RUN.md` |
| FACT-0204 | 2026-11-29 | The curated accent maps held 1239 Hindi entries and 1240 Marathi entries. Warm runtime latency was 0.472 ms and 0.436 ms per sentence. These counts are replaced by FACT-0206. | Project | SUPERSEDED | `.stageset/runs/20261129-112917-RUN.md` |
| FACT-0205 | 2026-11-29 | `indian-accent-hybrid` changed all content words and proper names while it kept only function words and number words in Latin script. The owner rejected this scope. It is replaced by FACT-0207. | Project | SUPERSEDED | `.stageset/runs/20261129-113930-RUN.md` |
| FACT-0206 | 2026-11-29 | The curated accent maps hold 1223 Hindi entries and 1224 Marathi entries. `with` is a curated entry. No runtime model loads are used. | Project | CURRENT | `.stageset/runs/20261129-113930-RUN.md` |
| FACT-0207 | 2026-11-29 | `indian-accent-hybrid` uses a sound gate before the three lookup layers. A word changes only when it is a proper name or when its CMUdict phones include `TH`, `DH`, `Z`, `ZH`, `V`, `AE`, `OW`, `OY`, or `AW`. Function words stay in Latin script through a keep-English set. Curated spellings win, so `ends` gives `एंड्स`, `have` gives `हैव`, and `business` gives `बिज़नेस`. Each of the four owner texts changes three to five tokens. | Project | CURRENT | `.stageset/runs/20261129-114746-RUN.md` |
| FACT-0208 | 2026-11-29 | Main Arsenal TTS synthesized the four owner paragraphs with `indian-accent-hybrid` text on CPU. Settings: `BatchedStream`, 4 s voices `1ket` and `11mo`, `max_tokens=120`, `max_frames=576`, no teacher forcing. Outputs in `/kaggle/working/arsenal/` and in the sandbox `out/`: `workspace_hybrid_1ket_mt120.wav` 27.12 s and `workspace_hybrid_11mo_mt120.wav` 27.52 s. Both are 24 kHz mono PCM 16. The chunker warned about 161 tokens against 120 tokens, but the frame cap let generation finish. Owner listening gate is open. | Project | CURRENT | `.stageset/runs/20261129-115350-RUN.md` |
| FACT-0209 | 2026-11-29 | The hybrid sound gate now also uses `AO`, `ER`, and `EY`. Changed tokens per paragraph rose from 3/4/5/3 to 6/9/8/6. New Devanagari words include `ऑफिस`, `स्पेस`, `सर्च`, `परफेक्ट`, `टेक`, `जर्नी`, `काॅरपोरेट`, `वर्कस्पेस`, and `टुडे`. Function words and number words stay in Latin script. Regenerated WAVs: `workspace_hybrid_1ket_mt120_v2.wav` 28.72 s and `workspace_hybrid_11mo_mt120_v2.wav` 28.0 s, both 24 kHz mono PCM 16. Final text: `/kaggle/working/arsenal/workspace_hybrid_final_text_v2.txt`. Owner listening gate is open. | Project | CURRENT | `.stageset/runs/20261129-120057-RUN.md` |
| FACT-0210 | 2026-11-29 | Hybrid now applies phrase handling after the sound gate. A run of two or more unchanged English words stays in Latin script. A single unchanged English word between Devanagari words goes through full lookup. `premium`, `where you find the`, `your professional`, `to the next`, `from two thousand`, and `and find the right` stay in English. `Your`, `here`, `and`, and `Connect` become Devanagari. Other modes are unchanged. Regenerated WAVs: `workspace_hybrid_1ket_mt120_v3.wav` 29.28 s and `workspace_hybrid_11mo_mt120_v3.wav` 28.72 s, both 24 kHz mono PCM 16. Final text: `/kaggle/working/arsenal/workspace_hybrid_final_text_v3.txt`. Owner listening gate is open. | Project | CURRENT | `.stageset/runs/20261129-120919-RUN.md` |
| FACT-0211 | 2026-11-29 | v3 repeated the last sentence in both WAVs. v4 sent the four paragraphs as four stream items. The 11mo v4 WAV still repeated `to one lakh square feet`. A fresh unseeded v4 run gave a different duration, so the loop is nondeterministic. FACT-0212 replaces the current deliverable. | Project | SUPERSEDED | `.stageset/runs/20261129-121509-RUN.md` |
| FACT-0212 | 2026-11-29 | v5 sets `torch.manual_seed(20261129)` before each voice and splits text at commas and at sentence periods before a capital letter. `sq. ft.` stays intact. Six short units are joined with a 90 ms pause. Two runs gave identical WAV bytes. Outputs: `workspace_hybrid_1ket_mt120_v5.wav` 25.92 s and `workspace_hybrid_11mo_mt120_v5.wav` 27.67 s, both 24 kHz mono PCM 16. Final text: `/kaggle/working/arsenal/workspace_hybrid_final_text_v5.txt`. The spectral repeat check was inconclusive. Owner listening confirmation is open. | Project | CURRENT | `.stageset/runs/20261129-123230-RUN.md` |
| FACT-0213 | 2026-11-29 | The 90 ms value used to join text units is an artificial silence gap, not model inference latency. Six units produce five gaps, or 450 ms of added silence per WAV. It does not change time to first frame. | Project | CURRENT | `.stageset/runs/20261129-123230-RUN.md` |
| FACT-0214 | 2026-11-29 | The accepted hybrid text was synthesized with one custom reference voice, `/kaggle/working/arsenal/g_excited_009.mp3`. The MP3 is 4.532 s, 44.1 kHz, mono. `BatchedStream` used its first 4.0 s after resampling. Settings matched v5: `max_tokens=120`, 576 frame cap, no teacher forcing, fixed seed. Output `workspace_hybrid_g_excited_009_mt120.wav` is 26.83 s, 24 kHz mono PCM 16. Owner listening gate is open. | Project | CURRENT | `.stageset/runs/20261129-123915-RUN.md` |
| FACT-0215 | 2026-11-29 | The offline custom-voice run took 10.92 s wall time for 26.83 s of audio on CPU, an RTF of 0.41. The 450 ms of join gaps is artificial silence, not compute. The local script forces CPU and runs six text units in sequence. The production server loads the model to CUDA and prewarms the stream at startup, so it does not use this offline path. | Project | CURRENT | `.stageset/runs/20261129-123915-RUN.md` |
| FACT-0216 | 2026-11-29 | The accepted hybrid text was synthesized with the 12sat reference voice at an 8.0 s conditioning window. Source `/kaggle/working/arsenal/12sat.wav` is 23.451 s, 24 kHz, mono. Output `workspace_hybrid_12sat_mt120.wav` is 27.16 s, 24 kHz mono PCM 16. All other settings matched v5. Owner listening gate is open. | Project | CURRENT | `.stageset/runs/20261129-124639-RUN.md` |
| FACT-0217 | 2026-11-29 | The first 9sat build used an 8.0 s conditioning window and split at every comma. It put a 90 ms gap after `खराडी`. That build is replaced by FACT-0218. | Project | SUPERSEDED | `.stageset/runs/20261129-125006-RUN.md` |
| FACT-0218 | 2026-11-29 | The 9sat WAV now uses five text units. The split rule keeps `खराडी, पुणे?` in one unit and still splits before `we हैव ...`. Output `workspace_hybrid_9sat_mt120.wav` is 26.33 s, 24 kHz mono PCM 16. Source `9sat.wav` is 24.051 s, 24 kHz mono. All other settings match v5. Owner listening gate is open. | Project | CURRENT | `.stageset/runs/20261129-125308-RUN.md` |
| FACT-0219 | 2026-11-29 | The normalizer now detects language from raw input with a word-level script majority. Devanagari uses the default when the default is `hi` or `mr`; otherwise it uses `hi`. A tie or no signal uses `ARSENAL_TEXT_LANG`. The `lang` payload field overrides detection on `/tts`, `/tts/stream`, `/tts/batch`, and `/ws/tts`. The suite is 328 passed and `check_lang_detect.py` returns `{"ok": true}`. | Project | CURRENT | `.stageset/runs/20261129-233914-RUN.md`, `.stageset/runs/20261129-233915-RUN.md` |
| FACT-0220 | 2026-11-29 | The text-only transliteration experiment is live at `https://puzzles-theoretical-believe-singing.trycloudflare.com`. It serves `original`, `indic-lite`, `indic`, `indian-accent`, and `indian-accent-hybrid` for `en`, `hi`, and `mr`. The URL is a quick tunnel and stays live only while the detached demo and tunnel processes run. | Environment | CURRENT | `.stageset/runs/20261129-233916-RUN.md` |
| FACT-0221 | 2026-11-29 | This session needed `indic-numtowords==1.1.0` and `num2words>=0.5.13` installed in the Python environment. The first baseline run failed with a missing module error. After install, the baseline suite was 322 passed. | Environment | CURRENT | `.stageset/runs/20261129-233914-RUN.md` |
| FACT-0222 | 2026-11-29 | Language detection adds 34.5 microseconds on a 9-word mixed text and 111.0 microseconds on a 47-word mixed text. It adds no GPU work. A 224-text batch of long texts adds about 25 ms of CPU work. The full GPU HTTP load gate was not rerun for this change. | Project | CURRENT | `.stageset/runs/20261129-234545-RUN.md` |
| FACT-0223 | 2026-11-29 | The transliteration demo now runs `indic-lite` on every request. The API field `accent` accepts `none`, `indian-accent`, and `indian-accent-hybrid`. `none` is no accent layer, not no normalization. The old `mode` field stays for A/B probes. The base TTS server is unchanged and the owner listening gate is still open. See `docs/transliteration-policy.md` and IDEA-0013. | Project | CURRENT | `.stageset/runs/20261129-235734-RUN.md` |
| FACT-0224 | 2026-11-30 | The production server now runs `indic-lite` on every request before chunking. `accent` accepts `none`, `indian-accent`, and `indian-accent-hybrid` on `/tts`, `/tts/stream`, `/tts/batch`, and `/ws/tts`. Unknown accent returns 422 on HTTP and an error event on WS. Static maps are in `Code/batch/transliteration/data` and load at boot. | Project | CURRENT | `.stageset/runs/20261130-003319-RUN-02.md` |
| FACT-0225 | 2026-11-30 | Transliteration boot prewarm costs about 1.8 s one time. Added request cost is about 41 us for `indic-lite` and 88 us for `indian-accent-hybrid` on unique text. GPU HTTP load gate was not rerun for this change. | Project | CURRENT | `.stageset/runs/20261130-003319-RUN-03.md` |
| FACT-0226 | 2026-11-30 | The production server accepts `voice` for a registered reference WAV and `voice_profile` for a conditioned profile. `ARSENAL_VOICE_REFS` maps ids to WAV paths. A default reference id is always registered. Reference ids use the normal voice path; profile ids use the conditioned path. When both fields are sent, the profile wins. Unknown ids return 400. `/metrics` lists both id sets. | Project | CURRENT | `.stageset/runs/20261130-004806-RUN.md` |
| FACT-0227 | 2026-11-30 | The serving engine defaults to sentence mode with 120 tokens per text chunk. Reference voices use 4.0 s conditioning by default. `ARSENAL_MAX_TOKENS` overrides the cap. No teacher-forcing path exists in base code. GPU behavior after the cap change is not measured locally. | Project | CURRENT | `.stageset/runs/20261130-010135-RUN.md` |
| FACT-0228 | 2026-11-30 | Current code deployed to `arsenal-tts-t4` on one Modal T4. HTTP endpoints passed. Pre-established WS TTFA: B=8 worst p95 69.17 ms; B=16 77.92 ms; B=32 median p95 92.13 ms but worst 666.15 ms; B=48 median 107.07 ms but worst 633.11 ms; B>=64 worst p95 above 685 ms. 50 ms gate not met. Worst-p95 gates: 100 ms B=8, 120-350 ms B=16. Median-p95 gates: 100 ms B=32, 120-350 ms B=48. No errors. GPU stopped and polled six times. Full report `Reports/modal-ttfa-2026-11-30.md`. | Project | CURRENT | `.stageset/runs/20261130-012809-RUN.md` |
| FACT-0229 | 2026-11-30 | Modal single case: B=128, conditioned profile v1, sentence tier, 24-frame first chunk, pre-established WS, 2 warmups and 4 measured reps. 200 ms gate failed. Client worst p95 746.19 ms, median p95 720.15 ms, 0 errors. Server call-first wait p95 567.86 ms and call-first p95 652.03 ms, so queue wait dominates. Report `Reports/modal-sentence24-2026-11-30.md`. | Project | CURRENT | `.stageset/runs/20261130-015011-RUN.md` |
| FACT-0230 | 2026-11-30 | Modal A/B at B=128, profile v1, sentence tier, 24 frames, pre-established WS. With pinning held fixed, StageSet formation (quiet 50 ms, hard cap 300 ms, grace 20 ms, sub-batch 640) moved worst p95 from 746.19 ms to 169.77 ms and call-first wait p95 from 567.86 ms to 40.36 ms, 0 errors; batch p50 was 128. Local pinning with StageSet formation gave 198.78 ms worst p95 and 40.40 ms wait. The model and GPU did not change. The cause is batch formation. `common_env` still uses quiet 3 ms, hard cap 40 ms, grace 10 ms. Report `Reports/modal-sentence24-2026-11-30.md`. | Project | CURRENT | `.stageset/runs/20261130-015757-RUN.md` |
| FACT-0231 | 2026-11-30 | Modal T4 WS B sweep with sentence mode as default, 24-frame first chunk, conditioned profile `v1`, pre-established WS, first-sound clock only, 120 max tokens, no teacher forcing, quiet 50 / hard 300 / grace 20 / sub-batch 640. Median per-rep p95: B=64 86.88, B=96 123.94, B=128 155.63, B=160 179.11, B=192 216.54, B=224 240.53, B=256 290.66, B=288 322.91, B=320 334.10 ms. Worst p95: B=192 225.61, B=224 586.34, B=256 549.72, B=320 638.74 ms. 0 errors and 0 connect failures in all 9 rows. Max B by median p95: 100 ms 64, 150 ms 128, 200 ms 160, 250 ms 224, 300 ms 256, 350 ms 320. This beats the 23 Nov sentence tier (B=192 288.01 ms, B=224 304.90 ms). Formation split some bursts; `batch_p50` was below B at B=128 and B=192-320. Report `.stageset/runs/20261130-121908-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-121908-RUN.md` |
| FACT-0232 | 2026-11-30 | After the approved production-hardening edits, the local suite passes at 333 tests and all changed Python files compile. Code changes are not deployed. No GPU or Modal endpoint result is claimed for the new serving image. Report `.stageset/runs/20261130-132400-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-132400-RUN.md` |
| FACT-0233 | 2026-11-30 | Modal T4 `voice_memory_probe` loaded 1, 2, 4, 8, 16, and 32 conditioned `v1` streams. Allocated VRAM was 247.4, 248.8, 251.4, 256.7, 267.3, and 288.5 MB from a 246.1 MB baseline. Per-voice allocation was 1.33 MB. 32 voices added 42.4 MB allocated and 42 MB reserved. Thread count rose from 3 to 34. Memory allows far more than 64 voices; thread count and operational safety justify the 64 voice registry cap. Earlier probe attempts failed because `modal_common.py` was not in the container image. The fixed run uploaded that module to `/root/modal_common.py`. Report `.stageset/runs/20261130-132649-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-132649-RUN.md` |
| FACT-0234 | 2026-11-30 | Modal L4 baseline with the same sentence 24 WebSocket method as FACT-0231 completed with 0 errors. Median p95 was 778.70 ms at B=64, 955.68 ms at B=128, 1112.99 ms at B=192, and 1478.96 ms at B=320. `batch_p50` stayed at 63 for all nine B rows and `wait_p95` stayed between 325.14 ms and 343.92 ms. No gate from 100 ms to 350 ms passed. This is far worse than T4; the cause is not proven. Earlier L4 attempts failed because `modal_common.py` was missing from the image and because `/health` treated missing `/cache/assets` paths as fatal instead of using baked-in fallback. Report `.stageset/runs/20261130-142948-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-142948-RUN.md` |
| FACT-0235 | 2026-11-30 | L4 sentence-24 rerun after effective asset fallback, dynamic CPU affinity, and 100 ms quiet / 600 ms hard cap. Detected cores were server 0-11 and client 12-23. B=64 median p95 improved to 227.26 ms from 778.70 ms, wait_p95 improved to 15.72 ms from 343.92 ms, and batch_p50 was 64. B=64 passes the 250 ms, 300 ms, and 350 ms gates. B>=96 still had batch_p50=64 and median p95 above 1126 ms. All rows had 0 errors. A 64-row admission or batch ceiling above B=64 is suspected but not proven. Report `.stageset/runs/20261130-145139-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-145139-RUN.md` |
| FACT-0236 | 2026-11-30 | L4 sentence-24 rerun with quiet, hard cap, and grace disabled used the normal full-batch collector. B=64 median p95 was 256.94 ms and B=96 was 266.56 ms. Both passed the 300 ms and 350 ms gates. B>=128 formed batches of about 74 and had median p95 from 836.67 ms to 1253.90 ms. Active call sessions were 0 and all rows had 0 errors. Stale sessions were not the remaining cause. The 150 ms collection window and 24-thread chunk pool are suspected. Report `.stageset/runs/20261130-153415-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-153415-RUN.md` |
| FACT-0237 | 2026-11-30 | L4 rerun with 8 chunk threads and a 300 ms collection window formed batches up to 128 but added wait. Median p95 was 404.19 ms at B=64 and 421.99 ms at B=96, worse than 256.94 ms and 266.56 ms with the 150 ms window. Wait p95 was 241-297 ms for B=64-192 and above 1000 ms for B>=256. No 100-350 ms gate passed. All rows had 0 errors. Report `.stageset/runs/20261130-154753-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-154753-RUN.md` |
| FACT-0238 | 2026-11-30 | Modal A10G sentence-24 WebSocket sweep completed all nine B rows with 0 errors. Median p95 was 211.76 ms at B=64, 230.88 ms at B=128, and 249.23 ms at B=160. Median and worst p95 passed 300 ms up to B=160. B>=192 degraded sharply with batch 128. The A10G dev app was stopped after the result. It performed better than L4 but was still slower than the T4 baseline at small B. Report `.stageset/runs/20261130-161559-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-161559-RUN.md` |
| FACT-0239 | 2026-11-30 | A10G with IDEA-0016 suggested production settings completed all nine B rows with 0 errors. Median p95 was 128.65 ms at B=64 and 867.44 ms at B=256. B=64 passed 150-350 ms gates; B>=96 passed no gate. For B>=96, `batch_p50` stayed at 64 and `wait_p95` stayed near 220-226 ms. A10G did not surpass the 30 Nov T4 result. The GPU was stopped after the run. Report `.stageset/runs/20261130-163612-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-163612-RUN.md` |
| FACT-0240 | 2026-11-30 | Current hardened T4 code regressed against the 30 Nov baseline. With production formation and 8 chunk threads, B=64 median p95 was 138.47 ms and B=96 was 685.72 ms. GPU utilisation averaged 7.6%, so the GPU was starved. Restoring 64 chunk threads, removing the active-session early break, caching frame estimates, raising the hard cap to 600 ms, using the normal collector, and capping generation to 24 frames did not restore the baseline. The regression is unresolved and deferred. All work apps were stopped. Report `.stageset/runs/20261130-172456-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-172456-RUN.md` |
| FACT-0241 | 2026-11-30 | The dominant T4 submit stall was the tokenizer call inside `_text_chunks`. Under 64 concurrent chunk threads, `prep_chunk_p95` was 333 ms at B=64 and 389 ms at B=96. `text_to_submit` matched those values. For `first_only` sentence requests, `_text_chunks` is skipped and the first chunk uses word counting only. `text_to_submit` then fell below 1 ms. Report `.stageset/runs/20261130-183955-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-183955-RUN.md` |
| FACT-0242 | 2026-11-30 | After the chunk fix, with quiet 50 / hard 170 / grace 20 on Modal T4, median p95 was 132.66 ms at B=64, 182.00 ms at B=96, and 265.82 ms at B=128, with 0 errors. The 30 Nov morning result was not reproduced: B=256 p50 was 392.42 ms and median p95 1405.89 ms. High B still split into batches near 110-160 rows. Report `.stageset/runs/20261130-183955-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-183955-RUN.md` |
| FACT-0243 | 2026-11-30 | Modal T4 dev containers reported 14, 21, or 24 CPUs across fresh runs, GPU clock average 620-640 MHz, and utilisation 6-8 %. Clock locking with `nvidia-smi -lgc` was denied. Host CPU allocation varied between runs and changed high-B results. Report `.stageset/runs/20261130-183955-RUN.md`. | Environment | CURRENT | `.stageset/runs/20261130-183955-RUN.md` |
| FACT-0244 | 2026-11-30 | The probes upload the current `Code/` directory and do not use the deployed serving app. Container `server_sha` matched the edited local `server.py`. No pre-hardening source snapshot exists in the repository, zips, or sideline branch. Report `.stageset/runs/20261130-183955-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-183955-RUN.md` |
| FACT-0245 | 2026-11-30 | `_normalized` runs on the WebSocket event loop for every text message and was not cached. An LRU cache with maxsize 8192 reduced `prep_norm_p95` from 1-3 ms to 0.01 ms. `/admin/reload` clears the cache. Report `.stageset/runs/20261130-190319-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-190319-RUN.md` |
| FACT-0246 | 2026-11-30 | On Modal T4 with suggested settings and after normalization caching, two standalone B=256 probes gave median p95 263.59 ms and 239.42 ms with 0 errors. Both beat the 30 Nov morning value of 290.66 ms. `batch_p50` and `batch_p95` were 256 in both runs. Report `.stageset/runs/20261130-190319-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-190319-RUN.md` |
| FACT-0247 | 2026-11-30 | A full B sweep after normalization caching gave median p95 135.43 ms at B=64, 191.97 ms at B=96, 234.78 ms at B=128, and 449.12 ms at B=256 with worst p95 2486.53 ms. All rows had 0 errors. Per-row batch metrics from that sweep are not valid because `/metrics` is cumulative. Report `.stageset/runs/20261130-190319-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-190319-RUN.md` |
| FACT-0248 | 2026-11-30 | At B=256 after normalization caching, the timeline p95 for submit-to-batch-start was 563.42 ms while batch-start-to-stream-start was 10.99 ms. `batch_wait_p95` reached 3118.12 ms. The slow tail is job queue wait, not audio send. Report `.stageset/runs/20261130-191227-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-191227-RUN.md` |
| FACT-0249 | 2026-11-30 | Making the WS probe client wait for `utterance_done` instead of `chunk_done` did not improve B=256. Median p95 was 434.08 ms versus 342.75 ms in a timeline run with lower GPU clock. The change was reverted. Report `.stageset/runs/20261130-191227-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-191227-RUN.md` |
| FACT-0250 | 2026-11-30 | The WS handler called `loop.call_soon_threadsafe` once per audio frame from the worker thread, 6144 callbacks at B=256. The callback storm starved the event loop, delayed the next burst's text receive and submit, and caused jobs to miss the hard cap. Frames after the first are now coalesced into batched flushes while the first frame stays immediate. Report `.stageset/runs/20261130-192804-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-192804-RUN.md` |
| FACT-0251 | 2026-11-30 | After coalesced frame delivery, standalone B=256 median p95 was 284.91 ms and worst p95 286.95 ms with 0 errors. `submit_to_batch_start_p95` fell from 563.42 ms to 106.31 ms. Full-sweep B=256 was 317.09 ms median and 343.11 ms worst. Report `.stageset/runs/20261130-192804-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-192804-RUN.md` |
| FACT-0252 | 2026-11-30 | Modal L4 is available. The L4 probe was updated to suggested formation, 64 chunk threads, environment diagnostics, a GPU sampler, a batches parameter, and the current metrics. Container `server_sha` matched local `Code/batch/server.py`. Report `.stageset/runs/20261130-194455-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-194455-RUN.md` |
| FACT-0253 | 2026-11-30 | Fresh Modal L4 sentence-24 sweep with current code had median p95 100.72 ms at B=64, 167.14 ms at B=128, and 284.14 ms at B=256, with 0 errors. Median gates reached 256 at 300 ms and 320 at 350 ms. Report `.stageset/runs/20261130-194455-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-194455-RUN.md` |
| FACT-0254 | 2026-11-30 | Fresh L4 worst p95 was 753.82 ms at B=256, 1600.51 ms at B=288, and 359.02 ms at B=320. L4 GPU clock average was 1972.9 MHz. The cause of the worst tails is not proved. Report `.stageset/runs/20261130-194455-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-194455-RUN.md` |
| FACT-0255 | 2026-11-30 | Batch caps were raised to 2048 rows/batch and 16384 queue. First frame stays immediate; later frames are sent as one concatenated PCM blob per group. Default group is 4. Report `.stageset/runs/20261130-211227-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-211227-RUN.md` |
| FACT-0256 | 2026-11-30 | With caps raised and group-4 PCM blobs, Modal L4 B=512 median p95 was 356.47 ms, B=768 495.14 ms, and B=1024 2722.66 ms, all with 0 errors. Client send spread at B=1024 was 82 ms but server send_to_recv_p95 was 758.63 ms. Report `.stageset/runs/20261130-211227-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-211227-RUN.md` |
| FACT-0257 | 2026-11-30 | Group-24 PCM blobs made L4 B=512 worse: median p95 404.36 ms and worst p95 1949.79 ms, versus 356.47 ms and 363.53 ms with group 4. Deferring all conversion bunches GIL work and stalls the event loop. Report `.stageset/runs/20261130-211227-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-211227-RUN.md` |
| FACT-0258 | 2026-11-30 | Four uvicorn workers with uvloop on one T4 and one shared 4.3 CPU quota made high B worse. T4 median p95 was 561.67 ms at B=512, 806.80 ms at B=768, and 1372.56 ms at B=1024. Each worker has its own BatchWorker and queue, so the burst is split across independent collectors. Report `.stageset/runs/20261130-213042-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-213042-RUN.md` |
| FACT-0259 | 2026-11-30 | Single-process T4 with lifted caps, PCM blobs, no control JSON, deflate off, and 32 probe CPUs gave B=512 median p95 351.94 ms and worst p95 354.28 ms, with full 512-row batches and 0 errors. `send_to_recv_p95` was 57.72 ms. Report `.stageset/runs/20261130-213858-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-213858-RUN.md` |
| FACT-0260 | 2026-11-30 | Current T4 gate chart after all fixes: median/worst max B is 64/64 at 100 ms, 128/128 at 150 ms, 192/160 at 200 ms, 224/224 at 250 ms, 288/288 at 300 ms, 320/320 at 350 ms, and 512/512 at 360 ms. B=512 standalone is 351.94 ms median p95 and 354.28 ms worst p95 with 0 errors. B=64-320 rows come from the post-coalescing full sweep; B=512 comes from the standalone caps/blobs/no-control run. Chart and interpretation are documented in `.stageset/runs/20261130-163607-RUN.md`. | Project | CURRENT | `.stageset/runs/20261130-163607-RUN.md` |
| FACT-0261 | 2026-12-01 | The split serving path is implemented: 2 WebSocket front-ends and 1 shared GPU batch worker. Each front-end uses one persistent Unix socket and multiplexes jobs by integer id. The GPU worker sends int16 PCM back as the first frame alone, then groups of `ARSENAL_IPC_FRAME_GROUP` frames (default 4). `/metrics` on a front-end merges local `ws_*` timings with the GPU worker metrics. `/debug/reset` also resets the shared worker metrics. Two defects were fixed: a `threading.Lock` union annotation that failed on the container Python, and a missing `chunk_done` in the split path. Local suite: 335 tests pass, including 2 split-path tests. The split path is not yet measured on a GPU. | Project | CURRENT | `.stageset/runs/20261201-004846-RUN.md` |
| FACT-0262 | 2026-12-01 | The L4 split stack reaches `READY split=2` but the first burst did not finish within 75 s. The container stayed alive and CPU moved. The deployed `server_sha` was 82841ae8c9433e91, equal to the local `Code/batch/server.py`, and it contains the split-path `chunk_done` fix. The stall point is not yet found. The probe now prints a B=1 `SMOKE` result, each `BSTART`, and uses a 30 s client timeout. | Project | CURRENT | `.stageset/runs/20261201-005553-RUN.md` |
| FACT-0263 | 2026-12-01 | A B=1 smoke call through the L4 split path returned 0 errors with p95 814.06 ms. The split path works end to end, but one call is slow. A B=1 call has no formation wait from other rows, so the 814 ms is not batch formation. The cause is not yet known. App `ap-Gq51ZMgxT9TipU95rq4qWj`, log `/tmp/l4_try_0.log`. | Project | CURRENT | `.stageset/runs/20261201-005553-RUN.md` |
| FACT-0264 | 2026-12-01 | The split remote WebSocket path submitted jobs as `JobClass.NORMAL`. While call sessions are active, NORMAL is capped at `ARSENAL_NORMAL_BUSY_MAX_BATCH` (default 4). The small-B run showed `batch_p50` 4 and `batch_wait_p95` 385 ms at B=8, so each front-end sub-burst ran as several 4-row batches. The in-process path uses `CALL_FIRST` for the first chunk. The remote path now uses `CALL_FIRST` too. Local suite: 335 tests pass. The fix is not yet measured on a GPU. | Project | CURRENT | `.stageset/runs/20261201-005553-RUN.md` |\nEOF
| FACT-0265 | 2026-12-01 | With the split remote path fixed to `CALL_FIRST`, L4 small-B results were: B=1 181.79 ms, B=2 181.60 ms, B=8 183.13 ms, B=32 37.19 ms median p95, all with 0 errors and `batch_p50` equal to B. B=1, 2, and 8 had `batch_wait_p95` about 150 ms because `ARSENAL_CALL_FIRST_MIN_EARLY` is 32. B=32 had 5.14 ms batch wait. `send_to_recv_p95` was 0.0 ms. Report `.stageset/runs/20261201-010352-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-010352-RUN.md` |
| FACT-0266 | 2026-12-01 | The first split big-B run used 2 separate client processes. Their bursts were not synchronized, so one B=512 burst became two 256-row batches. Results were B=512 1329.55 ms, B=768 1921.23 ms, B=1024 2563.44 ms median p95, with `batch_p50` equal to B/2 and `batch_wait_p95` 1618 to 2655 ms. The probe now uses one client process across both front-ends, with connections round-robin and one barrier. The fixed measurement is not yet done. App `ap-Fn8oxrMX3FItGhnPzkrZtS`. | Project | CURRENT | `.stageset/runs/20261201-010352-RUN.md` |
| FACT-0267 | 2026-12-01 | The synchronized split L4 run gave median p95 237.11 ms at B=512, 573.02 ms at B=768, and 897.17 ms at B=1024. All had 0 errors and full B-row batches (`batch_p50` equal to B). Worst p95 was 1638.16 ms at 512, 1647.88 ms at 768, and 3948.63 ms at 1024. `batch_wait_p95` was 1216.85, 990.97, and 3348.21 ms. The B=512 median gate of 300 ms is met. The tail does not meet the gate. `send_to_recv_p95` was not recorded in this run; the remote path now records it. App `ap-Rm4qfvn9Xqn93XjfHsdgkv`. Report `.stageset/runs/20261201-011035-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-011035-RUN.md` |
| FACT-0268 | 2026-12-01 | On the split L4 B=512 rerun (`server_sha` 273847fe3de1141b), median p95 was 234.50 ms and worst p95 1582.57 ms, with 0 errors and full 512-row batches. `send_to_recv_p95` was 504.8 ms. GPU samples: utilisation average 20.5% and max 74.0%; clock average 1468.6 MHz and max 2040 MHz; power average 36.3 W and max 63.67 W out of 72 W. The GPU is not the limiting resource. Receive spread and batch stragglers are. | Project | CURRENT | `.stageset/runs/20261201-011035-RUN.md` |
| FACT-0269 | 2026-12-01 | With 4 front-ends and 1 GPU worker, B=512 gave median p95 234.76 ms, worst p95 1770.75 ms, and `send_to_recv_p95` 514.74 ms, with 0 errors and 512-row batches. Per-front-end receive p95 was 514.74, 514.74, 511.75, and 502.92 ms. More front-ends did not reduce receive spread. VRAM peak was 5093.74 MB, average 2517.9 MB, max sample 5619 MB of the L4 24 GB. GPU utilisation average 20.1%, max 73.0%. The uniform spread points to event-loop audio sends delaying text reads, not per-front-end message count. | Project | CURRENT | `.stageset/runs/20261201-011035-RUN.md` |
| FACT-0270 | 2026-12-01 | With 4 front-ends and `--frame-group 24` (one PCM blob per job), B=512 gave median p95 255.04 ms, worst p95 1315.16 ms, `send_to_recv_p95` 528.9 ms, and per-front-end receive p95 528.9, 528.9, 497.33, 486.59 ms. The worst tail improved from 1770.75 to 1315.16 ms and batch wait fell from 1281.79 to 884.32 ms, but receive spread did not change. Audio send count is not the cause of receive spread. | Project | CURRENT | `.stageset/runs/20261201-011035-RUN.md` |
| FACT-0271 | 2026-12-01 | The split probe now supports `--gpu-workers N`. It starts N worker services on separate sockets, each pinned to its own core set, and each loads its own model copy. Front-ends are assigned to workers round-robin. Core split at 56 CPUs with 4 front-ends and 2 workers: 12 cores per worker, 6 per front-end, 8 for the client. The probe logs `worker_batch_wait_p95` and `worker_batch_p50` per front-end. The 2-worker measurement is not yet done. VRAM peak with one copy was 5093.74 MB, so two copies should fit on the L4 24 GB. | Project | CURRENT | `.stageset/runs/20261201-011035-RUN.md` |
| FACT-0272 | 2026-12-01 | With 4 front-ends and 2 GPU workers (2 model copies), L4 B=512 gave median p95 205.31 ms and worst p95 205.87 ms, with 0 errors. Both gates pass (median under 300 ms, worst under 400 ms). Each worker served 256-row batches. Worker batch wait per front-end was 615.43, 45.37, 615.43, and 45.37 ms. VRAM total was 6134 MB. GPU utilisation was 37.4% average and 99% max, clock 1461.6 MHz average, power 37.4 W average and 73.71 W max. The tail fell from 1770.75 ms to 205.87 ms. Report `.stageset/runs/20261201-013000-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-013000-RUN.md` |
| FACT-0273 | 2026-12-01 | With 4 front-ends and 2 GPU workers, B=512 gave median p95 195.75 ms and worst p95 197.23 ms, 0 errors, 256-row batches per worker, and worker batch wait 44 ms on every front-end. B=768 gave median 657.08 ms and worst 1297.50 ms with uneven batches of 321 and 384 rows. B=1024 gave median 481.76 ms and worst 2940.99 ms with 512-row batches and one worker pair at 2561.80 ms batch wait. B=512 passes the median and worst gates. B=768 and B=1024 do not. Report `.stageset/runs/20261201-013504-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-013504-RUN.md` |
| FACT-0274 | 2026-12-01 | `Metrics.reset()` did not clear the `ws_*` timing lists, `batch_wall_ms`, `call_first_ms`, `class_first_ms`, or `batch_classes`. Server `send_to_recv_p95` stayed near 520 ms across runs because warmup samples were never removed. Reset now clears all of them. Test `test_metrics_reset_clears_ws_timings` covers it. Local suite: 335 tests pass. | Project | CURRENT | `.stageset/runs/20261201-013504-RUN.md` |
| FACT-0275 | 2026-12-01 | Across the 4-front-end and 2-worker sweep at B=512/768/1024, GPU utilisation was 64.7% average and 100% max, clock 1661.8 MHz average, power 49.2 W average and 69.96 W max of 72 W, and VRAM 11234 MB max for two model copies. The GPU is the limit at B>=768. Report `.stageset/runs/20261201-013504-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-013504-RUN.md` |
| FACT-0276 | 2026-12-01 | With a 500 ms formation hard cap, 4 front-ends, and 2 GPU workers, B=768 gave median p95 312.19 ms and worst 563.31 ms; B=1024 gave 440.45 ms and 622.99 ms. Batches were even (384 and 512 rows per worker) and worker batch wait was 63.61 ms at 768 and 386.57/90.24 at 1024. True `send_to_recv_p95` was 0.32 ms after the reset fix, so receive spread is not a bottleneck. Batch wall was 3583.6 ms at 768 and 4795.18 ms at 1024. First-byte time scales with rows per worker: 256 rows about 196 ms, 384 about 312 ms, 512 about 440 ms, or about 1.1 ms per row. Report `.stageset/runs/20261201-013504-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-013504-RUN.md` |
| FACT-0277 | 2026-12-01 | The L4 production app now has a separate `serve_split` function behind `@modal.web_server(port=8081)`. It starts N GPU worker services and one uvicorn process with M front-end workers. Front-ends share the worker sockets through `ARSENAL_WORKER_SOCKS`, selected by PID. The existing `serve` asgi app and the probe are unchanged. `serve_split` is not yet tested or deployed. Local suite: 336 tests pass. | Project | CURRENT | `.stageset/runs/20261201-013504-RUN.md` |
| FACT-0278 | 2026-12-01 | `modal serve Code/deploy/modal_app_l4.py` exposes `serve_split` at `https://tushar-ps2--arsenal-tts-l4-serve-split-dev.us-east.modal.run`. The container got an L4 and both GPU workers printed `WORKER_READY` for `/tmp/arsenal_worker_0.sock` and `/tmp/arsenal_worker_1.sock`. `@modal.web_server` rejected a function with parameters, so worker and front-end counts now come from `ARSENAL_SERVE_WORKERS` and `ARSENAL_SERVE_FRONTENDS`, default 2 and 4. The first `/health` request was interrupted before a result. No production deploy was made. | Project | CURRENT | `situation-nov-30-1024.md` |
| FACT-0279 | 2026-12-01 | `serve_split` smoke test on L4: `/health` returned 200 with `ready: true` and `device: remote-gpu` after 8.66 s cold; the log printed `SERVE_SPLIT_READY workers=2 frontends=4`. A WebSocket call had 0 errors, a 3840-byte first PCM blob then 15360-byte blobs (4 frames), and one `chunk_start` and `chunk_done`. Warm B=1 first byte was 399 ms with production formation (quiet 50, hard 300, grace 20). `POST /tts` returned 500 because the HTTP handler has no remote-frontend branch. `cancel` let 9 more blobs through before `chunk_done` and `cancelled`; this is a known limitation and is not being fixed now. | Project | CURRENT | `situation-nov-30-1024.md` |
| FACT-0280 | 2026-12-01 | With 4 front-ends and 3 GPU workers, B=768 gave median p95 355.09 ms and worst 2774.28 ms; B=1024 gave 475.10 ms and 1602.96 ms, with 0 errors. Round-robin over 4 front-ends gave uneven worker batches: 384/192/192 at B=768 and 512/256/256 at B=1024. Batch wait rose to 2711.29 ms and 1384.58 ms. This is worse than 2 workers at both B values. Report `.stageset/runs/20261201-020928-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-020928-RUN.md` |
| FACT-0281 | 2026-12-01 | One L4 caps at B=512 with 2 GPU workers: 195.75 / 197.23 ms. B=768 and B=1024 fail on one L4 with 2 or 3 workers. Three workers regress because the GPU is already at 100%. Do not tune worker count further for B above 512. Scale by running more L4 containers at B=512, or reduce the first-step cost (quantization or a smaller first step). | Project | CURRENT | `.stageset/runs/20261201-020928-RUN.md` |
| FACT-0282 | 2026-12-01 | First-step split at B=512 with 4 front-ends and 2 GPU workers (256-row batches, formation cap 500 ms): median p95 204.70 ms, worst 206.02 ms, 0 errors, batch_wall p95 2383.24 ms. Stage p50 in ms: formation wait 43.71, prep 16.52, conditioning pass 56.21, generation to first frame 55.86, total batch 2341.62. Cond and first cost about 0.22 ms per row each. The full 24-frame batch costs about 97 ms per frame at 256 rows. FP16 is already on in `Code/batch/fp16.py`. Report `.stageset/runs/20261201-021724-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-021724-RUN.md` |
| FACT-0283 | 2026-12-01 | `torch.compile` on `model.flow_lm` crashes the L4 container in both `reduce-overhead` and `default` modes. Both runs printed ENVDIAG, then died during the prewarm compile with no Python traceback and no `FLOW_LM_COMPILED` or `BSTART` line. The opt-in `ARSENAL_COMPILE` path remains but is off by default. Do not retry `torch.compile` on this model. Report `.stageset/runs/20261201-022708-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-022708-RUN.md` |
| FACT-0284 | 2026-12-01 | The 43.7 ms formation wait at B=512 is the client send spread: `send_spread` was 39.2 ms and `send_to_recv` 0.32 ms. The collector already breaks as soon as the batch reaches the 256-row limit, so shortening the window cannot remove this wait. Only a faster client send or a known burst size can. | Project | CURRENT | `.stageset/runs/20261201-022708-RUN.md` |
| FACT-0285 | 2026-12-01 | `torch.profiler` on the first B=512 batch (256 rows) shows the flow-LM step is matmul-heavy. Self CUDA time: `aten::mm` 17.455 ms (28.9%), gemvx 14.154 ms (23.4%), `aten::addmm` 7.283 ms (12.1%), smaller gemvx 5.318 ms (8.8%). Matmul family total 44.2 ms of about 60 ms CUDA time, about 73%. Convolutions about 17%, elementwise about 21% overlapping, attention about 5%. Claude's rule selects FP8 quantization. The profiled row had 256 client errors from the slowed first batch; median p95 was 200.57 ms. Report `.stageset/runs/20261201-025319-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-025319-RUN.md` |
| FACT-0286 | 2026-12-01 | FP8 on `flow_lm` via torchao is blocked by the zero-size conditioning path. The image torchao lacks the legacy `float8_dynamic_activation_float8_weight` import; the config-class fallback `Float8DynamicActivationFloat8WeightConfig` imports and quantizes, but the worker dies in prewarm with `IndexError: amax(): Expected reduction dim 1 to have non-zero size` in `_choose_scale_float8`, from the `empty_tokens` tensor of shape `[B, 0]`. The FP16 fallback run gave 200.01 / 201.88 ms with 0 errors. Report `.stageset/runs/20261201-030838-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-030838-RUN.md` |
| FACT-0287 | 2026-12-01 | The container probe image now installs torchao 0.18.0. It keeps `nn.Linear` and replaces the weight with a `Float8Tensor`. It is not `Float8Linear` and not `LinearActivationQuantizedTensor`. A zero-size guard must wrap every linear-like module and must delegate `bias` and other attributes to the inner module. Keep `input_linear` and `out_eos` in FP16. With this guard, the FP8 B=512 run reached the gate with `wrapped=52` and 0 errors. Report `.stageset/runs/20261201-210331-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-210331-RUN.md` |
| FACT-0288 | 2026-12-01 | FP8 on `flow_lm` is slower than FP16 at B=512 on one L4. FP8 gave median p95 264.20 ms and worst p95 274.68 ms, 0 errors, full 256-row batches per worker. FP16 gave 195.75 / 197.23 ms (FACT-0273) and 200.01 / 201.88 ms (FACT-0286). FP8 `stage_ms` p50 was cond 100.15 ms, first 79.63 ms, total 3126.21 ms against FP16 56.2, 55.9, and 2341 ms. FP8 is about 30% slower. Decision: drop FP8 and ship B=512. Report `.stageset/runs/20261201-210331-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-210331-RUN.md` |
| FACT-0289 | 2026-12-01 | A T4 probe with `cpu=40` did not schedule for more than 5 minutes (no container, no logs). The same split probe with `cpu=8` scheduled in seconds. The T4 container reported `cpus=24` and a 24-CPU cgroup quota. The existing `direct_bench` function with default CPU also scheduled in seconds at the same time, so T4 capacity was present. Use `cpu<=24` for T4 probes. Report `.stageset/runs/20261201-213204-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-213204-RUN.md` |
| FACT-0290 | 2026-12-01 | T4 split (4 front-ends, 2 GPU workers, frame group 4, 500 ms cap, fast formation, no control) at B=512 gave median p95 289.19 ms and p95 290.99 ms, 0 errors, full 256-row batches per worker, VRAM peak 2671 MB. This meets both gates and beats T4 single-process B=512 (351.94 / 354.28 ms, FACT-0259). B=640 gave median 354.57 ms and p95 4210.61 ms (one 3.84 s batch wait); B=768 gave 425.54 / 590.99 ms; both with 0 errors and 320/384-row batches. Report `.stageset/runs/20261201-213204-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-213204-RUN.md` |
| FACT-0291 | 2026-12-01 | The T4 split ceiling under the 300/400 ms gate is B=512. B=640 and B=768 fail. T4 at B=512 is about 1.47x slower than L4 at B=512 (195.75 / 197.23 ms, FACT-0273). Do not port the split design to T4 to raise B. Close the T4 higher-B direction. If more throughput is needed, scale L4 containers at B=512. Report `.stageset/runs/20261201-213204-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-213204-RUN.md` |
| FACT-0292 | 2026-12-01 | T4 standalone probe at B=64 (profile v1, seq_len 97, state cache 145.5 MB): `cond` wall p50 31.347 ms, `first` wall p50 42.812 ms, wall total 74.159 ms. GPU kernel busy for `cond` plus `first` is about 31.49 ms after the two inclusive `record_function` rows are removed. Gap estimate is 57.5% at B=64. This is a probe estimate, not the full worker path. The probe VRAM was 5250 MB with the profiler on, and B=256 hit OOM in the probe. Report `.stageset/runs/20261201-224736-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-224736-RUN.md` |
| FACT-0293 | 2026-12-01 | CUDA graph capture of the `cond` block at B=64 on a T4 fails with `AcceleratorError: cudaErrorStreamCaptureInvalidated`. The message does not name the first failing op. The probe caught the error and stopped. Report `.stageset/runs/20261201-224736-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-224736-RUN.md` |
| FACT-0294 | 2026-12-01 | CUDA graph capture of the `cond` block at B=64 on a T4 fails inside `complete_kv`, `pocket_tts/modules/attention.py:12`: `not torch.all(offset == offset.view(-1)[0])`. The bool conversion is a device-to-host sync. The driver reports `CUDA_ERROR_STREAM_CAPTURE_UNSUPPORTED` from `cuStreamSynchronize`. The op is `aten::_local_scalar_dense`. Line 14 also calls `.item()`, and lines 15-16 use the resulting Python int for dynamic KV-cache slicing. Capture needs a model-side change to a fixed cache with a tensor offset and mask. Report `.stageset/runs/20261201-225334-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-225334-RUN.md` |
| FACT-0295 | 2026-12-01 | Keeping the zero-size `conditioner(empty_tokens)` and `torch.cat` eager, then capturing only `flow_lm._sample_next_latent` with `capture_error_mode="relaxed"`, still fails with `cudaErrorStreamCaptureInvalidated`. Relaxed mode does not name the op. A static scan of `complete_kv` and a rerun with `CUDA_LAUNCH_BLOCKING=1` name it: `attention.py:12`, `cuStreamSynchronize`. Report `.stageset/runs/20261201-225334-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-225334-RUN.md` |
| FACT-0296 | 2026-12-01 | The 22:47 T4 gap probe did not use `torch.no_grad()`, but serving does. With no_grad at B=64, `cond` wall p50 is 14.75 ms, not 31.347 ms, and `first` is 19.26 ms, not 42.812 ms. The 57.5% gap estimate in FACT-0292 is invalid; it included autograd overhead that serving does not pay. Report `.stageset/runs/20261201-231137-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-231137-RUN.md` |
| FACT-0297 | 2026-12-01 | A probe-only monkeypatch of `complete_kv` that uses a CPU int offset (flow_lm only, original path as fallback for mimi) is output-exact: cond, first latent, first audio, and mel distance are all 0.0; all six flow_lm layers share one offset (error 0, row spread 0). At B=64 it saves 0.551 ms on cond (3.7%) and 0.515 ms on first (2.7%), 1.066 ms total (3.1%). This is below the 5% gate. Stop the CUDA graph direction; do not redesign the cache. The next host sync if capture were tried is `attention.py:110`, `bool((pad > 0).any())`. Report `.stageset/runs/20261201-231137-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-231137-RUN.md` |
| FACT-0298 | 2026-12-01 | TensorRT is available on the Modal T4. The probe image with `torch-tensorrt==2.15.0` reports torch 2.15.0+cu132, CUDA 13.2, TRT 11.4.0.106, capability 7.5. A trivial engine builds with `ir="dynamo"` and matches eager exactly (max_abs 0.0). Report `.stageset/runs/20261201-233105-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-233105-RUN.md` |
| FACT-0299 | 2026-12-01 | At B=192 on T4, the stateless flow decoder (`flow_net`, lsd, 2 time conds, sampler steps 1) compiles with torch_tensorrt `ir="dynamo"`. Isolated per call: eager 2.5488 ms, TRT 2.7954 ms (9.7% slower). Full `cond` block: eager 37.961 ms, TRT 36.659 ms (1.302 ms faster, 3.4%). FP16 TRT vs FP32 eager flow decoder: max abs 0.039, mean abs 0.004. The 3.4% block gain is below the 15% gate. The stateful transformer is not compiled. Report `.stageset/runs/20261201-233105-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-233105-RUN.md` |
| FACT-0300 | 2026-12-01 | Fresh single-process T4 WS gate sweep (`ws_gate_probe`, sentence, 24 frames, profile v1, formation fast, no-control), 0 errors, median/worst p95 in ms: B=64 61.1/63.6, 80 68.4/70.2, 96 80.7/1088.3, 128 99.5/99.9, 160 124.1/127.1, 192 142.0/142.6, 224 158.4/160.8, 256 187.5/895.0, 288 209.7/1012.2, 320 232.0/1259.5, 384 272.0/276.1, 448 312.0/648.3. B=512 was aborted. Max B by median p95: 100/120 ms 128, 150 ms 192, 180 ms 224, 200 ms 256, 220 ms 288, 250 ms 320, 280/300 ms 384, 320/350 ms 448, 360 ms 512 (prior FACT-0259 351.94/354.28). Worst p95 stalls at B=96 and B=256-448 from batch splits. **This is single T4 (one uvicorn, one BatchWorker), not the split T4.** Split T4 B=512 is 289.19/290.99 ms (FACT-0290), so this table is a lower bound for split T4. Report `.stageset/runs/20261201-235325-RUN.md`. | Project | CURRENT | `.stageset/runs/20261201-235325-RUN.md` |
| FACT-0301 | 2026-12-02 | The split T4 is deployed as a real API on app `arsenal-tts-t4` (state `deployed`, 0 tasks, no containers). New `serve_split` in `Code/deploy/modal_app.py` mirrors the L4 layout: 2 GPU workers, 4 uvicorn front-ends, one T4, port 8081, `cpu=8`, `min_containers=0`, `max_containers=1`, `scaledown_window=1200`. URL `https://tushar-ps2--arsenal-tts-t4-serve-split.us-east.modal.run`. Existing `serve` asgi URL is `https://tushar-ps2--arsenal-tts-t4-serve.us-east.modal.run`. `modal deploy` took 4.126 s with the cached image and used no GPU. Split endpoint is WebSocket-only; `POST /tts` returns 500 (FACT-0279). First request after idle cold-starts; warm for 20 minutes after a request. Report `.stageset/runs/20261202-000437-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-000437-RUN.md` |
| FACT-0302 | 2026-12-02 | Kaggle T4 probe environment: 1 visible Tesla T4 on GPU 0, 4 vCPU, 31.35 GB RAM, torch 2.11.0+cu130, CUDA 13.0, 70 W power limit. MPS control exists. DCGM is absent. `nvidia-smi dmon` works. Backup `2dec-morning-backup` was made before the probe. Report `.stageset/runs/20261202-150811-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-150811-RUN.md` |
| FACT-0303 | 2026-12-02 | Kaggle T4 steady batch, 24 frames: B64 steady 62.89 ms, flow 13.84, mimi 9.13, other 39.92, GPU busy 36.53%, RTF batch 0.786. B128 67.96 ms, flow 13.51, mimi 14.66, other 39.79, busy 41.45%, RTF 0.849. B256 101.86 ms, flow 15.41, mimi 28.83, other 57.62, busy 43.43%, RTF 1.273. Max rows with RTF <= 0.7 is none. Max rows with RTF <= 1.0 is 128. `other_ms` dominates. Mimi decoder is already FP16. Report `.stageset/runs/20261202-150811-RUN-02.md`. | Project | CURRENT | `.stageset/runs/20261202-150811-RUN-02.md` |
| FACT-0304 | 2026-12-02 | Kaggle T4 Mimi `decode_group=4`: B128 mimi 15.07 -> 12.94 ms, saved 2.13 ms/frame (14.11%). B256 28.85 -> 26.68 ms, saved 2.17 ms/frame (7.52%). Parity exact at temp 0. Gate is >= 15%, so B128 is just below. Report `.stageset/runs/20261202-150811-RUN-03.md`. | Project | CURRENT | `.stageset/runs/20261202-150811-RUN-03.md` |
| FACT-0305 | 2026-12-02 | Kaggle T4 phase 3 at temp 0.0: baseline 70.69 ms, `cudnn.benchmark` 63.42 ms (10.3% faster), `channels_last` 66.57 ms (5.8% faster). Both parity exact: max_abs_diff 0.0, corr 1.0, mel_l1 0.0. The first phase 3 timing run used temp 0.3, so its parity was invalid. Gemv reshape microbench saved 10.38% but only 0.0038 ms absolute. Report `.stageset/runs/20261202-150812-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-150812-RUN.md` |
| FACT-0306 | 2026-12-02 | Kaggle T4 flow/Mimi overlap: B128 73.13 -> 71.15 ms, saved 1.98 ms/frame (2.71%). B256 107.34 -> 105.08 ms, saved 2.26 ms/frame (2.11%). Parity exact. Gate is >= 5%, so both fail. Report `.stageset/runs/20261202-150812-RUN-02.md`. | Project | CURRENT | `.stageset/runs/20261202-150812-RUN-02.md` |
| FACT-0307 | 2026-12-02 | Kaggle T4 streaming N=32 single worker: 32 completed, 0 errors, wall 8.43 s. TTFA p50 289.99 ms, p95 297.44, worst 298.48. All 32 streams underran. 70 underrun frames. Max late 516.75 ms. Max gap 2654.07 ms. GPU util avg 26.11%, max 42%. Power avg 31.13 W, max 34.97 W. Stopped at N=32 per rule. Zero-underrun N not reached. Max gap is a chunk boundary, but playback still underruns with 200 ms prebuffer. Report `.stageset/runs/20261202-150812-RUN-03.md`. | Project | CURRENT | `.stageset/runs/20261202-150812-RUN-03.md` |
| FACT-0308 | 2026-12-02 | Kaggle T4 12 s steady B128 load: 14 runs, GPU util avg 45.77%, max 78%. Power avg 51.40 W, max 75.92 W. DCGM absent. Report `.stageset/runs/20261202-150812-RUN-04.md`. | Project | CURRENT | `.stageset/runs/20261202-150812-RUN-04.md` |
| FACT-0309 | 2026-12-02 | Kaggle T4 cancel bug reproduced in-process: first TTFA 391.35 ms, 51 blobs total, 50 blobs after cancel, 14560 ms extra audio. The worker raised `InvalidStateError: CANCELLED` when it called `job.future.set_result(part)`. Cause: WS cancel sets only `state["cancelled"]`; it does not cancel the active job. Remote job has no cancel op. Patch `.stageset/2dec-cancel-fix.patch` is written and not applied. Report `.stageset/runs/20261202-150813-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-150813-RUN.md` |
| FACT-0310 | 2026-12-02 | Kaggle T4 continuous batching audit: `complete_kv` at `pocket-tts/pocket_tts/modules/attention.py:12` rejects non-uniform row offsets. Cache state is `offset[B]`, `pad[B]`, `cache[2,B,T,H,D]`. Mask uses one shared offset. `pad` handles right-aligned prefixes only. Mimi state has slice and compaction helpers, but there is no slot allocator, per-row mask, or mixed prefill/decode scheduler. Continuous batching is not a drop-in. Report `.stageset/runs/20261202-150813-RUN-02.md`. | Project | CURRENT | `.stageset/runs/20261202-150813-RUN-02.md` |
| FACT-0311 | 2026-12-02 | Kaggle T4 audio cache design: `ChunkCache` at `Code/batch/call_chunker.py:167` caches text chunks only. No audio cache exists. Design keys on normalized text, voice, language, accent, stream mode, frame group, and model revision. It uses LRU in the front-end and optional worker/disk cache, replays the same blob and event shape, and caches only completed utterances. Report `.stageset/runs/20261202-150813-RUN-03.md`. | Project | CURRENT | `.stageset/runs/20261202-150813-RUN-03.md` |
| FACT-0312 | 2026-12-02 | Kaggle T4 P1 `other_ms` breakdown with a 4-frame PCM callback like the server: clean steady B128 82.77 ms, B256 123.88 ms. B128 per step: flow 14.15, mimi 13.11, PCM callback 27.57 (26.91 convert), state/KV 8.32, sampler CPU 0.03, queue/emit 2.65, residual 26.27. B256: flow 15.20, mimi 27.36, PCM callback 60.20 (58.97 convert), state/KV 16.58, sampler CPU 0.03, queue/emit 5.88, residual 25.81. cProfile wall 92.11/151.08 ms. Top B128 tottime: `Tensor.cpu` 421.6 ms total, `complete_kv` 193.5, `conv1d` 168.0, `linear` 125.1, `float` 109.5. GPU busy 32.08%/42.26%, idle 87.58/108.65 ms per step, max kernel gap 130.57/123.66 ms. Report `.stageset/runs/20261202-154044-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-154044-RUN.md` |
| FACT-0313 | 2026-12-02 | Kaggle T4 P2 thread sweep: B128 steady ms 68.40 (1 thread), 67.87 (2), 68.73 (4). B256 96.40, 96.53, 97.24. Flow and mimi stay within noise. Two threads is best by 0.5% at B128 and 0.1% at B256. No CPU contention gain. Report `.stageset/runs/20261202-154044-RUN-02.md`. | Project | CURRENT | `.stageset/runs/20261202-154044-RUN-02.md` |
| FACT-0314 | 2026-12-02 | Kaggle T4 P3 separate-process stream sweep (server and nice'd client separate). Fixed4 TTFA p50: N8 444.5, N16 381.6, N24 392.1 ms. Ramp1244: 439.7, 386.3, 384.7 ms. Underrun frames at 200/300 ms prebuffer: fixed4 N8 40/8, N16 16/16, N24 25/24; ramp1244 N8 40/24, N16 64/32, N24 99/49. Chunk-boundary batch wait total: fixed4 1286/2820/5054 ms; ramp1244 1192/2672/4908 ms. Max chunk-boundary wait 108-129 ms. Send gaps max 1039-2188 ms. Ramp does not lower TTFA and raises underruns at N16/24. Ramp needs `.stageset/2dec-group-ramp.patch`; the working tree does not contain it. Report `.stageset/runs/20261202-154044-RUN-03.md`. | Project | CURRENT | `.stageset/runs/20261202-154044-RUN-03.md` |
| FACT-0315 | 2026-12-02 | Kaggle T4 P4: a cancelled row still computes. Two jobs batched together; job0 was cancelled after its first chunk. Job0 produced 363 chunks total and 362 after cancel. Job1 produced 361 chunks. Job0 future ended with `CancelledError`. Patch to drop the row from the active set is `.stageset/2dec-cancel-row-drop.patch`; the combined patch `.stageset/2dec-cancel-fix.patch` includes it. Neither is applied. Report `.stageset/runs/20261202-154045-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-154045-RUN.md` |
| FACT-0316 | 2026-12-02 | Kaggle T4 P5 `cudnn.benchmark`: no prewarm B128/24 cold 119.71 ms/step vs warm 62.98 (+90.06% wall). After a 9-bucket prewarm (B64/128/256 x frames 8/24/64, 28.46 s total), prewarmed shapes show no spike: B128/24 -1.87%, B64/64 +1.10%, B256/24 -0.27%. New cold shapes still spike: B96/32 83.48 vs 52.18 (+59.99%), B160/32 135.85 vs 67.80 (+100.37%), B224/48 148.19 vs 81.66 (+81.46%). Prewarm exact shapes; new shapes still autotune. Report `.stageset/runs/20261202-154045-RUN-02.md`. | Project | CURRENT | `.stageset/runs/20261202-154045-RUN-02.md` |
| FACT-0317 | 2026-12-02 | Kaggle T4 fast-step A/B/D, parity 0.0, B64/128/256 step ms: baseline 62.36/80.57/127.72; A GPU int16 55.58/76.22/125.95; B pinned 4-frame copy 50.75/65.64/109.44; A+B 50.77/66.46/118.45; D flow_lm CPU-int KV + no pad.any 56.09/75.73/124.25; B+D 55.16/60.99/107.00; A+B+D 50.02/62.39/113.38. B is the main win; A helps B64 only; B+D is best parity-safe at B128/256. Report `Code/tools/out/kaggle_t4/FASTSTEP-REPORT.md`. | Project | CURRENT | `Code/tools/out/kaggle_t4/FASTSTEP-REPORT.md` |
| FACT-0318 | 2026-12-02 | Kaggle T4 C overlap pipeline (`overlap_decode=True` with A+B sink) is parity exact but slower: B64 56.31, B128 80.06, B256 134.98 ms vs A+B+D 50.02/62.39/113.38. Mimi group 1 is not parity-safe (30/23/122 LSB); group 4 is exact and faster. Report `Code/tools/out/kaggle_t4/FASTSTEP-REPORT.md`. | Project | CURRENT | `Code/tools/out/kaggle_t4/FASTSTEP-REPORT.md` |
| FACT-0319 | 2026-12-02 | Kaggle T4 F sync count with `set_sync_debug_mode("warn")`, A+B+D, B64/8 frames/8 steps: 72 warnings. Steady ~6.5/step: `batched_stream.py:657` 2.0, Mimi `attention.py:12` 1.5, `attention.py:14` 1.5, `attention.py:110` 1.5. Setup/lazy: `batched_stream.py:334/336/337/196` and `faststep.py:118` 0.25 each. D removed flow_lm `complete_kv` and `pad.any`; Mimi still syncs. Report `Code/tools/out/kaggle_t4/FASTSTEP-REPORT.md`. | Project | CURRENT | `Code/tools/out/kaggle_t4/FASTSTEP-REPORT.md` |
| FACT-0320 | 2026-12-02 | Kaggle T4 G streaming with cudnn prewarm, N=8/16/24/32/48, fixed4, nice'd client: 0 errors, TTFA p50 536.2/493.6/521.6/552.1/320.3 ms; underrun frames 200/300 52/14, 92/16, 165/149, 208/181, 77/74. Send gaps dominate (sum 28.8/64.6/107.8/147.1/272.0 s); chunk-boundary second; batch_wait classified 0 but total 1.2/2.9/4.8/7.0/17.9 s. cudnn prewarm did not lower TTFA vs P3 (N24 521.6 vs 392.1) because prewarm text/shape did not match. Report `Code/tools/out/kaggle_t4/G-REPORT.md`. | Project | CURRENT | `Code/tools/out/kaggle_t4/G-REPORT.md` |
| FACT-0321 | 2026-12-02 | Kaggle T4 I bucket prewarm 64/128/192/256 x 8/24/64: exact buckets after prewarm spike -0.99% to +3.68%. New shapes still spike: 48x24 +66.61%, 96x32 +51.96%, 160x32 +103.18%, 224x48 +83.74%, 288x24 +113.22%. Pad to buckets. Report `Code/tools/out/kaggle_t4/I-REPORT.md`. | Project | CURRENT | `Code/tools/out/kaggle_t4/I-REPORT.md` |
| FACT-0322 | 2026-12-02 | Kaggle T4 J: `.stageset/2dec-cancel-fix.patch` applied in `/tmp/jscratch`; P4 rerun gives `job0_chunks_after_cancel=0`, `job1_chunks=373`, `job0_future_exception=CancelledError()`. `cid` is defined at `Code/batch/ipc.py:411` before `op == "cancel"` and used in the reply. Row drop works. H ran on the HTTP prefetch path: 0 errors, but mixed vs WS; N48 much worse (841/684 underrun frames vs 77/74). WS prefetch still not implemented. Report `Code/tools/out/kaggle_t4/J-REPORT.md` and `Code/tools/out/kaggle_t4/FASTSTEP-REPORT.md`. | Project | CURRENT | `Code/tools/out/kaggle_t4/J-REPORT.md` |

| FACT-0323 | 2026-12-02 | T4 items 2-4 (`kaggle-T4`, 24 frames, group 4, parity 0.0). B+D vs S3 step ms: B64 57.69/47.35, B96 64.30/51.56, B128 66.00/61.25, B160 75.48/68.61, B192 84.38/80.25, B256 103.94/103.26. S3 RTF 0.592/0.645/0.766/0.858/1.003/1.291. S3 holds RTF<=0.7 to ~111 rows and RTF<=1.0 to ~191 rows. S3 = `countdown_async=True` (pinned readback, flush one step later) plus Mimi host KV offset/pad. `loop_ms` drops 13.24 to 0.56. Report `.stageset/runs/20261202-164814-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-164814-RUN.md` |
| FACT-0324 | 2026-12-02 | T4 item 2 pipelined sink (double-buffered pinned + sender thread), parity 0.0: B64 50.03 (-13.3%), B96 55.11 (-14.3%), B128 63.87 (-3.2%), B160 73.39 (-2.8%), B192 84.70 (+0.4%), B256 113.24 (+9.0%) vs B+D. `send_ms` at B256 rises 6.74 to 54.68 ms. The extra thread loses at high B on 4 vCPU. Report `.stageset/runs/20261202-164814-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-164814-RUN.md` |
| FACT-0325 | 2026-12-02 | T4 item 5 WS prefetch A/B, 0 errors, same code. TTFA p50 pf0/pf1: N8 427.1/416.7, N16 379.0/402.4, N24 390.0/379.8, N32 293.0/279.5 ms. Underrun frames at 200: 40/8, 16/16, 33/26, 40/32. At 300: 8/8, 16/16, 27/25, 3/0. Send gap sum drops 20-32% at every N. Batch wait sum rises to 7647/13790/21547/23386 ms. Prefetch is on by default (`ARSENAL_WS_PREFETCH=1`). Report `.stageset/runs/20261202-164814-RUN-02.md`. | Project | CURRENT | `.stageset/runs/20261202-164814-RUN-02.md` |
| FACT-0326 | 2026-12-02 | T4 item 7: after a 24-shape bucket prewarm (rows 32..256 step 32, frames 8/24/64), B96/B160/B224 at 24 frames have cold spike +0.36/+0.11/-0.56%; 96x32, 160x32, 224x48 have -0.02/-0.01/-1.41%. Non-bucket B100 and B250 run with `cudnn.benchmark=false` and show +9.09% and +1.91% cold extra. New file `Code/batch/cudnn_policy.py`; `apply_bucket_policy` runs at the start of `_stream_single`. Report `.stageset/runs/20261202-164815-RUN-02.md`. | Project | CURRENT | `.stageset/runs/20261202-164815-RUN-02.md` |
| FACT-0327 | 2026-12-02 | T4 item 6: `RemoteWorkerPool` in `Code/batch/ipc.py` routes each job to the worker with the lowest (local inflight rows + remote `queue_depth`). Unit check with fake workers passes all seven assertions. `ARSENAL_WORKER_ROUTE=least` is the default for more than one socket. The 16-stream WS replay over IPC is blocked: the front-end records 16 call sessions but `queue_depth` stays 0 and all clients time out. One stream through the same pool returns audio. A static single worker shows the same 16-stream stall, so the router is not the cause. Report `.stageset/runs/20261202-164815-RUN.md`. | Project | CURRENT | `.stageset/runs/20261202-164815-RUN.md` |

- FACT-0339: with `ARSENAL_DIAG=1`, 16 long texts each print `WSDBG arrive` and
  `WSDBG before submit`, so the WebSocket text reaches the submit call. No
  traceback follows, `/health` still answers (`queue_depth` 0,
  `active_call_sessions` 16), and no PCM leaves. The stall is after the submit
  call returns, not in the read path.
- FACT-0340: `ARSENAL_WS_PREFETCH_DEPTH=2` is available in the front-end. Depth
  2 queues the next two chunks and opens each gate after the previous sender
  finishes. Depth 0 keeps the old one-chunk path.
- FACT-0341: `countdown_async` is now ON by default in `BatchedStream.__init__`
  (`countdown_async: bool = True`).

- FACT-0342: The N=16 long-text stall was not a submit stall. The remote WS text
  branch sent `chunk_start` and `chunk_done` but no `utterance_done`, so every
  client waited for its 180 s timeout. `Code/batch/server.py` now sends
  `utterance_done` and an `error` event with the job exception. N=16 long text
  gives 16/16 streams, 0 errors, 1548 frames. Report
  `.stageset/runs/20261202-181247-RUN.md`.
- FACT-0343: The GPU-side `on_chunk` in `Code/batch/ipc.py` read `job` before
  `worker.submit` assigned it. A fast worker raised `NameError` and dropped the
  chunk. A `job_ref` holder fixes it. `Code/tests/test_ipc_split.py` passes 4/4.
  Report `.stageset/runs/20261202-181247-RUN.md`.
- FACT-0344: Stream matrix on one T4 over IPC, 3 repeats, 0 errors in all 45
  cells. One worker medians: N=8 p95 86.2 ms, N=16 96.4, N=24 113.2, N=32
  156.0, N=48 135.0. Two workers: 96.0/104.1/147.3/114.6/169.0. Four workers:
  176.8/237.6/252.2/311.2/633.8. One worker is the best setting. Report
  `.stageset/runs/20261202-182000-RUN.md`.
- FACT-0345: `pcm_group_bytes` in `Code/batch/server.py` makes int16 on the GPU
  and copies into a cached pinned buffer. Output bytes are identical to the old
  path. B256x4 group cost: new 1.05 ms, old 1.69 ms warm, 5.57 ms cold. The
  37.2 ms in the p6 timeline is probe-only numpy work, not server cost. Report
  `.stageset/runs/20261202-182000-RUN-02.md`.
- FACT-0346: Kaggle T4 split A/B sweep, 48 cells, 3 repeats, 0 errors, B =
  384 to 768. A (morning) medians: 824.2/712.2/780.3/855.0/935.9/16691.7 ms.
  B (new tree) medians: 1776.4/1460.6/791.5/6847.1/902.1/15397.1 ms. A and B
  are equal at B=512 within noise (780 vs 791 ms). B=768 collapses in both.
  Report `.stageset/runs/20261202-191958-RUN.md`.
- FACT-0347: On one Kaggle host with 4 vCPU, 4 front-end processes plus 2 GPU
  workers plus the load client saturate the CPU. A single cell spreads 4 to
  13 s in p95 across 3 repeats. GPU util stays at 35 to 39 percent and power
  at 33 to 36 W while calls wait. The morning L4 numbers (B=512 median
  289 ms) are not reproducible here. Report `20261202-191958-RUN.md`.
- FACT-0348: Layouts on the new tree: 2FE+2W B512 median 7345.2 ms, B576
  881.7; 4FE+1W B512 4588.2, B576 1748.7; 4FE+2W B512 791.5, B576 6847.1. All
  0 errors. No layout is clean on this host. The earlier 1W advantage holds
  only at low N. Report `20261202-191958-RUN.md`.
- FACT-0349: Sustained live calls on Kaggle T4, 4FE+2W, 5 to 15 s utterances,
  Poisson, 200 ms prebuffer: N=128 gives 342 utterances, 0 errors, TTFA p50
  2645 ms, p95 4251 ms, 8 underrun streams, max gap 2675 ms. N=384 gives 781
  utterances, 0 errors, p50 3517, p95 7851, 167 underrun streams, max gap
  3178 ms. The zero-underrun N is below 128 and is not yet measured. Report
  `20261202-191958-RUN.md`.
- FACT-0350: The split load client sent no timestamps, so the front-end
  `ws_send_to_recv_ms` was 0.0 and `stage_ms` was empty. `chunk_timing`
  events already carry `submit_ns`, `batch_start_ns`, `first_emit_ns`,
  `first_byte_sent_ns`, and `batch_wait_ms`. `Code/tools/kaggle_t4_ws_load.py`
  now reads them and sends `sent_ns`.
- FACT-0351: Modal T4, 4FE+2W, 4 repeats, 0 errors: B=512 p50 278.3,
  median p95 290.4, worst 291.6; B=640 p50 344.3, median p95 359.9, worst
  365.1. Stage p50 at B=512: prep 10.96, cond 97.19, first 78.46. At B=640:
  12.37 / 126.79 / 92.12. Max passing B is 512, +1.4 ms against the morning
  289/291. Report `.stageset/runs/20261202-221500-RUN.md`.
- FACT-0352: Cond against text tokens on T4 at B=256: 4 tokens 20.87 ms,
  17 tokens 48.08, 32 tokens 88.02. Slope 2.24 ms per token, intercept
  12.3 ms. First does not scale with tokens (86.8 to 96.6 ms) and scales with
  rows. Report `20261202-221500-RUN.md`.
- FACT-0353: The first chunk is already about three words, so the new
  `ARSENAL_CALL_FIRST_MAX_TOKENS` cap at 8, 12, and 16 tokens is a no-op:
  median p95 331.2 / 335.7 / 341.6 ms against a warm 306.9 ms at cap 0.
  WAV files for English and Hindi are written and not listened to. Report
  `20261202-221500-RUN.md`.
- FACT-0354: Padding waste: a mixed 16.4-token batch at B=256 costs 85.35 ms
  against 88.02 ms for a uniform 34-token batch and 48.08 ms for a uniform
  17-token batch. Six length buckets cost 103.6 ms, worse than one mixed
  batch. Segmentation pays the fixed 12 ms cond cost per batch.
- FACT-0355: Stale 200 ms remote depth, 640-row straggler after 320 preloaded
  rows: worst batch wait 554.3 ms for the current picker, 450.2 for strict
  even split, 420.7 for even-least with fresh inflight. End skew 1300.2 /
  1052.0 / 397.6 ms. For forty 16-row batches: 191.2 / 20.0 / 20.0 ms.
  `ARSENAL_WORKER_ROUTE` now accepts `even` and `even-least`; default stays
  `least`. Report `20261202-221500-RUN.md`.
- FACT-0356: The cond pass does not recompute the voice prefix. The
  conditioned profile `voice_state` already holds the voice KV at offset 52
  tokens. Each call clones it to B rows and runs cond over text tokens only.
  Voice 52 tokens, text 51 tokens. Report `.stageset/runs/20261202-230500-RUN.md`.
- FACT-0357: Kaggle T4, medians of 3: B=128 clone 3.87 ms, cond text 79.94 ms,
  first 56.01 (flow 19.35, Mimi 37.25), state 412 MB. B=256 clone 5.84, cond
  130.54, first 89.04 (flow 20.37, Mimi 71.28), state 824 MB. Recomputing the
  voice prefix would add 62.84 and 123.85 ms. Report `20261202-230500-RUN.md`.
- FACT-0358: Single-compute voice KV plus expansion to 8 rows is exact:
  finite KV max abs diff 0.0, offsets equal, first-step latent bitwise equal
  with diff 0.0. `cache_bitwise_equal` is False only because untouched slots
  hold NaN. The path is already cached in production, so it ships nothing.
  Report `20261202-230500-RUN.md`.
- FACT-0359: Expected T4 B=512 stage p50 with text-cond cache hits: prep
  10.96, cond 0, first 78.46, first-byte compute 89.4 ms against 186.6 ms
  today. End-to-end p95 would fall by up to the 97.19 ms cond term.
- FACT-0360: The remote-frontend branch in `Code/batch/server.py` sent
  `chunk_done` but skipped `utterance_done` when `ARSENAL_WS_NO_CONTROL=1`.
  Every load-client utterance then hit its deadline: N=16 16/16 `timeout`,
  N=64 64/64 `timeout`. Fix: send `utterance_done` unconditionally in the
  remote branch and gate only `chunk_start`. Verified after fix, N=16,
  prebuffer 500, duration 10 s, 4FE+2W: 37/37 completed, 0 errors, TTFA p50
  840.5 ms, p95 2073.3 ms, underruns 2 streams and 34 frames (cold start).
  Session `.stageset/sessions/maintenance-20261203-t4-sustained-direction.md`.
- FACT-0361: `Code/tools/kaggle_t4_ws_load.py` sustained mode opened a new
  WebSocket for every utterance. Warmup with 9 calls at prebuffer 1000 ms had
  TTFA p50 1178 ms. Changed to one persistent WebSocket per stream with
  multiple `text` messages and 3-6 s turns. That is the live-call model; the
  per-utterance reconnect path is retired for sustained tests.
- FACT-0362: T4 container CPU masks are unstable under `cpu=8`. One launch
  exposed 8 vCPU; 4FE+2W gave one core per worker and N=64 at prebuffer 200
  had TTFA p50 1752 ms with 17/214 past utterances underrun (old reconnect
  client). Another launch exposed 24 vCPU; 1FE+2W gave five cores per worker.
  `sustained` now prints `n` and the cgroup quota in `READY`. Compare runs only
  at the same `n`.
- FACT-0363: T4 capacity for `cpu=8,memory=16384` can queue for more than
  11 minutes; a queued app costs no GPU credits until it schedules. Historical
  mitigation is a capacity hunter that keeps a window of attempts and keeps
  the first scheduled app. `Code/deploy/hunt_l4.py` is the L4 version;
  `Code/deploy/hunt_t4.py` adapts it to `modal_t4_sustained.py::sustained`.
- FACT-0364: The hunter control surface is `modal container list --json` for
  the winner and `modal app stop -y <app-id>` for losers. Ephemeral detached
  apps do appear in `modal app list --json` with state `ephemeral (detached)`,
  so the hunter can stop queued losers by app id before they schedule.
- FACT-0365: `underruns()` in `Code/tools/kaggle_t4_ws_load.py` used a global
  `t0_ref`, which every concurrent utterance overwrote. Underrun counts from
  the first persistent-call run (N=64 p200 29/410, N=128 p200 14/678) are
  invalid. Fixed: pass the per-utterance `t0`. Report
  `.stageset/runs/20261203-134836-RUN.md`.
- FACT-0366: Modal T4, 1FE+2W, n=24, 3-6 s turns, 15 s window, 0 errors at
  every N 64-256. Max N with zero underruns: p200 0, p500 0, p1000 0, p3000
  192. p3000 clean at N=64/128/192. p3000 N=256 fails: 71/256 streams, 71/839
  turns, 1593 frames late, TTFA p95 3796 ms. p1000 N=64 already fails
  (121/358 turns); N=256 fails (609/962). Report
  `.stageset/runs/20261203-134836-RUN.md`.
- FACT-0367: The sustained bound is per-turn first-byte admission, not steady
  stream RTF. New `chunk_done.fe_first_byte_ms` p50 equals TTFA p50 within
  1 ms: p3000 N64 635, N128 943, N192 1214, N256 1658 ms. Burst first-byte
  compute is about 186 ms. Each affected stream loses about one blob on one
  turn, not continuous frames. Report `.stageset/runs/20261203-134836-RUN.md`.
- FACT-0368: `Code/deploy/hunt_t4.py` works. Six detached attempts, first T4
  container wins, all other `arsenal-t4-sustained` apps stopped by id. One
  poll saw two containers and the loser was stopped within 5 s. The controller
  must launch with `Popen`; `modal run --detach` still streams logs and blocks
  `subprocess.run`.
- FACT-0369: Worker-side admission timing plumbed through the remote path:
  `ipc.py` sends `result.timing` with `created_at`, `started_at`,
  `submit_ns`, `batch_start_ns`, `first_emit_ns`, `batch_wait_ms`
  (`started_at - created_at`); `server.py` emits
  `chunk_done.worker_batch_wait_ms` from `job.future.result()`; the load client
  aggregates `batch_wait_p50_ms` / `admission_wait_p50_ms` and emits per-turn
  `TURN` / `TURNSTAT` lines with `--log-turns`. Verified on Modal T4:
  68 visible turns at N=64/p500/MF=24, `batch_wait_ms` p50 1067 / p95 1607 ms,
  `fe_first_byte_ms` p50 1142 / p95 1663 ms, TTFA within ~80 ms of batch wait.
  Source: `/tmp/t4_app.log` (winner `ap-hDYlCYy2VDrwABdJRfQkXp`).
- FACT-0370: Admission-bound diagnostic, Modal T4 1FE+2W, n=24,
  prebuffer 500 ms, max_frames 24, 3-6 s turns, duration 10 s: 220
  utterances, 0 errors, TTFA p50 927 ms / p95 1649 ms, `batch_wait_p50_ms`
  1015 ms, underrun streams 62/64, underrun frames 1795. p500 zero-underrun N
  is 0 at N=64. Per-turn admission behind an in-flight batch, not steady RTF,
  is the limit. Source: `.stageset/runs/20261203-141000-RUN.md`.
- FACT-0371: Lane split implemented (`ARSENAL_WORKER_ROUTE=lane`,
  `ARSENAL_LANE_FIRST_FRAMES=16`): first <=16 frames to `CALL_FIRST`
  (`min(max_frames, 16)` cap), continuation to `CALL_CONT` at `max_frames`;
  both jobs submit before either drains; one `chunk_done`/`utterance_done`
  with per-lane `batch_wait_ms`. First lane run (N=64/p500/MF=24/duration 10
  s, n=24) FAILED: 64/64 timeouts because the lane branch gated
  `chunk_done`/`utterance_done` on `skip_control` (True under
  `ARSENAL_WS_NO_CONTROL=1`); the non-lane path already sends both
  unconditionally. Fix: send both unconditionally in the lane branch. Rerun
  pending. Source: `Code/batch/ipc.py`, `Code/batch/server.py`,
  `Code/deploy/modal_t4_sustained.py`, `Code/deploy/hunt_t4.py`;
  `/tmp/t4_app.log` (winner `ap-hDYlCYy2VDrwABdJRfQkXp`).
- FACT-0372: The sustained probe starved the second GPU worker. Each frontend
  got only `ARSENAL_WORKER_SOCK` (one socket), so worker 1 stayed idle at 0.9%
  and 0.2% busy and `ARSENAL_WORKER_ROUTE=lane` never engaged. `server.py`
  needs `ARSENAL_WORKER_SOCKS` with more than one item to build a
  `RemoteWorkerPool`. Fix: the probe now sets the plural list for every
  frontend. With the fix, plain N=64 has worker busy 86.1/81.7%. Source:
  `.stageset/runs/20261203-085836-RUN.md`.
- FACT-0373: Modal T4 lane A/B, one container n=14, N=64, prebuffer 500 ms,
  max_frames 24, 1FE+2W, 10 s, 0 errors both cells. Plain (least) TTFA p50
  1097.1 / p95 1805.2 ms, batch wait p50 1057.4 ms, underrun 63/64 streams,
  135 utterances, 2118 frames, worker busy 86.1/81.7%. Lane TTFA p50 333.8 /
  p95 741.2 ms, batch wait p50 317.8 ms, underrun 64/64 streams, 117
  utterances, 3974 frames, worker busy 0.6/79.3%. Lane cuts TTFA 3.3x but
  raises frame loss per utterance from 10.4 to 32.6. Lane is not a clean win.
  Source: `.stageset/runs/20261203-085836-RUN.md`.
- FACT-0374: The lane route does not balance workers for short turns.
  `ipc._pick` sends `CALL_FIRST`/`NORMAL` to worker 0 and `CALL_CONT` to
  worker 1, but `split_by_frame_budget(text, 16)` on a 3-6 s turn usually
  yields one part, so worker 0 stays idle and worker 1 carries the load
  (busy 0.6/79.3%). Source: `.stageset/runs/20261203-085836-RUN.md`.
- FACT-0375: Target-config T4 cells, one container n=14, N=64, prebuffer
  500 ms, 1FE+2W with two worker sockets, conditioned voice `v1`, sentence
  mode, 0 errors. Plain first-frames 16/24/32: TTFA p50 713.7/905.3/1322.7 ms,
  p95 1296.9/1936.1/2142.8 ms, batch wait p50 692.2/797.4/1220.5 ms,
  underrun frames 1397/2123/2677, frames per turn 5.3/10.7/15.1, worker busy
  82/82, 82/83, 88/88%. Lane at 24: TTFA p50 488.6 / p95 1495.9 ms, batch wait
  258.5 ms, 4944 underrun frames (39.6 per turn), worker busy 0.6/78.6%.
  No cell has zero underrun streams. Source:
  `.stageset/runs/20261203-091125-RUN.md`.
- FACT-0376: The first-chunk frame cap sets the admission tail. On the same
  container and mask, TTFA p50 and batch wait p50 both rise with the cap
  (16 < 24 < 32), and lost frames per turn rise with it. A smaller first chunk
  is better for latency and continuity at N=64/prebuffer 500. The fixed 24 is
  not the latency-optimal value. Source:
  `.stageset/runs/20261203-091125-RUN.md`.
- FACT-0377: The sustained gate contradicts the client deadline model. The
  client marks frame k late when arrival > `t0 + prebuffer + 80 ms * k`, so at
  prebuffer 500 ms a first frame later than 500 ms is already late. Tier A asks
  for N=192, prebuffer 500 ms, 0 underruns, TTFA p95 <= 600 ms; the 600 ms
  allowance alone forces about 5% late first frames. Best measured TTFA under
  load is p50 488.6 ms (lane) and 713.7 ms (plain first 16), both with p95
  above 500 ms. The gate needs one of: first-blob exemption, prebuffer floor
  800-1000 ms, or TTFA p95 <= 500 ms. Source:
  `SUMMARY-FOR-CLAUDE.md`, `Code/tools/kaggle_t4_ws_load.py`.
- FACT-0378: P0 as specified cannot run on the current load client.
  `Code/tools/kaggle_t4_ws_load.py` has `--arrival-mean-s` and `--log-turns`
  but no closed-loop think-time model, no always-talking mode, and no
  per-frame arrival or lead-time log. The batch/admission metrics that do
  exist are aggregated in `TURN`/`TURNSTAT`. Required change is about 100
  lines in that one file; the server side already emits `chunk_done`
  timestamps, `fe_first_byte_ms`, and `worker_batch_wait_ms`. Source:
  `SUMMARY-FOR-CLAUDE.md`, `Code/tools/kaggle_t4_ws_load.py`.
- FACT-0379: P0-lite on one Modal T4, n=14, 1FE+2W, conditioned `v1`, 24 first
  frames, prebuffer 500 ms, 3 reps x 30 s, 0 errors. Buffer-fill playback model
  (playback starts after 500 ms of media; frame i due at start + 80*i;
  underrun only after start). TTFA p50/p95 and start-latency p50/p95 in ms:
  N=64 closed 357.8/1471.0 and 574.6/1679.5; N=64 always 382.1/1520.1 and
  583.0/1761.8; N=128 closed 650.4/1729.6 and 1028.0/2021.4; N=128 always
  903.2/1448.9 and 1157.0/1789.7; N=192 closed 742.3/2030.6 and 1047.0/2318.2;
  N=192 always 751.9/2022.7 and 1155.0/2297.3. Post-start underruns are zero at
  N<=128; at N=192, 126/87 streams and 335/366 frames are late. Tier A fails on
  TTFA, start latency, and underruns. Source:
  `.stageset/runs/20261203-p0lite-RUN.md`.
- FACT-0380: Sustained admission wait equals one in-flight first chunk, not a
  load effect. P0-lite admission p95 at N=64/128/192 is 1469/1770/2037 ms
  (closed) and 1509/1447/1995 ms (always). A 24-frame chunk at 61-85 ms per
  step is 1.46-2.04 s, which matches the tail. GPU util is 58.3% at N=64 and
  82.6% at N=192, worker busy 73-91%, duty 0.5-0.8: the GPU idles behind chunk
  boundaries. Chunk-granular admission costs up to 24 steps by construction.
  Source: `.stageset/runs/20261203-p0lite-RUN.md`.
- FACT-0381: `Code/tools/kaggle_t4_ws_load.py` now uses the buffer-fill
  playback model, reports TTFA, fill time, start latency, admission wait
  p50/p95, post-start underrun streams/frames, minimum lead, duty cycle, and
  achieved row-frames/s. Pacing is `closed` (playback end + 1.5-4 s think),
  `always` (playback end + 0.3 s), or legacy `poisson`. Start latency is TTFA
  plus fill time and is 220-260 ms above TTFA at N<=128 with P=500.
  `Code/batch/server.py` emits `STEPLOG` (rows, steps, step ms, flow ms, Mimi
  ms, emit ms, loop ms) when `ARSENAL_STEP_LOG=1`; the probe parses it per
  cell. Source: `Code/tools/kaggle_t4_ws_load.py`, `Code/batch/server.py`.
- FACT-0382: The first step-ms sweep is invalid. `ARSENAL_STEP_LOG=1` prints
  `step_ms` 68.95 and `wall_ms` 103.6 for B=64/128/256/384/512 (rows per worker
  32-258), bit-identical across cells, and `mimi_ms` 5048 > `wall_ms` 103.6 for
  the same call. Burst TTFA in this probe is 0.74-1.75 s, not the 0.29 s gate,
  so the probe path differs from the gate path. Cause: per-cell reads use byte
  offsets into a log inherited as an fd, and event pairs are aggregated across
  calls. Do not gate on these numbers. Fix: sequence-stamped STEPLOG lines,
  timestamp-window read, profiling off during burst gates. Source:
  `.stageset/runs/20261203-step-sweep-RUN.md`.
- FACT-0383: The 290 ms burst gate does not reproduce on the current tree.
  4FE+2W, B=512, 24 first frames, 0 errors: TTFA p50 1704.0 / p95 1713.6 ms.
  1FE+2W: p50 4349.1 / p95 6284.6 ms. The p50 is one full first chunk, not one
  step: 512 texts spread over the 150 ms formation window and the 300 ms
  first-chunk cap split the work into 2-4 chunks per worker, served in
  series. The 290 ms gate needs all 512 rows in one batch per worker; pin
  formation before quoting the gate. Source:
  `.stageset/runs/20261203-burst-gate-RUN.md`.
- FACT-0384: `BatchedStream` now has monotonic host-clock counters (rows,
  steps, step_ms_sum, batch_wall_ms_sum, batches) with no per-step sync and no
  CUDA events, exposed through `BatchWorker.step_stats`, IPC op `step_stats`,
  `RemoteWorkerPool.remote_step_stats`, and `GET /debug/step_stats`. A raw read
  after warmup gives per worker rows 3521, steps 42, step_ms_sum 23520 ms,
  batch_wall_ms_sum 26148 ms, batches 8. Batch wall 3268 ms per 24-frame batch
  matches the 3604 ms T4 baseline, so batch wall is usable. Per-cell deltas are
  zero because the read after a burst blocks behind queued jobs and returns an
  empty worker list, and `rows` counts internal batch size (~440 per batch for
  16 utterances), not requested rows. Source:
  `.stageset/runs/20261203-burst-gate-RUN.md`, `Code/batch/batched_stream.py`,
  `Code/batch/ipc.py`, `Code/batch/server.py`.
- FACT-0385: The load client now splits admission per chunk using
  `chunk_done.index`: `adm_first_p50/p95_ms`, `adm_cont_p50/p95_ms`,
  `late_frames_first`, `late_frames_cont`, `turns_with_cont_late`, and
  `cont_gap_events` (chunks with at least one late frame). Late frames are
  attributed to a chunk by the first `chunk_done` timestamp at or after the
  frame arrival. Verified on a synthetic stream (one 24-frame blob then 40
  single frames); not yet exercised on a T4 cell. In P0-lite the reported
  admission p50 683.9 ms exceeds TTFA p50 357.8 ms at N=64 closed because the
  admission median is over all chunks, including continuation chunks, while
  TTFA only covers chunk 0. Source: `Code/tools/kaggle_t4_ws_load.py`,
  `.stageset/runs/20261203-p0lite-RUN.md`.
- FACT-0386: The historical B=512 burst gate DOES reproduce on the current
  tree when run with the original probe. 4FE+2W, 2 warmups + 4 repeats,
  0 errors, n=3: median p95 285.7 / 287.5 / 295.2, worst 338.5, p50 272.6 /
  273.6 / 284.3. Current server defaults (quiet 50, cap 300, grace 20) give
  median 288.7, worst 288.9 at B=512. B=448 passes (249.1 / 254.9). B=576
  fails the median gate (319.4 / 328.4) and had one 2065 ms outlier, so max
  passing B stays 512. The earlier 1704 ms figure came from the sustained
  harness (playback-model TTFA, quiet 50/cap 300), not from this gate. Report
  `.stageset/runs/20261203-b0-baseline-RUN.md`.
- FACT-0387: Server defaults that decide burst formation are unchanged from
  the 289/291 build: `ARSENAL_BATCH_WINDOW_MS` 150, `ARSENAL_CALL_FIRST_QUIET_MS`
  50, `ARSENAL_CALL_FIRST_HARD_CAP_MS` 300, `ARSENAL_CALL_FIRST_GRACE_MS` 20,
  `ARSENAL_MAX_FRAMES` 192, `ARSENAL_CALL_FIRST_MAX_FRAMES` 24. New since that
  build, and ON by default: `pcm_group_bytes` 4-frame egress, `ARSENAL_WS_PREFETCH`
  1/depth 1, `countdown_async=True`, cuDNN bucket policy per batch. The chunker
  token cap is env-gated OFF. Only the first four decide formation, so the gate
  reproduces. Report `.stageset/runs/20261203-b0-baseline-RUN.md`.
- FACT-0388: Per-cell step-counter deltas were zero for two reasons. (1)
  `TTSEngine._mode_stream` builds streams with `copy.copy(source)`; the counters
  were plain ints, so each copy froze its own snapshot, and `BatchWorker` read
  only `engine.stream`, which never serves a call. (2) `/debug/step_stats`
  returned the raw IPC envelope `{"type":"control","ok":true,"stats":{...}}`
  for a single `RemoteWorker`, so the harness saw no `workers` list. Fix: one
  mutable `stat` dict shared by copies, worker aggregation over every distinct
  stat dict (stream/profile/ref/mode/fallback, deduped by id), endpoint
  normalization, and the harness queries all front-ends and dedupes by socket.
  Report `.stageset/runs/20261203-b1-counters-RUN.md`.
- FACT-0389: Row semantics: `req_rows` = texts submitted, `exp_rows` = chunk
  rows streamed. Expansion is 2.8x on average (16 requests -> 45.1 stream rows),
  because an utterance becomes a first chunk plus continuations. Report these
  separately; RTF must name which one it uses.
- FACT-0390: T4 step ms from monotonic host counters, 8-frame bench, 0 errors.
  One worker, 32/64/96/128/192/256 requested rows: 30.63 / 26.88 / 43.51 /
  49.61 / 67.74 / 84.64 ms (exp rows 22.2 / 44.8 / 67.8 / 90.2 / 135.0 / 180.8).
  Two workers on the same T4, total b 64/128/192/256/384/512: 48.56 / 48.48 /
  86.51 / 109.01 / 150.93 / 208.18 ms. RTF exceeds 1.0 at 192 rows/worker with
  2 workers and at 256 with 1. 8-frame requests inflate step ms versus a
  24-frame chunk. Report `.stageset/runs/20261203-b1-counters-RUN.md`.
- FACT-0391: Sync-free countdown (`ARSENAL_ND_LAG=1`, default 0) uses a ring
  of `decode_group` pinned buffers and non-blocking `query()` reads instead of
  one `nd_ev.synchronize()` per step. First version failed with "list index out
  of range" (64/128) because only `pending[-1]` got a mask; the ring fix gives
  every pending frame its own mask. After the fix B=128, 2 workers, 0 errors,
  128/128. Burst path unchanged (both flags off). Report
  `.stageset/runs/20261203-b1-counters-RUN.md`.
- FACT-0393: Sync count at B=128 with `set_sync_debug_mode("warn")` after the
  nd-lag fix: 12759 warnings over 184 steps = 69.3 per step (24-frame gate);
  4087 over 56 = 73.0 per step (8-frame bench). `complete_kv` is called 1536
  times (8.35/step, ~17 syncs/step), so ~52 syncs/step come from other model
  ops. Our own nd sync is 8 per cell (one final read per batch). The "<1 sync
  per step" target needs the model-side patch, not a scheduler change. Step ms
  unchanged (53.36 vs 53.46). Report `.stageset/runs/20261203-b1-counters-RUN.md`.
- FACT-0392: P2 continuous-batching blocker, restated for the current tree:
  `pocket_tts/modules/attention.py::complete_kv` requires one shared offset
  (`torch.all(offset == offset[0])`) and writes with a Python-int slice; cache
  state is `offset[B]`, `pad[B]`, `cache[2,B,T,H,D]` with one shared-offset
  mask; `pad` supports right-aligned prefixes only; Mimi has the same path plus
  its own host checks. No slot allocator, per-row mask, fixed T_cap window, or
  mixed prefill/decode path exists. The package lives outside the repo; the
  only in-repo lever is a runtime monkeypatch (the `graph_probe.py` pattern).
  See FACT-0310. Report `.stageset/runs/20261203-b1-counters-RUN.md`.
- FACT-0394: First-chunk admission on T4 (1FE+2W, P=500, closed, n=24) is
  bimodal: p50 198-504 ms, p95 1.47-3.17 s. N=128 cap 24: 503.6/1515.7; N=192
  cap 24: 485.1/1473.4; N=128 cap 96 (9-12 s turns): 198.9/2608.8. The p95 tail
  is a first chunk arriving while a chunk is in flight. Report
  `.stageset/runs/20261203-admission-split-RUN.md`.
- FACT-0395: Continuation admission is not observable in the current harness.
  Five cells, including 9-12 s multi-sentence text, produced no `chunk_timing`
  event with `index > 0` at the client, so `adm_cont`, `late_frames_cont`,
  `turns_with_cont_late` and `cont_gap_events` are zero by construction, not by
  measurement. Do not quote them as a result. Report
  `.stageset/runs/20261203-admission-split-RUN.md`.
- FACT-0396: `kaggle_t4_ws_load.py` late-frame attribution unpacked `chunk_done`
  entries as pairs after they became triples `(now, idx, event)`, raising
  `ValueError('too many values to unpack')` in any cell with late frames. This
  is the real cause of the 69 and 101 "errors" in recent N=192 cells; older
  P0-lite numbers predate the change. Fixed to `bound[0]`/`bound[1]`, and
  `adm_cont` now reads per-chunk `chunk_timing`. Report
  `.stageset/runs/20261203-admission-split-RUN.md`.
- FACT-0397: P2a exact-mode runtime exists at `Code/batch/p2_runtime.py`. It
  monkeypatches `complete_kv` to write each row at its own logical cursor into a
  fixed cache `[2,S,T_cap,H,D]`, live `pad=0`, idle `pad=T_cap`, per-row RoPE
  offset, and a dynamic window `end=max(offset)+t`. No serving file imports it.
  Report `.stageset/runs/20261203-p2-integration-RUN.md`.
- FACT-0398: P2 parity, CPU FP32: a single active row is **bit-exact** to solo
  at admission offsets 0/1/17/63 and 150 (`latent 0.0`, int16 PCM diff 0). At
  batch size >= 2 the diff is `latent ~1.7e-05`, int16 PCM **1 LSB**; two
  identical rows show the identical nonzero diff, so it is batch-GEMM native,
  not an index bug. Gate amended to (a) same-batch admitted-vs-idle 0, (b)
  solo-vs-admitted <= 1. CPU harness `.stageset/../Code/experiments/p2_slots_probe.py`.
- FACT-0399: P2 gate (a) passes on CPU: a row admitted at step 17 is int16
  identical (diff 0) to the same row when that neighbour slot stays idle at the
  same batch size S. Gate (b) is <=1 LSB, never >1. Cancel and shift run without
  NaN. Report `.stageset/runs/20261203-p2-integration-RUN.md`.
- FACT-0400: P2 persistent engine exists at `Code/batch/p2_stream.py`
  (`P2Stream`): fixed S slots, step-boundary `add()`, idle slots masked,
  serve-style prefix (voice state + text embeddings as `audio_conditioning`),
  per-slot Mimi. CPU smoke with 2 concurrent requests PASS (finite PCM, slots
  freed mid-run while a neighbour keeps decoding).
- FACT-0401: P2 FP16 must use `batch.fp16.enable_fp16_backbone(model,
  mimi_fp16=True)`, not a blanket `model.half()`. The blanket cast fails at
  `flow_lm.input_linear` (float vs half) during prefix ingest. The T4 bench uses
  the production helper with no dtype errors. Report
  `.stageset/runs/20261203-p2-integration-RUN.md`.
- FACT-0402: P2 T4 FP16 Poisson (rate 8/s, n=128, 48 frames, container
  `ap-90AergDfTmo4fLl4ElswIa`): cap 128 TTFA p50/p95 118.3/176.0 ms, max 277.6,
  step p50/p95 23.6/43.6 ms; cap 256 TTFA 128.1/195.1 ms, max 393.0, step
  28.7/47.6 ms. All 128 first-audio in every cell. Peak live only 16, so these
  are low-load latency numbers, not a concurrency ceiling.
- FACT-0403: P2 closed load (all S live at once, no refill), container
  `ap-9e3uWKvggsQroGnAY0GZUB`: flow step median is fast (13.95 ms at S=128,
  23.1 ms at S=256, under the 80 ms budget) but p95 spikes to 686 ms (S=128)
  and 1340 ms (S=256). The spikes are the **per-slot Mimi decode** in
  `P2Stream` (each slot decodes its own 4-frame group), not the flow step. Closed
  p95 is therefore not realtime until Mimi decode is batched across slots (P2b).
- FACT-0404: P2 is **not** wired into serving. `server.py`, `ipc.py`,
  `batched_stream.py`, and `worker_service.py` are unchanged; there is no
  `ARSENAL_P2` flag and nothing is default-ON. `P2Stream` is driven only by
  `Code/experiments/p2_stream_smoke.py` and `p2_stream_bench.py`. Exact-mode
  `shift` is a no-op (live pad is always 0); `T_cap=512` allows ~31 s per turn
  (prefix 116 + ~390 frames), longer turns need a lossy truncation policy. No
  10-minute soak and no 1W S=256 vs 2W S=128 A/B yet. Report
  `.stageset/runs/20261203-p2-integration-RUN.md`.
- FACT-0405 (logged 2026-12-03 14:37:56 UTC): **No production sustained-capacity
  or RTF gain yet.** Serving is unchanged and P2 is default-OFF/unwired. The only
  measured headroom is the flow step in the probe: median 14 ms at S=128 and
  23 ms at S=256 against the 80 ms frame budget (5.7x / 3.5x), but end-to-end
  closed p95 is 686 / 1340 ms because Mimi decode is per-slot. So current end-to-
  end RTF is worse, not better; the gain is potential until P2b lands. The
  Poisson TTFA p95 of 118/176/195 ms is at peak live 16 only, not comparable to
  the 1.5-3.8 s sustained baseline.
- FACT-0406 (2026-12-03 14:44 UTC): P2b batched Mimi decode landed. One
  `decode_from_latent` call per step over all S slots at T=1 latent per row, with
  per-row cursor/RoPE reused from `p2_runtime`, idle slots masked (`pad=T_cap`),
  decoder conv/upsample are per-row rolling buffers (no shared step). Idle
  decoder offsets reset with a vectorized `torch.where`, not a Python loop.
  CPU smoke: batched-vs-solo int16 max_abs = 1 LSB (within the amended gate).
- FACT-0407 (2026-12-03 14:44 UTC): P2b closed all-S step gate **PASSES** on T4
  FP16 (`ap-cPazCu2GkRt3rUSQM6nnwY`, production `enable_fp16_backbone`):
  S=128, 60 steps, 128 live: step p50/p95 30.2/32.9 ms, max 54.2, over-80ms 0,
  flow p50 11.3 ms, Mimi p50 7.2 ms, 2123 frames/s. S=256, 60 steps, 256 live:
  step p50/p95 57.9/62.3 ms, max 137.5, over-80ms 1.8%, flow p50 19.0 ms, Mimi
  p50 12.3 ms, 2157 frames/s. Both realtime p95 <= 80 ms; per-slot Mimi spikes
  are gone. Full step = flow + Mimi + emit; emit ~10-25 ms is the gap to p50.
  Step 2 of the P2b order is done. Steps 3-7 (FP16 parity number, worker/IPC
  flag, 10-min soak, T_cap policy, 1W/2W A/B, burst re-check) are not done.
- FACT-0408 (2026-12-03 14:45 UTC): Why the bench `frames/s` is ~2150 while
  `live/step_s` is ~4200. The column is `frames_out / wall`, and `wall` includes
  the one-time admission burst: all S prefixes are computed serially before the
  60 measured steps (S=256: ~256 prefix model steps, ~3.5-4 s of the 7.1 s wall).
  Steady throughput is `live_rows / step_period`: 256 / 0.058 ≈ 4400, 128 /
  0.030 ≈ 4270 frames/s. The ~2150 column is wall-amortized including prefill,
  not a steady rate. Report both next time.
- FACT-0409 (2026-12-03 14:45 UTC): The wired end-to-end order (items 1-8 of the
  P2b-accepted list: ARSENAL_P2 worker/IPC/server flag, FP16 parity number,
  admission-cost logging, T_cap sentence split, 10-min soak with churn, 1W/2W
  sustained sweep, burst B=512 ON/OFF) is **not started**. Nothing in
  `server.py`/`ipc.py`/`worker_service.py` is changed; no `ARSENAL_P2` flag
  exists. Only the probe engine `Code/batch/p2_stream.py` and the StageSet docs
  are updated.
- FACT-0410 (2026-12-03 14:51 UTC): Backup taken before the wired end-to-end
  work: `/kaggle/working/dec3-arsenal-backup.tar.gz` (1.1 GB, whole `arsenal`
  tree, `__pycache__`/`*.pyc` excluded). `SUMMARY-FOR-CLAUDE.md` §11 and
  FACT-0397..0409 re-read. New accepted order starts with admission cost as the
  blocker: serial prefix is ~14 ms/admission, which at 25-85 admissions/s can
  consume 35-100% of GPU time; plan is one batched cond/prefill per step
  boundary (cohort 1/2/4/8/16, cap if cond >20 ms, defer earliest-deadline
  first), then churn bench and same-batch parity. Wiring (`ARSENAL_P2`) is item 2,
  not item 1. None of this order is implemented yet.
- FACT-0411 (2026-12-03 15:2x UTC): GPU T4 fp16 prefix sweep (one batched cond/prefill per cohort). cohort 1/2/4/8/16 ms: 11.8/12.4/15.1/19.9/25.4; ms/admission 11.8/6.2/3.77/2.49/1.59. Cohort 16 exceeds the 20 ms cond cap -> runtime defers to <=8. Cap logic validated.
- FACT-0412 (2026-12-03 15:2x UTC): GPU T4 fp16 churn cap=256. turn=6s: steps 252, step p50/p95/max 61.7/62.8/64.1 ms, live 253, admissions 821, 40.9 adm/s, prefix 4.99 ms/row, steady 3178 frames/s. turn=10s: steps 255, p50/p95/max 68.0/70.0/72.5 ms, live 253, adm 476, 23.7 adm/s, prefix 5.20 ms/row, steady 3214 frames/s. All step p95 < 80 ms. turn=3s hung >5 min on GPU (unexplained; turn=6/10 more demanding and clean).
- FACT-0413 (2026-12-03 15:3x UTC): GPU T4 fp16 parity (p2_slots_probe --dtype half via enable_fp16_backbone). single row & admit-at-offset-150: bit-exact (latent 0.0, pcm 0). 2-row identical batch & mixed offsets 0/1/17/63: latent up to 5.6e-2, pcm max 1696 (batch-GEMM shape divergence; single-row exact). Parity PASS per probe threshold (<=1 LSB) only holds for single-row; multi-row shows fp16 batch-GEMM floor.
- FACT-0414 (2026-12-03 15:1x UTC): Idle-slot cursor walkoff caused CUDA device-side assert (_p2_complete_kv end past cache). Fixed in p2_stream.py step(): reset idle flow & mimi offset to 0 and pad to tcap each step; added p2_runtime.py bounds guard raising clear RuntimeError instead of silent assert. CPU churn cap16 clean; GPU churn turn6/10 clean.
- FACT-0415 (2026-12-03 15:3x UTC): server.py P2 wiring (ARSENAL_P2 flag, _ensure_p2/_p2_step_loop/_synthesize_p2, BatchWorker.step_stats p2 block) is in place but default OFF and not yet runtime-tested on GPU. Probe engine p2_stream.py/p2_runtime.py validated on GPU via churn+parity.
- FACT-0416 (2026-12-03 15:4x UTC): p2_slots_probe.py dtype fix. Blanket `.half()` on the model breaks fp16 because pocket_tts `flow_lm.dtype` stays float32 (used to build empty tensors) and `flow_lm.forward` casts `sequence` mid-pass. Fix: use `batch.fp16.enable_fp16_backbone(model, mimi_fp16=True)` (production path, head/sampler stay fp32), cast `voice` to half, cast `voice_state` float caches to `model.flow_lm` param dtype, and sync `model.flow_lm.dtype` to the actual param dtype. Without these, GPU parity crashes `float vs Half`.
- FACT-0417 (2026-12-03 15:4x UTC): GPU turn=3 churn hung >5 min (no container stdout due to block-buffered `subprocess.run` prints-on-exit; GPU at ~79-82% the whole time). Killed via `modal app stop` + `modal container stop` + local `kill`; all apps/containers now stopped, GPU not burning. Monitoring technique: run with `setsid nohup ... >log 2>&1 </dev/null &` (new session so tool timeout won't kill it), poll `/tmp/*.log` and `modal container exec <cid> nvidia-smi` every ~20 s.
- FACT-0418 (2026-12-03 15:4x UTC): Current GPU state clean — `modal container list` and `modal app list` show no running arsenal-p2 apps/containers; local modal client exited. No credits wasted.
=== P2 SESSION DOCUMENTATION (2026-12-03, complete picture for fresh agent) ===

## What runs where (exact code locations)
- Code/batch/p2_stream.py : P2Stream engine. Key changes in this session:
    * _admit_cohort() - one batched cond/prefill per step boundary via _prefix_batch(), cap cond <=20 ms, defer earliest-deadline-first, cohort_max 16.
    * _prefix_batch() - rows [voice; text_i; right zeros], uniform offset 0, pad 0, causal-safe trailing zeros; caller copies [0:len_i].
    * step() - calls _admit_cohort() first; resets idle flow & mimi offset to 0 / pad to tcap each step (fixes cursor walkoff CUDA assert); increments self.steps.
    * add_pending() - queues for next step boundary; returns None when live+pending>=cap.
    * p2_stats() - live/pending/admissions/admission ms/prefix ms per row/last cohort n/ms/steps.
    * copy_prefix_row(slot_state, slot, batch_state, row, start, length) is in p2_runtime.py.
- Code/batch/p2_runtime.py : added copy_prefix_row(); _p2_complete_kv() bounds guard raising RuntimeError if cursor past cache length instead of silent CUDA assert.
- Code/experiments/p2_stream_bench.py : --prefix-sweep, --churn, GPU sampler via pynvml, steady_frames_per_s = live*steps/wall.
- Code/experiments/p2_slots_probe.py : dtype fix - use batch.fp16.enable_fp16_backbone(model, mimi_fp16=True) instead of blanket .half(); cast voice to half; cast voice_state float caches to model.flow_lm param dtype; sync model.flow_lm.dtype.
- Code/deploy/modal_p2.py : stage1() runs prefix + churn 3/6/10 + parity; parity() runs p2_slots_probe single/mixed/offset; churn() runs per-turn; bench() closed-loop.
- Code/batch/server.py : TTSEngine P2 path (ARSENAL_P2=1 default OFF), _ensure_p2/_p2_step_loop/_synthesize_p2, BatchWorker.step_stats p2 block. Wired but NOT runtime-tested on GPU.

## PREFIX table (GPU T4 fp16, one batched cond/prefill per cohort)
cohort 1 : 11.8 ms, 11.8 ms/admission
cohort 2 : 12.4 ms, 6.2 ms/admission
cohort 4 : 15.1 ms, 3.77 ms/admission
cohort 8 : 19.9 ms, 2.49 ms/admission
cohort 16: 25.4 ms, 1.59 ms/admission -> exceeds 20 ms cap, runtime defers to <=8.

## CHURN results (GPU T4 fp16, cap=256)
turn=6s : steps 252, p50 61.7 / p95 62.8 / max 64.1 ms, live 253, adm 821, 40.9 adm/s, prefix 4.99 ms/row, steady 3178 frames/s
turn=10s: steps 255, p50 68.0 / p95 70.0 / max 72.5 ms, live 253, adm 476, 23.7 adm/s, prefix 5.20 ms/row, steady 3214 frames/s
All step p95 < 80 ms. turn=3s HUNG >5 min once (unexplained; turn=6/10 clean).

## FP16 parity results (GPU T4 fp16, p2_slots_probe --dtype half via enable_fp16_backbone)
single row admit=0 : latent 0.000e+00, pcm 0, PASS (strict)
single row admit=150 : latent 0.000e+00, pcm 0, PASS
2-row identical batch : latent 5.615e-02, pcm_max_abs 1696 -> FAIL (<=1 LSB)
mixed offsets 0/1/17/63 : latent up to 1.953e-03, pcm_max_abs 108 -> FAIL
=> Single-row bit-exact; multi-row shows fp16 batch-GEMM floor. Not yet compared against production FP16 batched path (no reference).

## GPU run safety procedure (to avoid wasting credits / hanging tool)
1. Run detached: setsid nohup python -m modal run Code/deploy/modal_p2.py::<fn> <args> >/tmp/<name>.log 2>&1 </dev/null &
2. Poll: tail -N /tmp/<name>.log AND modal container exec <cid> nvidia-smi (every ~20 s) to confirm GPU actually working.
3. When done: modal app stop -y <app-id> ; modal container stop -y <cid> ; kill local pid.
4. Never leave a modal client running in the tool shell (tool timeout kills it; app stops/container dies but GPU may linger).
5. Verify clean: modal container list + modal app list show zero arsenal-p2 entries.

## Current GPU state (2026-12-03 ~15:4x UTC)
CLEAN - no apps, no containers, local client exited. No credits wasted.

## Blockers before T_cap / soak / Modal sustained
B1 FP16 parity multi-row: pcm 1696 / latent 5.6e-2 on batch. Plan: compare against CURRENT production FP16 batched path (batched-vs-solo, same texts, same B); add LSD+SNR metrics + saved wav pairs; find divergence start frame / growth; gate P2 SNR/LSD no worse than production; same-batch admitted-vs-idle must be diff 0.
B2 turn=3s churn hang: reproduce with watchdog; dump step thread stack, pending queue length, live slots, last cohort n/ms, deferred count, locks; rule out cohort-defer loop / starved wait() / free-slot leak; re-run 3s churn 3x clean.

## Remaining GPU order (after B1/B2 cleared)
T_cap sentence split (no silent truncation, count hits) -> 10-min soak with churn at 3/6/10s mix -> Modal sustained 1W S=256 N=128/192/224/256 at P=300/500 closed+always -> 2W S=128 -> burst B=512 flag ON/OFF -> report steady frames/s = live_rows/step_period -> update SUMMARY -> stop apps.
- FACT-0419 (2026-12-03 16:3x UTC): B1 FP16 parity vs the CURRENT production batched path (Modal T4, 5 texts, 16 frames, one batch, `p2_slots_probe --prodref`). PROD batched-vs-solo mean SNR 22.64 dB / LSD 1.89 dB; P2 admitted-vs-solo mean SNR 29.30 dB / LSD 1.81 dB. P2 is better on 4/5 rows, worse on row 0 (18.03 vs 26.18 dB, divergence at frame 0, last frame 1.95e-3 so it does not grow). Same-batch admitted-vs-idle PCM diff 0 on all 5 rows (n=30720). Gate "P2 no worse than production": PASS on the mean, FAIL on row 0 only. The earlier "pcm 1696 / latent 5.6e-2" figure was mostly a probe artifact.
- FACT-0420 (2026-12-03 16:3x UTC): Three probe defects inflated every earlier FP16 parity number. (a) Production fades the first frame head (`fade = linspace(0,1,sr//200)` applied at step 0); a decode that does not fade differs by up to 314 LSB at sample 0. (b) In FP16 the Mimi state must be cast to the decoder parameter dtype, as `BatchedStream` does; without the cast the same latents re-decode to 3409 LSB different PCM. (c) Production decodes one frame per Mimi call (decode_group=1) with one persistent state; whole-sequence decode is not comparable. After all three fixes the decode self-check (same latents -> PCM) is 1 LSB.
- FACT-0421 (2026-12-03 16:3x UTC): FP16 multi-row divergence is a property of the production batched path, not of P2. Production batched-vs-solo shows latent up to 1.28e-1 and PCM up to 3409 LSB on the same tree; P2 shows latent <=9.25e-2 and PCM <=2263 on the same texts. Any gate must be relative to this floor, not to 1 LSB.
- FACT-0422 (2026-12-03 16:4x UTC): Root cause of the turn=3 churn hang, from a live py-spy dump: `P2Stream.step` held `with p2.installed():` across BOTH the flow-LM step and the Mimi decode, so the Mimi decoder ran the flow-LM exact-KV patch (`_p2_complete_kv`, per-row cursor, `int(idx.max())` device sync per layer, serial per-subframe scatter). Stack: `_p2_complete_kv` <- `_p2_append_and_get` <- `StreamingMultiheadAttention.forward` <- `MimiModel.decode_from_latent` <- `decode_half` <- `P2Stream.step`. The watchdog thread was healthy and GPU was 80% busy with no completed step.
- FACT-0423 (2026-12-03 16:4x UTC): The vendor Mimi path cannot serve a staggered batch: `attention.complete_kv` rejects non-uniform offsets, and continuous batching needs per-row cursors. Scoping the patch to flow only therefore fails on the first staggered admission (`ValueError: Linear cache offset must be identical across batch`). Scoping must be by cursor/way, not by module.
- FACT-0424 (2026-12-03 16:5x UTC): Removing the per-layer `.item()` sync, vectorizing and clamping the scatter, and using a full-cache window (`end = cache.shape[2]`, no sync) makes CPU churn clean and keeps CPU parity at <=1 LSB (mixed offsets), but a GPU turn=3 churn at cap=8 AND at cap=256 still produced no CHURN line within 4+ minutes. The sync is not the only cause. One earlier GPU run under the clamped scatter failed with `CUDA error: device-side assert triggered` at p2_stream.step:452. B2 is OPEN. No 3 s number may be quoted.
- FACT-0425 (2026-12-03 16:5x UTC): GPU state clean at the end of this session: `modal container list` empty, no non-stopped arsenal app, no local modal client. PREFIX table unchanged (FACT-0411): cohort 1/2/4/8/16 = 11.8/12.4/15.1/19.9/25.4 ms, 11.8/6.2/3.77/2.49/1.59 ms per admission; cohort 16 is deferred by the 20 ms cap.
- FACT-0426 (2026-12-03 16:5x UTC): New tooling exists and is CPU-verified: `p2_slots_probe.py --prodref` (production-reference FP16 parity with wav pairs), `--stream-parity` (P2Stream audio vs solo, staggered admission), `p2_stream_bench.py --watchdog SEC` (stack dump + exit 7 on a stalled step, plus SLOWSTEP logging), `modal_p2.py::prodref`/`::b1b2`, and `churn` streams child output live.
- FACT-0427 (2026-12-03 17:2x UTC): Option 2 built: `Code/batch/mimi_patch.py`, a dedicated per-row KV cursor for the Mimi decoder. Own globals, own install/uninstall, no shared state with `p2_runtime`, never installed at the same time as the flow patch (flow context closes before decode). Per-row cursor, fixed full-cache window, per-row key-validity mask via `torch.where(pos < cursor + t, pos, -1)`, one vectorized index_put for the 8 sub-frames. No `.item()`, no `.max()`, no per-layer device sync, no serial sub-frame loop. Write casts k/v to the cache dtype.
- FACT-0428 (2026-12-03 17:2x UTC): NaN cache poison. `init_states` fills the KV cache with NaN; masked NaN still enters the softmax reduction, so any row with unwritten slots returned NaN audio. Fix: zero the decoder cache at allocation and zero a slot's cache slice on admission. Do not rely on the mask to neutralise NaN.
- FACT-0429 (2026-12-03 17:2x UTC): The Mimi decoder keeps per-row CONVOLUTION state as well as attention KV. Resetting only `cache`/`offset` made a late-admitted row inherit the previous utterance (max diff 1.16). Fix: full per-slot reset of every per-row tensor from a fresh 1-row template (`mimi_tmpl`). After the fix, two rows with one admitted mid-run differ from solo by 2.3e-06 (float32 noise floor).
- FACT-0430 (2026-12-03 17:2x UTC): `P2Stream` emitted no first-frame fade, while production fades the head of the first frame of every utterance (`linspace(0,1,sr//200)`). Effect: ~300 LSB error at sample 0 and an audible click at the start of every call. Added the same fade, per-row, on each row's first frame; the product must be cast to the audio dtype or FP16 throws an index-put dtype error.
- FACT-0431 (2026-12-03 17:2x UTC): Silent infinite loop in `P2Stream.step`: when no slot was live it returned 0.0 WITHOUT incrementing `self.steps`, so any caller looping on `steps` spun forever with no output and no error. This was the unexplained "no output" in the staggered-parity CPU run. Fix: increment `steps` on the idle path too. Any loop over `steps` must also carry an iteration guard.
- FACT-0432 (2026-12-03 17:3x UTC): CPU float32 P2Stream-vs-solo audio parity with staggered admission at steps 0/1/17/63 and 0/150: PCM max 1 LSB (one row exact 0), SNR 53.05-78.68 dB, LSD 0.02-0.95 dB. Admission order does not change the other rows. This is the FP32 CPU form of the B2 parity gate.
- FACT-0433 (2026-12-03 17:4x UTC): T4 FP16 staggered parity (`--stream-parity --dtype half --frames 8 --admit-steps 0,1,17,63,150`, 5 texts, cap 64): rc=0, all five rows produced. PCM max 273/374/820/1356/1404, SNR 20.53/39.21/25.72/18.78/31.71 dB, mean 27.19 dB. This is the same class as the production FP16 batch-GEMM floor (FACT-0421, mean 22.64 dB, PCM up to 3409), so P2 is not worse than production. Absolute 1 LSB is an FP32 CPU property only.
- FACT-0434 (2026-12-03 17:4x UTC): T4 FP16 churn cap=32, turn=3 s, sustain 4 s: CLEAN. 152 steps, step p50 17.28 ms, p95 17.77 ms, max 19.1 ms, live 31, admissions 117, 29.05 adm/s, prefix 10.91 ms/row, steady 1169.9 frames/s, distinct Mimi ages 32 (new `--churn` PROGRESS line and `distinct_ages`/`distinct_ages_max` in `p2_stats`).
- FACT-0435 (2026-12-03 17:5x UTC): T4 FP16 churn cap=256, turn=3 s does NOT finish: step is ~1 s instead of ~60-80 ms (8x rows, ~60x step cost), so one 3 s cell exceeds 4 minutes. Cause found: `P2Stream.step` read `is_eos[slot].item()` once per slot, i.e. 256 device syncs per step. Replaced with one `is_eos.reshape(-1).tolist()` per step. The fix is in the tree and is NOT yet measured on GPU. cap=256 churn numbers remain unverified.
- FACT-0436 (2026-12-03 17:5x UTC): GPU cost control for this session. One container per test, streamed child output, `--watchdog 20` in-process, PROGRESS every 40 steps, poll every 20-40 s, kill on no output. Kill procedure must clear orphan EPHEMERAL apps too: after a client kill an ephemeral app kept one container alive (observed). End state: `modal container list` empty, no non-stopped arsenal app, no local modal client.
- FACT-0437 (2026-12-03 19:5x UTC): Step 1 root cause found and fixed. The
  `--churn` fill loop in `p2_stream_bench.py` did not re-add rows that finished
  during fill, so a short turn (3 s) expired rows faster than slots filled and
  `live_count` never reached `cap`: a silent infinite fill loop. This is the
  real cause of the old "cap=256 turn=3 does not finish" result (FACT-0435 was
  a partial cause only). Fix: refill finished rows during fill, add a
  time-boxed fill (`--fill-s`, default 30 s), print `FILL`/`FILL_CEILING`, and
  carry an iteration guard. Step time itself is clean after the tolist fix.
- FACT-0438 (2026-12-03 19:5x UTC): T4 FP16 churn cap=256, turn=3, 3 clean
  runs, sleep 10 s after fill. step ms p50/p95/max 60.95/61.80/62.30,
  63.87/65.21/69.10, 67.76/70.24/76.40. live settles at 37 (fill peak 48,
  sustain peak 37), not 256. admissions/s 13.16 / 12.63 / 11.86. distinct Mimi
  ages 38 (= frames per turn). steady frames/s 486.9 / 467.4 / 438.9. 0 errors,
  no NaN, no watchdog.
- FACT-0439 (2026-12-03 19:5x UTC): Admission is the concurrency limiter at
  short turns, by estimate self-reinforcement. `prefix_ms_per_row` reads
  13.4-14.3 ms and the measured cohort is n=1 every step, so live = admit/step
  x frames = ~1 x 38 = 37. The per-row estimate is computed from the cohort it
  just admitted; when the first deferral makes n=1, `_est_prefix_ms(2)` uses
  the whole single-row prefix and stays over the 20 ms cap, so n stays 1.
  Raising live past ~37 at turn=3 needs a fixed first-order prefix cost, a
  minimum cohort, or a higher `ARSENAL_P2_COHORT_CAP_MS`; do not quote 256 live
  at turn=3 with the 20 ms cap.
- FACT-0440 (2026-12-03 19:5x UTC): Local voice reference restored. The
  `english_indian_accent_fullref.wav` used by earlier P2 runs was untracked and
  missing. Restored the tracked `Code/probes/ref/voice.wav` (githash tracked,
  6.48 s) to the repo root under that name. Test shapes (step ms, T_cap) match
  earlier results; absolute admission ms can differ from FACT-0412 because the
  reference length can differ.
- FACT-0441 (2026-12-03 20:0x UTC): The 20 ms cohort cap starves admission at
  short turns. When the first cohort costs ~60 ms for 6-8 rows, the per-row
  estimate exceeds the cap and the cohort collapses to n=1, so live settles at
  `1 x frames` (37 at turn=3, 74 at turn=6, 124 at turn=10). This is not a
  scheduler hang; it is admission-bound concurrency. Raising
  `ARSENAL_P2_COHORT_CAP_MS` to 80 (cohort_max 16) reaches live 222 at turn=3
  and 251-256 at turn=6/10.
- FACT-0442 (2026-12-03 20:0x UTC): Admission must be inside the step wall.
  `P2Stream.step` used to start its timer after `_admit_cohort`, so reported
  step ms hid 15-28 ms of cohort prefix. Now `step()` times from before
  admission, exposes `last_admit_ms`, and `p2_stats` reports it. Earlier
  admission-excluded step ms are low by the cohort cost.
- FACT-0443 (2026-12-03 20:0x UTC): T4 FP16 churn with admission included,
  cohort cap 80 / max 16, one clean run each. turn=3: step p50/p95/max
  85.87/88.01/92.9 ms, live 222 (peak 233), adm 69.55/s, steady 2573 frames/s.
  turn=6: 85.74/88.52/92.8 ms, live 251 (peak 256), adm 39.35/s, 3218 f/s.
  turn=10: 75.29/90.76/94.2 ms, live 248 (peak 256), adm 24.70/s, 3112 f/s.
  distinct ages = frames. Step p95 is 88-91 ms, above the 80 ms frame budget,
  because cohort admission adds 15-28 ms. RTF ~1.1 at these loads.
- FACT-0444 (2026-12-03 20:0x UTC): T4 FP16 closed all-S, 60 steps after 5
  warmup, admission included: S=128 step p50/p95/max 32.67/33.52/54.1 ms,
  flow 11.39, Mimi 5.89, over-80ms 0.0%, steady 1775 frames/s. S=256
  61.25/62.14/106.5 ms, flow 11.56, Mimi 5.80, over-80ms 1.82%, steady 2010
  frames/s. Both realtime p95 <= 80 ms; the churn gap is admission, not model.
- FACT-0445 (2026-12-03 20:1x UTC): P2 serving wiring bug fixed in
  `Code/batch/server.py` `_synthesize_p2` make_chunk: it called
  `on_chunk(frame, elapsed)` but the batch worker `relay` signature is
  `relay(row, frame, elapsed)`, so every P2 stream died with
  `P2_STEP_ERROR TypeError("... relay() missing 1 required positional
  argument: 'elapsed'")`. Now calls `on_chunk(row, frame, elapsed)`.
- FACT-0446 (2026-12-03 20:2x UTC): Step4 wire smoke PASS. `ws_split_probe`
  with split_frontends=2, gpu_workers=1, batches=1, p2=1 (env injects
  ARSENAL_P2=1, CAP=256, COHORT_CAP_MS=80, COHORT_MAX=16), formation prod,
  max_frames=24: SMOKE rc=0, b=1 p50/p95 send_to_first_byte 576.63/578.34 ms,
  errors=0, rows=6, batch_wait_p95 500.17 ms, batch_wall_p95 1570.67 ms,
  vram 13239 MB, ok=true. The relay TypeError before the fix proves the
  server reached the P2 path; audio now returns. TTFA is still dominated by a
  ~500 ms first-chunk collect wait, so step5 stamps are needed to split it.

- FACT-NOTE (2026-12-03, session): corrects FACT-0446 SMOKE attribution: ws_split_probe
  p2=1 SMOKE `out={"b":1,"p95":2029.35,"errors":0}` (send_to_first_byte for a single
  24-frame first blob ≈1.92 s audio). The `b=1 p50/p95 576.63/578.34 ms` figure is the
  BSTART b=1 row, not SMOKE. Both runs ok=true, errors=0 after the relay fix.
- FACT-0447 (2026-12-03, session): steps 5/6 stamp implementation added:
  server `Code/batch/server.py`: `_mark_blob` sets `job.t["first_blob_ready"]`
  when samples >= first_frames*ARSENAL_FRAME_SAMPLES (default 1920); called from
  `_send_pcm`/`_drain_frames`. Server now sends an INLINE `chunk_timing`
  (t_admit_ns/t_first_frame_ns/t_first_blob_ready_ns/t_first_byte_sent_ns,
  admit_to_*_ms, batch_wait_ms + index) immediately after `chunk_done` in the chunk
  loop (job-future-callback-only delivery proved lossy). Client
  `Code/tools/kaggle_t4_ws_load.py` `read_utterance`: appends ALL chunk_timing
  (removed batch_wait_ms filter), computes adm_all/adm_cont from t_first_frame -
  t_admit, sets `t_first_byte_at_client_ns` (idx==0) and `admit_to_client_byte_ms`.
  Summary adds t_admit_to_first_frame_*/_p95, t_admit_to_blob_ready_*/_p95,
  t_admit_to_client_byte_*/_p95, stamp_samples, adm_cont_stream_*.
  `Code/deploy/modal_t4_sustained.py`: `p2` param injects ARSENAL_P2=1/CAP=256/
  COHORT_CAP_MS=80/COHORT_MAX=16; SUSTAINED whitelist extended with new keys.
- FACT-0448 (2026-12-03, session): step56/step56b GPU runs WITH stamps wired.
  P2 path: 0 errors, 0 underruns, duty 0.38, frames/s 76.8 (n=16 cell),
  ttfa_steady_p50 ~969 ms, batch_wait/admission_p50 ~877 ms, adm_first_p50 ~479 ms.
  BUT new stamp keys surfaced null and `stamp_samples`=0 -> client/server stamp
  plumbing NOT confirmed in-flight yet; adm_cont still null (likely turns emit no
  continuation chunks, or event delivery gap).
- FACT-0449 (2026-12-04 02:3x UTC): The split `remote_frontend` text branch
  did not chunk text. It sent one job for the whole text with `max_frames=24`,
  so long text was cut to 24 frames and no continuation job existed. This is
  the real cause of `adm_cont = null` in all earlier split runs, not event
  loss. That branch also sent no `chunk_timing`, so `stamp_samples` was 0.
- FACT-0450 (2026-12-04 02:3x UTC): IPC `result.timing` (first_emit_ns,
  submit_ns, batch_start_ns, batch_wait_ms) was not merged into `job.t` in the
  front-end. Stamps over IPC were empty even when the worker had them. Fix:
  merge the dict result from `await asyncio.wrap_future(job.future)` into
  `job.t` before the chunk loop reads it.
- FACT-0451 (2026-12-04 02:3x UTC): A chunked remote branch now serves the
  split frontend. Sentence mode makes a first chunk at `first_frames` (24) with
  `first_chunk_words`, and continuation chunks with `split_call_text`.
  `ARSENAL_REMOTE_PREFETCH` (default 0) sets per-turn submission overlap.
  `ARSENAL_P2_TURN=1` sends one job per turn instead. Stamp fields populate:
  `stamp_samples` 74-96 at N=16, `adm_cont_stream_n=48`.
- FACT-0452 (2026-12-04 02:3x UTC): T4 FP16 P2 chunked sustained, N=16, P=500,
  25 s, 1FE+1W, voice v1. No prefetch: ttfa p50/p95 680.6/1341.1 ms,
  ttfa_first_p50 538.6, ttfa_steady_p50 819.9, adm_cont p50/p95 403.5/2694.0 ms,
  950 late frames over 33 turns. Prefetch 1: ttfa 674.5/1471.9, adm_cont
  2678.4/4145.7 ms, 805 late frames. One job per turn (`P2_TURN=1`): ttfa
  1475.0/3897.7, ttfa_steady 2834.8, no continuations, 17 late frames. First
  audio is good in all cells; continuation admission p95 and slot occupancy set
  the tail.

- 0453 (2026-12-04) Step-1 control + decomposition, one T4 container, N=1,2,16,
  P=500, 18 s, 1FE+1W, voice v1, max_frames 24, old path (`p2=0`) then P2
  (`p2=1`). Old TTFA p50 335/334/348, p95 335/335/816. P2 TTFA p50
  415/415/465, p95 416/2575/1150. P2: boundary 0.6-0.9 ms, prefix 13-18 ms,
  first-step 61-74 ms, model (batch_start->first_emit) 75-112 ms; late frames
  0/0/836. Both paths show ~300 ms pre-batch wall wait (old: formation 300 ms;
  P2: submit-side 300 ms, formation -0.4 ms; stamps cross by <1 ms). P2 first
  blob ~1540-1570 ms after first frame. Glue after batch start is already
  <100 ms at N=16; the 300 ms pre-batch wait and steady tail admission are the
  remaining step-1 gaps. `d_*` p50/p95 now print in SUSTAINED.
- 0454 (2026-12-04) Step-1 control table read: a ~300 ms pre-batch wait exists
  in old and P2. P2 formation is -0.4 ms, so submit and batch-start stamps
  cross; treat pre-batch as one cost. P2 step0 is 61 ms at N=1 and 74 ms at
  N=16, so the P2 step is fixed at S=256 regardless of live rows. P2 N=16 is
  worse than old: late 836 vs 265, TTFA p95 1150 vs 816. Do not run the
  continuous-admission or 2-worker tests yet. Report
  `.stageset/runs/20261204-025800-RUN.md`.
- 0455 (2026-12-04) Next order recorded: (1) find the 300 ms with stamps
  `t_ws_recv`/`t_chunker_in`/`t_chunker_out`/`t_submit`, remove waits, keep
  `ARSENAL_FIRST_CHUNK_WORDS`, target N=1 P2 <=150 ms; (2) bucketed active
  steps {16,32,64,128,256}, min-heap slots, compact at half, CUDA graph flag,
  PCM diff 0, re-run N=16 late <= old; (3) prewarm bucket x cohort x prefix,
  two reps, log steps >150 ms, explain N=2 p95 2575 and N=16 pre-batch p95
  1504; (4) cohort-only first step for new rows; (5) voice cache + standby
  continuation; (6) minimum gap-free prebuffer, P=100/160/300; (7) calls and
  streams with 45% duty, ncalls 100/200/300 and N=100/200/256. Gates: N=1-16
  TTFA p95 <=150 server/<=250 client, 0 late; 200 calls duty 45% TTFA p95
  <=250, 0 underruns. Then T_cap, soak, burst, R0. Session
  `.stageset/sessions/coding-20261204-decomp-plan.md`.
- 0456 (2026-12-04) New priority 1: host overhead inside the step. R0 runs one
  T4 container per S on the wired `TTSEngine`/`BatchedStream` path, closed
  all-S, one text chunk, 32 frames, FP16. S=128: wall/step 36.0 ms, flow host
  11.7, EOS 0.15, flush 0.04, Mimi GPU 13.6, flow GPU 11.7, per-row D2H 11.8,
  CPU int16 convert 2.3. S=256: 60.9, 13.3, 0.15, 0.05, 26.4, 13.3, 25.7, 4.2.
  Report `.stageset/runs/20261204-032000-RUN.md`.
- 0457 (2026-12-04) R0 gap cause: `emit_frame` and per-row `on_chunk` run in
  the async pre-flush block before the step timer, so `step_host` misses them.
  D2H + convert is 14.1 ms at S=128 and 29.9 ms at S=256, the main host cost.
  GPU busy 39.0/48.7% and 1048/1186 kernels/step, so not launch-bound. Fix
  order: (a) GPU int16 + one pinned buffer + one D2H/step; (b) vector EOS/live
  mask; (c) numpy-view emit + one sender thread; (d) remove syncs; (e) graph
  only if launch-bound. Gates: PCM bit-identical, admitted-vs-idle diff 0,
  else <=8 ms at S=256 (step <=26), p95 <=30. Session
  `.stageset/sessions/coding-20261204-r0-host.md`.
- 0458 (2026-12-04) R0 accepted: per-row D2H plus CPU int16 is the step cost
  (D2H 11.8/25.7 ms, convert 2.3/4.2 ms at S=128/256, about one sync per row).
  Correction: R0 ran on `BatchedStream`, not the shipped `P2Stream`. Repeat the
  breakdown on `P2Stream` and its emit path. `P2Stream.step()` returns full wall
  from before `_admit_cohort`; it calls `r.on_chunk()` per live row inside the
  step; EOS is one `.tolist()`; fade is vectorized. At S=256 last flow is 11.6
  ms and Mimi 5.8 ms. Session
  `.stageset/sessions/coding-20261204-r0-p2-corrections.md`.
- 0459 (2026-12-04) Step timer rule: wall time between step starts, including
  the pre-flush block (`emit_frame`/`on_chunk`). `BatchedStream` starts its
  timer after the async pre-flush, so R0 `step_host` undercounted; re-check
  earlier P2 step numbers. Fix order: (a) one GPU int16+fade kernel, double
  pinned buffer, one non_blocking D2H per step plus event, flush one step
  later; (b) one handoff per step to a sender thread, numpy views per row,
  compare 1 thread vs inline on 4 vCPU, report host CPU %; (c) sync count <=3
  per step outside model internals (was 157/285); (d) PCM bit-identical,
  admitted-vs-idle diff 0, S=256 p50 <=30/p95 <=35 ms, S=128 <=18 ms, report
  flow/Mimi/D2H/convert/emit/sender/admission, GPU %, kernels/step, host CPU %,
  VRAM.
- 0460 (2026-12-04) Stop rule for the step work: only change an item if it
  costs >=3 ms per step at S=256 or it cuts step p95. When the step gates are
  met (S=256 wall p50 <=30 ms, p95 <=35 ms; S=128 <=18 ms), stop
  micro-optimizing and move to the 300 ms pre-submit wait, bucketed active
  steps, and admission. Session
  `.stageset/sessions/coding-20261204-r0-p2-corrections.md`.
- 0461 (2026-12-04) P2Stream R0 baseline, closed all-S, cap=S, one cohort,
  FP16. Steady step p50/p95: S=128 39.15/40.71 ms, S=256 56.61/63.52 ms.
  S=256 host: flow 10.82, Mimi 5.29, prep 26.13, EOS 0.04, emit 14.05; D2H
  8.59, convert 4.01. S=128: 13.42/6.63/9.77/0.05/9.01; D2H 5.35, convert
  2.60. GPU busy 28.5/38.2%; kernels/step 1405/1862; sync warnings 168/328
  per step; VRAM 7614/7915 MB. Report
  `.stageset/runs/20261204-033200-RUN.md`.
- 0462 (2026-12-04) P2 timer answer: `P2Stream.step()` starts before
  `_admit_cohort` and returns after the emit loop, so its wall includes emit
  and admission. The P2 timer is correct. Earlier P2 step values that used
  flow+Mimi only were undercounts. Use steady step p50/p95, not wall/step,
  because wall/step includes step 0 admission. `prep` (fade + age + per-module
  offset/pad `torch.where` loop) is 26.13 ms at S=256, the largest host item
  after flow. Session
  `.stageset/sessions/coding-20261204-p2-r0-baseline.md`.
- 0463 (2026-12-04) P2 fix order by size. Applied but not yet measured:
  `p2_stream.py` skips the per-module offset/pad resets when all slots are
  live, and only resets idle slots every `ARSENAL_P2_IDLE_RESET_EVERY` steps
  (default 16). `_free()` still resets to offset=0/pad=tcap; admitted slots get
  `copy_prefix`. Verify PCM bit-identical and admitted-vs-idle diff 0. Target
  prep <=3 ms. Session `.stageset/sessions/coding-20261204-p2-prep-fix.md`.
- 0464 (2026-12-04) Next steps after accepted P2 baseline: (1) prep fix above;
  (2) emit fix: one GPU int16+fade kernel, double-buffered pinned buffer, one
  non_blocking D2H per step + one event, flush previous buffer one step later,
  then one handoff per step to a sender thread (numpy views, per-connection
  queues; 1 thread vs inline, report host CPU), target emit <=4 ms; (3) syncs
  <=3/step; (4) re-profile, CUDA graphs per bucket behind a flag if GPU busy
  <60% and kernels/step >1000. Gates: S=256 p50 <=30/p95 <=35, S=128 <=18.
  Stop rule and post-gate order unchanged. Session
  `.stageset/sessions/coding-20261204-p2-prep-fix.md`.
- 0465 (2026-12-04) P2 prep stacked-op rewrite applied (`p2_stream.py`:
  stacked offset/pad buffers, two `torch.where` per step, no per-module loop)
  plus the earlier skip-when-all-live. Measured `r0p2` S=128/256 cap=S FP16:
  prep 0.04-0.06 ms, but EOS sync now 10.7 ms (S=128) and 25.5 ms (S=256)
  because the `.tolist()` exposes the Mimi wait previously hidden under prep
  host time. Step p50 39.15→32.94 (S=128) and 56.61→58.35 (S=256); p95
  34.5/59.6. GPU busy 34/38%, kernels/step 1386/1845, sync warnings
  167/327. Net: S=128 improved; S=256 is GPU-bound; next lever is async EOS
  readback or Mimi/flow GPU time. Run logs /tmp/r0p2_s{128,256}_after.log;
  `.stageset/sessions/coding-20261204-p2-prep-fix.md`.

- FACT-0466 (2026-12-04 19:43 UTC): CPU G0 check of the applied prep stacked-op
  change. Admitted-vs-idle PCM diff is 0 on rows 0 and 1 (`--gate-a`). Solo-vs-
  admitted is 1 LSB on rows admitted after step 0; row 0 at the first step is
  2-3 LSB and does not grow. Setting `ARSENAL_P2_IDLE_RESET_EVERY=1` gives the
  same result, so idle reset cadence is not the cause. The `p2_stream_smoke.py`
  `batched-vs-solo` 313-329 LSB figure is a probe artifact: it decodes the whole
  recorded sequence, not one frame per Mimi call (FACT-0420). Source:
  `.stageset/runs/20261204-194334-RUN.md`.
- FACT-0467 (2026-12-04 19:4x UTC): G1 code added. `BatchWorker._collect_first_nowait`
  drains the `CALL_FIRST` queue with no quiet window, hard cap, or batch window
  wait. It is opt-in behind `ARSENAL_WS_FAST_FIRST` (default 0 in
  `modal_common.py`), so the B=512 burst gate is unchanged. A CPU unit check
  passes: a 2-row job is taken at once and an oversized row is requeued. The
  harness exposes `fast_first` on `sustained()` and `decomp()`. Source:
  `Code/batch/server.py`, `Code/deploy/modal_common.py`,
  `Code/deploy/modal_t4_sustained.py`.
- FACT-0468 (2026-12-04 19:48 UTC): Modal T4 env audit confirmed the effective
  serving values: BATCH_WINDOW_MS=150, CALL_FIRST_QUIET_MS=50,
  CALL_FIRST_HARD_CAP_MS=300, CALL_FIRST_GRACE_MS=20, WS_FAST_FIRST=1,
  MAX_TOKENS=120, CALL_STREAM_MODE=sentence. Source:
  `.stageset/runs/20261204-194850-RUN.md`.
- FACT-0469 (2026-12-04 19:48 UTC): With `ARSENAL_WS_FAST_FIRST=1`, first-chunk
  admission is 0.14-0.15 ms at N=1/2 on one T4, and client TTFA p50/p95 is
  35.27/35.27 ms at N=1 and 34.47/258.22 ms at N=2 (one first-call outlier).
  `d_formation_p50` stays about 150 ms on the continuation path. The load client
  already reports `min_lead_ms` (14-15 ms). Source:
  `.stageset/runs/20261204-194850-RUN.md`.
- FACT-0470 (2026-12-04 19:54 UTC): G1 repeat with 3 reps on one T4. Old path
  N=1 is stable: TTFA p50/p95 34.2-36.5 ms and first-chunk admission 0.13-0.15
  ms in all 3 reps. Old path N=2 regresses in 2 of 3 reps with first-chunk
  admission 272.4 and 228.9 ms. P2 N=1 TTFA is 113.6-115.8 ms, under 250 ms,
  but 22-24 underrun frames and `min_lead_ms` about -235 ms in every rep.
  P2 N=2 TTFA p95 is 927-929 ms and `min_lead_ms` about -1000 ms. Source:
  `.stageset/runs/20261204-195433-RUN.md`.
- FACT-0471 (2026-12-04 19:5x UTC): G2 step change in `Code/batch/p2_stream.py`.
  EOS `.tolist()` now runs right after the flow step, not after Mimi, so the
  read waits for flow only. One batch `.cpu()` moves the whole audio tensor to
  host per step; callbacks receive CPU views, so the server relay `.cpu()` is a
  no-op. R0 gained a `d2h` key. CPU parity on `--stream-parity` and `--gate-a`
  is unchanged from FACT-0466 (row-0 first step 2-3 LSB; admitted-vs-idle 0).
  Not measured on GPU yet. Source: `Code/batch/p2_stream.py`,
  `Code/deploy/modal_t4_sustained.py`.
- FACT-0472 (2026-12-04 19:58 UTC): G2 step change measured on one T4, S=256,
  FP16, 2 reps, 32 frames. Step p50/p95 48.34/49.16 and 48.22/49.44 ms, down
  from 58.35 ms (FACT-0465). EOS read 0.04 ms (was 25.5), emit 4.2 ms (was
  14.05), D2H 26.8 ms (now the largest host term), flow GPU 11.3 ms, Mimi GPU
  31.9 ms. GPU floor about 43 ms. Source:
  `.stageset/runs/20261204-195809-RUN.md`.
- FACT-0473 (2026-12-04 20:0x UTC): G1b voice-prefix cache added behind
  `ARSENAL_P2_VOICE_CACHE` (default 0). The cached voice-only flow state is
  expanded to a cohort and text-only conditioning is appended at offset `vlen`.
  CPU `--stream-parity` with the flag on is identical to the flag-off baseline
  (row-0 first step 3 LSB, other rows 1 LSB). Not measured on GPU yet. The
  harness exposes `voice_cache` on `sustained()` and `decomp()`. Source:
  `Code/batch/p2_stream.py`, `Code/deploy/modal_t4_sustained.py`.
- FACT-0474 (2026-12-04 20:11 UTC): A voice-cache bug caused P2 timeouts.
  `_cached_voice_batch_state` expanded the cached KV cache across all
  dimensions; the cached sequence length is `vlen` but a cohort state is
  `vlen+nmax`. Fix: copy into `dst[:, :, :vlen]` and expand only over batch.
  CPU churn with `ARSENAL_P2_VOICE_CACHE=1` now completes and CPU stream parity
  is unchanged. Source: `.stageset/runs/20261204-201114-RUN.md`.
- FACT-0475 (2026-12-04 20:11 UTC): `ARSENAL_REMOTE_PREFETCH=1` is not a G9
  solution. With voice cache fixed, one T4, N=1, 8 s: old path TTFA 34.6 ms,
  0 underruns, min_lead 9.2 ms; P2 TTFA 129.2 ms, 20 underrun frames,
  min_lead -214.4 ms. The lead loss is in the P2 chunk handoff, not the client.
  Source: `.stageset/runs/20261204-201114-RUN.md`.
- FACT-0476 (2026-12-04 20:26 UTC): `ARSENAL_P2_SENDER_THREAD=1` moves per-row
  `on_chunk` work to one daemon thread. One T4, N=1, 8 s: old path TTFA 36.1 ms,
  0 underruns, lead 13.5 ms; P2 TTFA 76.4 ms, 9 underruns, lead -173.5 ms.
  Baseline P2 (FACT-0470) was 113.6-115.8 ms, 22-24 underruns, lead about
  -235 ms. Improvement, not gapless. Source:
  `.stageset/runs/20261204-202611-RUN.md`.
- FACT-0477 (2026-12-04 20:33 UTC): Combo probe (fast_first + voice_cache +
  remote_prefetch + sender_thread) at N=1 did NOT fix P2 continuity:
  TTFA 117.6 ms, 25 underruns, min_lead -233.8 ms, gen_p50 73.9 ms. Old path
  clean (35.9 ms TTFA, 0 underruns, lead +14.0). Prefetch/sender/voice-cache are
  exhausted; the remaining cause is sequential chunk handoff (next P2 job only
  after current job completes). Source: `.stageset/runs/20261204-203306-RUN.md`.
- FACT-0478 (2026-12-04 21:15 UTC): Old path at 100% duty fails the ask at every N on one T4. N=200: TTFA p50/p95 556.3/1096.6 ms, 16387 underrun frames, all 200 streams underrun, min_lead -1709.7 ms, queue p50 1074.9 ms, GPU 48.4%. The limit is host queueing and batch formation, not T4 compute. Source: `.stageset/runs/20261204-210357-RUN.md`.
- FACT-0479 (2026-12-04 21:25 UTC): P2 handoff fix: asynchronous per-row job completion (`ARSENAL_P2_ASYNC_JOBS`), zero batch window for call classes, next-chunk gate opens at last frame, IPC and WS frame group 1. With these, N=1 P=80 has TTFA 77.7 ms, 0 underruns, min_lead +15.4 ms; N=16 P=120 has TTFA p50/p95 126.6/175.6 ms, 0 underruns, min_lead +18.8 ms. Admission and IPC waits drop to about 0.2 and 1.3 ms. Source: `.stageset/runs/20261204-212518-RUN.md`.
- FACT-0480 (2026-12-04 21:25 UTC): P2 at N=64/128/200 still fails continuity at 100% duty. At P=120, underrun frames are 6444/18883/28916, min_lead -301/-1085/-2041 ms, step p50 76.1/77.9/79.3 ms and step p95 110.1/110.1/114.9 ms against an 80 ms frame budget. GPU util 80.6/74.8/63.6%. A larger prebuffer does not fix it. Source: `.stageset/runs/20261204-212518-RUN.md`.
- FACT-0481 (2026-12-04 21:44 UTC): Serving step breakdown on one T4, P2, 100% duty. At N=64 step p50 70.4 ms: admit 0.007, flow 11.8, Mimi host 6.0, prep 45.1, live-mask build 45.0, D2H 0.6, emit 3.3. The 45 ms is the per-step `torch.tensor(self.live, device='cuda')`. Source: `.stageset/runs/20261204-214159-RUN.md`.
- FACT-0482 (2026-12-04 21:47 UTC): The live mask was replaced with a persistent device tensor. `live_tensor` drops to 0.006 ms and the same ~42 ms moves into the fade write, which waits for Mimi GPU work. Mimi host is 6 ms; the GPU wait is about 42 ms. Flow is 11.6 ms. Admission is 0.007 ms at N=64 and 13.6-14.9 ms at N=128/160. This justifies the two-stream overlap. Source: `.stageset/runs/20261204-214159-RUN.md`.
- FACT-0483 (2026-12-04 21:47 UTC): P2 still fails at N=128/160 after the mask fix, 100% duty, prebuffer 80. Step p50/p95 82.4/109.2 and 87.0/115.4 ms; underrun frames 21388 and 25256; min_lead -1185.8 and -1667.9 ms; TTFA p50/p95 188.9/809.6 and 203.1/958.6 ms. GPU util 72.7% and 68.2%. Source: `.stageset/runs/20261204-214159-RUN.md`.
- FACT-0484 (2026-12-04 22:0x UTC): Two-stream overlap (`ARSENAL_P2_PIPELINE`) is not a gate win on one T4. At N=16 P=120, TTFA 224.1/244.1 ms, 3 underruns, step p50/p95 65.7/80.7 ms, D2H 46.2 ms. At N=64, TTFA p95 539.8 ms and 3091 underruns. The Mimi wait moves into D2H and TTFA grows by one frame. Source: `.stageset/runs/20261204-stepcut-attempts-RUN.md`.
- FACT-0485 (2026-12-04 22:0x UTC): Mimi live-row compaction (`ARSENAL_P2_MIMI_COMPACT`) OOMs at N=64 on one T4. At N=16 step p50 drops to 24.3 ms but TTFA p95 is 510.9 ms with 47 underruns. N=64/128 give 64/128 timeouts with `CUDA out of memory` in `P2_STEP_ERROR`, even with a preallocated compact state. Source: `.stageset/runs/20261204-stepcut-attempts-RUN.md`.
- FACT-0486 (2026-12-04 22:1x UTC): Zero-copy Mimi prefix (`ARSENAL_P2_MIMI_PREFIX`) fails the gate. At N=64/128/200 P=120, TTFA p95 1022/1457/2721 ms, underruns 2890/15589/19591, step p95 177/167/196 ms. Live slots are not a contiguous prefix for most steps. Source: `.stageset/runs/20261204-stepcut-attempts-RUN.md`.
- FACT-0487 (2026-12-04 22:1x UTC): Best P2 form remains the handoff fix with IPC and WS frame group 1 and prebuffer 120 ms: PASS at N=1 (TTFA 77.7 ms, 0 underruns) and N=16 (TTFA p95 175.6 ms, 0 underruns), FAIL at N=64 and above on step p95. Source: `.stageset/runs/20261204-212518-RUN.md`.
- FACT-0488 (2026-12-05 12:2x UTC): dec5-sprint1 P0 Mimi decode profile on one Modal T4, production FP16 path, fixed live counts. At cap 200: decode 42.4 ms p50 GPU / 42.3 ms host. Cost split: decoder_transformer 25.2 ms p50 (SDPA two calls = 17.1 ms), decoder_conv 15.9 ms, upsample 1.2 ms, kv_append 0.3 ms. Mimi state length is 3136 subframes; config context is 250. Output shape [cap, 1, 1920]. No production code changed. Source: `.stageset/runs/20261205-120720-RUN.md`.
- FACT-0489 (2026-12-05 12:3x UTC): dec5-sprint1 P1-A0 bounded K/V window in Mimi attention, flag `ARSENAL_MIMI_ATTN_WINDOW`, context 250. At cap 200: decode 25.85 ms p50 vs base 39.29 ms p50 (-34%); p95 26.13 ms vs 41.28 ms (-37%). Parity vs baseline: max_abs 0.0011902, mean_abs 4.42e-05, corr 0.999998842, SNR 56.354 dB. Production FP16 floor is mean SNR 22.64 dB (FACT-0421), so parity is above floor. CPU check proves key/value sets identical to full path for cursors 0/40/200/600/1000/3100/3104/3120/3128. Source: `.stageset/runs/20261205-121557-RUN.md`.
- FACT-0490 (2026-12-05 13:0x UTC): dec5 Option B host path on one Modal T4, P2 with Mimi window + fast-first + sender thread + batch int16 emit + fade mask, 100% duty, prebuffer 80, 0 errors. CPU parity: torch int16 conversion bit-identical to numpy float path; fade mask bit-identical to legacy indexed fade. At N=200: step p50 87.76 ms (was 96.8), p95 127.32 ms; fade 0.116 ms (was 26.2), prep 0.179 ms (was 26.3), emit 20.06 ms (was 33.7), d2h 26.64 ms (GPU wait bucket), admit 19.67 ms; TTFA p50 147.0 ms / p95 968.5 ms; underruns 40560 frames; duty 0.83; row_frames_per_s 2074. Gate still FAIL vs 80 ms budget, 250 ms TTFA p95, 2500 frames/s. At N=128: step p50 78.53 ms, p95 109.14 ms, frames/s 1606.7. Source: `.stageset/runs/20261205-125730-RUN.md`.
- FACT-0491 (2026-12-05 13:1x UTC): dec5 pipe2 (side-stream pipelined admit + non-blocking pinned emit + delivery thread) on one Modal T4, P2 with window + fast-first + sender thread + batch emit + fade mask + pipe2, 100% duty, prebuffer 80, 0 errors. At N=200: step p50 73.87 ms (was 87.76), p95 108.92 ms (was 127.32); d2h 0.118 ms and emit 0.877 ms on step thread (was 26.6 / 20.1); admit bucket 54.38 ms (CPU tokenize + install still on step thread); TTFA p50 296.7 ms (was 147.0, REGRESS), p95 832.7 ms (was 968.5); underruns 38873 frames; duty 0.838; frames/s 2095.8. At N=128: step p50 66.84 ms, p95 89.43 ms; TTFA p50 249.8 ms / p95 577.9 ms; underruns 20685. Gate still FAIL. `ARSENAL_P2_PIPE2` stays default off in code and `common_env`. Source: `.stageset/runs/20261205-130512-RUN.md`.
- FACT-0492 (2026-12-05 13:5x UTC): dec5 true admit worker (K=8) + pipelined emit on one Modal T4, P2 with window + fast-first + sender + batch emit + fade mask + pipe2 + admit-worker, 100% duty cold burst, prebuffer 80, 0 errors both cells, GPU clean after. Fixes required: idle sleep in step loop when live==0 (GIL spin starved worker; steps 203886 -> 67 at warmup) and per-row fallback when batched prefix throws (cohorts were lost). At N=200: step p50 71.73 ms / p95 95.70 ms; admit 4.25 ms (was 54.4 side-stream, 19.7 inline); emit ~1 ms; GPU busy flow+Mimi p50 71.49 ms / p95 93.82 ms (GPU-bound now); TTFA p50 376.2 ms / p95 1319.0 ms (burst); underruns 38848; duty 0.939; frames/s 2347.8 (need 2500). At N=128: step p50 66.56 / p95 86.25 ms; GPU total p50 67.95 ms; TTFA p50 269.3 / p95 904.0 ms; underruns 16109; duty 1.044; frames/s 1670.9. Gate still FAIL (TTFA, step p95, underruns, duty). `ARSENAL_P2_ADMIT_WORKER` and `ARSENAL_P2_PIPE2` stay default off. Source: `.stageset/runs/20261205-134224-RUN.md`.
- FACT-0493 (2026-12-05 13:5x UTC): dec5 gate G-A ramp on one Modal T4, N=200 at 15 streams/s then hold (duration 40 s), P2 with window + fast-first + sender + batch emit + fade mask + pipe2 + admit-worker (K=4) + Mimi channels_last/cudnn benchmark, prebuffer 80, 0 errors, GPU clean after. Results: step p50 72.33 ms / p95 82.60 ms; GPU split flow 36.10 ms p50, Mimi 34.02 ms p50, total 69.80 / p95 81.43 ms; admit host 4.66 ms; GPU prefill null (v1 profile voice is None, installs use per-row prefix on step thread); TTFA first p50 252.7 ms, steady fill p50 1556.5 ms, overall p50 1523.5 / p95 1735.0 ms; underruns 38001 (steady 33548); duty 0.621 and 1553.7 frames/s including ramp-up window; min_lead -1941.5 ms. Mimi channels_last gives no measurable gain (34.02 vs 33.7-33.9 ms). LM window cut is not applicable: flow context is None and the P2 slice is END-bounded. Gate G-A still FAIL (underruns, duty, steady fill). Source: `.stageset/runs/20261205-135208-RUN.md`.
- FACT-0494 (2026-12-05 14:0x UTC): dec5 G-A rerun with hold-window metrics on one Modal T4, N=200 ramp 15/s, duration 40 s, window+fast-first+sender+batch emit+fade mask+pipe2+admit-worker, no channels_last, 0 errors, GPU clean after. Window verified on (`ENV_AUDIT ARSENAL_MIMI_ATTN_WINDOW=1`, `p2_mimi_window=true`). Hold-window: underruns 36232 frames, duty 0.776, frames/s 1939.1. Causes: idle-gap 3815 frames (10%), late-step 34354 (90%). TTFA first p50 254.6 ms / p95 1515.2 ms. Step p50 73.59 / p95 83.24 ms. GPU total p50 70.74 / p95 82.12 ms. SM clock avg 1440.7 MHz, power avg 62.5 W (includes ramp). Kernel profile at partial batch: FMHA attention, unfused elementwise, KV scatter/gather, fp16 GEMM, cuDNN layout conversions, fp32 sgemm, ELU dominate. `torch.compile` on the stateful Mimi decoder fails with `KeyError('decoder.model.0')`. Gate G-A still FAIL. Source: `.stageset/runs/20261205-135934-RUN.md`.
- FACT-0495 (2026-12-05 14:1x UTC): dec5 hold sweep (K=4) on one Modal T4, ramp 20/s, duration 30 s per cell, 0 errors, GPU clean after. Live rows never reach N: live p50 105/109/112/114 and p95 118/135/134/136 at N=128/160/180/200. GPU slope 0.2525-0.2754 ms/row; GPU@200 estimate 91.9-96.2 ms. Hold underruns 18030/32845/32184/32002 (late-step frames dominate). Admit depth max 28/42/55/73. Hold SM clock 1386-1408 MHz, power 61.6-65.5 W, throttle-reason flags active in 98-100% of hold samples. Source: `.stageset/runs/20261205-140519-RUN.md`.
- FACT-0496 (2026-12-05 14:1x UTC): dec5 K=16 probe on one Modal T4, ramp 20/s, duration 30 s, N=160/200, 0 errors, GPU clean after. Admit K default changed 4 -> 16. TTFA first p95 at N=200 improves 1331 -> 315.5 ms; admit depth max 73 -> 20. Live p50/p95 at N=200: 137/185. GPU bin 180-201 live rows: p50 86.36 ms (153 steps). Slope fits give GPU@200 of 95.0 ms (N=200 cell) and 101.8 ms (N=160 cell). Hold underruns 38259 (N=160) and 47519 (N=200), late-step dominant. One batched-prefix broadcast traceback is caught by the per-row fallback with no job loss. Conclusion: N=200 at 100% duty needs 8-15 ms of GPU cuts; slope alone puts true-live GPU above the 80 ms budget. Source: `.stageset/runs/20261205-140910-RUN.md`.
- FACT-0497 (2026-12-05 14:2x UTC): Fixed-live probe on one Modal T4 per cap (worker admit, pipe2 emit, Mimi window; fill to exactly 200 live rows, then 15 measured steps). True GPU at 200 live: cap 256 wall 44.68 ms/step, flow 10.27 + Mimi 34.13 = 44.45 ms p50 (p95 45.29); cap 208 wall 37.44, flow 9.05 + Mimi 27.92 = 36.98 p50; cap 200 wall 36.67, flow 9.00 + Mimi 27.25 = 36.27 p50 (p95 38.17). Cap 256->200 saves 18% of GPU time, mostly Mimi. This refutes the sweep slope extrapolation (92-102 ms at 200): sustained event windows include host lock waits and install churn, so they overstate compute. Pure compute at 200 live fits the 80 ms budget with 2x headroom. Source: `.stageset/runs/20261205-141839-RUN.md`.
- FACT-0498 (2026-12-05 14:2x UTC): Gate G-A at cap=200 (K=16 defaults) on one Modal T4, ramp 15/s, duration 40 s, window+fast-first+sender+batch emit+fade mask+pipe2+admit-worker, 0 errors, GPU clean after. Step p50 104.87 ms / p95 175.25 ms (worse than cap=256 K=16: 78.2/94.5). GPU total p50 65.56 / p95 126.22 ms. Live p50 141 / p95 187. Hold underruns 46220 (idle 1435, late 48825). Hold duty 0.708, frames/s 1769.3. TTFA first p50 282.2 / p95 474.4 ms. Cap alone does not fix the gate: per-row prefix installs for the v1 profile (`voice` is None) spike inside steps once live rows rise. Pure compute fits (FACT-0497); install churn is the remaining wall. Source: `.stageset/runs/20261205-142241-RUN.md`.
- FACT-0500 (2026-12-05 15:2x UTC): dec5 standby gate G-A on one Modal T4, N=200 ramp 15/s duration 40 s, cap=200 K=16, window+fast-first+sender+batch emit+fade mask+pipe2+admit-worker+compile blocks+GC off+standby, 0 errors, GPU clean after. Standby continuation (slot append-prefix, stream_key plumbing through Job/IPC/WS) works in the full server after two fixes: step-loop wait condition must include worker-queued rows, and `_synthesize_p2` must receive stream keys explicitly (an undefined `owners` name otherwise aborts every job). Results: step p50 61.77 / p95 75.95 ms (pass), GPU total p50 54.69 / p95 69.83 ms (pass), TTFA first p50 181.4 ms (pass) / p95 258.0 ms (8 ms over), hold duty 1.092 and frames/s 2731.0 (pass, duty counting artifact above 1), hold underruns 7603 frames (idle 6944 = 91%, late 694). Live p50 147 / p95 173. Gate still FAIL on underruns and TTFA p95 only. Mimi resnet-block compile alone: 25.34 -> 23.26 ms decode, SNR 59.9 dB; flow FF compile is slower (0.178 -> 0.331 ms) and rejected. `torch.compile` on the whole stateful decoder fails with `KeyError('decoder.model.0')`. Source: `.stageset/runs/20261205-150406-RUN.md`.
- FACT-0501 (2026-12-05 15:2x UTC): Client pre-send (`--prefetch-send-s 0.35`) on top of the FACT-0500 config regresses the gate: step p50 90.25 / p95 157.13 ms, GPU p95 101.52 ms, TTFA first p95 537.7 ms, hold underruns 50232 (late-step 53186 frames at 96%), duty 0.773. Pre-sent texts deepen prefix queues and spike steps. Pre-send stays default off. Switchable 8 kHz emit decimation (`ARSENAL_EMIT_DIV=3`, boxcar average in both emit paths) is implemented default off (bandwidth only, no GPU gain). Modal defaults flipped on for the proven stack: `ARSENAL_P2_PIPE2`, `ARSENAL_P2_ADMIT_WORKER`, `ARSENAL_P2_STANDBY`, `ARSENAL_MIMI_COMPILE_BLOCKS`, `ARSENAL_P2_GC_OFF` all `1` in `common_env`. Source: `.stageset/runs/20261205-152035-RUN.md`.
- FACT-0502 (2026-12-05 15:4x UTC): Listening-gate WAVs regenerated with natural EOS boundaries (chunk 1 = one short sentence, cap 64 frames; chunk 2 = following sentences). Owner reported the first set had an abrupt mid-sentence stop in both versions; local analysis confirmed no dropout/click (boundary jump at/below global p99.9) and a forced 16-frame mid-sentence cut in the diagnostic design. Regenerated pairs (5 Hindi + 2 English, `outputs/standby_vs_fresh/`): identical durations/RMS/max-jump per pair, longest silences 24-239 ms (natural pauses), boundary SNR 63-999 dB, global corr 1.0. Standby joins are smooth. No GPU container remains.
- FACT-0504 (2026-12-05 16:1x UTC): Owner listening found the first regenerated WAV set still cuts mid-word (hi2: "Ramayan ek prach…" then jump to the next sentence) in both standby and fresh modes. Waveform analysis: hi2 energy runs loud right into the boundary (RMS 2299 in the last 50 ms) with no decay, while hi1 ends with silence. CPU FP32 solo and batched generation of the same sentence both complete cleanly (31 frames, quiet tail), so the defect is FP16 batched EOS timing, not batching geometry or standby. Grace=2 frames is insufficient; grace=12 completes the word with decay (hi2 RMS across join: 1730 -> 131 -> 40). Regenerated pairs (`outputs/standby_vs_fresh/`, grace=12): boundary SNR 63-999 dB, corr 1.0, standby/fresh durations identical. EOS grace default is now 12 in code and `ARSENAL_P2_EOS_GRACE=12` in `common_env`. No GPU container remains.
- FACT-0503 (2026-12-05 16:0x UTC): Listening defect was mid-word EOS truncation in FP16 batched generation, present in both standby and fresh modes. CPU FP32 solo and batched generation of the same sentence complete cleanly (31 frames, quiet tail), so the defect is FP16 EOS timing, not batching geometry. Fix: EOS grace frames in P2 emit loops (`ARSENAL_P2_EOS_GRACE`, default 6; `_chunk_done` helper, CPU-tested). With grace=6, regenerated WAVs (`outputs/standby_vs_fresh/`) show energy decaying to near-silence before each join (e.g. hi2 RMS 1730 -> 161 -> 48 across the boundary) instead of a loud mid-word cut. Standby vs fresh remain matching (corr 1.0, boundary SNR 63-999 dB). Grace default is now 6 in code and `ARSENAL_P2_EOS_GRACE=6` in `common_env`. No GPU container remains.
- FACT-0499 (2026-12-05 14:3x UTC): dec5 batched profile prefix + RoPE trig cache gate G-A on one Modal T4, N=200 ramp 15/s duration 40 s, cap=200 K=16, window+fast-first+sender+batch emit+fade mask+pipe2+admit-worker, 0 errors, GPU clean after. Batched profile prefix engages with no fallback and no worker error (warmup 9/9). RoPE table cache is bit-identical on CPU tests. Results: TTFA first p50 205.3 ms (pass) / p95 310.0 ms (fail); hold duty 0.998 (pass), hold frames/s 2493.9 (need 2500); step p50 72.78 / p95 92.42 ms (p95 fail); GPU total p50 66.76 / p95 89.59 ms (flow 38.52 includes lock-wait inflation); hold underruns 59431 (idle 5256, late 54334); live p50 141 / p95 186; admit depth max 16. Gate still FAIL on step p95, TTFA p95, and underruns. Owner decisions: single T4 only; 8 kHz acceptable as switchable emit decimation `ARSENAL_EMIT_DIV=3` (bandwidth only, no GPU gain). Source: `.stageset/runs/20261205-142751-RUN.md`.
- FACT-0505 (2026-12-05 16:2x UTC): Owner listening on the grace=12 GPU WAV set still reported a mid-word cut in hi2_fresh ("Ramayan ek prach…" then jump to the next sentence). Waveform re-analysis: grace=12 decays before the boundary, but the GPU diagnostic used temp=0, which production never uses (config default_temperature=0.3). CPU regeneration at production temp 0.3 (FP32, grace=12, fresh and standby pairs for hi1/hi2/en1 in `outputs/standby_vs_fresh_cpu/`) joins cleanly: pre-boundary 50 ms RMS is 5-12 (silence) in all six files, chunk 2 speech starts immediately after. GPU temp=0.3 remains untested by owner instruction (CPU only). No GPU container remains.
- FACT-0506 (2026-12-05 16:3x UTC): Owner listening PASS on CPU temp=0.3 pairs (`outputs/standby_vs_fresh_cpu/`, hi1/hi2/en1 fresh and standby): both versions good, joins clean. EOS grace=12 default is wired for GPU serving in code (`ARSENAL_P2_EOS_GRACE` default 12 in `p2_stream.py`) and Modal env (`ARSENAL_P2_EOS_GRACE=12` in `common_env`). No GPU container remains.
- FACT-0507 (2026-12-05 16:3x UTC): Voice-cache gate G-A on one Modal T4 (standby best config + `ARSENAL_P2_VOICE_CACHE=1`), 0 errors, GPU clean after. TTFA first p50 185.8 / p95 272.6 ms and d_prefix p50 98.4 ms are unchanged vs no-cache (181.4/258.0 ms, 94.9 ms): prefix cost is GPU contention/queueing, not voice recompute. Voice cache stays off. Step p50 62.88 / p95 82.20 ms; hold gap (b)+(c) 9353 frames of which (a) start is only 50. Ship defaults flipped in `common_env`: `ARSENAL_P2_CAP=200`, `ARSENAL_WS_FAST_FIRST=1`, `ARSENAL_P2_SENDER_THREAD=1`, frame groups 1, cohort cap 80/max 16. Source: `.stageset/runs/20261205-163121-RUN.md`.
- FACT-0508 (2026-12-05 17:0x UTC): Full-text-upfront gate on one Modal T4 (one long 35-40 s text per stream, ramp 15/s to 200, duration 40 s, cap=200 K=16, standby best config, 0 errors, GPU clean after). Step p50 47.70 / p95 65.44 ms; GPU total p50 46.86 / p95 64.15 ms (flow 22.28, Mimi 25.12); TTFA first p50 191.6 / p95 249.5 ms; hold underruns 17 frames total: (a) call start 15, (b) in-call boundary 2, (c) late-step 0. Gap (b)+(c)=2 vs 16654 under per-utterance pacing. Verdict: N=200 fits in full-text-upfront mode with standby chaining; TTFA p95 is at the line (single run). Warmup with long texts errors (20 s client timeout) but the cell is unaffected. Hold duty/frames-per-second are counting artifacts with long utterances and were not used. Source: `.stageset/runs/20261205-165312-RUN.md`.
- FACT-0509 (2026-12-05 17:1x UTC): Full-text capacity sweep on one Modal T4 (one long 25-30 s text per stream, ramp 25/s, duration 45 s, standby best config, GPU clean after). N=256 cap=256: step p50 64.02 / p95 82.22 ms, GPU total p50 62.05 / p95 81.74 ms (flow 30.40, Mimi 31.91), live p50 153 / p95 248, TTFA first p50 232.8 / p95 294.9 ms, hold underruns 67267 ((a) 15239, (b) 35192, (c) 16836), errors 0. N=320 cap=320: all 320 utterances timeout (0 completed); generation cannot finish long texts inside the client timeout. Conclusion: capacity above 200 does not fit on one T4; step p95 crosses 80 ms between 200 and 256 live rows. The earlier N=200 full-text pass had live p50 of only 79 (generation finished ahead, streams idled) and does not prove sustained 200-live operation; the standby gate numbers (FACT-0500) remain the sustained-200 evidence. Source: `.stageset/runs/20261205-170611-RUN.md`.
- FACT-0510 (2026-12-05 17:2x UTC): Capacity verdict (owner question: is TTFA 250 ms -> 200 streams and 300 ms -> 256 streams?). TTFA-first p95 measured: 258.0 ms at N=200 (standby gate, FACT-0500), 249.5 ms at N=200 full-text single run (FACT-0508), 294.9 ms at N=256 (FACT-0509). So the TTFA mapping is approximately right: a 250 ms TTFA budget caps near 200 streams; a 300 ms budget admits 256 on TTFA alone. BUT at 256 the binding constraint is sustained step/GPU p95 (82.2 / 81.7 ms vs 80 ms frame budget, FACT-0509), so underruns persist regardless of TTFA budget. Bottleneck layers: (1) sustained event windows include host lock waits (flow GPU event 36-38 ms sustained vs ~10 ms isolated at same live count); (2) prefix GPU contention on the worker stream inflates first-frame latency (d_prefix ~95-98 ms); (3) thermal/power throttle at sustained load (hold clock 1323-1408 MHz vs ~1590 MHz boost, power 62-66 W of 70 W cap, throttle flags ~100% of hold samples). Pure compute at 200 live is 36.3 ms (cap=200, FACT-0497) and is not the wall. N=320 fails outright (all timeouts, FACT-0509). Comfortable operating point: 200 ramped with zero margin on TTFA p95; ~180 with margin. Source: `.stageset/runs/20261205-170611-RUN.md`; `.stageset/runs/20261205-150406-RUN.md`; `.stageset/runs/20261205-165312-RUN.md`.
- FACT-0511 (2026-12-05 17:3x UTC): Default-stream admit prefix (`ARSENAL_ADM_DEFAULT_STREAM=1`) gate G-A on one Modal T4 (standby best config, cap=200, K=16, ramp 15/s, duration 40 s, 0 errors, GPU clean after). Hold underruns fall 7603 -> 597 frames (-92%) vs `20261205-150406-RUN`; (a) 16, (b)+(c) 586. Step p50 61.73 / p95 72.76 ms; GPU total p50 59.30 / p95 69.19 ms; TTFA first p50 189.0 / p95 250.9 ms (0.9 ms over); d_prefix p50 unchanged at 93.4 ms (gain is fewer synchronization stalls, not less prefix work). Boot power-cap probe: `nvidia-smi -pl 70` returns Insufficient Permissions in the container. `ARSENAL_ADM_DEFAULT_STREAM=1` flipped on in `common_env`. Gate still FAIL on TTFA p95 (by 0.9 ms) and 586 boundary frames. Source: `.stageset/runs/20261205-172131-RUN.md`.
- FACT-0512 (2026-12-05 17:4x UTC): Capacity sweep above 200 on one Modal T4 (full-text/long utterances, ramp 25/s, standby best config, GPU clean after). N=256 cap=256: step p50 64.02 / p95 82.22 ms, GPU total p50 62.05 / p95 81.74 ms, TTFA first p50 232.8 / p95 294.9 ms, hold underruns 67267 ((a) 15239, (b) 35192, (c) 16836), live p50 153 / p95 248, errors 0. N=320 cap=320: all 320 utterances timeout with long texts; with normal utterances, P2 state initialization OOMs (14.40 GiB in use, 179 MiB free, tried 640 MiB) before the first step. A latent `_ensure_state` race (second thread proceeding before init finishes, `_adm_ready_q` None) was found and fixed with an init lock plus inline-admit fallback; the OOM remains. Verdict: >200 concurrent streams does not fit on one T4 with the current state layout. Comfortable ceiling ~180-200 ramped; 256 fails step p95/TTFA/underruns; 320 fails VRAM. Sources: `.stageset/runs/20261205-170611-RUN.md`; `.stageset/runs/20261205-172855-RUN.md`.
- FACT-0512 (2026-12-05 17:5x UTC): First-frame fast lane (`ARSENAL_P2_FASTLANE`, slice flow+Mimi decode for mid-step entrants) gate G-A on one Modal T4 (standby best config + adm-default, cap=200, K=16, ramp 15/s, duration 40 s, 0 errors, GPU clean after). TTFA first p50/p95 improve to 161.8/221.8 ms (from 189.0/250.9), and in-call boundary gaps (b) go to 0, BUT step p50/p95 worsen to 84.32/118.64 ms and late-step underruns (c) explode to 58588 (hold total 63158, (a) 11671). First-frame audio parity vs main path is SNR 79.8 dB (diagnostic). Net: rejected, stays default off. INT8 dynamic quantization of Mimi decoder_transformer linears tested on CPU (FP32): SNR 12.2-15.4 dB per step — far below parity floor, rejected without GPU spend. TRT remains untested (stateful export blocked earlier; expected -4-6 ms step only). Best config remains FACT-0511 (adm-default standby gate). Source: `.stageset/runs/20261205-175029-RUN.md`.
- FACT-0513 (2026-12-05 17:4x UTC): INT8 deep dive on CPU (FP32, Mimi decoder_transformer linears, 6 decode steps, SNR vs FP32 baseline). Controls: bf16 autocast vs FP32 = 35.7-36.9 dB (harness sane). Dynamic W8A8 (`quantize_dynamic` qint8, all linears) = 12.2-15.4 dB (rejected in FACT-0512 context). Weight-only per-channel fake-quant (FP32 activations): FFN only 30.1-31.3 dB, attention only 33.2-35.4 dB, all linears 27.9-29.7 dB, FFN linear1 only 33.6-36.3 dB. Conclusion: activation quantization is the quality killer (outliers in FFN/attention), not weights. Weight-only INT8 is quality-plausible (~30 dB vs FP32) but saves only GEMM bandwidth (~1-3 ms step est.); Mimi cost is conv-dominated and turnkey INT8 convs do not exist for these stateful streaming convs without TRT/calibration. No GPU was used for this test. Source: CPU scripts `/tmp/opencode/test_cpu_int8.py`, `/tmp/opencode/test_cpu_int8_deep.py`.
- FACT-0514 (2026-12-05 18:3x UTC): Sharding+priority config on one Modal T4 (2 workers x cap=100, ramp 15/s, duration 40 s, standby best stack). Synthetic pacing (think=0, prebuffer 80 ms): step p50 49.01 / p95 59.67 ms, TTFA first p50 172.5 / p95 224.2 ms, hold underruns 11 frames ((a) 11, hold (b)+(c) 11, (c) 0), duty capped 1.0, frames/s 2773.0, errors 0. Sharding alone (adm-default): step 54.3/71.7 ms, TTFA 179.0/226.8 ms, hold underruns 13. Priority stream alone at 1x200: TTFA p50 165.9 ms but step p95 82.2 ms (rejected there). Realistic pacing (think 0.3 s, prebuffer 200 ms) on sharding+priority: hold underruns 0 in all categories, TTFA first p50 171.6 / p95 219.2 ms, overall TTFA p95 224.5 ms, fill-to-playable p50 284.1 ms, step p50 46.61 / p95 55.30 ms, frames/s 2564.7. Ship defaults flipped: `ARSENAL_P2_CAP=100` (per worker; Modal app already defaults to 2 workers) and `ARSENAL_ADM_PRIORITY_STREAM=1` in `common_env`. Async EOS (`ARSENAL_ASYNC_EOS`) regressed the gate (step p95 84.0 ms, underruns 30793) and stays off. Sources: `.stageset/runs/20261205-181651-RUN.md`; `.stageset/runs/20261205-182113-RUN.md`; `.stageset/runs/20261205-182340-RUN.md`.
- FACT-0515 (2026-12-05 18:5x UTC): Fast-lane and small-pre-send retests on sharded config (2 workers x cap=100, priority stream, standby, compile, GC off), think=0 pacing, prebuffer 80 ms, duration 40 s, ramp 15/s, 0 errors, GPU clean after each. Fast lane (`ARSENAL_P2_FASTLANE=1`): TTFA first p50/p95 191.2/262.5 ms, step p50/p95 61.20/105.10 ms, hold underruns 23994 ((a) 3574, (b) 13430, (c) 7632) — rejected; slice decode overhead inside the step outweighs latency saved. First-frame audio parity vs main path was SNR 79.8 dB in isolation. Client pre-send 0.1 s (`--prefetch-send-s 0.1`): TTFA first p50/p95 173.1/221.2 ms, step p50/p95 50.28/60.04 ms, hold underruns 42 ((a) 5, (b) 32, (c) 14) vs 11 without pre-send — no improvement, rejected (0.35 s also regressed earlier). INT8 stays rejected (FACT-0513). Ship config remains FACT-0514 sharding+priority with fast lane and pre-send off. Sources: `.stageset/runs/20261205-183934-RUN.md`; `.stageset/runs/20261205-184159-RUN.md`.
- FACT-0516 (2026-12-05 19:1x UTC): Sprint-2 ceiling sweep on one Modal T4 (think=0, prebuffer 80 ms, ramp 15/s, duration 40 s, standby+priority best stack, GPU clean after each run). 2x112 (224 streams, cap=112/worker): step p50/p95 50.67/60.53 ms PASS, TTFA first p50/p95 191.0/238.4 ms PASS, hold underruns 53 frames ((a) 14, hold (b)+(c) 53, (c) 0), VRAM avg 12.50 GB total, errors 0. 2x128 (256 streams, cap=128/worker): step p50/p95 54.41/64.04 ms PASS, GPU total p95 56.50 ms, TTFA first p50/p95 227.7/273.3 ms FAIL (>250), hold underruns 30 ((a) 14, hold (b)+(c) 24, (c) 0), VRAM avg 14.07 GB, errors 0. 3x100 (300 streams, cap=100/worker): CUDA OOM during stepping (14.58 GiB total, 23 MiB free); killed after verdict. TRT/INT8 spike skipped per plan entry condition (256 sharded passes step; TTFA is the blocker and TRT does not fix TTFA). Memory shrink deferred (only enables allocation; step/TTFA at 300 still projected to fail). Sources: `.stageset/runs/20261205-185720-RUN.md`; `.stageset/runs/20261205-185942-RUN.md`; `.stageset/runs/20261205-190208-RUN.md`.
- FACT-0515 (2026-12-05 19:2x UTC): Mimi ring buffer (`ARSENAL_MIMI_RING=272`, modulo window storage in `mimi_patch`, allocation shrink in `P2Stream._ensure_state`) gate on one Modal T4, 3 workers x cap=100 (300 streams), ramp 15/s, duration 40 s, think=0, prebuffer 80 ms, 0 errors, GPU clean after. CPU parity: ring vs full-cache decode bit-identical over 6 steps at logical offset 1000 (wrap exercised). Gate: step p50 63.54 / p95 76.93 ms (pass), TTFA first p95 370.1 ms (fail), hold underruns 5288 ((b)+(c) 4777), VRAM avg 6720.5 MB total vs OOM at 14.55 GB without ring (FACT-0512 context). Ring shipped default on (`ARSENAL_MIMI_RING=272` in `common_env`); it applies only with the Mimi window on and cache length == ring size, so solo/full-cache paths are unaffected. Demerits: wrap/index logic is the only correctness risk (parity-proven on CPU; GPU gate completes clean); logical RoPE positions unchanged. Source: `.stageset/runs/20261205-191126-RUN.md`.
- FACT-0516 (2026-12-05 19:3x UTC): Sprint-2 closeout gates on one Modal T4 (sharding 2x100 + priority best stack, ramp 15/s, duration 40 s, think=0, prebuffer 80 ms, 0 errors, GPU clean after each). Fast lane fixed-slice rerun (`20261205-192235-RUN`): TTFA first p50 144.3 ms (better) but p95 408.6 ms (worse), step p50/p95 60.82/124.44 ms, hold underruns 51598 ((a) 7067, (b) 4289, (c) 41802) — rejected; the earlier 1x200 fast-lane gate numbers came from aliased slice code (cache batch dim checked on dim 0 instead of 1) and are superseded by this fixed rerun. Small pre-send 0.1 s (`20261205-192457-RUN`): TTFA first p50/p95 175.6/220.3 ms, step p50/p95 49.54/61.41 ms, hold underruns 42 ((a) 13, (b) 28, (c) 20) vs 11 baseline — no improvement, rejected. Ship config stands: 2 workers x cap=100, priority prefix stream, standby, Mimi ring 272, compile blocks, GC off, EOS grace 12 (all default on in `common_env`; fast lane, pre-send, async EOS, voice cache, priority-lane-at-1x200 remain off or neutral). Sources: `.stageset/runs/20261205-192235-RUN.md`; `.stageset/runs/20261205-192457-RUN.md`.
- FACT-0517 (2026-12-05 19:19 UTC): EOS-overlap probe on the 2x100 ship config
  (2 workers x cap=100, priority, standby, window, compile, GC off, ramp 15/s,
  duration 40 s, think=0, prebuffer 80 ms, 0 errors, GPU clean after both
  arms). The change copied EOS to a pinned buffer after the flow call, launched
  Mimi, then synchronized and harvested the current-step EOS. Arm 0 baseline:
  step p50/p95 47.02/57.61 ms, TTFA first p50/p95 165.55/210.77 ms, hold
  frames/s 2753.8, hold underruns 43, adm_cont p50 0.177 ms. Arm 1: step
  p50/p95 41.62/53.23 ms, but TTFA first p50/p95 327.52/430.10 ms, hold
  frames/s 2754.3, underruns 69, adm_cont p50 52.83 ms, adm depth max 20 (was
  11). The step gain is confounded by a lower live count (46 vs 56) and a flat
  GPU slope; throughput did not improve and TTFA failed the 250 ms gate.
  Verdict: flop, reverted. Do not retry the main-thread sync shape; a retry
  needs a separate stream or off-step harvest. Source:
  `.stageset/runs/20261206-004934-RUN.md`.
- FACT-0518 (2026-12-05 19:3x UTC): Vectorized admission install
  (`ARSENAL_ADM_INSTALL_VEC`, default off) on the 2x100 ship config. CPU
  parity passed. GPU A/B: arm 0a was a throttled outlier (step 71.0 ms, clock
  1112 MHz, 54733 underruns); clean arm 0b step p50/p95 46.36/55.87 ms, TTFA
  first 168.97/213.88 ms, hold underruns 5, admit 2.142 ms, live 50; arm 1
  step 47.49/76.80 ms, TTFA 160.30/217.27 ms, hold underruns 49, admit
  1.675 ms, live 60. The admit bucket fell 0.47 ms but step p95/underruns
  were worse at a higher live count; the owner aborted the confirmation to
  save GPU. Inconclusive, reverted; probe deleted; no containers remain.
  The admit bucket is only ~2 ms, so this lever is low ROI. Sources:
  `.stageset/runs/20261206-005540-RUN.md`;
  `.stageset/runs/20261206-010530-RUN.md`.
- FACT-0519 (2026-12-05 19:49 UTC): Consolidated rejected-attempt verdict for
  dec5-sprint2 Tier 1. Item 2 decode grouping (K=2/K=4) passed parity at ring
  281/313 (52.84/52.66 dB vs 22.64 dB FP16 floor) and improved isolated Mimi
  time per frame 25.987 -> 22.599/21.146 ms (1.15x/1.23x), but the full
  200-live step only moved 36.501 -> 35.605/35.525 ms/frame (~2.5-2.8%) and
  `standby=1` disables grouping; parked and reverted. Item 1 EOS overlap cut
  step p50 47.021 -> 41.624 ms but raised TTFA first p95 210.77 -> 430.10 ms
  and `adm_cont_p50` 0.177 -> 52.828 ms with flat throughput; rejected and
  reverted. Item 1 vectorized admission install passed CPU parity; the GPU
  pair was inconclusive, with admit 2.142 -> 1.675 ms but worse step p95 and
  underruns at a higher live count; rejected as low ROI and reverted. Item 1
  is not fully exhausted: emit loops, `set_end`, and fade/increment overhead
  remain untested and are CPU-audit first. Do not repeat these shapes as-is
  without new evidence and owner GPU permission. Sources:
  `.stageset/runs/20261206-001725-RUN.md`;
  `.stageset/runs/20261206-002454-RUN.md`;
  `.stageset/runs/20261206-004934-RUN.md`;
  `.stageset/runs/20261206-005540-RUN.md`;
  `.stageset/runs/20261206-010530-RUN.md`.
