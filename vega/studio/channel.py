"""Channel agents: one card on the home screen that runs a whole YouTube channel or Instagram account.

A channel agent is a folder with a main agent, the Director (the session the owner talks to; it runs the
channel and decides what's next), plus four subagent roles that run as short, separate Claude sessions:
marketer (topic, hooks, script), producer (the video), supervisor (checks every video before the owner
sees it) and analyst (numbers -> lessons). They talk through `neesmo/board.md`; the owner talks to them through
`neesmo/requests.md` (from the home chat, by tagging the agent). Everything the scripts can do
(scheduling, gates, uploads, stats) is plain Python, so tokens go only to creative work.

Folder:
  CLAUDE.md                 brief every session there reads
  neesmo/settings.json      cadence, slots, auto-schedule ...      (studio.state.channel)
  neesmo/brief.md           what the channel is about
  neesmo/style.json         look, voice, engine, template = last approved video
  neesmo/lessons.md         analyst's rules
  neesmo/board.md           role-to-role notes
  neesmo/requests.md        owner requests (open ones beat the style)
  neesmo/queue.json         every video and its status
  neesmo/events.jsonl       what happened, for the card
  neesmo/prompts/*.md       role briefs (copied from studio/roles, refreshed on update)
  inspiration/              images the owner gives as inspiration
  videos/NNN-slug/          one folder per video
  .claude/skills/*          links to the shared kit
"""
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import subprocess
import threading
from contextlib import contextmanager
from pathlib import Path

from . import state, stylepack

ROLES = ["marketer", "producer", "supervisor", "analyst"]
ROLE_LABEL = {"marketer": "Hooks & scripts", "producer": "Video", "supervisor": "Quality check", "analyst": "Analysis"}
# Skills by group. The channel folder links only the general ones (every role, and the Director, sees
# those); each role runs in its own folder .roles/<role>/ that links its group's skills too, so a session
# loads only what its job needs.
SKILL_GROUPS = {
    "general": ["neesmo-viral-rules", "neesmo-director", "neesmo-automator", "video-director"],
    # marketer: topic, hooks, script, title and caption
    "marketing": ["viral-hooks", "viral-captions-and-ctas", "viral-short-form", "viral-short-form-ideas",
                  "viral-youtube-shorts", "viral-instagram-reels", "content-strategy", "copywriting", "copy-editing",
                  "marketing-psychology", "social", "marketing-ideas", "competitor-profiling", "customer-research",
                  "reverse-engineer-marketing"],
    # producer: picture, voice, sound, render
    "content": ["neesmo-3d", "threejs-fundamentals", "threejs-lighting", "threejs-materials", "threejs-textures",
                "threejs-geometry", "threejs-animation", "threejs-shaders", "threejs-postprocessing",
                "claude-drawing-skill", "huashu-art-motion", "bang-motion", "lemo-opuscar", "seedance-2-5-prompter",
                "nano-banana-pro", "short-editing", "clips", "video-editing", "ffmpeg-captions-subtitles", "ffmpeg",
                "voicestudio", "moneyprinterturbo-video", "vox-explainer-skill"],
    # supervisor: checks the finished video, the hook and the words before the owner sees them
    "quality": ["ffmpeg-analyse-video", "watch", "verify-and-stop", "viral-hooks", "copy-editing"],
    # analyst: numbers -> lessons
    "analysis": ["analytics", "ab-testing", "ffmpeg-analyse-video", "watch", "task-observer", "competitor-profiling",
                 "reverse-engineer-marketing"],
}
SKILLS = list(dict.fromkeys(x for g in SKILL_GROUPS.values() for x in g))
# "editor" works in a video's own chat (#NNN): changes can touch the words and the picture
ROLE_GROUPS = {"supervisor": ["quality"], "marketer": ["marketing"], "producer": ["content"], "analyst": ["analysis"],
               "editor": ["marketing", "content"]}
GENERAL_PLUGINS = {"caveman@caveman": True, "claude-mem@thedotmack": True}
ROLE_PLUGINS = {r: {**GENERAL_PLUGINS, "superpowers@claude-plugins-official": r in ("producer", "editor")}
                for r in ROLE_GROUPS}
