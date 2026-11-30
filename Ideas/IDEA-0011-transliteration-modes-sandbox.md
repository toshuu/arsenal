---
id: IDEA-0011
title: Opt-in transliteration modes - sandbox follows the Claude plan
status: DISCOVERY
priority: P1
created_at: 2026-11-26T15:16:18+00:00
updated_at: 2026-11-29T12:32:30+05:30
created_in: .stageset/sessions/plan-transliteration-sandbox.md
updated_in: .stageset/sessions/coding-20261129-hybrid-v5-deterministic.md
related_ideas: [IDEA-0009, IDEA-0010, IDEA-0013]
related_skeletons: []
---

# Opt-in transliteration modes - sandbox follows the Claude plan

> Current policy (2026-11-29): `indic-lite` is always on. The API field is
> `accent` with values `none`, `indian-accent`, and `indian-accent-hybrid`.
> See `Ideas/IDEA-0013-accent-selection-policy.md` and
> `docs/transliteration-policy.md`. The five `mode` values below remain for A/B
> probes only.

## Summary

A separate sandbox builds opt-in transliteration modes. Base Arsenal is unchanged.
The sandbox is at `/kaggle/working/arsenal_translit_sidecar/`.

## Problem

The base model speaks some Latin words with an English accent or mispronounces
Indian names such as `Pune`. Full transliteration of every word is not safe.
A failure-by-failure word list does not scale.

## Source plan

`/kaggle/working/chat-claude-transliterate-suggesiton.txt`, lines 90-98.
Every step is a set or dict lookup:

1. Protected token (URL, email, ID, acronym) → leave it.
2. In name list → use it.
3. In CMUdict → leave as English.
4. In Aksharantar dictionary → use the native spelling.
5. Otherwise → leave it.

No model call in the request path. Cache by (word, lang).

## Modes

- `original`: current behavior.
- `indic-lite`: name list → CMUdict guard → Aksharantar dictionary → offline fill → original.
- `indic`: name list → Aksharantar dictionary → offline fill → original.
- `indian-accent`: curated word table plus name list. Every listed word changes.
- `indian-accent-hybrid`: selective mode. It keeps English phrases and changes accent-critical words.

### `indian-accent-hybrid` design

1. A sound gate checks each word. Change a proper name or a word with these CMUdict
   phones: `TH`, `DH`, `Z`, `ZH`, `V`, `AE`, `OW`, `OY`, `AW`, `AO`, `ER`, `EY`.
2. A keep-English set protects function words such as `a`, `the`, `to`, `we`,
   `you`, `your`, `and`, `from`, `here`.
3. Lookup layers: curated accent map first, then Aksharantar map at confidence
   20.0 or more, then the IndicXlit map. Curated spellings win. `ends` gives
   `एंड्स`, not `इंड्स`.
4. A phrase pass runs after the gate. A run of two or more unchanged English
   words stays in Latin script. A single isolated English word goes through full
   lookup and often changes.

Example: `Looking for a premium ऑफिस स्पेस in खराडी, पुणे? योर सर्च एंड्स here!`
`Looking for a premium` stays English. `Your`, `search`, and `ends` change.

## Decisions

| Decision | Reason | Date | Event file |
| --- | --- | --- | --- |
| Keep sandbox outside `/kaggle/working/arsenal`. | Protect base model and gates. | 2026-11-26 | `.stageset/sessions/plan-transliteration-sandbox.md` |
| Use Aksharantar pairs as a static dictionary. | No runtime model call. | 2026-11-26 | `.stageset/sessions/plan-transliteration-sandbox.md` |
| Use CMUdict as a set, not pyspellchecker. | O(1) lookup and no slow correction step. | 2026-11-26 | `.stageset/sessions/plan-transliteration-sandbox.md` |
| Read train, valid, and test splits. | AK-NEI place pairs are in `test`. Only reading `train` missed every city. | 2026-11-26 | `.stageset/sessions/ideation-translit-plan-alignment.md` |
| Use all AK-NEI pairs as the name list. | Cover any Indian place or name without a failure list. | 2026-11-26 | `.stageset/sessions/ideation-translit-plan-alignment.md` |
| Keep only curated proper names as override. | Brands and common English words stay under the CMUdict guard. | 2026-11-26 | `.stageset/sessions/ideation-translit-plan-alignment.md` |
| Keep default mode `original`. | Listening gate is still open. | 2026-11-26 | `.stageset/sessions/plan-transliteration-sandbox.md` |
| Build `indian-accent` from a curated word table. | Fast, safe spellings for observed accent failures. | 2026-11-29 | `.stageset/sessions/coding-20261129-indian-accent.md` |
| Build `indian-accent-hybrid` from CMUdict and IndicXlit. | General coverage without manual words. | 2026-11-29 | `.stageset/sessions/coding-20261129-indian-accent.md` |
| Let curated spellings win in hybrid lookup. | Fix weak model output such as `इंड्स`. | 2026-11-29 | `.stageset/runs/20261129-112917-RUN.md` |
| Change only accent-critical words in hybrid. | Owner wants most English words kept. | 2026-11-29 | `.stageset/runs/20261129-114746-RUN.md` |
| Add `AO`, `ER`, and `EY` to the sound gate. | Owner wanted a little more transliteration. | 2026-11-29 | `.stageset/runs/20261129-120057-RUN.md` |
| Keep English runs of two or more words. | Owner wants natural English phrases to flow. | 2026-11-29 | `.stageset/runs/20261129-120919-RUN.md` |
| Use a fixed seed and short text units for TTS. | Stop nondeterministic phrase repeats. | 2026-11-29 | `.stageset/runs/20261129-123230-RUN.md` |

