---
type: CODING
time: 2026-12-02T19:19:58+05:30
summary: Port the split A/B plan to Kaggle T4, run 48 sweep cells, 3 layouts, and sustained load. A and B are equal at B=512; the 4 vCPU host is the limiter, not the GPU. Add chunk_timing capture to the load client.
paths: Code/tools/kaggle_t4_ws_load.py; Code/tools/kaggle_t4_split_b_sweep.py; .stageset/facts.md
related: 20261202-191958-RUN; FACT-0346; FACT-0347; FACT-0348; FACT-0349; FACT-0350; FACT-0342; FACT-0343; FACT-0344; FACT-0345
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Run the Modal A/B plan on Kaggle T4 as asked. Build config A as a copy of
  `Code/` at `/tmp/arsenal_base/Code` so no production file changes.
- Keep the cancel patch in both configs. They differ only in countdown, PCM
  group, bucket policy, and prefetch.
- A full sweep with no gate pass is still a result. Report host-bound noise
  as noise, not as a model regression.
- Measure the stage split from the server before adding any new probe.

## Outcomes

- 48 cells, 0 errors, B = 384 to 768, n = 3. A and B are equal at B=512.
  B=768 fails in both configs at 15 to 19 s p95.
- Layouts on B at B=512 and 576: 2FE+2W, 4FE+1W, 4FE+2W. All 0 errors, none
  clean.
- Sustained at N = 128 to 384: 0 errors, TTFA p50 2.6 to 3.5 s, underruns at
  every N. Zero-underrun N is below 128.
- GPU util 35 to 39 percent, power 33 to 36 W. Host CPU is the limiter.
- `kaggle_t4_ws_load.py` now reads `chunk_timing` and sends `sent_ns`, so the
  next run splits queue, batch wait, generate, send, and client.

## Next

- 1FE+1W timeline at B=512 and 768 to locate the wait.
- Sustained at N = 16, 32, 64, 96 to find the zero-underrun N.
- PCM parity A vs B.
