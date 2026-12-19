"""Everything the AI video model gets for each shot, gathered by a script (owner's rule: blockout made, feed it all).

python3 -m studio.draftfeed videos/NNN [--fps 24]      (Wan 2.2 VACE films at 16 fps: --fps 16)
Writes videos/NNN/draft/feed/:
  NN_layout.mp4   the blockout clip of that shot = the control video (camera path, character motion, placement)
  NN_ref.png      the shot's cast sheets on white (Wan VACE reference image)
  refsheet.jpg    one reference sheet on black: a panel per cast member, prop and location (consistency)
  feed.json       per shot: layout, keyframe, frames, the full prompt (cast looks + camera + action + look), seed
The producer then runs the model's own runner on it (LTX-2.5: Layout-To-Render IC-LoRA; Wan 2.2 VACE: control
video + reference images). Missing pieces are listed under "missing": fix them before renting a GPU.
No keyframes (owner's rule): the look comes from the owner's character sheets (inspiration/characters/<name>.png)
and scene art (inspiration/), plus the prompt.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

from . import channel

PANEL = 512


def _cast(sl: dict) -> list[dict]:
    """shotlist `cast`: [{"name", "look", "sheet"?}] - the fixed description that never changes between shots."""
    return [c for c in sl.get("cast") or [] if isinstance(c, dict) and c.get("name")]


def sheet_for(vdir: Path, c: dict) -> Path | None:
    """The cast member's sheet: cast[].sheet, else the owner's upload in inspiration/characters/ named after them
    (full name or first name, any case: daniel_mercer.png, Daniel.jpg)."""
    if c.get("sheet") and (vdir / c["sheet"]).exists():
        return vdir / c["sheet"]
    aid_dir = vdir.parent.parent if vdir.parent.name == "videos" else None
    d = aid_dir / "inspiration" / "characters" if aid_dir else None
    if not d or not d.is_dir():
        return None
    keys = {re.sub(r"[^a-z0-9]", "", c["name"].lower()), re.sub(r"[^a-z0-9]", "", c["name"].lower().split()[0])}
    for f in sorted(d.iterdir()):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") and re.sub(r"[^a-z0-9]", "", f.stem.lower()) in keys:
            return f
    return None


def _who(shot: dict, cast: list[dict]) -> list[dict]:
    names = shot.get("who")
    if isinstance(names, list):
        return [c for c in cast if c["name"] in names]
    text = " ".join(str(shot.get(k, "")) for k in ("action", "composition", "idea")).lower()
    return [c for c in cast if c["name"].lower().split()[0] in text]


def _sheets(vdir: Path, aid_dir: Path | None) -> list[Path]:
    out = []
    if aid_dir and (aid_dir / "inspiration").is_dir():   # the owner's scene art first, then Pinterest sheets
        out += sorted(p for p in (aid_dir / "inspiration").iterdir()
                      if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    out += sorted((vdir / "refs").glob("*/sheet.jpg")) if (vdir / "refs").is_dir() else []
    return out


def refsheet(vdir: Path, cast: list[dict], extra: list[Path], dest: Path) -> Path | None:
    """Cast sheets first (largest panels carry over best), then props/locations; black background, no text."""
    from PIL import Image
    imgs = [p for p in (sheet_for(vdir, c) for c in cast) if p]
    imgs += [p for p in extra if p not in imgs]
    imgs = imgs[:6]
    if not imgs:
        return None
    cols = min(3, len(imgs))
    rows = math.ceil(len(imgs) / cols)
    sheet = Image.new("RGB", (cols * PANEL, rows * PANEL), "black")
    for i, p in enumerate(imgs):
        try:
            im = Image.open(p).convert("RGB")
        except OSError:
            continue
        im.thumbnail((PANEL - 16, PANEL - 16))
        x, y = (i % cols) * PANEL + (PANEL - im.width) // 2, (i // cols) * PANEL + (PANEL - im.height) // 2
        sheet.paste(im, (x, y))
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest, quality=92)
    return dest


def castref(vdir: Path, who: list[dict], dest: Path) -> Path | None:
    """The shot's cast sheets side by side on white = Wan VACE's reference image (who looks how)."""
    from PIL import Image
    ims = []
    for c in who:
        p = sheet_for(vdir, c)
        if p:
            try:
                ims.append(Image.open(p).convert("RGB"))
            except OSError:
                pass
    if not ims:
        return None
    hgt = 768
    ims = [im.resize((max(1, im.width * hgt // im.height), hgt)) for im in ims[:3]]
    out = Image.new("RGB", (sum(im.width for im in ims) + 16 * (len(ims) + 1), hgt + 32), "white")
    x = 16
    for im in ims:
        out.paste(im, (x, 16))
        x += im.width + 16
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest)
    return dest


def negative(aid_dir: Path | None) -> str:
    """The Negative prompt section of the channel's style-prompt.md (one line, or the paragraph after the heading)."""
    try:
        t = (aid_dir / "neesmo" / "style-prompt.md").read_text()
    except (OSError, TypeError):
        return ""
    lines = t.splitlines()
    for i, ln in enumerate(lines):
        if "negative" in ln.lower():
            rest = ln.split(":", 1)[1].strip(" *") if ":" in ln else ""
            if rest:
                return rest
            body = []
            for x in lines[i + 1:]:
                if not x.strip():
                    if body:
                        break
                    continue
                if x.lstrip().startswith("#") or (x.startswith("**") and body):
                    break
                body.append(x.strip(" -*"))
            j = " ".join(body)
            return j.split(":", 1)[1].strip() if j.lower().startswith("negative:") else j
    return ""


