#!/usr/bin/env python3
"""Trim style preview pictures to one 16:9 size for the website carousel.

  python3 tools/style_previews.py blender-gold img1.png img2.jpg ...
  python3 tools/style_previews.py blender-gold clip.mp4@2.5 ...      # a frame of a video, at 2.5 s
  python3 tools/style_previews.py blender-gold pic.png:0.35          # crop centre at 35% of the height

Writes site/img/styles/mine/<style>/01.webp, 02.webp, ... (1280x720, old ones replaced) and prints the
<img> lines for site/index.html. Needs ffmpeg.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1280, 720


def frame(src: str, tmp: str) -> str:
    path, _, t = src.partition("@")
    if not t:
        return path
    out = os.path.join(tmp, f"f{abs(hash(src))}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", t, "-i", path, "-frames:v", "1", out], check=True)
    return out


def size(p: str) -> tuple[int, int]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", p], capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split("\n")[0].split(",")
    return int(w), int(h)


def trim(src: str, out: str, tmp: str) -> None:
    focus = 0.5
    if ":" in src.rsplit("/", 1)[-1]:
        src, f = src.rsplit(":", 1)
        focus = float(f)
    p = frame(src, tmp)
    w, h = size(p)
    if w / h > W / H:                       # too wide: keep the middle
        cw, ch = round(h * W / H), h
        x, y = (w - cw) // 2, 0
    else:                                   # too tall: keep a band around the focus line
        cw, ch = w, round(w * H / W)
        x, y = 0, min(max(0, round(h * focus - ch / 2)), h - ch)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-vf",
                    f"crop={cw}:{ch}:{x}:{y},scale={W}:{H}:flags=lanczos,setsar=1",
                    "-c:v", "libwebp", "-quality", "82", out], check=True)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    style, srcs = argv[0], argv[1:]
    d = os.path.join(ROOT, "site", "img", "styles", "mine", style)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f.endswith(".webp"):
            os.remove(os.path.join(d, f))
    with tempfile.TemporaryDirectory() as tmp:
        for i, s in enumerate(srcs, 1):
            trim(s, os.path.join(d, f"{i:02d}.webp"), tmp)
    for i in range(1, len(srcs) + 1):
        print(f'<img src="img/styles/mine/{style}/{i:02d}.webp" alt="" width="{W}" height="{H}" decoding="async" loading="lazy">')
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
