"""Arsenal TTS Modal app: one L4, one bounded batch worker.

Deploy the L4 serving app:
    modal deploy Code/deploy/modal_app_l4.py

Build or update the shared voice assets:
    modal run Code/deploy/modal_app_l4.py::build_assets
    modal run Code/deploy/modal_app_l4.py::add_voice_cli --voice-id name --wav voice.wav
    modal run Code/deploy/modal_app_l4.py::sync_assets_cli --normalize tables.json --translit-dir data

The T4 app remains in modal_app.py. Both apps share the same Volume.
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

APP_NAME = "arsenal-tts-l4"
DEV_NAME = "arsenal-tts-l4-dev"

app = modal.App(APP_NAME)
dev = modal.App(DEV_NAME)

image = (
    dev_image
    .add_local_file("Code/deploy/modal_common.py", remote_path="/root/modal_common.py")
    .add_local_file("Code/batch/ipc.py", remote_path=f"{CODE_DIR}/batch/ipc.py")
    .add_local_file("Code/batch/worker_service.py", remote_path=f"{CODE_DIR}/batch/worker_service.py")
)
serve_runtime_image = (
    serve_image
    .add_local_file("Code/deploy/modal_common.py", remote_path="/root/modal_common.py")
    .add_local_file("Code/batch/ipc.py", remote_path=f"{CODE_DIR}/batch/ipc.py")
    .add_local_file("Code/batch/worker_service.py", remote_path=f"{CODE_DIR}/batch/worker_service.py")
)


@app.function(
    image=serve_runtime_image,
    gpu="L4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=16,
    memory=16384,
    timeout=3600,
    scaledown_window=1200,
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


@app.function(
    image=serve_runtime_image,
    gpu="L4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=16,
    memory=16384,
    timeout=3600,
    scaledown_window=1200,
    min_containers=0,
    max_containers=1,
)
@modal.web_server(port=8081, startup_timeout=900)
def serve_split() -> None:
    """Production split: N GPU workers plus M uvicorn front-end workers on one port.

    The existing `serve` asgi app is not changed. Use this function only after a
    probe confirms the target B and latency.
    """
    import signal
    import subprocess
    import sys
    import time

    gpu_workers = int(os.environ.get("ARSENAL_SERVE_WORKERS", "2"))
    frontends = int(os.environ.get("ARSENAL_SERVE_FRONTENDS", "4"))
    socks = [f"/tmp/arsenal_worker_{i}.sock" for i in range(max(1, gpu_workers))]
    root = "/root/arsenal"
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONPATH"] = f"{CODE_DIR}" + (
        (":" + env["PYTHONPATH"]) if env.get("PYTHONPATH") else ""
    )
    procs: list[subprocess.Popen] = []
    for sock in socks:
        wenv = env.copy()
        wenv["ARSENAL_WORKER_SOCK"] = sock
        wenv["ARSENAL_WORKER_MODE"] = "gpu"
        procs.append(
            subprocess.Popen(
                [sys.executable, "-m", "batch.worker_service"],
                cwd=root,
                env=wenv,
            )
        )
    for sock in socks:
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline:
            if os.path.exists(sock):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError(f"worker socket not ready: {sock}")
    fenv = env.copy()
    fenv.pop("ARSENAL_WORKER_SOCK", None)
    fenv["ARSENAL_WORKER_SOCKS"] = ",".join(socks)
    fenv["ARSENAL_WORKER_MODE"] = "frontend"
    import socket

    front_log = open("/tmp/serve_split_fe.log", "w")
    front = subprocess.Popen(
        [
            sys.executable, "-m", "uvicorn", "batch.server:app",
            "--app-dir", "Code", "--host", "0.0.0.0", "--port", "8081",
            "--log-level", "warning", "--no-access-log",
            "--ws-per-message-deflate", "false", "--loop", "uvloop",
            "--workers", str(max(1, int(frontends))),
        ],
        cwd=root,
        env=fenv,
        stdout=front_log,
        stderr=subprocess.STDOUT,
    )
    procs.append(front)
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        if front.poll() is not None:
            front_log.flush()
            raise RuntimeError(
                "front-end exited: " + open("/tmp/serve_split_fe.log").read()[-2000:]
            )
        try:
            with socket.create_connection(("127.0.0.1", 8081), timeout=1):
                print(
                    f"SERVE_SPLIT_READY workers={gpu_workers} frontends={frontends}",
                    flush=True,
                )
                return
        except OSError:
            time.sleep(0.5)
    raise RuntimeError("front-end did not listen on 8081 within 300 s")


@dev.function(
    image=image,
    gpu="L4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=7200,
    scaledown_window=1200,
)
def hold_l4(minutes: int = 20) -> dict:
    import time
    print("L4_HOLD_ACQUIRED", flush=True)
    time.sleep(max(60, int(minutes) * 60))
    return {"ok": True, "held_minutes": minutes}


@dev.function(
    image=image,
    gpu="L4",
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
    gpu="L4",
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
    gpu="L4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=40,
    memory=16384,
    timeout=7200,
)
def ws_gate_probe(batches: str = "", frame_group: int = 4, no_control: bool = False, formation: str = "", server_workers: int = 1, split_frontends: int = 0, gpu_workers: int = 1, hard_cap_ms: int = 0, compile_mode: str = "", profile_batch: bool = False, fp8: bool = False) -> dict:
    """Run a pre-connected WebSocket TTFA sweep inside one Modal L4."""
    import json
    import os
    import signal
    import subprocess
    import sys
    import threading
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
SERVER_WORKERS=1
SPLIT_FRONTENDS=0
GPU_WORKERS=1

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
 'ARSENAL_MAX_QUEUE':'16384','ARSENAL_MAX_ROWS':'2048','ARSENAL_MAX_BATCH':'2048','ARSENAL_MAX_FRAMES':'192',
 'ARSENAL_BATCH_WINDOW_MS':'150','ARSENAL_BATCH_TARGET':'2048',
 'ARSENAL_MAX_TOKENS':'120','ARSENAL_VOICE_SECONDS':'4.0',
 'ARSENAL_CALL_STREAM_MODE':'sentence','ARSENAL_CALL_FIRST_MAX_BATCH':'2048',
 'ARSENAL_CALL_FIRST_SUB_BATCH':'640','ARSENAL_CALL_FIRST_BUCKETS':'1',
 'ARSENAL_CALL_FIRST_MAX_FRAMES':str(MF),'ARSENAL_CALL_CONT_MAX_FRAMES':'192',
  'ARSENAL_CALL_FIRST_QUIET_MS':'50','ARSENAL_CALL_FIRST_HARD_CAP_MS':'300','ARSENAL_CALL_FIRST_GRACE_MS':'20',
  'ARSENAL_CHUNK_THREADS':'64','ARSENAL_IPC_FRAME_GROUP':'4',
  'ARSENAL_PREWARM':'1','ARSENAL_PREWARM_B':'192','ARSENAL_COMPILE':'','ARSENAL_PROFILE':'','ARSENAL_FP8':''})

allowed=sorted(os.sched_getaffinity(0))
NFE=max(1,int(SPLIT_FRONTENDS))
if NFE<=1:
    server_cores=','.join(str(x) for x in allowed[:max(1,len(allowed)//2)])
    client_cores=','.join(str(x) for x in allowed[max(1,len(allowed)//2):]) or server_cores
else:
    n=len(allowed); NW=max(1,int(GPU_WORKERS))
    client_n=max(2,n//8)
    gpu_total=max(4,(n-client_n)//2)
    gpu_each=max(2,gpu_total//NW)
    gpu_total=gpu_each*NW
    fe_n=max(1,(n-client_n-gpu_total)//NFE)
    gpu_core_lists=[','.join(str(x) for x in allowed[w*gpu_each:(w+1)*gpu_each]) for w in range(NW)]
    fe_core_lists=[','.join(str(x) for x in allowed[gpu_total+i*fe_n:gpu_total+(i+1)*fe_n]) or gpu_core_lists[0] for i in range(NFE)]
    client_cores=','.join(str(x) for x in allowed[gpu_total+NFE*fe_n:]) or fe_core_lists[-1]
    gpu_cores=gpu_core_lists[0]
    server_cores=gpu_cores
gpu_info=subprocess.run(['nvidia-smi','--query-gpu=name,clocks.max.sm,clocks.current.sm,power.limit','--format=csv,noheader,nounits'],capture_output=True,text=True).stdout.strip()
try:
    import hashlib, importlib.metadata as im
    pkgs=['torch','uvicorn','websockets','fastapi','numpy','pocket-tts','uvloop','httptools']
    vers={}
    for name in pkgs:
        try: vers[name]=im.version(name)
        except Exception: vers[name]='missing'
    srv_path='/root/arsenal/Code/batch/server.py'
    server_sha=sha=hashlib.sha256(open(srv_path,'rb').read()).hexdigest()[:16] if os.path.exists(srv_path) else 'missing'
    quota=''
    for q in ['/sys/fs/cgroup/cpu.max','/sys/fs/cgroup/cpu/cpu.cfs_quota_us']:
        if os.path.exists(q):
            try: quota=q+'='+open(q).read().strip(); break
            except Exception: pass
    print('ENVDIAG '+json.dumps({'versions':vers,'server_sha':sha,'gpu':gpu_info,'cpus':os.cpu_count(),'quota':quota,'split_frontends':NFE,'gpu_workers':NW}),flush=True)
except Exception as e:
    print('ENVDIAG_ERROR '+str(e)[:200],flush=True)
samples=[]; stop_sampler=threading.Event()
def sample_gpu():
    while not stop_sampler.is_set():
        try:
            raw=subprocess.run(['nvidia-smi','--query-gpu=utilization.gpu,clocks.sm,power.draw,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5).stdout.strip()
            if raw: samples.append(raw)
        except Exception: pass
        time.sleep(0.5)
sampler=threading.Thread(target=sample_gpu,daemon=True); sampler.start()
procs=[]; logs=[]
rows=[]
def _start(cmd, envv, logpath, cores=None):
    lg=open(logpath,'w'); logs.append(lg)
    c=['taskset','-c',cores]+cmd if cores else cmd
    p=subprocess.Popen(c,cwd=ROOT,env=envv,stdout=lg,stderr=subprocess.STDOUT)
    procs.append(p); return p
def _stop_all():
    for p in procs:
        try: p.send_signal(signal.SIGTERM)
        except Exception: pass
    for p in procs:
        try: p.wait(timeout=20)
        except Exception:
            try: p.kill()
            except Exception: pass
    for lg in logs:
        try: lg.close()
        except Exception: pass
try:
    if NFE<=1:
        _start([sys.executable,'-m','uvicorn','batch.server:app','--app-dir','Code','--host','127.0.0.1','--port','8081','--log-level','warning','--no-access-log','--ws-per-message-deflate','false','--loop','uvloop','--workers',str(SERVER_WORKERS)],env,'/tmp/ws_gate_server.log',server_cores)
        wait_ready(); print('READY',flush=True)
    else:
        socks=[]
        for w in range(NW):
            sock=f'/tmp/arsenal_worker_{w}.sock'
            wenv=env.copy(); wenv['ARSENAL_WORKER_SOCK']=sock; wenv['ARSENAL_WORKER_MODE']='gpu'
            wenv['PYTHONPATH']='Code'+((':'+wenv['PYTHONPATH']) if wenv.get('PYTHONPATH') else '')
            _start([sys.executable,'-m','batch.worker_service'],wenv,f'/tmp/ws_gate_worker_{w}.log',gpu_core_lists[w])
            socks.append(sock)
        for w,sock in enumerate(socks):
            for _ in range(600):
                if os.path.exists(sock): break
                time.sleep(0.5)
            else:
                raise RuntimeError(f'worker {w} socket not ready: '+open(f'/tmp/ws_gate_worker_{w}.log').read()[-2500:])
        bases=[]
        for i in range(NFE):
            port=8081+i
            fenv=env.copy(); fenv['ARSENAL_WORKER_SOCK']=socks[i%NW]; fenv['ARSENAL_WORKER_MODE']='frontend'
            fenv['PYTHONPATH']='Code'+((':'+fenv['PYTHONPATH']) if fenv.get('PYTHONPATH') else '')
            _start([sys.executable,'-m','uvicorn','batch.server:app','--app-dir','Code','--host','127.0.0.1','--port',str(port),'--log-level','warning','--no-access-log','--ws-per-message-deflate','false','--loop','uvloop'],fenv,f'/tmp/ws_gate_fe{i}.log',fe_core_lists[i])
            bases.append(f'http://127.0.0.1:{port}')
        for b0 in bases:
            base=b0
            wait_ready()
        base=bases[0]
        print('READY split='+str(NFE)+' workers='+str(NW)+' bases='+json.dumps(bases),flush=True)
        sm=subprocess.run(['taskset','-c',client_cores,sys.executable,'Code/probes/ws_burst_gate_client.py',
          '--url',bases[0],'--b','1','--repeats','1','--warmups','0','--mode','sentence',
          '--max-frames',str(MF),'--profile','v1','--text',TEXT,'--out','/tmp/ws_smoke.json','--timeout','20'],
          cwd=ROOT,capture_output=True,text=True,timeout=90)
        print('SMOKE rc='+str(sm.returncode)+' out='+(sm.stdout or '')[-600:]+' err='+(sm.stderr or '')[-600:],flush=True)
    for b in BATCHES:
        print('BSTART',b,flush=True)
        try:
            if NFE<=1:
                for _ in range(SERVER_WORKERS): drain()
            else:
                for b0 in bases:
                    try:
                        with urllib.request.urlopen(b0+'/debug/reset',timeout=10) as r: r.read()
                    except Exception: pass
            time.sleep(1)
            front_recv=None
            if NFE<=1:
                out=f'/tmp/ws_gate_{b}.json'
                subprocess.run(['taskset','-c',client_cores,sys.executable,'Code/probes/ws_burst_gate_client.py',
                  '--url','http://127.0.0.1:8081','--b',str(b),'--repeats','4','--warmups','2','--mode','sentence',
                  '--max-frames',str(MF),'--profile','v1','--text',TEXT,'--out',out,'--timeout','180'],
                  cwd=ROOT,check=True,capture_output=True,text=True,timeout=1200)
                d=json.load(open(out))
                m=getj('http://127.0.0.1:8081/metrics',10).get('metrics',{})
            else:
                import resource
                resource.setrlimit(resource.RLIMIT_NOFILE,(65536,65536))
                out=f'/tmp/ws_gate_{b}.json'
                subprocess.run(['taskset','-c',client_cores,sys.executable,'Code/probes/ws_burst_gate_client.py',
                  '--url',','.join(bases),'--b',str(b),'--repeats','4','--warmups','2','--mode','sentence',
                  '--reset-url',','.join(bases),
                  '--max-frames',str(MF),'--profile','v1','--text',TEXT,'--out',out,'--timeout','30'],
                  cwd=ROOT,check=True,capture_output=True,text=True,timeout=1200)
                d=json.load(open(out))
                ml=[getj(b0+'/metrics',10).get('metrics',{}) for b0 in bases]
                stats=__import__('statistics')
                def _agg(key,how='max'):
                    vals=[(x.get(key) or {}).get('p95') for x in ml]
                    vals=[v for v in vals if v is not None]
                    if not vals: return None
                    return max(vals) if how=='max' else stats.median(vals)
                m=ml[0]
                m['ws_send_to_recv_ms']={'p95':_agg('ws_send_to_recv_ms')}
                m['ws_text_to_submit_ms']={'p95':_agg('ws_text_to_submit_ms')}
                m['ws_prep_norm_ms']={'p95':_agg('ws_prep_norm_ms')}
                m['ws_prep_chunk_ms']={'p95':_agg('ws_prep_chunk_ms')}
                front_recv=[(x.get('ws_send_to_recv_ms') or {}).get('p95') for x in ml]
                worker_wait=[(x.get('batch_wait_ms') or {}).get('p95') for x in ml]
                worker_batch=[(x.get('batch_size') or {}).get('p50') for x in ml]
            row={'b':b,'p50':d.get('p50_of_p50'),'median_p95':d.get('median_p95'),
              'p95':d.get('p95_of_p95'),'errors':d.get('errors'),
              'connect_fail':d.get('connect_fail'),'rows':d.get('rows'),
              'send_start_p95':d.get('median_send_start_p95'),
              'send_done_p95':d.get('median_send_done_p95'),
              'send_spread':d.get('median_send_spread'),
               'wait_p95':(m.get('call_first_wait_ms') or {}).get('p95'),
               'batch_p50':(m.get('batch_size') or {}).get('p50'),
               'batch_p95':(m.get('batch_size') or {}).get('p95'),
               'batch_wait_p95':(m.get('batch_wait_ms') or {}).get('p95'),
               'batch_wall_p95':(m.get('batch_wall_ms') or {}).get('p95'),
               'stage_ms':m.get('stage_ms'),
               'batch_spread_p95':(m.get('batch_spread_ms') or {}).get('p95'),
               'send_to_recv_p95':(m.get('ws_send_to_recv_ms') or {}).get('p95'),
               'text_to_submit_p95':(m.get('ws_text_to_submit_ms') or {}).get('p95'),
               'prep_norm_p95':(m.get('ws_prep_norm_ms') or {}).get('p95'),
               'prep_chunk_p95':(m.get('ws_prep_chunk_ms') or {}).get('p95'),
               'tl_submit_to_batch_p95':(m.get('timeline_p95') or {}).get('submit_to_batch_start_ms'),
               'tl_batch_to_stream_p95':(m.get('timeline_p95') or {}).get('batch_start_to_stream_start_ms'),
               'active_call_sessions':m.get('active_call_sessions'),
               'vram_peak_mb':(m.get('vram_peak_mb') or {}).get('p95'),
               'frontend_recv_p95':front_recv,
               'worker_batch_wait_p95':worker_wait if NFE>1 else None,
               'worker_batch_p50':worker_batch if NFE>1 else None,
               'queue_depth':(m.get('queue_ms') or {}).get('count')}
            if d.get('parts'): row['parts']=d['parts']
            rows.append(row)
        except Exception as e:
            rows.append({'b':b,'error':str(e)[:300]})
        print(json.dumps(rows[-1]),flush=True)
    if True:
        for i in range(max(1,int(GPU_WORKERS))):
            p=f'/tmp/ws_gate_worker_{i}.log'
            try: print('WORKERLOG '+p+'\n'+open(p).read()[-9000:],flush=True)
            except Exception as e: print('WORKERLOG_ERR',p,str(e),flush=True)
finally:
    _stop_all()
stop_sampler.set(); sampler.join(timeout=2)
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
          'util_avg_pct':round(sum(v[0] for v in vals)/len(vals),1),
          'util_max_pct':max(v[0] for v in vals),
                      'clock_avg_mhz':round(sum(v[1] for v in vals)/len(vals),1),
          'clock_max_mhz':max(v[1] for v in vals),
          'power_avg_w':round(sum(v[2] for v in vals)/len(vals),1),
          'power_max_w':max(v[2] for v in vals),
          'mem_avg_mb':round(sum(v[3] for v in vals)/len(vals),1),
          'mem_max_mb':max(v[3] for v in vals)}

gates={}
gates_median={}
for g in GATES:
    passing=[r['b'] for r in rows if r.get('errors')==0 and r.get('p95') is not None and r['p95']<=g]
    gates[str(g)]=max(passing) if passing else None
    passing2=[r['b'] for r in rows if r.get('errors')==0 and r.get('median_p95') is not None and r['median_p95']<=g]
    gates_median[str(g)]=max(passing2) if passing2 else None
result={'mode':'sentence','max_frames':MF,'profile':'v1','text':TEXT,
 'gpu_info':gpu_info,'gpu_samples':gpu_summary,'server_sha':server_sha,
 'server_cores':server_cores,'client_cores':client_cores,
 'server_workers':SERVER_WORKERS,
 'gates_worst':gates,'gates_median':gates_median,'rows':rows,
 'ok':all(r.get('errors')==0 for r in rows)}
json.dump(result,open('/tmp/ws_gate_results.json','w'),indent=2)
print('DONE',flush=True)
"""
    if server_workers != 1:
        script = script.replace('SERVER_WORKERS=1', 'SERVER_WORKERS=%d' % server_workers, 1)
    if formation == 'fast':
        script = script.replace("'ARSENAL_CALL_FIRST_QUIET_MS':'50'", "'ARSENAL_CALL_FIRST_QUIET_MS':'20'", 1)
        script = script.replace("'ARSENAL_CALL_FIRST_HARD_CAP_MS':'300'", "'ARSENAL_CALL_FIRST_HARD_CAP_MS':'150'", 1)
        script = script.replace("'ARSENAL_CALL_FIRST_GRACE_MS':'20'", "'ARSENAL_CALL_FIRST_GRACE_MS':'0'", 1)
    if no_control:
        script = script.replace(
            "'ARSENAL_CHUNK_THREADS':'64',",
            "'ARSENAL_CHUNK_THREADS':'64','ARSENAL_WS_NO_CONTROL':'1',",
            1,
        )
    if frame_group != 4:
        script = script.replace(
            "'ARSENAL_CHUNK_THREADS':'64',",
            "'ARSENAL_CHUNK_THREADS':'64','ARSENAL_WS_FRAME_GROUP':'%d'," % frame_group,
            1,
        )
        script = script.replace(
            "'ARSENAL_IPC_FRAME_GROUP':'4'",
            "'ARSENAL_IPC_FRAME_GROUP':'%d'" % frame_group,
            1,
        )
    if batches.strip():
        vals = [int(x) for x in batches.replace(' ', '').split(',') if x]
        script = script.replace(
            'BATCHES=[64,96,128,160,192,224,256,288,320]',
            'BATCHES=%r' % vals,
            1,
        )
    script = script.replace('SPLIT_FRONTENDS=0', 'SPLIT_FRONTENDS=%d' % int(split_frontends), 1)
    script = script.replace('GPU_WORKERS=1', 'GPU_WORKERS=%d' % int(gpu_workers), 1)
    if hard_cap_ms > 0:
        script = __import__("re").sub(
            r"'ARSENAL_CALL_FIRST_HARD_CAP_MS':'\d+'",
            "'ARSENAL_CALL_FIRST_HARD_CAP_MS':'%d'" % int(hard_cap_ms),
            script,
            count=1,
        )
    if compile_mode:
        script = script.replace(
            "'ARSENAL_COMPILE':''",
            "'ARSENAL_COMPILE':'%s'" % str(compile_mode).replace("'", ""),
            1,
        )
        script = script.replace("'ARSENAL_PROFILE':''", "'TORCH_LOGS':'graph_breaks','ARSENAL_PROFILE':''", 1)
    if profile_batch:
        script = script.replace("'ARSENAL_PROFILE':''", "'ARSENAL_PROFILE':'1'", 1)
    if fp8:
        script = script.replace("'ARSENAL_FP8':''", "'ARSENAL_FP8':'1'", 1)
    Path('/tmp/run_ws_gate.py').write_text(script)
    run_log = Path('/tmp/ws_gate_run.log')
    with run_log.open('w') as lf:
        proc = subprocess.Popen(
            [sys.executable, "/tmp/run_ws_gate.py"],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

        def _pump() -> None:
            assert proc.stdout is not None
            for line in proc.stdout:
                print(line, end="", flush=True)
                lf.write(line)
                lf.flush()

        pump = threading.Thread(target=_pump, daemon=True)
        pump.start()
        rc = proc.wait(timeout=5400)
        pump.join(timeout=5)
    result_path = Path("/tmp/ws_gate_results.json")
    if result_path.exists():
        result = json.loads(result_path.read_text())
    else:
        def _tail(path: str, n: int = 4000) -> str:
            p = Path(path)
            return p.read_text()[-n:] if p.exists() else ""
        result = {
            "error": "no_results",
            "returncode": rc,
            "run_log": _tail('/tmp/ws_gate_run.log', 6000),
            "worker_log": _tail('/tmp/ws_gate_worker.log'),
            "frontend_logs": [_tail(f'/tmp/ws_gate_fe{i}.log', 2000) for i in range(2)],
        }
    print(json.dumps(result, indent=2), flush=True)
    return result


@dev.function(
    image=image,
    gpu="L4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=600,
)
def server_log_probe() -> dict:
    """Start the serving process on L4 and return readiness plus the log tail."""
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
            "ARSENAL_MAX_ROWS": "2048",
            "ARSENAL_MAX_BATCH": "2048",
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
