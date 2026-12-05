---
type: MAINTENANCE
time: 2026-12-05T17:20:00+05:30
summary: Capacity verdict documented: TTFA 250 ms -> ~200 streams, 300 ms -> 256 on TTFA alone, but step p95 is the binding wall at 256. Bottleneck layers recorded.
paths: .stageset/facts.md
related: FACT-0508; FACT-0509; FACT-0510; 20261205-170611-RUN; 20261205-150406-RUN; 20261205-165312-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Capacity answer for the owner: yes, the TTFA mapping is approximately right (250 ms budget -> 200 streams; 300 ms budget -> 256 streams on TTFA alone), but at 256 the binding constraint becomes sustained step p95 (82.2 ms vs 80 ms frame budget), so underruns persist even with a relaxed TTFA budget.
- Comfortable operating point remains ~180-200 ramped streams on one T4 with the best config. 256 does not fit; 320 fails outright.

## Outcomes

- Bottleneck layers, in order at 200 live rows:
  1. Host synchronization inside sustained event windows (flow GPU event 36-38 ms sustained vs ~10 ms isolated at the same live count). Pure compute is 36.3 ms total at cap=200 (FACT-0497).
  2. Prefix GPU contention (d_prefix ~95-98 ms) dominates first-frame latency and TTFA p95.
  3. Thermal/power throttle at sustained load (hold clock 1323-1408 MHz vs ~1590 MHz boost, 62-66 W of 70 W cap, throttle flags ~100% of hold samples).
- TTFA first p95 by N: 258.0 ms @200 (standby gate), 249.5 ms @200 (full-text single run), 294.9 ms @256. TTFA p50: 181-233 ms across the same runs.
- Documented as FACT-0510. No code change. No GPU container is running.

## Follow-up

- If a strict pass at 200 is required, target first-frame latency (prefix contention + install wait), not raw GEMM throughput.
- If 256 is required, step p95 must come down by at least 3 ms with margin (target <= 78 ms); candidate levers are TensorRT/INT8 conv stack (est. -4-10 ms, untested) — they do not fix TTFA.
