"""RunPod GPU for cinematic studios: one pod per render job, deleted the moment the job ends, or after 5 idle minutes.

  python3 -m studio.gpupod up <aid>                 start a pod on the agent's chosen card and load its model there
  python3 -m studio.gpupod run <aid> "<command>"    run a shell command on the pod (the pod counts as busy while it runs)
  python3 -m studio.gpupod put <aid> <local> <remote>     copy a file or folder to the pod
  python3 -m studio.gpupod get <aid> <remote> <local>     copy a file or folder back
  python3 -m studio.gpupod down <aid>               delete the pod now (billing stops)
  python3 -m studio.gpupod status                   pods Neesmo knows about
  python3 -m studio.gpupod sweep                    delete idle pods and stray neesmo-* pods (the server runs it each tick)

Billing: RunPod bills a pod by the second while it exists, so 20 minutes costs 20 minutes. Neesmo DELETES pods
(terminate), never just stops them: a stopped pod still pays for its disk. No network volume is used, so the model
downloads again on each new pod (a few minutes on RunPod's fast network) and nothing is billed between jobs.

Idle: every up/run/put/get marks the pod as used (a running command keeps marking it). A watchdog started with the pod
deletes it once nothing used it for IDLE seconds; `sweep` does the same as a backup and removes neesmo-* pods Neesmo lost
track of. The pipeline calls `release(aid)` when the producer's turn ends.
"""
import fcntl
import json
import os
import shlex
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from . import channel, render, state

IDLE = int(os.environ.get("NEESMO_GPU_IDLE", "300"))   # seconds without use before a pod is deleted
BOOT_TIMEOUT = 360              # seconds for a pod to come up and answer ssh, else try another place
IMAGE = "runpod/pytorch:3.1.0-cu1290-torch290-ubuntu2404"   # CUDA 12.9: also runs Blackwell cards (5090, PRO 6000)
MODELS_DIR = "/workspace/models"
API = "https://api.runpod.io/graphql"
DB = state.DIR / "gpupods.json"
KEY = state.DIR / "runpod_ssh"

# Extra weights per model: (repo, patterns, subfolder). LTX-2.5 follows the blockout with the Layout-To-Render IC-LoRA.
EXTRA = {"ltx-2.5": [("Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render", ["*.safetensors"], "loras")]}

# What to download for each model: (Hugging Face repo, file patterns, container disk GB). The plan (render.render_plan)
# picks the checkpoint: nvfp4 on Blackwell, int8/fp8 when the card is under the recommended VRAM, bf16 otherwise.
def _weights(model: str, plan: dict) -> tuple[str, list[str], int]:
    small = plan.get("precision") in ("fp8", "nvfp4") or plan.get("quantization")
    if model == "ltx-2.5":
        tr = {"nvfp4": "nvfp4", "fp8": "comfy-int8-convrot"}.get(plan.get("precision"), "bf16")
        te = "comfy-int8-convrot" if small else "bf16"
        return ("Lightricks/LTX-2.5", ["*.json", "*.md", "vae/*", "latent_upscale_models/*", "model_patches/*",
                                       f"diffusion_models/ltx-2.5-22b-distilled-transformer-{tr}.safetensors",
                                       f"text_encoders/*-{te}.safetensors", "text_encoders/*.json"], 120)
    # Wan 2.2 VACE, Wan 2.1 VACE 1.3B, Wan 2.2 Fun Control 5B run in ComfyUI (studio/pod/comfy_run.py): Comfy-Org's split files
    return _comfy().weights(model)


def _comfy():
    import importlib.util
    spec = importlib.util.spec_from_file_location("comfy_run", Path(__file__).parent / "pod" / "comfy_run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---- RunPod API
def _gql(query: str, variables: dict | None = None) -> dict:
    key = render._runpod_key()
    if not key:
        raise RuntimeError("RunPod is not connected (add the API key in Settings).")
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(API, body, {"Content-Type": "application/json", "Authorization": f"Bearer {key}",
                                             "User-Agent": "neesmo"})
    try:
        out = json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"RunPod API error {e.code}: {e.read()[:300].decode(errors='replace')}") from None
    if out.get("errors"):
        raise RuntimeError("RunPod: " + "; ".join(x.get("message", "") for x in out["errors"])[:400])
    return out["data"]


