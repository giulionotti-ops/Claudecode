"""Neesmo Studio HTTP API: setup wizard, connectors, channel dashboards, @tags, updates, and the tick loop.

server.py includes `router` and calls `start(notify)` at startup. Everything heavy runs in a thread or a
detached process, so the app stays responsive.
"""
import asyncio
import datetime as dt
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from fastapi import APIRouter, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

import agents
from . import channel, install, pipeline, stage, state, stats, tick, update, video_chat

router = APIRouter(prefix="/api/studio")
PUSH_KINDS = {"review", "approval", "important", "auto_schedule"}
_notify = None          # set by start(): server._notify
_loop: asyncio.AbstractEventLoop | None = None
_gh: dict = {}


def push_allowed(kind: str) -> bool:
    """System setting "Notifications": all | important (videos and important things) | off."""
    if not state.STATE.exists():   # not a Studio install: keep the old behaviour
        return True
    level = state.load().get("notify", "important")
    return level == "all" or (level == "important" and kind in PUSH_KINDS)


# ---------------------------------------------------------------- state and wizard

def connectors() -> dict:
    """Only what is shared by every agent. YouTube, Instagram and Facebook logins are per agent (see /connect/{aid})."""
    from . import youtube
    gh = subprocess.run(["gh", "auth", "status"], capture_output=True).returncode == 0 if _which("gh") else False
    return {"github": gh, "youtube_client": youtube.SECRET.exists()}


def _which(c: str) -> bool:
    from shutil import which
    return which(c) is not None


@router.get("/state")
def get_state():
    s = state.load()
    upd = channel.read_json(update.DIR / "check.json", {})
    return {**s, "studio": state.STATE.exists(), "warmup_left": state.warmup_left(None, s), "warmup_days": state.WARMUP_DAYS, "trial_days": state.TRIAL_DAYS,
            "steps": state.STEPS, "install": install.progress(), "connectors": connectors(),
            "version": update.version(), "update": upd,
            "studio_label": state.EDITION_LABEL.get(s["edition"], "YouTube Studio"), "platforms": state.platforms(s["edition"]), "allowed_jobs": allowed_jobs(),
            "guides": channel.read_json(state.STUDIO / "manifest.json", {}).get("account_guides", {}),
            "channels": [a["id"] for a in agents.load() if channel.is_channel(a)]}


class StepIn(BaseModel):
    step: str


@router.post("/step")
def set_step(b: StepIn):
    try:
        return state.advance(b.step)
    except ValueError:
        raise HTTPException(400, "unknown step")


_install_proc: list = [None]


@router.post("/install")
def install_start():
    p = _install_proc[0]
    if p is not None and p.poll() is None:
        return {"running": True}
    _install_proc[0] = subprocess.Popen([sys.executable, "-m", "studio.install"], cwd=state.APP,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return {"running": True}


@router.get("/install")
def install_get():
    p = _install_proc[0]
    return {**install.progress(), "running": p is not None and p.poll() is None}


@router.get("/install/check")
def install_check():
    """Before setup: is everything already installed? Then the setup screen skips the install."""
    m = install.missing()
    return {"missing": len(m), "ids": m}


class SettingsIn(BaseModel):
    notify: str | None = None             # all | important | off
    auto_permissions: bool | None = None
    auto_update: bool | None = None
    edition: str | None = None


def _claude_mode(auto: bool) -> None:
    """System setting "Auto permissions": Claude sessions stop asking for every step (fewer notifications)."""
    p = Path.home() / ".claude" / "settings.json"
    s = channel.read_json(p, {})
    s.setdefault("permissions", {})["defaultMode"] = "auto" if auto else "default"
    tmp = p.with_suffix(".tmp")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(s, indent=2))
    os.replace(tmp, p)   # atomic: never leave a half-written settings file


@router.post("/settings")
def set_settings(b: SettingsIn):
    ch = {}
    if b.notify in ("all", "important", "off"):
        ch["notify"] = b.notify
    if b.auto_permissions is not None:
        _claude_mode(b.auto_permissions)
        ch["auto_permissions"] = b.auto_permissions
    if b.auto_update is not None:
        ch["auto_update"] = b.auto_update
    if b.edition in ("youtube", "instagram", "director"):
        ch["edition"] = b.edition
    return state.save(**ch)


# ---------------------------------------------------------------- "New channel agent" wizard (one draft per agent)
# Each agent has its own job (YouTube / Socials / both), name, look, voice, accounts and 10-day warm-up, so several
# agents (different YouTube channels, Instagram accounts) never clash. The draft lives in state "drafts"; its accounts are
# saved straight into <agent folder>/neesmo/connect/ under the agent id reserved at the name step.

JOBS = {"youtube": ["youtube"], "socials": ["instagram"], "both": ["youtube", "instagram"]}
DRAFT_STEPS = ["job", "name", "look", "voice", "connect", "snapchat", "warmup", "brief"]
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")   # path-safe; real check is agent/draft membership


def allowed_jobs() -> list[str]:
    """Jobs this edition offers: YouTube edition = YouTube, Socials edition = Socials, Director = all three."""
    p = state.platforms()
    return [j for j, pl in JOBS.items() if all(x in p for x in pl)]


def _draft_or_404(did: str) -> dict:
    d = state.draft(did) if re.fullmatch(r"[a-f0-9]{8}", did) else None
    if not d:
        raise HTTPException(404, "no such draft")
    return d


def _draft_view(did: str) -> dict:
    d = _draft_or_404(did)
    out = {**d, "id": did, "allowed_jobs": allowed_jobs(), "warmup_days": state.WARMUP_DAYS, "steps": DRAFT_STEPS,
           "client": _yt_client_ok(), "client_found": _yt_client_found()}
    if d.get("aid"):
        out["connected"] = _accounts(d["aid"])
    if d.get("warmup_start"):
        out["warmup_left"] = state._left({"warmup_start": d["warmup_start"]})
    return out


def _yt_client_ok() -> bool:
    from . import youtube
    return youtube.SECRET.exists()


def _yt_client_found() -> str | None:
    """Where an existing Google key file sits on this computer, when Neesmo has none yet."""
    from . import youtube
    if youtube.SECRET.exists():
        return None
    f = youtube.find_client()
    return f.replace(str(state.HOME), "~", 1) if f else None


def _accounts(aid: str) -> dict:
    from . import facebook, instagram, youtube
    return {"youtube": youtube.connected(aid), "instagram": instagram.connected(aid), "facebook": facebook.connected(aid)}


class DraftIn(BaseModel):
    job: str = ""


def _set_job(did: str, job: str) -> None:
    if job not in allowed_jobs():
        raise HTTPException(400, "This edition cannot do that job.")
    state.save_draft(did, job=job, platforms=JOBS[job])


@router.post("/drafts")
def draft_new(b: DraftIn):
    did = secrets.token_hex(4)
    state.save_draft(did, step="job", created=dt.date.today().isoformat())
    if b.job:
        _set_job(did, b.job)
        state.save_draft(did, step="name")
    return _draft_view(did)


@router.get("/drafts")
def drafts_list():
    return {"drafts": [{"id": k, "name": v.get("name"), "step": v.get("step")} for k, v in state.drafts().items()]}


@router.get("/drafts/{did}")
def draft_get(did: str):
    return _draft_view(did)


@router.post("/drafts/{did}/job")
def draft_job(did: str, b: DraftIn):
    _draft_or_404(did)
    _set_job(did, b.job)
    state.save_draft(did, step="name")
    return _draft_view(did)


class DraftStepIn(BaseModel):
    step: str
    manual_post: bool | None = None   # "I'll post the videos myself" on the Connect step


@router.post("/drafts/{did}/step")
def draft_step(did: str, b: DraftStepIn):
    d = _draft_or_404(did)
    if b.step not in DRAFT_STEPS:
        raise HTTPException(400, "unknown step")
    if b.step not in ("job", "name") and not d.get("name"):
        raise HTTPException(409, "Pick a name first.")
    state.save_draft(did, step=b.step, **({} if b.manual_post is None else {"manual_post": b.manual_post}))
    return _draft_view(did)


def _reserve_aid(name: str, did: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:20] or "channel"
    taken = {a["id"] for a in agents._raw() if isinstance(a, dict)} | {v.get("aid") for k, v in state.drafts().items() if k != did}
    aid, n = base, 1
    while aid in taken or state.channel_dir(aid).exists():
        n += 1
        aid = f"{base}-{n}"
    return aid


class NameIn(BaseModel):
    name: str


