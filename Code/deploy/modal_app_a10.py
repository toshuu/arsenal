"""Arsenal TTS Modal app: one A10G, one bounded batch worker.

Deploy the A10G serving app:
    modal deploy Code/deploy/modal_app_a10.py

Build or update the shared voice assets:
    modal run Code/deploy/modal_app_a10.py::build_assets
    modal run Code/deploy/modal_app_a10.py::add_voice_cli --voice-id name --wav voice.wav
    modal run Code/deploy/modal_app_a10.py::sync_assets_cli --normalize tables.json --translit-dir data

The T4 and A10G apps remain in modal_app.py and modal_app_l4.py. All three share the same Volume.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import modal

from modal_common import (
    ASSETS_DIR,
    CACHE_DIR,
    CODE_DIR,
    PROFILES,
    REGISTRY,
    VOICE_CACHE,
    VOICES_DIR,
    cache,
    common_env,
    dev_image,
    serve_image,
)

APP_NAME = "arsenal-tts-a10"
DEV_NAME = "arsenal-tts-a10-dev"

app = modal.App(APP_NAME)
dev = modal.App(DEV_NAME)

image = dev_image.add_local_file(
    "Code/deploy/modal_common.py", remote_path="/root/modal_common.py"
)
serve_runtime_image = serve_image.add_local_file(
    "Code/deploy/modal_common.py", remote_path="/root/modal_common.py"
)


@app.function(
    image=serve_runtime_image,
    gpu="A10G",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=3600,
    scaledown_window=60,
    min_containers=0,
    max_containers=1,
)
@modal.concurrent(max_inputs=256)
@modal.asgi_app()
def serve():
    import sys

    sys.path.insert(0, CODE_DIR)
    from batch.server import create_app

    return create_app()


@dev.function(
    image=image,
    gpu="A10G",
    volumes={CACHE_DIR: cache},
    env=common_env,
    timeout=1800,
)
def build_assets() -> str:
    import os
    import subprocess

    os.chdir("/root/arsenal")
    os.makedirs(PROFILES, exist_ok=True)
    os.makedirs(VOICE_CACHE, exist_ok=True)
    os.makedirs(VOICES_DIR, exist_ok=True)
    os.makedirs(ASSETS_DIR, exist_ok=True)
    out: list[str] = []

    if not os.path.exists(f"{PROFILES}/v1.pt"):
        subprocess.run(
            [
                "python",
                "Code/batch/build_voice_profiles.py",
                PROFILES,
                "v1=Code/probes/ref/voice.wav",
                "v2=Code/probes/ref/voice.wav",
            ],
            cwd="/root/arsenal",
            check=True,
        )
        out.append("profiles built")
    else:
        out.append("profiles present")

    if not os.path.exists(f"{VOICE_CACHE}/d4084099c4e63fd8.pt"):
        env = dict(os.environ)
        env["ARSENAL_VOICE_CACHE"] = VOICE_CACHE
        subprocess.run(
            ["python", "Code/batch/build_voice_cache.py"],
            cwd="/root/arsenal",
            env=env,
            check=True,
        )
        out.append("voice cache built")
    else:
        out.append("voice cache present")

    sys_path = CODE_DIR
    if sys_path not in __import__("sys").path:
        __import__("sys").path.insert(0, sys_path)
    from batch.voice_registry import load_registry, write_registry

    data = load_registry(REGISTRY)
    if not data["profiles"] and not data["refs"]:
        data["profiles"] = {
            "v1": f"{PROFILES}/v1.pt",
            "v2": f"{PROFILES}/v2.pt",
        }
        write_registry(data, REGISTRY)
        out.append("registry seeded")
    else:
        out.append("registry present")

    cache.commit()
    return "; ".join(out)


@app.local_entrypoint()
def add_voice_cli(voice_id: str, wav: str, kind: str = "profile") -> None:
    from pathlib import Path

    data = Path(wav).read_bytes()
    print(add_voice.remote(voice_id, data, Path(wav).suffix, kind))


@dev.function(
    image=image,
    gpu="A10G",
    volumes={CACHE_DIR: cache},
    env=common_env,
    timeout=1800,
)
def add_voice(voice_id: str, wav_bytes: bytes, suffix: str = ".wav", kind: str = "profile") -> dict:
    import sys

    sys.path.insert(0, CODE_DIR)
    from batch.voice_admin import add_voice as add_voice_impl

    result = add_voice_impl(voice_id, wav_bytes, suffix, kind, CACHE_DIR)
    cache.commit()
    print(result)
    return result


@app.local_entrypoint()
def sync_assets_cli(normalize: str = "", translit_dir: str = "") -> None:
    from pathlib import Path

    normalize_bytes = Path(normalize).read_bytes() if normalize else None
    files: dict[str, bytes] = {}
    if translit_dir:
        for path in Path(translit_dir).glob("*"):
            if path.is_file():
                files[path.name] = path.read_bytes()
    print(sync_assets.remote(normalize_bytes, files))


@dev.function(
    image=image,
    volumes={CACHE_DIR: cache},
    env=common_env,
    timeout=1200,
)
def sync_assets(normalize_bytes: bytes | None = None, translit_files: dict | None = None) -> dict:
    import sys

    sys.path.insert(0, CODE_DIR)
    from batch.voice_admin import sync_assets as sync_assets_impl

    result = sync_assets_impl(normalize_bytes, translit_files, CACHE_DIR)
    cache.commit()
    print(result)
    return result

@dev.function(
    image=image,
    gpu="A10G",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=7200,
)
def ws_gate_probe() -> dict:
    """Run a pre-connected WebSocket TTFA sweep inside one Modal A10G."""
    import json
    import os
    import signal
    import subprocess
    import sys
    import time
    import urllib.request
    from pathlib import Path

    script = r"""
