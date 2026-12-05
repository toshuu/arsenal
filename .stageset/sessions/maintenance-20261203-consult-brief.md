---
type: MAINTENANCE
time: 2026-12-03T14:56:22+05:30
summary: Consolidate the T4 sustained-concurrency evidence into one consultation file for Claude, add the two blocking findings (prebuffer/TTFA gate contradiction, load client missing P0 metrics), and record that no GPU app is live and no commit was made.
paths: SUMMARY-FOR-CLAUDE.md; Code/tools/kaggle_t4_ws_load.py; Code/batch/server.py; Code/batch/ipc.py
related: FACT-0372; FACT-0373; FACT-0374; FACT-0375; FACT-0376; FACT-0377; FACT-0378
commit: -
remote: -
branch: -
---

# 3 Dec 2026: consultation brief for the sustained-concurrency plan

## Scope and rule

- Modal T4 only. Credits tight. Stop idle apps at once.
- Project root `/kaggle/working/arsenal`. No commit.
- User asked for speed: publish findings, update StageSet, hand over one file.

## Decisions

- Do not start another GPU sweep before the gate definition is fixed. The
  prebuffer/TTFA contradiction (FACT-0377) would make any p500 cell fail by
  construction and waste a container.
- Do not run P0 before the load client can log per-frame lead time and
  think-time turns (FACT-0378). Server-side metrics are already there.
- Keep 24 first frames as the product default in the brief, but show the
  measured 16 < 24 < 32 ordering and ask Claude to arbitrate.

## Outcomes

- `SUMMARY-FOR-CLAUDE.md` written: fixed test conditions, burst pass table,
  sustained fail tables, bottleneck arithmetic, ruled-out directions, plan vs
  repository map, and six consultation questions.
- Two new facts: gate contradiction (FACT-0377), client gap (FACT-0378).
- No GPU work in this session. One app `arsenal-tts-t4` is deployed with 0
  containers; all `arsenal-t4-sustained` apps are stopped.

## Follow-up

- After Claude answers, run P0-lite: N=64/128/192, p500, always-talking and
  closed-loop, first 16 and 24, plus burst 512, same CPU mask, 3 repeats.
- Then P1c (token ids from frontend, kill the 97 ms cond) and P2 continuous
  batching.
