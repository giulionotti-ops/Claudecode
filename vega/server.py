"""Neesmo: a voice assistant HUD. Claude thinks, Microsoft neural voices (edge-tts) speak, VoiceStudio listens.

Run:  uv run --with-requirements requirements.txt uvicorn server:app --port 8080
"""
from urllib.parse import quote
import asyncio
import os
from pathlib import Path

import httpx
import datetime
import itertools
import json
import re
import secrets
import shutil
import subprocess
import sys
import time

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, ResultMessage, StreamEvent, TextBlock,
                              create_sdk_mcp_server, tool)
from fastapi import FastAPI, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import agent_chat
import dash_scripts
import agents
import approval_policy
import extensions
import auth
import license
import notes
import push
import dash
from studio import routes as studio_routes, channel as studio_channel, state as studio_state
from studio import stage as studio_stage, tick

VS_URL = os.environ.get("VOICESTUDIO_URL", "http://localhost:3900").rstrip("/")
VS_KEY = os.environ.get("VOICESTUDIO_API_KEY", "")
DEFAULT_VOICE = os.environ.get("VEGA_VOICE", "en-US-AndrewNeural")  # edge-tts neural voice (free, no key)
MODEL = os.environ.get("VEGA_MODEL", "claude-opus-5-5")
# Optional: run Neesmo's chat through a local OmniRoute gateway (free models) instead of the Claude login.
# VEGA_BASE_URL=http://127.0.0.1:20128  VEGA_MODEL=neesmo-free  key read from VEGA_GATEWAY_KEY_FILE.
BASE_URL = os.environ.get("VEGA_BASE_URL", "")
GATEWAY_KEY_FILE = os.environ.get("VEGA_GATEWAY_KEY_FILE", str(Path.home() / ".config" / "omniroute" / "api.key"))


def _gateway_env() -> dict:
    """Env for the Claude CLI subprocess when a gateway is configured; empty means the normal Claude login."""
    if not BASE_URL:
        return {}
    key = Path(GATEWAY_KEY_FILE).read_text().strip()
    return {"ANTHROPIC_BASE_URL": BASE_URL, "ANTHROPIC_API_KEY": key,
            "ANTHROPIC_DEFAULT_HAIKU_MODEL": MODEL, "ANTHROPIC_SMALL_FAST_MODEL": MODEL,
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
agent_chat.RELAY_ENV = _gateway_env
if BASE_URL:
    os.environ.setdefault("NEESMO_RELAY_MODEL", MODEL)
HERE = Path(__file__).parent
UPLOADER = HERE.parent / "shorts" / "uploader"   # its token.json is the channel login
JOB_LOGS = Path.home() / "neesmo-jobs"

SYSTEM_PROMPT = agents.PRIVATE.get("prompt", "")   # the owner's own install only; a product copy builds its prompt from the agents

def _channel_stats() -> dict:
    """Read-only snapshot of the channel signed in through the uploader."""
    sys.path.insert(0, str(UPLOADER))
    from upload import credentials  # noqa: E402  (reuses the uploader's login and token refresh)
    from googleapiclient.discovery import build
    creds = credentials()
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ch = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in
           yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=10).execute().get("items", [])]
    vids = yt.videos().list(part="snippet,statistics,status", id=",".join(ids)).execute().get("items", []) if ids else []
    end = datetime.date.today(); start = end - datetime.timedelta(days=28)
    yta = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    rep = yta.reports().query(ids="channel==MINE", startDate=str(start), endDate=str(end),
                              metrics="views,estimatedMinutesWatched,averageViewPercentage,subscribersGained").execute()
    last28 = dict(zip([h["name"] for h in rep.get("columnHeaders", [])], (rep.get("rows") or [[0, 0, 0, 0]])[0]))
    return {
        "channel": ch["snippet"]["title"], "subscribers": ch["statistics"].get("subscriberCount"),
        "total_views": ch["statistics"].get("viewCount"), "videos": ch["statistics"].get("videoCount"),
        "last_28_days": last28,
        "latest_videos": [{"title": v["snippet"]["title"], "views": v["statistics"].get("viewCount", "0"),
                           "likes": v["statistics"].get("likeCount", "0"), "status": v["status"]["privacyStatus"],
                           "publish_at": v["status"].get("publishAt")} for v in vids],
    }


@tool("channel_stats", "The owner's YouTube channel: subscribers, views, last 28 days analytics and the latest videos", {})
async def channel_stats(_args):
    try:
        data = await _cached_stats()  # same 10-minute copy as the side cards: no YouTube call per question
    except (Exception, SystemExit) as e:  # missing token (uploader exits), expired login, API error: tell the model instead of crashing the chat
        return {"content": [{"type": "text", "text": f"Could not read the channel: {e}"}], "is_error": True}
    return {"content": [{"type": "text", "text": json.dumps(data)}]}




def system_prompt() -> str:
    """Private install (no agents.json): the original prompt. Product install: built from the configured agents."""
    if not agents.configured() and SYSTEM_PROMPT:
        return SYSTEM_PROMPT
    items = [a for a in agents.load()]
    roster = "; ".join(f"{a['id']} = {a['name']} ({a.get('role') or 'general'})" for a in items)
    yt = ("For questions about the owner's YouTube channel, call the channel_stats tool and answer from its numbers only. "
          if (UPLOADER / "token.json").exists() else "")
    return (
        "You are Neesmo, a calm, witty assistant speaking through a voice interface. "
        "Your replies are read aloud, so answer in one to three short spoken sentences: no markdown, lists, code, emoji or URLs. "
        + yt
        + (f"The owner has dedicated agents, each with its own folder: {roster}. " if items
           else "No agents are set up yet; if asked for one, say it can be added in Settings, Agents. ")
        +
        "To give one a job, call run_channel with its id and a clear, complete instruction; it works in the background "
        "and finishes the job on its own. Use channel_jobs when asked how jobs are going. "
        "Before starting anything that changes, uploads or deletes something, repeat the task back in one sentence and wait for a yes."
        + studio_prompt()
    )


def studio_prompt() -> str:
    if not studio_state.STATE.exists():
        return ""
    s = studio_state.load()
    where = {"youtube": "YouTube channel", "instagram": "Instagram account"}.get(s["edition"], "YouTube channel and Instagram account")
    chans = [a["id"] for a in agents.load() if studio_channel.is_channel(a)]
    return (f" You are Neesmo Studio: you help the owner go viral with their {where}"
            + (f" named {s['channel_name']}" if s.get("channel_name") else "") + ". "
            f"When the owner wants Neesmo to run the {where}, confirm in one sentence, then call create_channel_agent "
            "with a name and a short brief of what they asked; it appears as a card that runs everything by itself. "
            + (f"Channel agents: {', '.join(chans)}. For instructions to one use channel_request, for how it is going use channel_status. "
               if chans else "")
            + "Now and then suggest that the owner sends you images they like, as inspiration for the art and videos.")


_jobs: dict[int, dict] = {}
_job_ids = itertools.count(1)


@tool("run_channel", "Start a background Claude Code agent in one of the server's project folders to do a task",
      {"channel": str, "task": str})
async def run_channel(args):
    aid = str(args.get("channel", "")).lower()
    folder = agents.folders().get(aid)
    task = str(args.get("task", "")).strip()
    if not folder or not task:
        return {"content": [{"type": "text", "text": f"Need a task and one of: {', '.join(agents.folders())}"}], "is_error": True}
    brief = ["--append-system-prompt", agents.instructions(agents._get(aid))] if agents.configured() else []
    claude = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    JOB_LOGS.mkdir(exist_ok=True)
    jid = next(_job_ids)
    log = JOB_LOGS / f"{jid}-{args['channel']}.log"
    with open(log, "wb") as out:  # the child keeps its own copy of the file handle
        proc = await asyncio.create_subprocess_exec(claude, "-p", task, "--permission-mode", "auto", *brief,
                                                    cwd=folder, stdout=out, stderr=asyncio.subprocess.STDOUT)
    _jobs[jid] = {"channel": args["channel"], "task": task, "proc": proc, "log": log,
                  "started": datetime.datetime.now().strftime("%H:%M")}
    asyncio.create_task(_watch_job(jid))
    return {"content": [{"type": "text", "text": f"Job {jid} started in {args['channel']}."}]}


