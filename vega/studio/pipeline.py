"""Make one video for a channel agent. This script is the orchestrator, so orchestration costs no tokens.

  python3 -m studio.pipeline make <aid> [--draft] [--script film.md]   # next video (--draft: 540x960, 15 fps test;
                                                       #  --script: the owner's own film script, no marketer)
  python3 -m studio.pipeline fix <aid> <vid> "<note>"   # the owner asked for changes
  python3 -m studio.pipeline stage <aid> <vid> <script|blockout|draft|final> ["note"]   # one unlocked stage (stage.json)
  python3 -m studio.pipeline analyse <aid>              # analyst session (after stats.py)

Every role is its own fresh, short `claude -p` session in its own folder (.roles/<role>, with only its skills) (new session per video, so
context and cost stay small). Scripts check what scripts can check (gate.py, audit.py); the supervisor
session judges the rest and can send the work back up to `max_fix_rounds` times.

Before the producer starts, the supervisor runs a director pass (brief `director.md`, skill `neesmo-director`):
it reviews the script (and can send it back to the marketer once) and writes `shotlist.json`, the shot-by-shot
plan the producer builds. `studio.shotlist` checks it; `studio.director_learn` logs every video and rewrites the
director's playbook from the real numbers, so the director improves with every video.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from . import audit, channel, director_learn, eleven, filmscript, gate, shotlist, skillpick, stage, state

TIMEOUT = {"marketer": 25 * 60, "producer": 110 * 60, "supervisor": 12 * 60, "director": 20 * 60, "analyst": 15 * 60}
LABEL = {**channel.ROLE_LABEL, "director": "Directing"}
DRAFT_SIZE = "540x960"   # vertical default; _draft_size follows the channel's frame (9:16 or 16:9)


def _draft_size(aid: str) -> str:
    from . import render
    return render.draft_size(channel.read_json(channel.paths(aid)["style"], {}))
TOOLS = "Bash Read Write Edit Glob Grep Skill Agent WebSearch WebFetch TodoWrite"
CHANGE_WORDS = re.compile(r"\b(title|hook|script|topic|words?|say|line|caption text|description|facts?|story)\b", re.I)


LADDER = ("haiku", "sonnet", "opus")     # cheapest first; a failed run climbs one step


def _model(start: str = "haiku") -> str:
    """The model for a run: env NEESMO_ROLE_MODEL overrides everything, else `start`."""
    return os.environ.get("NEESMO_ROLE_MODEL", start)


def run_role(aid: str, role: str, vdir: Path | None, extra: str = "", brief: str | None = None,
             start: str = "haiku") -> dict:
    """Run `role` on `start` (haiku by default); if it fails, retry once on sonnet, then once on opus.
    Returns {ok, session, cost, text, model}. NEESMO_ROLE_MODEL pins one model (no ladder)."""
    steps = [_model(start)] if "NEESMO_ROLE_MODEL" in os.environ else list(LADDER[LADDER.index(start):])
    total = 0.0
    for model in steps:
        res = _run_once(aid, role, vdir, extra, brief, model)
        total += res["cost"]
        if res["ok"]:
            break
    res["cost"] = total
    return res


def _run_once(aid: str, role: str, vdir: Path | None, extra: str, brief: str | None, model: str) -> dict:
    """One fresh Claude session playing `role` (folder, skills, plugins) with brief `brief` (default: the role's own)."""
    d = state.channel_dir(aid)
    sid = str(uuid.uuid4())
    brief = brief or role
    where = f"The video folder is `{vdir.relative_to(d)}`." if vdir else ""
    if vdir:
        from . import styles
        fmt = next((v.get("format") for v in channel.queue(aid) if v["id"] == vdir.name), None) or "short"
        where += " " + styles.format_line(aid, fmt)
    if vdir and channel.read_json(vdir / "draft.json", {}).get("draft"):
        where += (f" DRAFT run: a cheap test render at {_draft_size(aid)}, 15 fps, fast preset; keep it short and lean."
                  " NO VOICE in drafts: no voiceover, no edge-tts; captions carry the script, timed at reading speed;"
                  " music and SFX only.")
    try:   # the reads every role starts with, gathered by script (stage, requests, board, feedback, files)
        from . import ctx
        ctx.build(aid, brief, vdir)
        where += f" First read `neesmo/ctx/{brief}.md`: it already holds the stage, open requests, board notes and file list."
    except Exception:
        pass
    prompt = (f"You are the {role} of this channel. Read `neesmo/prompts/{brief}.md` and follow it exactly. {where}\n"
              f"{extra}".strip())
    channel.write_json(channel.paths(aid)["n"] / "running.json",
                       {"role": role, "video": vdir.name if vdir else None, "session": sid,
                        "started": state.now().isoformat(timespec="seconds")})
    channel.event(aid, "role", f"{LABEL[brief]} started" + (f" on video {vdir.name}" if vdir else ""),
                  role=role, video=vdir.name if vdir else None, session=sid)
    claude = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude")
    # own folder = only this role's skills; --settings = only this role's plugins
    cwd = channel.role_dir(aid, role)
    cmd = [claude, "-p", prompt, "--session-id", sid, "--output-format", "json", "--model", model,
           "--allowedTools", TOOLS, "--permission-mode", "acceptEdits",
           "--settings", json.dumps({"enabledPlugins": channel.ROLE_PLUGINS[role]})]
    res = {"ok": False, "session": sid, "cost": 0.0, "text": "", "model": model}
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT[brief],
                           env={**os.environ, "NEESMO_ROLE": role, "NEESMO_CHANNEL": aid,
                                "PYTHONPATH": os.pathsep.join(filter(None, [str(Path(__file__).resolve().parent.parent), os.environ.get("PYTHONPATH")]))})
        out = json.loads(r.stdout or "{}")
        res.update(ok=r.returncode == 0 and not out.get("is_error"), cost=float(out.get("total_cost_usd") or 0),
                   text=str(out.get("result") or r.stderr[-400:]).strip())
    except subprocess.TimeoutExpired:
        res["text"] = f"timed out after {TIMEOUT[brief] // 60} min"
    except (OSError, ValueError) as e:
        res["text"] = str(e)
    with open(channel.paths(aid)["n"] / "costs.jsonl", "a") as f:
        f.write(json.dumps({"ts": state.now().isoformat(timespec="seconds"), "role": brief,
                            "video": vdir.name if vdir else None, "session": sid, "cost": res["cost"],
                            "ok": res["ok"], "model": model}) + "\n")
    last = res["text"].splitlines()[-1][:200] if res["text"] else ""
    channel.event(aid, "role_done" if res["ok"] else "role_failed",
                  f"{LABEL[brief]} ({model}): {last or ('done' if res['ok'] else 'failed')}",
                  role=role, video=vdir.name if vdir else None, session=sid)
    (channel.paths(aid)["n"] / "running.json").unlink(missing_ok=True)
    return res


