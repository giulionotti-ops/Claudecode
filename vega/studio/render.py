"""How a cinematic (hf-) studio gets filmed: the owner's AI video plan, this computer's GPU, or RunPod.

  python -m studio.render gpu            this computer's graphics card and the model Neesmo suggests
  python -m studio.render show <aid>     the agent's saved choice

Model table: the owner's AI video model shortlist (2026-12). VRAM numbers are estimates; low-VRAM runs assume
quantisation or offloading. Models without native audio get voice, music and SFX from the audio models, run
after the video when the card cannot hold both at once. Check each checkpoint's licence before use
(the Wan models are Apache 2.0; LTX-2.5 has its own community licence).
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import channel, state

MODES = ("provider", "local", "runpod")

MODELS = [
    {"id": "wan-2.2-vace", "pros": "Follows a control video closely.", "cons": "Short clips. No sound. 16 GB or more.", "name": "Wan 2.2 VACE Fun A14B", "tier": "Premium", "min_vram": 16, "rec_vram": 48, "audio": False,
     "clip": "3-5 s", "quality": "Very high", "refs": "control video + reference images",
     "url": "https://huggingface.co/qqceqqq/Wan2.2-VACE-Fun-A14B",
     "note": "Follows a control video: best with a three.js blockout as the guide."},
    {"id": "ltx-2.5", "pros": "Best quality. Sound built in.", "cons": "Heavy: 40 GB for best results.", "name": "LTX-2.5 22B", "tier": "Premium", "min_vram": 12, "rec_vram": 40, "audio": True,
     "clip": "5-20 s", "quality": "Excellent", "refs": "image + text",
     "url": "https://huggingface.co/Lightricks",
     "note": "Makes voice, music and SFX together with the picture."},
    {"id": "wan-2.1-vace-1.3b", "pros": "Follows the blockout and character sheets on an 8-12 GB card.", "cons": "Lower detail. 5 s clips. No sound.", "name": "Wan 2.1 VACE 1.3B", "tier": "Low VRAM", "min_vram": 8, "rec_vram": 12, "audio": False,
     "clip": "3-5 s", "quality": "Good", "refs": "control video + reference image",
     "url": "https://huggingface.co/Wan-AI/Wan2.1-VACE-1.3B",
     "note": "Light VACE: follows the three.js blockout and the cast sheets, like Wan 2.2 VACE but smaller."},
    {"id": "wan-2.2-fun-5b", "pros": "Follows the blockout and character sheets on a 16-24 GB card.", "cons": "5 s clips. No sound.", "name": "Wan 2.2 Fun Control 5B", "tier": "Low VRAM", "min_vram": 12, "rec_vram": 24, "audio": False,
     "clip": "5 s", "quality": "Very good", "refs": "control video + reference image",
     "url": "https://huggingface.co/alibaba-pai/Wan2.2-Fun-5B-Control",
     "note": "Follows the three.js blockout (control video) and a cast sheet (reference image)."},
]

# Models without native sound: voice = the agent's chosen voice (style.json voice: edge-tts / clone / ElevenLabs
# voice_id), SFX = the sound-effects skill, music = the neesmo-music skill, or ElevenLabs for both (few credits).
# These local models are the fallback the sfx/music skills may load on the GPU.
AUDIO = [
    {"id": "qwen3-tts", "name": "Qwen3-TTS 1.7B", "job": "voice", "vram": 8},
    {"id": "ace-step-1.5", "name": "ACE-Step 1.5", "job": "music", "vram": 8},
    {"id": "mmaudio", "name": "MMAudio", "job": "sound effects", "vram": 12},
]
AUDIO_VRAM = max(a["vram"] for a in AUDIO)   # they run one after another, so the biggest one counts

# RunPod cards for each model: the owner's table (Dec 16 2026). Prices are Secure Cloud rates (checked Dec 18 2026), shown as approximate
# unless the RunPod API (key set) gives live ones. Tiers: budget, recommended (preselected), high-performance.
_B, _R, _H = "budget", "recommended", "high"
RUNPOD_GPUS = {
    "ltx-2.5": [(_B, "RTX A6000", 48, 0.69), (_R, "RTX 5090", 32, 1.39), (_H, "RTX PRO 6000 Blackwell", 96, 2.69)],
    "wan-2.2-vace": [(_B, "RTX A6000", 48, 0.69), (_R, "L40S", 48, 1.09), (_H, "RTX PRO 6000 Blackwell", 96, 2.69)],
    "wan-2.2-fun-5b": [(_B, "RTX 3090", 24, 0.50), (_R, "RTX 4090", 24, 0.89), (_H, "RTX 5090", 32, 1.39)],
    "wan-2.1-vace-1.3b": [(_B, "RTX 3090", 24, 0.50), (_R, "RTX 4090", 24, 0.89), (_H, "RTX 5090", 32, 1.39)],
}
TIER_LABEL = {_B: "Budget", _R: "Recommended", _H: "High-performance"}
_live = {"t": 0.0, "data": {}}


def _runpod_key() -> str:
    k = os.environ.get("RUNPOD_API_KEY")
    if k:
        return k
    f = Path.home() / ".env"
    if f.exists():
        for l in f.read_text().splitlines():
            if l.strip().startswith("RUNPOD_API_KEY="):
                return l.split("=", 1)[1].strip().strip("\"'")
    return ""


def live_prices() -> dict:
    """{GPU display name: {price, stock}} from the RunPod API (cached 10 min); {} with no key or when RunPod is unreachable."""
    import time
    import urllib.request
    key = _runpod_key()
    if not key:
        return {}
    if time.time() - _live["t"] < 600:
        return _live["data"]
    q = '{ gpuTypes { id displayName memoryInGb communityPrice securePrice lowestPrice(input:{gpuCount:1}) { uninterruptablePrice stockStatus } } }'
    try:
        req = urllib.request.Request("https://api.runpod.io/graphql", json.dumps({"query": q}).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {key}", "User-Agent": "neesmo"})
        rows = json.load(urllib.request.urlopen(req, timeout=8))["data"]["gpuTypes"]
    except Exception:
        _live["t"] = time.time() - 540   # retry in a minute
        return _live["data"]
    out = {}
    for r in rows:
        low = r.get("lowestPrice") or {}
        pr = r.get("securePrice")   # pods run on Secure Cloud (gpupod cloudType SECURE): show what they cost
        if not pr:
            continue
        if pr:
            out[r["displayName"]] = {"price": float(pr), "stock": (low.get("stockStatus") or "").lower()}
    _live.update(t=time.time(), data=out)
    return out


def _find_live(live: dict, name: str):
    n = re.sub(r"[^a-z0-9]", "", name.lower())
    for k, v in live.items():
        kk = re.sub(r"[^a-z0-9]", "", k.lower())
        if kk == n or (n in ("a40", "l40s") and kk.startswith(n) and "l40s" in kk) or kk.replace("nvidia", "") == n.replace("nvidia", ""):
            return v
    return None


def runpod_options() -> dict:
    live, out = live_prices(), {}
    for mid, L in RUNPOD_GPUS.items():
        row = []
        for tier, name, vram, price in L:
            lv = _find_live(live, name) if live else None
            row.append({"tier": tier, "tier_label": TIER_LABEL[tier], "name": name, "vram_gb": vram, "recommended": tier == _R,
                        "price": lv["price"] if lv else price, "live": bool(lv), "stock": lv["stock"] if lv else "",
                        "price_text": f"${(lv['price'] if lv else price):.2f}/h" + ("" if lv else " (approx.)")})
        out[mid] = row
    return out


def render_plan(model: str, gpu_name: str, vram: int) -> dict:
    """How the model should be loaded on this card: checkpoint precision, quantisation, CPU offload."""
    mod = next(x for x in MODELS if x["id"] == model)
    blackwell = any(w in (gpu_name or "") for w in ("5090", "5080", "Blackwell", "B200"))
    plan = {"precision": "bf16", "checkpoint": "default", "quantization": None, "cpu_offload": False}
    if model == "ltx-2.5" and blackwell:
        plan.update(precision="nvfp4", checkpoint="nvfp4-distilled")   # Blackwell runs NVFP4 natively: fits 32 GB
    elif vram < mod["rec_vram"]:
        plan.update(precision="fp8", quantization="fp8")
        if vram < mod["rec_vram"] * 0.75:
            plan["cpu_offload"] = True
    return plan


PROVIDERS = ["Higgsfield", "Kling", "Veo", "Runway", "Sora", "fal", "Other"]


def gpu() -> dict | None:
    """The biggest NVIDIA card on this computer: {name, vram_gb}, or None (no card, or no driver)."""
    if not shutil.which("nvidia-smi"):
        return None
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    best = None
    for line in r.stdout.strip().splitlines():
        name, _, mem = line.rpartition(",")
        try:
            g = {"name": name.strip(), "vram_gb": round(int(mem.strip()) / 1024)}
        except ValueError:
            continue
        if not best or g["vram_gb"] > best["vram_gb"]:
            best = g
    return best


def suggest(vram: int | None) -> dict:
    """The model Neesmo suggests for a card, and whether audio runs after the video. No usable card: RunPod."""
    if not vram or vram < 8:
        return {"model": None, "why": "No graphics card with 8 GB or more: RunPod films it for you.", "mode": "runpod"}
    if vram >= 16:
        m = "wan-2.2-vace"   # owner's pick: Wan 2.2 VACE first (follows the blockout), LTX-2.5 second
    elif vram >= 12:
        m = "wan-2.2-fun-5b"
    else:
        m = "wan-2.1-vace-1.3b"
    mod = next(x for x in MODELS if x["id"] == m)
    return {"model": m, "mode": "local", "audio_after": not mod["audio"] and vram < mod["rec_vram"] + AUDIO_VRAM,
            "why": f"{mod['name']} fits {vram} GB." + ("" if mod["audio"] else
                   " It has no sound of its own: Neesmo adds voice, music and SFX with the audio models"
                   + (" after the video." if vram < mod["rec_vram"] + AUDIO_VRAM else " at the same time."))}


def options() -> dict:
    g = gpu()
    return {"gpu": g, "suggest": suggest(g["vram_gb"] if g else None), "models": MODELS, "audio": AUDIO,
            "runpod_gpus": runpod_options(),
            "providers": PROVIDERS, "runpod_connected": runpod_connected()}


# ---- RunPod API key: ~/.env, mode 600, never shown back
def _env_has(k: str) -> bool:
    f = Path.home() / ".env"
    return f.exists() and any(l.strip().startswith(k + "=") for l in f.read_text().splitlines())


def runpod_connected() -> bool:
    return bool(os.environ.get("RUNPOD_API_KEY")) or _env_has("RUNPOD_API_KEY")


def save_runpod_key(key: str) -> None:
    key = key.strip()
    if not re.fullmatch(r"[A-Za-z0-9_\-]{20,}", key):
        raise ValueError("That does not look like a RunPod API key (runpod.io: Account > Credentials > API Keys).")
    f = Path.home() / ".env"
    lines = [l for l in (f.read_text().splitlines() if f.exists() else []) if not l.strip().startswith("RUNPOD_API_KEY=")]
    lines.append(f"RUNPOD_API_KEY={key}")
    f.write_text("\n".join(lines) + "\n")
    f.chmod(0o600)


def forget_runpod_key() -> None:
    f = Path.home() / ".env"
    if f.exists():
        f.write_text("".join(l + "\n" for l in f.read_text().splitlines() if not l.strip().startswith("RUNPOD_API_KEY=")))


# ---- Hugging Face token: LTX-2.5 is gated (the owner accepts Lightricks' terms on huggingface.co with their own
# account). Saved in ~/.env (mode 600), never shown back. No accepted token = no new videos on LTX-2.5.
HF_GATED = {"ltx-2.5": [   # each repo has its own "Agree" button; the token's account must accept both
    "https://huggingface.co/Lightricks/LTX-2.5/resolve/main/vae/ltx-2.5-audio-vae-bf16.safetensors",
    "https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render/resolve/main/"
    "ltx-2.5-22b-ic-lora-layout-to-render-1.0.safetensors"]}
_hf_seen: dict[str, tuple[float, str]] = {}   # token -> (checked at, "ok" | "bad" | "terms" | "offline")


def _hf_token() -> str:
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    f = Path.home() / ".env"
    for l in (f.read_text().splitlines() if f.exists() else []):
        if l.strip().startswith("HF_TOKEN="):
            return l.split("=", 1)[1].strip().strip("\"'")
    return ""


def hf_check(token: str, model: str = "ltx-2.5") -> str:
    """ok = token works and the terms are accepted; bad = Hugging Face does not know the token; terms = the
    token is fine but its account has not accepted the model's terms; offline = could not ask (do not block)."""
    import time
    import urllib.error
    import urllib.request
    if not token:
        return "bad"
    hit = _hf_seen.get(token + model)
    if hit and time.time() - hit[0] < (600 if hit[1] == "ok" else 30):
        return hit[1]

    class _Stay(urllib.request.HTTPRedirectHandler):   # a redirect to the file store already means "allowed"
        def redirect_request(self, *a, **k):
            return None
    res = "ok"
    for url in HF_GATED[model]:
        req = urllib.request.Request(url, method="GET", headers={"Authorization": f"Bearer {token}", "Range": "bytes=0-0"})
        try:
            urllib.request.build_opener(_Stay).open(req, timeout=8).close()
            one = "ok"
        except urllib.error.HTTPError as e:
            one = "ok" if 300 <= e.code < 400 else "bad" if e.code == 401 else "terms" if e.code == 403 else "offline"
        except OSError:
            one = "offline"
        if one != "ok":
            res = one
            break
    _hf_seen[token + model] = (time.time(), res)
    return res


