# RUN 20261204-215743 / 220106 / 220826 / 2209xx: step-cut attempts

Status: FAIL for all three variants. Three GPU paths were tried after the
step breakdown. None reaches the 200-stream gate. GPU clean.

## Goal

Cut the ~42 ms Mimi GPU wait that dominates the serving step.

## Variants

1. `ARSENAL_P2_PIPELINE=1`: Flow on the default stream, Mimi on a second
   stream, one frame of lookahead, CUDA event handoff.
2. `ARSENAL_P2_MIMI_COMPACT=1`: gather live rows into a compact Mimi state,
   decode only live rows, scatter back.
3. `ARSENAL_P2_MIMI_PREFIX=1`: zero-copy narrow of the full Mimi state when
   live slots are exactly `0..n-1`, else the full decode.

All variants are flag-gated and default off.

## Commands

```
python -m modal run Code/deploy/modal_t4_sustained.py::sustained \
  --ns 16,64,128 --prebuffers 120 --duration-s 12 \
  --frontends 1 --workers 1 --max-frames 24 --voice v1 \
  --fast-first 1 --p2 1 --p2-pipeline 1 \
  --pacing always --always-think-s 0
```

Same form with `--p2-mimi-compact 1` (N=16/64/128/200) and
`--p2-mimi-prefix 1` (N=64/128/200).

## Observed output

### Pipeline

| N | TTFA p50/p95 | underruns | step p50/p95 | D2H p50 |
| --- | --- | --- | --- | --- |
| 16 | 224.1/244.1 | 3 | 65.7/80.7 | 46.2 |
| 64 | 235.9/539.8 | 3091 | 66.8/90.3 | 45.7 |

The overlap cuts step p50 by about 8 ms, but the Mimi wait moves into D2H.
TTFA grows by about 100 ms because audio is delayed one frame. N=16 regresses
from 0 underruns to 3. Not a gate win.

### Compaction

| N | result |
| --- | --- |
| 16 | step 24.3 ms, but TTFA p95 510.9 ms and 47 underruns |
| 64 | 64 timeouts; worker error `CUDA out of memory` (392 MiB, then 3.06 GiB) |
| 128 | 128 timeouts |

A preallocated compact state still OOMs; lazy Mimi state keys caused a
`KeyError` in the first attempt and were handled, but memory stayed the limit.

### Zero-copy prefix

| N | TTFA p50/p95 | underruns | step p50/p95 |
| --- | --- | --- | --- |
| 64 | 311.3/1022.2 | 2890 | 64.9/177.3 |
| 128 | 188.7/1456.8 | 15589 | 67.4/167.1 |
| 200 | 225.3/2721.3 | 19591 | 69.0/196.1 |

No errors, but the step tail is worse and TTFA p95 grows sharply. Live slots
are not a contiguous prefix for most steps, so the fast path rarely fires.

## Facts

- Two-stream overlap hides only a small part of the Mimi wait. The wait
  reappears in D2H. It also adds one frame of TTFA. Do not enable it.
- Full-row compaction cuts step p50 at N=16, but OOMs at N=64 on a T4. Do not
  enable it.
- The zero-copy prefix rarely fires and makes the tail worse. Do not enable it.
- The best P2 form remains the handoff fix plus frame group 1 and prebuffer
  120 ms from run 20261204-212518: PASS at N=1 and N=16, FAIL at N=64+.

## Guesses

- The remaining lever is a cheaper Mimi decoder (TensorRT / ONNX CUDA Graph /
  8 kHz head), or a lower live-row cap with explicit run-ahead. Not measured.

## Assumptions checked

- All flags reach the worker. Env audit and stage timings confirm them.
- CPU churn passes for each variant before the GPU run.

## Actions tried

- Three GPU containers, each stopped and verified empty. No container left.

## Open question for planner

- Choose between a Mimi backend rewrite and a lower live cap. The current
  step cannot hold 200 streams at 100% duty on one T4.

## Result

FAIL. No GPU left running.
