---
type: CODING
time: PENDING
summary: Finished items 2-7. Async countdown and Mimi host offsets give -7 to -20 percent step ms with parity 0.0. WS chunk prefetch is on. cuDNN bucket policy is in. Least-loaded routing is in, but the N=16 remote stream test is blocked.
paths: HANDOFF-2DEC-ITEMS-2-7.md; Code/batch/batched_stream.py; Code/batch/server.py; Code/batch/ipc.py; Code/batch/cudnn_policy.py; Code/tools/kaggle_t4_p234.py; Code/tools/kaggle_t4_p5_prefetch.py; Code/tools/kaggle_t4_p6_routing.py; Code/tools/kaggle_t4_p6_route_unit.py; Code/tools/kaggle_t4_p7_buckets.py; .stageset/facts.md; 2-dec-interruption.md
related: 20261202-164814-RUN; 20261202-164814-RUN-02; 20261202-164815-RUN; 20261202-164815-RUN-02; FACT-0323; FACT-0324; FACT-0325; FACT-0326; FACT-0327
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the single-buffer pinned sink (B) for the server. The extra sender
  thread is a win only at B64/96 on 4 vCPU.
- Keep `countdown_async` as an opt-in `BatchedStream` option. It is parity
  exact and faster at every tested batch size.
- Keep WS chunk prefetch on by default. It lowers send gaps and 200 ms
  underruns at N=8/24/32.
- Keep the cuDNN bucket gate on. Prewarm of 24 shapes removes the cold spikes.
- Keep least-loaded routing on for more than one worker socket, with
  `ARSENAL_WORKER_ROUTE=fair` as the rollback.

## Outcomes

- Item 2: `PipeSink` probe, parity 0.0, B64/96 wins, B256 loss.
- Item 3: `countdown_async` plus Mimi host KV offset. Step ms at B64/96/128/160/192/256:
  47.35/51.56/61.25/68.61/80.25/103.26. RTF 0.592 to 1.291.
- Item 4: max rows at RTF<=0.7 is about 111, at RTF<=1.0 about 191.
- Item 5: WS prefetch A/B, 0 errors, send gaps down 10 to 32 percent.
- Item 6: router unit check PASS. N=16 remote stream test BLOCKED.
- Item 7: bucket prewarm gives +0.36/+0.11/-0.56 percent cold spike at
  B96/160/224.

## Follow-up

- Debug the remote front-end text path at N=16. A single stream works.
- Wire the 24-shape cuDNN prewarm into `TTSEngine.load` if the boot cost is
  accepted.
- Decide whether `countdown_async` becomes the server default.