import json,os,signal,subprocess,sys,threading,time,urllib.request
from pathlib import Path
ROOT='/root/arsenal'; base='http://127.0.0.1:8081'
TEXT='Hello, can you hear me clearly right now?'
GATES=[100,150,200,250,300,350]
BATCHES=[64,96,128,160,192,224,256,288,320]
MF=24

def getj(url,timeout=30):
    with urllib.request.urlopen(url,timeout=timeout) as r:
        return json.loads(r.read().decode())

def wait_ready(timeout=120):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            if getj(base+'/health',5).get('ready'): return True
        except Exception: pass
        time.sleep(0.5)
    raise RuntimeError('not ready')

def drain():
    try: getj(base+'/debug/drain?timeout=60',90)
    except Exception: pass
    for _ in range(60):
        try:
            m=getj(base+'/metrics',10); q=m.get('metrics',{}).get('queue_ms',{})
            if not q.get('count') and not m.get('metrics',{}).get('active_call_sessions'): return True
        except Exception: pass
        time.sleep(0.5)
    return False

env=os.environ.copy(); env.update({
 'CUDA_VISIBLE_DEVICES':'0','PYTHONUNBUFFERED':'1','ARSENAL_DEBUG':'1','ARSENAL_TIMELINE':'1',
 'PYTORCH_CUDA_ALLOC_CONF':'expandable_segments:True',
 'ARSENAL_MAX_QUEUE':'4096','ARSENAL_MAX_ROWS':'640','ARSENAL_MAX_BATCH':'640','ARSENAL_MAX_FRAMES':'192',
 'ARSENAL_BATCH_WINDOW_MS':'150','ARSENAL_BATCH_TARGET':'640',
 'ARSENAL_MAX_TOKENS':'120','ARSENAL_VOICE_SECONDS':'4.0',
 'ARSENAL_CALL_STREAM_MODE':'sentence','ARSENAL_CALL_FIRST_MAX_BATCH':'640',
 'ARSENAL_CALL_FIRST_SUB_BATCH':'640','ARSENAL_CALL_FIRST_BUCKETS':'1',
 'ARSENAL_CALL_FIRST_MAX_FRAMES':str(MF),'ARSENAL_CALL_CONT_MAX_FRAMES':'192',
  'ARSENAL_CALL_FIRST_QUIET_MS':'50','ARSENAL_CALL_FIRST_HARD_CAP_MS':'300','ARSENAL_CALL_FIRST_GRACE_MS':'20',
  'ARSENAL_CHUNK_THREADS':'64',
  'ARSENAL_PREWARM':'1','ARSENAL_PREWARM_B':'192'})

allowed=sorted(os.sched_getaffinity(0))
split=max(1,len(allowed)//2)
server_cores=','.join(str(x) for x in allowed[:split])
client_cores=','.join(str(x) for x in allowed[split:]) or server_cores
gpu_info=subprocess.run(['nvidia-smi','--query-gpu=name,clocks.sm,utilization.gpu,memory.used,power.draw','--format=csv,noheader'],capture_output=True,text=True).stdout.strip()
print('GPU_INFO',gpu_info,flush=True)
samples=[]; stop_sampler=threading.Event()
def sample_gpu():
    while not stop_sampler.is_set():
        try:
            raw=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,clocks.sm,power.draw,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5).stdout.strip()
            if raw: samples.append(raw)
        except Exception:
            pass
        time.sleep(0.5)
