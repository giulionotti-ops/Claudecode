"""Styled keyframes on Cloudflare Workers AI (free plan, FLUX.2 klein 4B) - no GPU rental, no judgment.

python3 -m studio.keyframes cast videos/NNN [--force]       one cast sheet per shotlist `cast` member -> refs/cast/<slug>.png,
                                                            sets cast[].sheet in shotlist.json
python3 -m studio.keyframes shots videos/NNN [ids...] [--force] [--size 576x1024]
                                                            per shot: blockout frame at the shot start (framing + camera)
                                                            + the shot's cast sheets -> stills/<id>.png
Who needs what: Wan 2.2 VACE needs only the cast sheets (the blockout clip drives it). HunyuanVideo 1.5 and Wan 2.2
TI2V start from a picture, so every shot needs its keyframe. LTX-2.5: optional.
Cost: ~100-150 of the 10,000 free neurons a day per 576x1024 frame (about 60-100 frames a day).
The prompt is the channel's style prompt condensed (the first sentence of each section) + what the shot shows.
"""
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from . import channel

MODEL = "@cf/black-forest-labs/flux-2-klein-4b"


def _creds() -> tuple[str, str]:
    tok, acc = os.environ.get("CLOUDFLARE_AI_TOKEN", ""), os.environ.get("CLOUDFLARE_ACCOUNT_ID", "")
    env = Path.home() / ".env"
    if not (tok and acc) and env.exists():
        for ln in env.read_text().splitlines():
            if "=" in ln and not ln.startswith("#"):
                k, v = ln.strip().removeprefix("export ").split("=", 1)
                v = v.strip("\"'")
                if k == "CLOUDFLARE_AI_TOKEN" and not tok:
                    tok = v
                if k == "CLOUDFLARE_ACCOUNT_ID" and not acc:
                    acc = v
    if not (tok and acc):
        raise SystemExit("Cloudflare is not connected (CLOUDFLARE_AI_TOKEN / CLOUDFLARE_ACCOUNT_ID)")
    return tok, acc


def flux(out: Path, prompt: str, w: int, h: int, inputs: list[Path] = ()) -> Path:
    """Text-to-image, or edit when inputs are given (input_image_0 = the main picture)."""
    tok, acc = _creds()
    b = uuid.uuid4().hex
    parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
             for k, v in {"prompt": prompt, "width": w, "height": h}.items()]
    for i, p in enumerate(inputs):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="input_image_{i}"; filename="i{i}.png"\r\n'
                     f'Content-Type: image/png\r\n\r\n'.encode() + Path(p).read_bytes() + b"\r\n")
    body = b"".join(parts) + f"--{b}--\r\n".encode()
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/{MODEL}", data=body,
                                 headers={"Authorization": "Bearer " + tok,
                                          "Content-Type": "multipart/form-data; boundary=" + b})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=180))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Cloudflare {e.code}: {e.read()[:300].decode(errors='replace')}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(r["result"]["image"]))
    return out


def style_short(aid_dir: Path | None, words: int = 110) -> str:
    """First sentence of each section of the still-image style prompt (stops at Negative/Animation)."""
    try:
        t = (aid_dir / "neesmo" / "style-prompt.md").read_text()
    except (OSError, TypeError):
        return ""
    out, take = [], False
    for ln in t.splitlines():
        s = ln.strip()
        if re.match(r"#+\s*(negative|animation|model route)", s, re.I) or s.upper().startswith("IMPORTANT"):
            break
        if re.match(r"^[A-Z ,&]+:$", s):
            take = "CAMERA" not in s          # the shot list decides framing; the portrait/backdrop line would fight it
            continue
        if take and s and not s.startswith("#"):
            out.append(re.split(r"(?<=\.)\s", s)[0])
            take = False
    txt = " ".join(out).split()
    return " ".join(txt[:words])


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "cast"


def _aid_dir(vdir: Path) -> Path | None:
    return vdir.parent.parent if vdir.parent.name == "videos" else None


def cast(vdir: Path, force: bool = False) -> dict:
    vdir = Path(vdir)
    sl = channel.read_json(vdir / "shotlist.json", {})
    style = style_short(_aid_dir(vdir))
    made, failed = [], []
    for c in sl.get("cast") or []:
        if not isinstance(c, dict) or not c.get("name"):
            continue
        rel = f"refs/cast/{_slug(c['name'])}.png"
        if (vdir / rel).exists() and c.get("sheet") and not force:
            continue
        p = (f"Character reference sheet on a plain white background: {c['name']}, {c.get('look', '')}. "
             f"Full body front view on the left, three-quarter view in the middle, face close-up on the right, "
             f"neutral pose, even soft light, no text. Style: {style}")
        try:
            flux(vdir / rel, p, 1024, 576)
            c["sheet"] = rel
            made.append(rel)
        except RuntimeError as e:
            failed.append(f"{c['name']}: {e}")
    channel.write_json(vdir / "shotlist.json", sl)
    return {"made": made, "failed": failed}


def _frame(block: Path, t: float, dest: Path) -> Path:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(block), "-frames:v", "1", str(dest)],
                   check=True)
    return dest


def shots(vdir: Path, ids: list[str] = (), force: bool = False, size: tuple[int, int] = (576, 1024)) -> dict:
    vdir = Path(vdir)
    sl = channel.read_json(vdir / "shotlist.json", {})
    block = vdir / "draft" / "blockout.mp4"
    if not block.exists():
        return {"made": [], "failed": ["draft/blockout.mp4 missing: make the blockout first"]}
    style = style_short(_aid_dir(vdir))
    sheets = {c["name"]: vdir / c["sheet"] for c in sl.get("cast") or []
              if isinstance(c, dict) and c.get("sheet") and (vdir / c["sheet"]).exists()}
    made, failed = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for s in sl.get("shots") or []:
            sid = f"{int(s['id']):02d}" if str(s["id"]).isdigit() else str(s["id"])
            if ids and sid not in ids:
                continue
            dest = vdir / "stills" / f"{sid}.png"
            if dest.exists() and not force:
                continue
            who = [n for n in (s.get("who") or []) if n in sheets][:3]
            frame = _frame(block, float(s["start"]) + 0.05, Path(tmp) / f"{sid}.png")
            refs = "".join(f" {n} looks exactly like image {i + 2}." for i, n in enumerate(who))
            p = (f"Repaint image 1 in the style below. Keep image 1's composition, camera angle, framing and where "
                 f"every figure stands; replace the grey clay shapes with the finished scene.{refs} "
                 f"Shot: {s.get('size', '')} {s.get('angle', '')}. {s.get('action', '')} {s.get('composition', '')} "
                 f"Lighting: {s.get('lighting', '')}. Palette: {s.get('palette', '')}. No text. Style: {style}")
            try:
                flux(dest, p, *size, [frame, *(sheets[n] for n in who)])
                made.append(str(dest.relative_to(vdir)))
            except RuntimeError as e:
                failed.append(f"{sid}: {e}")
    return {"made": made, "failed": failed}


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("cast", "shots"):
        print(__doc__)
        return 2
    force = "--force" in argv
    argv = [a for a in argv if a != "--force"]
    size = (576, 1024)
    if "--size" in argv:
        i = argv.index("--size")
        size = tuple(int(x) for x in argv[i + 1].split("x"))
        del argv[i:i + 2]
    r = cast(Path(argv[1]), force) if argv[0] == "cast" else shots(Path(argv[1]), argv[2:], force, size)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if not r["failed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