def _gpu_id(name: str) -> str:
    """RunPod's gpuTypeId for a card name from render.RUNPOD_GPUS (e.g. 'RTX 4090' -> 'NVIDIA GeForce RTX 4090')."""
    rows = _gql("{ gpuTypes { id displayName } }")["gpuTypes"]
    for r in rows:
        if r["displayName"] == name:
            return r["id"]
    hits = sorted((r["id"] for r in rows if name in r["id"] and "MIG" not in r["id"]), key=len)
    hits = [h for h in hits if "Server" in h] or hits   # 'RTX PRO 6000 Blackwell' -> the Server Edition
    if not hits:
        raise RuntimeError(f"RunPod has no card called {name}.")
    return hits[0]


SLOW = {"L4", "RTX 2000 Ada", "RTX A4000", "RTX A4500", "RTX 4000 Ada"}   # low-power cards: too slow to film


def _similar(gid: str, n: int = 4) -> list[dict]:
    """Stand-ins for a sold-out card: Secure Cloud NVIDIA cards with at least its memory and a similar price
    (half to 1.6x), closest price first. Same memory or more = the same model settings still fit."""
    rows = _gql("{ gpuTypes { id displayName memoryInGb securePrice secureCloud } }")["gpuTypes"]
    base = next((r for r in rows if r["id"] == gid), None)
    if not base or not base.get("securePrice"):
        return []
    bp, mem = base["securePrice"], base["memoryInGb"] or 0
    ok = [r for r in rows if r["id"] != gid and r.get("secureCloud") and r.get("securePrice") and "MIG" not in r["id"]
          and "AMD" not in r["id"] and r["displayName"] not in SLOW and (r["memoryInGb"] or 0) >= mem and bp * 0.5 <= r["securePrice"] <= bp * 1.6]
    ok.sort(key=lambda r: abs(r["securePrice"] - bp))
    return ok[:n]


def _pod(pid: str) -> dict | None:
    q = ("query { pod(input: {podId: %s}) { id name desiredStatus costPerHr runtime { uptimeInSeconds "
         "ports { ip isIpPublic privatePort publicPort type } } } }" % json.dumps(pid))
    try:
        return _gql(q).get("pod")
    except RuntimeError:
        return None


def _terminate(pid: str) -> None:
    _gql("mutation { podTerminate(input: {podId: %s}) }" % json.dumps(pid))


def _my_pods() -> list[dict]:
    return _gql("{ myself { pods { id name desiredStatus } } }")["myself"]["pods"] or []


# ---- local record of live pods {aid: {id, gpu, model, started, last, ip, port}}
@contextmanager
def _db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with open(str(DB) + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        d = channel.read_json(DB, {})
        yield d
        channel.write_json(DB, d)


def _get(aid: str) -> dict | None:
    return channel.read_json(DB, {}).get(aid)


def touch(aid: str) -> None:
    with _db() as d:
        if aid in d:
            d[aid]["last"] = time.time()


def _forget(aid: str, pid: str | None = None) -> None:
    with _db() as d:
        if aid in d and (pid is None or d[aid]["id"] == pid):
            del d[aid]


def _env(k: str) -> str:
    if os.environ.get(k):
        return os.environ[k]
    f = Path.home() / ".env"
    for l in (f.read_text().splitlines() if f.exists() else []):
        if l.strip().startswith(k + "="):
            return l.split("=", 1)[1].strip().strip("\"'")
    return ""


# ---- ssh
def _key() -> str:
    if not KEY.exists():
        KEY.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "neesmo-runpod", "-f", str(KEY)], check=True)
    return (KEY.parent / (KEY.name + ".pub")).read_text().strip()


def _ssh_opts(port: int) -> list[str]:
    return ["-i", str(KEY), "-p", str(port), "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
            "-o", "LogLevel=ERROR", "-o", "ServerAliveInterval=30", "-o", "ConnectTimeout=15"]


