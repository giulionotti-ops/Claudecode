"""Neesmo Studio state: edition, first-run steps, owner settings, and per-channel settings.

Everything lives in NEESMO_DIR/studio/ as small JSON files written atomically, so scripts (cron, the
pipeline, the server) can all read it without talking to each other.
"""
import datetime as dt
import json
import os
import threading
from pathlib import Path

HOME = Path.home()
CONF = Path(os.environ.get("NEESMO_DIR", HOME / ".config" / "neesmo"))
DIR = CONF / "studio"
STATE = DIR / "state.json"
APP = Path(__file__).resolve().parent.parent           # vega/
STUDIO = Path(__file__).resolve().parent               # vega/studio/
KIT = Path(os.environ.get("NEESMO_KIT", HOME / ".neesmo-kit"))  # shared skills, linked into every channel
AGENT_HOME = Path(os.environ.get("NEESMO_AGENT_HOME", HOME / "neesmo-agents"))

WARMUP_DAYS = 10     # use the new account like a normal person before posting
TRIAL_DAYS = 7       # every video needs the owner's OK before it is scheduled

# first-run steps, in order
# (the per-agent setup - job, name, look, voice, accounts, warm-up - is the "New channel agent" wizard, see drafts below;
# installs from before that kept step names like "name"/"look"/"warmup": they all count as "setup done")
STEPS = ["install", "intro", "pinterest", "permissions", "ready"]

DEFAULTS = {
    "edition": os.environ.get("NEESMO_EDITION", "youtube"),  # youtube | instagram | director (both; set by the license / build)
    "step": "install",
    "channel_name": "",
    "look": {},                    # {"style": ..., "avatar": path, "banner": path}
    "voice": {},                   # {"mode": "clone", "ref": path} | {"mode": "stock"}
    "warmup_start": None,          # ISO date the 10 days started
    "warmup_done": None,           # ISO date the owner (or the clock) ended it
    "auto_permissions": None,      # True: agents don't ask before each step (fewer notifications)
    "notify": "important",         # important (videos + things that need you) | all | off
    "inspiration_hint_shown": False,
    "drafts": {},                  # channel agents being set up in the wizard: {draft id: {...}}
}


EDITION_LABEL = {"youtube": "YouTube Studio", "instagram": "Socials Studio", "director": "Director Studio"}


def platforms(edition: str | None = None) -> list[str]:
    """Platforms this install posts to: one per edition, both for the director edition."""
    e = edition or load()["edition"]
    return ["youtube", "instagram"] if e == "director" else [e if e in ("youtube", "instagram") else "youtube"]


def now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _read(p: Path, default):
    try:
        v = json.loads(p.read_text())
        return v if isinstance(v, type(default)) else default
    except (OSError, ValueError):
        return default


