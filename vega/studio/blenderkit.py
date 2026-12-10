"""The Golden Blender style (skill `neesmo-blender-kit`), called the neesmo way.

The kit's own scripts (kit.py, scenes/, tools/) and its RECIPE rules are kept as they are; this file only
decides how they are called inside neesmo: work folder, logins, the video folder, the channel's size.

    python3 -m studio.blenderkit doctor
    python3 -m studio.blenderkit args   videos/NNN                 # story -> blender/scene_args.json (no tokens)
    python3 -m studio.blenderkit stills videos/NNN [--scene S]     # draft stills of the key moments + stills_sheet.jpg
    python3 -m studio.blenderkit render videos/NNN [--scene S]     # the full picture -> blender/picture.mp4 + sheet
    python3 -m studio.blenderkit kit <kit.py args...>              # prop / asset / model / critic / sheet, same env

S is a kit scene name (guardian, street) or a scene script; default videos/NNN/blender/scene.py.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import state

ENGINE = "neesmo-blender-kit"
WORK = state.DIR / "blender"            # renders, generated props/creatures, Sculta, the HF client (never wiped)
WPS = 2.6                               # spoken words per second (the channel's voice pace)


def kit_dir() -> Path:
    for d in (state.KIT / ".claude" / "skills" / ENGINE, state.STUDIO / "skills" / ENGINE):
        if (d / "kit.py").exists():
            return d
    raise SystemExit("the Golden Blender kit is not installed (Settings > System > install)")


def _env_file_has(key: str) -> bool:
    for f in (Path.home() / ".env", WORK / ".env"):
        try:
            if any(l.strip().startswith(key + "=") and l.split("=", 1)[1].strip().strip("'\"")
                   for l in f.read_text().splitlines()):
                return True
        except OSError:
            pass
    return False


def hf_connected() -> bool:
    """True when a Hugging Face token is saved (never returns or prints the token itself)."""
    return bool(os.environ.get("HF_TOKEN")) or _env_file_has("HF_TOKEN")


def save_hf_token(token: str) -> None:
    """Write HF_TOKEN=... into ~/.env (mode 600), replacing an older one. The token is never logged."""
    token = token.strip()
    if not re.fullmatch(r"hf_[A-Za-z0-9]{20,}", token):
        raise ValueError("That does not look like a Hugging Face token (it starts with hf_).")
    f = Path.home() / ".env"
    lines = [l for l in (f.read_text().splitlines() if f.exists() else []) if not l.strip().startswith("HF_TOKEN=")]
    lines.append(f"HF_TOKEN={token}")
    f.write_text("\n".join(lines) + "\n")
    f.chmod(0o600)


def forget_hf_token() -> None:
    f = Path.home() / ".env"
    if f.exists():
        f.write_text("".join(l + "\n" for l in f.read_text().splitlines() if not l.strip().startswith("HF_TOKEN=")))


def env() -> dict:
    """The kit's environment: work folder, and model libraries (the server's own first, then neesmo's)."""
    e = dict(os.environ)
    e["KIT_WORK"] = str(WORK)
    libs = [p for p in e.get("ASSET_LIBRARIES", "").split(os.pathsep) if p.strip()]
    for p in (WORK / "library", WORK / "assets", Path.home() / "models", Path.home() / "assets"):
        if p.is_dir() and str(p) not in libs:
            libs.append(str(p))
    e["ASSET_LIBRARIES"] = os.pathsep.join(libs)
    return e


def kit(*args, check: bool = False) -> int:
    WORK.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, str(kit_dir() / "kit.py"), *map(str, args)], env=env())
    if check and r.returncode:
        raise SystemExit(r.returncode)
    return r.returncode


# ------------------------------------------------------------------ story -> scene arguments
def _read(p: Path, default):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _words(x) -> int:
    if isinstance(x, dict):
        x = " ".join(str(v) for v in x.values())
    elif isinstance(x, list):
        x = " ".join(str(v) for v in x)
    return len(str(x or "").split())