PLUGINS = {**GENERAL_PLUGINS, "superpowers@claude-plugins-official": False}
# which art style (from the avatar picker) maps to which video engine skill
ENGINE_FOR_STYLE = {"chalk": "claude-drawing-skill", "papercut": "claude-drawing-skill", "flat": "claude-drawing-skill",
                    "synthwave": "bang-motion", "bold": "huashu-art-motion", "real": "neesmo-3d"}
PLATFORM_NAME = {"youtube": "YouTube", "instagram": "Instagram and Facebook", "director": "YouTube, Instagram and Facebook (one video, every version)"}
WHERE = {"youtube": "YouTube channel", "instagram": "Instagram account and Facebook Page", "director": "YouTube channel, Instagram account and Facebook Page"}


def edition_of(platforms: list[str]) -> str:
    """The PLATFORM_NAME / WHERE key for a list of platforms."""
    return "director" if len(platforms) > 1 else (platforms[0] if platforms else "youtube")
VOICES = {"youtube": "en-US-AndrewNeural", "instagram": "en-US-AvaNeural"}


def paths(aid: str) -> dict[str, Path]:
    d = state.channel_dir(aid)
    n = d / "neesmo"
    return {"dir": d, "n": n, "brief": n / "brief.md", "style": n / "style.json", "lessons": n / "lessons.md",
            "board": n / "board.md", "requests": n / "requests.md", "queue": n / "queue.json",
            "feedback": n / "feedback.md",
            "events": n / "events.jsonl", "prompts": n / "prompts", "videos": d / "videos",
            "inspiration": d / "inspiration", "stats": n / "stats.json"}


def read_json(p: Path, default):
    try:
        v = json.loads(p.read_text())
        return v if isinstance(v, type(default)) else default
    except (OSError, ValueError):
        return default


def write_json(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")   # own tmp: parallel writers never collide
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    os.replace(tmp, p)


def event(aid: str, kind: str, text: str, **extra) -> dict:
    """One line on the card's timeline (and the fullscreen log)."""
    e = {"ts": state.now().isoformat(timespec="seconds"), "kind": kind, "text": text, **extra}
    p = paths(aid)["events"]
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return e


def events(aid: str, n: int = 60) -> list[dict]:
    p = paths(aid)["events"]
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 200_000))
            lines = f.read().decode(errors="replace").splitlines()[-n:]
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            pass
    return out


def board_post(aid: str, who: str, text: str) -> None:
    p = paths(aid)["board"]
    with open(p, "a") as f:
        f.write(f"- [{dt.date.today().isoformat()} {who}] {text.strip()}\n")


def add_request(aid: str, text: str, source: str = "owner") -> None:
    """An owner request from the home chat. Open requests beat the channel style."""
    p = paths(aid)["requests"]
    with open(p, "a") as f:
        f.write(f"- [ ] {dt.datetime.now().strftime('%Y-%m-%d %H:%M')} ({source}): {text.strip()}\n")
    event(aid, "request", f"New request: {text.strip()[:140]}")


def remember_feedback(aid: str, vid: str, decision: str, note: str = "") -> None:
    """Keep the owner's verdict on a video as a lasting lesson, so the marketer writes the next script closer to
    what the owner wants. Append-only; the marketer reads the last ~40 lines."""
    verb = {"approve": "liked", "changes": "wanted changes", "reject": "rejected"}.get(decision, decision)
    line = f"- [{dt.date.today().isoformat()}] {vid} {verb}" + (f": {note.strip()}" if note.strip() else "")
    p = paths(aid)["feedback"]
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(line + "\n")


def remember_script(aid: str, vid: str, what: str, note: str = "") -> None:
    """The owner's verdict or edit on a SCRIPT, kept in feedback.md (the marketer reads it before writing the next one)."""
    line = f"- [{dt.date.today().isoformat()}] script {vid} {what}" + (f": {note.strip()}" if note.strip() else "")
    p = paths(aid)["feedback"]
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(line + "\n")


def queue(aid: str) -> list[dict]:
    return read_json(paths(aid)["queue"], [])


def save_queue(aid: str, q: list[dict]) -> None:
    write_json(paths(aid)["queue"], q)


@contextmanager
def queue_lock(aid: str):
    """One writer at a time on queue.json, across the server, the tick thread and pipeline processes."""
    p = paths(aid)["queue"]
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p.with_name("queue.lock"), "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def edit_video(aid: str, vid: str, fn) -> dict | None:
    """Read, change (fn(video) in place) and save one queue entry under the queue lock."""
    with queue_lock(aid):
        q = queue(aid)
        for v in q:
            if v["id"] == vid:
                fn(v)
                save_queue(aid, q)
                return v
    return None


