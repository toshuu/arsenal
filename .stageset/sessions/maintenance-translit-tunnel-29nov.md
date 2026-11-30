---
type: MAINTENANCE
time: 2026-11-29T11:35:00+05:30
summary: Serve the transliteration demo through a Cloudflare quick tunnel.
paths: /kaggle/working/arsenal_translit_sidecar/runtime/demo_server.py; /tmp/opencode/cloudflared; /tmp/opencode/cloudflared-tunnel.log
related: IDEA-0011; 20261129-112917-RUN
commit: -
remote: -
branch: -
---

# Session notes

## Decisions

- Use the sandbox demo server on local port 8092.
- Use a Cloudflare quick tunnel. Do not change the base API.

## Outcomes

- Local `GET /health` returned the five modes and three languages.
- Public `GET /` returned HTTP 200.
- Public `GET /health` returned HTTP 200.
- Public `POST /normalize` returned `योर सर्च एंड्स हियर!` for `Your search ends here!` in `indian-accent-hybrid`.
- Public URL: `https://promises-bug-bargains-saturday.trycloudflare.com`.
- The URL is temporary and ends when the tunnel stops.

## Follow-up

- Keep the tunnel running while the owner tests the page.
- Start a new tunnel if the URL stops.
