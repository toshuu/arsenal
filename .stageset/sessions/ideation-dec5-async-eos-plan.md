---
type: IDEATION
time: 2026-12-05T18:13:01+05:30
summary: dec5 next plan: async EOS, priority prefix stream A/B, process sharding probe, real-client pacing run. Each step gated by a mini gate run.
paths: Code/batch/p2_stream.py; Code/batch/server.py; Code/tools/kaggle_t4_ws_load.py; Code/deploy/modal_t4_sustained.py; Code/deploy/modal_common.py
related: IDEA-0017; FACT-0511; 20261205-172131-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Order: (1) async EOS behind `ARSENAL_ASYNC_EOS`, (2) priority prefix stream behind `ARSENAL_ADM_PRIORITY_STREAM` A/B vs adm-default, (3) sharding probe with existing harness (`workers=2`, cap=100 each, no new code), (4) real-client pacing run (think 0.3 s, prebuffer 200 ms) on the best combo.
- Keep a change only if its mini gate improves its target metric without regressing step p95 or gaps. Otherwise revert the flag default to off and keep the evidence.
- Hold-duty reporting artifact (>1.0) is a client metric bug. Cap reported duty at 1.0 in the load client.
- No soak. No TensorRT/INT8 (INT8 rejected on CPU SNR evidence, FACT-0513). No BPO phrase cache in this plan.

## Outcomes

- Baseline to beat (adm-default gate, `20261205-172131-RUN`): step p50 61.73 / p95 72.76 ms, TTFA first p95 250.9 ms, hold underruns 597 ((b)+(c) 586), d_prefix p50 93.4 ms, r0_eos buckets 14-25 ms in snapshots.

## Follow-up

- Implement async EOS: pinned mask copy + event after flow, harvest previous-step mask after Mimi launch; free decisions lag one frame.
- Implement priority adm stream creation (`priority=-1`) behind flag; A/B vs adm-default.
- Run sharding and real-client pacing probes with the winning combo.
- Write run reports and facts per gate. Kill GPU after each run and verify empty.
