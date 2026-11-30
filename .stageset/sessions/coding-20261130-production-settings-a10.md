---
type: CODING
time: "2026-11-30T16:36:00+05:30"
summary: Document suggested production settings, measure A10G with them, stop A10G, and record the bottleneck hypothesis.
paths: Ideas/IDEA-0016-suggested-production-settings.md; Code/deploy/modal_app_a10.py; Code/batch/server.py; .stageset/runs/20261130-163612-RUN.md; .stageset/facts.md
related: IDEA-0016; FACT-0239; FACT-0240; 20261130-163612-RUN; 20261130-172456-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- IDEA-0016 records the suggested production settings for AI voice calling.
- The suggested candidate keeps sentence mode, 24 frames, profile `v1`, 120
  tokens, quiet 50 ms, hard cap 300 ms, grace 20 ms, and 8 chunk threads.
- Production target B is 160. Hard ceiling is B=192 until a matched retest.
- A10G probe uses the suggested settings. A10G is stopped after the run.

## Outcomes

- A10G run completed with 0 errors.
- B=64 median p95 was 128.65 ms and passed 150-350 ms gates.
- B>=96 had batch 64 and wait p95 near 220-226 ms. No gate passed above B=64.
- A10G did not surpass the 30 Nov T4 result.
- The A10G app is stopped with 0 tasks.

## Bottleneck hypothesis

- The first limit is serving-layer batch formation or admission. On A10G,
  `batch_p50=64` above B=64 while wait stays near the hard cap.
- The model-level steady bottleneck is Mimi decode: about 26-32 ms of a
  44-50 ms frame, with flow at 13-14 ms and Python/EOS/compaction at 8-10 ms.
- VRAM is not the current limit. Voice state is small and B=256 has headroom.
- Decoder cache allocation is inefficient because it scales with `max_frames`
  while the decoder uses a 250-frame context.

## Deferred blocker

- The matched T4 control failed. Current hardened code gave B=96 median p95
  685.72 ms and GPU utilisation averaged 7.6%.
- Fixes for chunk threads, active-session break, frame-estimate cache, hard
  cap, normal collector, and 24-frame generation did not restore the baseline.
- The regression is deferred to the next session.
- Two old deployed apps were stopped unintentionally during GPU cleanup:
  `ap-1Yn41PHuLJWLMZwLQHw6s8` and `ap-XYQAdmNyagtFcnxEEIAM6o`.

## Follow-up

- Find the exact post-30-Nov change that broke T4 before any A10 retest.
- Consider a decoder ring buffer after the serving-path regression is fixed.
