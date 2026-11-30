---
type: CODING
time: "2026-11-30T19:50:00+05:30"
summary: Confirm Modal L4 availability, sync the L4 probe with current fixes and metrics, and collect a fresh L4 sentence-24 sweep.
paths: Code/deploy/modal_app_l4.py; .stageset/runs/20261130-194455-RUN.md; .stageset/facts.md
related: FACT-0234; FACT-0252; FACT-0253; FACT-0254; 20261130-194455-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use the same suggested settings on L4 as on T4.
- Keep the old L4 app name and add a separate dev probe app.
- Do not change production serving settings.

## Outcomes

- L4 is available in the current account and region.
- Updated `ws_gate_probe` in `Code/deploy/modal_app_l4.py` with formation,
  chunk threads, batches parameter, environment diagnostics, GPU sampler,
  and current metrics.
- Container `server_sha` matched local server code.
- Full L4 sweep: B=64 100.72 ms, B=128 167.14 ms, and B=256 284.14 ms median
  p95, all with 0 errors. Median gate 300 ms reaches B=256.
- Worst p95 tails at B=256 and above remain high. The cause is not proved.
- Local suite passes at 333 tests. All Modal apps were stopped.

## Follow-up

- Decide if L4 worst-tail work is needed.
- Do not deploy L4 serving until that decision.

## Root cause of old L4 gap

The old L4 probe used formation disabled and lacked the current server fixes.
The fresh container used current server code and suggested settings.