def _new_video(aid: str) -> tuple[str, Path]:
    state.save_channel(aid, owner_go=False)   # the owner's "Make video" makes exactly one video
    p = channel.paths(aid)
    nums = [int(m.group(1)) for x in p["videos"].glob("*") if (m := re.match(r"(\d{3})", x.name))]
    vid = f"{(max(nums) + 1) if nums else 1:03d}"
    vdir = p["videos"] / vid
    vdir.mkdir(parents=True)
    q = channel.queue(aid)
    from . import styles
    q.append({"id": vid, "status": "making", "created": state.now().isoformat(timespec="seconds"),
              "dir": str(vdir), "sessions": {}, "rounds": 0, "format": styles.next_format(aid, q)})
    channel.save_queue(aid, q)
    from . import video_chat
    video_chat.open_chat(aid, vid)      # every video gets its own chat, "video#<number>"
    c = state.channel(aid)
    if not c.get("trial_start"):
        state.save_channel(aid, trial_start=state.now().date().isoformat())
    return vid, vdir


def _script_ok(vdir: Path) -> str | None:
    try:
        s = json.loads((vdir / "script.json").read_text())
    except (OSError, ValueError):
        return "script.json is missing or not valid JSON"
    miss = [k for k in ("hook", "script", "title", "description") if not s.get(k)]
    return f"script.json lacks {', '.join(miss)}" if miss else None


def _add_session(aid: str, vid: str, role: str, sid: str) -> dict:
    return channel.edit_video(aid, vid, lambda v: v.setdefault("sessions", {}).setdefault(role, []).append(sid))


def _role(aid: str, vid: str, vdir: Path, role: str, extra: str = "", brief: str | None = None,
          start: str = "haiku") -> bool:
    r = run_role(aid, role, vdir, extra, brief, start)
    if role == "producer":
        from . import gpupod
        gpupod.release(aid)   # RunPod: the render job is over, delete its pod so billing stops
    _add_session(aid, vid, brief or role, r["session"])
    return r["ok"]


def min_score(aid: str) -> int:
    """The score a script and a finished video must reach (channel setting `min_score`, default 8 of 10)."""
    try:
        return int(state.channel(aid).get("min_score", 8))
    except (TypeError, ValueError):
        return 8


def _num(x) -> float:
    """A score as a number: 8, 8.5, "8", "8/10" all work; anything else is 0."""
    try:
        return float(str(x).split("/")[0].strip()) if x is not None else 0.0
    except ValueError:
        return 0.0


def _direct(aid: str, vid: str, vdir: Path) -> bool | None:
    """Director pass: turn the marketer's script into a checked shot list for the producer.
    The script is no longer scored or sent back - it is produced as the marketer wrote it, and the marketer
    learns from the owner's feedback (`neesmo/feedback.md`) for the next video instead. Returns None only when
    the script is incomplete (nothing to render), else True when a valid shotlist.json exists.
    A broken shot list never stops the video."""
    owner = (vdir / "owner_script.txt").exists()
    for f in ("script_review.json", "shotlist.json"):
        (vdir / f).unlink(missing_ok=True)
    _role(aid, vid, vdir, "supervisor", OWNER_BRIEF if owner else "", brief="director")
    if (vdir / "refs_wanted.json").exists():   # safety net: fetch any reference the director listed but did not search
        try:
            from . import refplan
            refplan.run(vdir)
        except Exception as e:
            channel.event(aid, "refs", f"Reference search failed: {e}", video=vid)
    if _script_ok(vdir):   # the script must at least be complete before anything is rendered
        channel.event(aid, "direct", f"The script of {vid} is incomplete: {_script_ok(vdir)}", video=vid)
        return None
    style = channel.read_json(channel.paths(aid)["style"], {})
    if owner:   # the owner's film decides the length
        style = {**style, "max_seconds": max(float(style.get("max_seconds") or 0),
                                             filmscript.parse((vdir / "film_script.md").read_text()).get("duration", 0) + 1)}

    def problems() -> list[str]:
        return shotlist.check(vdir, style) + [f"film script: {e}" for e in filmscript.check(vdir, owner)]
    errs = problems()
    if errs and (vdir / "shotlist.json").exists():
        _role(aid, vid, vdir, "supervisor", "Your film script / shot list did not pass the check. Fix exactly these, "
              "keep the rest:\n- " + "\n- ".join(errs[:15]), brief="director")
        errs = problems()
    if errs:
        channel.event(aid, "direct", f"The shot list for {vid} is incomplete ({len(errs)} problems); the producer uses it as a guide.",
                      video=vid)
        return (vdir / "shotlist.json").exists()
    (vdir / "shotlist.md").write_text(shotlist.render_md(vdir))
    n = len(shotlist.load(vdir).get("shots", []))
    channel.event(aid, "direct", f"Shot list for {vid} ready: {n} shots", video=vid)
    return True


