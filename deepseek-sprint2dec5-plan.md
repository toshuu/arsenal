# DeepSeek sprint-2 plan (5 Dec 2026): capacity beyond the shipped 200

Status: PLAN ONLY. No code change, no GPU run, no commit, no push.
Scope: one T4. Single or split is frozen to single. No training assumed except
where a section is explicitly labelled as a training bet.
This file documents the capacity analysis and corrects two overstatements in the
first chat answer (CUDA graphs and 1x200 consolidation). Read the "Doubts
resolved" section before acting on anything below.

---

## 0. Doubts resolved (owner pushback, 5 Dec)

### D1. CUDA graphs were tried and failed. Why is this time different?

Partly different, and the first answer overstated it.

What failed on 1 Dec (`why-cuda-graph-failed.md`, FACT-0293/0294/0295/0297):
- Capture aborted in the **vendor** `pocket_tts/modules/attention.py::complete_kv`.
- `not torch.all(offset == offset.view(-1)[0])` is a D2H bool sync.
- `int(offset.view(-1)[0].item())` is a second D2H sync.
- The Python int then drives dynamic KV-cache slicing (not graphable).

What is genuinely different now:
- The production P2 path does **not** call the vendor `complete_kv`.
  `p2_runtime._p2_complete_kv` and `mimi_patch._append_and_get[_window]` replace
  it with tensor `index_put`/`gather`. They explicitly avoid `.item()`, `.max()`,
  `pad.any()`, and per-layer device sync.
- So the exact op that named the Dec-1 failure is gone from the step path.

What is still not proven (do not skip this):
- `p2_runtime` uses a **host-int `END`** (`set_end`) that changes every step as
  frames advance; the cache window grows. A captured graph needs a fixed window
  or one capture per END bucket. The comments also warn that a full `T_cap`
  window changes FP16 reduction order (the row-0 first-step divergence).
- `temperature=0.3` sampling in `_run_flow_lm_and_increment_step` needs
  graph-safe RNG. This was never checked.
- EOS `.tolist()`, slot free, and admission install still sync outside the graph.
- The earlier **Mimi-only** graph (P1-B) gave **no gain**: replay 25.7 ms vs
  eager 25.85 ms. Decode is GPU-bound, not launch-bound.
- The 49 ms sustained vs 36.3 ms fixed-live gap looks like **lock/stream-sync
  contention**, not launch overhead. `ARSENAL_ADM_DEFAULT_STREAM=1` cut hold
  underruns 7603 -> 597 with step p50 unchanged; the team read that as "sync,
  not launch count" (FACT-0511, `claude-update-dec5s1.md`). A CUDA graph cannot
  remove a lock wait.

Verdict for D1: a full-step graph is a **bounded probe, not a promised lever**.
Expect only the launch-bound slice (~2-5 ms). The primary work is removing the
per-step syncs and lock waits. Do not gate the sprint on graph success.

### D2. No action.

### D3. We tried 1x200, it failed, that is why we did 2x. Am I wrong?

You are right; the first answer was wrong to imply consolidation is a win.

Measured, same stack:

| Config | Step p50/p95 | TTFA first p50/p95 | Hold gaps (b)+(c) | fps | Source |
| --- | --- | --- | --- | --- | --- |
| 1x200 standby | 61.7 / 72.8 ms | 189.0 / 250.9 ms | 586 | 2731 | FACT-0511 |
| 2x100 + priority | 49.0 / 59.7 ms | 172.5 / 224.2 ms | 11 | 2773 | FACT-0514 |

2x100 dominates on every column. Two independent processes hide each other's
host stalls on the GPU: while process A is in Python, process B's kernels run.
That is a real architectural benefit, not just a workaround.

Decision: **2x100 is the ship default. Keep it.** A 1x200 experiment is allowed
only after the stall work, and only if it beats 2x100 on step p95, TTFA p95, and
gaps. It is not assumed.

