# RUN 2026-12-03 14:37 UTC: P2 continuous batching — runtime + probe + first T4 numbers

Status: **P2 core works and is numerically sound; serving is not wired yet.**
The persistent slot loop exists as a probe engine (`Code/batch/p2_stream.py`)
and a default-OFF flag is not yet added to `server.py`. No production code
path changed.

Containers (all stopped, 0 tasks):
- `ap-AB97grvVwiuShSrXQ73p35` — parity attempt 1, failed on blanket `.half()`.
- `ap-3TFcZJ30gWDCKIBzZMlMyh` — parity attempt 2, same fp16 dtype failure.
- `ap-90AergDfTmo4fLl4ElswIa` — Poisson bench, T4 FP16.
- `ap-9e3uWKvggsQroGnAY0GZUB` — closed (steady) bench, T4 FP16.

## What was built

- `Code/batch/p2_runtime.py` — exact-mode attention monkeypatch: per-row cursor
  write in `complete_kv`, fixed cache, per-row RoPE offset, `pad=0` live /
  `pad=T_cap` idle, dynamic window `end=max(offset)+t`. Helpers: `init_slot_state`,
  `copy_prefix`, `free_slot`, `shift`, `span`, `install`/`uninstall`.
- `Code/experiments/p2_slots_probe.py` — CPU parity harness, gates (a)/(b)/(c),
  `--gate-a`, `--cancel`, `--shift`, `--strict`.
- `Code/batch/p2_stream.py` — `P2Stream`: fixed S slots, step-boundary `add()`,
  idle slots masked, per-slot Mimi. Serve-style prefix (voice state + text
  embeddings as `audio_conditioning`), not token-id ingestion.
- `Code/experiments/p2_stream_smoke.py` — 2-request CPU smoke, PASS.
- `Code/experiments/p2_stream_bench.py` — Poisson and closed bench; `--fp16`
  uses production `enable_fp16_backbone(model, mimi_fp16=True)`.
- `Code/deploy/modal_p2.py` — `parity()` and `bench()` functions (T4).

## Parity (CPU FP32, voice `english_indian_accent_fullref.wav`, vlen 116)

| Case | latent max | int16 PCM max |
|---|---|---|
| single row, admit 0, 1/3/6 frames | 0.0 | 0 |
| single row, admit 150, 6 frames | 0.0 | 0 |
| two identical rows (B=2) | 1.7e-05 | 1 LSB |
| mixed lengths, admit 0/1/17/63 | 3.6e-06..2.6e-05 | 1 LSB |
| gate (a): admitted vs idle neighbour, same S | — | 0 |
| cancel neighbour | — | 1 LSB, cancelled row skipped |
| shift | runs, no NaN | diff grows if keys dropped |

Exact finding: `pcm_max_abs == 0` fails at B>=2 by exactly 1 LSB. Two
identical rows show the identical nonzero diff, so this is batch-GEMM native,
not an index bug. Gate amended: (a) same-batch admitted-vs-idle int16 diff 0,
(b) solo-vs-admitted <=1.

FP16 parity is **not** independently proven. A blanket `model.half()` breaks
`flow_lm.input_linear`; the production path is `enable_fp16_backbone`. The
bench uses it without dtype errors.

## T4 FP16 bench

Poisson, rate 8/s, n=128, frames=48, max frames 48:

| cap | wall s | peak live | first audio | step p50 | step p95 | TTFA p50 | TTFA p95 | TTFA max |
|---|---|---|---|---|---|---|---|---|
| 128 | 15.04 | 16 | 128/128 | 23.6 | 43.6 | 118.3 | 176.0 | 277.6 |
| 256 | 14.98 | 16 | 128/128 | 28.7 | 47.6 | 128.1 | 195.1 | 393.0 |

Closed (all S live at once), steps=60, no refill, steady window skips 5:

| cap | real steps | step p50 | step p95 | step max | over 80 ms frac | frames/s |
|---|---|---|---|---|---|---|
| 128 | 60 | 13.95 | 686.06 | 694.2 | 0.20 | 472 |
| 256 | 16 (EOS) | 23.10 | 1340.67 | 1340.7 | 0.27 | 402 |

Interpretation: the flow step itself is fast (median 14 ms at 128 live, 23 ms at
256 live, both under the 80 ms frame budget). The **tall spikes are the per-slot
Mimi decode** in `P2Stream` (each slot decodes its own 4-frame group), not the
flow step. This is the known P2b item: Mimi decode must be batched across slots.
Until then, closed-load p95 is not realtime.

The closed cap=256 cell stopped after 16 real steps because a short text pool
hit EOS at ~16 frames; `steps=60` then ran 44 empty steps. Treat its p50/p95 as
a ~16-step sample, not a 60-step sustained run.

## P2b update (2026-12-03 14:44 UTC)

Batched Mimi decode is in: one `decode_from_latent` per step over all S slots
at T=1, per-row cursor/RoPE, idle masked, vectorized idle-offset reset. CPU
batched-vs-solo int16 diff = 1 LSB. Closed all-S on T4 FP16 (container
`ap-cPazCu2GkRt3rUSQM6nnwY`):

| S | live | steps | step p50 | step p95 | max | over 80 ms | flow p50 | Mimi p50 | frames/s |
|---|---|---|---|---|---|---|---|---|---|
| 128 | 128 | 60 | 30.2 | 32.9 | 54.2 | 0 | 11.3 | 7.2 | 2123 |
| 256 | 256 | 60 | 57.9 | 62.3 | 137.5 | 1.8% | 19.0 | 12.3 | 2157 |

Gate passes: steady step p95 <= 80 ms at both S. The old per-slot Mimi spikes
(686 / 1340 ms) are gone.

## What is not done

- `P2Stream` is not connected to `BatchedStream`/`BatchWorker`/IPC. No live
  request queue feeds it; `server.py` and `ipc.py` are unchanged.
- No `ARSENAL_P2` flag exists; nothing is default-ON. Flipping it is a later,
  separate change after the loop is wired and tested.
- Batched Mimi decode across slots (P2b) is not implemented; this is why the
  closed p95 spikes.
- `shift` in exact mode is a no-op (live pad is always 0). Full-context flow-LM
  with `T_cap=512` allows ~31 s per turn (prefix 116 + ~390 frames). Longer
  turns need a truncation policy that is lossy.
- No 10-minute soak yet. No FP16 solo-vs-admitted parity number.
- No A/B of 1W S=256 vs 2W S=128; only single-process cap sweeps.

## Next

1. Batch Mimi decode over live slots in `P2Stream`; re-run closed 128/256 and
   require steady p95 <= 80 ms.
2. Add `arsenal_p2` request source + `ARSENAL_P2=1` flag (default OFF) so the
   worker can hand new requests to `P2Stream` at step boundaries.
3. Run gate (a)/(b) inside the integration under production FP16, report
   `pcm_max_abs`.
4. Then the 1W S=256 vs 2W S=128 A/B and the 10-minute soak.