@router.post("/drafts/{did}/name")
async def draft_name(did: str, b: NameIn):
    d = _draft_or_404(did)
    if not d.get("platforms"):
        raise HTTPException(409, "Pick the job first.")
    name = re.sub(r"\s+", " ", b.name).strip()[:40]
    if not name:
        raise HTTPException(400, "pick a name")
    aid = d.get("aid") or _reserve_aid(name, did)
    state.save_draft(did, name=name, aid=aid, step="look", looks_ready=False, looks_error=None)
    ldir = state.draft_dir(did) / "looks"
    ldir.mkdir(parents=True, exist_ok=True)
    banner = ["--banner"] if "youtube" in d["platforms"] else []
    seed = str(secrets.randbelow(9999))

    def draw():
        looks, err = [], None
        try:
            r = subprocess.run([sys.executable, "-m", "studio.art", name, str(ldir), *banner, "--seed", seed],
                               cwd=state.APP, capture_output=True, text=True, timeout=600)
            looks = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception as e:
            err = str(e)[:200]
        for x in looks:   # bust caches: a new name draws new pictures under the same file names
            x["v"] = seed
        channel.write_json(ldir / "looks.json", looks)
        state.save_draft(did, looks_ready=True, looks_error=None if looks else (err or "Drawing failed. Try again."))
    asyncio.get_running_loop().run_in_executor(None, draw)
    return {"ok": True}


@router.post("/drafts/{did}/own-look")
async def draft_own_look(did: str, name: str = Form(""), avatar: UploadFile | None = None, banner: UploadFile | None = None):
    """Skip the drawn pictures: use the owner's own photo(s), or none at all."""
    d = _draft_or_404(did)
    if not d.get("platforms"):
        raise HTTPException(409, "Pick the job first.")
    name = re.sub(r"\s+", " ", name or d.get("name") or "").strip()[:40]
    if not name:
        raise HTTPException(400, "pick a name")
    aid = d.get("aid") or _reserve_aid(name, did)
    ldir = state.draft_dir(did) / "looks"   # same folder as drawn ones, so the download links work
    ldir.mkdir(parents=True, exist_ok=True)
    look = {}
    for kind, f in (("avatar", avatar), ("banner", banner)):
        if f is None or not f.filename:
            continue
        ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}.get(f.content_type or "")
        if not ext:
            raise HTTPException(400, "Use a PNG, JPG or WebP picture.")
        data = await f.read(10_000_001)
        if len(data) > 10_000_000:
            raise HTTPException(400, "That picture is over 10 MB.")
        p = ldir / ("own-" + kind + ext)
        p.write_bytes(data)
        look[kind] = str(p)
    state.save_draft(did, name=name, aid=aid, look=look, step="voice")
    return {"ok": True}


@router.get("/drafts/{did}/looks")
def draft_looks(did: str):
    d = _draft_or_404(did)
    return {"ready": d.get("looks_ready"), "error": d.get("looks_error"),
            "looks": channel.read_json(state.draft_dir(did) / "looks" / "looks.json", [])}


@router.get("/drafts/{did}/looks/{fname}")
def draft_look_file(did: str, fname: str):
    _draft_or_404(did)
    p = state.draft_dir(did) / "looks" / Path(fname).name
    if not p.is_file() or p.suffix not in (".png", ".jpg", ".webp"):
        raise HTTPException(404)
    return FileResponse(p)


class LookIn(BaseModel):
    style: str


@router.post("/drafts/{did}/look")
def draft_look(did: str, b: LookIn):
    _draft_or_404(did)
    pick = next((x for x in channel.read_json(state.draft_dir(did) / "looks" / "looks.json", []) if x["style"] == b.style), None)
    if not pick:
        raise HTTPException(404, "no such style")
    state.save_draft(did, look=pick, step="voice")
    return {"ok": True}


class ElevenIn(BaseModel):
    key: str


@router.get("/elevenlabs")
def elevenlabs_get():
    """Is an ElevenLabs key already on this computer, and which voices does that account have."""
    from . import eleven
    if not eleven.key():
        return {"connected": False, "voices": []}
    try:
        return {"connected": True, "voices": eleven.voices()}
    except ValueError as e:
        return {"connected": True, "voices": [], "error": str(e)}


@router.post("/elevenlabs")
def elevenlabs_save(body: ElevenIn):
    from . import eleven
    try:
        return {"connected": True, "voices": eleven.save_key(body.key)}
    except ValueError as e:
        raise HTTPException(400, str(e))


class PinterestIn(BaseModel):
    email: str
    password: str


@router.get("/pinterest")
def pinterest_get():
    """Is a Pinterest login saved (the email is shown masked; the password never leaves the server)."""
    from . import pinterest
    return pinterest.status()


@router.post("/pinterest")
def pinterest_save(body: PinterestIn):
    from . import pinterest
    try:
        return pinterest.connect(body.email, body.password)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.delete("/pinterest")
def pinterest_forget():
    from . import pinterest
    return pinterest.forget()


class TokenIn(BaseModel):
    token: str


class CloudflareIn(BaseModel):
    account: str
    token: str


@router.get("/cloudflare")
def cloudflare_get():
    """Pixel Zoom: are a Cloudflare account ID and Workers AI token saved (never returns the token)."""
    from . import cloudflare
    return {"connected": cloudflare.connected()}


@router.post("/cloudflare")
def cloudflare_save(body: CloudflareIn):
    from . import cloudflare
    try:
        cloudflare.save(body.account, body.token)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"connected": True}


@router.delete("/cloudflare")
def cloudflare_forget():
    from . import cloudflare
    cloudflare.forget()
    return {"connected": cloudflare.connected()}


# ---- cinematic studios: how to film (the owner's AI video plan only)
class RenderIn(BaseModel):
    mode: str
    provider: str | None = None
    aspect: str | None = None


@router.get("/render/options")
def render_options():
    from . import render
    return render.options()


@router.get("/channels/{aid}/render")
def render_get(aid: str):
    from . import render
    _channel_or_404(aid)
    st = channel.read_json(channel.paths(aid)["style"], {})
    r = st.get("render")
    return {"render": r, "text": render.describe(r or {}), "cinematic": st.get("engine") == "neesmo-higgsfield"}


@router.put("/channels/{aid}/render")
def render_put(aid: str, b: RenderIn):
    from . import render
    _channel_or_404(aid)
    try:
        r = render.choose(aid, b.mode, b.provider, b.aspect)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"render": r, "text": render.describe(r)}


@router.post("/keys/{kind}/fetch")
def keys_fetch(kind: str):
    """The owner says the key is already on Claude: start the background search (find it, check it, save it)."""
    from . import keyfind
    if kind not in keyfind.KINDS:
        raise HTTPException(404, "Unknown key.")
    return keyfind.start(kind)


@router.get("/keys/{kind}/fetch")
def keys_fetch_status(kind: str):
    """The search's stage, progress and, once done, its result."""
    from . import keyfind
    if kind not in keyfind.KINDS:
        raise HTTPException(404, "Unknown key.")
    return keyfind.status(kind)


@router.post("/drafts/{did}/voice")
async def draft_voice(did: str, mode: str = Form("stock"), file: UploadFile | None = None,
                      voice_id: str = Form(""), voice_name: str = Form("")):
    _draft_or_404(did)
    if mode == "elevenlabs":
        if voice_id and not re.fullmatch(r"[A-Za-z0-9]{8,64}", voice_id):
            raise HTTPException(400, "That isn't an ElevenLabs voice.")
        from . import eleven
        if not eleven.key():
            raise HTTPException(400, "Connect ElevenLabs first.")
        # no voice picked: the agent starts on a default and the owner picks from samples with the first video
        state.save_draft(did, voice={"mode": "elevenlabs", "voice_id": voice_id or None, "name": voice_name.strip()[:80]}, step="connect")
        return {"ok": True}
    if mode != "clone":
        state.save_draft(did, voice={"mode": "stock"}, step="connect")
        return {"ok": True}
    if file is None or not (file.content_type or "").startswith("audio/"):
        raise HTTPException(400, "Please upload an audio file.")
    data = await file.read(25_000_001)
    if len(data) > 25_000_000:
        raise HTTPException(400, "That file is over 25 MB. Send a shorter recording.")
    ext = re.sub(r"[^a-z0-9]", "", Path(file.filename or "").suffix.lower())[:5] or "wav"
    ref = state.draft_dir(did) / f"voice_ref.{ext}"   # this agent's own recording; creating the agent copies it in
    ref.parent.mkdir(parents=True, exist_ok=True)
    ref.write_bytes(data)
    state.save_draft(did, voice={"mode": "clone", "ref": str(ref)}, step="connect")
    return {"ok": True}


@router.post("/drafts/{did}/warmup")
def draft_warmup(did: str):
    d = _draft_or_404(did)
    if not d.get("warmup_start"):
        state.save_draft(did, warmup_start=dt.date.today().isoformat())
    state.save_draft(did, step="brief")
    return _draft_view(did)


class BriefIn(BaseModel):
    brief: str