### D4. Modal assigns the GPU; we cannot change GPU settings.

Correct. The app requests `gpu="T4"`; there is no host choice, and
`nvidia-smi -pl 70` returns Insufficient Permissions inside the container
(FACT-0511). Therefore:
- Drop clock locking, power-cap changes, and host picking.
- Drop CUDA MPS as a recommendation (not assumable on Modal).
- The only thermal lever left is to **reduce per-frame GPU work** (decode
  grouping, smaller decoder). Less work -> less power -> less throttle. Keep
  measuring hold clock (1323-1408 MHz vs ~1590 boost, FACT-0510) to know the
  throttle tax, but treat it as a constraint, not a knob.

### D5. Covered by D1-D4 and folded into the plan below.

---

## 1. Where the ceiling actually is

Capacity at 100% duty is a throughput number, not a live-row number:

```
sustainable_streams = aggregate_frames_per_second / 12.5
```

Measured anchors:

| Quantity | Value | Source |
| --- | --- | --- |
| Pure GPU at 200 live | 36.3 ms/step (flow 9.0 + Mimi 27.2) | FACT-0497 |
| Pure GPU at 256 live | 44.4 ms/step | FACT-0497 |
| Shipped sustained, 2x100 | 49.0 ms p50 / 59.7 p95 -> 2773 fps | FACT-0514 |
| Needed for 200 @ 100% duty | 2500 fps | definition |
| Needed for 400 @ 100% duty | 5000 fps | definition |

Implied ceilings:
- Pure GPU only: 200 / 0.0363 = ~5,500 fps = **~440 streams**.
- Shipped today: 2,773 fps = **~222 streams** (200 with ~12% headroom).
- Gap between shipped and pure GPU: **~2x**. That gap is host/sync, not compute.

Two distinct 2x jumps exist:
1. Close the 2,773 -> ~5,500 host gap (software).
2. Cut GPU work per frame (model/decoder).

Everything else is smaller than these two.

Mimi is **75% of GPU time** (27.2 of 36.3 ms). It is the dominant per-frame
cost and the target for the model-side levers.

---

## 2. Tier 1 - no training, highest ROI

Ordered by certainty, not by sexiness. D1/D3/D4 corrections applied.

### 1. Remove the remaining per-step host sync and lock waits (primary)

This is the most certain path to the 2,773 -> ~5,500 gap. Concrete items in
`Code/batch/p2_stream.py`:
- EOS read: `eos_list = is_eos.reshape(-1).tolist()` in `step()` (around the
  flow/Mimi split). Keep EOS on the device and free one step later, or make the
  read graph-safe. Async EOS as previously written regressed, so this needs a
  careful design, not a flag flip. **Measured 2026-12-06:** a main-thread
  pinned copy + event sync after the Mimi launch improved step p50 47.0 ->
  41.6 ms, but starved admission (`adm_cont_p50` 0.177 -> 52.8 ms) and failed
  TTFA (first p95 210.8 -> 430.1 ms); throughput was flat. Flop, reverted.
  Do not retry this shape; any retry needs a separate stream or an off-step
  harvest that does not block admission. Source:
  `.stageset/runs/20261206-004934-RUN.md`.
- Admission install churn: `_admit_worker_step` / `_install_range` copies inside
  the step. Batch and pre-stage; never let install block the step. **Measured
  2026-12-06:** a vectorized install behind `ARSENAL_ADM_INSTALL_VEC` (default
  off) passed CPU parity. The GPU A/B was inconclusive: clean control step
  46.4/55.9 ms; flag-on step 47.5/76.8 ms at a higher live count; `admit` fell
  2.14 -> 1.68 ms but variance was larger. The owner stopped the confirmation
  to save GPU; reverted. The `admit` bucket is only ~2 ms, so this lever is low
  ROI. Source: `.stageset/runs/20261206-010530-RUN.md`.
