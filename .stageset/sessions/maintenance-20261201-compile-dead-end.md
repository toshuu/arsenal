---
type: MAINTENANCE
time: "2026-12-01T02:27:08+05:30"
summary: torch.compile crashes the container in both modes. The formation wait is client send spread, not an idle window. TRT FP16 is the only remaining GPU lever; B=1024 stays unlikely.
paths: Code/batch/server.py; Code/deploy/modal_app_l4.py; Code/deploy/hunt_l4.py; situation-nov-30-1024.md
related: FACT-0282; FACT-0283; FACT-0284; 20261201-022708-RUN; FACT-0085
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Do not retry `torch.compile` on `flow_lm`. Both modes hard-crash the container.
- Do not tune the formation window for B=512. The 43.7 ms is the client send
  spread.
- TRT FP16 on the cond/first blocks is the only remaining GPU lever. It is
  optional: it must show a gain and pass audio quality.
- Ship the 2-worker B=512 unit. B=768 is possible only if TRT lands. B=1024 is
  unlikely.

## Outcomes

- Added opt-in `ARSENAL_COMPILE` in `server.load()`, probe `--compile-mode`, and
  hunter argument 7. Default off.
- `reduce-overhead` and `default` both crashed the container during the prewarm
  compile, with no traceback.
- Both apps stopped. No container running.
- The optimization budget is documented: 43.7 formation (client), 16.5 prep,
  56.2 cond, 55.9 first, ~32 network.

## Follow-up

1. Decide if TRT FP16 is worth the effort for a ~34 ms median gain at B=768.
2. Whether or not TRT is done, run the cost-per-call comparison.
3. Run the Poisson probe if it fits in one L4 run.
4. Port the split to T4.