def update_video(aid: str, vid: str, **changes) -> dict | None:
    return edit_video(aid, vid, lambda v: v.update(changes))


def _link(dest: Path, names: list[str]) -> list[str]:
    """Make dest/.claude/skills hold links to exactly `names` (those the kit has); drop other kit links."""
    kit = state.KIT / ".claude" / "skills"
    sk = dest / ".claude" / "skills"
    sk.mkdir(parents=True, exist_ok=True)
    for link in sk.iterdir():
        if link.is_symlink() and link.name in SKILLS and link.name not in names:
            link.unlink()
    linked = []
    for s in names:
        src, link = kit / s, sk / s
        if src.exists() and not (link.is_symlink() or link.exists()):
            link.symlink_to(src.resolve())
            linked.append(s)
    return linked


def role_dir(aid: str, role: str) -> Path:
    """Folder a role's session runs in: its own skills, plus links back to the channel's files so the
    briefs' relative paths (neesmo/, videos/, inspiration/) still work."""
    d = state.channel_dir(aid)
    r = d / ".roles" / role
    r.mkdir(parents=True, exist_ok=True)
    for name in ("neesmo", "videos", "inspiration"):
        link = r / name
        if not (link.is_symlink() or link.exists()):
            link.symlink_to(Path("..") / ".." / name)
    _link(r, list(dict.fromkeys(x for g in ROLE_GROUPS[role] for x in SKILL_GROUPS[g])))
    if role in ("producer", "editor"):
        _link_engine(r, read_json(d / "neesmo" / "style.json", {}).get("engine"))
    return r


def _link_engine(r: Path, engine: str | None) -> None:
    """The style's engine skill (style.json `engine`) belongs to whoever builds the picture. Style skills ship
    in vega/studio/skills; the kit's installed copy wins when there is one."""
    if not engine or "/" in engine:
        return
    try:
        stylepack.ensure(engine)   # buyers' styles are downloaded when picked
    except ValueError as e:
        event(r.parent.parent.name, "error", str(e))
    sk = r / ".claude" / "skills"
    for old in sk.iterdir() if sk.exists() else []:   # a style change drops the previous style's engine
        if old.is_symlink() and old.name != engine and old.name not in SKILLS and \
                stylepack.known(old.name):
            old.unlink()
    src = next((p for p in (state.KIT / ".claude" / "skills" / engine, state.STUDIO / "skills" / engine)
                if p.is_dir()), None)
    link = sk / engine
    if src and link.is_symlink() and link.resolve() != src.resolve():   # the skill moved (kit copy -> unpacked style)
        link.unlink()
    if src and not (link.is_symlink() or link.exists()):
        sk.mkdir(parents=True, exist_ok=True)
        link.symlink_to(src.resolve())
    if engine == "neesmo-blender-kit":   # the kit's Blender subagents + skills (text only), once per role folder
        if not (r / ".claude" / "agents" / "blender-critic.md").exists():
            try:
                from . import blenderkit
                blenderkit.kit("install-skills", "--project", r)
            except (Exception, SystemExit):
                pass


def _link_skills(d: Path) -> list[str]:
    linked = _link(d, SKILL_GROUPS["general"])
    gi = d / ".gitignore"
    if gi.exists() and ".roles/" not in gi.read_text():
        with open(gi, "a") as f:
            f.write(".roles/\n")
    if (d / "neesmo").exists() and d.parent == state.AGENT_HOME:
        for role in ROLE_GROUPS:
            role_dir(d.name, role)
    if gi.exists() and "neesmo/connect/" not in gi.read_text():   # logins must never reach the GitHub backup
        with gi.open("a") as f:
            f.write("neesmo/connect/\n")
    return linked


def _claude_settings(d: Path) -> None:
    p = d / ".claude" / "settings.json"
    s = read_json(p, {})
    s.setdefault("enabledPlugins", {}).update(PLUGINS)   # roles add their own with --settings
    write_json(p, s)