- Per-row Python loops in the emit path (`for slot in range(self.cap)`,
  `_try_standby`, `_free`, `on_chunk`). Vectorize; hand off once per step.
- `p2.set_end(end)` is computed with a Python loop over `cap` every step.
  Replace with a device-side or precomputed value.
- `_apply_fade`, `increment_steps`, `mimi_patch.installed(...)` context manager
  are per-step Python/launch overhead. Fold into the captured/vectorized path.

Gate: sustained step p50 approaches fixed-live GPU (36-38 ms at 200 live), and
frames/s >= 4,500. Report step p50/p95, GPU event p50/p95, and fps.

Next (CPU-only): emit Python loops, `set_end` loop, and fade/increment
overhead. The EOS and admission-install GPU attempts are both rejected; no GPU
without a new owner permission.

**Rejected Item 1 attempts — do not repeat as-is**

- **EOS overlap:** tried a pinned copy + event sync after the flow call,
  launched Mimi, then harvested the current-step EOS. The EOS bucket fell
  1.762 -> 0.052 ms and step p50 fell 47.021 -> 41.624 ms, but throughput
  stayed flat (2753.78 -> 2754.34 fps), `adm_cont_p50` rose 0.177 -> 52.828 ms,
  and TTFA first p95 rose 210.77 -> 430.10 ms. Cause: the main-thread
  sync/launch order starved admission. The earlier async-EOS shape also
  regressed (FACT-0514). Reopen only with a separate-stream or off-step
  harvest proven not to delay admission, plus owner GPU permission.
- **Vectorized admission install:** tried `ARSENAL_ADM_INSTALL_VEC` to batch
  prefix, Mimi-row, latent, and flag writes. CPU parity passed. GPU evidence
  was inconclusive: clean control step 46.361/55.871 ms with admit 2.142 ms;
  flag-on step 47.491/76.804 ms with admit 1.675 ms at a higher live count and
  worse underruns. Cause: the target bucket is only ~2 ms, smaller than
  run/live/clock variance, and confirmation stopped to save GPU. Reopen only
  if a new profile shows a materially larger admit bucket; do not spend GPU
  only to confirm ~0.5 ms.
- **Still open in Item 1:** emit Python loops, the `p2.set_end(end)` loop, and
  fade/increment overhead remain untested. Audit them on CPU first. Item 1 as
  a whole is not closed; only the two shapes above are rejected.

### 2. Decode grouping (2-4 frames per Mimi call) - PARKED / REJECTED AS-IS (measured, reverted)

Tried: grouped Mimi decode with K=2 and K=4 behind
`ARSENAL_P2_DECODE_GROUP`. Result: parity passed above the FP16 floor at
K=2/K=4 (52.84/52.66 dB vs 22.64 dB) when the ring was at least 281/313.
Isolated Mimi time per frame improved from 25.987 ms to 22.599/21.146 ms
(1.15x/1.23x), but the full 200-live step only moved 36.501 -> 35.605/35.525
ms/frame (about 2.5-2.8%). `standby=1` also disables grouping, so the lever
cannot run on the production standby path as built. The owner parked the
item and reverted the code. Evidence:
`.stageset/runs/20261206-001725-RUN.md`;
`.stageset/runs/20261206-002454-RUN.md`; FACT-0085.

Do not repeat this shape. Reopen only after Item 1 host work measurably
unblocks the step, with a standby-compatible design and a clear full-step
gain — not an isolated-Mimi gain alone.

Original estimate (superseded by measurement, not banked): Mimi -20 to -30%
-> step ~29-31 ms at 200 live -> ~6,500-6,900 fps -> ~500-550 streams.

Gate: audio parity (SNR at or above the FP16 production floor, no NaN), Mimi
GPU time lower per frame, step p95 lower at 200 live.

### 3. CUDA graph staged probe (conditional, bounded, not banked)