@router.post("/drafts/{did}/create")
async def draft_create(did: str, b: BriefIn):
    d = _draft_or_404(did)
    if not d.get("name") or not d.get("platforms") or not d.get("aid"):
        raise HTTPException(409, "Finish the earlier steps first.")
    if not b.brief.strip():
        raise HTTPException(400, "Write a few words about the topic.")
    try:
        a = await asyncio.to_thread(channel.create, d["name"], b.brief, None, (d.get("look") or {}).get("style"), d["aid"], None,
                                    d.get("look") or {}, d.get("voice") or {"mode": "stock"}, d["platforms"], d.get("job"),
                                    d.get("warmup_start") or dt.date.today().isoformat())
    except ValueError as e:
        raise HTTPException(400, str(e))
    if d.get("manual_post"):
        state.save_channel(d["aid"], manual_post=True)
    banner = (d.get("look") or {}).get("banner")
    if banner and "youtube" in d["platforms"]:   # the picked banner goes straight onto the channel when it is connected
        from . import youtube
        if youtube.connected(d["aid"]):
            try:
                await asyncio.to_thread(youtube.set_banner, d["aid"], banner)
            except Exception:
                pass
    state.drop_draft(did)
    shutil.rmtree(state.draft_dir(did), ignore_errors=True)
    return a


@router.post("/channels/{aid}/warmup/done")
def warmup_done(aid: str):
    """The owner says this agent's 10 days are over (or wants to start now)."""
    _channel_or_404(aid)
    if state.own_warmup(aid):
        state.save_channel(aid, warmup_done=True)
    else:
        state.save(warmup_done=True, step="ready")
    return {"ok": True, "warmup_left": 0}


# ---------------------------------------------------------------- YouTube discovery settings (keywords, pitch, default tags)
class SeoIn(BaseModel):
    keywords: list[str] = []
    description: str = ""
    tags: list[str] = []
    done: bool = False


class SeoIdea(BaseModel):
    idea: str


@router.get("/channels/{aid}/ytseo")
async def ytseo_get(aid: str, peek: bool = False):
    _channel_or_404(aid)
    from . import youtube, ytseo, styles
    if peek:
        return {**(ytseo.get(aid) or {}), "done": bool((ytseo.get(aid) or {}).get("saved"))}
    s = await asyncio.to_thread(ytseo.ensure, aid)
    return {**s, "idea": styles.topic_of(aid), "connected": youtube.connected(aid)}


@router.post("/channels/{aid}/ytseo/idea")
async def ytseo_idea(aid: str, b: SeoIdea):
    """Change the channel idea (brief) and write fresh suggestions from it."""
    _channel_or_404(aid)
    from . import youtube, ytseo, styles, channel
    idea = b.idea.strip()
    if not idea:
        raise HTTPException(400, "Write the channel idea first.")
    await asyncio.to_thread(styles.set_topic, aid, idea)
    name = channel.paths(aid)["brief"].read_text().splitlines()[0].lstrip("# ").strip() or aid
    s = await asyncio.to_thread(ytseo.suggest, name, styles.topic_of(aid))
    s = ytseo.save(aid, s, saved=None)
    return {**s, "idea": styles.topic_of(aid), "connected": youtube.connected(aid)}


@router.post("/channels/{aid}/ytseo")
async def ytseo_save(aid: str, b: SeoIn, apply: bool = False):
    """Save the owner's edits; with apply=1 also write the keywords onto the connected channel."""
    _channel_or_404(aid)
    from . import youtube, ytseo
    s = ytseo.save(aid, b.model_dump(exclude={"done"}), saved=dt.datetime.now().isoformat(timespec="minutes"))
    if apply:
        if not youtube.connected(aid):
            raise HTTPException(409, "Connect this agent's YouTube channel first.")
        try:
            await asyncio.to_thread(youtube.set_keywords, aid, s["keywords"])
        except Exception as e:
            raise HTTPException(502, f"YouTube said no: {str(e)[:200]}")
        s = ytseo.save(aid, s, applied=dt.datetime.now().isoformat(timespec="minutes"))
    return {**s, "connected": youtube.connected(aid)}


# ---------------------------------------------------------------- accounts: one set per agent (or per draft)

def _conn_aid(aid: str) -> str:
    """The agent id (or the id reserved by a draft) whose accounts are being connected."""
    if not SAFE_ID.match(aid):
        raise HTTPException(404, "no such agent")
    if any(a.get("id") == aid and channel.is_channel(a) for a in agents._raw() if isinstance(a, dict)) or state._is_draft_aid(aid):
        return aid
    raise HTTPException(404, "no such agent")


@router.post("/youtube/client/found")
def youtube_client_found():
    """Use the Google key file found on this computer (only the one find_client picked, never a path from the page)."""
    from . import youtube
    if not youtube.use_found_client():
        raise HTTPException(404, "No Google key file found on this computer.")
    return {"ok": True}


@router.get("/connect-help/{platform}")
def connect_help_guide(platform: str):
    from . import connect_help
    try:
        return connect_help.guide(platform)
    except KeyError:
        raise HTTPException(404, "No guide for that account.")


@router.post("/connect-help/{platform}")
async def connect_help_ask(platform: str, text: str = Form(""), session: str = Form(""),
                           files: list[UploadFile] | None = None):
    """Ask the owner's Claude about connecting an account; screenshots attached go to Claude as images."""
    from . import connect_help
    if platform not in connect_help.GUIDES:
        raise HTTPException(404, "No guide for that account.")
    if session and not re.fullmatch(r"[0-9a-f-]{36}", session):
        session = ""
    imgs = []
    for f in (files or [])[:connect_help.MAX_IMAGES]:
        if f.content_type not in connect_help.IMAGE_TYPES:
            raise HTTPException(400, f"{f.filename}: only screenshots (PNG, JPG, WebP, GIF) can be sent.")
        data = await f.read(connect_help.MAX_IMAGE + 1)
        if len(data) > connect_help.MAX_IMAGE:
            raise HTTPException(413, f"{f.filename}: screenshots up to 8 MB.")
        imgs.append((f.content_type, data))
    if not text.strip() and not imgs:
        raise HTTPException(400, "Type a question or add a screenshot.")
    try:
        return await connect_help.ask(platform, text.strip()[:4000], imgs, session or None)
    except Exception as e:
        raise HTTPException(502, f"Claude did not answer ({type(e).__name__}: {str(e)[:200]}). Is Claude signed in on this computer?")


@router.post("/youtube/client")
async def youtube_client(file: UploadFile):
    """The Google Cloud OAuth client (shared: one Google Cloud app can sign in many channels)."""
    from . import youtube
    data = await file.read(200_000)
    try:
        j = json.loads(data)
        assert "installed" in j or "web" in j
    except (ValueError, AssertionError):
        raise HTTPException(400, "That is not a Google OAuth client file (it should start with {\"installed\": ...}).")
    youtube.SECRET.parent.mkdir(parents=True, exist_ok=True)
    youtube.SECRET.write_bytes(data)
    youtube.SECRET.chmod(0o600)
    return {"ok": True}


@router.get("/connect/{aid}")
def connect_status(aid: str):
    return _accounts(_conn_aid(aid))


@router.get("/connect/{aid}/youtube/auth-url")
def youtube_auth_url(aid: str):
    from . import youtube
    try:
        return {"url": youtube.auth_url(_conn_aid(aid))}
    except RuntimeError as e:
        raise HTTPException(400, str(e))


class UrlIn(BaseModel):
    url: str


@router.post("/connect/{aid}/youtube/auth-finish")
async def youtube_auth_finish(aid: str, b: UrlIn):
    from . import youtube
    aid = _conn_aid(aid)
    try:
        return await asyncio.to_thread(youtube.auth_finish, aid, b.url)
    except Exception as e:
        raise HTTPException(400, f"Sign-in did not work: {str(e)[:200]}")


class TokenIn(BaseModel):
    token: str


@router.post("/connect/{aid}/instagram")
async def instagram_token(aid: str, b: TokenIn):
    from . import instagram
    aid = _conn_aid(aid)
    try:
        return await asyncio.to_thread(instagram.save_token, aid, b.token)
    except Exception as e:
        raise HTTPException(400, f"Instagram did not accept the token: {str(e)[:200]}")


class FacebookIn(BaseModel):
    token: str
    page_id: str = ""


@router.post("/connect/{aid}/facebook")
async def facebook_token(aid: str, b: FacebookIn):
    from . import facebook
    aid = _conn_aid(aid)
    try:
        return await asyncio.to_thread(facebook.save_token, aid, b.token, b.page_id or None)
    except Exception as e:
        raise HTTPException(400, f"Facebook did not accept the token: {str(e)[:200]}")


