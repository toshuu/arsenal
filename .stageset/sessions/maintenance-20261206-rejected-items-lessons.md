---
type: MAINTENANCE
time: 2026-12-06T01:19:28+05:30
summary: Consolidated the rejected Tier 1 Item 1 and Item 2 attempts, measured outcomes, failure causes, and reopen conditions so the same shapes are not repeated.
paths: deepseek-sprint2dec5-plan.md; Ideas/IDEA-0018-dec5-sprint2-capacity.md; .stageset/facts.md
related: IDEA-0018; FACT-0517; FACT-0518; FACT-0519; 20261206-001725-RUN; 20261206-002454-RUN; 20261206-004934-RUN; 20261206-005540-RUN; 20261206-010530-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Park Tier 1 Item 2 decode grouping as rejected as-is. Do not rerun K=2/K=4
  unless Item 1 host work measurably unblocks the step, the design works with
  standby, and the full step shows a clear gain.
- Reject the tested Item 1 EOS shapes. Do not repeat main-thread EOS overlap
  or async EOS. Any future EOS work needs a separate-stream or off-step
  harvest that is proven not to delay admission.
- Reject vectorized admission install as low ROI for now. Do not spend GPU
  only to confirm about 0.5 ms in a ~2 ms bucket.
- Keep Item 1 open only for the untested remainder: emit Python loops,
  `p2.set_end(end)` loop, and fade/increment overhead. Audit on CPU first.
- Use no GPU for this documentation work. Use no GPU for the next audit
  without owner permission.

## Outcomes

- Item 2: K=2/K=4 parity passed at ring 281/313 (52.84/52.66 dB vs 22.64 dB
  floor). Isolated Mimi time per frame improved 25.987 -> 22.599/21.146 ms
  (1.15x/1.23x). Full 200-live step only improved 36.501 -> 35.605/35.525
  ms/frame (~2.5-2.8%). `standby=1` disables grouping. Code was reverted.
- Item 1 EOS overlap: EOS bucket fell 1.762 -> 0.052 ms and step p50 fell
  47.021 -> 41.624 ms. Throughput stayed flat (2753.78 -> 2754.34 fps).
  `adm_cont_p50` rose 0.177 -> 52.828 ms. TTFA first p95 rose 210.77 ->
  430.10 ms. Code was reverted.
- Item 1 admission install: CPU parity passed. GPU evidence was
  inconclusive. Clean control: step 46.361/55.871 ms, admit 2.142 ms.
  Flag-on: step 47.491/76.804 ms, admit 1.675 ms, higher live count, worse
  underruns. Code and probe were reverted/deleted.
- Updated the sprint-2 plan, IDEA-0018, and FACT-0519 with the attempts,
  results, causes, and reopen conditions.

## Follow-up

- Read plan sections 2, 5, and 7 and FACT-0519 before proposing Item 1 EOS,
  admission-install, or Item 2 decode-grouping work again.
- Next permitted step: CPU-only audit of emit loops, `set_end`, and
  fade/increment overhead. Stop for owner permission before any GPU run.
