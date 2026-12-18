"""Per-video stage machine: nothing is made until the owner approved the step before it.

Cinematic studios and Golden Blender: script -> blockout -> draft -> final.
Other studios:                          script -> draft -> final.
`draft` is the SAME video at low quality (small, few frames/samples, fast). Approving it deletes the draft
files and renders the HD final. State lives in videos/<id>/stage.json:
  {"order": [...], "current": "draft", "state": "working|review", "done": ["script", ...], "history": [...]}
"""
import datetime as dt
import shutil
import subprocess
from pathlib import Path

from . import channel, state

CINEMATIC = ["script", "blockout", "draft", "final"]
PLAIN = ["script", "draft", "final"]
LABEL = {"script": "script", "blockout": "blockout", "draft": "draft", "final": "HD version"}
NEXT_ASK = {"script": "Approve to build the blockout?", "blockout": "Approve to make the draft?",
            "draft": "Approve to make the HD version?"}


def order(aid: str) -> list[str]:
    from . import blenderkit
    eng = channel.read_json(channel.paths(aid)["style"], {}).get("engine")
    return CINEMATIC if eng in ("neesmo-higgsfield", blenderkit.ENGINE) else PLAIN


def start_block(aid: str, new: bool = True) -> str | None:
    """Why this agent may NOT start a video yet (None = go). Kickoff means: a story prompt from the owner,
    a style, and for cinematic studios a chosen render method."""
    from . import render, styles
    if not state.kickoff_done(aid):
        return "Kickoff first: tell Neesmo what the channel is about and pick a style."
    if styles.topic_of(aid) == "not set yet":
        return "Waiting for your story prompt: tell Neesmo what the videos are about."
    if render.pending(aid):
        return "Waiting for you to choose how the cinematic videos are rendered."
    if new and render.hf_needed(aid):
        return "LTX-2.5 needs your Hugging Face token: press Fix on the red notice in the agent's dashboard."
    if new and state.first_video_pending(aid):   # "Make video" gates a NEW video, not the next stage of one already going
        return "Waiting for you: write the story idea and press Make video."
    return None


def path(vdir: Path) -> Path:
    return Path(vdir) / "stage.json"


def read(vdir: Path) -> dict | None:
    d = channel.read_json(path(vdir), {})
    return d if isinstance(d, dict) and d.get("order") else None


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def init(aid: str, vdir: Path) -> dict:
    d = {"order": order(aid), "current": "script", "state": "working", "done": [], "history": [], "note": ""}
    channel.write_json(path(vdir), d)
    return d


def save(vdir: Path, **kw) -> dict:
    d = read(vdir) or {}
    d.update(kw)
    channel.write_json(path(vdir), d)
    return d


def waiting(vdir: Path, stage: str) -> dict:
    return save(vdir, current=stage, state="review")


def working(vdir: Path, stage: str, note: str = "") -> dict:
    return save(vdir, current=stage, state="working", note=note)


def answer(vdir: Path, decision: str, note: str = "") -> tuple[str, str | None]:
    """The owner's answer on the stage under review. Returns (stage, next): next is the stage to work on now
    (the same one again on a redo, the following one on approve, None after the final)."""
    d = read(vdir)
    if not d or d.get("state") != "review":
        raise ValueError("This video is not waiting on a stage answer.")
    cur, o = d["current"], d["order"]
    hist = d.get("history", []) + [{"stage": cur, "decision": decision, "note": note, "at": _now()}]
    if decision != "approve":
        save(vdir, history=hist, state="working", note=note)
        return cur, cur
    done = d.get("done", []) + ([cur] if cur not in d.get("done", []) else [])
    nxt = o[o.index(cur) + 1] if o.index(cur) + 1 < len(o) else None
    save(vdir, history=hist, done=done, current=nxt or cur, state="working" if nxt else "done", note="")
    return cur, nxt


def allowed(vdir: Path, stage: str) -> bool:
    """A role may only do the stage the owner has unlocked (the current one, state working)."""
    d = read(vdir)
    return bool(d) and d.get("current") == stage and d.get("state") == "working"


def clean_draft(vdir: Path) -> None:
    """The HD final rendered and plays: delete the draft video and draft-only renders. Script, shotlist, references,
    the blockout and stage.json (the approval record) stay."""
    d = Path(vdir) / "draft"
    for name in ("draft.mp4", "draft_sheet.jpg", "draft_frames", "draft_shots", "draft_render"):
        p = d / name
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        else:
            p.unlink(missing_ok=True)
    (Path(vdir) / "draft.json").unlink(missing_ok=True)


RENDERS = ("draft", "shots", "qa", "blender", "stills", "scene.html", "video.mp4", "poster.jpg", "captions.srt",
           "voice.mp3", "voice.srt", "voice.vtt", "music.wav", "contact.jpg", "gate.json", "audit.json", "verdict.json",
           "adherence.json", "draft.json", "look_skipped.txt", "shotlist_notes.md", "NOT_APPROVED.txt")


def reset_renders(vdir: Path) -> list[str]:
    """The script is being rewritten: delete the blockout, drafts and every render made so far, so the whole video
    is remade from the new script. Script, sources, references, downloaded assets, chat and stage.json stay."""
    gone = []
    for name in RENDERS:
        p = Path(vdir) / name
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
            gone.append(name)
        elif p.exists():
            p.unlink(missing_ok=True)
            gone.append(name)
    return gone


def playable(p: Path) -> bool:
    """True when `p` is an mp4 a browser can play (h264/yuv420p, has a video stream). Re-encodes once if not."""
    if not p.is_file() or p.stat().st_size < 1000:
        return False

    def probe() -> str:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt",
                            "-of", "csv=p=0", str(p)], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    info = probe()
    if not info:
        return False
    if info.startswith("h264") and info.endswith("yuv420p"):
        return True
    tmp = p.with_suffix(".web.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(p), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", "-c:a", "aac", str(tmp)], capture_output=True)
    if r.returncode != 0 or not tmp.is_file():
        tmp.unlink(missing_ok=True)
        return False
    tmp.replace(p)
    return bool(probe())
