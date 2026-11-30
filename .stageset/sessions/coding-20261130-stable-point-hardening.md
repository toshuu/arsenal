---
type: CODING
time: "2026-11-30T13:25:00+05:30"
summary: Review the stability audit, implement the approved hardening set, and hold the stable point before deploy.
paths: Code/batch/server.py; Code/batch/voice_registry.py; Code/batch/voice_admin.py; Code/batch/text_normalize.py; Code/batch/transliteration/normalize.py; Code/deploy/modal_common.py; Code/deploy/modal_app.py; Code/deploy/modal_app_l4.py; Code/tests/test_server_hardening.py; .stageset/runs/20261130-132400-RUN.md
related: FACT-0231; FACT-0233; FACT-0234; FACT-0235; FACT-0236; FACT-0237; FACT-0238; CHECK-STABLE-POINT-01; 20261130-132400-RUN; 20261130-132649-RUN; 20261130-142948-RUN; 20261130-145139-RUN; 20261130-153415-RUN; 20261130-154753-RUN; 20261130-161559-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Review point

- The stability audit followed FACT-0231: sentence mode, 24-frame first
  chunk, conditioned `v1`, StageSet formation, B=192 median p95 216.54 ms,
  B=224 240.53 ms, 0 errors. The open item was owner approval for stability
  and worst-case tail work.
- The owner approved a focused P0/P1 set and deferred the rest.

## Decisions applied

- Leave security and authentication as-is for now.
- Keep both T4 and L4 deploy files. Make L4 a different app.
- Keep WS barge-in behavior. The external calling brain handles playback
  cutoff.
- Use 24 frames as the HTTP call-mode default first chunk.
- Keep one container only. Accept serverless restart and wake.
- Do no L4 soak or deploy now.
- Defer full reproducibility pinning until after L4 quantisation, TRT, and
  CUDA graph tests.
- Keep the serving image free of probes and reference WAVs.

## Outcomes

- Server hardening is implemented: generic 500 details, health readiness,
  admin reload, graceful shutdown, bounded WS input, slower-client frame
  drop, PII removal, and voice stream caching under a lock.
- Voice registry and admin helpers are implemented. The registry cap is 64.
  Asset paths can be overridden by env and refreshed by admin reload.
- Shared Modal image, volume, and env are in
  `Code/deploy/modal_common.py`. The serving image excludes probes.
- T4 app is refactored to use the shared module. A separate L4 app exists in
  `Code/deploy/modal_app_l4.py`.
- Local suite passes at 333 tests. All changed Python files compile.
- Modal logs showed the first probe attempts failed because
  `modal_common.py` was not in the runtime image. The module is now added to
  both T4 and L4 runtime images.
- T4 voice-memory probe passed. Each loaded voice uses 1.33 MB allocated.
  32 voices add 42.4 MB. The 64 voice cap stays conservative.
- L4 sentence-24 baseline completed. It was far slower than T4 with
  `batch_p50=63` and `wait_p95` near 330 ms.
- Fixes for effective asset paths, dynamic CPU affinity, and a longer L4
  formation window improved B=64 to 227.26 ms median p95 and 15.72 ms wait.
- B>=96 initially stalled at batch 64. The full-batch collector removed that
  cap: B=96 formed batch 96 and passed the 300 ms gate.
- B>=128 still forms only about 74 jobs and has wait p95 above 516 ms.
- Active call sessions were 0, so stale sessions are not the remaining cause.
- Chunk threads are now capped at 8.
- A 300 ms L4 collection window made latency worse, so the 150 ms default was
  restored for the next probe run.
- `/health` now uses effective asset paths with baked-in fallback.
- Added a separate A10G app file. T4 and L4 app files were not changed.
- A10G baseline passed 300 ms up to B=160. The app was stopped after the run.

## Follow-up

- Get owner approval before serving redeploy.
- Decide A10G versus T4 using latency and cost.
- Do not redeploy L4 until its serving path is faster than T4.
- Raise the voice cap only when thread count and operational limits are
  measured with many active voices.
- Get owner approval before any L4 deploy.
