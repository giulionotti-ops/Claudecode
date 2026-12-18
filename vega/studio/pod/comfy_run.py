"""Runs on the RunPod pod: films every shot of the draft feed with ComfyUI (Wan 2.2 VACE, Wan 2.1 VACE 1.3B,
Wan 2.2 Fun Control 5B). All three follow the blockout (control video) and the cast sheets (reference image).

python3 comfy_run.py --model wan-2.2-vace [--quality draft|final] [--aspect 9:16|16:9] [--job /workspace/job] [ids...]
python3 comfy_run.py --model wan-2.2-vace --dry      prints the ComfyUI graph of the first shot (no GPU needed)

Reads <job>/draft/feed/feed.json (made by studio.draftfeed on the server) and writes /workspace/out/<id>.mp4, then
prints BATCH_DONE. Workflows follow ComfyUI's own templates (Comfy-Org/workflow_templates):
  wan-2.2-vace        WanVaceToVideo: blockout clip = control video (camera, motion, placement), cast sheet =
                      reference image (who looks how). High-noise then low-noise 14B; draft = lightx2v 4-step LoRAs.
  wan-2.1-vace-1.3b   the same WanVaceToVideo graph on the light 1.3B model, one sampler (8-12 GB cards).
  wan-2.2-fun-5b      Wan22FunControlToVideo: control_video = blockout clip, ref_image = cast sheet (16-24 GB cards).
Long shots: a model makes ~5 s per pass, so a longer shot is filmed in pieces that share OVER frames. VACE models
get the previous piece's last frames as kept frames (mask 0) so the motion carries on; every join is also crossfaded
over those frames, so no seam shows. --aspect 9:16 (default) or 16:9.
No keyframes (owner's rule). Weights come from Comfy-Org/Wan-2.2 and Comfy-Org/Wan-2.1 (downloaded by studio.gpupod
to /workspace/models/<model>/split_files/...); this script links them into ComfyUI/models and starts ComfyUI if needed.
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

COMFY = Path("/workspace/ComfyUI")
URL = "http://127.0.0.1:8188"
OUT = Path("/workspace/out")
NEG = ("text, watermark, logo, subtitles, extra limbs, warped anatomy, extra fingers, blurry, low detail, static, "
       "overexposed, worst quality, jpeg artifacts, deformed face, morphing, flicker")

# Sizes (portrait, as (h, w)). Wan 2.1 VAE step 16, Wan 2.2 VAE (Fun 5B) step 32.
SIZE = {"wan-2.2-vace": {"draft": (832, 480), "final": (1280, 720)},
        "wan-2.1-vace-1.3b": {"draft": (832, 480), "final": (1280, 720)},
        "wan-2.2-fun-5b": {"draft": (832, 480), "final": (1280, 704)}}
FPS = {"wan-2.2-vace": 16, "wan-2.1-vace-1.3b": 16, "wan-2.2-fun-5b": 24}
MAXF = {"wan-2.2-vace": 81, "wan-2.1-vace-1.3b": 81, "wan-2.2-fun-5b": 121}   # one pass = ~5 s (model's trained length)
OVER = 9   # frames shared by two pieces of a long shot (= 3 latent frames)
MASKED = {"wan-2.2-vace", "wan-2.1-vace-1.3b"}   # can keep given frames (control_masks)


def files(model: str, quality: str) -> dict:
    if model == "wan-2.2-vace":
        return {"high": "wan2.2_fun_vace_high_noise_14B_fp8_scaled.safetensors",
                "low": "wan2.2_fun_vace_low_noise_14B_fp8_scaled.safetensors",
                "te": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "vae": "wan_2.1_vae.safetensors",
                "lora_high": "wan2.2_t2v_lightx2v_4steps_lora_v1.1_high_noise.safetensors",
                "lora_low": "wan2.2_t2v_lightx2v_4steps_lora_v1.1_low_noise.safetensors"}
    if model == "wan-2.1-vace-1.3b":
        return {"unet": "wan2.1_vace_1.3B_fp16.safetensors", "te": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
                "vae": "wan_2.1_vae.safetensors"}
    return {"unet": "wan2.2_fun_control_5B_bf16.safetensors", "te": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
            "vae": "wan2.2_vae.safetensors"}


# Hugging Face download patterns (used by studio.gpupod): (repo, patterns, container disk GB)
def weights(model: str) -> tuple[str, list[str], int]:
    f = files(model, "draft")
    if model == "wan-2.2-vace":
        return ("Comfy-Org/Wan-2.2", [f"split_files/diffusion_models/{f['high']}", f"split_files/diffusion_models/{f['low']}",
                                      f"split_files/text_encoders/{f['te']}", f"split_files/vae/{f['vae']}",
                                      f"split_files/loras/{f['lora_high']}", f"split_files/loras/{f['lora_low']}"], 90)
    repo, disk = ("Comfy-Org/Wan-2.1", 30) if model == "wan-2.1-vace-1.3b" else ("Comfy-Org/Wan-2.2", 40)
    return (repo, [f"split_files/diffusion_models/{f['unet']}", f"split_files/text_encoders/{f['te']}",
                   f"split_files/vae/{f['vae']}"], disk)


def _mask(g: dict, shot: dict, node: str) -> None:
    """Long-shot piece: black mask frames = keep the previous piece's frames, white = film."""
    if shot.get("_mask"):
        g["30"] = {"class_type": "LoadVideo", "inputs": {"file": shot["_mask"]}}
        g["31"] = {"class_type": "GetVideoComponents", "inputs": {"video": ["30", 0]}}
        g["32"] = {"class_type": "ImageToMask", "inputs": {"image": ["31", 0], "channel": "red"}}
        g[node]["inputs"]["control_masks"] = ["32", 0]