@router.post("/github/start")
def github_start():
    """GitHub device sign-in: show the code, the owner enters it at github.com/login/device."""
    if not _which("gh"):
        raise HTTPException(400, "GitHub CLI is not installed yet; run the setup first.")
    p = _gh.get("proc")
    if p is not None and p.poll() is None and _gh.get("code"):
        return {"code": _gh["code"], "url": "https://github.com/login/device"}
    if p is not None and p.poll() is None:
        p.kill()   # an old sign-in that never showed a code
    p = subprocess.Popen(["gh", "auth", "login", "--hostname", "github.com", "--git-protocol", "https", "--web"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         env={**os.environ, "BROWSER": "true"})
    _gh.update(proc=p, code=None)
    for _ in range(40):
        line = p.stdout.readline()
        if not line:
            break
        m = re.search(r"code:\s*([A-Z0-9]{4}-[A-Z0-9]{4})", line)
        if m:
            _gh["code"] = m.group(1)
            try:
                p.stdin.write("\n")
                p.stdin.flush()
            except OSError:
                pass
            import threading   # keep reading so gh never blocks on a full pipe while it waits for the owner
            threading.Thread(target=lambda: [None for _ in p.stdout], daemon=True).start()
            return {"code": _gh["code"], "url": "https://github.com/login/device"}
    p.kill()
    raise HTTPException(500, "GitHub did not give a code; try again.")


# ---------------------------------------------------------------- channel agents (dashboard cards)

def _channel_or_404(aid: str) -> dict:
    a = next((x for x in agents.load() if x["id"] == aid), None)
    if not a or not channel.is_channel(a):
        raise HTTPException(404, "no such channel agent")
    return a


class ChannelIn(BaseModel):
    name: str = ""
    brief: str


def create_channel(name: str, brief: str) -> dict:
    s = state.load()
    name = (name or s.get("channel_name") or "My channel").strip()[:40]
    color = None
    return channel.create(name, brief, edition=s["edition"], style=(s.get("look") or {}).get("style"), color=color)


@router.post("/channels")
async def channels_create(b: ChannelIn):
    try:
        return await asyncio.to_thread(create_channel, b.name, b.brief)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/channels/{aid}")
def channel_get(aid: str):
    _channel_or_404(aid)
    out = channel.summary(aid)
    sj = channel.read_json(channel.paths(aid)["stats"], {})
    out["stats"] = sj.get("totals")
    if out["stats"]:   # views and subs per platform, for the card's YouTube / Instagram lines
        per: dict = {}
        for r in sj.get("videos", []):
            for plat, n in (r.get("platforms") or {}).items():
                t = per.setdefault(plat, {"views": 0, "subs": 0})
                t["views"] += n.get("views") or 0
                t["subs"] += n.get("subs") or 0
        out["stats"] = {**out["stats"], "platforms": per}
    out["busy"] = pipeline.busy(aid)
    costs = channel.paths(aid)["n"] / "costs.jsonl"
    total = 0.0
    if costs.exists():
        for ln in costs.read_text().splitlines()[-400:]:
            try:
                total += float(json.loads(ln).get("cost") or 0)
            except ValueError:
                pass
    out["cost_usd"] = round(total, 2)
    out["board"] = channel.paths(aid)["board"].read_text().splitlines()[-30:] if channel.paths(aid)["board"].exists() else []
    out["lessons"] = channel.paths(aid)["lessons"].read_text()[:3000] if channel.paths(aid)["lessons"].exists() else ""
    rows = {r["id"]: r for r in channel.read_json(channel.paths(aid)["stats"], {}).get("videos", [])}
    vids = []
    for v in channel.queue(aid)[-60:]:   # the dashboard list: each video with a couple of numbers per platform
        r = rows.get(v["id"]) or {}
        vids.append({**v, "chat": video_chat.name(v["id"]),
                     "nums": {p: {"views": n.get("views"), "likes": n.get("likes")} for p, n in (r.get("platforms") or {}).items()}})
    out["videos"] = vids
    out["platforms"] = state.channel_platforms(aid)
    out["accounts"] = _accounts(aid)
    out["client"] = _yt_client_ok()
    out["client_found"] = _yt_client_found()
    out.update(_brand(aid))
    return out


# ---------------------------------------------------------------- channel brand: name, avatar, banner
def _brand(aid: str) -> dict:
    """Avatar and banner files in the channel folder (neesmo/avatar.*, neesmo/banner.*), with an mtime to bust caches.
    A channel without its own takes the pictures picked at setup (state look) the first time it is asked."""
    n = channel.paths(aid)["n"]
    out = {}
    for kind in ("avatar", "banner"):
        f = next((x for x in sorted(n.glob(kind + ".*")) if x.suffix.lower() in (".png", ".jpg", ".webp")), None)
        if not f:   # first time: copy the picture picked at setup into the channel folder
            src = (state.load().get("look") or {}).get(kind)
            ext = {".jpeg": ".jpg"}.get(Path(src).suffix.lower(), Path(src).suffix.lower()) if src else ""
            if src and ext in (".png", ".jpg", ".webp") and Path(src).is_file() and Path(src).stat().st_size < 8_000_000 \
                    and len([a for a in agents.load() if channel.is_channel(a)]) == 1:
                n.mkdir(parents=True, exist_ok=True)
                f = n / (kind + ext)
                f.write_bytes(Path(src).read_bytes())
        if f:
            out[kind] = str(f)
            out[kind + "_v"] = int(f.stat().st_mtime)
    return out


IMG_TYPES = {b"\x89PNG": ".png", b"\xff\xd8\xff": ".jpg", b"RIFF": ".webp"}


@router.post("/channels/{aid}/brand")
async def channel_brand(aid: str, name: str = Form(""), avatar: UploadFile | None = None, banner: UploadFile | None = None):
    """Owner edits the channel's name, avatar and banner from the channel settings."""
    _channel_or_404(aid)
    n = channel.paths(aid)["n"]
    files = {}
    for kind, up in (("avatar", avatar), ("banner", banner)):   # check both pictures before writing anything
        if not up or not up.filename:
            continue
        data = await up.read(8_000_001)
        if len(data) > 8_000_000:
            raise HTTPException(400, f"The {kind} picture is too big (8 MB max).")
        ext = next((e for sig, e in IMG_TYPES.items() if data.startswith(sig)), None)
        if not ext or (ext == ".webp" and data[8:12] != b"WEBP"):
            raise HTTPException(400, f"The {kind} must be a PNG, JPG or WebP picture.")
        files[kind] = (ext, data)
    name = name.strip()[:40]
    if name:
        raw = [dict(a) for a in agents._raw()]
        hit = next((a for a in raw if a.get("id") == aid), None)
        if not hit:
            raise HTTPException(404, "no such channel agent")
        hit["name"], hit["id"] = name, aid
        try:
            agents.save(raw)
        except ValueError as e:
            raise HTTPException(400, str(e))
        if len([a for a in agents.load() if channel.is_channel(a)]) == 1:
            state.save(channel_name=name)
    n.mkdir(parents=True, exist_ok=True)
    for kind, (ext, data) in files.items():
        for old in n.glob(kind + ".*"):
            old.unlink()
        (n / (kind + ext)).write_bytes(data)
    return {"ok": True, "name": name or None, **_brand(aid)}


# ---------------------------------------------------------------- one video: numbers per platform + its chat

KPIS = {
    "youtube": [("views", "Views"), ("likes", "Likes"), ("per_day", "Average views per day"), ("dislikes", "Dislikes"),
                ("minutes", "Estimated min watched"), ("comments", "Comments"), ("avg_seconds", "Avg view duration (sec)"),
                ("shares", "Shares")],
    "instagram": [("views", "Views"), ("likes", "Likes"), ("per_day", "Average views per day"), ("reach", "Accounts reached"),
                  ("saves", "Saves"), ("comments", "Comments"), ("avg_seconds", "Avg watch time (sec)"), ("shares", "Shares")],
}


def _yt_detail(aid: str, vdir: Path, pid: str) -> dict:
    """YouTube Analytics for one video, cached 30 min in the video folder (no tokens, few API calls)."""
    cache = vdir / "detail_youtube.json"
    d = channel.read_json(cache, {})
    if d.get("_t", 0) > dt.datetime.now().timestamp() - 1800:
        return d
    try:
        from . import youtube
        if youtube.connected(aid):
            d = {**youtube.detail(aid, pid), "_t": dt.datetime.now().timestamp()}
            channel.write_json(cache, d)
    except Exception:
        pass
    return d


def _daily_from_history(h: dict) -> list[dict]:
    days = sorted(h)
    out, prev = [], {}
    for d in days:
        n = h[d]
        out.append({"d": d, "views": max(0, (n.get("views") or 0) - (prev.get("views") or 0)),
                    "likes": max(0, (n.get("likes") or 0) - (prev.get("likes") or 0))})
        prev = n
    return out[1:] if len(out) > 1 else out


def _platform_view(aid: str, v: dict, plat: str, rows: dict) -> dict:
    vdir = Path(v["dir"])
    n = dict(((rows.get(v["id"]) or {}).get("platforms") or {}).get(plat) or {})
    pid = stats.ids_of(v, aid).get(plat)
    daily = []
    top = {}
    if plat == "youtube" and pid:
        det = _yt_detail(aid, vdir, pid)
        t = det.get("totals") or {}
        n.update({k: t[m] for k, m in (("dislikes", "dislikes"), ("minutes", "estimatedMinutesWatched"),
                                       ("shares", "shares"), ("avg_seconds", "averageViewDuration")) if t.get(m) is not None})
        daily = det.get("daily") or []
        top = {"Traffic sources": det.get("sources") or [], "Top search terms": det.get("keywords") or []}
    if not daily:
        daily = _daily_from_history(channel.read_json(vdir / "stats_history.json", {}).get(plat, {}))
    if n.get("views") is not None and daily:
        n["per_day"] = round(n["views"] / max(1, len(daily)))
    # % against the channel's average video on this platform (the arrows on each tile)
    others = [(r.get("platforms") or {}).get(plat) or {} for k, r in rows.items() if k != v["id"]]
    delta = {}
    for key, _ in KPIS[plat]:
        vals = [o[key] for o in others if isinstance(o.get(key), (int, float))]
        if vals and isinstance(n.get(key), (int, float)) and sum(vals):
            avg = sum(vals) / len(vals)
            delta[key] = round(100 * (n[key] - avg) / avg, 1)
    return {"posted": bool(pid), "kpis": [{"key": k, "label": lab, "value": n.get(k), "delta": delta.get(k)} for k, lab in KPIS[plat]],
            "daily": daily[-28:], "top": {k: x for k, x in top.items() if x},
            "pct_viewed": n.get("pct_viewed"), "subs": n.get("subs")}


@router.get("/channels/{aid}/videos/{vid}")
def video_get(aid: str, vid: str):
    _channel_or_404(aid)
    v = next((x for x in channel.queue(aid) if x["id"] == vid), None)
    if not v:
        raise HTTPException(404, "no such video")
    rows = {r["id"]: r for r in channel.read_json(channel.paths(aid)["stats"], {}).get("videos", [])}
    script = channel.read_json(Path(v["dir"]) / "script.json", {})
    out_v = {**v, "hook": script.get("hook"), "description": script.get("description")}
    if v.get("status") == "to_post":   # what the owner pastes when posting by hand: same text an upload would send
        from . import ytseo
        p = ytseo.with_defaults(aid, state.with_tag(aid, v)) if "youtube" in state.channel_platforms(aid) else state.with_tag(aid, v)
        out_v["post_text"] = {"title": p.get("title") or "", "description": p.get("description") or "", "tags": p.get("tags") or []}
    from . import voicepick
    out_v["voice_pick"] = voicepick.view(aid, vid)
    return {"video": out_v,
            "platforms": {p: _platform_view(aid, v, p, rows) for p in state.channel_platforms(aid)},
            "chat": video_chat.view(aid, vid)}


VS = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900")


def _vs_voices() -> list[dict] | None:
    """Voice Studio's saved voices (not the OpenAI-name aliases, they all sound the same). None = not running."""
    import urllib.request
    try:
        with urllib.request.urlopen(VS + "/v1/audio/voices", timeout=3) as r:
            vs = json.loads(r.read()).get("voices", [])
    except Exception:
        return None
    return [{"id": v["id"], "name": v.get("name") or v["id"]} for v in vs if v.get("type") != "openai_alias" and v.get("id")]


@router.get("/channels/{aid}/voices")
def voices_list(aid: str):
    """The Voice tab: the voice in use, ElevenLabs voices (if a key is connected) and Voice Studio voices."""
    _channel_or_404(aid)
    from . import eleven
    st = channel.read_json(channel.paths(aid)["style"], {})
    mode = st.get("voice") or ""
    cur = {"mode": "elevenlabs" if mode == "elevenlabs" else "clone" if mode == "clone" else "none" if mode == "none"
           else "voicestudio", "id": st.get("voice_id") or "", "name": st.get("voice_name") or ""}
    el = {"connected": bool(eleven.key()), "voices": []}
    if el["connected"]:
        try:
            el["voices"] = [{k: v[k] for k in ("id", "name", "desc", "preview", "lang", "kind", "use_case")} for v in eleven.voices()]
        except ValueError as e:
            el["error"] = str(e)
    return {"current": cur, "elevenlabs": el, "voicestudio": {"up": (vv := _vs_voices()) is not None, "voices": vv or []},
            "cloned": bool(st.get("voice_ref"))}


@router.get("/voicestudio/sample/{vid}")
def voicestudio_sample(vid: str):
    """A short sample line in one Voice Studio voice (made once, then kept)."""
    import urllib.request
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", vid):
        raise HTTPException(400, "Bad voice.")
    f = state.CONF / "voicestudio-samples" / f"{vid}.wav"
    if not f.is_file():
        body = json.dumps({"model": "tts-1", "voice": vid, "input": "Here is how your next video could sound.",
                           "response_format": "wav"}).encode()
        req = urllib.request.Request(VS + "/v1/audio/speech", data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
        except Exception:
            raise HTTPException(503, "Voice Studio is not running.")
        if data[:4] != b"RIFF":
            raise HTTPException(502, "Voice Studio sent no audio.")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
    return FileResponse(f, media_type="audio/wav")


@router.post("/channels/{aid}/voice")
async def voice_set(aid: str, mode: str = Form(...), voice_id: str = Form(""), voice_name: str = Form(""),
                    file: UploadFile | None = None):
    """The owner picked a voice in the Voice tab: an ElevenLabs voice, a Voice Studio voice, or their own recording."""
    _channel_or_404(aid)
    p = channel.paths(aid)
    st = channel.read_json(p["style"], {})
    name = voice_name.strip()[:80]
    if mode == "elevenlabs" or mode == "voicestudio":
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", voice_id):
            raise HTTPException(400, "Pick a voice.")
        st.update(voice=mode, voice_id=voice_id, voice_name=name, voice_pick="done")
        what = f"the {'ElevenLabs' if mode == 'elevenlabs' else 'Voice Studio'} voice {name} (voice_id {voice_id})"
    elif mode == "clone":
        if file is None or not (file.content_type or "").startswith("audio/"):
            raise HTTPException(400, "Please upload an audio file.")
        data = await file.read(25_000_001)
        if len(data) > 25_000_000:
            raise HTTPException(400, "That file is over 25 MB. Send a shorter recording.")
        ext = re.sub(r"[^a-z0-9]", "", Path(file.filename or "").suffix.lower())[:5] or "wav"
        vd = p["n"] / "voice"
        vd.mkdir(parents=True, exist_ok=True)
        (vd / f"voice_ref.{ext}").write_bytes(data)
        st.update(voice="clone", voice_ref=f"neesmo/voice/voice_ref.{ext}", voice_id="", voice_name="Your voice", voice_pick="done")
        what = "their own cloned voice (Voice Studio, new recording in neesmo/voice/; make a fresh profile from it)"
        name = "Your voice"
    else:
        raise HTTPException(400, "Unknown voice type.")
    channel.write_json(p["style"], st)
    channel.board_post(aid, "owner", f"@producer The owner picked {what}. Use it for every video from now on.")
    channel.event(aid, "voice", f"Voice picked: {name}. Every next video uses it.")
    return voices_list(aid)


class VoicePickIn(BaseModel):
    voice_id: str


@router.post("/channels/{aid}/voice/pick")
def voice_pick(aid: str, b: VoicePickIn):
    """The owner picked a voice from the samples sent with the first video."""
    _channel_or_404(aid)
    from . import voicepick
    try:
        return voicepick.pick(aid, b.voice_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/channels/{aid}/videos/{vid}/chat")
def video_chat_get(aid: str, vid: str):
    _channel_or_404(aid)
    return video_chat.view(aid, vid)


class ChatIn(BaseModel):
    text: str


@router.post("/channels/{aid}/videos/{vid}/chat")
def video_chat_post(aid: str, vid: str, b: ChatIn):
    _channel_or_404(aid)
    if not b.text.strip():
        raise HTTPException(400, "empty message")
    try:
        return video_chat.send(aid, vid, b.text)
    except ValueError as e:
        raise HTTPException(404, str(e))


class PostedIn(BaseModel):
    url: str = ""


def _yt_id(url: str) -> str | None:
    m = re.search(r"(?:youtu\.be/|[?&]v=|/shorts/|/live/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None


@router.post("/channels/{aid}/videos/{vid}/posted")
def video_posted(aid: str, vid: str, b: PostedIn):
    """The owner posted a 'to_post' video by hand. A YouTube link is optional; with it the analyst gets its numbers."""
    _channel_or_404(aid)
    v = next((x for x in channel.queue(aid) if x["id"] == vid), None)
    if not v:
        raise HTTPException(404, "no such video")
    if v.get("status") not in ("to_post", "approved"):
        raise HTTPException(409, "This video is not waiting to be posted.")
    ids = dict(v.get("platform_ids") or {})
    yid = _yt_id(b.url)
    if b.url.strip() and "youtube" in state.channel_platforms(aid) and not yid:
        raise HTTPException(400, "That does not look like a YouTube video link.")
    if yid:
        ids["youtube"] = yid
    plats = state.channel_platforms(aid)
    channel.update_video(aid, vid, status="posted", platform_ids=ids, platform_id=ids.get(plats[0]) if plats else None,
                         posted_by_hand=True, post_url=b.url.strip()[:300] or None)
    channel.event(aid, "posted", f"Video {vid} posted by the owner", video=vid)
    try:
        from . import automations
        automations.on(aid, "after_post", vid)
    except Exception as e:
        channel.event(aid, "error", f"Automations after posting failed: {str(e)[:160]}", video=vid)
    return {"ok": True}


class ChannelSettingsIn(BaseModel):
    videos_per_day: int | None = None
    cadence: dict | None = None
    post_times: list[str] | None = None
    timezone: str | None = None
    format: str | None = None
    auto_schedule: bool | None = None
    paused: bool | None = None
    made_with: bool | None = None
    manual_post: bool | None = None
    draft_approval: bool | None = None


@router.put("/channels/{aid}/settings")
def channel_settings(aid: str, b: ChannelSettingsIn):
    _channel_or_404(aid)
    ch = {k: v for k, v in b.model_dump().items() if v is not None}
    if "post_times" in ch:
        ch["post_times"] = sorted({t for t in ch["post_times"] if re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t)})[:6] or ["13:30"]
    if "videos_per_day" in ch:
        ch["videos_per_day"] = max(1, min(4, ch["videos_per_day"]))
    if "cadence" in ch:
        cd = ch["cadence"]
        try:
            per, n = cd["per"], int(cd["n"])
            days = sorted({int(d) for d in cd.get("days") or []})
        except (KeyError, TypeError, ValueError):
            raise HTTPException(400, "Bad cadence.")
        if per == "day" and 1 <= n <= 5:
            ch["cadence"], ch["videos_per_day"] = {"per": "day", "n": n, "days": list(range(7))}, min(n, 4)
        elif per == "week" and 1 <= n <= 6 and len(days) == n and all(0 <= d <= 6 for d in days):
            ch["cadence"], ch["videos_per_day"] = {"per": "week", "n": n, "days": days}, 1
        else:
            raise HTTPException(400, "Pick 5 to 1 a day, or 6 to 1 a week with that many days.")
    if ch.get("timezone"):
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo(ch["timezone"])
        except Exception:
            raise HTTPException(400, "Unknown time zone. Use a name like Europe/Rome.")
    if "format" in ch and ch["format"] not in ("short", "long"):
        raise HTTPException(400, "format is short or long")
    if ch.get("auto_schedule") and state.in_trial(aid):
        raise HTTPException(409, f"Automatic scheduling unlocks after the {state.TRIAL_DAYS}-day trial week.")
    if ch.get("manual_post") is False and state.channel(aid).get("manual_post"):   # back to automatic: videos waiting for the owner go back in line
        for v in channel.queue(aid):
            if v.get("status") == "to_post":
                channel.update_video(aid, v["id"], status="approved", publish_at=None)
    return state.save_channel(aid, **ch)


@router.post("/channels/{aid}/platforms/{plat}")
def channel_add_platform(aid: str, plat: str):
    """Add YouTube or Instagram (+ Facebook) to an agent, when this edition includes it (Director Studio has both)."""
    _channel_or_404(aid)
    if plat not in ("youtube", "instagram"):
        raise HTTPException(404, "Unknown platform.")
    name = "Instagram and Facebook" if plat == "instagram" else "YouTube"
    if plat not in state.platforms():
        raise HTTPException(403, f"Your edition doesn't include {name}. Director Studio has YouTube, Instagram and Facebook.")
    cur = state.channel_platforms(aid)
    if plat in cur:
        return {"platforms": cur}
    new = [x for x in ("youtube", "instagram") if x in cur or x == plat]
    state.save_channel(aid, platforms=new, job="both" if len(new) > 1 else ("socials" if new == ["instagram"] else "youtube"))
    brief = channel.paths(aid)["brief"]
    if brief.exists():   # the roles read the brief: tell them every video now goes out on both
        brief.write_text(brief.read_text().rstrip() + f"\n\n## Platforms\nFrom now on this agent also posts to {name}: "
                         "one video, every version (YouTube, and a Reel for Instagram and Facebook).\n")
    channel.event(aid, "settings", f"{name} added. Connect the account so Neesmo can upload there too.")
    return {"platforms": new}


@router.post("/channels/{aid}/make")
def channel_make(aid: str):
    _channel_or_404(aid)
    if not state.warmup_done(aid):
        raise HTTPException(409, "Finish the 10-day warm-up first.")
    block = stage.start_block(aid)   # GATE: story prompt + style + render method before any video
    if block:
        raise HTTPException(409, block)
    if pipeline.busy(aid):
        return {"ok": False, "msg": "Already making a video."}
    channel.event(aid, "start", "You asked for a new video")
    tick.spawn("make", aid)
    return {"ok": True}


# ---------------------------------------------------------------- kickoff: topic -> 3 styles -> pick

class TopicIn(BaseModel):
    topic: str


class PickIn(BaseModel):
    index: int


def _kickoff_view(aid: str) -> dict:
    from . import styles
    k = styles.read(aid)
    status = k.get("status") or "idle"
    if status == "working" and time.time() - float(k.get("started") or 0) > 600:
        status = "error"
        k["error"] = "That took too long. Try again."
    opts = [{**o, "preview": f"/api/studio/styles/preview/{o['id']}" if styles.preview_path(o["id"]) else None,
             "video": bool(styles.preview_path(o["id"]) and styles.preview_path(o["id"]).suffix == ".mp4"),
             "look": next((s["look"] for s in styles.catalog() if s["id"] == o["id"]), "")} for o in k.get("options") or []]
    from . import render
    restyle = bool(state.channel(aid).get("restyle"))
    return {"done": state.kickoff_done(aid) and not restyle, "restyle": restyle, "style": _style_name(aid), "render_pending": render.pending(aid), "warmup_done": state.warmup_done(aid), "topic": styles.topic_of(aid), "status": status,
            "error": k.get("error"), "options": opts, "youtube": styles.is_youtube(aid), "long": k.get("long"), "short": k.get("short"),
            "own": _own_view()}


def _style_name(aid: str) -> str:
    from . import channel
    st = channel.read_json(channel.paths(aid)["style"], {})
    return st.get("style_name") or st.get("style_id") or ""


def _own_view() -> list[dict]:
    from . import styles
    return [{"id": s["id"], "name": s["name"], "look": s.get("look", ""),
             "preview": f"/api/studio/styles/preview/{s['id']}" if styles.preview_path(s["id"]) else None} for s in styles.own_styles()]


_suggest_lock = threading.Lock()


def _start_suggest(aid: str, others: bool, topic: str | None = None) -> bool:
    """Check "already working", save the topic, mark working and spawn, all under one lock.
    False (and nothing changed) when a run younger than 10 minutes is already going."""
    from . import styles
    with _suggest_lock:
        k = styles.read(aid)
        if k.get("status") == "working" and time.time() - float(k.get("started") or 0) < 600:
            return False
        if topic is not None:
            if topic != styles.topic_of(aid):
                styles.set_topic(aid, topic)   # edited: the new text becomes the brief
            styles.write(aid, topic=topic, options=[], previous=[])
        styles.write(aid, status="working", started=time.time(), error=None)
        args = [sys.executable, "-m", "studio.styles", "suggest", aid] + (["--others"] if others else [])
        tick.LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(tick.LOG, "a") as log:
            subprocess.Popen(args, cwd=state.APP, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return True


def _kickoff_open(aid: str) -> None:
    _channel_or_404(aid)
    if state.kickoff_done(aid) and not state.channel(aid).get("restyle"):
        raise HTTPException(409, "Kickoff is already done.")
    if not state.warmup_done(aid):
        raise HTTPException(409, "Finish the 10-day warm-up first.")


@router.get("/channels/{aid}/kickoff")
def kickoff_get(aid: str):
    _channel_or_404(aid)
    return _kickoff_view(aid)


@router.post("/channels/{aid}/kickoff/topic")
def kickoff_topic(aid: str, b: TopicIn):
    from . import styles
    _kickoff_open(aid)
    topic = styles.clean_topic(b.topic)
    if not topic:
        raise HTTPException(400, "Write a few words about what it is about.")
    if not _start_suggest(aid, False, topic):
        raise HTTPException(409, "Neesmo is already working on styles. Wait a moment.")
    return _kickoff_view(aid)


@router.post("/channels/{aid}/kickoff/more")
def kickoff_more(aid: str):
    _kickoff_open(aid)
    _start_suggest(aid, True)   # already working: no-op, the view says so
    return _kickoff_view(aid)


@router.post("/channels/{aid}/kickoff/pick")
def kickoff_pick(aid: str, b: PickIn):
    from . import styles
    _kickoff_open(aid)
    if _kickoff_view(aid)["status"] != "ready":
        raise HTTPException(409, "There are no styles to pick from yet.")
    try:
        styles.pick(aid, b.index)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _kickoff_view(aid)


class OwnPickIn(BaseModel):
    style_id: str


@router.post("/channels/{aid}/kickoff/own")
def kickoff_own(aid: str, b: OwnPickIn):
    """Use one of the owner's own cinematic styles for this channel (skips the 3 suggestions)."""
    from . import styles
    _kickoff_open(aid)
    try:
        styles.pick_own(aid, b.style_id)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _kickoff_view(aid)


@router.post("/channels/{aid}/restyle")
def restyle_start(aid: str):
    """Change the video style later (Settings > Channel): the style picker opens again; videos keep the old look until a new one is picked."""
    from . import styles
    _channel_or_404(aid)
    if not state.kickoff_done(aid):
        raise HTTPException(409, "Pick the first style first.")
    k = styles.read(aid)
    if k.get("status") != "working":
        styles.write(aid, status="idle", options=[], previous=[], error=None)
    state.save_channel(aid, restyle=True)
    return _kickoff_view(aid)


_HIDDEN_STYLES = {"real-3d"}   # owner removed these from the app list
GB_SLIDES = ["01-hd", "02", "03", "04-hd", "05", "06-hd", "07-hd", "08-hd", "09-hd"]   # same as the website


def _style_group(s: dict) -> str:
    sk = s.get("skill") or ""
    if s.get("source") == "own":
        return "own"
    if s["id"] in _HIDDEN_STYLES:
        return "hidden"
    if sk == "neesmo-blender-kit":
        return "blender"   # Golden Blender only
    if sk.startswith("neesmo-blender"):
        return "hidden"
    if sk == "neesmo-higgsfield" or s["id"].startswith("hf-"):
        return "cinematic"
    return "free" if sk else "more"


@router.get("/channels/{aid}/restyle/styles")
def restyle_styles(aid: str):
    """Every style, grouped like the website: Blender studios, Cinematic studios, Free studios, more looks, your own."""
    from . import styles
    _channel_or_404(aid)
    out = [{"id": s["id"], "name": s["name"], "look": s.get("look", ""), "group": _style_group(s),
            "preview": f"/api/studio/styles/preview/{s['id']}" if styles.preview_path(s["id"]) else None}
           for s in styles.catalog() if _style_group(s) != "hidden"]
    for o in out:
        if o["group"] == "blender":
            o["slides"] = [f"/static/styles/blender-gold/{n}.webp" for n in GB_SLIDES]
    return {"current": channel.read_json(channel.paths(aid)["style"], {}).get("style_id"), "styles": out}


class StyleIdIn(BaseModel):
    style_id: str


@router.post("/styles/fetch")
def style_fetch(b: StyleIdIn):
    """Before a pick: downloads that style if it is not here yet. The app calls this again until it says ready."""
    from . import stylepack, styles
    s = next((x for x in styles.catalog() if x["id"] == b.style_id), None)
    if not s:
        raise HTTPException(400, "That style is not in the list.")
    return stylepack.fetch(s.get("skill") or styles.DEFAULT_ENGINE)


@router.post("/channels/{aid}/restyle/pick")
def restyle_pick(aid: str, b: StyleIdIn):
    from . import styles
    _channel_or_404(aid)
    if not state.channel(aid).get("restyle"):
        raise HTTPException(409, "Tap Change video style first.")
    s = next((x for x in styles.catalog() if x["id"] == b.style_id), None)
    if not s:
        raise HTTPException(400, "That style is not in the list.")
    tone = channel.read_json(channel.paths(aid)["style"], {}).get("voice_tone") or "natural and restrained"
    k, old = styles.read(aid), channel.read_json(channel.paths(aid)["n"] / "strategy.json", {})
    styles.write(aid, status="ready", options=[{"id": s["id"], "name": s["name"], "why": "Picked by the owner.", "hook": "", "tone": tone}],
                 youtube=styles.is_youtube(aid), long=k.get("long") or old.get("long"), short=k.get("short") or old.get("short"))
    try:
        styles.pick(aid, 0)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return _kickoff_view(aid)


@router.delete("/channels/{aid}/restyle")
def restyle_cancel(aid: str):
    _channel_or_404(aid)
    state.save_channel(aid, restyle=False)
    return _kickoff_view(aid)


@router.get("/styles/own")
def own_list():
    return {"styles": _own_view()}


@router.post("/styles/own")
async def own_add(name: str = Form(...), prompt: str = Form(...), image: UploadFile | None = None):
    """Save a style of the owner's own: a name, the style prompt, and an optional example picture."""
    from . import styles
    data, ext = None, ".png"
    if image is not None and image.filename:
        data = await image.read()
        if len(data) > 15_000_000:
            raise HTTPException(400, "That picture is too big (15 MB at most).")
        ext = Path(image.filename).suffix or ".png"
    try:
        s = styles.add_own(name, prompt, data, ext)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"style": s, "styles": _own_view()}


@router.delete("/styles/own/{style_id}")
def own_delete(style_id: str):
    from . import styles
    if not any(x["id"] == style_id for x in styles.own_styles()):
        raise HTTPException(404, "no such style")
    styles.delete_own(style_id)
    return {"styles": _own_view()}


@router.get("/styles/preview/{style_id}")
def style_preview(style_id: str):
    from . import styles
    p = styles.preview_path(style_id)
    if not p:
        raise HTTPException(404, "no preview")
    return FileResponse(p)


@router.post("/channels/{aid}/characters")
async def channel_characters(aid: str, file: UploadFile):
    """Cinematic studios: a character sheet from the owner, kept for every video (inspiration/characters/)."""
    _channel_or_404(aid)
    name = re.sub(r"[^\w.\-]", "_", Path(file.filename or "character.png").name)[-80:]
    if not name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        raise HTTPException(400, "Pictures only (PNG, JPG or WebP).")
    data = await file.read((30 << 20) + 1)
    if len(data) > 30 << 20:
        raise HTTPException(413, "Max 30 MB.")
    d = channel.paths(aid)["inspiration"] / "characters"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_bytes(data)
    channel.event(aid, "inspiration", f"New character sheet: {name}")
    channel.board_post(aid, "owner", f"@director @producer character sheet: inspiration/characters/{name}. "
                       "Use it as the reference for that character in every shot.")
    return {"ok": True}


@router.post("/channels/{aid}/inspiration")
async def channel_inspiration(aid: str, file: UploadFile):
    _channel_or_404(aid)
    name = re.sub(r"[^\w.\-]", "_", Path(file.filename or "image").name)[-80:]
    if not name.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4")):
        raise HTTPException(400, "images or short clips only")
    data = await file.read((30 << 20) + 1)
    if len(data) > 30 << 20:
        raise HTTPException(413, "Max 30 MB.")
    channel.paths(aid)["inspiration"].mkdir(parents=True, exist_ok=True)
    dest = channel.paths(aid)["inspiration"] / f"{dt.datetime.now():%Y%m%d-%H%M%S}-{name}"
    dest.write_bytes(data)
    channel.event(aid, "inspiration", f"New inspiration: {name}")
    channel.board_post(aid, "owner", f"@marketer @producer new inspiration image: inspiration/{dest.name}")
    return {"ok": True}


# ---------------------------------------------------------------- first video + references (owner's story idea and files)

class FirstIn(BaseModel):
    story: str


def _refs_video(aid: str, vid: str | None) -> dict | None:
    q = [v for v in channel.queue(aid) if v.get("status") != "rejected"]
    return next((v for v in q if v["id"] == vid), None) if vid else (q[-1] if q else None)


def _refs_locked(aid: str, vid: str | None = None) -> bool:
    """References can change until the owner approves the draft render; after that they are read-only."""
    v = _refs_video(aid, vid)
    st = v and stage.read(channel.paths(aid)["videos"] / v["id"])
    return bool(st and "draft" in (st.get("done") or []))


def _refs_view(aid: str, vid: str | None = None) -> dict:
    d = channel.paths(aid)["inspiration"]
    files = [f for f in sorted(d.iterdir()) if f.is_file() and not f.name.startswith(".")] if d.is_dir() else []
    return {"locked": _refs_locked(aid, vid), "files": [{"name": f.name, "size": f.stat().st_size,
            "kind": "image" if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif") else "video" if f.suffix.lower() in (".mp4", ".mov", ".webm") else "file",
            "url": f"/api/studio/channels/{aid}/refs/file/{f.name}"} for f in files]}


@router.get("/channels/{aid}/first-video")
def first_video_get(aid: str):
    _channel_or_404(aid)
    from . import styles
    t = styles.topic_of(aid)
    return {"pending": state.first_video_pending(aid), "next": bool(channel.queue(aid)), "story": "" if t == "not set yet" else t, **_refs_view(aid)}


@router.post("/channels/{aid}/first-video")
def first_video_start(aid: str, b: FirstIn):
    """The owner's "Make video" (any time nothing is in progress): save the story idea as the channel topic, open the gate, start the first video."""
    from . import styles
    _channel_or_404(aid)
    if any(v.get("status") in channel.IN_FLIGHT for v in channel.queue(aid)):
        raise HTTPException(409, "A video is still in progress.")
    story = b.story.strip()
    if not story:
        raise HTTPException(400, "Write a few words about the story first.")
    styles.set_topic(aid, story)
    was = bool(state.channel(aid).get("owner_go"))
    state.save_channel(aid, owner_go=True)
    block = stage.start_block(aid)
    if block:
        state.save_channel(aid, owner_go=was)
        raise HTTPException(409, block)
    channel.event(aid, "start", "You started a new video", important=True)
    channel.board_post(aid, "owner", f"@all New video go. Story idea: {styles.topic_of(aid)[:300]}. References are in inspiration/.")
    tick.spawn("make", aid)
    return {"ok": True}


def _ref_name(raw: str) -> str:
    return re.sub(r"[^\w.\-]", "_", Path(raw or "file").name)[-80:] or "file"


@router.get("/channels/{aid}/refs")
def refs_get(aid: str, video: str | None = None):
    _channel_or_404(aid)
    return _refs_view(aid, video)


@router.post("/channels/{aid}/refs")
async def refs_add(aid: str, file: UploadFile, video: str | None = None):
    _channel_or_404(aid)
    if _refs_locked(aid, video):
        raise HTTPException(409, "The draft is approved, so references are locked.")
    data = await file.read((100 << 20) + 1)
    if len(data) > 100 << 20:
        raise HTTPException(413, "Max 100 MB.")
    name = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{_ref_name(file.filename)}"
    d = channel.paths(aid)["inspiration"]
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_bytes(data)
    channel.event(aid, "inspiration", f"New reference: {name}")
    channel.board_post(aid, "owner", f"@director @producer @marketer new reference from the owner: inspiration/{name}. Use it for the video.")
    return _refs_view(aid, video)


@router.delete("/channels/{aid}/refs/{name}")
def refs_del(aid: str, name: str, video: str | None = None):
    _channel_or_404(aid)
    if _refs_locked(aid, video):
        raise HTTPException(409, "The draft is approved, so references are locked.")
    f = channel.paths(aid)["inspiration"] / _ref_name(name)
    if not f.is_file() or f.name != name:
        raise HTTPException(404, "no such file")
    f.unlink()
    channel.event(aid, "inspiration", f"Reference removed: {name}")
    channel.board_post(aid, "owner", f"@director @producer reference removed by the owner, do not use it: inspiration/{name}.")
    return _refs_view(aid, video)


@router.get("/channels/{aid}/refs/file/{name}")
def refs_file(aid: str, name: str):
    _channel_or_404(aid)
    f = channel.paths(aid)["inspiration"] / _ref_name(name)
    if not f.is_file() or f.name != name:
        raise HTTPException(404, "no such file")
    return FileResponse(f)


@router.get("/channels/{aid}/media")
def channel_media(aid: str, p: str):
    """Posters, contact sheets and videos inside the channel folder only."""
    _channel_or_404(aid)
    root = state.channel_dir(aid).resolve()
    f = (root / p).resolve() if not os.path.isabs(p) else Path(p).resolve()
    if root not in f.parents or not f.is_file() or f.suffix.lower() not in (".jpg", ".png", ".mp4", ".webp", ".mp3"):
        raise HTTPException(404)
    return FileResponse(f)


class TagIn(BaseModel):
    text: str


def mentions(text: str) -> list[dict]:
    ids = {}
    for a in agents.load():   # @id or the card label (@shop)
        ids[a["id"]] = a
        if a.get("short"):
            ids.setdefault(re.sub(r"[^a-z0-9-]", "", a["short"].lower()), a)
    out = []
    for m in re.findall(r"@([a-z0-9][a-z0-9-]{0,23})", text.lower()):
        if m in ids and ids[m] not in out:
            out.append(ids[m])
    return out


@router.post("/tag")
async def tag(b: TagIn):
    """Home composer with @agent: channel agents get it as an owner request (beats the style);
    other agents get it in their live session."""
    import agent_chat
    hit = mentions(b.text)
    if not hit:
        return {"routed": []}
    clean = re.sub(r"@[a-z0-9-]+\s*", "", b.text, flags=re.I).strip() or b.text
    num = re.search(r"(?<![\w&])#(\d{1,3})\b", clean)   # "@shop #12 shorter hook" -> chat #12 of that channel
    for a in hit:
        vid = num and next((v["id"] for v in channel.queue(a["id"]) if v["id"].isdigit() and int(v["id"]) == int(num.group(1))), None) \
            if channel.is_channel(a) else None
        if vid:
            video_chat.send(a["id"], vid, clean)
        elif channel.is_channel(a):
            channel.add_request(a["id"], clean)
        else:
            await agent_chat.send(a["id"], a["name"], clean)
    return {"routed": [a["id"] for a in hit]}


# ---------------------------------------------------------------- updates

@router.get("/update")
async def update_check():
    return await asyncio.to_thread(update.check)


def _busy() -> list[str]:
    return [a["id"] for a in agents.load() if channel.is_channel(a) and pipeline.busy(a["id"])]


@router.post("/update")
async def update_apply():
    if _busy():   # never cut a video in half; try again when the agents are idle
        return {"ok": False, "msg": "A video is being made. Update again when it is done."}
    try:
        res = await asyncio.to_thread(update.apply)
    except Exception as e:
        raise HTTPException(500, f"Update failed, the old version was put back: {str(e)[:200]}")
    if res.get("ok") and res.get("backup"):
        global _restarting
        _restarting = asyncio.create_task(_restart_when_idle())
    return res


async def _restart_when_idle() -> None:
    await asyncio.sleep(1.5)
    while _busy():      # a video was started while the update was installing: let it finish
        await asyncio.sleep(30)
    update.restart()


# ---------------------------------------------------------------- tick loop

def _notify_sync(kind: str, title: str, body: str, data: dict) -> None:
    if _loop is None or _notify is None:
        return
    extra = {}
    if kind == "auto_schedule":   # a yes/no the owner answers in the review dialog
        kind, extra = "review", {"status": "pending", "studio": {"ask": "auto_schedule", "agent": data.get("agent")},
                                 "agent": data.get("agent"), "agent_name": data.get("agent")}
    try:
        asyncio.run_coroutine_threadsafe(_notify(title, body, kind=kind, **extra), _loop).result(30)
    except Exception as e:
        print(f"studio notify: {e}", flush=True)


def _review_sync(aid: str, v: dict) -> None:
    if _loop is None or _notify is None:
        return
    a = next((x for x in agents.load() if x["id"] == aid), {"name": aid})
    trial = state.in_trial(aid)
    media = [m for m in (v.get("video"), v.get("poster")) if m and Path(m).is_file()]
    title = f"{a['name']}: approve this video?" if v.get("status") == "ready_for_review" else f"{a['name']}: this video needs your eye"
    if v.get("status") == "stage_review":   # one pipeline stage: plain words + the draft/blockout video to watch
        media = [m for m in (v.get("stage_media") or []) if m and Path(m).is_file()]
        title = f"{a['name']}: approve the {stage.LABEL.get(v.get('step'), 'step')}?"
    if v.get("status") == "stills_review":   # Golden Blender: stills before the full render
        media = [m for m in (v.get("stills"),) if m and Path(m).is_file()]
        title = f"{a['name']}: approve this draft?" if "/draft/" in str(v.get("stills")) else f"{a['name']}: approve these stills?"
    details = "\n".join(x for x in (v.get("summary"), f"Title: {v.get('title')}", v.get("description"),
                                    f"Pinned comment: {v['pinned']}" if v.get("pinned") else None,
                                    "Trial week: every video waits for your OK." if trial else None) if x)
    import notes
    notes.cancel_video(aid, v["id"])   # one open ask per video: older asks for it are stale
    asyncio.run_coroutine_threadsafe(_notify(
        title, v.get("title") or f"Video {v['id']}", kind="review", status="pending", agent=aid, agent_name=a["name"],
        details=details[:4000], studio={"agent": aid, "video": v["id"]},
        media=[{"name": Path(m).name, "video": m.endswith(".mp4")} for m in media], media_paths=media), _loop).result(30)
    # an exception here propagates so tick does not mark review_sent


def on_decision(item: dict) -> bool:
    """Called by server.approval_decide. Returns True when the item was a Studio one."""
    st = item.get("studio")
    if not st:
        return False
    if st.get("ask") == "auto_schedule":
        if item["status"] == "approved":
            state.save_channel(st["agent"], auto_schedule=True)
            channel.event(st["agent"], "settings", "You turned on automatic scheduling")
        return True
    decision = {"approved": "approve", "changes asked": "changes"}.get(item["status"], "reject")
    tick.decide(st["agent"], st["video"], decision, item.get("note", ""))
    return True


async def _auto_update() -> float:
    """Looks for a new version and installs it if the owner allows. Returns the seconds until the next look."""
    u = await asyncio.to_thread(update.check)
    if u.get("error"):
        return 3600     # offline or the server is busy: soon again, not tomorrow
    if u.get("available") and state.load().get("auto_update"):
        if _busy():
            return 0    # a video is being made: right after it
        await update_apply()
    return 86400


async def _loop_forever(every: int) -> None:
    await asyncio.sleep(20)
    next_upd = 0.0
    while True:
        try:
            await asyncio.to_thread(tick.tick, _notify_sync, _review_sync)
            if time.time() >= next_upd:
                next_upd = time.time() + 86400     # an update that fails is tried again tomorrow
                next_upd = time.time() + await _auto_update()
        except Exception as e:
            print(f"studio tick: {e}", flush=True)
        await asyncio.sleep(every)


def start(notify) -> None:
    """Start the tick loop (only on Studio installs; set NEESMO_STUDIO_TICK=0 to turn it off)."""
    global _notify, _loop
    _notify = notify
    _loop = asyncio.get_running_loop()
    if os.environ.get("NEESMO_STUDIO_TICK", "1") != "0":
        _loop.create_task(_loop_forever(int(os.environ.get("NEESMO_STUDIO_TICK_S", 300))))
