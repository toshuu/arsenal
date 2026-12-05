---
type: CODING
time: PENDING
summary: dec4-sprint1. Fix the P2 chunk handoff, measure 100% duty, and find the dominant step cost. N=1/16 pass; N=64+ fail on a 42 ms Mimi GPU wait. Step 2 (on-GPU two-stream overlap) is justified. GPU clean.
paths: Code/batch/p2_stream.py; Code/batch/server.py; Code/batch/job_classes.py; Code/deploy/modal_t4_sustained.py; solution-to-ask.md
related: FACT-0478; FACT-0479; FACT-0480; FACT-0481; FACT-0482; FACT-0483; 20261204-210357-RUN; 20261204-212518-RUN; 20261204-214159-RUN
commit: -
remote: -
branch: -
---

# dec4-sprint1: P2 handoff, 100% duty gates, and step breakdown

## Sprint result

- G1 (fast-first) and G2 (EOS + emit) were already won in the prior session.
- Old path at 100% duty fails badly. N=200: TTFA p95 1097 ms and 16387
  underrun frames. Host queueing, not GPU compute, is the limit.
- P2 handoff fixed: async per-row job completion, zero call-class batch window,
  next-chunk gate at last frame, one frame per WS message.
- P2 now passes at N=1 (TTFA 78 ms, 0 underruns, lead +15 ms) and at N=16 with
  prebuffer 120 ms (TTFA p95 176 ms, 0 underruns, lead +19 ms).
- P2 fails at N=64/128/160/200 at 100% duty. Step p95 is 94-115 ms against an
  80 ms frame budget. Underruns remain.

## Step breakdown (step 1 of the agreed plan)

- Per-step timers added for admit, Flow, Mimi host, prep, fade, idle, live
  mask, D2H, emit, and total.
- The per-step `torch.tensor(self.live, device='cuda')` cost 45 ms. Replaced
  with a persistent device mask. CPU churn passes after the change.
- The 42 ms then moved into the fade write. It is a wait on Mimi GPU work.
  Flow is 11.6 ms and Mimi host submit is 6 ms. Admission is 13.6-14.9 ms at
  N=128/160.
- Conclusion: on-GPU two-stream overlap is justified. Run Flow on the default
  stream and Mimi on a second stream, with CUDA events and one frame of
  lookahead. Do not retry CUDA Graph. It failed earlier on a sync inside
  `complete_kv`.

## Critical note

- The suggested `decomp --ns 64,128` command was rejected. `decomp` forces
  closed pacing and runs both paths, so it does not test the 100% duty ask.
  All measurements use `sustained --p2 1 --pacing always --always-think-s 0`.

## Next

1. Implement the one-frame on-GPU pipeline behind a flag. Check PCM parity.
2. Re-measure the step breakdown and underruns at N=64/128.
3. Repeat E3 at N=128/160/200 with prebuffer 120 ms.

GPU clean. No commit.
