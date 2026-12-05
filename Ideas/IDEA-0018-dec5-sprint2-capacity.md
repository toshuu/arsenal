---
id: IDEA-0018
title: dec5-sprint2 - capacity beyond 200 on one T4
status: DECIDED
priority: P1
created_at: "2026-12-05T18:55:28+05:30"
updated_at: "2026-12-06T01:19:28+05:30"
created_in: .stageset/sessions/ideation-dec5-sprint2-plan.md
updated_in: .stageset/sessions/maintenance-20261206-rejected-items-lessons.md
related_ideas: [IDEA-0017]
related_skeletons: []
---

# IDEA-0018: dec5-sprint2 - capacity beyond 200 on one T4

Status: DECIDED (plan only). Owner decisions recorded 5 Dec 2026. No execution yet.

## 1. Aim

Find the true concurrent-stream ceiling on one T4 with the dec5-sprint1 best config, and only then decide if compute/memory work is justified. Sprint 1 proved 200 ramped streams fit compute (fixed-live GPU 36.3 ms at cap=200) but fail strict synthetic gates by small margins (TTFA p95 250.9 ms, 11-586 boundary frames depending on config). Sprint 2 tests sharded capacity above 200. It does not change the base serving stack unless a step below proves a gain.

## 2. Frozen constraints (owner decisions)

| Item | Decision |
| --- | --- |
| GPU | Single T4 only. No split. No MPS assumption. |
| Distillation / smaller decoder | No (currently). |
| 8 kHz | Switchable decimation only (`ARSENAL_EMIT_DIV=3`, shipped in sprint 1, default off). True 8 kHz head needs training: out of scope. Decimation does not raise capacity. |
| Phrase/template cache (BPO) | No. |
| TensorRT / INT8 | Conditional spike only (step 3 below), never assumed. |
| Memory shrink | Deferred (step 4). Build only if step budget passes but VRAM blocks. |
| Soak 3x10 min | Optional ship confirmation only. Not a sprint gate. |
| Commit / push | No push. Commit only on explicit owner request. |

## 3. Starting point (sprint 1 evidence, cited by config)

- 1x200 adm-default + standby: step p50/p95 61.7/72.8 ms, TTFA first p95 250.9 ms, hold underruns 597 ((b)+(c) 586).
- 2x100 sharding (+priority): step p50/p95 49.0/59.7 ms, TTFA first p50/p95 172.5/224.2 ms, hold underruns 11 ((b)+(c) 11). Best measured.
- 2x100 realistic pacing (think 0.3 s, prebuffer 200 ms): hold underruns 0, TTFA first p95 219.2 ms, fill-to-playable p50 284.1 ms.
- 1x256 full-text: step p50/p95 64.0/82.2 ms FAIL, TTFA first p95 294.9 ms FAIL. (Single worker; sharded 256 untested.)
- 1x320: VRAM OOM at P2 init (14.40 GiB used). State layout: Mimi cache 3136 slots, flow tcap 512.
- Fixed-live GPU at 200 live: cap=200 total 36.3 ms p50; cap=256 total 44.4 ms p50.

## 4. Plan (in order; stop at the first failed gate)

### Step 1 - Ceiling sweep (measure, no new features)

Runs (one mini gate each, ramp 15-25/s, duration 40 s, hold-window metrics):

1. 2x112 (workers=2, cap=112 each, total 224)
2. 2x128 (workers=2, cap=128 each, total 256)

Report per run: step p50/p95, GPU total p50/p95, TTFA first p50/p95, frames/s (hold), duty (hold, capped), underruns by type (a)/(b)/(c), VRAM per worker process, SM clock/power (hold), errors.

Gate per size: step p95 < 80 ms AND TTFA first p95 <= 250 ms AND hold (b)+(c) reported (not required zero at this stage; trend matters).

