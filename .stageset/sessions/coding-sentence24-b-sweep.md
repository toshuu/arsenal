---
type: CODING
time: "2026-11-30T06:49:07+00:00"
summary: Pin sentence first chunk to 24 frames, set StageSet formation, and recover the Modal sentence-tier B targets.
paths: Code/batch/server.py; Code/deploy/modal_app.py; .stageset/runs/20261130-121908-RUN.md; .stageset/facts.md
related: IDEA-0008; FACT-0231; 20261130-121908-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use `sentence` as the default mode.
- Pin the sentence first chunk to 24 frames. Split the first sentence text so no
  words are lost.
- Use the StageSet formation values in `common_env`: quiet 50 ms, hard cap
  300 ms, grace 20 ms, sub-batch 640.

## Outcomes

- Modal T4 B sweep passed with 0 errors. B=192 median p95 216.54 ms and B=224
  240.53 ms. This beats the 23 Nov sentence tier.
- Max B under 300 ms is 256. Max B under 350 ms is 320.

## Follow-up

- Get owner approval before the stability and worst-case tail work.
- Deploy the serving app only after owner approval.