def _write_claude_md(p: dict) -> None:
    """Brief every session in the channel folder reads: the Director (main agent) and the rules for the roles."""
    title = (p["brief"].read_text().splitlines() or ["# Channel"])[0] if p["brief"].exists() else "# Channel"
    name = title.lstrip("# ").strip() or "Channel"
    (p["dir"] / "CLAUDE.md").write_text(
        f"# {name} - a Neesmo channel agent\n\n"
        "This folder is one channel run by Neesmo.\n\n"
        "## The Director (main agent)\n"
        "A session opened in this folder (no role brief given) is the Director: it runs the channel, talks to the owner\n"
        "and decides what's next. Its team is four subagents that Neesmo runs as short, separate sessions, each\n"
        "with its brief in `neesmo/prompts/`:\n"
        "- **Marketer**: ideas, hooks, script, title.\n"
        "- **Producer**: makes the video (voice, picture, sound, render).\n"
        "- **Supervisor**: directs before production (takes the marketer's script as written and turns it into\n"
        "  `shotlist.json`, a shot-by-shot plan with camera, light, VFX and sound, from `neesmo/prompts/director.md`),\n"
        "  then checks every finished video before the owner sees it and sends it back with fixes when needed. The\n"
        "  script itself is never scored or sent back; the marketer learns from the owner's `neesmo/feedback.md`.\n"
        "- **Analyst**: reads the views and writes what works into `neesmo/lessons.md`.\n"
        "The Director steers them through `neesmo/board.md` (one line, `@role NNN: ...` or `@marketer next: ...`)\n"
        "and turns owner wishes into open items in `neesmo/requests.md`. It does not make videos itself.\n\n"
        "## Voice\n"
        "If `neesmo/style.json` has `\"voice\": \"clone\"`, the owner's own voice is used: the Producer uses the `voicestudio`\n"
        "skill to make (once) a Voice Studio profile from `voice_ref` and speaks every video with it. If Voice Studio is\n"
        "not reachable, fall back to the stock voice and write a line on `neesmo/board.md`.\n"
        "If it has `\"voice\": \"voicestudio\"`, speak with the Voice Studio voice `voice_id` (`voicestudio` skill,\n"
        "`POST http://127.0.0.1:3900/v1/audio/speech`). If it has `\"voice\": \"none\"`, make the video without a voice.\n"
        "If it has `\"voice\": \"elevenlabs\"`, the owner's ElevenLabs account is used: POST\n"
        "`https://api.elevenlabs.io/v1/text-to-speech/<voice_id>/with-timestamps` with header `xi-api-key: $ELEVENLABS_API_KEY`\n"
        "and model `eleven_multilingual_v2` (the timestamps give exact caption timing). If the key is missing or the call\n"
        "fails, fall back to the stock voice and write a line on `neesmo/board.md`. If `voice_id` is empty, use the first\n"
        "voice from `GET https://api.elevenlabs.io/v1/voices`. Never ask the owner to pick a voice: Neesmo sends them\n"
        "samples with the first video by itself (`\"voice_pick\": \"samples\"`) and updates `voice_id` when they pick.\n\n"
        "## Automations are scripts\n"
        "When the owner wants something to happen by itself (on a schedule, after each video, after each post), the\n"
        "Director writes it once as a Python script, so it runs with no AI and no tokens. Use the `neesmo-automator` skill:\n"
        "`python3 -m studio.automations add <channel> <name> <hourly|daily|weekly|after_video|after_post|manual> \"<what>\"`,\n"
        "fill in `neesmo/automations/<name>.py`, then `python3 -m studio.automations check <channel> <name>` until it says ok.\n"
        "Only work that needs judgment or writing (ideas, scripts, shot lists, reviews) stays with an AI role.\n\n"
        "## Stages\n"
        "Nothing is made until kickoff is complete (story prompt, style, and for cinematic studios a render method). Each video follows\n"
        "`videos/<id>/stage.json`: cinematic and Blender = script, blockout (C++ blockout engine), draft, final; other studios = script, draft, final.\n"
        "Only do the current stage while its `state` is `working`; the owner approves every stage in the app. The draft is the same video at\n"
        "lower quality (one playable mp4), the final is the same video at HD. Draft files stay until the final has rendered and plays; Neesmo deletes them then.\n\n"
        "## Rules for every session\n"
        "- Open requests in `neesmo/requests.md` come first, then `neesmo/lessons.md`, then `neesmo/style.json`.\n"
        "- Talk to the other roles only through `neesmo/board.md` (one line, `@role NNN: ...`).\n"
        "- Use the skills named in your brief for real (Skill tool); the supervisor checks.\n"
        "- Never upload, publish or delete anything yourself; Neesmo's scripts post after approval.\n"
        "- Keep runs lean: read only the files you need; no polling loops.\n"
        "- Anything the owner will read (requests, questions, approvals, notes) is one or two plain sentences in the owner's language: "
        "no code, commands, file paths, JSON, flags or tech jargon. Add a picture or video when it helps; keep technical detail in the hidden `details` field.\n")