- If 2x128 passes both: capacity is at least 256. Go to step 2 only if a product need >256 is stated.
- If 2x128 fails by <= 10 ms on step p95: step 3 (compute spike) is justified.
- If 2x128 fails badly (> 15 ms over): ceiling is 200-224. Stop. Ship sprint-1 config; do not build step 3/4.

### Step 2 - 3x100 probe (only if step 1 passes)

One mini gate: workers=3, cap=100 each (300 total), same metrics. Purpose: test whether a third process fills remaining host idle time or only adds context-switch overhead. Keep only if frames/s improves >= 10% over 2x100 at equal N=200 control... (control is the sprint-1 sharded gate; compare step p95/TTFA at matched offered load 200 first, then 300 only if 200 holds).

### Step 3 - TRT/INT8 spike (conditional, time-boxed)

Entry condition: step 1 shows 256 failing step p95 by <= 10 ms (i.e., a compute cut can plausibly flip it).

Spike scope (one diagnostic container, fail fast):
1. Attempt stateful ONNX export of the Mimi decoder only (PocketTTS.cpp-style explicit state). If export needs the same guards that failed before, stop and record BLOCKED.
2. If export succeeds: build FP16 TRT engine for the conv stack piece; measure decode time vs eager at cap=200 shapes; parity SNR >= 50 dB required.
3. INT8 (dynamic or calibrated): only if FP16 TRT already shows >= 10% gain. CPU parity first (free) using the FACT-0513 method; GPU timing second.
4. Keep criteria: >= 10% step-time gain in a mini gate AND parity SNR >= 50 dB AND no TTFA/gap regression. Otherwise park permanently.

Expected gain if it works: -4 to -6 ms step (conv stack share). It does not fix TTFA or boundary gaps by itself.

### Step 4 - Memory shrink (conditional on step 1-3)

Entry condition: a passing size (>256) OOMs at allocation, or 3x100 is chosen and VRAM is tight.

Work:
- Mimi ring buffer: store only the attention window (~265 slots at context 250 + 16 subframes) instead of 3136-slot cache. Window patch already gathers the window; ring index math must preserve absolute RoPE positions logically.
- Flow tcap sized to real need (voice prefix + longest text tokens + grace frames, measured; 512 -> ~320 only with a hard length check and fallback error, never silent truncation).
- Gate: VRAM per process at cap=256/288/320 reported; parity vs current build (SNR/corr on the listening pairs method); mini gate at the target N.

### Step 5 - Ship confirmation (optional, owner budget call)

- Real-pacing run (think 0.3 s, prebuffer 200 ms) on the final config: expect (b)+(c) == 0.
- Optional soak 3x10 min only if a production ship date is set. Not a sprint gate.

## 5. Explicit non-goals

- No distillation, no trained 8 kHz head, no phrase cache, no MPS work, no buffer sweep, no router/failover build, no commit/push without explicit request.
- No capacity claim above the last measured passing size. TTFA definition (first frame at client) and fill-to-playable are reported separately; neither is hidden in a single number.

## 6. Evidence pointers

- Sprint 1 handoff: `.stageset/sessions/maintenance-dec5-sprint1-final-handoff.md`
- Capacity facts: FACT-0495 to FACT-0514 in `.stageset/facts.md`
- Key runs: `20261205-150406` (standby 1x200), `20261205-181900` (2x100), `20261205-182113` (2x100+priority), `20261205-182340` (realistic pacing), `20261205-170611` (256/320 sweep), `20261205-141839` (fixed-live)

## 7. Outcome (5 Dec 2026, final)

Status: IMPLEMENTATION DONE. CAPACITY VERDICT BELOW. STRICT THINK=0 GATE STILL FAILS by 11 frames; realistic pacing passes with zero gaps.

