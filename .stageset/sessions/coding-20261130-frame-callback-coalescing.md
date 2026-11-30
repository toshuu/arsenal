---
type: CODING
time: "2026-11-30T19:32:00+05:30"
summary: Fix the B=256 slow tail by coalescing per-frame event-loop callbacks in the WebSocket handler.
paths: Code/batch/server.py; Code/deploy/modal_app.py; .stageset/runs/20261130-192804-RUN.md; .stageset/facts.md
related: IDEA-0016; FACT-0231; FACT-0248; FACT-0250; FACT-0251; 20261130-192804-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Keep the first audio frame immediate. Coalesce only later frames.
- Keep audio conversion in the worker thread. Moving it to the event loop
  made the tail worse and was reverted.
- Keep the suggested production settings unchanged.

## Outcomes

- Replaced one `call_soon_threadsafe` per frame with a buffered flush. A lock
  protects the buffer; one scheduled callback drains pending frames. The
  sentinel flushes pending frames before putting `None` on the queue.
- `submit_to_batch_start_p95` at B=256 fell from 563.42 ms to 106.31 ms.
- Standalone B=256 median p95 was 284.91 ms and worst p95 286.95 ms. A repeat
  gave 284.20 ms and 293.25 ms. Both beat the morning worst of 549.72 ms.
- Full-sweep B=256 was 317.09 ms median and 343.11 ms worst.
- Local suite passes at 333 tests. All Modal apps were stopped.

## Follow-up

- Decide if the full-sweep B=256 median must also be at or below 290.66 ms.
- No further tail work is planned until that decision.

## Root cause

The per-frame callback storm from the worker thread starved the event loop.
The next burst's text messages were received and submitted late. Jobs missed
the 300 ms hard cap, formed a second batch, and waited behind the first
batch's GPU work. Coalescing the callbacks removed most of that delay.