# What each input is for (owner's rule): tell the video model every time.
ROLES = {
    "layout": "Blockout = skeleton: follow its camera angles and moves, story beats, timing, lighting and character "
              "blocking/animation as a guide, but make all movement realistic. Do not copy its clay look.",
    "script": "Script = the story.",
    "ref": "Character and scene sheets = keep every character and place consistent in every shot.",
    "style": "Style prompt = design everything else in this style.",
}
GUIDE = ("Follow the layout video for camera, blocking and timing only; realistic natural motion; "
         "characters and places match the reference sheets; final look from the style below.")


def prompt(sl: dict, shot: dict, who: list[dict], style_look: str) -> str:
    look = sl.get("look") or {}
    look_t = "; ".join(f"{k}: {v}" for k, v in look.items()) if isinstance(look, dict) else str(look)
    parts = [GUIDE, f"{shot.get('size', '')} {shot.get('angle', '')}, {shot.get('lens', '')}. Camera: {shot.get('camera', '')}.",
             *(f"{c['name']}: {c['look']}." for c in who if c.get("look")),
             f"Action: {shot.get('action', '')}.", f"Composition: {shot.get('composition', '')}.",
             f"Lighting: {shot.get('lighting', '')}. Palette: {shot.get('palette', '')}.",
             f"Look: {style_look or look_t}."]
    return " ".join(p for p in parts if p.split(":")[-1].strip(" .")).strip()


def build(vdir: Path, fps: int = 24) -> dict:
    vdir = Path(vdir)
    sl = channel.read_json(vdir / "shotlist.json", {})
    block = vdir / "draft" / "blockout.mp4"
    feed = vdir / "draft" / "feed"
    feed.mkdir(parents=True, exist_ok=True)
    missing, warn = [], []
    if not block.exists():
        missing.append("draft/blockout.mp4")
    cast = _cast(sl)
    if not cast:
        missing.append("shotlist.json `cast` (name + fixed look for every character)")
    aid_dir = vdir.parent.parent if vdir.parent.name == "videos" else None
    sheets = _sheets(vdir, aid_dir)
    rs = refsheet(vdir, cast, sheets, feed / "refsheet.jpg")
    if not rs:
        missing.append("references (cast sheets, refs/*/sheet.jpg or inspiration/)")
    style = channel.read_json(aid_dir / "neesmo" / "style.json", {}) if aid_dir else {}
    style_look = style.get("look") if isinstance(style.get("look"), str) else ""
    shots = []
    for s in sl.get("shots") or []:
        sid = f"{int(s['id']):02d}" if str(s["id"]).isdigit() else str(s["id"])
        dur = max(0.4, float(s["end"]) - float(s["start"]))
        frames = 8 * math.ceil(dur * fps / 8) + 1               # LTX grid 8k+1 (Wan accepts 4k+1: 8k+1 fits both)
        lay = feed / f"{sid}_layout.mp4"
        if block.exists():
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{float(s['start']):.3f}", "-i", str(block),
                            "-t", f"{frames / fps:.3f}", "-vf", f"fps={fps}", "-an", "-c:v", "libx264", "-crf", "18",
                            str(lay)], check=True)
        key = None   # owner: no keyframes, ever. Character sheets + scene art carry the look.
        who = _who(s, cast)
        ref = castref(vdir, who, feed / f"{sid}_ref.png")
        shots.append({"ref": str(ref.relative_to(vdir)) if ref else None, "id": sid, "start": s["start"], "dur": round(dur, 2), "frames": frames,
                      "layout": str(lay.relative_to(vdir)), "keyframe": str(key.relative_to(vdir)) if key else None,
                      "cast": [c["name"] for c in who], "prompt": prompt(sl, s, who, style_look),
                      "seed": 1000 + len(shots)})
    out = {"roles": ROLES, "fps": fps, "negative": negative(aid_dir), "refsheet": str(rs.relative_to(vdir)) if rs else None, "shots": shots, "missing": missing, "warn": warn}
    channel.write_json(feed / "feed.json", out)
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    fps = 24
    if "--fps" in argv:
        i = argv.index("--fps")
        fps = int(argv[i + 1])
        del argv[i:i + 2]
    r = build(Path(argv[0]), fps)
    print(json.dumps({"shots": len(r["shots"]), "refsheet": r["refsheet"], "missing": r["missing"], "warn": r["warn"]}, ensure_ascii=False, indent=1))
    return 0 if not r["missing"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