# ---- graphs (ComfyUI API format: {node id: {class_type, inputs}}; a link is [node id, output index])
def g_vace(shot: dict, f: dict, quality: str, w: int, h: int, neg: str) -> dict:
    fast = quality == "draft"
    steps, cfg = (4, 1.0) if fast else (20, 3.5)
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": f["high"], "weight_dtype": "default"}},
        "2": {"class_type": "UNETLoader", "inputs": {"unet_name": f["low"], "weight_dtype": "default"}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": f["te"], "type": "wan"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": f["vae"]}},
        "9": {"class_type": "CLIPTextEncode", "inputs": {"text": shot["prompt"], "clip": ["3", 0]}},
        "10": {"class_type": "CLIPTextEncode", "inputs": {"text": neg, "clip": ["3", 0]}},
        "11": {"class_type": "LoadVideo", "inputs": {"file": shot["_layout"]}},
        "12": {"class_type": "GetVideoComponents", "inputs": {"video": ["11", 0]}},
        "14": {"class_type": "WanVaceToVideo", "inputs": {
            "positive": ["9", 0], "negative": ["10", 0], "vae": ["4", 0], "width": w, "height": h,
            "length": shot["frames"], "batch_size": 1, "strength": 1.0, "control_video": ["12", 0]}},
    }
    hi, lo = ["1", 0], ["2", 0]
    if fast:
        g["5"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": hi, "lora_name": f["lora_high"], "strength_model": 1.0}}
        g["6"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": lo, "lora_name": f["lora_low"], "strength_model": 1.0}}
        hi, lo = ["5", 0], ["6", 0]
    g["7"] = {"class_type": "ModelSamplingSD3", "inputs": {"model": hi, "shift": 8.0}}
    g["8"] = {"class_type": "ModelSamplingSD3", "inputs": {"model": lo, "shift": 8.0}}
    if shot.get("_ref"):
        g["13"] = {"class_type": "LoadImage", "inputs": {"image": shot["_ref"]}}
        g["14"]["inputs"]["reference_image"] = ["13", 0]
    _mask(g, shot, "14")
    half = steps // 2
    common = {"steps": steps, "cfg": cfg, "sampler_name": "euler", "scheduler": "simple",
              "positive": ["14", 0], "negative": ["14", 1]}
    g["15"] = {"class_type": "KSamplerAdvanced", "inputs": {**common, "model": ["7", 0], "add_noise": "enable",
               "noise_seed": shot["seed"], "latent_image": ["14", 2], "start_at_step": 0, "end_at_step": half,
               "return_with_leftover_noise": "enable"}}
    g["16"] = {"class_type": "KSamplerAdvanced", "inputs": {**common, "model": ["8", 0], "add_noise": "disable",
               "noise_seed": 0, "latent_image": ["15", 0], "start_at_step": half, "end_at_step": 10000,
               "return_with_leftover_noise": "disable"}}
    g["17"] = {"class_type": "TrimVideoLatent", "inputs": {"samples": ["16", 0], "trim_amount": ["14", 3]}}
    g["18"] = {"class_type": "VAEDecode", "inputs": {"samples": ["17", 0], "vae": ["4", 0]}}
    g["19"] = {"class_type": "SaveImage", "inputs": {"images": ["18", 0], "filename_prefix": f"neesmo/{shot['id']}"}}
    return g


def g_vace13(shot: dict, f: dict, quality: str, w: int, h: int, neg: str) -> dict:
    """Wan 2.1 VACE 1.3B: one model, one KSampler (template: 20 steps, cfg 6, uni_pc)."""
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": f["unet"], "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": f["te"], "type": "wan"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": f["vae"]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": shot["prompt"], "clip": ["2", 0]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": neg, "clip": ["2", 0]}},
        "7": {"class_type": "LoadVideo", "inputs": {"file": shot["_layout"]}},
        "8": {"class_type": "GetVideoComponents", "inputs": {"video": ["7", 0]}},
        "10": {"class_type": "WanVaceToVideo", "inputs": {
            "positive": ["5", 0], "negative": ["6", 0], "vae": ["3", 0], "width": w, "height": h,
            "length": shot["frames"], "batch_size": 1, "strength": 1.0, "control_video": ["8", 0]}},
        "11": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["1", 0], "shift": 8.0}},
        "12": {"class_type": "KSampler", "inputs": {"model": ["11", 0], "seed": shot["seed"],
               "steps": 14 if quality == "draft" else 20, "cfg": 6.0, "sampler_name": "uni_pc", "scheduler": "simple",
               "positive": ["10", 0], "negative": ["10", 1], "latent_image": ["10", 2], "denoise": 1.0}},
        "13": {"class_type": "TrimVideoLatent", "inputs": {"samples": ["12", 0], "trim_amount": ["10", 3]}},
        "14": {"class_type": "VAEDecode", "inputs": {"samples": ["13", 0], "vae": ["3", 0]}},
        "15": {"class_type": "SaveImage", "inputs": {"images": ["14", 0], "filename_prefix": f"neesmo/{shot['id']}"}},
    }
    if shot.get("_ref"):
        g["9"] = {"class_type": "LoadImage", "inputs": {"image": shot["_ref"]}}
        g["10"]["inputs"]["reference_image"] = ["9", 0]
    _mask(g, shot, "10")
    return g