def refresh(aid: str) -> None:
    """Re-copy the role briefs and re-link skills (after an update or a new kit install)."""
    p = paths(aid)
    p["prompts"].mkdir(parents=True, exist_ok=True)
    _write_claude_md(p)
    for r in ROLES + ["director"]:   # director.md = the supervisor's pre-production brief
        shutil.copy(state.STUDIO / "roles" / f"{r}.md", p["prompts"] / f"{r}.md")
    _link_skills(p["dir"])
    _claude_settings(p["dir"])


def create(name: str, brief: str, edition: str | None = None, style: str | None = None, aid: str | None = None,
           color: str | None = None, look: dict | None = None, voice: dict | None = None,
           platforms: list[str] | None = None, job: str | None = None, warmup_start: str | None = None) -> dict:
    """Make the folder, the brief, the style, and the home-screen card. Returns the agent entry.
    From the "New channel agent" wizard the agent gets its own platforms, look, voice and warm-up (stored in its
    settings); without them (older callers) it takes the global ones."""
    import agents  # vega/agents.py (the server's card list)
    if platforms:
        edition = edition_of(platforms)
    edition = edition or state.load()["edition"]
    aid = aid or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:24] or "channel"
    p = paths(aid)
    for k in ("n", "videos", "inspiration"):
        p[k].mkdir(parents=True, exist_ok=True)
    s = state.load()
    style = style or (look if look is not None else s.get("look") or {}).get("style") or "bold"
    fresh = not p["queue"].exists()
    if not p["brief"].exists():
        from . import styles
        yt = "youtube" in platforms if platforms else edition in ("youtube", "director")
        p["brief"].write_text(f"# {name}\n\nPlatform: {PLATFORM_NAME.get(edition, 'YouTube')}\n\n"
                              f"## What the owner asked\n{brief.strip()}\n\n"
                              "## Audience\n(the marketer fills this in after the first research run)\n\n"
                              f"## Strategy\n{styles.strategy_text(yt)}\n")
    if not p["style"].exists():
        vs = (voice if voice is not None else s.get("voice")) or {}
        vextra = {}
        if vs.get("mode") == "clone" and vs.get("ref") and Path(vs["ref"]).is_file():
            vd = p["n"] / "voice"
            vd.mkdir(parents=True, exist_ok=True)
            shutil.copy2(vs["ref"], vd / Path(vs["ref"]).name)
            vextra = {"voice_ref": f"neesmo/voice/{Path(vs['ref']).name}"}
        if vs.get("mode") == "elevenlabs":
            if vs.get("voice_id"):
                vextra = {"voice": "elevenlabs", "voice_id": vs["voice_id"], "voice_name": vs.get("name") or "", "voice_pick": "done"}
            else:   # no pick in setup: start on a default, samples go to the owner with the first video
                from . import voicepick
                dv = voicepick.default_voice() or {}
                vextra = {"voice": "elevenlabs", "voice_id": dv.get("id"), "voice_name": dv.get("name") or "", "voice_pick": "samples"}
        write_json(p["style"], {
            "format": "short", "size": "1080x1920", "max_seconds": 62, "engine": ENGINE_FOR_STYLE.get(style, "neesmo-3d"),
            "art_style": style, "voice": "clone" if vextra.get("voice_ref") else VOICES.get(edition, "en-US-AndrewNeural"), **vextra, "music_level": 0.3,
            "captions": "top, key word highlighted", "accent": color or "#ff6b35", "template": None})
    for k, text in (("lessons", "# Lessons\n\nNot enough data yet. Follow neesmo-viral-rules.\n"),
                    ("board", "# Board: notes between the roles (newest at the bottom)\n"),
                    ("requests", "# Owner requests (open ones beat the style; tick them when done)\n")):
        if not p[k].exists():
            p[k].write_text(text)
    if not p["queue"].exists():
        save_queue(aid, [])
    state.save_channel(aid)  # write defaults
    if fresh:   # new agents start in kickoff after the warm-up (agents without this key count as done)
        state.save_channel(aid, kickoff_done=False)
    if platforms:   # set up by the wizard: this agent's own platforms, look, voice and warm-up
        for kind in ("avatar", "banner"):
            src = (look or {}).get(kind)
            if src and Path(src).is_file() and Path(src).suffix.lower() in (".png", ".jpg", ".webp"):
                shutil.copy2(src, p["n"] / (kind + Path(src).suffix.lower()))
        state.save_channel(aid, platforms=platforms, job=job, look={k: v for k, v in (look or {}).items() if k in ("style", "label")},
                           voice={"mode": (voice or {}).get("mode", "stock")}, warmup_start=warmup_start, warmup_done=None)
    elif "platforms" not in state._read(state.channel_settings_path(aid), {}):
        # made outside the wizard (e.g. the agent tool): still its own logins and its own warm-up, never another agent's
        gdone = bool(s.get("warmup_done"))
        state.save_channel(aid, platforms=state.platforms(edition), warmup_start=None if gdone else dt.date.today().isoformat(),
                           warmup_done=True if gdone else None)
    refresh(aid)
    _git_init(p["dir"], aid)
    items = [a for a in agents._raw() if a.get("id") != aid]
    items.append({"id": aid, "name": name, "folder": str(p["dir"]), "short": name.split()[0][:10],
                  "role": f"Runs the {name} {WHERE.get(edition, 'YouTube channel')}",
                  "kind": "channel", **({"color": color} if color else {})})
    agents.save(items)
    event(aid, "created", f"{name} is ready. The Director and its team (marketer, producer, supervisor, analyst) are set up.")
    return next(a for a in agents.load() if a["id"] == aid)


