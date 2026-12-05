---
type: CODING
time: 2026-12-05T14:22:59+05:30
summary: Fixed-live probe refutes slope extrapolation: true GPU at 200 live is 36-44 ms. Cap=200 gate still fails on install spikes. Split and 8kHz decisions open.
paths: Code/deploy/modal_dec5_probe.py; Code/deploy/modal_t4_sustained.py; Code/batch/p2_stream.py
related: IDEA-0017; 20261205-141839-RUN; 20261205-142241-RUN; FACT-0497; FACT-0498
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Cap alone is not the fix. Keep `p2_cap` harness parameter (default 256). Gate at cap=200 regressed step p95 to 175 ms because installs spike at higher live counts.
- Next build candidates in order: (1) standby continuation / lookahead (removes per-chunk re-installs), (2) batched profile prefix (one forward per cohort instead of per-row forwards).
- Split T4 and 8 kHz head remain owner decisions. No code change for either yet.

## Outcomes

- Fixed-live truth: GPU at 200 live is 44.4 ms (cap 256), 37.0 ms (cap 208), 36.3 ms (cap 200), p50. Compute fits with headroom.
- Cap=200 gate: step p50 104.9 / p95 175.3 ms, GPU p95 126.2 ms, hold underruns 46220, duty 0.708. FAIL.
- Claude caution was correct: -22% was arithmetic on the GEMM part; measured total saving is 18% in pure compute, and sustained step time is dominated by install churn and lock waits.

## Follow-up

- Owner calls needed: split T4 allowed? Product output 8 kHz?
- Build lookahead (standby continuation) next if single T4 continues. It also removes most installs, which are the current spike source.
- No GPU container is running.
