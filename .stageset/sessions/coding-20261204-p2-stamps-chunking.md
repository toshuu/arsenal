---
type: CODING
time: 2026-12-04T02:34:00+05:30
summary: Fixed P2 stamp plumbing over IPC and in the split remote frontend, found that the split frontend never chunked text (cause of null adm_cont), added a chunked remote path with prefetch and one-job options, and measured N=16 P2 sustained; stamps now populate and continuation admission is measurable, but post-start underruns remain.
paths: Code/batch/server.py; .stageset/facts.md; .stageset/runs/20261204-023400-RUN.md; SUMMARY-FOR-CLAUDE.md
related: FACT-0449; FACT-0450; FACT-0451; FACT-0452; 20261204-023400-RUN
commit: -
remote: -
branch: -
---

# 4 Dec 2026: P2 stamp plumbing and remote chunking

## Steps 5/6 closed

- Merge IPC `result.timing` into `job.t` after `await job.future`.
- Root cause of null `adm_cont`: the split frontend sent one whole-text job
  capped at 24 frames. It never chunked. It also sent no `chunk_timing`.
- Add `chunk_timing` and blob stamps to the old remote branch.
- Add chunked remote branch: first chunk at 24 frames, continuations by
  `split_call_text`. Flags: `ARSENAL_REMOTE_PREFETCH` default 0,
  `ARSENAL_P2_TURN` default 0.

## GPU cells, N=16, P=500, P2, voice v1

| Cell | ttfa p50/p95 | first p50 | steady p50 | adm_cont p50/p95 | late frames |
|---|---|---|---|---|---|
| chunk, no prefetch | 680.6/1341.1 | 538.6 | 819.9 | 403.5/2694.0 | 950 |
| chunk, prefetch 1 | 674.5/1471.9 | 526.4 | 1040.7 | 2678.4/4145.7 | 805 |
| one job per turn | 1475.0/3897.7 | 601.3 | 2834.8 | - | 17 |

Stamps: `stamp_samples` 74-96; `adm_cont_stream_n=48`. First audio is good.
Continuation admission p95 and per-turn slot cost set the tail. This cell does
not pass Tier A.

## End state

GPU clean: all apps stopped, no active containers. Run
`.stageset/runs/20261204-023400-RUN.md`. Facts 0449-0452.
