---
type: MAINTENANCE
time: "2026-12-01T02:17:24+05:30"
summary: Profile the GPU first step. Cond and first-generation are 56 ms each at 256 rows. Total batch is 2341 ms, about 97 ms per frame. Next is torch.compile on the flow-LM passes.
paths: Code/batch/server.py; Code/deploy/modal_app_l4.py; Code/tests/test_ipc_split.py; situation-nov-30-1024.md
related: FACT-0282; 20261201-021724-RUN; FACT-0085
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Profile before any TRT or compile work. Done.
- Target the conditioning and first-generation passes. They are 27% each of the
  first byte and scale with rows.
- Test `torch.compile` before TRT. Earlier CUDA graphs were blocked by model
  state (FACT-0085).
- Keep the 2-worker B=512 unit while optimizing.

## Outcomes

- Added `Metrics.record_stages()` and `stage_ms` to `/metrics`, plus the probe
  JSON row. Reset clears it. Test `test_metrics_record_stages` added. 337 tests
  pass.
- B=512 profile: 204.70 / 206.02 ms, 0 errors, 256-row batches.
- Stage p50: wait 43.71, prep 16.52, cond 56.21, first 55.86, total 2341.62 ms.
- Cond and first cost about 0.22 ms per row each.
- The full 24-frame batch costs about 97 ms per frame at 256 rows.
- FP16 is already on.
- All Modal apps stopped. No container running.

## Follow-up

1. Test `torch.compile` on the flow-LM conditioning and generation passes with
   fixed batch buckets. Measure B=512, then B=768 with 2 workers.
2. If compile gains are small, test TRT FP16 on the dominant block only.
3. Audio-quality gate: mel distance plus a Hindi/Indic listen before accepting.
4. Poisson probe only if it fits in one L4 run.