def _busy(aid: str, cmd: list[str], **kw) -> subprocess.CompletedProcess:
    """Run a local command (ssh/scp) while marking the pod as used every 30 s, so the watchdog leaves it alone."""
    stop = threading.Event()

    def beat():
        while not stop.wait(30):
            touch(aid)
    touch(aid)
    t = threading.Thread(target=beat, daemon=True)
    t.start()
    try:
        return subprocess.run(cmd, **kw)
    finally:
        stop.set()
        touch(aid)


def _need(aid: str) -> dict:
    p = _get(aid)
    if not p or not p.get("ip"):
        raise RuntimeError(f"No GPU pod is running for {aid}: start one with `python3 -m studio.gpupod up {aid}`.")
    return p


def run(aid: str, command: str, capture: bool = False) -> subprocess.CompletedProcess:
    p = _need(aid)
    return _busy(aid, ["ssh", *_ssh_opts(p["port"]), f"root@{p['ip']}", command], text=True,
                 capture_output=capture)


def put(aid: str, local: str, remote: str) -> int:
    p = _need(aid)
    return _busy(aid, ["scp", "-r", *_scp_opts(p["port"]), local, f"root@{p['ip']}:{remote}"]).returncode


def get(aid: str, remote: str, local: str) -> int:
    p = _need(aid)
    return _busy(aid, ["scp", "-r", *_scp_opts(p["port"]), f"root@{p['ip']}:{remote}", local]).returncode


def _scp_opts(port: int) -> list[str]:
    o = _ssh_opts(port)
    o[o.index("-p")] = "-P"
    return o


# ---- lifecycle
def _choice(aid: str) -> dict:
    r = channel.read_json(channel.paths(aid)["style"], {}).get("render") or {}
    if r.get("mode") != "runpod":
        raise RuntimeError(f"Agent {aid} does not film on RunPod (Change how it is filmed in the agent's settings).")
    return r


