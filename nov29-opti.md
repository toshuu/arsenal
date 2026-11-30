# Arsenal TTS optimization research - 29 Nov 2026

## 1. Purpose

Find ways to make Arsenal TTS faster, more consistent, and better in quality.
Keep latency low. Include model, runtime, serving, and kernel work.
Record what not to repeat. Give an ordered plan with clear gates.

This file is research. It does not change code.

## 2. Scope and hardware

- Model: distilled 6-layer flow LM, `d_model=1024`, 16 heads, FFN 4096.
- Codec: Mimi, 24 kHz, 12.5 Hz, 80 ms per frame.
- Decode steps: 1 per frame.
- Current GPU: Tesla T4, sm75, 14.6 GiB.
- Local host: 4 vCPU. Modal T4: 8 CPU, 16 GB.
- Code root: `/kaggle/working/arsenal/Code`.
- Evidence root: `/kaggle/working/arsenal/.stageset`.

Hardware limit: FP8 needs CUDA 8.9 or newer. T4 cannot use it.
FlashAttention-4 and MXFP8/NVFP4 results from 2026 target Blackwell.
Use those results as design guidance, not as a T4 benchmark.

## 3. Trusted baseline

Use these numbers before any change. Do not compare against stale probe data.

| Metric | Value | Source |
| --- | --- | --- |
| B=224 first-emit p50 / p95 | 86.0 / 97.7 ms | FACT-0111 |
| Pre-dislike B=224 p95 | 112.2 ms, max 118.6 ms | FACT-0064, FACT-0109 |
| B=224 RTF | 0.824 | FACT-0064 |
| B=224 peak allocated VRAM | 12.303 GiB, 1.952 GiB free | FACT-0102 |
| Steady frame at B=160 | flow 13.64 ms, Mimi 26.25 ms, other 4.39 ms | FACT-0063 |
| Steady frame at B=192 | flow 13.12 ms, Mimi 27.17 ms, other 4.99 ms | FACT-0063 |
| GPU busy estimate at B=224 | about 60% (1.15 s CUDA over 1.9 s wall) | FACT-0071 |
| Language detection overhead | 34.5 us short text, 111 us long text | FACT-0222 |
| Normalizer pair file | 78/78 | FACT-0189 |
| Unit suite | 328 passed | FACT-0219 |

Gate table for current app, conditioned voice, one server (`FACT-0170`):

| Gate | Max B, latency tier | Max B, sentence tier |
| --- | --- | --- |
| 100 ms | 48 | 48 |
| 120 ms | 64 | 64 |
| 150 ms | 96 | 80 |
| 200 ms | 128 | 128 |
| 250 ms | 160 | 160 |
| 300 ms | 224 | 192 |
| 350 ms | 256 | 224 |

## 4. Hot paths

### 4.1 Flow step

- `pocket_tts/modules/flow_lm.py`: `FlowLMModel.forward`, `lsd_decode`, `backbone`.
- `pocket_tts/modules/mlp.py`: `SimpleMLPAdaLN.forward`, AdaLN ResBlocks.
- `pocket_tts/modules/attention.py`: `StreamingMultiheadAttention.forward`.
- `pocket_tts/modules/rope.py`: RoPE frequency recomputation on each call.
- Output is cast to FP32 in `flow_lm.py`. FP16 backbone needs the patch in
  `Code/batch/fp16.py`.

### 4.2 Mimi decode

- `pocket_tts/modules/mimi.py`: `decode_from_latent`.
- `pocket_tts/modules/resample.py`: `ConvTrUpsample1d.forward`.
- `pocket_tts/modules/seanet.py`: `SEANetDecoder.forward`.
- `pocket_tts/modules/conv.py`: `StreamingConvTranspose1d.forward`.
- Called from `Code/batch/batched_stream.py` around lines 562 and 600.

Mimi is about 60% of steady frame time. It is the first target.

### 4.3 Serving path

- `Code/batch/server.py`: request handlers, queue, chunking, WS send path.
- `Code/batch/scheduler.py` and `job_classes.py`: batch formation and priority.
- `Code/batch/batched_stream.py`: lockstep batched generation.
- `Code/batch/pause_compress.py`: WS compression; onset fix already applied.

## 5. Do-not-repeat list

