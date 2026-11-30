---
type: MAINTENANCE
time: "2026-12-01T01:53:28+05:30"
summary: Consolidate the L4 split results, the measured bound, Claude's ranked plan with status, and the remaining actions in one handoff.
paths: situation-nov-30-1024.md; docs/l4-split-test-howto.md; Code/deploy/modal_app_l4.py; Code/batch/ipc.py; Code/batch/server.py; Code/deploy/hunt_l4.py
related: FACT-0259; FACT-0267; FACT-0272; FACT-0273; FACT-0275; FACT-0276; FACT-0277; 20261201-013000-RUN; 20261201-013504-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- The production candidate is 4 WebSocket front-ends and 2 GPU workers at
  B=512. Both gates pass: median 195.75 ms, worst 197.23 ms.
- Scale B by adding GPU workers, not front-ends. Keep rows per worker near 256.
- Keep PCM frame group 4. Group 24 helped the tail but made the median worse.
- Keep `ARSENAL_WS_NO_CONTROL` probe-only. Gate it per request before production.
- Keep the old `serve` ASGI app. The new `serve_split` is a separate entrypoint
  and is not yet tested.

## Outcomes

- The measured bound is first-byte time per rows in a batch: about 1.1 ms per
  row. 256 rows about 196 ms, 384 about 312 ms, 512 about 440 ms.
- GPU is at 64.7% average and 100% max. VRAM is 11.2 GB for two copies.
- True `send_to_recv_p95` is 0.32 ms. The earlier 505 ms value was warmup data
  kept by a `Metrics.reset()` bug. Fixed and tested.
- A 500 ms formation hard cap made batches even and cut the tails: B=768 worst
  1297 to 563 ms; B=1024 worst 2941 to 623 ms.
- B=512 passes. B=768 and B=1024 do not pass yet.
- `serve_split` was added in `Code/deploy/modal_app_l4.py`. It compiles and all
  336 tests pass. It is not deployed or smoke-tested.
- The full direction, Claude's ranked plan with status, and the shipping
  checklist are in `situation-nov-30-1024.md`, section "Consolidated direction".

## Follow-up

1. Run B=768 and B=1024 with 3 workers and a 500 ms cap. Target about 256 and
   341 rows per worker.
2. If B=1024 is borderline, try 4 workers and watch VRAM, estimated 22 GB.
3. Smoke-test `serve_split`: `/health`, one `/tts`, one WebSocket call with PCM
   blob and `chunk_done`.
4. Run a Poisson-arrival test.
5. Measure cost per call, 1 L4 at B=512 against 2 T4 at B=256.
6. Port the split probe to T4 and compare `batch_wall_p95`.
7. Quantization or TRT only after the CPU path and the B ceiling are settled.
