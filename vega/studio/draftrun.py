"""The whole RunPod draft in one command (no judgment): feed -> keyframes if the model needs them -> pod -> film -> cut.

python3 -m studio.draftrun <aid> videos/NNN [--quality draft|final] [--keep] [ids...]
  1. studio.keyframes cast   (cast sheets, Cloudflare free) when cast[].sheet is missing
  2. studio.keyframes shots  (styled keyframes) for HunyuanVideo 1.5 / Wan 2.2 TI2V, which start from a picture
  3. studio.draftfeed        (layout clips, cast refs, prompts, negative) at the model's fps
  4. studio.gpupod up        (Secure Cloud pod, weights downloaded once)
  5. the model's runner      LTX-2.5: pod/ltx_layout.py (Layout-To-Render IC-LoRA); Wan VACE / Hunyuan / TI2V: pod/comfy_run.py
  6. draft/shots/<id>.mp4 -> draft/draft.mp4 + draft/contact.jpg; the pod is deleted (unless --keep)
Sound is not made here: the producer adds the voice, sound effects and music after (models without native audio).
"""
import json
import subprocess
import sys
from pathlib import Path

from . import channel, draftfeed, gpupod, keyframes

POD = Path(__file__).parent / "pod"
FPS = {"wan-2.2-vace": 16}
NEEDS_KEY = {"hunyuan-1.5", "wan-2.2-ti2v"}


def _say(aid: str, msg: str) -> None:
    print(msg, flush=True)
    try:
        channel.event(aid, "info", msg)
    except Exception:
        pass


def cut(vdir: Path, ids: list[str]) -> dict:
    shots = vdir / "draft" / "shots"
    clips = [shots / f"{i}.mp4" for i in ids if (shots / f"{i}.mp4").exists()]
    if not clips:
        return {"draft": None, "clips": 0}
    lst = shots / "concat.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    out = vdir / "draft" / "draft.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
                    "scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2,fps=24",
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-an", str(out)], check=True)
    from PIL import Image
    thumbs = []
    for c in clips:
        f = shots / f".{c.stem}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.5", "-i", str(c), "-frames:v", "1",
                        "-vf", "scale=180:-2", str(f)], check=True)
        thumbs.append(Image.open(f).convert("RGB"))
        f.unlink()
    cols = 6
    w, h = thumbs[0].size
    sheet = Image.new("RGB", (cols * w, -(-len(thumbs) // cols) * h), "black")
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * w, (i // cols) * h))
    sheet.save(vdir / "draft" / "contact.jpg", quality=88)
    return {"draft": str(out.relative_to(vdir)), "clips": len(clips)}


def run(aid: str, vdir: Path, quality: str = "draft", ids: list[str] = (), keep: bool = False) -> dict:
    vdir = Path(vdir)
    r = channel.read_json(channel.paths(aid)["style"], {}).get("render") or {}
    model = r.get("model") or "wan-2.2-vace"
    if r.get("mode") != "runpod":
        return {"ok": False, "error": "this agent does not film on RunPod"}
    sl = channel.read_json(vdir / "shotlist.json", {})
    if any(isinstance(c, dict) and not c.get("sheet") for c in sl.get("cast") or []):
        _say(aid, "Making cast sheets (Cloudflare, free)")
        k = keyframes.cast(vdir)
        if k["failed"]:
            return {"ok": False, "error": "cast sheets failed", "detail": k["failed"]}
    if model in NEEDS_KEY:
        _say(aid, f"Making styled keyframes ({model} starts from a picture)")
        k = keyframes.shots(vdir, list(ids))
        if k["failed"]:
            return {"ok": False, "error": "keyframes failed", "detail": k["failed"]}
    feed = draftfeed.build(vdir, FPS.get(model, 24))
    if feed["missing"]:
        return {"ok": False, "error": "feed incomplete", "missing": feed["missing"]}
    want = [s["id"] for s in feed["shots"] if not ids or s["id"] in ids]
    _say(aid, f"Starting a RunPod pod for {model} ({len(want)} shots)")
    gpupod.up(aid)
    try:
        gpupod.run(aid, "rm -rf /workspace/job /workspace/out && mkdir -p /workspace/job /workspace/pod")
        for sub in ("draft", "stills"):
            if (vdir / sub).is_dir():
                gpupod.put(aid, str(vdir / sub), "/workspace/job/")
        if model == "ltx-2.5":
            gpupod.put(aid, str(POD / "ltx_layout.py"), "/workspace/pod/")
            h, w = (1024, 576) if quality == "draft" else (1536, 864)
            cmd = f"cd /workspace/pod && python3 ltx_layout.py --h {h} --w {w} {' '.join(ids)}"
        else:
            gpupod.put(aid, str(POD / "comfy_run.py"), "/workspace/pod/")
            cmd = f"cd /workspace/pod && python3 comfy_run.py --model {model} --quality {quality} {' '.join(ids)}"
        _say(aid, f"Filming on the pod: {cmd.split('&& ')[1]}")
        out = gpupod.run(aid, cmd + " 2>&1 | tail -40", capture=True)
        log = out.stdout or ""
        (vdir / "draft").mkdir(exist_ok=True)
        (vdir / "draft" / "pod.log").write_text(log)
        shots = vdir / "draft" / "shots"
        shots.mkdir(parents=True, exist_ok=True)
        gpupod.get(aid, "/workspace/out/.", str(shots))
    finally:
        if not keep:
            gpupod.release(aid)
    res = cut(vdir, want)
    ok = "BATCH_DONE" in log and res["clips"] == len(want)
    _say(aid, f"Draft: {res['clips']}/{len(want)} shots filmed" + ("" if ok else " (see draft/pod.log)"))
    return {"ok": ok, "model": model, **res, "log_tail": log[-600:] if not ok else ""}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    quality = "draft"
    if "--quality" in argv:
        i = argv.index("--quality")
        quality = argv[i + 1]
        del argv[i:i + 2]
    keep = "--keep" in argv
    argv = [a for a in argv if a != "--keep"]
    r = run(argv[0], Path(argv[1]), quality, argv[2:], keep)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