Because D1: the old blocker is gone, but the gain is uncertain. Do it as a
probe, cheapest first:
1. Capture only the flow transformer at fixed cap and a **fixed END bucket**.
   Verify parity and replay time vs eager.
2. If pass, capture the Mimi decode at fixed ring (`ARSENAL_MIMI_RING=272`).
   The P1-B result says expect little; stop if no gain.
3. If both pass, capture the whole step per cap bucket {100, 200, 256}. Keep a
   PyTorch fallback and a per-bucket guard.
4. Stop at the first failed gate; write the report; do not redesign the cache.

Hard rule: if the graph does not beat eager by a clear margin in a mini gate,
park it permanently and spend the time on item 1 instead.

### 4. Keep 2x100; 1x200 only as a conditional experiment

Per D3. Do not consolidate on principle. Re-test 1x200 only after item 1, and
only against the 2x100 baseline. If it does not win, keep 2x100.

### 5. Thermal: reduce work, do not try to tune the GPU

Per D4. No clock/power knobs. Use decode grouping (item 2) to cut power. Record
hold SM clock and power in every gate so the throttle tax is visible.

---

## 3. Tier 2 - big bets for "massive" capacity (training or deep engineering)

These are the only honest paths past ~450 on one T4, because after Tier 1 the
GPU and its thermal limit are the wall.

### 6. Multi-frame prediction head (K latents per flow step)

The flow step is nearly batch-flat (~9 ms at 200 live). If the head predicts
K=2-4 latents per step and Mimi decodes them grouped (item 2), steps per audio
second drop by ~K and throughput rises roughly with K until compute saturates.
Estimate [EST]: 1.7-2.5x. This is a retrain/distill of the flow head and needs a
naturalness gate. It is the single biggest capacity lever and it composes with
item 2.

### 7. Shrink the Mimi decoder (the real per-frame cost)

Distill SEANet (fewer channels/layers, or one transposed-conv vocoder), or train
a true 8 kHz head (halves the final upsample/conv stages). `ARSENAL_EMIT_DIV=3`
is bandwidth-only, as noted. This is the largest compute cut and is the decision
that unlocks ~600-800, but it is currently on the "no distillation" list. Treat
it as an explicit product decision, not a silent sprint task.

### 8. Lower codec frame rate (e.g. 12.5 -> 6.25 Hz) with retrained flow/Mimi

Halves steps per audio second at ~same per-step cost -> ~2x. Big training
project; only if the product accepts the change.

### 9. Audio/phrase cache for repeated content

Greetings, BPO scripts, fixed prompts. Near-zero TTFA and zero GPU on hits. For
real call workloads with high text repetition this is the **largest practical
multiplier** and it is already scoped as product work. It belongs in the
capacity plan, not only in TTFA.

---

## 4. Latency and "no gap at all" (residual, not capacity)

Strict think=0 still has ~11 gap frames at 200 (FACT-0514) and TTFA p95 273 ms
at 256 (FACT-0516). Both are first-frame/boundary scheduling, not compute.

- Sub-batch stepping (2x100 round-robin inside a 200 cap) halves max
  wait-to-step (~30 ms) -> the cleanest way to make 256 pass TTFA p95.
- Prefetch the next chunk at a lead threshold (1-2 s lead cap) instead of after
  `max_frames`. Realistic pacing already gives 0 gaps; make strict think=0
  match it.
- Keep prebuffer at 80 ms until step p95 < 60 ms, then consider 40 ms.
- Priority prefix stream is already kept (FACT-0514); keep it.

---

## 5. Do not spend more time on

- INT8: dynamic W8A8 SNR 12-15 dB; weight-only saves ~1-3 ms (FACT-0513).
- TensorRT: -4 to -6 ms step, stateful export blocked; not a capacity lever.
- Continuous batching with compaction: buys fairness/TTFA, not throughput; KV
  gather/scatter costs real time.
