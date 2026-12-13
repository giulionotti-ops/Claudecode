"""Refine a creature's turnaround views through a local ComfyUI (img2img), so the projected paint is cleaner.

python3 tools/comfy_texture.py VIEWS_DIR OUT_DIR [--prompt "..."] [--denoise 0.35] [--size 512] [--seed 1234]
        [--server http://127.0.0.1:8188] [--workflow workflows/texture_img2img_api.json]

Plain Python (standard library only, no packages): it talks to ComfyUI's HTTP API.
  VIEWS_DIR holds front.png, back.png, left.png, right.png (what kit.py model / kit.py texture cut from the sheet).
  For each view: upload it (/upload/image), queue the API-format workflow (/prompt), wait (/history), download
  (/view). Low denoise keeps the silhouette and the colours of the sheet and only cleans and re-paints strokes,
  so the views still line up with the mesh for tools/project_texture.py.
The checkpoint is read from the workflow file. Nothing leaves this computer.
Exit codes: 0 done, 2 ComfyUI is not running (it prints how to start it), 3 the job failed.
Importable: up(server) and refine(views, out, ...).
"""
import argparse, json, mimetypes, os, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
DEFAULT_SERVER = os.environ.get("COMFY_SERVER", "http://127.0.0.1:8188")
DEFAULT_WORKFLOW = KIT / "workflows" / "texture_img2img_api.json"
DEFAULT_PROMPT = ("painted guardian lion creature, orange and cream fur, flowing golden mane, old gold ornaments, "
                  "jade, red silk, detailed brush strokes and fur texture, sharp, even lighting, dark background")
DEFAULT_NEGATIVE = "blurry, smooth plastic, text, watermark, extra limbs, deformed, different pose, low quality"
HOW_TO_START = """ComfyUI is not running at {server}.
Start it (CPU only, no GPU needed; on a GPU leave out --cpu and it is much faster):
    cd /root/comfyui/src && ../venv/bin/python main.py --cpu --listen 127.0.0.1 --port 8188 &
Wait for "To see the GUI go to", then run the command again. Install notes: /root/comfyui/START.md and the kit README.md."""


def up(server=DEFAULT_SERVER, timeout=3):
    try:
        with urllib.request.urlopen(server + "/system_stats", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def _upload(server, path):
    boundary = uuid.uuid4().hex
    name = f"neesmo_{uuid.uuid4().hex[:8]}_{Path(path).name}"
    data = Path(path).read_bytes()
    parts = [f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
             f"Content-Type: {mimetypes.guess_type(name)[0] or 'image/png'}\r\n\r\n".encode(), data,
             f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{boundary}--\r\n".encode()]
    req = urllib.request.Request(server + "/upload/image", b"".join(parts),
                                 {"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["name"]


def _json(server, path, payload=None, timeout=60):
    req = urllib.request.Request(server + path, json.dumps(payload).encode() if payload is not None else None,
                                 {"Content-Type": "application/json"} if payload is not None else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def refine_one(server, workflow, image, out, prompt, negative, denoise, size, seed, steps, wait=1800):
    wf = json.loads(json.dumps(workflow))
    name = _upload(server, image)
    for n in wf.values():
        t, i = n["class_type"], n["inputs"]
        if t == "LoadImage":
            i["image"] = name
        elif t == "ImageScale":
            i["width"] = i["height"] = size
        elif t == "CLIPTextEncode":
            i["text"] = negative if i["text"] == "NEGATIVE" else prompt
        elif t == "KSampler":
            i["seed"], i["denoise"], i["steps"] = seed, denoise, steps
    try:
        pid = _json(server, "/prompt", {"prompt": wf, "client_id": uuid.uuid4().hex})["prompt_id"]
    except urllib.error.HTTPError as e:
        raise RuntimeError("ComfyUI refused the workflow: " + e.read().decode()[:600])
    t0 = time.time()
    while time.time() - t0 < wait:
        h = _json(server, "/history/" + pid).get(pid)
        if h and h.get("status", {}).get("completed") is not None and h.get("outputs"):
            im = next(i for o in h["outputs"].values() for i in o.get("images", []))
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""), "type": im["type"]})
            with urllib.request.urlopen(server + "/view?" + q, timeout=60) as r:
                Path(out).write_bytes(r.read())
            return time.time() - t0
        if h and h.get("status", {}).get("status_str") == "error":
            raise RuntimeError("ComfyUI job failed: " + json.dumps(h["status"])[:600])
        time.sleep(2)
    raise RuntimeError("ComfyUI took too long")


def refine(views, out, server=DEFAULT_SERVER, workflow=DEFAULT_WORKFLOW, prompt=DEFAULT_PROMPT,
           negative=DEFAULT_NEGATIVE, denoise=0.35, size=512, seed=1234, steps=10):
    """Refine every view in `views` into `out`. Returns the list of written files."""
    wf = json.load(open(workflow))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    done = []
    for v in ("front", "back", "left", "right"):
        src = Path(views) / f"{v}.png"
        if not src.exists():
            continue
        secs = refine_one(server, wf, src, out / f"{v}.png", prompt, negative, denoise, size, seed, steps)
        print(f"  ComfyUI refined {v} in {secs:.0f}s")
        done.append(out / f"{v}.png")
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("views")
    ap.add_argument("out")
    ap.add_argument("--server", default=DEFAULT_SERVER)
    ap.add_argument("--workflow", default=str(DEFAULT_WORKFLOW))
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--negative", default=DEFAULT_NEGATIVE)
    ap.add_argument("--denoise", type=float, default=0.35)
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1234)
    a = ap.parse_args()
    if not up(a.server):
        print(HOW_TO_START.format(server=a.server))
        sys.exit(2)
    try:
        files = refine(a.views, a.out, a.server, a.workflow, a.prompt, a.negative, a.denoise, a.size, a.seed, a.steps)
    except Exception as e:
        print("comfy_texture failed:", e)
        sys.exit(3)
    print("REFINED", len(files), "views ->", a.out)