def hf_needed(aid: str) -> bool:
    """This agent films with a gated model and the saved token cannot download it yet."""
    r = channel.read_json(channel.paths(aid)["style"], {}).get("render") or {}
    if r.get("mode") not in ("local", "runpod") or r.get("model") not in HF_GATED:
        return False
    return hf_check(_hf_token(), r["model"]) not in ("ok", "offline")


def hf_status() -> dict:
    t = _hf_token()
    return {"connected": bool(t), "state": hf_check(t) if t else "missing"}


def save_hf_token(token: str) -> None:
    token = token.strip()
    if not re.fullmatch(r"hf_[A-Za-z0-9]{20,}", token):
        raise ValueError("That is not a Hugging Face token. It starts with hf_ (step 3).")
    _hf_seen.pop(token + "ltx-2.5", None)
    res = hf_check(token)
    if res == "bad":
        raise ValueError("Hugging Face does not accept this token. Copy it again (step 3).")
    if res == "terms":
        raise ValueError("Token works, but the LTX-2.5 terms are not accepted yet. Do step 2 (both pages) with the "
                         "same account, then press Check again.")
    if res == "offline":
        raise ValueError("Could not reach Hugging Face. Try again in a minute.")
    f = Path.home() / ".env"
    lines = [l for l in (f.read_text().splitlines() if f.exists() else []) if not l.strip().startswith("HF_TOKEN=")]
    lines.append(f"HF_TOKEN={token}")
    f.write_text("\n".join(lines) + "\n")
    f.chmod(0o600)
    os.environ["HF_TOKEN"] = token   # this process and every job it starts from now on