async def _watch_job(jid: int) -> None:
    """Push a notification when a background job ends."""
    j = _jobs[jid]
    code = await j["proc"].wait()
    await _notify(f"Job {jid} ({j['channel']}) " + ("finished" if code == 0 else f"failed (exit {code})"),
                  j["task"][:150], tag=f"job-{jid}")


async def _notify(title: str, body: str, tag: str | None = None, kind: str = "info", **extra) -> dict:
    """Record in the notification history, then push to every subscribed device."""
    item = await asyncio.to_thread(notes.add, kind, title, body, **extra)
    try:
        if studio_routes.push_allowed(kind):  # System setting: notifications for videos and important things only
            await asyncio.to_thread(push.send, title, body, tag, f"/?n={item['id']}")
    except Exception as e:  # never let a push problem break a reply or a job
        print(f"push error: {e}", flush=True)
    return item


@tool("create_channel_agent", "Create a channel agent: a home-screen card that runs the owner's whole channel or account "
      "(ideas, hooks, scripts, videos, checks, posting, analysis) on its own", {"name": str, "brief": str})
async def create_channel_agent(args):
    brief = str(args.get("brief", "")).strip()
    if not brief:
        return {"content": [{"type": "text", "text": "Need a short brief: what the channel is about."}], "is_error": True}
    try:
        a = await asyncio.to_thread(studio_routes.create_channel, str(args.get("name", "")), brief)
    except ValueError as e:
        return {"content": [{"type": "text", "text": str(e)}], "is_error": True}
    left = studio_state.warmup_left(a["id"])
    when = ("It starts making videos now." if studio_state.warmup_done(a["id"]) else
            f"It starts making videos when the warm-up is over ({left if left is not None else studio_state.WARMUP_DAYS} days).")
    return {"content": [{"type": "text", "text": f"Created the {a['name']} agent (id {a['id']}). {when}"}]}


@tool("channel_request", "Give a channel agent an instruction for its next videos (beats its usual style)",
      {"channel": str, "request": str})
async def channel_request(args):
    aid = str(args.get("channel", "")).lower()
    a = next((x for x in agents.load() if x["id"] == aid and studio_channel.is_channel(x)), None)
    if not a or not str(args.get("request", "")).strip():
        return {"content": [{"type": "text", "text": "Need a channel agent id and a request."}], "is_error": True}
    await asyncio.to_thread(studio_channel.add_request, aid, str(args["request"]))
    return {"content": [{"type": "text", "text": f"{a['name']} will do that from its next video."}]}


@tool("channel_status", "What a channel agent is doing: videos made, waiting for review, scheduled, latest events",
      {"channel": str})
async def channel_status(args):
    aid = str(args.get("channel", "")).lower()
    if not any(x["id"] == aid and studio_channel.is_channel(x) for x in agents.load()):
        return {"content": [{"type": "text", "text": "No such channel agent."}], "is_error": True}
    s = await asyncio.to_thread(studio_channel.summary, aid)
    slim = {"counts": s["counts"], "running": s["running"], "in_trial": s["in_trial"],
            "videos": [{k: v.get(k) for k in ("id", "status", "title", "publish_at", "score")} for v in s["videos"][-5:]],
            "events": [e["text"] for e in s["events"][-8:]]}
    return {"content": [{"type": "text", "text": json.dumps(slim)}]}


@tool("channel_jobs", "Status and latest output of the background jobs started with run_channel", {})
async def channel_jobs(_args):
    rows = []
    for jid, j in _jobs.items():
        code = j["proc"].returncode
        state = "running" if code is None else ("done" if code == 0 else f"failed (exit {code})")
        tail = j["log"].read_text(errors="replace")[-600:] if j["log"].exists() else ""
        rows.append({"job": jid, "channel": j["channel"], "started": j["started"], "state": state,
                     "task": j["task"][:200], "latest_output": tail})
    return {"content": [{"type": "text", "text": json.dumps(rows) if rows else "No jobs yet."}]}


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)   # no public API map in production
app.include_router(studio_routes.router)


@app.on_event("startup")
async def _studio_start():
    studio_routes.start(_notify)
notes.hook_token()  # create the hook's secret at start, so approval_hook.py can read it
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.middleware("http")
async def fresh_app_code(request: Request, call_next):
    """Phones (iOS home-screen app) keep old JS/CSS for days without this; no-cache = ask each time (ETag, cheap)."""
    r = await call_next(request)
    p = request.url.path
    if p == "/" or p.endswith((".js", ".css", ".html", ".mjs")):
        r.headers["Cache-Control"] = "no-cache"
    return r

# Cross-origin: locked to same-origin unless NEESMO_ORIGIN lists the site's own domain(s) (set this with your domain).
_ORIGINS = [o.strip() for o in os.environ.get("NEESMO_ORIGIN", "").split(",") if o.strip()]
if _ORIGINS:
    from fastapi.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware, allow_origins=_ORIGINS, allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])

# ── login (product mode: NEESMO_AUTH=1) ──
PUBLIC = {"/welcome", "/login", "/api/login", "/api/setup", "/api/auth/state", "/manifest.webmanifest", "/sw.js"}

# ── per-IP rate limit (in memory; resets on restart) — stops a runaway or abusive client burning tokens/money ──
import collections as _collections
import time as _time
_RL: dict = _collections.defaultdict(list)
RL_WINDOW = 60.0
RL_API = int(os.environ.get("NEESMO_RL_API", "300"))    # general /api/* calls per IP per minute (lenient for a human)
RL_PAID = int(os.environ.get("NEESMO_RL_PAID", "40"))   # chat/speak/transcribe/upload per IP per minute (these cost money)


TRUST_PROXY = os.environ.get("NEESMO_TRUST_PROXY") == "1"   # set to 1 only when behind Caddy/Cloudflare


def _client_ip(request: Request) -> str:
    # Default (direct / localhost): trust only the socket peer — X-Forwarded-* is client-spoofable,
    # so trusting it would let anyone slip the rate limit by rotating the header.
    if TRUST_PROXY:
        cf = request.headers.get("cf-connecting-ip", "").strip()
        if cf:
            return cf                                   # Cloudflare's verified client IP
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            return xff.split(",")[-1].strip()           # nearest trusted proxy's hop, not the client's forged first entry
    return request.client.host if request.client else "?"


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    p = request.url.path
    if p.startswith("/api/") and p not in PUBLIC:
        paid = bool(_PAID.match(p))
        limit = RL_PAID if paid else RL_API
        key = (_client_ip(request), paid)
        now = _time.monotonic()
        hits = _RL[key]
        cut = 0
        while cut < len(hits) and hits[cut] <= now - RL_WINDOW:
            cut += 1
        if cut:
            del hits[:cut]
        if len(hits) >= limit:
            return JSONResponse({"detail": "Too many requests, slow down."}, status_code=429,
                                headers={"Retry-After": "30"})
        hits.append(now)
        if len(_RL) > 10000:                 # bound memory: drop empty buckets if the map grows unexpectedly
            for k in [k for k, v in _RL.items() if not v]:
                _RL.pop(k, None)
    return await call_next(request)


_PAID = re.compile(r"^/+api/+(chat|speak|transcribe|upload|agents/+[^/]+/+chat(/+key)?)/*$")


@app.middleware("http")
async def safe_headers(request: Request, call_next):
    """No framing by other sites (clickjacking), no content sniffing, no address leaks to linked pages."""
    r = await call_next(request)
    r.headers.setdefault("X-Frame-Options", "DENY")
    r.headers.setdefault("X-Content-Type-Options", "nosniff")
    r.headers.setdefault("Referrer-Policy", "same-origin")
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https":
        r.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return r


_LOCAL_HOST = re.compile(r"^(localhost|[^.]+|[0-9.]+|\[[0-9a-f:]+\]|.+\.ts\.net|.+\.local)$")
_HOSTS = {h.strip().lower() for h in os.environ.get("NEESMO_HOSTS", "").split(",") if h.strip()}


@app.middleware("http")
async def local_names_only(request: Request, call_next):
    """With login off, answer only to an address, a local name or a private-network name, so a web page elsewhere
    cannot reach this server through the browser by pointing its own domain at it. Other names go in NEESMO_HOSTS."""
    if not auth.ENABLED:
        host = re.sub(r":\d+$", "", request.headers.get("host", "").lower())
        if host and host not in _HOSTS and not _LOCAL_HOST.match(host):
            return JSONResponse({"detail": "this name is not allowed; add it to NEESMO_HOSTS"}, status_code=403)
    return await call_next(request)