def up(aid: str) -> dict:
    """Start (or reuse) the agent's pod on its chosen card, wait for ssh, download the model. Returns the record."""
    r = _choice(aid)
    if render.hf_needed(aid):   # never rent a card that cannot download the model
        raise RuntimeError("LTX-2.5 needs your Hugging Face token with its terms accepted: press Fix on the red "
                           "notice in the agent's dashboard.")
    p = _get(aid)
    if p:
        live = _pod(p["id"])
        if live and live.get("desiredStatus") == "RUNNING" and p.get("ip") and p.get("model") == r.get("model"):
            touch(aid)
            return p
        down(aid)
    pub = _key()
    repo, allow, disk = _weights(r["model"], r.get("plan") or {})
    env = [{"key": "PUBLIC_KEY", "value": pub}, {"key": "HF_HUB_ENABLE_HF_TRANSFER", "value": "1"}]
    hf = _env("HF_TOKEN")
    if hf:
        env.append({"key": "HF_TOKEN", "value": hf})
    gid = _gpu_id(r["gpu"])
    inp = {"cloudType": "SECURE", "gpuCount": 1, "gpuTypeId": gid, "name": f"neesmo-{aid}"[:60],
           "imageName": IMAGE, "containerDiskInGb": disk, "volumeInGb": 0, "ports": "22/tcp", "startSsh": True,
           "supportPublicIp": True, "env": env}
    _log_job(r["model"])
    vol = _volume_for(r["model"], gid, repo, allow)
    tries = []   # (where, deploy input, card name, weights): best first
    if vol:      # the model is saved in one data center: a card there (Secure Cloud) needs no download
        tries.append(("next to the saved model", {**inp, "cloudType": "SECURE", "containerDiskInGb": 30,
                      "networkVolumeId": vol["id"], "dataCenterId": vol["dataCenterId"], "volumeMountPath": "/workspace"},
                      r["gpu"], (repo, allow)))
    tries.append(("Secure Cloud", inp, r["gpu"], (repo, allow)))   # always Secure Cloud (owner's choice)
    try:         # chosen card sold out: a similar one (same memory or more, similar price), model settings redone for it
        from . import render
        for g in _similar(gid):
            plan2 = render.render_plan(r["model"], g["displayName"], g["memoryInGb"])
            rp2, al2, dk2 = _weights(r["model"], plan2)
            tries.append((f"instead of the sold-out {r['gpu']}", {**inp, "gpuTypeId": g["id"], "containerDiskInGb": dk2},
                          g["displayName"], (rp2, al2)))
    except Exception:
        pass
    last_err = None
    for where, spec, card, (repo, allow) in tries:
        try:
            pod = _deploy(spec)
        except RuntimeError as e:   # sold out there (or any deploy problem): try the next place
            last_err = e
            continue
        now = time.time()
        with _db() as d:
            d[aid] = {"id": pod["id"], "gpu": card, "model": r["model"], "cost_hr": pod.get("costPerHr"),
                      "started": now, "last": now, "ip": None, "port": None}
        _watch(aid, pod["id"])
        channel.event(aid, "gpu", f"RunPod {card} started {where} (${pod.get('costPerHr') or '?'}/h, billed by the second)")
        try:
            ip, port = _wait_ssh(aid, pod["id"])
            break
        except RuntimeError as e:   # never became reachable (some community hosts): delete it, try the next place
            last_err = e
            down(aid)
    else:
        if last_err and _sold_out(last_err):
            raise RuntimeError(f"RunPod has no {r['gpu']} or similar card free right now. Try again later.")
        raise last_err or RuntimeError("RunPod did not start a pod.")
    try:
        with _db() as d:
            d[aid].update(ip=ip, port=port)
        pat = [] if allow == ["*"] else allow
        py = (f"from huggingface_hub import snapshot_download as s; "
              f"s({repo!r}, local_dir={MODELS_DIR + '/' + r['model']!r}, allow_patterns={pat or None!r})"
              + "".join(f"; s({x!r}, local_dir={MODELS_DIR + '/' + r['model'] + '/' + sub!r}, allow_patterns={ap!r})"
                        for x, ap, sub in EXTRA.get(r["model"], [])))
        dl = (f"set -o pipefail; export PIP_BREAK_SYSTEM_PACKAGES=1; python3 -m pip install -q -U huggingface_hub hf_transfer 2>&1 | tail -3; "
              f"mkdir -p {MODELS_DIR} && python3 -c {shlex.quote(py)} 2>&1 | tail -5 && "
              f"test -n \"$(ls -A {MODELS_DIR}/{r['model']} 2>/dev/null)\" && echo MODEL_OK")
        out = run(aid, dl, capture=True)
        if "MODEL_OK" not in (out.stdout or ""):
            raise RuntimeError(f"Model download failed on the pod: {(out.stderr or out.stdout or '')[-300:]}")
    except Exception:
        down(aid)
        raise
    return _get(aid)


def _deploy(inp: dict) -> dict:
    return _gql("mutation($i: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $i) { id costPerHr } }",
                {"i": inp})["podFindAndDeployOnDemand"]


def _sold_out(e: Exception) -> bool:
    m = str(e).lower()
    return any(w in m for w in ("instances available", "no longer any", "not available", "no gpu", "not have the resources"))


# ---- saved model (RunPod network volume): only for busy agents.
# Reloading the model costs ~3 GPU-minutes per job; a saved model costs ~$0.07/GB/month even when idle. Busy = about
# 3 videos a day (draft + final = 2 jobs each). It turns off when usage falls to about 1.5 videos a day or the model
# is no longer used. A volume lives in ONE data center: when the card is sold out there, the pod goes elsewhere and
# loads the model as before.
VOL_PRICE = 0.07                 # $/GB/month
BUSY_JOBS_7D = 21                # >= 3 GPU jobs a day (~1.5 videos) for a week: save the model
QUIET_JOBS_14D = 28              # < 2 GPU jobs a day (~1 video) over two weeks: delete it
JOBS = state.DIR / "gpujobs.json"


def _log_job(model: str) -> None:
    with _db():   # same lock
        d = channel.read_json(JOBS, {})
        now = time.time()
        d[model] = [t for t in d.get(model, []) if now - t < 30 * 86400] + [now]
        channel.write_json(JOBS, d)