ASPECTS = {"9:16": ("1080x1920", "540x960", (720, 1280)), "16:9": ("1920x1080", "960x540", (1280, 720))}


def aspect(style: dict) -> str:
    """The channel's frame: render.aspect, else from its size (default vertical 9:16)."""
    a = (style.get("render") or {}).get("aspect")
    if a in ASPECTS:
        return a
    w, _, h = str(style.get("size", "1080x1920")).partition("x")
    return "16:9" if w.isdigit() and h.isdigit() and int(w) > int(h) else "9:16"


def draft_size(style: dict) -> str:
    return ASPECTS[aspect(style)][1]


def choose(aid: str, mode: str, model: str | None = None, gpu_name: str | None = None, provider: str | None = None,
           frame: str | None = None) -> dict:
    """Save how this agent films its cinematic studio (style.json `render`) and tell the crew on the board."""
    if mode not in MODES:
        raise ValueError("Pick: AI video plan, this computer, or RunPod.")
    mod = next((x for x in MODELS if x["id"] == model), None)
    if mode in ("local", "runpod") and not mod:
        raise ValueError("Pick a video model.")
    if mode == "runpod" and gpu_name not in [n for _, n, _, _ in RUNPOD_GPUS[model]]:
        raise ValueError("Pick one of the suggested graphics cards.")
    g = gpu()
    r = {"mode": mode}
    if mode == "provider":
        r["provider"] = provider if provider in PROVIDERS else "Other"
    else:
        vram = g["vram_gb"] if mode == "local" and g else next((v for _, n, v, _ in RUNPOD_GPUS[model] if n == gpu_name), None)
        if vram is None:
            raise ValueError("Pick one of the suggested graphics cards.")
        r.update(model=model, model_name=mod["name"], native_audio=mod["audio"],
                 audio_after=not mod["audio"] and vram < mod["rec_vram"] + AUDIO_VRAM, vram_gb=vram)
        r["plan"] = render_plan(model, gpu_name or (g or {}).get("name", ""), vram)
        if mode == "runpod":
            r["gpu"] = gpu_name
    p = channel.paths(aid)
    st = channel.read_json(p["style"], {})
    r["aspect"] = frame if frame in ASPECTS else aspect(st)
    st["size"] = ASPECTS[r["aspect"]][0]
    st["render"] = r
    channel.write_json(p["style"], st)
    channel.board_post(aid, "owner", "@producer Cinematic render route: " + describe(r))
    return r


