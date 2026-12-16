"""Video projects of one agent, for the agent dashboard: script, frames, a render, a stage.

Studio channel agents list their queue; any other agent is found by scanning its folder for
folders that hold a script (SCRIPT.md / script.md / script.json) or a final mp4.
"""
import json
import os
import re
import time
from pathlib import Path

SKIP = {".trash", ".deleted", ".git", "node_modules", ".venv", "venv", "__pycache__", ".claude", ".roles"}
SCRIPTS = ("SCRIPT.md", "script.md", "script.json")
IMG = (".png", ".jpg", ".jpeg", ".webp")
FILE_EXT = IMG + (".mp4", ".md", ".json")
MAX_FRAMES, MAX_PROJECTS, TTL = 12, 20, 30
_cache: dict[str, tuple[float, list]] = {}


def _skip(name: str) -> bool:
    return name in SKIP or name.startswith("frames")


def _images(d: Path) -> list[Path]:
    out = []
    for sub in (d / "qa", d):
        if not sub.is_dir():
            continue
        try:
            fs = sorted(f for f in sub.iterdir() if f.is_file() and f.suffix.lower() in IMG)
        except OSError:
            continue
        contact = [f for f in fs if f.name.lower().startswith("contact")]
        out += contact + [f for f in fs if f not in contact]
    return list(dict.fromkeys(out))[:MAX_FRAMES]


def _video(d: Path) -> Path | None:
    try:
        mp4 = [f for f in d.iterdir() if f.is_file() and f.suffix.lower() == ".mp4"]
    except OSError:
        return None
    for pre in ("final", "test"):
        hit = sorted((f for f in mp4 if f.name.lower().startswith(pre)), key=lambda f: -f.stat().st_mtime)
        if hit:
            return hit[0]
    return max(mp4, key=lambda f: f.stat().st_mtime, default=None)


def _script(d: Path) -> Path | None:
    return next((d / n for n in SCRIPTS if (d / n).is_file()), None)


def _read(p: Path, n: int = 4000) -> str:
    try:
        return p.read_text(errors="replace")[:n]
    except OSError:
        return ""


def _json_text(raw: str) -> tuple[str, str]:
    """(title, text) out of a script.json, whatever its shape."""
    try:
        d = json.loads(raw)
    except ValueError:
        return "", raw
    if not isinstance(d, dict):
        return "", ""
    title = str(d.get("title") or d.get("name") or "")
    parts = []
    for k in ("hook", "script", "voiceover", "text", "narration", "lines", "scenes", "beats"):
        v = d.get(k)
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, list):
            for x in v:
                parts.append(x if isinstance(x, str) else str(x.get("text") or x.get("voice") or x.get("line") or x.get("vo") or "") if isinstance(x, dict) else "")
    return title, "\n".join(p for p in parts if p)


def _describe(sp: Path | None, fallback: str) -> tuple[str, str]:
    if sp is None:
        return fallback, ""
    raw = _read(sp, 2_000_000 if sp.suffix == ".json" else 4000)
    if sp.suffix == ".json":
        title, text = _json_text(raw)
        return title or fallback, text[:600]
    lines = [ln.rstrip() for ln in raw.splitlines()]
    title = next((re.sub(r"^#+\s*", "", ln) for ln in lines if ln.startswith("#")), "") or fallback
    body = "\n".join(ln for ln in lines if ln.strip() and not ln.startswith("#"))
    return title.strip(), body[:600]


def _rel(root: Path, f: Path | None) -> str:
    return str(f.relative_to(root)) if f else ""


def _project(root: Path, d: Path, vid: str, status: str = "") -> dict:
    sp, vf, imgs = _script(d), _video(d), _images(d)
    heading, excerpt = _describe(sp, d.name)
    q = re.search(r'["\u201c]([^"\u201d]+)["\u201d]', heading)
    slug = re.sub(r"[-_]+", " ", re.sub(r"^\d+[-_ ]*", "", d.name)).strip() or d.name
    title = (q.group(1).strip().rstrip(":").strip().title() if q and q.group(1).strip().isupper() else q.group(1).strip().rstrip(":").strip() if q
             else heading.rstrip(":").strip() if sp is not None and sp.suffix == ".json" and heading != d.name else slug[:1].upper() + slug[1:])
    stage = ("posted" if status in ("posted", "scheduled") else "final" if vf and vf.name.lower().startswith("final")
             else "test render" if vf else "scripting")
    times = [f.stat().st_mtime for f in [sp, vf, *imgs] if f]
    mt = max(times) if times else d.stat().st_mtime
    poster = next((f for f in imgs if not f.name.lower().startswith("contact")), imgs[0] if imgs else None)
    return {"id": vid, "title": title, "slug": d.name, "size_mb": round(vf.stat().st_size / 1e6, 1) if vf else 0, "updated": mt, "stage": stage, "status": status, "script_path": _rel(root, sp),
            "poster": _rel(root, poster), "video": _rel(root, vf), "frames": [_rel(root, f) for f in imgs],
            "script_excerpt": excerpt}


def _scan(root: Path) -> list[dict]:
    out, base = [], len(root.parts)
    for cur, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if not _skip(x))
        depth = len(Path(cur).parts) - base
        if depth >= 3:
            dirs[:] = []
        d = Path(cur)
        if depth and (any(n in files for n in SCRIPTS) or any(f.lower().startswith("final") and f.lower().endswith(".mp4") for f in files)):
            out.append(_project(root, d, _rel(root, d)))
    out.sort(key=lambda p: -p["updated"])
    return out[:MAX_PROJECTS]


def videos(aid: str, root: Path, channel_items: list[dict] | None = None) -> list[dict]:
    hit = _cache.get(aid)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    root = root.resolve()
    if channel_items is not None:
        out = []
        for v in channel_items:
            d = Path(v.get("dir") or "")
            if d.is_dir() and root in d.resolve().parents:
                out.append(_project(root, d.resolve(), str(v.get("id")), str(v.get("status") or "")))
        out.sort(key=lambda p: -p["updated"])
        out = out[:MAX_PROJECTS]
    else:
        out = _scan(root) if root.is_dir() else []
    _cache[aid] = (time.time(), out)
    return out


def file_path(root: Path, p: str) -> Path | None:
    """A file inside the agent folder only, and only a picture, mp4, md or json."""
    root = root.resolve()
    try:
        f = (root / p).resolve() if not os.path.isabs(p) else Path(p).resolve()
    except (OSError, ValueError, RuntimeError):
        return None
    if root not in f.parents or not f.is_file() or f.suffix.lower() not in FILE_EXT:
        return None
    return f