OWNER_BRIEF = ("OWNER FILM SCRIPT: the owner wrote `film_script.md` (see `owner_script.txt`). It is the script: never "
               "rewrite its words, never send it back. Score it in script_review.json for the record only. Your job: "
               "turn it 1:1 into shotlist.json - one or more shotlist shots per film-script SHOT, cut exactly where it "
               "cuts, every timed moment kept, any gap in its times filled as the hold its editing rhythm names. Add "
               "what the owner left out (lens, light carried over, palette, materials, assets, the real film frame) in "
               "the shot list, never in the film script. `python3 -m studio.filmscript check videos/<NNN>` must say ok.")


def _adherence(vdir: Path) -> list[str]:
    """With a film script, the supervisor must score every one of its shots in adherence.json."""
    fs = channel.read_json(vdir / "film_script.json", {})
    if not fs.get("shots"):
        return []
    ad = channel.read_json(vdir / "adherence.json", {})
    rows = {str(x.get("id")): x for x in ad.get("shots") or [] if isinstance(x, dict)}
    miss = [s["id"] for s in fs["shots"] if s["id"] not in rows]
    if miss:
        return [f"adherence.json does not score film-script shots {', '.join(miss)}"]
    low = [f"SHOT {i} {_num(x.get('score')):g}/10 ({'; '.join(map(str, x.get('missing') or []))[:120]})"
           for i, x in rows.items() if _num(x.get("score")) < 7]
    return [f"render does not follow the film script: {', '.join(low)}"] if low else []


def _check(aid: str, vid: str, vdir: Path) -> dict:
    """gate + audit (scripts), then the supervisor session. Returns the verdict."""
    style = channel.read_json(channel.paths(aid)["style"], {})
    if channel.read_json(vdir / "draft.json", {}).get("draft"):
        style = {**style, "size": _draft_size(aid)}
    g = gate.check(vdir, style)
    (vdir / "gate.json").write_text(json.dumps(g, indent=1))
    v = next(x for x in channel.queue(aid) if x["id"] == vid)
    a = audit.audit(state.channel_dir(aid), v.get("sessions", {}), style.get("engine", ""),
                    channel.read_json(vdir / "skills_plan.json", {}).get("use") or [])
    (vdir / "audit.json").write_text(json.dumps(a, indent=1))
    channel.event(aid, "gate", "Checks passed" if g["ok"] and a["ok"] else
                  "Checks found: " + "; ".join(g["problems"] + [f"{r} skipped {', '.join(x['missing'])}"
                                                               for r, x in a["roles"].items() if x["missing"]]),
                  video=vid)
    (vdir / "verdict.json").unlink(missing_ok=True)
    _role(aid, vid, vdir, "supervisor")
    from . import board
    board.verdict(aid, vdir)   # one board line per issue, posted by script
    verdict = channel.read_json(vdir / "verdict.json", {})
    if not verdict:
        verdict = {"ok": g["ok"] and a["ok"], "score": None, "issues": [], "summary": "The check did not finish."}
    # below min_score is never ok, whatever the session said
    if _num(verdict.get("score")) < min_score(aid):
        verdict["ok"] = False
    # a failed script gate is never ok, whatever the session said
    if not g["ok"]:
        verdict["ok"] = False
        verdict.setdefault("issues", []).append({"role": "producer", "fix": "; ".join(g["problems"])})
    ad = _adherence(vdir)
    if ad:   # a shot that does not match its film-script block is never ok
        verdict["ok"] = False
        verdict.setdefault("issues", []).append({"role": "producer", "fix": "; ".join(ad)})
    for role, x in a["roles"].items():
        if x["missing"]:
            verdict["ok"] = False
            verdict.setdefault("issues", []).append({"role": role, "fix": "Use these skills for real: " + ", ".join(x["missing"])})
    return verdict


def _fix_rounds(aid: str, vid: str, vdir: Path, verdict: dict) -> dict:
    max_rounds = int(state.channel(aid).get("max_fix_rounds", 2))
    rounds = next(x for x in channel.queue(aid) if x["id"] == vid).get("rounds", 0)
    while not verdict.get("ok") and rounds < max_rounds:
        rounds += 1
        channel.update_video(aid, vid, rounds=rounds)
        fix_model = "sonnet" if rounds == 1 else "opus"     # fix round 1 on sonnet, round 2+ on opus
        issues = verdict.get("issues") or []
        by_role: dict[str, list[str]] = {}
        for i in issues:
            by_role.setdefault(i.get("role", "producer"), []).append(i.get("fix", ""))
        channel.event(aid, "fix", f"The supervisor sent video {vid} back (round {rounds}): "
                      + " | ".join(f"{r}: {'; '.join(f)}" for r, f in by_role.items())[:300], video=vid)
        if "marketer" in by_role:
            _role(aid, vid, vdir, "marketer", "FIX ROUND. Change only this, keep the rest:\n- " + "\n- ".join(by_role["marketer"]),
                  start=fix_model)
        if "director" in by_role or ("marketer" in by_role and (vdir / "shotlist.json").exists()):
            _role(aid, vid, vdir, "supervisor", "FIX ROUND: update shotlist.json (the script may have changed), keep the "
                  "shots that still fit, use the neesmo-director skill, and run the check again:\n- "
                  + "\n- ".join(by_role.get("director", ["match the new script"])), brief="director", start=fix_model)
        if "producer" in by_role or "marketer" in by_role or "director" in by_role:
            _role(aid, vid, vdir, "producer", "FIX ROUND. Re-render with these fixes, keep the rest:\n- "
                  + "\n- ".join(by_role.get("producer", ["The script changed; update voice, scenes and captions."])),
                  start=fix_model)
        verdict = _check(aid, vid, vdir)
    return verdict


