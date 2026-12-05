---
type: CODING
time: 2026-12-02T22:15:00+05:30
summary: Measure first-byte cost on T4, add an env-gated first-chunk token cap, measure padding waste, add even and even-least routing, and write the cond/prep cache design. Modal T4 B=512 holds 290/292 ms, max passing B is 512.
paths: Code/tools/kaggle_t4_cond_scaling.py; Code/tools/kaggle_t4_first_chunk_cap.py; Code/tools/kaggle_t4_router_sim.py; Code/batch/call_chunker.py; Code/batch/server.py; Code/batch/ipc.py; Code/deploy/modal_common.py; Code/docs/cond_prep_cache.md
related: 20261202-221500-RUN; FACT-0351; FACT-0352; FACT-0353; FACT-0354; FACT-0355; 20261202-191958-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Run the gate numbers on Modal T4, not the 4 vCPU Kaggle host, because modal
  gives a real 21 vCPU split and matches the morning baseline setup.
- Keep the Modal T4 split probe. Update only the shared env: frame groups, WS
  prefetch, bucket prewarm shapes, and the call token cap default of 0.
- Do not claim audio quality from files that were not listened to.

## Outcomes

- Modal T4, 4FE+2W, 0 errors: B=512 median 290.4, worst 291.6; B=640 median
  359.9, worst 365.1. Max passing B is 512.
- Cond is the biggest first-byte term: 97.19 of 186.6 ms at B=512, slope
  2.24 ms per token at B=256.
- First-chunk cap 8/12/16 gives no gain; the first chunk is already about
  three words. WAV files for English and Hindi written, not listened to.
- Six-bucket padding splitting is worse than one mixed batch; the fixed cond
  cost dominates.
- Even-least routing cuts the simulated 640-row straggler wait from 554 to
  421 ms and the end skew by 70 percent.
- Design doc `Code/docs/cond_prep_cache.md` written, not implemented.

## Next

- Calibrate cond-state restore cost against 0.19 ms per row before building
  the cache.
- Listen to the English and Hindi WAV files before any cap default changes.