def _git_init(d: Path, aid: str) -> None:
    """Local history always; a private GitHub backup when the owner connected GitHub."""
    if not (d / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=d)
        (d / ".gitignore").write_text("*.mp4\n*.mov\n*.wav\n*.mp3\nnode_modules/\n.cache/\n.roles/\nneesmo/connect/\n")
    if shutil.which("gh") and subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0:
        has_remote = subprocess.run(["git", "remote"], cwd=d, capture_output=True, text=True).stdout.strip()
        if not has_remote:
            subprocess.run(["gh", "repo", "create", f"neesmo-{aid}", "--private", "--source", str(d), "--remote", "origin"],
                           cwd=d, capture_output=True)


def backup(aid: str, msg: str) -> None:
    d = state.channel_dir(aid)
    subprocess.run(["git", "add", "-A"], cwd=d, capture_output=True)
    try:
        if subprocess.run(["git", "commit", "-q", "-m", msg], cwd=d, capture_output=True, timeout=60).returncode == 0:
            subprocess.run(["git", "push", "-q", "-u", "origin", "HEAD"], cwd=d, capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:   # a backup never fails the video
        event(aid, "error", f"Backup failed: {str(e)[:160]}")


def is_channel(a: dict) -> bool:
    return a.get("kind") == "channel"


def _render_pending(aid: str) -> bool:
    from . import render
    return state.kickoff_done(aid) and render.pending(aid)


IN_FLIGHT = ("making", "stills_review", "stage_review", "ready_for_review", "needs_owner")


def summary(aid: str) -> dict:
    """What the dashboard card shows."""
    q = queue(aid)
    c = state.channel(aid)
    counts: dict[str, int] = {}
    for v in q:
        counts[v.get("status", "?")] = counts.get(v.get("status", "?"), 0) + 1
    running = read_json(paths(aid)["n"] / "running.json", {})
    last = next((v for v in reversed(q) if v.get("poster")), None)
    return {"id": aid, "settings": c, "counts": counts, "running": running, "videos": q[-12:],
            "last_poster": last and last.get("poster"), "in_trial": state.in_trial(aid),
            "needs_approval": state.needs_approval(aid), "warmup_left": state.warmup_left(aid),
            "kickoff": (not state.kickoff_done(aid) or _render_pending(aid) or bool(c.get("restyle"))) and not state.warmup_left(aid),
            "render_pending": _render_pending(aid),
            "first_video": state.kickoff_done(aid) and state.first_video_pending(aid) and not _render_pending(aid)
            and not any(v.get("status") in IN_FLIGHT for v in q),
            "first_video_next": bool(q),
            "events": events(aid, 30), "roles": [{"id": r, "label": ROLE_LABEL[r]} for r in ROLES]}
