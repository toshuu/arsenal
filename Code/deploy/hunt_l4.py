"""Wait for L4 capacity by retrying the split probe every 5 seconds.

When any L4 container is granted, stop all other non-stopped L4 apps and keep
the winner. This is a local helper. It is not part of the serving app.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path("/kaggle/working/arsenal")
BATCHES = sys.argv[2] if len(sys.argv) > 2 else "512,768,1024"
FRONTENDS = sys.argv[3] if len(sys.argv) > 3 else "2"
FRAME_GROUP = sys.argv[4] if len(sys.argv) > 4 else "4"
WORKERS = sys.argv[5] if len(sys.argv) > 5 else "1"
HARD_CAP = sys.argv[6] if len(sys.argv) > 6 else "0"
COMPILE = sys.argv[7] if len(sys.argv) > 7 else ""
PROFILE = sys.argv[8] if len(sys.argv) > 8 else "0"
FP8 = sys.argv[9] if len(sys.argv) > 9 else "0"
CMD = [
    sys.executable, "-m", "modal", "run",
    "Code/deploy/modal_app_l4.py::ws_gate_probe",
    "--batches", BATCHES,
    "--split-frontends", FRONTENDS,
    "--frame-group", FRAME_GROUP,
    "--gpu-workers", WORKERS,
    "--hard-cap-ms", HARD_CAP,
    "--compile-mode", COMPILE,
    "--no-control",
    "--formation", "fast",
]
if PROFILE not in ("", "0", "false", "False"):
    CMD.append("--profile-batch")
if FP8 not in ("", "0", "false", "False"):
    CMD.append("--fp8")


def modal(*args: str, timeout: float = 60.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "modal", *args],
        capture_output=True, text=True, timeout=timeout, cwd=ROOT,
    )


def containers() -> list[dict]:
    try:
        return json.loads(modal("container", "list", "--json").stdout or "[]")
    except Exception:
        return []


def apps() -> list[dict]:
    try:
        return json.loads(modal("app", "list", "--json").stdout or "[]")
    except Exception:
        return []


def main() -> None:
    window = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    winner = ""
    procs: list[subprocess.Popen] = []
    i = 0
    while not winner:
        live = containers()
        if live:
            winner = live[0].get("app_id", "")
            break
        if Path("/tmp/l4_hunt_stop").exists():
            break
        procs = [p for p in procs if p.poll() is None]
        while len(procs) < max(1, window):
            log = open(f"/tmp/l4_try_{i}.log", "w")
            procs.append(
                subprocess.Popen(
                    CMD, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
            )
            i += 1
            time.sleep(0.2)
        time.sleep(5)
    while not winner:
        live = containers()
        if live:
            winner = live[0].get("app_id", "")
            break
        time.sleep(5)
        if Path("/tmp/l4_hunt_stop").exists():
            break
    if winner:
        for a in apps():
            if (
                a.get("app_id") != winner
                and a.get("state") != "stopped"
                and "arsenal-tts-l4" in a.get("description", "")
            ):
                modal("app", "stop", "-y", a["app_id"])
        Path("/tmp/l4_winner").write_text(winner)
        print(f"WINNER {winner}", flush=True)
    else:
        print("NO CAPACITY", flush=True)


if __name__ == "__main__":
    main()