def _finish(aid: str, vid: str, vdir: Path, verdict: dict) -> dict:
    s = channel.read_json(vdir / "script.json", {})
    ok = bool(verdict.get("ok"))
    status = ("ready_for_review" if state.needs_approval(aid) else "approved") if ok else "needs_owner"
    v = channel.update_video(aid, vid, status=status, title=s.get("title"), hook=s.get("hook"),
                             description=s.get("description"), tags=s.get("tags"), pinned=s.get("pinned"),
                             experiment=s.get("experiment"), poster=str(vdir / "poster.jpg") if (vdir / "poster.jpg").exists() else None,
                             video=str(vdir / "video.mp4"), score=verdict.get("score"), summary=verdict.get("summary"),
                             finished=state.now().isoformat(timespec="seconds"))
    channel.event(aid, "video", (f"Video {vid} is ready: {s.get('title', '')}" if ok else
                                 f"Video {vid} still has problems after the fix rounds; it needs your eye."),
                  video=vid, status=status, important=True)
    try:
        director_learn.log(aid, vid)   # the director's memory: what this shot list did and how it scored
    except Exception as e:
        channel.event(aid, "error", f"Director log failed: {str(e)[:160]}", video=vid)
    try:
        from . import automations
        automations.on(aid, "after_video", vid)   # owner automations (plain scripts, no tokens)
    except Exception as e:
        channel.event(aid, "error", f"Automations after the video failed: {str(e)[:160]}", video=vid)
    channel.backup(aid, f"video {vid}: {s.get('title', '')}")
    return v


def _pick_skills(aid: str, vdir: Path) -> None:
    """Which skills fit this script (studio.skillpick): written before the producer starts, required by the audit."""
    try:
        p = skillpick.write(vdir, state.channel_dir(aid) / ".roles" / "producer" / ".claude" / "skills",
                            channel.read_json(channel.paths(aid)["style"], {}))
        channel.event(aid, "skills", f"Skills for this script: {', '.join(p['use'])}", video=vdir.name)
    except Exception as e:   # never stop a video over the plan; the producer can run it itself
        channel.event(aid, "skills", f"skill plan failed: {str(e)[:120]}", video=vdir.name)


def _owner_script(vdir: Path, src: Path) -> str | None:
    """The owner's film script becomes the video's script: no marketer, no rewrite. Returns a problem or None."""
    errs = filmscript.adopt(vdir, src)
    if errs:
        return "the owner's film script: " + "; ".join(errs[:5])
    text = (vdir / "film_script.md").read_text()
    fs = filmscript.parse(text)
    prem = re.search(r"premise:?\**\s*(.+)", text, re.I)
    lines = [f'{d["who"]}: "{d["line"]}"' for s in fs["shots"] for d in s["dialogue"]]
    channel.write_json(vdir / "script.json", {
        "topic": fs["title"], "angle": "owner film script", "hook": (lines or [fs["title"]])[0],
        "script": "\n".join(lines) or fs["title"], "title": fs["title"].title(),
        "description": prem.group(1).strip() if prem else fs["title"],
        "beats": [{"line": " / ".join(d["line"] for d in s["dialogue"]), "picture": f"SHOT {s['id']}: {s['title']}"}
                  for s in fs["shots"]],
        "experiment": "owner-written film script at full shooting-script detail", "skills_used": []})
    (vdir / "SOURCES.md").write_text("Fiction written by the owner: no factual claims.\n")
    return None


