"""YouTube "help the algorithm find you" settings for a new channel agent.

A brand-new channel has no watch history, so YouTube leans on metadata to learn who should see it. Three settings
most creators leave empty:
  1. Channel keywords   (YouTube Studio > Settings > Channel > Keywords): broad words plus long-tail search phrases.
  2. Upload defaults    (Settings > Upload defaults > Description): a short "elevator pitch" for the channel.
  3. Default tags       (Settings > Upload defaults > Tags): 2-5 tags that describe the channel as a whole.

Neesmo suggests all three from the agent's name and brief (one cheap AI call), the owner edits them, keywords can
be written straight onto the connected channel, and the pitch + tags are added to every video Neesmo uploads
(uploads made through the API do not get YouTube's own Upload defaults).
"""
import json
import re

from . import state

LADDER = ("haiku", "sonnet")
KEY = "yt_seo"


def _clean(d: dict) -> dict:
    kw = [str(x).strip().strip('"')[:60] for x in (d.get("keywords") or []) if str(x).strip()]
    tags = [str(x).strip().lstrip("#")[:60] for x in (d.get("tags") or []) if str(x).strip()]
    return {"keywords": list(dict.fromkeys(kw))[:15], "description": str(d.get("description") or "").strip()[:1500],
            "tags": list(dict.fromkeys(tags))[:5]}


def _prompt(name: str, brief: str) -> str:
    return (f'A new YouTube channel called "{name}". What it is about: {brief}\n\n'
            "Write its discovery settings. Reply with JSON only, no other text:\n"
            '{"keywords": [8-12 channel keywords: a few broad words plus long-tail phrases people really search, '
            'like "how to lose weight fast"],\n'
            ' "description": "3-4 plain sentences: what the channel is about, who it helps, the topics it covers. '
            'Written as the end of every video description.",\n'
            ' "tags": [3-5 tags for the channel as a whole, mixing broad and long-tail]}')


def suggest(name: str, brief: str) -> dict:
    from .styles import _ask
    err = None
    for model in LADDER:
        try:
            raw = _ask(_prompt(name, brief), model)
            m = re.search(r"\{.*\}", raw, re.S)
            out = _clean(json.loads(m.group(0) if m else raw))
            if out["keywords"] and out["tags"]:
                return out
        except Exception as e:   # bad JSON or a failed call: try the next model up
            err = e
    words = [w for w in re.findall(r"[a-zA-Z][a-zA-Z'-]{3,}", brief.lower())][:6]   # no AI: plain words from the brief
    return _clean({"keywords": [name] + words, "description": brief, "tags": [name] + words[:3], "_err": str(err)})


def get(aid: str) -> dict | None:
    return state.channel(aid).get(KEY)


def save(aid: str, d: dict, **extra) -> dict:
    out = {**(get(aid) or {}), **_clean(d), **extra}
    state.save_channel(aid, **{KEY: out})
    return out


def ensure(aid: str) -> dict:
    """The saved settings, or fresh suggestions from the agent's name and brief."""
    have = get(aid)
    if have:
        return have
    from . import channel
    try:
        text = channel.paths(aid)["brief"].read_text()
    except OSError:
        text = ""
    lines = [x for x in text.splitlines() if x.strip()]
    name = lines[0].lstrip("# ").strip() if lines else aid
    m = re.search(r"## What the owner asked\n(.*?)(?:\n## |\Z)", text, re.S)
    brief = (m.group(1).strip() if m else "\n".join(lines[1:]))[:2000] or name
    return save(aid, suggest(name, brief))


def with_defaults(aid: str, v: dict) -> dict:
    """The queue item as uploaded to YouTube: the channel pitch at the end of the description, default tags added."""
    s = get(aid)
    if not s:
        return v
    d = (v.get("description") or "").rstrip()
    pitch = s.get("description") or ""
    if pitch and pitch not in d:
        d = f"{d}\n\n{pitch}" if d else pitch
    tags, n = [], 0
    for t in list(v.get("tags") or []) + list(s.get("tags") or []):   # YouTube caps all tags at 500 characters
        if t.lower() in (x.lower() for x in tags) or n + len(t) + 1 > 480:
            continue
        tags.append(t)
        n += len(t) + (2 if " " in t else 0) + 1
    return {**v, "description": d, "tags": tags}