| Technique | Observed result | Reason | Source |
| --- | --- | --- | --- |
| INT8 weight-only on flow_lm | TTFA lower, wall higher | No merged gain, no quality gate | FACT-0036, FACT-0040 |
| INT4 torchao g64/g128/g32 | dtype error, `named symbol not found` | T4 sm75 kernel/dtype limit | FACT-0039 |
| HQQ/tile/plain INT4 fixes | API mismatch, CPU int4pack missing | torchao 0.10 mismatch | FACT-0039 |
| Full ONNX export | data-dependent guard, stateful dict | Needs state refactor | FACT-0037 |
| TensorRT | no module, no backend | Not installed | FACT-0038 |
| Mimi swap with small codec | dtype mismatch | FP16 backbone vs FP32 codec | FACT-0092 |
| English small checkpoints | fast but English-only | Not multilingual-safe | FACT-0042 |
| Naive CUDA graphs | blocked, replay not measured | Dynamic state and compaction | FACT-0076 |
| `torch.compile` per layer | no gain | Many small compiled regions | FACT-0032 |
| Second CUDA stream decode | no gain | Two streams share SMs | FACT-0052, FACT-0085 |
| `decode_group` 2/4 | slower | Hurts TTFA | FACT-0030, FACT-0050 |
| Full Mimi `.half()` | parity corr 0.981 | Conv dtype | FACT-0049 |
| Weight prefetch thread | no gain | Page cache, parse dominates | FACT-0057 |
| `CUDA_CACHE_PATH` | no gain | No PTX JIT on path | FACT-0058 |
| EOS compaction target <3 ms | not reached | No tensor-only fix | FACT-0074, FACT-0075 |
| Long frame growth test | OOM | B=224, max_frames=300 | FACT-0077, FACT-0079 |
| Two model processes | worse latency | GPU sharing and memory | FACT-0070, FACT-0073 |
| B=256 cap | RTF 0.902 | Above 0.85 gate | FACT-0069 |
| Shared voice-prefix KV | not justified | Voice state is only 1.2 MB | FACT-0065 |
| 40 ms window at 224 clients | p95 13574 ms | Too short for arrivals | FACT-0108 |
| Continuous batching on 4 vCPU | NO-GO | Host CPU starvation | FACT-0117 |

## 6. Optimization tracks

### P0 - Measurement harness

Goal: one repeatable gate before and after each change.

- Capture TTFA p50/p95 by B: 32, 64, 96, 128, 160, 192, 224.
- Capture RTF, peak VRAM, kernel count, and launch count.
- Run CPU gates: `python -m pytest Code/tests/test_text_normalize.py -q`.
- Run fake-engine gates: `check_lang_detect.py`, `check_server.py`, `check_call_ws.py`.
- Run HTTP gate: `Code/probes/probe_http_load.py`.
- Run WS gate: `Code/probes/probe_ws_burst_gate.py` and `call_load_client.py`.
- Save one run report per attempt with `scripts/stageset-status.py --new-run-id`.

Pass condition: baseline is stored in `.stageset/facts.md` before any change.

### P0 - Whole-forward compilation

2026 vLLM-Omni result: per-layer compile was weak. Whole `Model.forward` with
`fullgraph=False` cut launch count by about 71% and RTF from 0.21 to 0.13.
Diffusers 2026 regional compile cut compile time 67 s to 9.6 s with the same speedup.

Action:

- Try `torch.compile(model.forward, fullgraph=False, dynamic=True)` on the flow LM.
- try regional compilation for the 6 repeated transformer blocks.
- Keep FP32 head and sampler at first. Do not change dtype in the same step.
- Count kernels before and after with Nsight or profiler output.

Gate: steady frame down >=10% and parity corr >=0.999. Time-box to one spike.

### P0 - GPU-resident state

2026 vLLM/Higgs v3 result: moving per-request Python dict state into GPU tensors
was the main throughput gain. It also fixed CUDA Graph compatibility.

Action:

- Put EOS flags, offsets, active-row maps, and decode metadata into preallocated tensors.
- Keep the public `BatchedStream` API unchanged at first.
- Verify row order, compaction, and voice state after each step.

Gate: bit-exact or corr >=0.999 against current path; VRAM increase <=5%.

### P1 - Bucketed CUDA Graphs

NVIDIA rule: graph only regions below about 80% GPU busy. Our estimate is 60%.
Prior graph work failed because state and batch shape changed at runtime.

Action:

- Capture fixed B buckets: 32, 64, 96, 128, 160, 192, 224.
- Capture prefill and decode as separate graphs.
- Use uniform single-token decode so the active-row mask has a stable shape.
- Pad rows into the bucket. Fall back to eager execution outside buckets.
- Reuse preallocated KV buffers and the capture-aware allocator.

Gate: graph replay must beat eager at B<=96 and must not regress B=224.
If the gain is below 5%, stop and record a negative result.

### P1 - Dynamic first chunk

2026 BreezeRT result: progressive chunks 1/2/4/8/16 cut first-packet p50 from
1626 ms to 136 ms at 16 concurrent requests. vLLM-Omni picks the first chunk by load.

Action:

- Start the call stream with 2 or 4 frames at low load, then 8 or 16 at high load.
- Switch to sentence chunks after the first chunk.
- Keep pause compression and the raw first-frame onset fix.

Gate: move the 100/120/150 ms B gates from `FACT-0170`. Keep RTF <0.85.

### P1 - Mimi decoder kernels

Mimi dominates steady time. Targets:

- Precompute RoPE tables instead of recomputing per call.
- Fuse RMSNorm plus AdaLN modulate.
- Fuse GELU-tanh FFN epilogues with `torch.compile`.
- Test decoder-only FP16 weight variants. Do not cast the full Mimi module.
- Test GQA-style packed decode if the attention layout allows it. FA4 reports
  2.92x single-token decode gain from packed GQA on Blackwell. Validate on T4.