def make(aid: str, draft: bool = False, script: Path | None = None) -> dict:
    block = stage.start_block(aid)   # GATE: no story prompt / render method / kickoff = nothing is made
    if block:
        channel.event(aid, "waiting", block)
        return {"ok": False, "msg": block}
    vid, vdir = _new_video(aid)
    staged = not draft and not script   # dev draft runs and owner film scripts keep the old direct path
    if staged:
        stage.init(aid, vdir)
    if draft:
        channel.write_json(vdir / "draft.json", {"draft": True, "size": _draft_size(aid), "fps": 15})
        channel.update_video(aid, vid, draft=True)
    if script:
        problem = _owner_script(vdir, script)
        if problem:
            channel.update_video(aid, vid, status="failed", summary=problem)
            channel.event(aid, "failed", f"Video {vid} stopped: {problem}", video=vid, important=True)
            return channel.update_video(aid, vid)
        channel.event(aid, "script", f"Video {vid}: the owner's film script '{filmscript.parse((vdir / 'film_script.md').read_text())['title']}' is the script", video=vid)
    elif not _role(aid, vid, vdir, "marketer") or _script_ok(vdir):
        problem = _script_ok(vdir) or "the marketer session failed"
        _role(aid, vid, vdir, "marketer", f"The last try failed: {problem}. Write script.json and SOURCES.md now.")
        if _script_ok(vdir):
            channel.update_video(aid, vid, status="failed", summary=_script_ok(vdir))
            channel.event(aid, "failed", f"Video {vid} stopped: {_script_ok(vdir)}", video=vid, important=True)
            return channel.update_video(aid, vid)
    try:   # the director searches Pinterest per scene and prop the owner gave no image of (roles/director.md)
        directed = _direct(aid, vid, vdir)
    except Exception as e:   # a broken director pass never stops the video: the producer works from the script
        channel.event(aid, "error", f"Director pass failed: {str(e)[:160]}", video=vid)
        directed = None if _script_ok(vdir) else True   # render as long as the script is complete
    if directed is None and script:   # an owner's script is always produced
        directed = True
    if directed is None:   # the script is incomplete: nothing to render
        reason = _script_ok(vdir) or "the script is incomplete"
        summary = f"The script could not be completed ({reason}); nothing was rendered."
        channel.update_video(aid, vid, status="needs_owner", summary=summary,
                             title=channel.read_json(vdir / "script.json", {}).get("title"))
        channel.event(aid, "video", f"Video {vid}: {summary}", video=vid, status="needs_owner", important=True)
        return channel.update_video(aid, vid)
    if staged:   # step 1 done: the owner approves the script (and shotlist) before anything is built
        return _stage_review(aid, vid, vdir, "script")
    _pick_skills(aid, vdir)
    if _stills_first(aid):   # Golden Blender: the owner approves draft stills before the full render
        return _stills_phase(aid, vid, vdir)
    _role(aid, vid, vdir, "producer", ("Cinematic studio, draft approval is OFF: blockout -> draft -> upscale without "
                                       "waiting for the owner. " + _render_note(aid)) if _cinematic(aid) else "")
    verdict = _check(aid, vid, vdir)
    verdict = _fix_rounds(aid, vid, vdir, verdict)
    return _finish(aid, vid, vdir, verdict)


STILLS_PHASE = ("STILLS PHASE (Golden Blender): build the scene and render ONLY the draft stills of the key moments "
                "with `python3 -m studio.blenderkit stills {v}` (it writes {v}/blender/stills_sheet.jpg). "
                "Story -> scene arguments are already in {v}/blender/scene_args.json. If inspiration/ holds a target "
                "image for this video, run the critic step first (CRITIC.md, at most 3 rounds). Look at the sheet "
                "yourself. Do NOT render the full video: the owner approves the stills first.")
DRAFT_PHASE = ("DRAFT PHASE (cinematic studio, neesmo-higgsfield SKILL.md > Cinematic pipeline): 1) storytelling "
               "blockout (grey-box shots with the neesmo-3d C++ blockout engine: {v}/blockout/scene.cpp + timeline.json, rendered by python3 -m studio.cppblockout {v} --frame <the channel frame>; characters are the jointed rig() with walk/cough/crouch poses; every shot must read as its script line from its still alone; simple shapes, camera moves, timing, no textures) -> {v}/draft/blockout.mp4; 2) a cheap DRAFT "
               "of every shot from the blockout (Higgsfield draft mode is free; local or RunPod: low resolution, few steps) "
               "-> {v}/draft/draft.mp4; 3) a contact sheet of the key frames -> {v}/draft/draft_sheet.jpg. Look at it yourself. "
               "Do NOT upscale or make the final: the owner approves the draft first.")
UPSCALE_PHASE = ("UPSCALE PHASE (cinematic studio): the owner approved the draft in {v}/draft/. Keep its shots, timing and "
                 "look. Make the final shots at full quality (upscale/re-render on the same route, same seeds and refs), "
                 "add sound (models without native audio: voice, ACE-Step music and SFX after the video), then finish "
                 "{v}/video.mp4 with captions and {v}/poster.jpg.")
RENDER_PHASE = ("RENDER PHASE (Golden Blender): the owner approved the stills in {v}/blender/stills_sheet.jpg. "
                "Keep that look. Run `python3 -m studio.blenderkit render {v}`, look at {v}/blender/sheet.jpg, then "
                "finish {v}/video.mp4 from {v}/blender/picture.mp4 with the channel's voice, captions, music and "
                "SFX, and {v}/poster.jpg.")


HF_ENGINE = "neesmo-higgsfield"


def _cinematic(aid: str) -> bool:
    return channel.read_json(channel.paths(aid)["style"], {}).get("engine") == HF_ENGINE


def _stills_first(aid: str) -> bool:
    """Golden Blender always shows stills first; cinematic studios show a draft first unless the owner
    turned draft approval off (agent settings)."""
    from . import blenderkit
    eng = channel.read_json(channel.paths(aid)["style"], {}).get("engine")
    return eng == blenderkit.ENGINE or (eng == HF_ENGINE and state.channel(aid).get("draft_approval", True))


def _sheet(aid: str, vdir: Path) -> Path:
    return vdir / ("draft" if _cinematic(aid) else "blender") / ("draft_sheet.jpg" if _cinematic(aid) else "stills_sheet.jpg")


