"""Arsenal TTS Modal app: one T4, one bounded batch worker.

Deploy the serving app:
    modal deploy Code/deploy/modal_app.py

Build the voice cache and profiles once (dev app):
    modal run Code/deploy/modal_app.py::build_assets

Run helpers (dev app, does not stop the serving app):
    modal run Code/deploy/modal_app.py::probe
    modal run Code/deploy/modal_app.py::direct_bench --bs 32

Stop the serving app and the GPU when idle:
    modal app stop arsenal-tts-t4
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import modal

from modal_common import (
    ASSETS_DIR,
    BUILD_VERSION,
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

APP_NAME = "arsenal-tts-t4"
DEV_NAME = "arsenal-tts-dev"
app = modal.App(APP_NAME)
dev = modal.App(DEV_NAME)
image = dev_image.add_local_file(
    "Code/deploy/modal_common.py", remote_path="/root/modal_common.py"
)
serve_runtime_image = serve_image.add_local_file(
    "Code/deploy/modal_common.py", remote_path="/root/modal_common.py"
)


@dev.function(
    image=image,
    gpu="T4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    timeout=1200,
)
def build_assets() -> str:
    """Build voice cache and profiles into the persistent Volume. Idempotent."""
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


@dev.function(image=image, timeout=1800, cpu=4, memory=8192)
def probe(
    bursts: int = 2,
    per_burst: int = 224,
    single_profile: str = "v1",
    limits: int = 256,
    out: str = "/tmp/probe.json",
) -> int:
    """Co-located load prober. Runs in the same Modal region as serve."""
    import os
    import subprocess

    e = dict(os.environ)
    e.update(
        {
            "ARSENAL_LOAD_BASE": "https://tushar-ps2--arsenal-tts-t4-serve.us-east.modal.run",
            "ARSENAL_LOAD_BURSTS": str(bursts),
            "ARSENAL_LOAD_PER_BURST": str(per_burst),
            "ARSENAL_LOAD_LIMITS": str(limits),
            "ARSENAL_LOAD_OUT": out,
        }
    )
    if single_profile == "none":
        e.pop("ARSENAL_LOAD_SINGLE_PROFILE", None)
        e["ARSENAL_LOAD_PROFILES"] = "0"
    else:
        e["ARSENAL_LOAD_SINGLE_PROFILE"] = single_profile
    result = subprocess.run(
        ["python", "Code/probes/probe_http_load.py"], cwd="/root/arsenal", env=e
    )
    if os.path.exists(out):
        print(open(out).read())
    return result.returncode


@dev.function(
    image=image,
    gpu="T4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    timeout=1800,
)
def direct_bench(bs: int = 32, bursts: int = 3) -> dict:
    """Direct BatchedStream first-emit test on a Modal T4, no HTTP."""
    import sys
    import time

    import torch

    sys.path.insert(0, CODE_DIR)
    from batch.server import Settings, TTSEngine

    texts = [
        "Hello there.",
        "The quick brown fox jumps over the lazy dog near the river.",
        "This is a longer sentence that has several words and needs more frames to finish.",
        "Namaste, this is a test sentence for the direct bench.",
    ] * ((bs // 4) + 1)
    texts = texts[:bs]

    engine = TTSEngine(Settings())
    engine.load()
    out: dict[str, float] = {}
    for burst in range(bursts):
        first: dict[int, float] = {}

        def cb(row: int, frame, elapsed: float) -> None:
            first.setdefault(int(row), elapsed * 1000.0)

        start = time.perf_counter()
        engine.stream.stream(texts, on_chunk=cb)
        wall = (time.perf_counter() - start) * 1000.0
        vals = sorted(first.values())
        out[f"burst_{burst}_p50_ms"] = round(vals[len(vals) // 2], 2)
        out[f"burst_{burst}_p95_ms"] = round(vals[min(len(vals) - 1, int(len(vals) * 0.95))], 2)
        out[f"burst_{burst}_max_ms"] = round(vals[-1], 2)
        out[f"burst_{burst}_wall_ms"] = round(wall, 2)
        out[f"burst_{burst}_rows"] = len(vals)
    torch.cuda.synchronize()
    print(out)
    return out


@app.function(
    image=serve_runtime_image,
    gpu="T4",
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
    gpu="T4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=7200,
)
def call_probe() -> dict:
    """Run call-mode burst+poisson on Modal T4 with current code."""
    import json
    import os
    import subprocess
    import sys
    from pathlib import Path

    sys.path.insert(0, CODE_DIR)
    os.chdir("/root/arsenal")
    # one server, many cases
    script = r"""