def scene_args(vdir: Path) -> dict:
    """neesmo's script + shot list -> the scene's arguments: length, fps, preset, title, key-moment frames.
    Written to videos/NNN/blender/scene_args.json; the scene script and `stills`/`render` read it."""
    vdir = Path(vdir)
    s = _read(vdir / "script.json", {})
    shots = (_read(vdir / "shotlist.json", {}) or {}).get("shots") or []
    draft = _read(vdir / "draft.json", {}).get("draft", False)
    fps = 15 if draft else 24
    spoken = _words(s.get("script")) or sum(_words(x.get("line")) for x in shots)
    seconds = round(min(60.0, max(5.0, spoken / WPS + 1.0)), 1)
    total = int(seconds * fps)
    # one key moment per shot, at the middle of its share of the voice-over (by words)
    weights = [max(1, _words(x.get("line") or x.get("idea"))) for x in shots] or [1, 1, 1]
    keys, t = [], 0
    for w in weights:
        keys.append(max(1, min(total, int((t + w / 2) / sum(weights) * total))))
        t += w
    if len(keys) > 6:   # at most 6 stills for the owner to judge
        keys = [keys[round(i * (len(keys) - 1) / 5)] for i in range(6)]
    a = {"seconds": seconds, "fps": fps, "frames_total": total, "preset": "draft" if draft else "final",
         "title": s.get("title", ""), "hook": s.get("hook", ""), "key_frames": sorted(set(keys)),
         "shots": [{"id": x.get("id"), "line": x.get("line"), "idea": x.get("idea"), "action": x.get("action")}
                   for x in shots]}
    out = vdir / "blender"
    out.mkdir(exist_ok=True)
    (out / "scene_args.json").write_text(json.dumps(a, indent=1, ensure_ascii=False))
    return a


def _scene(vdir: Path, scene: str | None) -> str:
    if scene:
        return str(Path(scene).resolve()) if scene.endswith(".py") else scene
    p = vdir / "blender" / "scene.py"
    if not p.exists():
        raise SystemExit(f"write the scene first: {p} (start from the kit's scenes/guardian.py, keep RECIPE.md)")
    return str(p.resolve())


def _size(vdir: Path) -> str:
    if _read(vdir / "draft.json", {}).get("draft"):
        return _read(vdir / "draft.json", {}).get("size", "540x960")
    sty = _read(vdir.parent.parent / "neesmo" / "style.json", {})
    return sty.get("size", "1080x1920")


# ------------------------------------------------------------------ stills for approval, then the render
def stills(vdir: Path, scene: str | None = None, frames: str | None = None) -> Path:
    """Draft stills of the key moments + a numbered sheet the owner approves before the full render."""
    vdir = Path(vdir)
    a = _read(vdir / "blender" / "scene_args.json", {}) or scene_args(vdir)
    frames = frames or ",".join(map(str, a["key_frames"]))
    out = vdir / "blender" / "stills"
    if out.exists():
        shutil.rmtree(out)
    code = kit("stills", _scene(vdir, scene), "--out", out, "--preset", "draft", "--seconds", a["seconds"],
               "--frames", frames)
    pngs = sorted(out.glob("*.png"))
    if code or not pngs:
        raise SystemExit("the stills did not render; read " + str(out / "render.log"))
    from .artrefs import _sheet
    sheet = vdir / "blender" / "stills_sheet.jpg"
    _sheet(pngs, sheet)
    (vdir / "blender" / "stills.json").write_text(json.dumps(
        {"frames": frames, "stills": [str(p.relative_to(vdir)) for p in pngs], "sheet": str(sheet.relative_to(vdir))},
        indent=1))
    print(f"stills: {len(pngs)} -> {sheet}")
    return sheet


def render(vdir: Path, scene: str | None = None) -> Path:
    """The full picture in the channel's size (silent; the producer adds voice, captions, music) + a contact sheet."""
    vdir = Path(vdir)
    a = _read(vdir / "blender" / "scene_args.json", {}) or scene_args(vdir)
    out = vdir / "blender" / "render"
    code = kit("render", _scene(vdir, scene), "--out", out, "--preset", a["preset"], "--seconds", a["seconds"])
    mp4s = sorted(out.glob("*.mp4"), key=lambda p: p.stat().st_mtime)
    if code or not mp4s:
        raise SystemExit("the render failed; read " + str(out / "render.log"))
    w, h = _size(vdir).split("x")
    pic = vdir / "blender" / "picture.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4s[-1]), "-vf",
                    f"scale={w}:{h}:flags=lanczos,setsar=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    "-an", str(pic)], check=True)
    kit("sheet", pic, "--out", vdir / "blender" / "sheet.jpg")
    print(f"picture: {pic}  sheet: {vdir / 'blender' / 'sheet.jpg'}")
    return pic


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "doctor":
        return kit("doctor")
    if cmd == "kit":
        return kit(*rest)
    opt = lambda k: rest[rest.index(k) + 1] if k in rest and rest.index(k) + 1 < len(rest) else None
    if not rest:
        print(__doc__)
        return 2
    vdir = Path(rest[0])
    if cmd == "args":
        print(json.dumps(scene_args(vdir), indent=1, ensure_ascii=False))
    elif cmd == "stills":
        stills(vdir, opt("--scene"), opt("--frames"))
    elif cmd == "render":
        render(vdir, opt("--scene"))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