def pending(aid: str) -> bool:
    """A cinematic studio whose filming route was never saved: the owner still has to finish the picker."""
    st = channel.read_json(channel.paths(aid)["style"], {})
    return st.get("engine") == "neesmo-higgsfield" and not st.get("render")


def describe(r: dict) -> str:
    if not r:
        return "not chosen yet (ask the owner)."
    if r["mode"] == "provider":
        return f"the owner's AI video plan ({r.get('provider')}); frame {r.get('aspect', '9:16')}."
    where = f"RunPod on {r.get('gpu')}" if r["mode"] == "runpod" else f"this computer ({r.get('vram_gb')} GB card)"
    audio = "native audio" if r.get("native_audio") else (
        "then voice/music/SFX with Qwen3-TTS, ACE-Step 1.5 and MMAudio" + (" AFTER the video (not enough VRAM for both)" if r.get("audio_after") else ""))
    pl = r.get("plan") or {}
    how = (f" Load it as {pl['precision']}" + (f" ({pl['checkpoint']} checkpoint)" if pl.get("checkpoint", "default") != "default" else "")
           + (", with CPU offload" if pl.get("cpu_offload") else "") + ".") if pl else ""
    return f"{r.get('model_name')} on {where}; {audio}.{how} Frame {r.get('aspect', '9:16')}."


def main(argv: list[str]) -> int:
    if argv[:1] == ["gpu"]:
        print(json.dumps({"gpu": gpu(), "suggest": suggest((gpu() or {}).get("vram_gb"))}, indent=1))
        return 0
    if len(argv) == 2 and argv[0] == "show":
        print(describe(channel.read_json(channel.paths(argv[1])["style"], {}).get("render") or {}))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
