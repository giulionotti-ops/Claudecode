"""How a cinematic (hf-) studio gets filmed: the owner's AI video plan, this computer's GPU, or RunPod.

  python -m studio.render gpu            this computer's graphics card and the model Neesmo suggests
  python -m studio.render show <aid>     the agent's saved choice

Model table: the owner's AI video model shortlist (2026-12). VRAM numbers are estimates; low-VRAM runs assume
quantisation or offloading. Models without native audio get voice, music and SFX from the audio models, run
after the video when the card cannot hold both at once. Check each checkpoint's licence before use
(HunyuanVideo has territory limits).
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
    {"id": "ltx-2.5", "pros": "Best quality. Sound built in.", "cons": "Heavy: 40 GB for best results.", "name": "LTX-2.5 22B", "tier": "Premium", "min_vram": 12, "rec_vram": 40, "audio": True,
     "clip": "5-20 s", "quality": "Excellent", "refs": "image + text",
     "url": "https://huggingface.co/Lightricks",
     "note": "Makes voice, music and SFX together with the picture."},
    {"id": "wan-2.2-vace", "pros": "Follows a control video closely.", "cons": "Short clips. No sound. 16 GB or more.", "name": "Wan 2.2 VACE Fun A14B", "tier": "Premium", "min_vram": 16, "rec_vram": 48, "audio": False,
     "clip": "3-5 s", "quality": "Very high", "refs": "1 control video",
     "url": "https://huggingface.co/qqceqqq/Wan2.2-VACE-Fun-A14B",
     "note": "Follows a control video: best with a three.js blockout as the guide."},
    {"id": "hunyuan-1.5", "pros": "Very high quality on a 24 GB card.", "cons": "No sound. Licence bars EU, UK, South Korea.", "name": "HunyuanVideo 1.5", "tier": "Low VRAM", "min_vram": 14, "rec_vram": 24, "audio": False,
     "clip": "5-10 s", "quality": "Very high", "refs": "1 image",
     "url": "https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5",
     "note": "Check the licence: it is not allowed in some countries (EU, UK, South Korea)."},
    {"id": "wan-2.2-ti2v", "pros": "Runs on most gaming cards.", "cons": "Lowest quality. 5 s clips. No sound.", "name": "Wan 2.2 TI2V 5B", "tier": "Low VRAM", "min_vram": 8, "rec_vram": 20, "audio": False,
     "clip": "5 s", "quality": "Good", "refs": "1 start image",
     "url": "https://github.com/Wan-Video/Wan2.2",
     "note": "Runs on most gaming cards."},
]

AUDIO = [
    {"id": "qwen3-tts", "name": "Qwen3-TTS 1.7B", "job": "voice", "vram": 8},
    {"id": "ace-step-1.5", "name": "ACE-Step 1.5", "job": "music", "vram": 8},
    {"id": "mmaudio", "name": "MMAudio", "job": "sound effects", "vram": 12},
]
AUDIO_VRAM = max(a["vram"] for a in AUDIO)   # they run one after another, so the biggest one counts

# RunPod cards for each model (prices change: approximate community-cloud prices per hour, Dec 2026)
RUNPOD_GPUS = {
    "ltx-2.5": [("A40 48 GB", 48, "about $0.40/h"), ("L40S 48 GB", 48, "about $0.86/h"), ("A100 80 GB", 80, "about $1.20/h")],
    "wan-2.2-vace": [("A40 48 GB", 48, "about $0.40/h"), ("RTX 6000 Ada 48 GB", 48, "about $0.77/h"), ("L40S 48 GB", 48, "about $0.86/h")],
    "hunyuan-1.5": [("RTX 4090 24 GB", 24, "about $0.50/h"), ("L4 24 GB", 24, "about $0.45/h"), ("A40 48 GB", 48, "about $0.40/h")],
    "wan-2.2-ti2v": [("RTX A5000 24 GB", 24, "about $0.30/h"), ("RTX 4090 24 GB", 24, "about $0.50/h"), ("L4 24 GB", 24, "about $0.45/h")],
}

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
    if vram >= 32:
        m = "ltx-2.5"
    elif vram >= 14:
        m = "hunyuan-1.5"
    else:
        m = "wan-2.2-ti2v"
    mod = next(x for x in MODELS if x["id"] == m)
    return {"model": m, "mode": "local", "audio_after": not mod["audio"] and vram < mod["rec_vram"] + AUDIO_VRAM,
            "why": f"{mod['name']} fits {vram} GB." + ("" if mod["audio"] else
                   " It has no sound of its own: Neesmo adds voice, music and SFX with the audio models"
                   + (" after the video." if vram < mod["rec_vram"] + AUDIO_VRAM else " at the same time."))}


def options() -> dict:
    g = gpu()
    return {"gpu": g, "suggest": suggest(g["vram_gb"] if g else None), "models": MODELS, "audio": AUDIO,
            "runpod_gpus": {k: [{"name": n, "vram_gb": v, "price": p} for n, v, p in L] for k, L in RUNPOD_GPUS.items()},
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
        raise ValueError("That does not look like a RunPod API key (Settings > API Keys on runpod.io).")
    f = Path.home() / ".env"
    lines = [l for l in (f.read_text().splitlines() if f.exists() else []) if not l.strip().startswith("RUNPOD_API_KEY=")]
    lines.append(f"RUNPOD_API_KEY={key}")
    f.write_text("\n".join(lines) + "\n")
    f.chmod(0o600)


def forget_runpod_key() -> None:
    f = Path.home() / ".env"
    if f.exists():
        f.write_text("".join(l + "\n" for l in f.read_text().splitlines() if not l.strip().startswith("RUNPOD_API_KEY=")))


def choose(aid: str, mode: str, model: str | None = None, gpu_name: str | None = None, provider: str | None = None) -> dict:
    """Save how this agent films its cinematic studio (style.json `render`) and tell the crew on the board."""
    if mode not in MODES:
        raise ValueError("Pick: AI video plan, this computer, or RunPod.")
    mod = next((x for x in MODELS if x["id"] == model), None)
    if mode in ("local", "runpod") and not mod:
        raise ValueError("Pick a video model.")
    if mode == "runpod" and gpu_name not in [n for n, _, _ in RUNPOD_GPUS[model]]:
        raise ValueError("Pick one of the suggested graphics cards.")
    g = gpu()
    r = {"mode": mode}
    if mode == "provider":
        r["provider"] = provider if provider in PROVIDERS else "Other"
    else:
        vram = g["vram_gb"] if mode == "local" and g else next(v for n, v, _ in RUNPOD_GPUS[model] if n == gpu_name)
        r.update(model=model, model_name=mod["name"], native_audio=mod["audio"],
                 audio_after=not mod["audio"] and vram < mod["rec_vram"] + AUDIO_VRAM, vram_gb=vram)
        if mode == "runpod":
            r["gpu"] = gpu_name
    p = channel.paths(aid)
    st = channel.read_json(p["style"], {})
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
        return f"the owner's AI video plan ({r.get('provider')})."
    where = f"RunPod on {r.get('gpu')}" if r["mode"] == "runpod" else f"this computer ({r.get('vram_gb')} GB card)"
    audio = "native audio" if r.get("native_audio") else (
        "then voice/music/SFX with Qwen3-TTS, ACE-Step 1.5 and MMAudio" + (" AFTER the video (not enough VRAM for both)" if r.get("audio_after") else ""))
    return f"{r.get('model_name')} on {where}; {audio}."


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
