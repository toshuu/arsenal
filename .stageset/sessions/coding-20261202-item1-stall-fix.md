---
type: CODING
time: 2026-12-02T18:47:00+05:30
summary: Fix the N=16 IPC stall (missing utterance_done), the ipc on_chunk race, run the 1/2/4-worker stream matrix, and cut the PCM group conversion.
paths: Code/batch/server.py; Code/batch/ipc.py; Code/tools/kaggle_t4_p6_matrix.py; .stageset/facts.md
related: KAGGLE-T4-P1; KAGGLE-T4-P3; KAGGLE-T4-P6; 20261202-181247-RUN; 20261202-182000-RUN; 20261202-182000-RUN-02; FACT-0342; FACT-0343; FACT-0344; FACT-0345
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Fix the protocol fault, not the router. The trace proved that each job ran.
- Keep one worker. Two and four worker copies lose on one T4.

## Outcomes

- N=16 long text: 16/16 streams, 0 errors.
- N=8 to N=48 with 1, 2, and 4 workers: 45 cells, 0 errors.
- PCM group conversion: byte exact, 1.69 ms to 1.05 ms.
- IPC tests: 4 passed.