@app.middleware("http")
async def require_license(request: Request, call_next):
    """A product copy with no working key keeps its settings, license and guide pages, but stops doing work."""
    if license.PRODUCT and request.method == "POST" and _PAID.match(request.url.path) \
            and not await asyncio.to_thread(license.allowed):
        return JSONResponse({"detail": "Neesmo needs a license key. Add yours in Settings → License."}, status_code=402)
    return await call_next(request)


_HOOK_PATH = re.compile(r"^/api/(approvals|reviews)(/\d+(/expire)?)?$")
_DECIDE_PATH = re.compile(r"^/api/approvals/\d+$")


@app.middleware("http")
async def require_login(request: Request, call_next):
    if not auth.ENABLED or request.method == "OPTIONS" or request.url.path in PUBLIC \
            or request.url.path.startswith("/static/"):
        return await call_next(request)
    hook = request.headers.get("x-neesmo-hook")
    if hook and secrets.compare_digest(hook.encode(), notes.hook_token().encode()) and _HOOK_PATH.match(request.url.path) \
            and not (request.method == "POST" and _DECIDE_PATH.match(request.url.path)):
        return await call_next(request)  # local hooks: only ask, check and expire; never answer their own request
    dev = auth.device_for(request.cookies.get(auth.COOKIE))
    if dev is None:
        if request.url.path.startswith("/api/"):
            return JSONResponse({"detail": "login required"}, status_code=401)
        return RedirectResponse("/login")
    request.state.device = dev
    return await call_next(request)


# Added last, so it runs first: a cross-site write is refused before login, license or rate limits look at it.
_UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def same_site_writes(request: Request, call_next):
    """CSRF guard: a page on another site must not be able to make this server act (upload, chat, approve...)
    by posting a form or fetch to it, even with login off. Browsers always send Origin on such requests;
    local hooks and scripts send none and pass. Allowed: this server's own name and NEESMO_ORIGIN."""
    if request.method in _UNSAFE:
        origin = request.headers.get("origin")
        site = request.headers.get("sec-fetch-site", "")
        if origin is not None:
            o = origin.lower().rstrip("/")
            own = re.sub(r":\d+$", "", request.headers.get("host", "").lower())
            o_host = re.sub(r":\d+$", "", re.sub(r"^[a-z]+://", "", o))
            if o_host != own and o not in {x.lower().rstrip("/") for x in _ORIGINS}:
                return JSONResponse({"detail": "cross-site request blocked"}, status_code=403)
        elif site == "cross-site":
            return JSONResponse({"detail": "cross-site request blocked"}, status_code=403)
    return await call_next(request)


if auth.ENABLED and not auth.has_password():
    print(f"\n  Neesmo setup code: {auth.SETUP_CODE}  (open Neesmo and enter it to set your password)\n", flush=True)


class LoginIn(BaseModel):
    password: str
    device: str = ""
    code: str = ""