def _render_note(aid: str) -> str:
    from . import render
    r = channel.read_json(channel.paths(aid)["style"], {}).get("render") or {}
    note = "Render route: " + render.describe(r)
    if r.get("mode") == "runpod":
        note += (f"\nRUNPOD GPU: `python3 -m studio.gpupod up {aid}` starts a pod on that card and downloads the model to "
                 f"/workspace/models/{r.get('model')} (billed by the second from now). Run every GPU command with "
                 f"`python3 -m studio.gpupod run {aid} \"<cmd>\"`, copy with `put {aid} <local> <remote>` / `get {aid} <remote> <local>`. "
                 "Batch ALL shots in one pod session, copy results back, then `python3 -m studio.gpupod down "
                 f"{aid}` at once. A pod unused for 5 minutes is deleted, and it is deleted when your turn ends.")
    return note


def _stills_phase(aid: str, vid: str, vdir: Path, note: str = "") -> dict:
    """Producer builds the scene and renders the key stills; the video waits in `stills_review` for the owner."""
    from . import blenderkit
    try:
        blenderkit.scene_args(vdir)
    except Exception as e:
        channel.event(aid, "error", f"Scene arguments failed: {str(e)[:160]}", video=vid)
    rel = str(vdir.relative_to(state.channel_dir(aid)))
    sheet = _sheet(aid, vdir)
    sheet.unlink(missing_ok=True)
    extra = (DRAFT_PHASE.format(v=rel) + "\n" + _render_note(aid) if _cinematic(aid) else STILLS_PHASE.format(v=rel)) + (f"\nThe owner's notes on the last stills (they beat the style): {note}" if note else "")
    _role(aid, vid, vdir, "producer", extra)
    if not sheet.exists():
        _role(aid, vid, vdir, "producer", extra + f"\nThe last try left no {sheet.relative_to(state.channel_dir(aid))}: make it now.")
    s = channel.read_json(vdir / "script.json", {})
    if not sheet.exists():
        channel.update_video(aid, vid, status="needs_owner", title=s.get("title"),
                             summary="The draft did not render; the video needs your eye." if _cinematic(aid) else "The Blender stills did not render; the video needs your eye.")
        channel.event(aid, "video", f"Video {vid}: the stills did not render.", video=vid, status="needs_owner",
                      important=True)
        return channel.update_video(aid, vid)
    v = channel.update_video(aid, vid, status="stills_review", stills=str(sheet), review_sent=None,
                             title=s.get("title"), hook=s.get("hook"),
                             summary=("Draft of the video (free draft). Say yes to make the full-quality version, "
                                      "or ask for changes to get a new draft.") if _cinematic(aid) else
                                     ("Draft stills of the key moments. Say yes to render the full video, "
                                      "or ask for changes to get new stills."))
    channel.event(aid, "stills", f"Video {vid}: stills are ready for your OK: {s.get('title', '')}", video=vid,
                  status="stills_review", important=True)
    return v


def stills(aid: str, vid: str, answer: str, note: str = "") -> dict:
    """The owner's answer on the stills: `ok` renders the full video (then checks and the usual approval),
    `redo` makes new stills from their note."""
    vdir = channel.paths(aid)["videos"] / vid
    channel.update_video(aid, vid, status="making", review_sent=None)
    if answer != "ok":
        channel.event(aid, "stills", f"Video {vid}: new stills from your note", video=vid)
        return _stills_phase(aid, vid, vdir, note)
    channel.event(aid, "stills", f"Video {vid}: you approved the stills; rendering the full video", video=vid)
    rel = str(vdir.relative_to(state.channel_dir(aid)))
    phase = UPSCALE_PHASE.format(v=rel) + "\n" + _render_note(aid) if _cinematic(aid) else RENDER_PHASE.format(v=rel)
    _role(aid, vid, vdir, "producer", phase + (f"\nOwner's note: {note}" if note else ""))
    verdict = _check(aid, vid, vdir)
    verdict = _fix_rounds(aid, vid, vdir, verdict)
    return _finish(aid, vid, vdir, verdict)


BLOCKOUT_STAGE = ("BLOCKOUT STAGE (the owner approved the script): build the storytelling blockout with the neesmo-3d C++ "
                  "blockout engine ({v}/blockout/scene.cpp + timeline.json, render: python3 -m studio.cppblockout {v} "
                  "--frame <the channel frame>; see neesmo-3d cpp/README.md; C++ only, never three.js; characters are the jointed rig() posed every frame; every shot must read as its script line from its still alone, no empty or abstract frames): grey-box shots, "
                  "simple shapes, camera moves, timing, no textures. Render it "
                  "to ONE playable mp4 {v}/draft/blockout.mp4 (h264, yuv420p). Keep the script and shotlist as they are. "
                  "Do NOT make the draft or the final: the owner approves the blockout first.")
DRAFT_STAGE = ("DRAFT STAGE (the owner approved the previous step): render the SAME video (same script, shots, timing, voice, "
               "look, refs) at LOWER QUALITY only: about 540x960, 15 fps, few steps/samples, fast, with draft sound. "
               "{kind}Save it as ONE playable mp4 {v}/draft/draft.mp4 (h264, yuv420p): the owner WATCHES it in the app. "
               "No new creative changes, stills or contact sheets alone do not count. Do NOT make the HD version.")
FINAL_STAGE = ("FINAL STAGE (the owner approved the draft; the draft files are deleted): render the SAME video at HD "
               "(1080p, the style's full size, full quality, same shots, timing, seeds and refs, no creative changes), "
               "add sound and captions as the style says, and finish {v}/video.mp4 and {v}/poster.jpg.")
STAGE_MEDIA = {"blockout": "draft/blockout.mp4", "draft": "draft/draft.mp4"}