import os,sys,json,time,subprocess,signal,urllib.request
ROOT='/root/arsenal'; base='http://127.0.0.1:8081'
TEXT='Hey Sam, traffic is heavy near Market Street, please wait by the gate.'
def wait_ready(timeout=300):
    d=time.monotonic()+timeout
    while time.monotonic()<d:
        try:
            with urllib.request.urlopen(base+'/health',timeout=5) as r:
                if json.loads(r.read()).get('ready'): return True
        except: pass
        time.sleep(0.5)
    raise RuntimeError('not ready')
def getj(url,timeout=30):
    with urllib.request.urlopen(url,timeout=timeout) as r: return json.loads(r.read())
def drain():
    try: getj(base+'/debug/drain?timeout=60',90)
    except Exception as e: print('drain',e,flush=True)
    for _ in range(60):
        try:
            m=getj(base+'/metrics',10); q=m.get('queue_depth',{}); a=int(m.get('active_call_sessions',0))
            qn=sum(int(q.get(k,0)) for k in ['call_first','call_cont','normal']) if isinstance(q,dict) else 0
            if qn==0 and a==0: return True
        except: pass
        time.sleep(0.5)
    return False
def run(cmd,out,timeout_s=180):
    try:
        subprocess.run(cmd,cwd=ROOT,check=False,capture_output=True,text=True,timeout=timeout_s)
        return json.load(open(out)) if os.path.exists(out) else {'error':'no_out'}
    except subprocess.TimeoutExpired:
        return {'error':'timeout'}
    except Exception as e:
        return {'error':str(e)}
env=os.environ.copy(); env.update({
 'CUDA_VISIBLE_DEVICES':'0','PYTHONUNBUFFERED':'1','ARSENAL_DEBUG':'1','ARSENAL_TIMELINE':'1',
 'PYTORCH_CUDA_ALLOC_CONF':'expandable_segments:True',
 'ARSENAL_MAX_QUEUE':'16384','ARSENAL_MAX_ROWS':'2048','ARSENAL_MAX_BATCH':'2048','ARSENAL_MAX_FRAMES':'192',
 'ARSENAL_BATCH_WINDOW_MS':'150','ARSENAL_BATCH_TARGET':'2048',
 'ARSENAL_CALL_FIRST_QUIET_MS':'50','ARSENAL_CALL_FIRST_HARD_CAP_MS':'300','ARSENAL_CALL_FIRST_GRACE_MS':'20',
 'ARSENAL_CALL_FIRST_MAX_BATCH':'2048','ARSENAL_CALL_FIRST_BUCKETS':'1',
 'ARSENAL_PREWARM':'1','ARSENAL_PREWARM_B':'192','ARSENAL_CALL_PAUSE_MAX_MS':'250'})
