---
type: CODING
time: 2026-12-02T23:05:00+05:30
summary: Trace cond and first per row on T4. The voice prefix KV is already computed once per profile and cloned, so no broadcast gain exists; cond is text-bound at 1.6-2.6 ms per token, first is a per-row flow step plus Mimi decode. Parity of the broadcast path is 0.0.
paths: Code/tools/kaggle_t4_cond_parts.py; Code/tools/kaggle_t4_voice_broadcast.py
related: 20261202-230500-RUN; FACT-0356; FACT-0357; FACT-0358; FACT-0359; 20261202-221500-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Do not change the call path for the voice broadcast. It is already cached by
  the profile state and the prototype shows no remaining recompute to remove.

## Outcomes

- Cond at B=128: 79.94 ms for 51 text tokens; at B=256: 130.54 ms. Per row
  0.62 and 0.51 ms. Per token 1.57 and 2.56 ms.
- Voice recompute would cost 62.84 and 123.85 ms. Clone costs 3.87 and 5.84 ms.
- First step: flow 19.35 / 20.37 ms, Mimi 37.25 / 71.28 ms. Per row only.
- Broadcast prototype parity 0.0, first latent bitwise equal.

## Next

- Only a text-cond cache can remove the remaining cond term. Restore cost must
  beat 0.19 ms per row.