def _jobs(model: str, days: int) -> int:
    now = time.time()
    return sum(1 for t in channel.read_json(JOBS, {}).get(model, []) if now - t < days * 86400)


def _volumes() -> list[dict]:
    return [v for v in (_gql("{ myself { networkVolumes { id name size dataCenterId } } }")["myself"]["networkVolumes"] or [])
            if (v.get("name") or "").startswith("neesmo-")]


def _model_gb(repo: str, allow: list[str]) -> float:
    """Download size of the model files Neesmo fetches (Hugging Face API)."""
    import fnmatch
    with urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}?blobs=true", timeout=20) as f:
        files = json.load(f)["siblings"]
    return sum((x.get("size") or 0) for x in files
               if any(fnmatch.fnmatch(x["rfilename"], a) for a in allow)) / 1e9


def _volume_for(model: str, gid: str, repo: str, allow: list[str]) -> dict | None:
    """The saved-model volume for this model, made now if the agent got busy. None: reload the model on each pod."""
    name = f"neesmo-{model}"
    v = next((v for v in _volumes() if v["name"] == name), None)
    if v or _jobs(model, 7) < BUSY_JOBS_7D:
        return v
    rank = {"high": 0, "medium": 1, "low": 2}
    v = None
    try:
        dcs = _gql("{ dataCenters { id gpuAvailability { gpuTypeId available stockStatus } } }")["dataCenters"]
        cands = sorted((rank.get((g.get("stockStatus") or "").lower(), 3), dc["id"]) for dc in dcs
                       for g in dc.get("gpuAvailability") or [] if g["gpuTypeId"] == gid and g.get("available"))
        if not cands:
            return None
        size = int(_model_gb(repo, allow) * 1.1) + 5
    except Exception:
        return None   # RunPod or Hugging Face did not answer: just reload the model
    for _, dc in cands:   # the best-stocked data center that takes network volumes
        try:
            v = _gql("mutation { createNetworkVolume(input: {name: %s, size: %d, dataCenterId: %s}) { id name size dataCenterId } }"
                     % (json.dumps(name), size, json.dumps(dc)))["createNetworkVolume"]
            break
        except RuntimeError:
            continue
    if not v:
        return None
    _note_all(model, f"Lots of videos lately: Neesmo now keeps the model saved on RunPod ({v['dataCenterId']}, {size} GB, "
                     f"about ${size * VOL_PRICE:.2f}/month) so each render skips the 3-minute reload.")
    return v


def _note_all(model: str, text: str) -> None:
    import agents
    for a in agents.load():
        r = channel.read_json(channel.paths(a["id"])["style"], {}).get("render") or {} if channel.is_channel(a) else {}
        if r.get("mode") == "runpod" and r.get("model") == model:
            channel.event(a["id"], "gpu", text)


def _used_models() -> set[str]:
    import agents
    out = set()
    for a in agents.load():
        if channel.is_channel(a):
            r = channel.read_json(channel.paths(a["id"])["style"], {}).get("render") or {}
            if r.get("mode") == "runpod":
                out.add(r.get("model"))
    return out


def _prune_volumes() -> None:
    """Delete saved models nobody needs: usage dropped, or no agent films with that model on RunPod any more."""
    vols = _volumes()
    if not vols:
        return
    used = _used_models()
    live = {p.get("model") for p in channel.read_json(DB, {}).values()}
    for v in vols:
        model = v["name"][len("neesmo-"):]
        if model in live:
            continue   # a pod may be using it right now
        if model not in used or _jobs(model, 14) < QUIET_JOBS_14D:
            try:
                _gql("mutation { deleteNetworkVolume(input: {id: %s}) }" % json.dumps(v["id"]))
                _note_all(model, "Fewer videos lately: Neesmo deleted the saved model on RunPod (no more monthly storage); "
                                 "renders reload the model again.")
            except RuntimeError:
                pass