sampler=threading.Thread(target=sample_gpu,daemon=True); sampler.start()
log=open('/tmp/ws_gate_server.log','w')
srv=subprocess.Popen(['taskset','-c',server_cores,sys.executable,'-m','uvicorn','batch.server:app',
 '--app-dir','Code','--host','127.0.0.1','--port','8081','--log-level','warning','--no-access-log'],
 cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
rows=[]
try:
    wait_ready(); print('READY',flush=True)
    for b in BATCHES:
        drain(); time.sleep(1)
        out=f'/tmp/ws_gate_{b}.json'
        try:
            subprocess.run(['taskset','-c',client_cores,sys.executable,'Code/probes/ws_burst_gate_client.py',
              '--url',base,'--b',str(b),'--repeats','4','--warmups','2','--mode','sentence',
              '--max-frames',str(MF),'--profile','v1','--text',TEXT,'--out',out,'--timeout','180'],
              cwd=ROOT,check=True,capture_output=True,text=True,timeout=1200)
            d=json.load(open(out))
            m=getj(base+'/metrics',10).get('metrics',{})
            rows.append({'b':b,'p50':d.get('p50_of_p50'),'median_p95':d.get('median_p95'),
              'p95':d.get('p95_of_p95'),'errors':d.get('errors'),
              'connect_fail':d.get('connect_fail'),'rows':d.get('rows'),
               'wait_p95':(m.get('call_first_wait_ms') or {}).get('p95'),
               'batch_p50':(m.get('batch_size') or {}).get('p50'),
               'batch_p95':(m.get('batch_size') or {}).get('p95'),
               'handler_p95':(m.get('handler_offset_ms') or {}).get('p95'),
               'chunks_p95':(m.get('chunks_offset_ms') or {}).get('p95'),
               'submit_p95':(m.get('submit_offset_ms') or {}).get('p95'),
               'arrival_p95':(m.get('arrival_ms') or {}).get('p95'),
               'batch_spread_p95':(m.get('batch_spread_ms') or {}).get('p95'),
               'batch_wait_p95':(m.get('batch_wait_ms') or {}).get('p95'),
               'active_call_sessions':m.get('active_call_sessions'),
               'queue_depth':(m.get('queue_ms') or {}).get('count')})
        except Exception as e:
            rows.append({'b':b,'error':str(e)[:300]})
        print(json.dumps(rows[-1]),flush=True)
finally:
    srv.send_signal(signal.SIGTERM)
    try: srv.wait(timeout=30)
    except Exception: srv.kill()
    log.close()
stop_sampler.set()
sampler.join(timeout=2)
gpu_summary={}
if samples:
    vals=[]
    for raw in samples:
        parts=[x.strip() for x in raw.split('\n')[0].split(',')]
        if len(parts)>=4:
            try: vals.append(tuple(float(x) for x in parts[:4]))
            except Exception: pass
    if vals:
        gpu_summary={'samples':len(vals),
          'util_avg_pct':round(sum(v[0] for v in vals)/len(vals),1),'util_max_pct':max(v[0] for v in vals),
          'clock_avg_mhz':round(sum(v[1] for v in vals)/len(vals),1),'clock_max_mhz':max(v[1] for v in vals),
          'power_avg_w':round(sum(v[2] for v in vals)/len(vals),1),'power_max_w':max(v[2] for v in vals)}

gates={}
gates_median={}
for g in GATES:
    passing=[r['b'] for r in rows if r.get('errors')==0 and r.get('p95') is not None and r['p95']<=g]
    gates[str(g)]=max(passing) if passing else None
    passing2=[r['b'] for r in rows if r.get('errors')==0 and r.get('median_p95') is not None and r['median_p95']<=g]
    gates_median[str(g)]=max(passing2) if passing2 else None
result={'mode':'sentence','max_frames':MF,'profile':'v1','text':TEXT,
 'gpu_info':gpu_info,'server_cores':server_cores,'client_cores':client_cores,
 'gpu_samples':gpu_summary,'gates_worst':gates,'gates_median':gates_median,'rows':rows,
 'ok':all(r.get('errors')==0 for r in rows)}
json.dump(result,open('/tmp/ws_gate_results.json','w'),indent=2)
print('DONE',flush=True)
"""
    Path('/tmp/run_ws_gate.py').write_text(script)
    r = subprocess.run(
        [sys.executable, "/tmp/run_ws_gate.py"],
        text=True,
        capture_output=True,
        timeout=5400,
    )
    result_path = Path("/tmp/ws_gate_results.json")
    if result_path.exists():
        result = json.loads(result_path.read_text())
    else:
        server_log = Path("/tmp/ws_gate_server.log")
        result = {
            "error": "no_results",
            "returncode": r.returncode,
            "stdout": r.stdout[-3000:],
            "stderr": r.stderr[-3000:],
            "server_log": server_log.read_text()[-4000:] if server_log.exists() else "",
        }
    print(json.dumps(result, indent=2), flush=True)
    return result


@dev.function(
    image=image,
    gpu="A10G",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=600,
)
def server_log_probe() -> dict:
    """Start the serving process on A10G and return readiness plus the log tail."""
    import json
    import os
    import signal
    import subprocess
    import sys
    import time
    import urllib.request
    from pathlib import Path

    root = "/root/arsenal"
    base = "http://127.0.0.1:8081"
    env = os.environ.copy()
    env.update(
        {
            "CUDA_VISIBLE_DEVICES": "0",
            "PYTHONUNBUFFERED": "1",
            "ARSENAL_DEBUG": "1",
            "ARSENAL_TIMELINE": "1",
            "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
            "ARSENAL_MAX_QUEUE": "4096",
            "ARSENAL_MAX_ROWS": "640",
            "ARSENAL_MAX_BATCH": "640",
            "ARSENAL_MAX_FRAMES": "192",
            "ARSENAL_BATCH_WINDOW_MS": "150",
            "ARSENAL_BATCH_TARGET": "640",
            "ARSENAL_MAX_TOKENS": "120",
            "ARSENAL_VOICE_SECONDS": "4.0",
            "ARSENAL_CALL_STREAM_MODE": "sentence",
            "ARSENAL_CALL_FIRST_MAX_FRAMES": "24",
            "ARSENAL_PREWARM": "1",
            "ARSENAL_PREWARM_B": "192",
        }
    )
    log_path = Path("/tmp/server_log_probe.log")
    log = log_path.open("w")
    srv = subprocess.Popen(
        [
            "taskset",
            "-c",
            "0-3",
            sys.executable,
            "-m",
            "uvicorn",
            "batch.server:app",
            "--app-dir",
            "Code",
            "--host",
            "127.0.0.1",
            "--port",
            "8081",
            "--log-level",
            "warning",
            "--no-access-log",
        ],
        cwd=root,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    ready = False
    health = None
    end = time.monotonic() + 90
    try:
        while time.monotonic() < end:
            try:
                with urllib.request.urlopen(base + "/health", timeout=5) as response:
                    health = json.loads(response.read().decode())
                if health.get("ready"):
                    ready = True
                    break
            except Exception:
                pass
            time.sleep(0.5)
    finally:
        srv.send_signal(signal.SIGTERM)
        try:
            srv.wait(timeout=30)
        except Exception:
            srv.kill()
        log.close()
    result = {"ready": ready, "health": health, "log_tail": log_path.read_text()[-4000:]}
    import json as _json

    print(_json.dumps(result, indent=2), flush=True)
    return result


@dev.function(image=image, cpu=8, memory=16384, timeout=120)
def cpu_probe() -> dict:
    """Print the CPU quota and affinity seen inside the worker."""
    import json
    import os
    from pathlib import Path

    paths = [
        "/sys/fs/cgroup/cpu.max",
        "/sys/fs/cgroup/cpu/cpu.cfs_quota_us",
        "/sys/fs/cgroup/cpu/cpu.cfs_period_us",
        "/sys/fs/cgroup/cpuset.cpus.effective",
        "/sys/fs/cgroup/cpuset/cpuset.cpus",
    ]
    data = {}
    for path in paths:
        p = Path(path)
        data[path] = p.read_text().strip() if p.exists() else None
    import json as _json
    import time

    cpuinfo = Path("/proc/cpuinfo").read_text()
    model = next((line.split(":", 1)[1].strip() for line in cpuinfo.splitlines() if line.startswith("model name")), None)
    vendor = next((line.split(":", 1)[1].strip() for line in cpuinfo.splitlines() if line.startswith("vendor_id")), None)
    mhz = next((line.split(":", 1)[1].strip() for line in cpuinfo.splitlines() if line.startswith("cpu MHz")), None)
    payload = _json.dumps({"type": "text", "text": "Hello, can you hear me clearly right now?", "max_frames": 24})
    t0 = time.perf_counter()
    for _ in range(50000):
        _json.loads(payload)
    json_us = (time.perf_counter() - t0) * 1e6 / 50000
    result = {
        "affinity": sorted(os.sched_getaffinity(0)),
        "affinity_count": len(os.sched_getaffinity(0)),
        "cpu_count": os.cpu_count(),
        "cpu_model": model,
        "vendor_id": vendor,
        "cpu_mhz": mhz,
        "json_loads_us": round(json_us, 3),
        "cgroup": data,
    }
    print(json.dumps(result, indent=2), flush=True)
    return result