- More shards without fixing the host stalls: 3x100 allocates with the ring but
  TTFA/gaps fail (FACT-0515).
- `torch.compile` on the whole stateful decoder: `KeyError` (FACT-0494).
- CUDA MPS / clock locking on Modal: not available (D4).
- Decode grouping K=2/K=4 as-is: parity needs ring >= 281/313; full-step gain
  was only ~2.5-2.8% and `standby=1` disables grouping (Item 2 above).
- Main-thread EOS overlap and async-EOS shapes: the EOS bucket is ~1.8 ms,
  but overlap starved admission and failed TTFA; async EOS regressed
  step/underruns (FACT-0514, FACT-0517).
- Vectorized admission install to chase ~0.5 ms: the `admit` bucket is ~2 ms;
  the GPU pair was inconclusive/confounded and confirmation stopped for GPU
  budget (`.stageset/runs/20261206-010530-RUN.md`).

---

## 6. Honest ceiling on one T4

| Stack | Streams @ 100% duty | Confidence |
| --- | --- | --- |
| Shipped 2x100 today | ~200-222 | measured |
| Tier 1 remainder (emit/`set_end`/fade host work) | unmeasured | low-medium, must measure |
| Tier 1 + multi-frame head / decoder shrink | ~600-800+ | low-medium, training |
| Beyond | needs more/bigger GPUs | physics |

Decode grouping is excluded from the Tier 1 remainder estimate: it measured
only ~2.5-2.8% full-step gain and was parked (Item 2 above).

No scheduler fixes the T4's compute/thermal limit. Above ~800 the honest answer
is different hardware; the single-T4 target should stay at a defensible 200 with
margin, then 256-300 as a stretch.

---

## 7. Recommended next experiments, in order

1. CPU-only audit of the untested Item 1 remainder: emit Python loops,
   `p2.set_end(end)` loop, and fade/increment overhead. Do not rerun the
   rejected EOS-overlap or admission-install shapes. Any GPU gate needs owner
   permission and the full FACT-0514 metric set. Gate: sustained step p50
   approaches 36-38 ms at 200 live; fps >= 4,500.
2. Decode grouping: PARKED — do not rerun K=2/K=4 as-is. Reopen only under
   the Item 2 conditions above.
3. CUDA graph staged probe (flow only -> Mimi -> whole step), time-boxed. Gate:
   clear replay gain or park.
4. 1x200 re-test against 2x100, only after items 1-2. Gate: must beat 2x100.
5. Sub-batch stepping for TTFA p95 at 256. Gate: TTFA p95 <= 250 ms at 256.

Each item is opt-in behind an env flag, default off until its gate passes.
Write one run report per attempt and update `.stageset/facts.md` only after a
PASS report.

---

## 8. Evidence pointers

- Baseline and ceilings: FACT-0497, FACT-0510, FACT-0511, FACT-0514, FACT-0516.
- CUDA graph history: `why-cuda-graph-failed.md`, FACT-0293/0294/0295/0297.
- Host gap diagnosis: `claude-update-dec5s1.md` §2, FACT-0481/0482/0491/0492.
- Sharding result: FACT-0514; 1x200 result: FACT-0511.
- Decode grouping feasibility: `solution-to-ask.md` §3c/§4, V9.
- Rejected Item 1/2 attempts: FACT-0517, FACT-0518, FACT-0519; runs
  `20261206-001725-RUN`, `20261206-002454-RUN`, `20261206-004934-RUN`,
  `20261206-005540-RUN`, `20261206-010530-RUN`.
- INT8/TRT: FACT-0513, `why-cuda-graph-failed.md` §5.
- Code: `Code/batch/p2_stream.py` (`step`, `_admit_worker_step`, `_try_standby`,
  emit loops), `Code/batch/p2_runtime.py`, `Code/batch/mimi_patch.py`,
  `Code/deploy/modal_common.py`.