def _with_cookie(request: Request, tok: str) -> JSONResponse:
    r = JSONResponse({"ok": True})
    r.set_cookie(auth.COOKIE, tok, max_age=auth.DEVICE_DAYS * 86400, httponly=True, samesite="lax",
                 secure=request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https")
    return r


@app.get("/login")
def login_page():
    return FileResponse(HERE / "login.html")


@app.get("/api/auth/state")
def auth_state(request: Request):
    return {"enabled": auth.ENABLED, "setup": auth.ENABLED and not auth.has_password(),
            "signed_in": auth.device_for(request.cookies.get(auth.COOKIE)) is not None}


@app.post("/api/setup")
def auth_setup(body: LoginIn, request: Request):
    try:
        return _with_cookie(request, auth.setup(body.code, body.password, body.device))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/login")
async def auth_login(body: LoginIn, request: Request):
    ip = _client_ip(request)   # real client behind a trusted proxy, so one bad guesser can't lock everyone out
    try:
        return _with_cookie(request, await asyncio.to_thread(auth.login, ip, body.password, body.device))
    except PermissionError as e:
        raise HTTPException(429, str(e))
    except ValueError as e:
        if auth.limited(ip):   # the 5th wrong password in 10 minutes: tell the owner
            await _notify("Login blocked", f"5 wrong passwords in a row from {ip}. Blocked for 10 minutes.",
                          tag="login-blocked", kind="important")
        raise HTTPException(401, str(e))


class LicenseIn(BaseModel):
    key: str


@app.get("/api/license")
def license_get():
    return {**license.status(), "buy": license.BUY_URL}


@app.post("/api/license")
def license_set(body: LicenseIn):
    try:
        return license.activate(body.key)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.delete("/api/license")
def license_del():
    return license.remove()


@app.get("/guide")
def guide():
    return FileResponse(Path(__file__).parent / "static" / "guide.html")


@app.get("/graph")
def graph_page():
    """3D map of Neesmo's code: files, functions and who calls whom (from graphify)."""
    return FileResponse(HERE / "static" / "robot" / "graph.html")


@app.get("/api/graph")
def graph_data():
    return FileResponse(HERE / "private" / "graph.json")


@app.get("/welcome")
def welcome():
    return FileResponse(Path(__file__).parent / "static" / "landing.html")


@app.get("/api/devices")
def devices_list(request: Request):
    return {"enabled": auth.ENABLED, "devices": auth.devices(getattr(request.state, "device", None)) if auth.ENABLED else []}


@app.delete("/api/devices/{dev_id}")
def devices_forget(dev_id: str):
    return {"removed": auth.forget(dev_id)}


@app.post("/api/logout")
def auth_logout(request: Request):
    dev = getattr(request.state, "device", None)
    if dev:
        auth.forget(dev["id"])
    r = JSONResponse({"ok": True}); r.delete_cookie(auth.COOKIE)
    return r


class PasswordIn(BaseModel):
    old: str
    new: str


@app.post("/api/password")
def auth_password(body: PasswordIn, request: Request):
    try:
        dev = auth.device_for(request.cookies.get(auth.COOKIE))
        auth.change_password(body.old, body.new, dev and dev["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}
_client: ClaudeSDKClient | None = None
_lock = asyncio.Lock()  # one conversation, one turn at a time

# One reader drains the Claude session for its whole life. While /api/chat waits, messages go to that
# turn; otherwise they are turns the session ran on its own (a project session's SendMessage reply
# arriving), which become an inbox entry and a push notification.
_turn: asyncio.Queue | None = None
_side_parts: list[str] = []
_side_active = asyncio.Event()  # set while an unprompted turn is in progress
_inbox: list[dict] = []
_inbox_ids = itertools.count(1)


async def _pump(client: ClaudeSDKClient) -> None:
    global _client
    try:
        async for m in client.receive_messages():
            if _turn is not None:
                await _turn.put(m)
                continue
            if isinstance(m, ResultMessage):
                text = " ".join(_side_parts).strip()
                _side_parts.clear(); _side_active.clear()
                if text:
                    _inbox.append({"id": next(_inbox_ids), "text": text, "at": datetime.datetime.now().strftime("%H:%M")})
                    del _inbox[:-50]
                    await _notify("Neesmo", text, tag="reply", kind="reply")
            else:
                _side_active.set()
                if isinstance(m, AssistantMessage):
                    _side_parts.extend(b.text for b in m.content if isinstance(b, TextBlock))
    except Exception as e:
        print(f"session reader stopped: {e}", flush=True)
    finally:
        mine = _client is client or _client is None   # a newer client owns the current turn: leave it alone
        if _client is client:  # reconnect on the next chat
            _client = None
        if mine and _turn is not None:
            await _turn.put(None)


def _vs_headers() -> dict:
    return {"Authorization": f"Bearer {VS_KEY}"} if VS_KEY else {}


async def _vs(method: str, path: str, **kw) -> httpx.Response:
    try:
        async with httpx.AsyncClient(timeout=300) as c:
            r = await c.request(method, VS_URL + path, headers=_vs_headers(), **kw)
    except httpx.HTTPError as e:
        raise HTTPException(503, f"VoiceStudio is not reachable at {VS_URL} ({type(e).__name__})")
    if r.status_code >= 400:
        try:
            msg = r.json().get("error", {}).get("message") or r.text
        except ValueError:
            msg = r.text
        raise HTTPException(r.status_code, f"VoiceStudio: {msg[:300]}")
    return r


VOICES = [("en-US-AndrewNeural", "Andrew · warm male"), ("en-US-BrianNeural", "Brian · casual male"),
          ("en-US-ChristopherNeural", "Christopher · deep male"), ("en-GB-RyanNeural", "Ryan · British male"),
          ("en-US-AvaNeural", "Ava · warm female"), ("en-US-EmmaNeural", "Emma · bright female"),
          ("en-US-JennyNeural", "Jenny · friendly female"), ("en-GB-SoniaNeural", "Sonia · British female")]


class ChatIn(BaseModel):
    text: str
    typed: bool = False          # sent from the chat screen, not by voice: replies may be longer and use markdown
    files: list[str] = []        # paths returned by /api/upload


class SpeakIn(BaseModel):
    text: str = Field(max_length=4000)
    voice: str | None = None
    lang: str | None = None      # e.g. "it-IT": said by a neural voice of that language instead


@app.get("/")
def index():
    return FileResponse(HERE / "index.html")


_stats_cache: dict = {"at": 0.0, "data": None}
_last_chat = [0.0]
IDLE_RESET_S = float(os.environ.get("VEGA_IDLE_RESET_S", 2 * 3600))


async def _cached_stats() -> dict:
    """Channel snapshot, cached 10 minutes to spare the YouTube quota (side cards and the stats tool share it)."""
    loop = asyncio.get_running_loop()
    if _stats_cache["data"] is None or loop.time() - _stats_cache["at"] > 600:
        _stats_cache["data"] = await asyncio.to_thread(_channel_stats)
        _stats_cache["at"] = loop.time()
    return _stats_cache["data"]


@app.get("/api/stats")
async def stats():
    try:
        return await _cached_stats()
    except (Exception, SystemExit) as e:
        raise HTTPException(503, f"Could not read the channel: {e}")


@app.get("/api/agents")
async def agents_overview():
    """One card per server agent: name, status, last activity, latest reply."""
    return {"agents": await asyncio.to_thread(agents.overview)}


@app.get("/api/agents-config")
def agents_config():
    return {"configured": agents.configured(), "agents": agents.load(), "colors": agents.COLORS,
            "default_instructions": {a["id"]: agents.instructions({**a, "instructions": ""}) for a in agents.load()}}


class AgentOrder(BaseModel):
    ids: list[str]


@app.post("/api/agents/order")
def agents_order(body: AgentOrder):
    return {"order": agents.set_order(body.ids[:32])}


class WelcomeIn(BaseModel):
    wel: bool = True
    welName: str = Field("", max_length=30)
    welText: str = Field("", max_length=160)
    welVoice: bool = False
    welLang: str = Field("en", max_length=5)
    appLang: str = Field("en", max_length=5)


WELCOME = agents.NEESMO_DIR / "welcome.json"   # the greeting is the same on every device


@app.get("/api/welcome")
def welcome_get():
    try:
        return WelcomeIn(**json.loads(WELCOME.read_text())).model_dump(exclude_unset=True)
    except (OSError, ValueError):
        return {}


@app.put("/api/welcome")
def welcome_put(body: WelcomeIn):
    WELCOME.parent.mkdir(parents=True, exist_ok=True)
    WELCOME.write_text(json.dumps(body.model_dump()))
    return body.model_dump()


@app.get("/api/extensions")
async def extensions_list():
    sk, pl = await asyncio.gather(asyncio.to_thread(extensions.skills), asyncio.to_thread(extensions.plugins))
    return {"skills": sk, "plugins": pl, "skills_dir": str(extensions.SKILLS)}


class Toggle(BaseModel):
    on: bool


@app.post("/api/skills/{name}")
async def skill_toggle(name: str, body: Toggle):
    try:
        await asyncio.to_thread(extensions.set_skill, name, body.on)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except (ValueError, OSError) as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.post("/api/plugins/{pid}")
async def plugin_toggle(pid: str, body: Toggle):
    try:
        await asyncio.to_thread(extensions.set_plugin, pid, body.on)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        raise HTTPException(502, str(e))
    return {"ok": True}


def _agent_text(a: dict) -> str:
    return " ".join(str(a.get(k) or "") for k in ("name", "role", "instructions"))


@app.get("/api/agents/{aid}/plugins")
async def agent_plugins(aid: str):
    a = _agent_or_404(aid)
    return await asyncio.to_thread(extensions.agent_plugins, Path(a["folder"]), _agent_text(a))


@app.post("/api/agents/{aid}/plugins/{pid}")
async def agent_plugin_toggle(aid: str, pid: str, body: Toggle):
    a = _agent_or_404(aid)
    try:
        await asyncio.to_thread(extensions.set_agent_plugin, Path(a["folder"]), _agent_text(a), pid, body.on)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        raise HTTPException(502, str(e))
    return {"ok": True}


@app.get("/api/notices")
def notices_list():
    return {"sections": extensions.notices()}


@app.put("/api/agents-config")
async def agents_config_save(items: list[dict]):
    global _client
    try:
        saved = agents.save(items)
    except ValueError as e:
        raise HTTPException(400, str(e))
    old, _client = _client, None  # next chat starts with the new roster in its prompt
    if old is not None:
        asyncio.create_task(old.disconnect())
    return {"agents": saved}


@app.get("/api/agents/{aid}")
async def agent_report(aid: str):
    rep = await asyncio.to_thread(agents.report, aid)
    if rep is None:
        raise HTTPException(404, "unknown agent")
    return rep


class AgentMsg(BaseModel):
    text: str = ""
    files: list[str] = []


def _agent_or_404(aid: str) -> dict:
    a = next((x for x in agents.load() if x["id"] == aid), None)
    if a is None or aid not in agents.folders():
        raise HTTPException(404, "no such agent")
    return a


@app.post("/api/agents/{aid}/chat")
async def agent_send(aid: str, body: AgentMsg):
    """A message for this agent's own conversation; it answers in the background (poll the GET)."""
    a = _agent_or_404(aid)
    files = [f for f in body.files if Path(f).resolve().is_relative_to(UPLOADS.resolve()) and Path(f).is_file()]
    text = body.text.strip()
    if files:
        text += "\n\nAttached files (read them from these paths):\n" + "\n".join(files)
    if not text:
        raise HTTPException(400, "empty message")

    async def done(reply: str):
        await _notify(f"{a['name']} replied", reply[:150], tag=f"agent-{aid}", kind="reply")
    try:
        await agent_chat.send(aid, a["name"], text, done)
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return await asyncio.to_thread(agent_chat.thread, aid)


@app.get("/api/agents/{aid}/chat")
def agent_thread(aid: str):
    _agent_or_404(aid)
    d = agent_chat.thread(aid)
    # what the owner answered on this agent's review requests belongs in its chat too
    first = d["messages"][0].get("ts", 0) if d["messages"] else 0
    for n in notes.history():
        if n.get("agent") == aid and n.get("kind") == "review" and n.get("decided_ts", 0) > first and n.get("status") in ("approved", "changes asked") \
                and not (n.get("in_chat") and any(m["who"] == "you" and m["text"] == _review_line(n) for m in d["messages"])):
            d["messages"].append({"who": "you", "text": _review_line(n), "at": datetime.datetime.fromtimestamp(n["decided_ts"]).strftime("%H:%M"),
                                  "ts": n["decided_ts"]})
    d["messages"].sort(key=lambda m: m.get("ts", 0))
    return d


@app.get("/api/agents/{aid}/chat/media")
def agent_media(aid: str, p: str):
    """A video, audio or image file named in this agent's chat; only from the agent's folder or Neesmo's uploads."""
    _agent_or_404(aid)
    path = agent_chat.media_path(agents.folders()[aid], p)
    if path is None:
        raise HTTPException(404, "no such file")
    return FileResponse(path)


def _video_extra(aid: str, a: dict, vids: list[dict]) -> list[dict]:
    """Add what the queue knows (planned upload time, platform, numbers) and the owner's script verdict."""
    root = agents.folders()[aid]
    q = {x["id"]: x for x in studio_channel.queue(aid)} if studio_channel.is_channel(a) else {}
    rows = {}
    if q:
        rows = {str(r.get("id")): r for r in studio_channel.read_json(studio_channel.paths(aid)["stats"], {}).get("videos", [])}
    out = []
    for v in vids:
        v = dict(v)
        qi = q.get(v["id"], {})
        if qi.get("status"):
            v["status"] = qi["status"]   # live from the queue: the project list is cached 30 s, the status must not lag
        v["publish_at"] = qi.get("publish_at") or ""
        v["platforms"] = sorted((qi.get("platform_ids") or {}).keys())
        v["stats"] = {k: (rows.get(v["id"]) or {}).get(k) for k in ("views", "likes", "comments", "shares", "subs")} if rows.get(v["id"]) else None
        sp = v.get("script_path")
        v["verdict"] = dash_scripts.verdict((root / sp).parent) if sp else {}
        v["pipeline"] = _pipeline_view(aid, root, qi) if qi else None
        v["thumb"] = _video_thumb(aid, root, v, qi)
        out.append(v)
    return out


def _video_thumb(aid: str, root: Path, v: dict, qi: dict) -> str:
    """A picture for the video card: its first frame, else the draft or blockout sheet, else a shot still. Empty if none."""
    rel = v.get("poster") or (v.get("frames") or [None])[0]
    if not rel and qi.get("dir"):
        d = Path(qi["dir"])
        for pat in ("draft/draft_sheet.*", "draft/blockout_sheet.*", "draft/*sheet*.*", "shots/*.*", "refs/*.*"):
            hit = next((f for f in sorted(d.glob(pat)) if f.is_file() and f.suffix.lower() in dash.IMG), None)
            if hit:
                try:
                    rel = str(hit.resolve().relative_to(Path(root).resolve()))
                except ValueError:
                    rel = None
                break
    return f"/api/agents/{aid}/file?p={quote(rel)}" if rel else ""


def _pipeline_view(aid: str, root: Path, qi: dict) -> dict | None:
    """Where this video is in script > blockout > draft > HD, and what the owner can answer now."""
    sj = studio_stage.read(Path(qi["dir"])) if qi.get("dir") else None
    if not sj:
        return None
    media = []
    for m in qi.get("stage_media") or []:
        try:
            if Path(m).is_file():
                media.append({"url": f"/api/agents/{aid}/file?p=" + str(Path(m).resolve().relative_to(Path(root).resolve())),
                              "video": m.endswith(".mp4")})
        except ValueError:
            pass
    waiting = qi.get("status") == "stage_review" and sj.get("state") == "review"
    vd, prev = Path(qi["dir"]), None
    made = set(sj.get("done") or []) | ({sj.get("current")} if sj.get("state") in ("review", "done") else set())
    for f, st in (("video.mp4", "final"), ("draft/draft.mp4", "draft"), ("draft/blockout.mp4", "blockout")):   # newest step that has a playable file
        if st not in made:   # a step not made for this script version (e.g. after a rewrite) shows the placeholder
            continue
        try:
            if (vd / f).is_file() and (vd / f).stat().st_size > 1000:
                prev = f"/api/agents/{aid}/file?p=" + str((vd / f).resolve().relative_to(Path(root).resolve())); break
        except ValueError:
            pass
    return {"preview": prev, "rejected": qi.get("status") == "rejected", "order": sj["order"], "labels": [studio_stage.LABEL[x] for x in sj["order"]], "current": sj["current"], "state": sj["state"],
            "done": sj.get("done", []), "waiting": waiting, "ask": _short_ask(qi.get("summary") or "") if waiting else "", "media": media if waiting else []}


def _short_ask(t: str) -> str:
    """Owner: the step card says only "Neesmo wrote the script." (older summaries carried the title and a question)."""
    return t.split(' for "')[0].rstrip(". ") + "." if t.startswith("Neesmo ") and ' for "' in t else t


class StepIn(BaseModel):
    decision: str   # approve | reject
    note: str = ""


@app.post("/api/agents/{aid}/videos/{vid}/delete")
async def video_delete(aid: str, vid: str):
    """Remove a rejected video from the lists. Its folder is moved to videos/.trash, never hard-deleted."""
    import shutil, time as _t
    a = _agent_or_404(aid)
    if not studio_channel.is_channel(a):
        raise HTTPException(400, "bad request")
    q = studio_channel.queue(aid)
    v = next((x for x in q if x["id"] == vid), None)
    if not v or v.get("status") != "rejected":
        raise HTTPException(409, "Only rejected videos can be deleted.")
    vdir = Path(v["dir"]) if v.get("dir") else None
    if vdir and vdir.is_dir():
        trash = vdir.parent / ".trash"
        trash.mkdir(exist_ok=True)
        shutil.move(str(vdir), str(trash / f"{vdir.name}-{int(_t.time())}"))
    studio_channel.save_queue(aid, [x for x in q if x["id"] != vid])
    studio_channel.event(aid, "deleted", f"You deleted rejected video {vid}", video=vid)
    dash._cache.pop(aid, None)
    return {"ok": True}


@app.post("/api/agents/{aid}/videos/{vid}/reactivate")
async def video_reactivate(aid: str, vid: str):
    """Bring a rejected video back at the stage it was rejected at (the script stage when it was made before kickoff).
    The pipeline gates still decide when work starts: without a finished kickoff it just waits."""
    a = _agent_or_404(aid)
    if not studio_channel.is_channel(a):
        raise HTTPException(400, "bad request")
    v = next((x for x in studio_channel.queue(aid) if x["id"] == vid), None)
    if not v or v.get("status") != "rejected":
        raise HTTPException(409, "This video is not rejected.")
    if not v.get("dir"):
        raise HTTPException(409, "This video has no folder.")
    vdir = Path(v["dir"])
    sj = studio_stage.read(vdir) or studio_stage.init(aid, vdir)
    last = (sj.get("history") or [{}])[-1]
    st = last.get("stage") if last.get("stage") in sj["order"] and "before kickoff" not in (last.get("note") or "") else "script"
    done = [k for k in sj["order"][:sj["order"].index(st)]]
    studio_stage.save(vdir, current=st, state="working", done=done, note="")
    for f in (vdir / "NOT_APPROVED.txt", vdir / "draft" / "NOT_APPROVED.txt"):
        f.unlink(missing_ok=True)
    sp = v.get("script_path")
    if sp and (Path(agents.folders()[aid]) / sp).parent.is_dir():
        vf = dash_scripts.verdict((Path(agents.folders()[aid]) / sp).parent)
        if vf.get("decision") == "reject":
            (Path(agents.folders()[aid]) / sp).parent.joinpath(dash_scripts.VERDICT).unlink(missing_ok=True)
    block = studio_stage.start_block(aid, new=False)
    studio_channel.event(aid, "reactivated", f"You brought video {vid} back at the {studio_stage.LABEL[st]} step", video=vid)
    if block:
        studio_channel.update_video(aid, vid, status="needs_owner", review_sent=None, summary=block)
    else:
        studio_channel.update_video(aid, vid, status="making", review_sent=None, summary="")
        tick.spawn("stage", aid, vid, st, "")
    dash._cache.pop(aid, None)
    return {"ok": True, "stage": st, "blocked": block or ""}


@app.post("/api/agents/{aid}/videos/{vid}/step")
async def video_step(aid: str, vid: str, body: StepIn):
    """Answer the stage a video waits on (same as the request in the inbox): approve = next step, reject = redo with the note."""
    a = _agent_or_404(aid)
    if not studio_channel.is_channel(a) or body.decision not in ("approve", "reject"):
        raise HTTPException(400, "bad request")
    v = next((x for x in studio_channel.queue(aid) if x["id"] == vid), None)
    if not v or v.get("status") != "stage_review":
        raise HTTPException(409, "This video is not waiting for an answer.")
    for item in notes.history():   # close the matching request in the inbox so it is not answered twice
        st = item.get("studio") or {}
        if item["kind"] == "review" and item["status"] == "pending" and st.get("agent") == aid and st.get("video") == vid:
            notes.decide(item["id"], "allow" if body.decision == "approve" else "changes", body.note or ("redo" if body.decision == "reject" else ""))
            break
    await asyncio.to_thread(tick.decide, aid, vid, body.decision, body.note)
    return {"ok": True}


@app.get("/api/agents/{aid}/videos")
def agent_videos(aid: str):
    """The agent's video projects (script, frames, render, stage) for its dashboard."""
    a = _agent_or_404(aid)
    items = studio_channel.queue(aid) if studio_channel.is_channel(a) else None
    return {"videos": _video_extra(aid, a, dash.videos(aid, agents.folders()[aid], items))}


def _script_file(aid: str, vid: str) -> tuple[dict, dict, Path]:
    a = _agent_or_404(aid)
    items = studio_channel.queue(aid) if studio_channel.is_channel(a) else None
    v = next((x for x in dash.videos(aid, agents.folders()[aid], items) if x["id"] == vid), None)
    if v is None or not v.get("script_path"):
        raise HTTPException(404, "no such script")
    f = (agents.folders()[aid] / v["script_path"]).resolve()
    if not f.is_file():
        raise HTTPException(404, "no such script")
    return a, v, f


@app.get("/api/agents/{aid}/scripts/{vid}")
def script_get(aid: str, vid: str):
    a, v, f = _script_file(aid, vid)
    return {**dash_scripts.parse(f, v["title"]), "id": vid, "status": v["status"], "stage": v["stage"],
            "updated": v["updated"], "verdict": dash_scripts.verdict(f.parent)}


class ScriptIn(BaseModel):
    setting: str = ""
    characters: list[str] = []
    story: str = ""
    scenes: list[dict] = []


@app.put("/api/agents/{aid}/scripts/{vid}")
def script_put(aid: str, vid: str, body: ScriptIn):
    a, v, f = _script_file(aid, vid)
    try:
        changed = dash_scripts.save(f, body.model_dump())
    except ValueError as e:
        raise HTTPException(409, f"Could not save the script: {e}")
    dash._cache.pop(aid, None)
    if changed and studio_channel.is_channel(a):
        studio_channel.remember_script(aid, vid, "edited by the owner", "; ".join(changed))
    return script_get(aid, vid)


class ScriptVerdict(BaseModel):
    decision: str
    note: str = ""


@app.post("/api/agents/{aid}/scripts/{vid}/verdict")
def script_verdict(aid: str, vid: str, body: ScriptVerdict):
    """Approve or reject a script in the approval period; the agent learns the channel's taste from it."""
    a, v, f = _script_file(aid, vid)
    if body.decision not in ("approve", "reject"):
        raise HTTPException(400, "approve or reject")
    r = dash_scripts.set_verdict(f.parent, body.decision, body.note)
    dash._cache.pop(aid, None)
    if studio_channel.is_channel(a):
        studio_channel.remember_script(aid, vid, "approved" if body.decision == "approve" else "rejected", body.note)
    return r


class RewriteIn(BaseModel):
    note: str


@app.post("/api/agents/{aid}/scripts/{vid}/rewrite")
def script_rewrite(aid: str, vid: str, body: RewriteIn):
    """The owner asks Neesmo to change the script, at any step: the video goes back to the script stage,
    Neesmo rewrites it with the note, and the later steps are redone after the owner approves the new script."""
    a = _agent_or_404(aid)
    note = body.note.strip()[:2000]
    if not studio_channel.is_channel(a) or not note:
        raise HTTPException(400, "Write what should change.")
    v = next((x for x in studio_channel.queue(aid) if x["id"] == vid), None)
    if not v or not v.get("dir"):
        raise HTTPException(404, "no such video")
    if v.get("platform_ids") or v.get("platform_id") or v.get("status") == "posted":
        raise HTTPException(409, "This video is already posted, so its script can't change.")
    from studio import pipeline as studio_pipeline
    studio_pipeline.stop(aid, vid, "is being rewritten")   # drop the step in progress; it is redone from the new script
    vdir = Path(v["dir"])
    sj = studio_stage.read(vdir) or studio_stage.init(aid, vdir)
    hist = sj.get("history", []) + [{"stage": sj.get("current"), "decision": "rewrite", "note": note,
                                     "at": studio_stage._now()}]
    studio_stage.save(vdir, current="script", state="working", done=[], history=hist, note=note)
    studio_stage.reset_renders(vdir)   # blockout, drafts and renders go: the whole video is remade from the new script
    notes.cancel_video(aid, vid)       # approval requests for the old version are void
    studio_channel.remember_script(aid, vid, "changes asked by the owner", note)
    studio_channel.update_video(aid, vid, status="making", review_sent=None, rewrite_note=note, stage_media=None,
                                stills=None, video=None, poster=None,
                                summary="Rewriting the script with your changes.")
    queued = studio_pipeline.busy(aid)   # busy on another video: the tick starts the rewrite when it is free
    if not queued:
        tick.spawn("rewrite", aid, vid)
    dash._cache.pop(aid, None)
    return {"ok": True, "queued": queued}


@app.delete("/api/agents/{aid}/scripts/{vid}")
def script_delete(aid: str, vid: str):
    a, v, f = _script_file(aid, vid)
    if studio_channel.is_channel(a):
        from studio import pipeline as studio_pipeline
        studio_pipeline.stop(aid, vid)  # else the agent rewrites script.json after the delete
    dash_scripts.remove(f)
    dash._cache.pop(aid, None)
    if studio_channel.is_channel(a):
        studio_channel.remember_script(aid, vid, "deleted by the owner", v["title"][:80])
        if v.get("status") in ("making", "ready_for_review", "stills_review", "stage_review"):
            studio_channel.update_video(aid, vid, status="rejected")
    return {"ok": True}


@app.get("/api/agents/{aid}/videos/{vid}/detail")
def video_detail(aid: str, vid: str):
    """Everything useful about one video before it goes live (or after): script, references, frames, upload text, numbers."""
    a = _agent_or_404(aid)
    root = agents.folders()[aid]
    items = studio_channel.queue(aid) if studio_channel.is_channel(a) else None
    v = next((x for x in _video_extra(aid, a, dash.videos(aid, root, items)) if x["id"] == vid), None)
    if v is None:
        raise HTTPException(404, "no such video")
    out = {**v, "script": None, "refs": [], "upload": {}}
    if v.get("script_path") and (root / v["script_path"]).is_file():
        f = root / v["script_path"]
        out["script"] = dash_scripts.parse(f, v["title"])
        if f.suffix == ".json":
            try:
                d = json.loads(f.read_text())
            except ValueError:
                d = {}
            out["upload"] = {k: d.get(k) for k in ("title", "description", "tags", "pinned", "hook") if d.get(k)}
        rd = f.parent / "refs"
        if rd.is_dir():   # Pinterest finds only, one picture per thing searched, at most 6 (two short rows)
            dirs = sorted((d for d in rd.iterdir() if d.is_dir() and d.name.startswith("pinterest-")), key=lambda d: -d.stat().st_mtime)
            dirs = [d for d in dirs if not any(o != d and d.name.startswith(o.name + "-") for o in dirs)]   # skip "<thing> <style>" twins
            pics = [sorted(p for p in d.iterdir() if p.suffix.lower() in dash.IMG and p.stem != "sheet") for d in dirs]
            pick = [ps[i] for i in range(3) for ps in pics if len(ps) > i]
            out["refs"] = [str(p.relative_to(root)) for p in pick[:6]]
    return out


@app.get("/api/agents/{aid}/file")
def agent_file(aid: str, p: str):
    """A picture, mp4, md or json inside the agent's own folder (the dashboard's frames, renders, scripts)."""
    _agent_or_404(aid)
    f = dash.file_path(agents.folders()[aid], p)
    if f is None:
        raise HTTPException(404, "no such file")
    return FileResponse(f)


class AgentKey(BaseModel):
    key: str


@app.post("/api/agents/{aid}/chat/key")
def agent_key(aid: str, body: AgentKey):
    """Answer a numbered question on the session's screen (1-9) or press Esc."""
    _agent_or_404(aid)
    try:
        agent_chat.key(aid, body.key)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return {"ok": True}


@app.post("/api/agents/{aid}/chat/stop")
def agent_stop(aid: str):
    _agent_or_404(aid)
    return {"stopped": agent_chat.stop(aid)}


@app.post("/api/agents/{aid}/chat/reset")
def agent_reset(aid: str):
    a = _agent_or_404(aid)
    try:
        agent_chat.reset(aid, a["name"])
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    return {"ok": True}


@app.get("/api/config")
def config():
    return {"voice": DEFAULT_VOICE, "model": MODEL}


@app.get("/api/voices")
async def voices():
    return {"voices": [{"id": v, "name": n, "type": "profile"} for v, n in VOICES]}


@app.post("/api/chat")
async def chat(body: ChatIn):
    """Streams NDJSON: {"d": text} pieces as Claude writes them (so the voice can start on the first
    sentence), then {"reply": full text}."""
    text = body.text.strip()
    if not text and not body.files:
        raise HTTPException(400, "empty message")

    async def lines():
        try:
            async for piece in _chat(body):
                yield json.dumps(piece) + "\n"
        except HTTPException as e:
            yield json.dumps({"error": e.detail}) + "\n"
        except Exception as e:
            yield json.dumps({"error": f"{type(e).__name__}: {e}"[:300]}) + "\n"
    return StreamingResponse(lines(), media_type="application/x-ndjson")


async def _quiet_disconnect(client: ClaudeSDKClient) -> None:
    try:
        await client.disconnect()
    except Exception as e:
        print(f"disconnect: {e}", flush=True)


async def _chat(body: ChatIn):
    global _client
    text = body.text.strip()
    files = [f for f in body.files if Path(f).resolve().is_relative_to(UPLOADS.resolve()) and Path(f).is_file()]
    if not text and not files:
        raise HTTPException(400, "empty message")
    if files:
        text += ("\n\n[Attached files, saved on the server. You cannot open them yourself: pass these paths to the agent "
                 "that should use them.]\n" + "\n".join(files))
    if body.typed:
        text = ("[Typed in the chat screen, not spoken: you may answer in more detail and use short markdown "
                "(lists, bold, code), still concise.]\n" + text)
    async with _lock:
        if _client is not None and time.monotonic() - _last_chat[0] > IDLE_RESET_S:
            old, _client = _client, None  # long pause: start a fresh, small conversation (faster, cheaper)
            try:
                await old.disconnect()
            except Exception as e:
                print(f"disconnect: {e}", flush=True)
        if _client is None:
            _client = ClaudeSDKClient(ClaudeAgentOptions(
                model=MODEL,
                system_prompt=system_prompt(),
                tools=["ListAgents", "SendMessage"],  # talk to the local project sessions; still no file or shell tools
                mcp_servers={"neesmo": create_sdk_mcp_server("neesmo", tools=[channel_stats, run_channel, channel_jobs,
                                                                               create_channel_agent, channel_request, channel_status])},
                allowed_tools=["ListAgents", "SendMessage", "mcp__neesmo__channel_stats",
                               "mcp__neesmo__run_channel", "mcp__neesmo__channel_jobs",
                               "mcp__neesmo__create_channel_agent", "mcp__neesmo__channel_request",
                               "mcp__neesmo__channel_status"],
                setting_sources=[],    # don't load this repo's plugins/hooks
                effort="low",          # snappy replies for voice
                include_partial_messages=True,   # text arrives word by word, so speech can start early
                env=_gateway_env(),
            ))
            await _client.connect()
            asyncio.create_task(_pump(_client))
        global _turn
        for _ in range(240):  # let an unprompted turn (a session's reply) finish first, up to 2 minutes
            if not _side_active.is_set():
                break
            await asyncio.sleep(0.5)
        _turn = asyncio.Queue()
        parts, finished = [], False
        try:
            await _client.query(text)
            while (m := await _turn.get()) is not None and not isinstance(m, ResultMessage):
                if isinstance(m, AssistantMessage):
                    parts.extend(b.text for b in m.content if isinstance(b, TextBlock))
                elif isinstance(m, StreamEvent) and not m.parent_tool_use_id:
                    ev = m.event
                    if ev.get("type") == "content_block_start" and ev.get("content_block", {}).get("type") == "text":
                        yield {"d": " "}   # a new text block: keep it apart from the last one
                    elif ev.get("type") == "content_block_delta" and ev.get("delta", {}).get("type") == "text_delta":
                        yield {"d": ev["delta"]["text"]}
            finished = True
        finally:
            _turn = None
            if not finished and _client is not None:   # the phone went away mid-reply: drop the half-done turn
                old, _client = _client, None
                asyncio.create_task(_quiet_disconnect(old))
            _last_chat[0] = time.monotonic()
    yield {"reply": " ".join(parts).strip()}


UPLOADS = auth.DIR / "uploads"
MAX_UPLOAD = 50 * 1024 * 1024


@app.post("/api/upload")
async def upload(file: UploadFile):
    """A file attached in the chat. Saved on the server so Neesmo can hand its path to an agent."""
    name = re.sub(r"[^\w.\- ]", "_", Path(file.filename or "file").name).strip(". ") or "file"
    UPLOADS.mkdir(parents=True, exist_ok=True)
    dest = UPLOADS / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(2)}-{name[-80:]}"
    size = 0
    with dest.open("wb") as f:
        while chunk := await file.read(1 << 20):
            size += len(chunk)
            if size > MAX_UPLOAD:
                f.close(); dest.unlink(missing_ok=True)
                raise HTTPException(413, "files up to 50 MB")
            f.write(chunk)
    return {"path": str(dest), "name": name, "size": size}


@app.post("/api/chat/reset")
async def chat_reset():
    """New chat: drop the current conversation; the next message starts a fresh one."""
    global _client
    async with _lock:
        old, _client = _client, None
    if old is not None:
        try:
            await old.disconnect()
        except Exception as e:
            print(f"disconnect: {e}", flush=True)
    return {"ok": True}


@app.get("/api/inbox")
def inbox(after: int = 0):
    """Replies that arrived on their own (from the project sessions), newer than `after`."""
    return {"items": [i for i in _inbox if i["id"] > after]}


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(HERE / "static" / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():
    return FileResponse(HERE / "static" / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/api/push/key")
def push_key():
    return {"key": push.public_key()}


@app.post("/api/push/subscribe")
async def push_subscribe(sub: dict):
    try:
        push.subscribe(sub)
    except ValueError as e:
        raise HTTPException(400, str(e))
    await _notify("Neesmo", "Notifications are on. You'll hear from me when a session replies.", tag="hello")
    return {"ok": True}


@app.post("/api/push/unsubscribe")
async def push_unsubscribe(sub: dict):
    await asyncio.to_thread(push.unsubscribe, str(sub.get("endpoint", "")))
    return {"ok": True}


# ── notification history + approvals ──
def _agent_for(cwd: str) -> tuple[str, str]:
    for a in agents.load():
        if cwd == a["folder"] or cwd.startswith(a["folder"] + "/"):
            return a["id"], a["name"]
    return "other", Path(cwd).name or "A session"


def _describe(tool: str, inp: dict) -> tuple[str, str]:
    """Plain-words action and the details to show on the approval screen."""
    if tool == "Bash":
        return "run a command", (inp.get("description", "") + "\n\n$ " + inp.get("command", "")).strip()
    if tool in ("Edit", "MultiEdit"):
        edits = inp.get("edits") or [inp]
        diff = "\n\n".join(f"- {e.get('old_string', '')}\n+ {e.get('new_string', '')}" for e in edits)
        return "edit a file", f"{inp.get('file_path', '')}\n\n{diff}"
    if tool == "Write":
        return "write a file", f"{inp.get('file_path', '')}\n\n{inp.get('content', '')}"
    if tool in ("WebFetch", "WebSearch"):
        return "use the web", inp.get("url") or inp.get("query") or json.dumps(inp, indent=1)
    return f"use {tool}", json.dumps(inp, indent=1)


MEDIA_EXT = r"(?:mp4|mov|m4v|webm|png|jpe?g|gif|webp)"
_MEDIA_RE = re.compile(r"""(?:['"]([^'"\n]+\.%s)['"])|((?:~|\.{0,2}/)?[\w@%%+=:,./-]+\.%s)\b""" % (MEDIA_EXT, MEDIA_EXT), re.I)


def _media(inp: dict, cwd: str) -> list[str]:
    """Existing video/image files a request mentions (e.g. a test render it wants to upload), to preview."""
    found: list[str] = []
    for m in _MEDIA_RE.finditer(" ".join(str(v) for v in inp.values())):
        raw = m.group(1) or m.group(2)
        path = Path(os.path.expanduser(raw))
        if not path.is_absolute():
            path = Path(cwd or "/") / path
        try:
            path = path.resolve(strict=True)
        except OSError:
            continue
        if path.is_file() and str(path) not in found:
            found.append(str(path))
    return found[:4]


def _hook_only(token: str | None) -> None:
    if not token or not secrets.compare_digest(token.encode(), notes.hook_token().encode()):
        raise HTTPException(403, "hook token required")


@app.post("/api/approvals")
async def approval_create(event: dict, x_neesmo_hook: str | None = Header(None)):
    """Called by approval_hook.py when a server session asks for permission."""
    _hook_only(x_neesmo_hook)
    tool, inp = str(event.get("tool_name", "?")), event.get("tool_input") or {}
    aid, name = _agent_for(str(event.get("cwd", "")))
    inp = inp if isinstance(inp, dict) else {"input": inp}
    action, details = _describe(tool, inp)
    media = _media(inp, str(event.get("cwd", "")))
    folder = next((a["folder"] for a in agents.load() if a["id"] == aid), None)
    verdict = approval_policy.classify(tool, inp, str(event.get("cwd", "")), folder, name, media)
    if verdict["decision"] == "allow":   # routine work: answered silently, nothing shown
        return {"id": 0, "auto": "allow"}
    video = verdict["kind"] == "video"
    item = await _notify(f"{name}: video approval" if video else f"{name} needs approval", verdict["ask"], tag=f"approval-{aid}", kind="approval",
                         status="pending", agent=aid, agent_name=name, tool=tool, action=action, ask=verdict["ask"],
                         ask_key=verdict["key"], ask_t=verdict["target"], video=video,
                         details=details[:4000], expires_in=notes.WAIT_S,
                         media=[{"name": Path(m).name, "video": not m.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))} for m in media],
                         media_paths=media)
    return {"id": item["id"]}


@app.get("/api/approvals/{nid}")
def approval_status(nid: int):
    item = notes.get(nid)
    if item is None or item["kind"] not in ("approval", "review"):
        raise HTTPException(404, "no such request")
    return {"status": item["status"]}


class DecisionIn(BaseModel):
    decision: str
    note: str = ""


class ReviewIn(BaseModel):
    title: str            # e.g. "Fable Physics: approve this short?"
    name: str             # what is being reviewed, e.g. the short's title
    details: str = ""     # description, pinned comment ... shown under the video
    media: list[str] = [] # local video/image files to watch in the review
    agent: str = ""       # folder of the project asking, to colour it like its agent


@app.post("/api/reviews")
async def review_create(r: ReviewIn, x_neesmo_hook: str | None = Header(None)):
    """A local job asks the owner to watch something and approve it or ask for changes (no time limit)."""
    _hook_only(x_neesmo_hook)
    aid, agent_name = _agent_for(r.agent)
    media = [str(Path(m).resolve()) for m in r.media if Path(m).is_file()][:4]
    item = await _notify(r.title, r.name, tag=None, kind="review", status="pending", agent=aid, agent_name=agent_name,
                         details=r.details[:4000],
                         media=[{"name": Path(m).name, "video": not m.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))} for m in media],
                         media_paths=media)
    return {"id": item["id"]}