log=open('/tmp/fm.log','w')
srv=subprocess.Popen(['taskset','-c','0-3',sys.executable,'-m','uvicorn','batch.server:app','--app-dir','Code','--host','127.0.0.1','--port','8081','--log-level','warning','--no-access-log'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
results={'burst':[],'poisson':[],'compress_ms_per_1p5s':9.7}
try:
    wait_ready(); print('READY',flush=True)
    for b in [64,128,192,256]:
        drain(); time.sleep(1)
        out=f'/tmp/burst_{b}.json'
        d=run(['taskset','-c','4-7',sys.executable,'Code/probes/call_load_client.py','--url',base,'--mode','burst','--b',str(b),'--repeats','3','--warmups','2','--max-frames','96','--profile','v1','--text',TEXT,'--out',out],out,300)
        m=getj(base+'/metrics'); bs=m.get('metrics',{}).get('batch_size',{}); bw=m.get('metrics',{}).get('batch_wall_ms',{}).get('p95')
        row={'case':f'burst_b{b}','p50':d.get('p50_of_p50'),'p95':d.get('p95_of_p95'),'median_p95':d.get('median_p95'),'errors':d.get('errors'),'batches_per_rep':(bs.get('count',0)/5 if bs.get('count') else None),'batch_wall_p95':bw}
        if 'error' in d: row['err']=d['error']
        results['burst'].append(row); print(json.dumps(row),flush=True)
    for rate in [64,128,192]:
        drain(); time.sleep(1)
        out=f'/tmp/pois_{rate}.json'
        d=run(['taskset','-c','4-7',sys.executable,'Code/probes/pc_poisson.py','--url',base,'--sessions',str(max(rate,64)),'--rate',str(rate),'--duration','20','--mf','96','--profile','v1','--out',out,'--text',TEXT],out,300)
        fb=d.get('first_byte',{})
        row={'case':f'poisson_{rate}','p50':fb.get('p50'),'p95':fb.get('p95'),'errors':d.get('errors'),'completed':d.get('completed')}
        if 'error' in d: row['err']=d['error']
        results['poisson'].append(row); print(json.dumps(row),flush=True)
    json.dump(results,open('/tmp/fm_results.json','w'),indent=2)
    print('DONE',flush=True)
finally:
    srv.send_signal(signal.SIGTERM)
    try: srv.wait(timeout=20)
    except: srv.kill()
    log.close()

"""
    Path('/tmp/run_modal.py').write_text(script)
    # ensure pc_poisson in image
    r = subprocess.run([sys.executable,'/tmp/run_modal.py'], text=True, timeout=3600)
    print('RC',r.returncode)
    p=Path('/tmp/fm_results.json')
    return json.loads(p.read_text()) if p.exists() else {'error':'no_results','stdout':r.stdout[-2000:],'stderr':r.stderr[-2000:]}


@dev.function(
    image=image,
    gpu="T4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=40,
    memory=16384,
    timeout=7200,
)
def ws_gate_probe(batches: str = "", formation: str = "", server_workers: int = 1, no_control: bool = False) -> dict:
    """Run a pre-connected WebSocket TTFA sweep inside one Modal T4."""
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
SERVER_WORKERS=1

def getj(url,timeout=30):
    with urllib.request.urlopen(url,timeout=timeout) as r:
        return json.loads(r.read().decode())

def wait_ready(timeout=300):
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
 'ARSENAL_CALL_FIRST_QUIET_MS':'50','ARSENAL_CALL_FIRST_HARD_CAP_MS':'300',
 'ARSENAL_CALL_FIRST_GRACE_MS':'20',
 'ARSENAL_CHUNK_THREADS':'64',
 'ARSENAL_PREWARM':'1','ARSENAL_PREWARM_B':'192'})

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
srv=subprocess.Popen(['taskset','-c','0-3',sys.executable,'-m','uvicorn','batch.server:app',
 '--app-dir','Code','--host','127.0.0.1','--port','8081','--log-level','warning','--no-access-log',
 '--ws-per-message-deflate','false','--loop','uvloop','--workers',str(SERVER_WORKERS)],
 cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
rows=[]
try:
    wait_ready(); print('READY',flush=True)
    try:
        import hashlib, importlib.metadata as im
        pkgs = ['torch','uvicorn','websockets','fastapi','numpy','pocket-tts','uvloop','httptools']
        vers = {}
        for name in pkgs:
            try: vers[name] = im.version(name)
            except Exception: vers[name] = 'missing'
        srv_path = '/root/arsenal/Code/batch/server.py'
        sha = hashlib.sha256(open(srv_path,'rb').read()).hexdigest()[:16] if os.path.exists(srv_path) else 'missing'
        gpu = subprocess.run(['nvidia-smi','--query-gpu=name,driver_version,clocks.max.sm,clocks.current.sm,power.limit','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=10).stdout.strip()
        quota = ''
        for q in ['/sys/fs/cgroup/cpu.max','/sys/fs/cgroup/cpu/cpu.cfs_quota_us']:
            if os.path.exists(q):
                try: quota = q + '=' + open(q).read().strip(); break
                except Exception: pass
        print('ENVDIAG ' + json.dumps({'versions':vers,'server_sha':sha,'gpu':gpu,'cpus':os.cpu_count(),'quota':quota}),flush=True)
    except Exception as e:
        print('ENVDIAG_ERROR ' + str(e)[:200],flush=True)
    for b in BATCHES:
        for _ in range(SERVER_WORKERS): drain()
        time.sleep(1)
        out=f'/tmp/ws_gate_{b}.json'
        try:
            subprocess.run(['taskset','-c','4-7',sys.executable,'Code/probes/ws_burst_gate_client.py',
              '--url',base,'--b',str(b),'--repeats','4','--warmups','2','--mode','sentence',
              '--max-frames',str(MF),'--profile','v1','--text',TEXT,'--out',out,'--timeout','180'],
              cwd=ROOT,check=True,capture_output=True,text=True,timeout=1200)
            d=json.load(open(out))
            m=getj(base+'/metrics',10).get('metrics',{})
            rows.append({'b':b,'p50':d.get('p50_of_p50'),'median_p95':d.get('median_p95'),
              'p95':d.get('p95_of_p95'),'errors':d.get('errors'),
              'connect_fail':d.get('connect_fail'),'rows':d.get('rows'),
              'send_start_p95':d.get('median_send_start_p95'),
              'send_done_p95':d.get('median_send_done_p95'),
              'send_spread':d.get('median_send_spread'),
              'wait_p95':(m.get('call_first_wait_ms') or {}).get('p95'),
              'batch_p50':(m.get('batch_size') or {}).get('p50'),
               'batch_p95':(m.get('batch_size') or {}).get('p95'),
               'handler_p95':(m.get('handler_offset_ms') or {}).get('p95'),
               'chunks_p95':(m.get('chunks_offset_ms') or {}).get('p95'),
               'submit_p95':(m.get('submit_offset_ms') or {}).get('p95'),
               'arrival_p95':(m.get('arrival_ms') or {}).get('p95'),
               'batch_spread_p95':(m.get('batch_spread_ms') or {}).get('p95'),
               'batch_wait_p95':(m.get('batch_wait_ms') or {}).get('p95'),
               'batch_wall_p95':(m.get('batch_wall_ms') or {}).get('p95'),
               'after_emit_p95':(m.get('ws_after_emit_ms') or {}).get('p95'),
               'ws_job_wait_p95':(m.get('ws_job_wait_ms') or {}).get('p95'),
               'text_to_first_p95':(m.get('ws_text_to_first_byte_ms') or {}).get('p95'),
               'text_to_submit_p95':(m.get('ws_text_to_submit_ms') or {}).get('p95'),
               'send_to_recv_p95':(m.get('ws_send_to_recv_ms') or {}).get('p95'),
              'tl_handler_to_first_p95':(m.get('timeline_p95') or {}).get('handler_to_first_byte_ms'),
              'tl_submit_to_batch_p95':(m.get('timeline_p95') or {}).get('submit_to_batch_start_ms'),
              'tl_batch_to_stream_p95':(m.get('timeline_p95') or {}).get('batch_start_to_stream_start_ms'),
              'tl_stream_to_emit_p95':(m.get('timeline_p95') or {}).get('stream_start_to_first_emit_ms'),
              'tl_emit_to_loop_p95':(m.get('timeline_p95') or {}).get('first_emit_to_loop_delivered_ms'),
              'tl_loop_to_sent_p95':(m.get('timeline_p95') or {}).get('loop_delivered_to_first_byte_sent_ms'),
               'prep_norm_p95':(m.get('ws_prep_norm_ms') or {}).get('p95'),
               'prep_stream_p95':(m.get('ws_prep_stream_ms') or {}).get('p95'),
               'prep_est_p95':(m.get('ws_prep_est_ms') or {}).get('p95'),
               'prep_chunk_p95':(m.get('ws_prep_chunk_ms') or {}).get('p95'),
               'prep_submit_p95':(m.get('ws_prep_submit_ms') or {}).get('p95'),
               'ws_pcm_p95':(m.get('ws_pcm_ms') or {}).get('p95'),
               'ws_send_p95':(m.get('ws_send_ms') or {}).get('p95'),
               'call_first_p95':(m.get('call_first_ms') or {}).get('p95'),
               'call_first_wait_p95':(m.get('call_first_wait_ms') or {}).get('p95')})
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
 'gpu_samples':gpu_summary,'gates_worst':gates,'gates_median':gates_median,'rows':rows,
 'ok':all(r.get('errors')==0 for r in rows)}
json.dump(result,open('/tmp/ws_gate_results.json','w'),indent=2)
print('DONE',flush=True)
"""
    if no_control:
        script = script.replace(
            "'ARSENAL_CHUNK_THREADS':'64',",
            "'ARSENAL_CHUNK_THREADS':'64','ARSENAL_WS_NO_CONTROL':'1',",
            1,
        )
    if server_workers != 1:
        script = script.replace('SERVER_WORKERS=1', 'SERVER_WORKERS=%d' % server_workers, 1)
    if batches.strip():
        vals = [int(x) for x in batches.replace(' ', '').split(',') if x]
        script = script.replace('BATCHES=[64,96,128,160,192,224,256,288,320]', 'BATCHES=%r' % vals, 1)
    if formation == 'normal':
        script = script.replace("'ARSENAL_CALL_FIRST_QUIET_MS':'50'", "'ARSENAL_CALL_FIRST_QUIET_MS':'0'", 1)
        script = script.replace("'ARSENAL_CALL_FIRST_HARD_CAP_MS':'300'", "'ARSENAL_CALL_FIRST_HARD_CAP_MS':'0'", 1)
        script = script.replace("'ARSENAL_CALL_FIRST_GRACE_MS':'20'", "'ARSENAL_CALL_FIRST_GRACE_MS':'0'", 1)
    if formation == 'mid':
        script = script.replace("'ARSENAL_CALL_FIRST_HARD_CAP_MS':'300'", "'ARSENAL_CALL_FIRST_HARD_CAP_MS':'170'", 1)
    Path('/tmp/run_ws_gate.py').write_text(script)
    r = subprocess.run([sys.executable, "/tmp/run_ws_gate.py"], text=True, timeout=5400)
    p = Path("/tmp/ws_gate_results.json")
    if p.exists():
        result = json.loads(p.read_text())
        print(json.dumps(result, indent=2), flush=True)
        return result
    err = {"error": "no_results", "stdout": r.stdout[-3000:], "stderr": r.stderr[-3000:]}
    print(json.dumps(err, indent=2), flush=True)
    return err


@dev.function(
    image=image,
    gpu="T4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=3600,
)
def sentence24_gate_probe() -> dict:
    """One 200 ms gate case: sentence tier, 24 frames, conditioned profile v1."""
    import json
    import os
    import signal
    import subprocess
    import sys
    import urllib.request
    from pathlib import Path

    script = r"""
import json,os,signal,subprocess,sys,time,urllib.request
ROOT='/root/arsenal'; base='http://127.0.0.1:8081'
TEXT='Hello, can you hear me clearly right now?'
B=128; WARMUPS=2; REPS=4; MODE='sentence'; MF=24; PROFILE='v1'; GATE=200

def getj(url,timeout=30):
    with urllib.request.urlopen(url,timeout=timeout) as r:
        return json.loads(r.read().decode())

def wait_ready(timeout=300):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            if getj(base+'/health',5).get('ready'): return True
        except Exception: pass
        time.sleep(0.5)
    raise RuntimeError('not ready')

env=os.environ.copy(); env.update({
 'CUDA_VISIBLE_DEVICES':'0','PYTHONUNBUFFERED':'1','ARSENAL_DEBUG':'1','ARSENAL_TIMELINE':'1',
 'PYTORCH_CUDA_ALLOC_CONF':'expandable_segments:True',
 'ARSENAL_MAX_QUEUE':'16384','ARSENAL_MAX_ROWS':'2048','ARSENAL_MAX_BATCH':'2048','ARSENAL_MAX_FRAMES':'192',
 'ARSENAL_BATCH_WINDOW_MS':'150','ARSENAL_BATCH_TARGET':'2048',
 'ARSENAL_CALL_STREAM_MODE':'sentence','ARSENAL_CALL_FIRST_MAX_BATCH':'2048',
 'ARSENAL_CALL_FIRST_MAX_FRAMES':str(MF),'ARSENAL_CALL_CONT_MAX_FRAMES':'192',
 'ARSENAL_PREWARM':'1','ARSENAL_PREWARM_B':'192'})

log=open('/tmp/sentence24_server.log','w')
srv=subprocess.Popen(['taskset','-c','0-3',sys.executable,'-m','uvicorn','batch.server:app',
 '--app-dir','Code','--host','127.0.0.1','--port','8081','--log-level','warning','--no-access-log'],
 cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
try:
    wait_ready(); print('READY',flush=True)
    out='/tmp/sentence24_case.json'
    r=subprocess.run(['taskset','-c','4-7',sys.executable,'Code/probes/ws_burst_gate_client.py',
      '--url',base,'--b',str(B),'--repeats',str(REPS),'--warmups',str(WARMUPS),
      '--mode',MODE,'--max-frames',str(MF),'--profile',PROFILE,'--text',TEXT,
      '--out',out,'--timeout','180'],cwd=ROOT,capture_output=True,text=True,timeout=1200)
    d=json.load(open(out))
    m=getj(base+'/metrics',10)
    result={'ok':r.returncode==0,'mode':MODE,'first_frames':MF,'profile':PROFILE,'b':B,
      'gate_ms':GATE,'p50_of_p50':d.get('p50_of_p50'),'median_p95':d.get('median_p95'),
      'worst_p95':d.get('p95_of_p95'),'errors':d.get('errors'),
      'connect_fail':d.get('connect_fail'),'rows':d.get('rows'),
      'pass_worst':bool(d.get('p95_of_p95') is not None and d['p95_of_p95']<=GATE and d.get('errors')==0),
      'pass_median':bool(d.get('median_p95') is not None and d['median_p95']<=GATE and d.get('errors')==0),
      'server_call_first_p95':m.get('metrics',{}).get('call_first_ms',{}).get('p95'),
      'server_call_first_wait_p95':m.get('metrics',{}).get('call_first_wait_ms',{}).get('p95')}
    print(json.dumps(result),flush=True)
finally:
    srv.send_signal(signal.SIGTERM)
    try: srv.wait(timeout=30)
    except Exception: srv.kill()
    log.close()
json.dump(result,open('/tmp/sentence24_result.json','w'),indent=2)
print('DONE',flush=True)
"""
    Path('/tmp/run_sentence24.py').write_text(script)
    r = subprocess.run([sys.executable, "/tmp/run_sentence24.py"], text=True, timeout=1800)
    p = Path("/tmp/sentence24_result.json")
    if p.exists():
        return json.loads(p.read_text())
    return {"error": "no_results", "stdout": r.stdout[-3000:], "stderr": r.stderr[-3000:]}


@dev.function(
    image=image,
    gpu="T4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=3600,
)
def sentence24_gate_local_formation(pinning: str = "local") -> dict:
    """A/B: same case, but StageSet quiet formation and CPU pinning."""
    import json
    import subprocess
    import sys
    from pathlib import Path

    script = r"""
import json,os,signal,subprocess,sys,time,urllib.request
ROOT='/root/arsenal'; base='http://127.0.0.1:8081'
TEXT='Hello, can you hear me clearly right now?'
B=128; WARMUPS=2; REPS=4; MODE='sentence'; MF=24; PROFILE='v1'; GATE=200

def getj(url,timeout=30):
    with urllib.request.urlopen(url,timeout=timeout) as r:
        return json.loads(r.read().decode())

def wait_ready(timeout=300):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            if getj(base+'/health',5).get('ready'): return True
        except Exception: pass
        time.sleep(0.5)
    raise RuntimeError('not ready')

env=os.environ.copy(); env.update({
 'CUDA_VISIBLE_DEVICES':'0','PYTHONUNBUFFERED':'1','ARSENAL_DEBUG':'1','ARSENAL_TIMELINE':'1',
 'PYTORCH_CUDA_ALLOC_CONF':'expandable_segments:True',
 'ARSENAL_MAX_QUEUE':'16384','ARSENAL_MAX_ROWS':'2048','ARSENAL_MAX_BATCH':'2048','ARSENAL_MAX_FRAMES':'192',
 'ARSENAL_BATCH_WINDOW_MS':'150','ARSENAL_BATCH_TARGET':'2048',
 'ARSENAL_CALL_STREAM_MODE':'sentence','ARSENAL_CALL_FIRST_MAX_BATCH':'2048',
 'ARSENAL_CALL_FIRST_SUB_BATCH':'640',
 'ARSENAL_CALL_FIRST_MAX_FRAMES':str(MF),'ARSENAL_CALL_CONT_MAX_FRAMES':'192',
 'ARSENAL_CALL_FIRST_QUIET_MS':'50','ARSENAL_CALL_FIRST_HARD_CAP_MS':'300',
 'ARSENAL_CALL_FIRST_GRACE_MS':'20','ARSENAL_CALL_FIRST_BUCKETS':'1',
 'ARSENAL_PREWARM':'1','ARSENAL_PREWARM_B':'192'})

log=open('/tmp/sentence24_local_server.log','w')
srv=subprocess.Popen(['taskset','-c','0-2',sys.executable,'-m','uvicorn','batch.server:app',
 '--app-dir','Code','--host','127.0.0.1','--port','8081','--log-level','warning','--no-access-log'],
 cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
try:
    wait_ready(); print('READY',flush=True)
    out='/tmp/sentence24_local_case.json'
    r=subprocess.run(['taskset','-c','3',sys.executable,'Code/probes/ws_burst_gate_client.py',
      '--url',base,'--b',str(B),'--repeats',str(REPS),'--warmups',str(WARMUPS),
      '--mode',MODE,'--max-frames',str(MF),'--profile',PROFILE,'--text',TEXT,
      '--out',out,'--timeout','180'],cwd=ROOT,capture_output=True,text=True,timeout=1200)
    d=json.load(open(out))
    m=getj(base+'/metrics',10); mm=m.get('metrics',{})
    result={'ok':r.returncode==0,'mode':MODE,'first_frames':MF,'profile':PROFILE,'b':B,
      'gate_ms':GATE,'formation':'local_quiet','p50_of_p50':d.get('p50_of_p50'),
      'median_p95':d.get('median_p95'),'worst_p95':d.get('p95_of_p95'),
      'errors':d.get('errors'),'connect_fail':d.get('connect_fail'),'rows':d.get('rows'),
      'pass_worst':bool(d.get('p95_of_p95') is not None and d['p95_of_p95']<=GATE and d.get('errors')==0),
      'pass_median':bool(d.get('median_p95') is not None and d['median_p95']<=GATE and d.get('errors')==0),
      'server_call_first_p95':mm.get('call_first_ms',{}).get('p95'),
      'server_call_first_wait_p95':mm.get('call_first_wait_ms',{}).get('p95'),
      'server_batch_wait_p95':mm.get('batch_wait_ms',{}).get('p95'),
      'server_batch_size_p50':mm.get('batch_size',{}).get('p50')}
    print(json.dumps(result),flush=True)
finally:
    srv.send_signal(signal.SIGTERM)
    try: srv.wait(timeout=30)
    except Exception: srv.kill()
    log.close()
json.dump(result,open('/tmp/sentence24_local_result.json','w'),indent=2)
print('DONE',flush=True)
"""
    if pinning == "original":
        script = script.replace("'taskset','-c','0-2'", "'taskset','-c','0-3'")
        script = script.replace("'taskset','-c','3'", "'taskset','-c','4-7'")
    Path('/tmp/run_sentence24_local.py').write_text(script)
    r = subprocess.run([sys.executable, "/tmp/run_sentence24_local.py"], text=True, timeout=1800)
    p = Path("/tmp/sentence24_local_result.json")
    if p.exists():
        return json.loads(p.read_text())
    return {"error": "no_results", "stdout": r.stdout[-3000:], "stderr": r.stderr[-3000:]}





@app.local_entrypoint()
def add_voice_cli(voice_id: str, wav: str, kind: str = "profile") -> None:
    """Upload a local WAV and register it: modal run ...::add_voice_cli --voice-id x --wav y.wav"""
    from pathlib import Path

    data = Path(wav).read_bytes()
    result = add_voice.remote(voice_id, data, Path(wav).suffix, kind)
    print(result)


@dev.function(
    image=image,
    gpu="T4",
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
    """Upload assets: modal run ...::sync_assets_cli --normalize path --translit-dir path"""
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
    gpu="T4",
    volumes={CACHE_DIR: cache},
    env=common_env,
    cpu=8,
    memory=16384,
    timeout=3600,
)
def voice_memory_probe(
    profile: str = f"{PROFILES}/v1.pt",
    steps: str = "1,2,4,8,16,32,64",
) -> dict:
    """Measure VRAM per conditioned profile stream on T4."""
    import json
    import os
    import sys
    import threading
    from pathlib import Path

    import torch

    sys.path.insert(0, CODE_DIR)
    from batch.batched_stream import BatchedStream
    from batch.fp16 import enable_fp16_backbone
    from batch.fp16_weights import load_fp16_weights
    from pocket_tts import TTSModel

    model_dir = "/root/arsenal/Code/model"
    old = os.getcwd()
    os.chdir(model_dir)
    streams = []
    try:
        model = TTSModel.load_model(config="config.yaml").to("cuda").eval()
        enable_fp16_backbone(model, mimi_fp16=True)
        weights = Path("fp16_weights.pt")
        if weights.exists():
            load_fp16_weights(model, weights)
        torch.cuda.synchronize()
        base_alloc = torch.cuda.memory_allocated() / 1024**2
        base_reserved = torch.cuda.memory_reserved() / 1024**2
        points = []
        targets = sorted({int(x) for x in steps.split(",") if x.strip()})
        for target in targets:
            try:
                while len(streams) < target:
                    stream = BatchedStream(
                        model,
                        voice_profile=profile,
                        max_tokens=120,
                        max_first_tokens=16,
                        max_allowed_frames=192,
                    )
                    stream.stream(["Ready."], max_frames=1)
                    streams.append(stream)
                torch.cuda.synchronize()
                alloc = torch.cuda.memory_allocated() / 1024**2
                reserved = torch.cuda.memory_reserved() / 1024**2
                points.append(
                    {
                        "voices": target,
                        "alloc_mb": round(alloc, 1),
                        "reserved_mb": round(reserved, 1),
                        "delta_alloc_mb": round(alloc - base_alloc, 1),
                        "per_voice_alloc_mb": round((alloc - base_alloc) / target, 2),
                        "threads": threading.active_count(),
                    }
                )
            except torch.cuda.OutOfMemoryError:
                points.append({"voices": target, "oom": True})
                break
        total_mb = torch.cuda.get_device_properties(0).total_memory / 1024**2
        last = next((p for p in reversed(points) if "per_voice_alloc_mb" in p), None)
        per_voice = last["per_voice_alloc_mb"] if last else None
        out = {
            "gpu": torch.cuda.get_device_name(0),
            "total_mb": round(total_mb, 1),
            "baseline_alloc_mb": round(base_alloc, 1),
            "baseline_reserved_mb": round(base_reserved, 1),
            "points": points,
            "per_voice_alloc_mb": per_voice,
            "recommended_t4_16gb": int((total_mb * 0.70 - base_alloc) / per_voice) if per_voice else None,
            "recommended_l4_24gb": int((24576 - base_alloc) * 0.70 / per_voice) if per_voice else None,
        }
        print(json.dumps(out, indent=2))
        return out
    finally:
        try:
            del streams
        except Exception:
            pass
        torch.cuda.empty_cache()
        os.chdir(old)
