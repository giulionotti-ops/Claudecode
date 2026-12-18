"""The whole RunPod draft in one command (no judgment): feed -> pod -> film -> cut.

python3 -m studio.draftrun <aid> videos/NNN [--quality draft|final] [--keep] [ids...]
  1. character sheets: the owner's (inspiration/characters/<name>.png); only missing ones are made by studio.castsheets
     (Cloudflare free). No keyframes, ever (owner's rule).
  2. studio.draftfeed        (layout clips, cast refs, prompts, negative) at the model's fps
  3. studio.gpupod up        (Secure Cloud pod, weights downloaded once)
  4. the model's runner      LTX-2.5: pod/ltx_layout.py (Layout-To-Render IC-LoRA); Wan VACE / VACE 1.3B / Fun 5B: pod/comfy_run.py
  Long shots are filmed in ~5 s pieces joined without a visible seam (pod/comfy_run.py). Frame: the channel's
  9:16 or 16:9 (style.json render.aspect).
  5. draft/shots/<id>.mp4 -> draft/draft.mp4 + draft/contact.jpg; the pod is deleted (unless --keep)
Sound is not made here: the producer adds the voice, sound effects and music after (models without native audio).
"""
import json
import subprocess
import sys
from pathlib import Path

from . import castsheets, channel, draftfeed, gpupod, render

POD = Path(__file__).parent / "pod"
FPS = {"wan-2.2-vace": 16, "wan-2.1-vace-1.3b": 16}


def _say(aid: str, msg: str) -> None:
    print(msg, flush=True)
    try:
        channel.event(aid, "info", msg)
    except Exception:
        pass


def cut(vdir: Path, ids: list[str], frame: str = "9:16") -> dict:
    shots = vdir / "draft" / "shots"
    clips = [shots / f"{i}.mp4" for i in ids if (shots / f"{i}.mp4").exists()]
    if not clips:
        return {"draft": None, "clips": 0}
    lst = shots / "concat.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    out = vdir / "draft" / "draft.mp4"
    w, h = render.ASPECTS[frame][2]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf",
                    f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps=24",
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
    sty = channel.read_json(channel.paths(aid)["style"], {})
    r, frame = sty.get("render") or {}, render.aspect(sty)
    model = r.get("model") or "wan-2.2-vace"
    if r.get("mode") != "runpod":
        return {"ok": False, "error": "this agent does not film on RunPod"}
    sl = channel.read_json(vdir / "shotlist.json", {})
    lack = [c["name"] for c in sl.get("cast") or [] if isinstance(c, dict) and c.get("name") and not draftfeed.sheet_for(vdir, c)]
    if lack:
        _say(aid, f"No character sheet from you for {', '.join(lack)}: making one (Cloudflare, free)")
        k = castsheets.cast(vdir)
        if k["failed"]:
            return {"ok": False, "error": "character sheets failed", "detail": k["failed"]}
    feed = draftfeed.build(vdir, FPS.get(model, 24))
    if feed["missing"]:
        return {"ok": False, "error": "feed incomplete", "missing": feed["missing"]}
    want = [s["id"] for s in feed["shots"] if not ids or s["id"] in ids]
    _say(aid, f"Starting a RunPod pod for {model} ({len(want)} shots)")
    gpupod.up(aid)
    try:
        gpupod.run(aid, "rm -rf /workspace/job /workspace/out && mkdir -p /workspace/job /workspace/pod")
        gpupod.put(aid, str(vdir / "draft"), "/workspace/job/")
        if model == "ltx-2.5":
            gpupod.put(aid, str(POD / "ltx_layout.py"), "/workspace/pod/")
            h, w = (1024, 576) if quality == "draft" else (1536, 864)
            if frame == "16:9":
                h, w = w, h
            cmd = f"cd /workspace/pod && python3 ltx_layout.py --h {h} --w {w} {' '.join(ids)}"
        else:
            gpupod.put(aid, str(POD / "comfy_run.py"), "/workspace/pod/")
            cmd = f"cd /workspace/pod && python3 comfy_run.py --model {model} --quality {quality} --aspect {frame} {' '.join(ids)}"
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
    res = cut(vdir, want, frame)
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