## Built assets

- `full_hi.json.gz`: 4,387,796 bytes, 300,003 entries.
- `full_mr.json.gz`: 4,588,457 bytes, 300,003 entries.
- `names_hi.json.gz`: 15,262 bytes, 1,183 names.
- `names_mr.json.gz`: 15,194 bytes, 1,184 names.
- `english.json.gz`: 359,353 bytes, 126,052 words.
- `indicxlit_fill_hi.json.gz` and `_mr.json.gz`: high-confidence offline fill only.

Source data:
- `ai4bharat/Aksharantar`, CC0/CC-BY. Add attribution if shipped.
- `cmudict`, BSD/attribution requested.
- `Singla0009/all-indic-transliteration`, MIT. Used offline only.

## Verified facts

- `Pune → पुणे`, `Mumbai → मुंबई`, `Nagpur → नागपुर`, `Yavatmal → यवतमाल`.
- `Nashik → नाशिक` and `Ladakh → लद्दाख़` come from AK-NEI without a manual entry.
- `premium`, `office`, `space`, `in`, `and` stay English in `indic-lite`.
- First map load is 0.871 s. Warm lookup is 0.24 to 0.29 ms per sentence.

## A/B WAVs

Nine older WAVs are in `/kaggle/working/arsenal_translit_sidecar/out/`.
They were built before this plan alignment. Regenerate them before the final gate.

## Not included

- No API field in base server.
- No changes to `Code/batch/server.py` for this feature.
- No base default change.
- No runtime IndicXlit model call.
- No failure-driven word list.

## Accent-mode facts

- `indian-accent` has 1223 Hindi entries and 1224 Marathi entries.
- Hybrid warm lookup stays near 0.5 ms per sentence. No model loads at runtime.
- The gate and phrase pass leave `original`, `indic-lite`, `indic`, and
  `indian-accent` unchanged.
- FACT-0207, FACT-0209, FACT-0210, and FACT-0212 record the verified behavior.

## TTS builds for the Workspace Solutions text

All builds use `BatchedStream`, a 4 s reference, `max_tokens=120`, a 576 frame cap,
and no teacher forcing. Outputs are 24 kHz mono PCM 16 in `/kaggle/working/arsenal/`.
The 90 ms value in v4 and v5 is an artificial gap between text units. Six units
give five gaps, so 450 ms of silence is added to the WAV. It does not change model
inference latency or time to first frame.

| Build | 1ket | 11mo | Text file | Note |
| --- | --- | --- | --- | --- |
| v1 | 27.12 s | 27.52 s | `workspace_hybrid_final_text.txt` | Conservative gate. |
| v2 | 28.72 s | 28.00 s | `workspace_hybrid_final_text_v2.txt` | Wider gate with `AO`, `ER`, `EY`. |
| v3 | 29.28 s | 28.72 s | `workspace_hybrid_final_text_v3.txt` | Phrase pass added. Repeated tail in both WAVs. |
| v4 | 26.74 s | 28.84 s | `workspace_hybrid_final_text_v4.txt` | Paragraph split. 11mo repeated `to one lakh square feet`. |
| v5 | 25.92 s | 27.67 s | `workspace_hybrid_final_text_v5.txt` | Fixed seed and short text units. Current build. |

Custom voice build: `g_excited_009.mp3` (4.532 s, 44.1 kHz, mono) produced
`workspace_hybrid_g_excited_009_mt120.wav` at 26.83 s with the v5 settings.
FACT-0214 records this build.
The 12sat build used `/kaggle/working/arsenal/12sat.wav` (23.451 s, 24 kHz, mono)
with an 8.0 s conditioning window. It produced `workspace_hybrid_12sat_mt120.wav`
at 27.16 s. FACT-0216 records this build.
The 9sat build used `/kaggle/working/arsenal/9sat.wav` (24.051 s, 24 kHz, mono)
with an 8.0 s conditioning window. The current file is 26.33 s. The split rule
keeps `खराडी, पुणे?` in one unit and splits only before a new subject clause.
FACT-0218 records this build.

## Bug status

- Bug: the 11mo v4 WAV repeated `to one lakh square feet`. A fresh unseeded run
  gave a different duration. The loop is nondeterministic.
- Cause: long text units and no fixed seed. The model can keep speaking after
  the intended end.
- Mitigation in v5: `torch.manual_seed(20261129)` before each voice, text split
  at commas and at sentence periods before a capital letter, and a 90 ms pause
  between units. The abbreviation `sq. ft.` stays intact.
- Verification: two v5 runs gave identical WAV bytes for both voices.
- Not solved by evidence: a spectral self-similarity check could not separate
  repeated speech from normal speech. It is not used as a gate.
- Open: owner listening on the v5 WAV files. If a repeat is still heard, change
  the seed or shorten the failing text unit and regenerate.

## Open gate

Owner listening on the v5 WAV files. If accepted, create a Skeleton and SSLD
for main API integration. If rejected, keep the sandbox as evidence.

## Related files

- `/kaggle/working/arsenal_translit_sidecar/reports/FINAL_REPORT.md`
- `.stageset/runs/20261126-220556-RUN.md`