def _write(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")   # own tmp: parallel writers never collide
    tmp.write_text(json.dumps(data, indent=1))
    os.replace(tmp, p)


def load() -> dict:
    s = dict(DEFAULTS)
    s.update(_read(STATE, {}))
    return s


def save(**changes) -> dict:
    s = load()
    s.update(changes)
    _write(STATE, s)
    return s


def _left(w: dict) -> int | None:
    if w.get("warmup_done"):
        return 0
    if not w.get("warmup_start"):
        return None
    start = dt.date.fromisoformat(w["warmup_start"])
    return max(0, WARMUP_DAYS - (dt.date.today() - start).days)


def own_warmup(aid: str) -> bool:
    raw = _read(channel_settings_path(aid), {})
    return "warmup_start" in raw or "warmup_done" in raw


def warmup_src(aid: str | None = None, s: dict | None = None) -> dict:
    """Where the warm-up lives: the agent's own settings, or (agents made before per-agent setup) the global state."""
    if aid:
        if own_warmup(aid):
            return _read(channel_settings_path(aid), {})
    return s or load()


def warmup_left(aid: str | None = None, s: dict | None = None) -> int | None:
    """Days of warm-up still to go for this agent, 0 when over, None if it has not started."""
    return _left(warmup_src(aid, s))


def warmup_done(aid: str | None = None) -> bool:
    return bool(warmup_src(aid).get("warmup_done"))


def advance(step: str) -> dict:
    """Move the first-run wizard to `step` (never backwards past install)."""
    if step not in STEPS:
        raise ValueError(step)
    return save(step=step)


# ---------------------------------------------------------------- channels (one per channel agent)

def channel_dir(aid: str) -> Path:
    return AGENT_HOME / aid


def channel_settings_path(aid: str) -> Path:
    return channel_dir(aid) / "neesmo" / "settings.json"


CHANNEL_DEFAULTS = {
    "videos_per_day": 1,
    "cadence": None,                    # {"per": "day"|"week", "n": int, "days": [0..6 Mon..Sun]}; None = videos_per_day every day
    "post_times": ["13:30", "19:30"],   # local time slots
    "timezone": "",                     # empty: the server's zone
    "format": "short",                  # short (vertical, <60 s) | long
    "auto_schedule": False,             # after the trial week: schedule without asking
    "auto_schedule_asked": False,       # the "can I schedule by myself now?" question was sent
    "trial_start": None,                # first video made (ISO date)
    "paused": False,
    "max_fix_rounds": 2,
    "manual_post": False,               # the owner posts by hand: Neesmo gets the file and text ready, no upload API needed
    "draft_approval": True,             # cinematic studios: the owner approves a free draft before the upscale
    "made_with": False,                 # add "Made with Neesmo" to the description when uploading (off unless the owner turns it on)
}

MADE_WITH = "Made with Neesmo — neesmo.eu"


def with_tag(aid: str, v: dict) -> dict:
    """The queue item as it is sent to a platform: the description gets the optional "Made with Neesmo" line (once)."""
    if not channel(aid).get("made_with"):
        return v
    d = (v.get("description") or v.get("title") or "").rstrip()
    return v if MADE_WITH in d else {**v, "description": f"{d}\n\n{MADE_WITH}" if d else MADE_WITH}


# set per agent by the wizard (absent on older agents, which then use the global values)
CHANNEL_EXTRA = ("platforms", "job", "look", "voice", "warmup_start", "warmup_done", "kickoff_done", "yt_seo", "first_video_started", "owner_starts")


def channel(aid: str) -> dict:
    s = dict(CHANNEL_DEFAULTS)
    s.update(_read(channel_settings_path(aid), {}))
    return s


def save_channel(aid: str, **changes) -> dict:
    s = channel(aid)
    s.update({k: v for k, v in changes.items() if k in CHANNEL_DEFAULTS or k in CHANNEL_EXTRA})
    _write(channel_settings_path(aid), s)
    return s


def channel_platforms(aid: str) -> list[str]:
    """What this agent posts to (youtube, instagram; Facebook rides along with instagram). Older agents: the edition's."""
    p = _read(channel_settings_path(aid), {}).get("platforms")
    return [x for x in p if x in ("youtube", "instagram")] if isinstance(p, list) and p else platforms()


def kickoff_done(aid: str) -> bool:
    """The owner told Neesmo what the channel is about and picked a style. Agents made before kickoff existed
    (no `kickoff_done` key) and agents that already have videos count as done."""
    raw = _read(channel_settings_path(aid), {})
    if "kickoff_done" not in raw or raw["kickoff_done"]:
        return True
    q = _read(channel_dir(aid) / "neesmo" / "queue.json", [])
    return bool(q)


def first_video_pending(aid: str) -> bool:
    """During the approval week every new video waits for the owner's "Make video" (story idea + references).
    True while the videos made so far (rejected ones too) are not fewer than the owner's starts. Only agents whose style
    pick set `first_video_started` wait; older agents and agents past the trial week start videos on their own."""
    raw = _read(channel_settings_path(aid), {})
    if "first_video_started" not in raw or not in_trial(aid):
        return False
    return len(_read(channel_dir(aid) / "neesmo" / "queue.json", [])) >= int(raw.get("owner_starts") or 0)


def cadence(c: dict) -> dict:
    """How often videos are made and posted (from channel settings `c`). Unset: `videos_per_day`, every day."""
    cd = c.get("cadence")
    if isinstance(cd, dict) and cd.get("per") in ("day", "week"):
        n = int(cd.get("n") or 1)
        if cd["per"] == "day":
            return {"per": "day", "n": max(1, min(5, n)), "days": list(range(7))}
        days = sorted({d for d in cd.get("days") or [] if isinstance(d, int) and 0 <= d <= 6}) or [2]
        return {"per": "week", "n": len(days), "days": days}
    return {"per": "day", "n": max(1, int(c.get("videos_per_day") or 1)), "days": list(range(7))}


def cadence_slots(c: dict) -> tuple[list[str], list[int]]:
    """(times of day, weekdays) to post on: weekly = the first post time on each chosen day; daily = n times a day."""
    cd, times = cadence(c), sorted(c.get("post_times") or ["13:30", "19:30"])
    if cd["per"] == "week":
        return times[:1], cd["days"]
    if cd["n"] > len(times):   # more videos a day than post times: spread them from 10:00 to 20:00
        n = cd["n"]
        times = [f"{10 + round(i * 10 / (n - 1)):02d}:00" for i in range(n)]
    return times, cd["days"]


def channel_look(aid: str) -> dict:
    raw = _read(channel_settings_path(aid), {})
    return raw["look"] if isinstance(raw.get("look"), dict) else (load().get("look") or {})


# ---------------------------------------------------------------- per-agent accounts (credentials)

LEGACY_CRED = {"youtube": DIR / "youtube_token.json", "instagram": DIR / "instagram.json", "facebook": DIR / "facebook.json"}


def connect_dir(aid: str) -> Path:
    return channel_dir(aid) / "neesmo" / "connect"


def cred_path(aid: str | None, platform: str) -> Path:
    """The file holding this agent's login for a platform. Agents made before per-agent setup (no "platforms" in
    their settings) keep using the old global file when they have none of their own."""
    own = connect_dir(aid) / f"{platform}.json" if aid else LEGACY_CRED[platform]
    if aid and not own.exists() and LEGACY_CRED[platform].exists() \
            and "platforms" not in _read(channel_settings_path(aid), {}) and not _is_draft_aid(aid):
        return LEGACY_CRED[platform]
    return own


def _is_draft_aid(aid: str) -> bool:
    return any(d.get("aid") == aid for d in (load().get("drafts") or {}).values())


# ---------------------------------------------------------------- drafts of the "New channel agent" wizard

def drafts() -> dict:
    return dict(load().get("drafts") or {})


def draft(did: str) -> dict | None:
    return drafts().get(did)


def save_draft(did: str, **changes) -> dict:
    d = drafts()
    d[did] = {**d.get(did, {}), **changes}
    save(drafts=d)
    return d[did]


def drop_draft(did: str) -> None:
    d = drafts()
    d.pop(did, None)
    save(drafts=d)


def draft_dir(did: str) -> Path:
    return DIR / "drafts" / did


def in_trial(aid: str) -> bool:
    """The first week every video must be approved before it is scheduled."""
    c = channel(aid)
    if not c.get("trial_start"):
        return True
    return (dt.date.today() - dt.date.fromisoformat(c["trial_start"])).days < TRIAL_DAYS


def needs_approval(aid: str) -> bool:
    return in_trial(aid) or not channel(aid).get("auto_schedule")