def g_fun5b(shot: dict, f: dict, quality: str, w: int, h: int, neg: str) -> dict:
    """Wan 2.2 Fun Control 5B: blockout = control_video, cast sheet = ref_image (no trim output)."""
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": f["unet"], "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": f["te"], "type": "wan"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": f["vae"]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": shot["prompt"], "clip": ["2", 0]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": neg, "clip": ["2", 0]}},
        "7": {"class_type": "LoadVideo", "inputs": {"file": shot["_layout"]}},
        "8": {"class_type": "GetVideoComponents", "inputs": {"video": ["7", 0]}},
        "10": {"class_type": "Wan22FunControlToVideo", "inputs": {
            "positive": ["5", 0], "negative": ["6", 0], "vae": ["3", 0], "width": w, "height": h,
            "length": shot["frames"], "batch_size": 1, "control_video": ["8", 0]}},
        "11": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["1", 0], "shift": 8.0}},
        "12": {"class_type": "KSampler", "inputs": {"model": ["11", 0], "seed": shot["seed"],
               "steps": 12 if quality == "draft" else 20, "cfg": 5.0, "sampler_name": "uni_pc", "scheduler": "simple",
               "positive": ["10", 0], "negative": ["10", 1], "latent_image": ["10", 2], "denoise": 1.0}},
        "13": {"class_type": "VAEDecode", "inputs": {"samples": ["12", 0], "vae": ["3", 0]}},
        "14": {"class_type": "SaveImage", "inputs": {"images": ["13", 0], "filename_prefix": f"neesmo/{shot['id']}"}},
    }
    if shot.get("_ref"):
        g["9"] = {"class_type": "LoadImage", "inputs": {"image": shot["_ref"]}}
        g["10"]["inputs"]["ref_image"] = ["9", 0]
    return g


GRAPH = {"wan-2.2-vace": g_vace, "wan-2.1-vace-1.3b": g_vace13, "wan-2.2-fun-5b": g_fun5b}


