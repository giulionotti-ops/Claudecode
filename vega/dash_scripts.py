"""Scripts for the dashboard: read a script file into plain sections, write edits back, keep the owner's verdicts.

A script file is script.json (what the pipeline reads) or script.md / SCRIPT.md. Parsing never shows markdown,
JSON or code signs: every text goes through clean(). Edits go back in the same shape the pipeline already reads
(script.json keeps all its other keys; beats keep their `line` and `picture`)."""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
from pathlib import Path

VERDICT = "script_verdict.json"


def clean(s) -> str:
    """Plain words only: no markdown signs, fences, brackets or braces."""
    t = str(s or "")
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"^\s{0,3}#{1,6}\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*[-*•]\s+", "", t, flags=re.M)
    t = re.sub(r"\s?#[0-9a-fA-F]{3,8}\b", "", t)
    t = re.sub(r"\*{1,3}|_{2,}|`+|~~", "", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"[\[\]{}<>|\\]", "", t)
    t = re.sub(r"^\s*-{3,}\s*$", "", t, flags=re.M)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def _sentences(text: str) -> list[str]:
    return [x.strip() for x in re.split(r"(?<=[.?!])\s+", clean(text)) if x.strip()]


def _film(d: Path) -> tuple[str, list[str]]:
    """(setting, characters) out of the film script next to the script, if there is one."""
    setting, chars = "", []
    md = d / "film_script.md"
    if md.is_file():
        m = re.search(r"\*\*The premise:\*\*\s*(.+)", md.read_text(errors="ignore"))
        if m:
            setting = clean(m.group(1))
    js = d / "film_script.json"
    if js.is_file():
        try:
            notes = str(json.loads(js.read_text()).get("notes") or "")
        except ValueError:
            notes = ""
        m = re.search(r"##\s*(?:Hero asset|Characters?|Cast)[^\n]*\n+(.+?)(?:\n##|\Z)", notes, flags=re.S | re.I)
        if m:
            chars = [" ".join(_sentences(x)[:2]) for x in re.split(r"\n\s*\n", m.group(1).strip())[:2] if clean(x)]
    return setting, chars


def _chars(v) -> list[str]:
    out = []
    for x in v if isinstance(v, list) else ([v] if v else []):
        if isinstance(x, dict):
            name, desc = clean(x.get("name") or x.get("character") or ""), clean(x.get("description") or x.get("desc") or x.get("look") or "")
            out.append(f"{name}: {desc}" if name and desc else name or desc)
        else:
            out.append(clean(x))
    return [x for x in out if x]


def _md_sections(raw: str) -> dict[str, str]:
    secs, cur = {"": []}, ""
    for ln in raw.splitlines():
        m = re.match(r"^\s{0,3}#{1,6}\s*(.+?)\s*#*$", ln)
        if m:
            cur = m.group(1).lower()
            secs.setdefault(cur, [])
        else:
            secs[cur].append(ln)
    return {k: "\n".join(v).strip() for k, v in secs.items()}


def parse(f: Path, fallback_title: str = "") -> dict:
    """Plain sections of one script file: title, setting, characters, story, scenes (voice line + picture)."""
    raw = f.read_text(errors="ignore")
    out = {"title": fallback_title, "setting": "", "characters": [], "story": "", "scenes": [], "format": f.suffix.lstrip(".")}
    if f.suffix == ".json":
        try:
            d = json.loads(raw)
        except ValueError:
            d = {}
        d = d if isinstance(d, dict) else {}
        fs, fc = _film(f.parent)
        out["title"] = clean(d.get("title") or d.get("topic") or fallback_title)
        out["setting"] = clean(d.get("setting") or d.get("scene") or d.get("location") or fs or d.get("angle") or "")
        out["characters"] = _chars(d.get("characters") or d.get("cast")) or fc
        out["story"] = clean(d.get("story") or d.get("script") or d.get("voiceover") or d.get("narration") or d.get("hook") or "")
        beats = d.get("beats") or d.get("scenes") or d.get("lines") or []
        for b in beats if isinstance(beats, list) else []:
            if isinstance(b, dict):
                out["scenes"].append({"voice": clean(b.get("line") or b.get("voice") or b.get("text") or b.get("vo") or ""),
                                      "picture": clean(b.get("picture") or b.get("visual") or b.get("image") or "")})
            elif isinstance(b, str):
                out["scenes"].append({"voice": clean(b), "picture": ""})
        if not out["scenes"] and out["story"]:
            out["scenes"] = [{"voice": s, "picture": ""} for s in _sentences(out["story"])]
        return out
    secs = _md_sections(raw)
    first = next((ln for ln in raw.splitlines() if ln.startswith("#")), "")
    out["title"] = clean(first) or fallback_title

    def pick(*keys):
        for k, v in secs.items():
            if any(x in k for x in keys) and v:
                return v
        return ""
    out["setting"] = clean(pick("setting", "scene", "location", "premise"))
    out["characters"] = [clean(x) for x in re.split(r"\n+", pick("character", "cast")) if clean(x)]
    voice = pick("voice", "narration", "dialogue", "lines")
    out["story"] = clean(pick("story", "script", "plot", "summary")) or clean(voice) or clean(secs.get("", ""))
    for ln in voice.splitlines():
        t = clean(re.sub(r"^\s*(scene|shot)?\s*\d+\s*[:.)-]\s*", "", ln, flags=re.I))
        if t:
            out["scenes"].append({"voice": t, "picture": ""})
    if not out["scenes"]:
        out["scenes"] = [{"voice": s, "picture": ""} for s in _sentences(out["story"])]
    return out


