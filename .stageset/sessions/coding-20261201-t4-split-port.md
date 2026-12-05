---
type: CODING
time: "2026-12-01T21:32:04+05:30"
summary: Add a separate T4 split probe, measure B=512/640/768, and close the T4 higher-B direction at B=512.
paths: Code/deploy/modal_split_probe.py; .stageset/runs/20261201-213204-RUN.md; .stageset/facts.md; situation-nov-30-1024.md
related: FACT-0289; FACT-0290; FACT-0291; 20261201-213204-RUN
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Add `Code/deploy/modal_split_probe.py` as a separate app. Do not change the
  serving app or the L4 app. To revert, delete this one file.
- Add `ipc.py` and `worker_service.py` to the probe image only.
- Use `cpu=8` for the T4 probe. `cpu=40` does not schedule.
- Close the T4 higher-B direction. Keep the product at B=512.

## Outcomes

- The T4 split stack ran with 4 front-ends and 2 GPU workers, and both workers
  printed `WORKER_READY`.
- B=512: median p95 289.19 ms, p95 290.99 ms, 0 errors. Both gates pass.
- B=640: median 354.57 ms, p95 4210.61 ms. Fails.
- B=768: median 425.54 ms, p95 590.99 ms. Fails.
- T4 split B=512 beats T4 single-process B=512 (351.94 / 354.28 ms).
- T4 split B=512 is about 1.47x slower than L4 split B=512 (195.75 / 197.23 ms).
- All apps were stopped after the run. No container and no app remains.

## Follow-up

- Do not port the split design to T4 to raise B.
- If more throughput is needed, scale L4 containers at B=512.
- No commit and no push were made in this session.