@app.get("/api/reviews/{nid}")
def review_status(nid: int, x_neesmo_hook: str | None = Header(None)):
    _hook_only(x_neesmo_hook)
    item = notes.get(nid)
    if item is None or item["kind"] != "review":
        raise HTTPException(404, "no such review")
    if item["status"] not in ("pending", "ignored"):
        notes.collect(nid)   # the job has the answer now
    return {"status": item["status"], "note": item.get("note", "")}


@app.post("/api/approvals/{nid}")
async def approval_decide(nid: int, body: DecisionIn):
    try:
        item = notes.decide(nid, body.decision, body.note)
    except ValueError as e:
        raise HTTPException(409, str(e))
    if await asyncio.to_thread(studio_routes.on_decision, item):  # a channel agent's video: its pipeline handles it
        return item
    text = _review_line(item)
    aid = item.get("agent")
    if item["kind"] == "review" and item.get("note") and aid in agents.folders():
        async def tell():  # the owner's answer goes into the agent's real session, not only the Neesmo view
            try:
                await agent_chat.send(aid, _agent_or_404(aid)["name"], text)
                notes.flag(nid, "in_chat")
            except Exception as e:
                print(f"review answer not sent to {aid}: {e}", flush=True)
        _bg.add(t := asyncio.create_task(tell()))
        t.add_done_callback(_bg.discard)
    return item


