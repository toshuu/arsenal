---
type: MAINTENANCE
time: "2026-12-01T02:00:15+05:30"
summary: serve_split is live in an ephemeral modal serve session with two GPU workers ready. Record the smoke-test criteria, the interruption of /health, and the order of next checks.
paths: Code/deploy/modal_app_l4.py; Code/batch/server.py; Code/batch/ipc.py; situation-nov-30-1024.md
related: FACT-0277; maintenance-20261201-l4-story-and-rule
commit: -
remote: -
branch: main
---

# Session notes

## Decisions

- Smoke-test `serve_split` in the dev session. Do not deploy it.
- Do not touch the production `serve` ASGI app.
- A pass needs the WebSocket blob path and cancel. `/health` alone is not a pass.

## Outcomes

- `modal serve Code/deploy/modal_app_l4.py` started successfully.
- The dev URL is
  `https://tushar-ps2--arsenal-tts-l4-serve-split-dev.us-east.modal.run`.
- The container got an L4. Both workers printed `WORKER_READY` for socket 0 and
  socket 1.
- The first `/health` request was interrupted before a result. No health fact yet.
- `serve_split` first failed validation because `@modal.web_server` functions
  cannot have parameters. It now reads `ARSENAL_SERVE_WORKERS` and
  `ARSENAL_SERVE_FRONTENDS`, default 2 and 4.

## Follow-up

1. `/health`, one `/tts`, one WebSocket call, cancel, barge-in.
2. Record each result as a fact and a run report.
3. Stop the dev session.
4. Run the 3-worker B=768/1024 probe.
5. Cost per call, Poisson test, T4 split port.
