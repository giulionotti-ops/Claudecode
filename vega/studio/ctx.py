"""Context pack: everything a role must read first, gathered by a script, not by the AI (no tokens spent looking).

python3 -m studio.ctx <aid> <role> [videos/NNN]   -> prints it and writes neesmo/ctx/<role>.md
The pipeline builds it before every role session; the role reads that one file instead of tailing six.
"""
import json
import sys
from pathlib import Path

from . import channel, stage, state

BOARD_N = 40


def _tail(p: Path, n: int) -> list[str]:
    try:
        return [x for x in p.read_text(errors="replace").splitlines() if x.strip()][-n:]
    except OSError:
        return []


def _text(p: Path, limit: int = 4000) -> str:
    try:
        t = p.read_text(errors="replace").strip()
    except OSError:
        return ""
    return t if len(t) <= limit else t[:limit] + "\n...(cut)"


def board_for(aid: str, role: str, n: int = BOARD_N) -> list[str]:
    """Last board lines addressed to this role (or to everyone), plus the newest 5 for context."""
    lines = _tail(channel.paths(aid)["board"], 200)
    mine = [x for x in lines if f"@{role}" in x or "@all" in x]
    if role == "supervisor":   # the supervisor is the Director: it reads its own notes too
        mine = [x for x in lines if "@director" in x or "@supervisor" in x or "@all" in x]
    keep = mine[-n:]
    for x in lines[-5:]:
        if x not in keep:
            keep.append(x)
    return keep


def open_requests(aid: str) -> list[str]:
    """Requests not ticked yet (`- [x]` = done)."""
    return [x for x in _tail(channel.paths(aid)["requests"], 400)
            if x.lstrip().startswith("-") and "[x]" not in x[:8].lower()]


def stage_line(vdir: Path | None) -> str:
    if not vdir:
        return ""
    s = stage.read(vdir)
    if not s:
        return "Stage: none yet (new video) - GO."
    cur, st = s.get("current"), s.get("state")
    go = "GO: do only this stage." if st == "working" else "STOP: the owner is reviewing it; do nothing."
    return f"Stage: {cur} ({st}), done: {', '.join(s.get('done') or []) or 'none'}. {go}"


def new_inspiration(aid: str, mark: bool = True) -> tuple[list[str], list[str]]:
    """(new, all) owner inspiration images; new = not seen by the marketer before."""
    d = channel.paths(aid)["inspiration"]
    seen_p = channel.paths(aid)["n"] / "ctx" / "inspiration_seen.json"
    seen = set(channel.read_json(seen_p, []))
    allf = sorted(p.name for p in d.glob("*") if p.is_file() and not p.name.startswith(".")) if d.is_dir() else []
    new = [f for f in allf if f not in seen]
    if mark and new:
        channel.write_json(seen_p, allf)
    return new, allf


def past_topics(aid: str) -> list[str]:
    return [f"{v['id']}: {v.get('title') or v.get('hook') or v.get('topic') or '?'} [{v.get('status', '')}]"
            for v in channel.queue(aid)]


def _files(vdir: Path, names: list[str]) -> list[str]:
    return [f"{n} {'yes' if (vdir / n).exists() else 'MISSING'}" for n in names]


def build(aid: str, role: str, vdir: Path | None = None) -> str:
    p = channel.paths(aid)
    d = state.channel_dir(aid)
    out = [f"# Context for the {role}" + (f", video {vdir.name}" if vdir else ""),
           "Gathered by a script. Read it instead of opening these files yourself.", ""]
    sl = stage_line(vdir)
    if sl:
        out += [sl, ""]
    req = open_requests(aid)
    out += ["## Open owner requests (beat the style)", *(req or ["none"]), ""]
    if role == "marketer":
        out += ["## Brief", _text(p["brief"]), "", "## Lessons", _text(p["lessons"]) or "none yet", ""]
        out += ["## Owner verdicts (feedback.md, last 40)", *(_tail(p["feedback"], 40) or ["none yet"]), ""]
        out += ["## Past videos (never repeat a topic)", *(past_topics(aid) or ["none yet"]), ""]
        new, allf = new_inspiration(aid)
        out += ["## Inspiration images", f"new: {', '.join(new) or 'none'}",
                f"all ({len(allf)}): {', '.join(allf) or 'none'}", ""]
    if role in ("producer", "director", "supervisor") and vdir:
        style = channel.read_json(p["style"], {})
        keys = ("engine", "size", "voice", "voice_id", "music_level", "template", "look")
        out += ["## Style", json.dumps({k: style[k] for k in keys if k in style}, ensure_ascii=False), ""]
        out += ["## Owner sheets (inspiration/): " + (", ".join(new_inspiration(aid, mark=False)[1]) or "none"), ""]
        refs = sorted(x.name for x in (vdir / "refs").glob("*") if x.is_dir()) if (vdir / "refs").is_dir() else []
        out += ["## References already fetched (refs/): " + (", ".join(refs) or "none"), ""]
    if role == "producer" and vdir:
        out += ["## Files", *_files(vdir, ["script.json", "SOURCES.md", "shotlist.json", "film_script.md",
                                         "skills_plan.md", "shotlist_notes.md"]), ""]
    if role == "supervisor" and vdir:
        g = channel.read_json(vdir / "gate.json", {})
        a = channel.read_json(vdir / "audit.json", {})
        out += ["## Script checks", f"gate ok={g.get('ok')} problems: {'; '.join(g.get('problems') or []) or 'none'}",
                "audit missing skills: " + ("; ".join(f"{r}: {', '.join(x['missing'])}"
                                                     for r, x in (a.get('roles') or {}).items() if x.get('missing'))
                                            or "none"), ""]
        out += ["## Files", *_files(vdir, ["contact.jpg", "qa/hook_sheet.jpg", "qa/beats_sheet.jpg",
                                         "qa/phone_sheet.jpg", "film_script.md", "shotlist_notes.md"]), ""]
    if role == "analyst":
        out += ["## Stats summary", _text(p["n"] / "stats_summary.md", 8000) or "none", "",
                "## Current lessons", _text(p["lessons"]) or "none", ""]
    out += [f"## Board (to @{role}, last {BOARD_N})", *(board_for(aid, role) or ["empty"]), ""]
    text = "\n".join(out)
    dest = p["n"] / "ctx" / f"{role}.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text)
    return text


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    aid, role = argv[0], argv[1]
    vdir = (state.channel_dir(aid) / argv[2]) if len(argv) > 2 else None
    print(build(aid, role, vdir))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