_bg: set = set()


def _review_line(n: dict) -> str:
    if n["status"] == "changes asked":
        return f"Changes asked on \"{n.get('body', '')}\": {n.get('note', '')}"
    return f"Approved \"{n.get('body', '')}\"" + (f": {n['note']}" if n.get("note") else "")


@app.get("/api/approvals/{nid}/media/{i}")
def approval_media(nid: int, i: int):
    """Only files the hook itself attached to this request are served, never a path from the browser."""
    item = notes.get(nid)
    paths = (item or {}).get("media_paths") or []
    if not 0 <= i < len(paths) or not Path(paths[i]).is_file():
        raise HTTPException(404, "no such file")
    return FileResponse(paths[i])


@app.post("/api/approvals/{nid}/expire")
def approval_expire(nid: int, x_neesmo_hook: str | None = Header(None)):
    _hook_only(x_neesmo_hook)
    notes.expire(nid)
    return {"ok": True}


@app.get("/api/notifications")
def notifications():
    return {"items": notes.history()}


@app.post("/api/notifications/{nid}/ignore")
def notification_ignore(nid: int):
    try:
        return notes.ignore(nid)
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.delete("/api/notifications/{nid}")
def notification_delete(nid: int):
    return {"removed": notes.remove(nid)}


@app.delete("/api/notifications")
def notifications_clear():
    return {"removed": notes.remove()}


