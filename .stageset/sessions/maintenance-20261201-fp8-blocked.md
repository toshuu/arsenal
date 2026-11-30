---
type: MAINTENANCE
time: "2026-12-01T03:11:43+05:30"
summary: FP8 prep is implemented and tested on L4, but torchao dynamic activation quantization crashes on the model's zero-size conditioning tensor. Record the failure, the FP16 fallback numbers, and the ordered options.
paths: Code/deploy/modal_common.py; Code/batch/server.py; Code/deploy/modal_app_l4.py; Code/deploy/hunt_l4.py; situation-nov-30-1024.md
related: FACT-0285; FACT-0286; 20261201-030838-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Keep FP8 code in place but off by default. It falls back to FP16 on error.
- Do not pad the conditioning tensor silently. If tried, it needs a mel-distance
  and listen gate first.
- Order of next options: weight-only FP8, then quantize only off-path modules,
  then pad-to-1 with an audio gate, then manual CUDA graphs, then ship B=512.

## Outcomes

- `dev_image` installs `torchao>=0.10` before the local files. The serving image
  is untouched. Modal rejects build steps after `add_local_*`, so the
  dependencies now live in `_deps`.
- The image torchao uses the config-class API. Added a fallback to
  `Float8DynamicActivationFloat8WeightConfig`.
- The quantized model crashes in prewarm on `empty_tokens` shape `[B, 0]`:
  `IndexError: amax(): Expected reduction dim 1 to have non-zero size`.
- FP16 fallback run: 200.01 / 201.88 ms, 0 errors.
- Probe `--fp8`; hunter argument 9; worker log printed with the failure line.
- 337 tests pass. No Modal app or container running.

## Follow-up

1. Weight-only FP8 test on B=512: expected small gain, but a safe check that the
   empty path survives.
2. If that is too small, map the modules that see `empty_tokens` and quantize
   only the rest.
3. Consider padding to length 1, with an audio gate.
4. Otherwise manual CUDA graphs, then ship B=512.
