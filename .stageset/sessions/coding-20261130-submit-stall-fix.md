---
type: CODING
time: "2026-11-30T18:45:00+05:30"
summary: Find and fix the T4 WS submit stall, add prep timers and container diagnostics, and record the remaining high-B gap.
paths: Code/batch/server.py; Code/deploy/modal_app.py; .stageset/runs/20261130-183955-RUN.md; .stageset/facts.md
related: IDEA-0016; FACT-0240; FACT-0241; FACT-0242; FACT-0243; FACT-0244; 20261130-183955-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use the IDEA-0016 suggested settings as the reference for all probes.
- Probes use `modal run` and upload the current `Code/` directory. They do not
  use the deployed serving app.
- Keep production formation unchanged. The 170 ms hard cap is a probe result,
  not an approved production change.

## Outcomes

- Added WS prep timers and container diagnostics to the probe.
- Found the submit stall in `_text_chunks`: 333-389 ms under 64 chunk threads.
- Skipped `_text_chunks` for `first_only` sentence requests. The first chunk
  now uses word counting only. `text_to_submit` fell below 1 ms.
- With quiet 50 / hard 170 / grace 20, B=64 was 132.66 ms, B=96 was 182.00 ms,
  and B=128 was 265.82 ms. All rows had 0 errors.
- B=256 still split into batches near 110-160 rows. p50 was 392.42 ms and
  median p95 1405.89 ms. The morning 290.66 ms result was not reproduced.
- GPU clock lock was denied. Fresh containers had 14, 21, or 24 CPUs.
- Local suite passes at 333 tests.
- All Modal apps were stopped and polled: 0 ephemeral apps, 0 tasks.

## Hypotheses checked

- Stale Modal system: refuted for code; `server_sha` matched local code.
  Package versions are newer than the morning, but no morning record exists.
- Hardening mismatch: partially confirmed. The tokenizer path and the 300 ms
  hard cap both add delay. Formation code itself is unchanged from Nov 26.
- Suggested settings: not the root cause. The morning run used the same
  settings. Hard cap 170 improves low B but does not fix high B.

## Follow-up

- Get owner approval before changing production hard cap from 300 to 170 ms.
- Decide whether to keep the first-only chunk shortcut in production.
- If the morning numbers are required, retest on a dedicated T4 host with
  recorded CPU count, GPU clock, and package versions.