def frames_for(n: int) -> int:
    """Wan latents need 4k+1 frames."""
    return 4 * ((max(n, 5) - 1 + 3) // 4) + 1


def pieces(n: int, maxf: int) -> list[tuple[int, int]]:
    """(start, length) passes covering n frames; each piece after the first starts OVER frames before the last ends."""
    out, start = [], 0
    while True:
        ln = frames_for(min(maxf, n - start))
        out.append((start, ln))
        if start + ln >= n:
            return out
        start += ln - OVER
        if n - start <= OVER + 4:          # the tail is inside the overlap already
            return out


def _frames_dir(src: Path, fps: int, w: int, h: int, dest: Path) -> list[Path]:
    shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf",
                    f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
                    str(dest / "%05d.png")], check=True)
    return sorted(dest.glob("*.png"))


def _png_mp4(frames: list[Path], fps: int, dest: Path) -> None:
    tmp = dest.with_suffix("")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for i, f in enumerate(frames):
        shutil.copy(f, tmp / f"{i:05d}.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(tmp / "%05d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv444p", "-crf", "8", str(dest)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


def _mask_mp4(n: int, keep: int, w: int, h: int, fps: int, dest: Path) -> None:
    from PIL import Image
    tmp = dest.with_suffix("")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    black, white = Image.new("RGB", (w, h), "black"), Image.new("RGB", (w, h), "white")
    for i in range(n):
        (black if i < keep else white).save(tmp / f"{i:05d}.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(tmp / "%05d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv444p", "-crf", "0", str(dest)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


def crossfade(a: list[Path], b: list[Path], work: Path) -> list[Path]:
    """Join two pieces: their OVER shared frames are blended a -> b, so the seam is invisible."""
    from PIL import Image
    k = min(OVER, len(a), len(b))
    out = a[:-k] if k else list(a)
    for i in range(k):
        t = (i + 1) / (k + 1)
        im = Image.blend(Image.open(a[len(a) - k + i]).convert("RGB"), Image.open(b[i]).convert("RGB"), t)
        f = work / f"x{len(out):05d}.png"
        im.save(f)
        out.append(f)
    return out + b[k:]


# ---- ComfyUI process
def _get(path: str, timeout: int = 10):
    return json.load(urllib.request.urlopen(URL + path, timeout=timeout))


def setup(model: str) -> None:
    """Install ComfyUI once per pod, link the downloaded weights into its model folders, start it."""
    if not (COMFY / "main.py").exists():
        subprocess.run(["git", "clone", "--depth", "1", "https://github.com/comfyanonymous/ComfyUI", str(COMFY)], check=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "-r",
                        str(COMFY / "requirements.txt")], check=True)
    if not shutil.which("ffmpeg"):
        subprocess.run("apt-get update -qq && apt-get install -y -qq ffmpeg >/dev/null", shell=True, check=True)
    src = Path("/workspace/models") / model / "split_files"
    for d in src.glob("*"):
        dest = COMFY / "models" / d.name
        dest.mkdir(parents=True, exist_ok=True)
        for f in d.glob("*.safetensors"):
            if not (dest / f.name).exists():
                (dest / f.name).symlink_to(f)
    try:
        _get("/system_stats", 3)
        return
    except OSError:
        pass
    log = open("/workspace/comfy.log", "a")
    subprocess.Popen([sys.executable, "main.py", "--listen", "127.0.0.1", "--port", "8188", "--disable-auto-launch"],
                     cwd=COMFY, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(180):
        try:
            _get("/system_stats", 3)
            return
        except OSError:
            time.sleep(2)
    raise SystemExit("ComfyUI did not start: see /workspace/comfy.log")


def preflight(graph: dict) -> None:
    """Every node class must exist in this ComfyUI, else stop before spending GPU time."""
    have = set(_get("/object_info", 60))
    miss = sorted({n["class_type"] for n in graph.values()} - have)
    if miss:
        raise SystemExit(f"ComfyUI is missing nodes {miss}: update ComfyUI (git pull) on the pod")


def queue(graph: dict) -> str:
    body = json.dumps({"prompt": graph, "client_id": uuid.uuid4().hex}).encode()
    req = urllib.request.Request(URL + "/prompt", body, {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ComfyUI refused the graph: {e.read()[:1500].decode(errors='replace')}")


def wait(pid: str, timeout: int = 3600) -> list[Path]:
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = _get(f"/history/{pid}").get(pid)
        if h:
            st = h.get("status") or {}
            if st.get("status_str") == "error":
                raise RuntimeError(json.dumps(st.get("messages"))[-1500:])
            if st.get("completed"):
                out = []
                for node in (h.get("outputs") or {}).values():
                    for im in node.get("images") or []:
                        out.append(COMFY / "output" / im.get("subfolder", "") / im["filename"])
                return sorted(out)
        time.sleep(3)
    raise RuntimeError("timed out")


def to_mp4(frames: list[Path], fps: int, dest: Path) -> None:
    tmp = dest.parent / f".{dest.stem}_frames"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for i, f in enumerate(frames):
        shutil.copy(f, tmp / f"{i:05d}.png")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(tmp / "%05d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", str(dest)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    for f in frames:
        f.unlink(missing_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=sorted(GRAPH))
    ap.add_argument("--quality", default="draft", choices=["draft", "final"])
    ap.add_argument("--aspect", default="9:16", choices=["9:16", "16:9"])
    ap.add_argument("--job", default="/workspace/job")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("ids", nargs="*")
    a = ap.parse_args()
    job = Path(a.job)
    feed = json.loads((job / "draft" / "feed" / "feed.json").read_text())
    f = files(a.model, a.quality)
    h, w = SIZE[a.model][a.quality]
    if a.aspect == "16:9":
        h, w = w, h
    neg = feed.get("negative") or NEG
    shots = [s for s in feed["shots"] if not a.ids or s["id"] in a.ids]
    inp = COMFY / "input" / "neesmo"
    if not a.dry:
        setup(a.model)
        inp.mkdir(parents=True, exist_ok=True)
        OUT.mkdir(parents=True, exist_ok=True)
    done, failed = 0, []
    fps = FPS[a.model]
    for s in shots:
        n = int(s["frames"])
        segs = pieces(n, MAXF[a.model])
        for k, src in (("_layout", s.get("layout")), ("_ref", s.get("ref"))):
            if src:
                if not a.dry:
                    shutil.copy(job / src, inp / Path(src).name)
                s[k] = f"neesmo/{Path(src).name}"
        if a.dry:
            print(json.dumps({"pieces": segs}))
            print(json.dumps(GRAPH[a.model](dict(s, frames=segs[0][1]), f, a.quality, w, h, neg), indent=1))
            return 0
        t0 = time.time()
        work = OUT / f".{s['id']}"
        try:
            if len(segs) == 1:
                g = GRAPH[a.model](dict(s, frames=segs[0][1]), f, a.quality, w, h, neg)
                if done == 0 and not failed:
                    preflight(g)
                frames = wait(queue(g))[:n]
            else:
                lay = _frames_dir(inp / Path(s["layout"]).name, fps, w, h, work / "lay")
                frames = []
                for i, (st, ln) in enumerate(segs):
                    piece = dict(s, frames=ln, seed=s["seed"])
                    ctl = lay[st:st + ln]
                    if i and a.model in MASKED:       # carry the last frames over as kept frames
                        ctl = frames[-OVER:] + lay[st + OVER:st + ln]
                        _mask_mp4(ln, OVER, w, h, fps, inp / f"{s['id']}_m{i}.mp4")
                        piece["_mask"] = f"neesmo/{s['id']}_m{i}.mp4"
                    _png_mp4(ctl, fps, inp / f"{s['id']}_c{i}.mp4")
                    piece["_layout"] = f"neesmo/{s['id']}_c{i}.mp4"
                    g = GRAPH[a.model](piece, f, a.quality, w, h, neg)
                    if done == 0 and not failed and i == 0:
                        preflight(g)
                    got = wait(queue(g))
                    keep = work / f"p{i}"
                    keep.mkdir(parents=True, exist_ok=True)
                    got = [Path(shutil.move(str(x), keep / x.name)) for x in got]
                    frames = crossfade(frames, got, work) if frames else got
                    print(f"shot {s['id']}: piece {i + 1}/{len(segs)} done", flush=True)
                frames = frames[:n]
            to_mp4(frames, fps, OUT / f"{s['id']}.mp4")
            done += 1
            print(f"shot {s['id']}: {len(frames)} frames ({len(segs)} piece(s)) in {time.time() - t0:.0f} s", flush=True)
        except RuntimeError as e:
            failed.append(f"{s['id']}: {e}")
            print(f"shot {s['id']} FAILED: {e}", flush=True)
        shutil.rmtree(work, ignore_errors=True)
    print(json.dumps({"done": done, "failed": failed}))
    print("BATCH_DONE")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
