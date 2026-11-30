# Modal deployment and WS TTFA report - 30 Nov 2026

## Summary

The current code was deployed to Modal T4. HTTP endpoints passed. The
pre-established WebSocket TTFA sweep passed at low batch only. The 50 ms gate
was not met. All GPU tasks were stopped after the tests. No GPU is active now.

## Deployment

- App: `arsenal-tts-t4`
- App id: `ap-IKRrlP0cFAamjGFUiHSfAC`
- URL: `https://tushar-ps2--arsenal-tts-t4-serve.us-east.modal.run`
- GPU: one T4. CPU: 8. Memory: 16 GB.
- Cold `/health` readiness: 16.8 s. Prewarm: 211.1 ms.
- Image built and uploaded from `/kaggle/working/arsenal/Code`.

Note: no `arsenal-tts-t4` app existed in this workspace at the start. The app
was created by `modal deploy`. The older `dualtier-gpu-v3` and
`dualtier-gpu-v4` apps remained deployed with zero tasks.

## Serving defaults in the deployed code

- Default stream mode: `sentence`.
- `sentence` max tokens: 120.
- Reference voice conditioning: 4.0 s.
- Teacher forcing: off. No base code path enables it.
- `indic-lite` always on. `accent` default `none`.

## Endpoint tests

| Test | Result | Detail |
| --- | --- | --- |
| `GET /health` | 200 | ready true, prewarm 211.1 ms |
| `GET /metrics` | 200 | accent `none`, `indic_lite_always_on` true |
| voice ids in `/metrics` | 200 | profiles `v1`, `v2`; refs `default` |
| `POST /tts` default | 200 | `audio/wav`, 34,604 bytes |
| `POST /tts` accent hybrid, `lang=hi` | 200 | `audio/wav`, 84,524 bytes |
| `POST /tts` `voice=default` | 200 | `audio/wav`, 34,604 bytes |
| `POST /tts` `voice_profile=v1` | 200 | `audio/wav`, 26,924 bytes |
| `POST /tts` bad accent | 422 | `{"detail":"unsupported accent"}` |
| `POST /tts` bad voice | 400 | `{"detail":"unknown voice profile"}` |
| `POST /tts/batch` | 200 | JSON, 71,899 bytes |
| `POST /tts/stream` | 200 | `audio/L16`, 34,560 bytes |

## WS TTFA method

Probe: `ws_gate_probe` in `Code/deploy/modal_app.py`. It ran inside one Modal T4
container. Server was pinned to CPU cores 0-3. Client was pinned to cores 4-7.
The public proxy was not used for the gate.

Client: `Code/probes/ws_burst_gate_client.py`. It opens all B WebSocket
connections and starts them before the barrier. Each case used 2 warmups and 3
measured repeats. Settings: `mode=sentence`, `max_frames=8`, text
`Hello, can you hear me clearly right now?`, 0 errors in every row.

Two statistics are reported:

- `worst p95` = maximum per-repeat p95 (`p95_of_p95`). This is strict.
- `median p95` = median of per-repeat p95 (`median_p95`). This removes one bad repeat.

## WS TTFA results

| B | p50 ms | median p95 ms | worst p95 ms | errors |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 67.59 | 68.60 | 69.17 | 0 |
| 16 | 75.30 | 77.84 | 77.92 | 0 |
| 32 | 88.20 | 92.13 | 666.15 | 0 |
| 48 | 101.29 | 107.07 | 633.11 | 0 |
| 64 | 649.98 | 657.93 | 685.30 | 0 |
| 96 | 708.90 | 720.17 | 728.94 | 0 |
| 128 | 756.06 | 771.52 | 810.18 | 0 |
| 160 | 782.49 | 803.09 | 809.66 | 0 |
| 192 | 860.04 | 885.10 | 893.80 | 0 |
| 224 | 984.20 | 1017.50 | 1240.48 | 0 |
| 256 | 1068.37 | 1101.32 | 1396.30 | 0 |
| 320 | 1091.29 | 1129.87 | 1334.92 | 0 |
| 384 | 1179.66 | 1220.81 | 1333.52 | 0 |

## Gates

| Gate | Max B, worst p95 | Max B, median p95 |
| ---: | ---: | ---: |
| 50 ms | none | none |
| 100 ms | 8 | 32 |
| 120 ms | 16 | 48 |
| 130 ms | 16 | 48 |
| 150 ms | 16 | 48 |
| 180 ms | 16 | 48 |
| 200 ms | 16 | 48 |
| 220 ms | 16 | 48 |
| 250 ms | 16 | 48 |
| 280 ms | 16 | 48 |
| 300 ms | 16 | 48 |
| 320 ms | 16 | 48 |
| 350 ms | 16 | 48 |

## Findings

- No errors or connection failures occurred. Audio was produced in every case.
- The 50 ms gate was not met at any tested batch size.
- At B=32 and B=48 one repeat had a large tail. Median p95 stayed under 110 ms.
- From B=64 upward, TTFA rose above 640 ms in every case. This is a host or
  batch-formation cliff. The cause is not proven by this run.
- These numbers are for the in-container path. The public Modal URL adds proxy
  latency and was not used for the gate.

## GPU cleanup

`arsenal-tts-t4` was stopped after endpoint tests. `arsenal-tts-dev` stopped when
the probe function returned. State was polled six times after cleanup; all
apps showed zero tasks. No more than one T4 was active at any time.

## Next work

- Confirm the B>=64 cliff with server timeline metrics on a fresh container.
- Repeat the sweep with the client on a separate host before changing batch rules.
- Re-run owner listening on the deployed app after a fresh start.