def _changes(old: dict, new: dict) -> list[str]:
    ch = []
    if old["setting"] != new["setting"]:
        ch.append(f"setting now: {new['setting'][:120]}")
    if old["characters"] != new["characters"]:
        ch.append(f"characters now: {'; '.join(new['characters'])[:120]}")
    if old["story"] != new["story"]:
        ch.append(f"story now: {new['story'][:160]}")
    for i, s in enumerate(new["scenes"]):
        o = old["scenes"][i] if i < len(old["scenes"]) else {"voice": "", "picture": ""}
        if o["voice"] != s["voice"]:
            ch.append(f"voice line {i + 1} now: {s['voice'][:120]}")
        if o["picture"] != s["picture"]:
            ch.append(f"picture {i + 1} now: {s['picture'][:120]}")
    return ch[:6]


def save(f: Path, data: dict) -> list[str]:
    """Write the owner's edit back, keeping the file readable by the pipeline. Returns a short list of what changed."""
    old = parse(f)
    new = {"setting": clean(data.get("setting")), "characters": [clean(x) for x in data.get("characters") or [] if clean(x)],
           "story": clean(data.get("story")),
           "scenes": [{"voice": clean(s.get("voice")), "picture": clean(s.get("picture"))} for s in data.get("scenes") or [] if isinstance(s, dict)]}
    if f.suffix == ".json":
        d = json.loads(f.read_text() or "{}")
        if not isinstance(d, dict):
            raise ValueError("script.json is not an object")
        d["setting"], d["characters"], d["script"] = new["setting"], new["characters"], new["story"]
        if "story" in d:   # parse() reads `story` first: keep both in step
            d["story"] = new["story"]
        beats = d.get("beats") if isinstance(d.get("beats"), list) else []
        for i, s in enumerate(new["scenes"]):
            if i < len(beats) and isinstance(beats[i], dict):
                beats[i]["line"] = s["voice"]
                if s["picture"] or "picture" in beats[i]:
                    beats[i]["picture"] = s["picture"]
            elif i >= len(beats):
                beats.append({"line": s["voice"], "picture": s["picture"]})
        d["beats"] = beats[:len(new["scenes"])] if new["scenes"] else beats
        tmp = f.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False))
        tmp.replace(f)
    else:
        lines = [f"# {old['title']}", "", "## Scene / setting", new["setting"], "", "## Characters", *new["characters"], "", "## Story", new["story"], "", "## Voice lines"]
        lines += [f"Scene {i + 1}: {s['voice']}" + (f" ({s['picture']})" if s["picture"] else "") for i, s in enumerate(new["scenes"])]
        f.write_text("\n".join(lines) + "\n")
    return _changes(old, new)


def verdict(d: Path) -> dict:
    try:
        return json.loads((d / VERDICT).read_text())
    except (OSError, ValueError):
        return {}


def set_verdict(d: Path, decision: str, note: str = "") -> dict:
    v = {"decision": decision, "note": note.strip(), "at": dt.datetime.now().isoformat(timespec="seconds")}
    (d / VERDICT).write_text(json.dumps(v))
    return v


def remove(f: Path) -> None:
    """Delete = move the script and its film files into .deleted/ (can be put back by hand)."""
    trash = f.parent / ".deleted"
    trash.mkdir(exist_ok=True)
    for name in (f.name, "film_script.json", "film_script.md", "script_review.json", VERDICT):
        p = f.parent / name
        if p.is_file():
            shutil.move(str(p), str(trash / name))


def restore(d: Path) -> None:
    """Put back script files an older delete moved into .deleted/ (the owner's reject verdict stays behind)."""
    trash = d / ".deleted"
    for name in ("script.json", "script.md", "film_script.json", "film_script.md", "script_review.json"):
        p = trash / name
        if p.is_file() and not (d / name).exists():
            shutil.move(str(p), str(d / name))