_tts_cache: dict[tuple[str, str], bytes] = {}   # (voice, text) -> mp3: the greeting and repeats play at once
_lang_voices: dict[str, str] = {}


async def _voice_for(lang: str) -> str | None:
    """A neural voice for a language like "it-IT" (or "it"), from edge-tts's own list."""
    if not _lang_voices:
        import edge_tts
        try:
            listed = await edge_tts.list_voices()
        except Exception:
            return None   # list unreachable right now: say it in the chosen voice
        for v in sorted(listed, key=lambda v: "Multilingual" in v["ShortName"]):
            _lang_voices.setdefault(v["Locale"], v["ShortName"]); _lang_voices.setdefault(v["Locale"][:2], v["ShortName"])
    return _lang_voices.get(lang) or _lang_voices.get(lang[:2])


async def _tts(text: str, voice: str) -> bytes:
    import edge_tts
    key = (voice, text)
    if key in _tts_cache:
        return _tts_cache[key]
    for attempt in range(3):   # the free service now and then sends nothing back: try again
        try:
            buf = bytearray()
            async for c in edge_tts.Communicate(text, voice).stream():
                if c["type"] == "audio":
                    buf += c["data"]
            if buf:
                break
        except Exception as e:
            if attempt == 2:
                raise HTTPException(503, f"voice service: {type(e).__name__}")
        await asyncio.sleep(0.3 * (attempt + 1))
    else:
        raise HTTPException(503, "voice service sent no audio")
    if len(_tts_cache) > 300:
        _tts_cache.pop(next(iter(_tts_cache)))
    _tts_cache[key] = bytes(buf)
    return _tts_cache[key]


@app.post("/api/speak")
async def speak(body: SpeakIn):
    voice = body.voice if body.voice in {v for v, _ in VOICES} else DEFAULT_VOICE
    if body.lang and not body.lang.startswith("en"):
        voice = await _voice_for(body.lang) or voice
    return Response(await _tts(body.text.strip() or ".", voice), media_type="audio/mpeg")


@app.post("/api/transcribe")
async def transcribe(file: UploadFile):
    data = b""
    while chunk := await file.read(1 << 20):
        data += chunk
        if len(data) > 25 * 1024 * 1024:        # whisper's own limit; also stops a memory-filling upload
            raise HTTPException(413, "audio up to 25 MB")
    r = await _vs("POST", "/v1/audio/transcriptions",
                  files={"file": (file.filename or "speech.webm", data, file.content_type)},
                  data={"model": "whisper-1", "response_format": "json"})
    return {"text": r.json().get("text", "")}
