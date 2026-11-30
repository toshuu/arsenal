# Modal sentence-tier 24-frame probe - 30 Nov 2026

## Goal

Test one single case against the 200 ms TTFA gate with settings comparable to the StageSet records: conditioned profile v1, pre-established WebSocket clients, first-sound clock, sentence tier, 24-frame first chunk.

## Result

**FAIL.** The 200 ms gate was not met.

| Field | Value |
| --- | --- |
| Mode | `sentence` |
| First chunk cap | 24 frames |
| Voice | conditioned profile `v1` |
| Batch | B=128 |
| Connections | 128, all opened and started before the barrier |
| Repeats | 2 warmups + 4 measured |
| Rows | 768 |
| Errors | 0 |
| Connect failures | 0 |
| Client p50-of-p50 | 704.41 ms |
| Client median p95 | 720.15 ms |
| Client worst p95 | 746.19 ms |
| Server `call_first_ms` p95 | 652.03 ms |
| Server `call_first_wait_ms` p95 | 567.86 ms |

## Interpretation

The dominant cost is queue wait, not model compute. Server `call_first_wait_ms`
p95 is 567.86 ms. The model `call_first_ms` p95 is 652.03 ms. Both are far above
the 200 ms gate.

This does not match the local StageSet figures under 200 ms. Those used a
different server host, CPU placement, and batch formation settings. The local
final table with conditioned v1 gave B=128 at 200 ms on the latency tier
(`FACT-0170`) and B=128 at 200 ms on the sentence tier with about 40 frames
(`FACT-0159`).

## GPU cleanup

The dev app stopped when the function returned. Five polls after the run showed
zero tasks on all apps. No GPU stayed active.

## Controlled A/B

Same Modal host, same B=128, same profile `v1`, same sentence tier, same
24-frame first chunk. Only the formation settings changed.

| Case | Quiet | Hard cap | Grace | Pinning | Worst p95 | Call-first wait p95 | Batch p50 | Gate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| First run | 3 ms | 40 ms | 10 ms | server 0-3, client 4-7 | 746.19 ms | 567.86 ms | not recorded | FAIL |
| StageSet formation | 50 ms | 300 ms | 20 ms | server 0-3, client 4-7 | 169.77 ms | 40.36 ms | 128 | PASS |
| StageSet formation + local pinning | 50 ms | 300 ms | 20 ms | server 0-2, client 3 | 198.78 ms | 40.40 ms | 128 | PASS |

## Cause

The difference is batch formation. With pinning held fixed, changing only the
formation settings moved worst p95 from 746.19 ms to 169.77 ms and wait p95
from 567.86 ms to 40.36 ms. The model and GPU did not change.

The original settings cut the 128-client burst early: quiet 3 ms, hard cap
40 ms, grace 10 ms. The StageSet settings wait longer for the active set:
quiet 50 ms, hard cap 300 ms, grace 20 ms. The StageSet run formed one batch
of 128. The original run did not record batch size.

## Next step

Use the StageSet quiet formation settings for this tier. The current
`common_env` still has quiet 3 ms, hard cap 40 ms, and grace 10 ms. Production
will show the same tail unless those values change.