def _wait_ssh(aid: str, pid: str) -> tuple[str, int]:
    end = time.time() + BOOT_TIMEOUT
    while time.time() < end:
        touch(aid)
        p = _pod(pid)
        if p is None or p.get("desiredStatus") in ("TERMINATED", "EXITED"):
            raise RuntimeError("The RunPod pod stopped while starting.")
        for pt in ((p.get("runtime") or {}).get("ports") or []):
            if pt.get("privatePort") == 22 and pt.get("isIpPublic"):
                ok = subprocess.run(["ssh", *_ssh_opts(pt["publicPort"]), f"root@{pt['ip']}", "nvidia-smi -L"],
                                    capture_output=True, text=True)
                if ok.returncode == 0:
                    return pt["ip"], pt["publicPort"]
        time.sleep(10)
    raise RuntimeError(f"The RunPod pod did not come up in {BOOT_TIMEOUT // 60} minutes.")


def down(aid: str) -> bool:
    """Delete the agent's pod (billing stops). True when there was one."""
    p = _get(aid)
    if not p:
        return False
    try:
        _terminate(p["id"])
    except RuntimeError as e:
        if "not found" not in str(e).lower():
            raise
    _forget(aid, p["id"])
    mins = (time.time() - p["started"]) / 60
    cost = f", about ${mins / 60 * float(p['cost_hr']):.2f}" if p.get("cost_hr") else ""
    channel.event(aid, "gpu", f"RunPod {p['gpu']} deleted after {mins:.0f} min{cost}")
    return True


def release(aid: str) -> None:
    """The producer's turn ended: delete its pod, quietly (called by the pipeline)."""
    try:
        down(aid)
    except Exception as e:
        channel.event(aid, "error", f"Could not delete the RunPod pod: {str(e)[:160]} (it goes after {IDLE // 60} idle min)")


def _watch(aid: str, pid: str) -> None:
    log = state.DIR / "pipeline.log"
    with open(log, "a") as f:
        subprocess.Popen([sys.executable, "-m", "studio.gpupod", "watch", aid, pid], cwd=state.APP, stdout=f,
                         stderr=subprocess.STDOUT, start_new_session=True)


def watch(aid: str, pid: str) -> None:
    """Watchdog for one pod: delete it once unused for IDLE seconds; quit when it is gone."""
    while True:
        time.sleep(20)
        p = _get(aid)
        if not p or p["id"] != pid:
            return
        if time.time() - p["last"] > IDLE:
            try:
                _terminate(pid)
            except RuntimeError:
                continue
            _forget(aid, pid)
            channel.event(aid, "gpu", f"RunPod {p['gpu']} deleted: idle for {IDLE // 60} minutes")
            return


def sweep() -> None:
    """Backup for the watchdogs: delete idle pods and neesmo-* pods Neesmo has no record of."""
    if not render.runpod_connected():
        return
    d = channel.read_json(DB, {})
    for aid, p in list(d.items()):
        if time.time() - p["last"] > IDLE + 60:
            try:
                _terminate(p["id"])
            except RuntimeError:
                pass
            _forget(aid, p["id"])
            channel.event(aid, "gpu", f"RunPod {p['gpu']} deleted: idle for {IDLE // 60} minutes")
    try:
        _prune_volumes()
    except Exception:
        pass
    known = {p["id"] for p in channel.read_json(DB, {}).values()}
    for pod in _my_pods():
        if (pod.get("name") or "").startswith("neesmo-") and pod["id"] not in known:
            try:
                _terminate(pod["id"])
            except RuntimeError:
                pass


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    cmd, a = argv[0], argv[1:]
    try:
        if cmd == "up":
            p = up(a[0])
            print(f"GPU pod ready: {p['gpu']}, model in {MODELS_DIR}/{p['model']}. Run commands with "
                  f"`python3 -m studio.gpupod run {a[0]} \"...\"`; `down` the moment the last file is back.")
        elif cmd == "run":
            return run(a[0], a[1]).returncode
        elif cmd == "put":
            return put(a[0], a[1], a[2])
        elif cmd == "get":
            return get(a[0], a[1], a[2])
        elif cmd == "down":
            print("deleted" if down(a[0]) else "no pod")
        elif cmd == "watch":
            watch(a[0], a[1])
        elif cmd == "sweep":
            sweep()
        elif cmd == "status":
            print(json.dumps(channel.read_json(DB, {}), indent=1))
        else:
            print(__doc__)
            return 1
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