def _stage_review(aid: str, vid: str, vdir: Path, st: str, bad: str = "") -> dict:
    """A stage is finished: the video waits in `stage_review` until the owner answers in the app."""
    s = channel.read_json(vdir / "script.json", {})
    title = s.get("title") or f"Video {vid}"
    if bad:
        stage.working(vdir, st)
        channel.update_video(aid, vid, status="needs_owner", title=s.get("title"), summary=bad)
        channel.event(aid, "video", f"Video {vid}: {bad}", video=vid, status="needs_owner", important=True)
        return channel.update_video(aid, vid)
    stage.waiting(vdir, st)
    media = [str(vdir / STAGE_MEDIA[st])] if st in STAGE_MEDIA else []
    ask = {"script": "Neesmo wrote the script.", "blockout": "Neesmo made the blockout.",   # owner: short, no title, no question
           "draft": "Neesmo made the draft."}[st]
    v = channel.update_video(aid, vid, status="stage_review", step=st, stage_media=media, review_sent=None,
                             title=s.get("title"), hook=s.get("hook"), summary=ask)
    channel.event(aid, "stage", f"Video {vid}: the {stage.LABEL[st]} is ready for your OK", video=vid, status="stage_review", important=True)
    return v


def _need(vdir: Path, rel: str) -> bool:
    return stage.playable(vdir / rel)


def _snapshot(vdir: Path, st: str) -> Path:
    """Copy what the owner just reviewed (the stage video + the blockout source) to <stage>_history/<n>/."""
    import shutil
    hist = vdir / "draft" / f"{st}_history"
    dest = hist / f"{len([d for d in hist.iterdir() if d.is_dir()]) + 1 if hist.is_dir() else 1:02d}"
    dest.mkdir(parents=True, exist_ok=True)
    for f in [vdir / STAGE_MEDIA[st]] + ([vdir / "blockout" / x for x in ("scene.cpp", "timeline.json")] if st == "blockout" else []):
        if f.exists():
            shutil.copy2(f, dest / f.name)
    return dest


def run_stage(aid: str, vid: str, st: str, note: str = "") -> dict:
    """Do exactly one stage, only when the owner unlocked it (stage.json). Then wait for the owner again."""
    vdir = channel.paths(aid)["videos"] / vid
    if not stage.allowed(vdir, st):
        return {"ok": False, "msg": f"Stage {st} is not unlocked for video {vid}."}
    block = stage.start_block(aid, new=False)
    if block:   # say why on the card, never sit on "making" with nothing running
        channel.update_video(aid, vid, status="needs_owner", review_sent=None, summary=block)
        return {"ok": False, "msg": block}
    channel.update_video(aid, vid, status="making", review_sent=None)
    n = f"\nThe owner's notes (they beat the style): {note}" if note else ""
    rel = str(vdir.relative_to(state.channel_dir(aid)))
    if st == "script":
        extra = f"The owner rejected the script. Rewrite script.json and SOURCES.md. Their note: {note or 'make it better'}"
        _role(aid, vid, vdir, "marketer", extra)
        if _script_ok(vdir) is None:
            _direct(aid, vid, vdir)
        return _stage_review(aid, vid, vdir, "script", bad=_script_ok(vdir) or "")
    _pick_skills(aid, vdir)
    if st == "final":
        (vdir / "draft.json").unlink(missing_ok=True)   # the producer must not render in draft mode; the draft FILES stay until the final works
        _role(aid, vid, vdir, "producer", FINAL_STAGE.format(v=rel) + "\n" + _render_note(aid) + n)
        verdict = _fix_rounds(aid, vid, vdir, _check(aid, vid, vdir))
        out = _finish(aid, vid, vdir, verdict)
        if out.get("status") in ("ready_for_review", "approved") and stage.playable(vdir / "video.mp4"):
            stage.clean_draft(vdir)   # final rendered and plays: now the draft files can go
        if out.get("status") in ("ready_for_review", "needs_owner"):
            stage.waiting(vdir, "final")
        elif out.get("status") == "approved":
            stage.save(vdir, state="done", done=stage.read(vdir)["order"])
        return out
    if st == "draft":
        channel.write_json(vdir / "draft.json", {"draft": True, "size": _draft_size(aid), "fps": 15})
        kind = ("Golden Blender: low samples, small frame. " if _stills_first(aid) and not _cinematic(aid) else "")
        text = DRAFT_STAGE.format(v=rel, kind=kind)
    else:
        text = BLOCKOUT_STAGE.format(v=rel)
    media = STAGE_MEDIA[st]
    if note:   # a redo: keep the version the owner saw, so "go back" always works, and change only what they named
        snap = _snapshot(vdir, st)
        n += (f"\nEDIT RULE (owner): this is a change to the {stage.LABEL[st]} they already saw, not a new one. Change ONLY "
              f"what the note names; every other shot, camera, cut and timing stays exactly as it is (edit the existing "
              f"files, never rebuild from scratch). The result always goes to {media} (the file the owner reviews). "
              f"The versions they saw before are in {snap.parent.relative_to(vdir)}/ (newest last): if they ask for a "
              f"previous version, copy that folder's files back into place, do not make a new file beside them.")
    extra = text + "\n" + _render_note(aid) + n
    _role(aid, vid, vdir, "producer", extra)
    if not _need(vdir, media):
        _role(aid, vid, vdir, "producer", extra + f"\nThe last try left no playable {media}: make that mp4 now.")
    if not _need(vdir, media):
        return _stage_review(aid, vid, vdir, st, bad=f"The {stage.LABEL[st]} video did not render; it needs your eye.")
    return _stage_review(aid, vid, vdir, st)