Gate: Mimi steady time down >=15%, parity corr >=0.999, no listener regression.

### P2 - KV cache memory

Current memory grows about 61 MB per frame. There is no sliding window.
torchao reports up to 73% VRAM reduction with quantized KV cache.

Action:

- Test int8 KV cache for flow attention. Keep the first layer and output head in FP16.
- Test a fixed ring buffer with bounded context.
- Do not change voice-prefix KV sharing. It is not justified (`FACT-0065`).

Gate: B=224 at max_frames=256 with >=1.5 GiB free and RTF <0.85.

### P2 - Quality and consistency gate

2026 TTSDS2 is the only objective metric that kept Spearman rho above 0.5 in all
tested domains. Use it as a reference, not as the final decision.

Required gate set:

- WER/CER from ASR on the owner pair text and call texts.
- Speaker similarity cosine against the non-matching reference.
- UTMOSv2 and DNSMOS for quality.
- PESQ and STOI for reconstruction checks.
- Sliding-window timbre consistency for long text.
- N-gram repeat detector for the phrase-repeat failure from `FACT-0212`.
- Seeded byte-identical output gate.
- Blind A/B or CMOS with the owner. This stays final.

### P2 - Held generation fixes

`IDEA-0010` and `FACT-0190` hold two changes:

- Chunk-context continuity across split text.
- `max_tokens=80` for sentence and latency modes.

Activate only after a real failure or owner request. Use a new skeleton and
rerun the full gate set. Keep teacher forcing off and keep the 4 s reference.

### P3 - Model and codec research

2026 results to track, not to drop in:

- T-Mimi replaces Mimi decoder convolutions with a transformer decoder.
  It cuts on-device decode from 42.1 ms to 4.4 ms. Final two transformer layers
  and output linear layers must stay full precision.
- LiquidCodec decode RTF is 0.0115 versus Mimi 0.0329 on a tested CPU setup.
- ZipCodec runs at 6.25 Hz with 160 ms theoretical latency.
- U-Codec reports 5 Hz and a 3x TTS speedup.
- Flow-matching distillation can cut sampling steps. Our model already uses 1 step.

Do not swap codecs without a token-compatible trained model. The earlier swap
failed (`FACT-0092`).

## 7. Kernel-level checks

Use Nsight Systems or a profiler before and after each kernel change.

Record:

- Total kernel time and wall time.
- `cudaLaunchKernel` count per generated frame.
- Top kernels by time: FMHA, GEMM, conv, transposed conv.
- GPU busy percentage.
- Host launch overhead per step.

Fusion crossover warning: a 2026 megakernel study found fusion wins at low batch
and loses at high batch. On H100 NVL, a megakernel lead fell from 15.9 ms at B=16
to 0.65 ms at B=64. Measure the crossover on T4 before merging any fusion.

## 8. Execution order

1. Build the measurement harness and store the baseline.
2. Try whole-forward compilation. Stop if there is no gain.
3. Move state to GPU tensors.
4. Retry bucketed CUDA graphs.
5. Add dynamic first chunk.
6. Optimize Mimi kernels.
7. Test KV cache memory changes.
8. Activate held fixes only on failure or owner request.
9. Research retraining or codec replacement as a separate project.

## 9. Interaction with gate failures

Facts `FACT-0112`, `FACT-0115`, `FACT-0117` show that the 4-vCPU host, not the
model, breaks the 224-client HTTP gate. Do not solve that gate with model kernels.
Use a host with more CPU or move the client to another machine.

## 10. Web sources used

- vLLM, "Engineering TTS Inference in vLLM-Omni", 23 Jun 2026.
- vLLM, "Speech Generation on vLLM-Omni: Performance Optimizations", 2026.
- Decagon, "Scaling real-time text-to-speech inference", 15 Sep 2026.
- BreezeBlue, "BreezeRT: Serving Ultra-Low-Latency TTS", 14 Sep 2026.
- Princeton/Together, "FlashAttention-4", Mar 2026 and MLSys 2026.
- Modal, "Making FlashAttention-4 faster for inference", 11 Jun 2026.
- PyTorch, "Quantized Inference", torchao docs, 2026.
- NVIDIA, "Speed up inference with SOTA quantization techniques in TRT-LLM", 3 Nov 2026.
- arXiv 2601.20094, "T-Mimi: A Transformer-based Mimi Decoder", Jan 2026.
- Liquid AI, "LiquidCodec", 12 Nov 2026.
- arXiv 2609.11642, "ZipCodec", Sep 2026.
- Interspeech 2026, "U-Codec", Jun 2026.
- ICLR 2026, "TTSDS2", Mar 2026.
- arXiv 2610.35336, "One Megakernel is Not Enough", 2026.
- OSDI 2026, "GraCE: Unlocking CUDA Graphs with Compiler Support", Jun 2026.

## 11. Final note

Keep one change per run report. Keep facts and guesses separate. Do not mark a
skeleton DONE before its checks pass. Owner listening remains the final gate for
quality changes.