Sweep results (think=0, prebuffer 80 ms, ramped, hold window):
- 2x100 (200): step 49.0/59.7 ms, TTFA first 172.5/224.2 ms, hold gap (b)+(c) 11 frames. Best synthetic config.
- 2x112 (224): step 50.7/60.5 ms, TTFA first 191.0/238.4 ms, hold gap 53 frames. Passes step+TTFA lines.
- 2x128 (256): step 54.4/64.0 ms passes, TTFA first p95 273.3 ms FAIL, hold gap 24 frames.
- 3x100 (300) with Mimi ring: allocates (6.7 GB total vs OOM before), step p50/p95 63.5/76.9 ms passes, TTFA first p95 370.1 ms FAIL, hold gap 4777 frames.

Ship config (defaults on in `common_env`): 2 workers x cap=100, priority prefix stream, standby, Mimi ring 272, resnet-block compile, EOS grace 12, GC off, window/batch-emit/fade-mask/fast-first/sender thread, frame group 1, cohort 80/16, K=16.

Rejected after measurement: async EOS (step p95 84.0 ms, underruns 30793), fast lane (fixed rerun: step p95 124.4 ms, underruns 51598; TTFA p50 improved to 144.3 ms but p95 worsened to 408.6 ms), client pre-send 0.1 s (hold gaps 42 vs 11 baseline), client pre-send 0.35 s (regressed earlier), voice cache (no gain), first-priority lane at 1x200 (neutral), INT8 dynamic (SNR 12-15 dB), channels_last/cudnn (no gain), whole-decoder compile (state-key error), flow FF compile (slower).

TRT never tested: entry condition (256 failing step by <=10 ms) not met under sharding (256 passes step, fails TTFA). Memory shrink shipped as Mimi ring only; flow tcap stayed 512 (shrinking it risks silent truncation on long chunks).

Evidence: FACT-0512 to FACT-0516. Handoff: `.stageset/sessions/maintenance-dec5-sprint2-final-handoff.md`.

## 8. Post-outcome rejected attempts (6 Dec 2026)

Do not repeat these shapes as-is. Consolidated record: FACT-0519 and
`.stageset/sessions/maintenance-20261206-rejected-items-lessons.md`.

- **Tier 1 Item 2 — decode grouping K=2/K=4:** parity passed above the FP16
  floor (52.84/52.66 dB vs 22.64 dB) with ring >= 281/313. Isolated Mimi time
  per frame improved 25.987 -> 22.599/21.146 ms (1.15x/1.23x), but the full
  200-live step only improved 36.501 -> 35.605/35.525 ms/frame (~2.5-2.8%).
  `standby=1` disables grouping. Parked and reverted. Reopen only after Item 1
  host work measurably unblocks the step, with a standby-compatible design and
  a clear full-step gain. Evidence: `20261206-001725-RUN`,
  `20261206-002454-RUN`.
- **Tier 1 Item 1 — EOS overlap:** pinned copy + event sync after flow,
  current-step harvest. EOS bucket fell 1.762 -> 0.052 ms, but throughput was
  flat (2753.78 -> 2754.34 fps), `adm_cont_p50` rose 0.177 -> 52.828 ms, and
  TTFA first p95 rose 210.77 -> 430.10 ms. Rejected and reverted. The earlier
  async-EOS shape also regressed (FACT-0514). Reopen only with a
  separate-stream or off-step harvest proven not to delay admission. Evidence:
  FACT-0517; `20261206-004934-RUN`.
- **Tier 1 Item 1 — vectorized admission install:** CPU parity passed. GPU
  pair was inconclusive: clean control step 46.361/55.871 ms, admit 2.142 ms;
  flag-on step 47.491/76.804 ms, admit 1.675 ms at higher live count, with
  worse underruns. The bucket is only ~2 ms and confirmation stopped to save
  GPU. Rejected as low ROI and reverted. Reopen only if a new profile shows a
  materially larger admit bucket. Evidence: FACT-0518;
  `20261206-005540-RUN`; `20261206-010530-RUN`.
- **Item 1 remainder:** emit Python loops, `p2.set_end(end)` loop, and
  fade/increment overhead are still untested. Item 1 as a whole is not closed.
  Audit on CPU first; no GPU without owner permission.