def fix(aid: str, vid: str, note: str) -> dict:
    """The owner asked for changes on a video. Their note beats the style."""
    vdir = channel.paths(aid)["videos"] / vid
    channel.update_video(aid, vid, status="making", rounds=0, owner_note=note)
    channel.board_post(aid, "owner", f"@all {vid}: {note}")
    channel.event(aid, "fix", f"You asked for changes on {vid}: {note[:200]}", video=vid)
    extra = f"FIX ROUND from the OWNER (beats the style and the lessons): {note}"
    if CHANGE_WORDS.search(note):
        _role(aid, vid, vdir, "marketer", extra)
    _role(aid, vid, vdir, "producer", extra)
    verdict = _fix_rounds(aid, vid, vdir, _check(aid, vid, vdir))
    return _finish(aid, vid, vdir, verdict)


def rewrite(aid: str, vid: str) -> dict:
    """The owner asked for script changes (at any step). The video went back to the script stage; the marketer
    rewrites it with their note, the director redoes the shot list, then the owner reviews the script again."""
    vdir = channel.paths(aid)["videos"] / vid
    v = next((x for x in channel.queue(aid) if x["id"] == vid), None) or {}
    note = (v.get("rewrite_note") or "").strip()
    if not note:
        return {"ok": False, "msg": "no rewrite asked"}
    channel.update_video(aid, vid, rewrite_note=None)
    stage.reset_renders(vdir)   # the blockout and drafts belong to the old script: the whole video is remade
    block = stage.start_block(aid, new=False)
    if block:
        channel.update_video(aid, vid, status="needs_owner", review_sent=None, summary=block)
        return {"ok": False, "msg": block}
    channel.update_video(aid, vid, status="making", review_sent=None, summary="Rewriting the script with your changes.")
    channel.board_post(aid, "owner", f"@marketer @director {vid}: rewrite the script: {note}")
    channel.event(aid, "fix", f"You asked for script changes on {vid}: {note[:200]}", video=vid)
    extra = (f"The OWNER asked for changes to the script of this video (beats the style and the lessons): {note}\n"
             "Change what they asked and keep the rest. Rewrite script.json and SOURCES.md. The later steps "
             "(blockout, draft, final) are redone from the new script after the owner approves it.")
    _role(aid, vid, vdir, "marketer", extra)
    if _script_ok(vdir) is None:
        _direct(aid, vid, vdir)
    return _stage_review(aid, vid, vdir, "script", bad=_script_ok(vdir) or "")


def analyse(aid: str) -> dict:
    r = run_role(aid, "analyst", None)
    return {"ok": r["ok"], "text": r["text"][-300:]}


def stop(aid: str, vid: str, why: str = "was deleted") -> bool:
    """Stop the running pipeline and agent session if they work on video `vid` (kills the whole process group)."""
    import signal
    n = channel.paths(aid)["n"]
    run = channel.read_json(n / "running.json", {})
    if run.get("video") != vid:
        return False
    try:
        pid = int((n / "pipeline.lock").read_text().strip() or 0)
    except (OSError, ValueError):
        pid = 0
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if pid > 1:
            try:
                if os.getpgid(pid) != os.getpgrp():
                    os.killpg(os.getpgid(pid), sig)
            except (ProcessLookupError, PermissionError, OSError):
                pass
            if sig == signal.SIGTERM:
                time.sleep(1)
    (n / "pipeline.lock").unlink(missing_ok=True)
    (n / "running.json").unlink(missing_ok=True)
    channel.event(aid, "role_failed", f"Stopped: video {vid} {why}", video=vid)
    return True


def busy(aid: str) -> bool:
    """A pipeline is running for this channel (stale locks from killed runs are cleared)."""
    lock = channel.paths(aid)["n"] / "pipeline.lock"
    try:
        pid = int(lock.read_text().strip() or 0)
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        pid = 0
    try:
        if pid <= 0:   # empty or broken lock: stale (os.kill(0, 0) would always say "alive")
            raise ProcessLookupError
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError, OverflowError, ValueError):
        lock.unlink(missing_ok=True)
        (channel.paths(aid)["n"] / "running.json").unlink(missing_ok=True)
        return False


def main(argv: list[str]) -> int:
    draft = "--draft" in argv
    argv = [a for a in argv if a != "--draft"]
    script = None
    if "--script" in argv:
        i = argv.index("--script")
        if i + 1 >= len(argv) or not Path(argv[i + 1]).exists():
            print("--script needs an existing film script file")
            return 2
        script = Path(argv[i + 1]).resolve()
        del argv[i:i + 2]
    if len(argv) < 2 or argv[0] not in ("make", "fix", "analyse", "stills", "stage", "rewrite"):
        print(__doc__)
        return 2
    lock = channel.paths(argv[1])["n"] / "pipeline.lock"
    busy(argv[1])
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
    except FileExistsError:
        print("busy")
        return 3
    try:
        if argv[0] == "make":
            out = make(argv[1], draft=draft, script=script)
        elif argv[0] == "fix":
            out = fix(argv[1], argv[2], argv[3])
        elif argv[0] == "rewrite":
            out = rewrite(argv[1], argv[2])
        elif argv[0] == "stage":
            out = run_stage(argv[1], argv[2], argv[3], argv[4] if len(argv) > 4 else "")
        elif argv[0] == "stills":
            out = stills(argv[1], argv[2], argv[3], argv[4] if len(argv) > 4 else "")
        else:
            out = analyse(argv[1])
        print(json.dumps(out, default=str))
        return 0
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
