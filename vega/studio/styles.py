"""Kickoff: after the warm-up the owner says what the channel is about and picks a style.

  python -m studio.styles suggest <aid> [--others]   3 style picks for the topic (one cheap AI call: haiku, sonnet if it fails)
  python -m studio.styles pick <aid> <index>         plain Python: writes brief, style.json, board note, strategy.json, kickoff_done

Everything except `suggest` is plain Python (no tokens). The catalog is data: studio/styles.json.
Files (in the agent folder, neesmo/): kickoff.json (topic, status, options), strategy.json, style.json, brief.md.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import channel, state, stylepack

CATALOG = state.STUDIO / "styles.json"
SKILLS = state.STUDIO / "skills"
STATIC = state.STUDIO.parent / "static"
DEFAULT_ENGINE = "vox-explainer-skill"   # engine skill for catalog styles that have no skill of their own (Lemo-Opuscar looks)
LADDER = ("haiku", "sonnet")
LONG_EVERY = 4          # one long video after this many shorts (YouTube jobs)
SHORT_RULE = "about 60 seconds (aim for 55-60 s) unless the owner asks for another length, vertical 9:16 (1080x1920)"
LONG_RULE = "8 to 15 minutes, horizontal 16:9 (1920x1080)"


OWN = state.DIR / "own-styles"   # the owner's own cinematic styles: live only on this computer, never shipped
OWN_INDEX = OWN / "index.json"
OWN_NEGATIVE = "NEGATIVE: text, watermark, logo, extra limbs, warped anatomy, extra fingers, blurry, low detail"


def builtin() -> list[dict]:
    try:
        return [s for s in json.loads(CATALOG.read_text()).get("styles", []) if s.get("id")]
    except (OSError, ValueError):
        return []


def own_styles() -> list[dict]:
    try:
        return [s for s in json.loads(OWN_INDEX.read_text()) if isinstance(s, dict) and s.get("id")]
    except (OSError, ValueError):
        return []


def catalog() -> list[dict]:
    return builtin() + own_styles()


def preview_path(style_id: str) -> Path | None:
    s = next((x for x in catalog() if x["id"] == style_id), None)
    if not s or not s.get("preview"):
        return None
    root = OWN if s.get("source") == "own" else STATIC
    p = (root / s["preview"]).resolve()
    return p if p.is_file() and root.resolve() in p.parents else None


def own_prompt_path(style_id: str) -> Path | None:
    s = next((x for x in own_styles() if x["id"] == style_id), None)
    p = (OWN / f"{style_id}.md") if s else None
    return p if p and p.is_file() else None


def add_own(name: str, prompt: str, image: bytes | None = None, ext: str = ".png") -> dict:
    """Save one of the owner's own cinematic styles: the prompt becomes a neesmo-higgsfield look file."""
    name, prompt = (name or "").strip()[:60], (prompt or "").strip()[:12000]
    if not name or len(prompt) < 20:
        raise ValueError("Give the style a name and paste a style prompt (a few sentences at least).")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:30] or "style"
    have = {x["id"] for x in catalog()}
    sid, n = f"hf-own-{slug}", 2
    while sid in have:
        sid, n = f"hf-own-{slug}-{n}", n + 1
    OWN.mkdir(parents=True, exist_ok=True)
    (OWN / f"{sid}.md").write_text(
        f"# {name} (the owner's own style)\n\n### Still image prompt\n\n{prompt}\n\n"
        "(Keep every style sentence above word for word. For each shot, add one SUBJECT line: who or what, the action, the place, the camera angle.)\n\n"
        f"### Negative prompt\n\n{OWN_NEGATIVE}\n\n"
        "### Animation prompt (Seedance 2.0)\n\nStart from the still as the first frame. Describe the motion and camera move for the shot in plain sentences, "
        "then repeat the key style words from the still prompt so the look stays the same throughout.\n\n"
        "### Model route\n\nSeedream 5 or GPT Image 2 for the still -> Seedance 2.0 (or Kling / Veo) for motion\n")
    preview = None
    if image:
        ext = ext.lower() if ext.lower() in (".png", ".jpg", ".jpeg", ".webp") else ".png"
        preview = f"{sid}{ext}"
        (OWN / preview).write_bytes(image)
    first = re.split(r"(?<=[.!?])\s", prompt.replace("\n", " "), maxsplit=1)[0][:220]
    entry = {"id": sid, "name": name, "skill": "neesmo-higgsfield", "look": f"Your own style: {first}", "best_for": "whatever you made it for",
             "preview": preview, "formats": ["short", "long"], "source": "own", "needs": "paid-video", "created": time.strftime("%Y-%m-%d")}
    channel.write_json(OWN_INDEX, own_styles() + [entry])
    return entry


def delete_own(style_id: str) -> None:
    left = [x for x in own_styles() if x["id"] != style_id]
    for f in OWN.glob(f"{style_id}.*"):
        f.unlink(missing_ok=True)
    channel.write_json(OWN_INDEX, left)


def is_youtube(aid: str) -> bool:
    return "youtube" in state.channel_platforms(aid)


def _kpath(aid: str) -> Path:
    return channel.paths(aid)["n"] / "kickoff.json"


def read(aid: str) -> dict:
    return channel.read_json(_kpath(aid), {})


def write(aid: str, **changes) -> dict:
    k = read(aid)
    k.update(changes)
    channel.write_json(_kpath(aid), k)
    return k


# ---------------------------------------------------------------- brief sections

def _set_section(text: str, title: str, body: str) -> str:
    block = f"## {title}\n{body.strip()}\n"
    pat = re.compile(rf"^## {re.escape(title)}\n.*?(?=^## |\Z)", re.S | re.M)
    if pat.search(text):
        return pat.sub(lambda m: block + "\n", text, count=1)
    return text.rstrip() + "\n\n" + block


def clean_topic(topic: str) -> str:
    """At most 1000 characters, no leading '#' on any line (it must not turn into a heading in brief.md)."""
    lines = [re.sub(r"^\s*#+\s*", "", ln) for ln in (topic or "").strip()[:1000].splitlines()]
    return "\n".join(lines).strip()


def set_topic(aid: str, topic: str) -> None:
    """Save the topic where channel.create puts it (neesmo/brief.md, 'What the owner asked')."""
    topic = clean_topic(topic)
    p = channel.paths(aid)["brief"]
    text = p.read_text() if p.exists() else "# Channel\n"
    p.write_text(_set_section(text, "What the owner asked", topic))
    write(aid, topic=topic)


def topic_of(aid: str) -> str:
    k = read(aid)
    if k.get("topic"):
        return clean_topic(k["topic"])
    p = channel.paths(aid)["brief"]
    m = re.search(r"^## What the owner asked\n(.*?)(?=^## |\Z)", p.read_text() if p.exists() else "", re.S | re.M)
    return clean_topic(m.group(1) if m else "") or "not set yet"


def strategy_text(youtube: bool) -> str:
    if youtube:
        return ("YouTube job: run long videos AND shorts on the channel; they complement each other. Shorts tease, cut down and point "
                "to the long videos; long videos go deep on what the shorts proved popular. Details in `neesmo/strategy.json`. "
                f"Shorts: {SHORT_RULE}. Long: {LONG_RULE}.")
    return f"Socials job (Instagram/Facebook): shorts only ({SHORT_RULE})."


# ---------------------------------------------------------------- picking the format of the next video (plain Python)

def strategy(aid: str) -> dict:
    s = channel.read_json(channel.paths(aid)["n"] / "strategy.json", {})
    formats = [f for f in s.get("formats", []) if f in ("short", "long")] or ["short"]
    return {**s, "formats": formats, "long_every": max(1, int(s.get("long_every") or LONG_EVERY))}


def next_format(aid: str, queue: list[dict] | None = None) -> str:
    """short or long for the next video: one long after `long_every` shorts, when the strategy has both."""
    st = strategy(aid)
    if "long" not in st["formats"]:
        return "short"
    if "short" not in st["formats"]:
        return "long"
    n = 0
    for v in reversed(queue if queue is not None else channel.queue(aid)):
        if v.get("status") in ("failed", "rejected"):
            continue
        if v.get("format") == "long":
            break
        n += 1
    return "long" if n >= st["long_every"] else "short"


def format_line(aid: str, fmt: str) -> str:
    """One line for the role prompts: how long this video is, and how it fits the strategy."""
    st = strategy(aid)
    line = f"This video is a {fmt} video: {LONG_RULE if fmt == 'long' else SHORT_RULE}."
    from . import channel, render
    sty = channel.read_json(channel.paths(aid)["style"], {})
    if (sty.get("render") or {}).get("aspect"):
        line += (f" Frame: {render.aspect(sty)} ({sty.get('size')}), the owner's choice: overrides the size above;"
                 " every pass (blockout, draft, final) is made in this frame.")
    if len(st["formats"]) > 1:
        line += " The channel runs long videos and shorts that complement each other; see `neesmo/strategy.json`."
    return line


# ---------------------------------------------------------------- suggest (the only AI step)

def _prompt(aid: str, k: dict) -> str:
    yt = is_youtube(aid)
    cat = [{x: s[x] for x in ("id", "name", "look", "best_for") if s.get(x)} for s in builtin()
           if ({"short", "long"} if yt else {"short"}) <= set(s.get("formats") or ["short"])]
    tail = ('"long": "what the long-form videos (8-15 min) on this channel are", '
            '"short": "what the shorts are and how they feed the long videos"' if yt else "")
    prev = k.get("previous") or []
    return ("You help a creator pick a video style. Reply with ONE JSON object only, no text around it.\n"
            f"Job: {'a YouTube channel that posts long videos AND shorts, complementary: shorts tease and point to long videos, long videos go deep on what the shorts proved popular' if yt else 'an Instagram/Facebook account that posts shorts only'}.\n"
            f"Topic and audience: {topic_of(aid)}\n"
            f"Style catalog, one per line (id, name, look{', best_for' if any('best_for' in c for c in cat) else ''}):\n"
            + "\n".join(" | ".join(c[x] for x in ("id", "name", "look", "best_for") if x in c) for c in cat) + "\n"
            + (f"The owner saw these already, suggest different ones (other style ids if possible, else other angles): {json.dumps(prev)}\n" if prev else "")
            + 'Pick 3 DIFFERENT catalog ids that fit the topic best. Output: {"picks": [{"id": "<catalog id>", "name": "<short custom name for this channel\'s style>", '
              '"why": "<one sentence, why it fits the topic>", "hook": "<one example video hook, the first line spoken>", "tone": "<voice tone in a few words>"}, x3]'
            + (", " + tail if tail else "") + "}")


def _parse(text: str, yt: bool) -> dict | None:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None
    ids = {s["id"] for s in builtin()}
    picks = []
    for p in d.get("picks") or []:
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or p["id"] not in ids or any(p["id"] == q["id"] for q in picks):
            continue
        if not all(isinstance(p.get(f), str) and p[f].strip() for f in ("name", "why", "hook", "tone")):
            continue
        picks.append({f: p[f].strip() for f in ("id", "name", "why", "hook", "tone")})
    if len(picks) < 3:
        return None
    out = {"picks": picks[:3]}
    if yt:
        if not all(isinstance(d.get(f), str) and d[f].strip() for f in ("long", "short")):
            return None
        out.update(long=d["long"].strip(), short=d["short"].strip())
    return out


def _ask(prompt: str, model: str) -> str:
    claude = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude")
    with tempfile.TemporaryDirectory() as tmp:   # empty folder: no project files, no tools needed
        r = subprocess.run([claude, "-p", prompt, "--model", model, "--output-format", "json", "--allowedTools", "",
                            "--settings", json.dumps({"enabledPlugins": {}})],
                           cwd=tmp, capture_output=True, text=True, timeout=240)
    out = json.loads(r.stdout or "{}")
    if r.returncode or out.get("is_error"):
        raise RuntimeError(str(out.get("result") or r.stderr[-300:]))
    return str(out.get("result") or "")


def suggest(aid: str, others: bool = False) -> dict:
    try:
        return _suggest(aid, others)
    except Exception as e:   # whatever goes wrong, the UI gets an error it can retry
        err = f"{type(e).__name__}: {str(e)[:200]}"
        write(aid, status="error", error=err)
        try:
            channel.event(aid, "error", f"Style suggestions failed: {err}")
        except Exception:
            pass
        return read(aid)


def _suggest(aid: str, others: bool) -> dict:
    k = read(aid)
    yt = is_youtube(aid)
    if others and k.get("options"):
        k["previous"] = (k.get("previous") or []) + [f"{o['id']}: {o['name']}" for o in k["options"]]
    write(aid, status="working", started=time.time(), error=None, previous=k.get("previous") or [])
    steps = [os.environ["NEESMO_ROLE_MODEL"]] if "NEESMO_ROLE_MODEL" in os.environ else list(LADDER)
    err = ""
    for model in steps:
        try:
            res = _parse(_ask(_prompt(aid, read(aid)), model), yt)
            if res:
                return write(aid, status="ready", options=res["picks"], youtube=yt, long=res.get("long"), short=res.get("short"),
                             model=model, error=None)
            err = f"{model}: the answer was not valid"
        except Exception as e:
            err = f"{model}: {str(e)[:200]}"
    write(aid, status="error", error=err)
    channel.event(aid, "error", f"Style suggestions failed: {err}")
    return read(aid)


# ---------------------------------------------------------------- pick (plain Python)

def pick_own(aid: str, style_id: str) -> dict:
    s = next((x for x in own_styles() if x["id"] == style_id), None)
    if not s:
        raise ValueError("that style is not one of yours")
    yt = is_youtube(aid)
    write(aid, status="ready", options=[{"id": s["id"], "name": s["name"], "why": "Your own style.", "hook": "",
                                         "tone": "natural and restrained"}], youtube=yt,
          long="Long videos that go deep on what the shorts proved popular." if yt else None,
          short="Shorts that tease and point to the long videos." if yt else None)
    return pick(aid, 0)


def pick(aid: str, index: int) -> dict:
    k = read(aid)
    opts = k.get("options") or []
    if not 0 <= index < len(opts):
        raise ValueError("no such style option")
    o = opts[index]
    s = next((x for x in catalog() if x["id"] == o["id"]), None)
    if not s:
        raise ValueError("that style is no longer in the catalog")
    stylepack.ensure(s.get("skill") or DEFAULT_ENGINE)   # first pick of this style: download it (nothing is saved if that fails)
    yt = is_youtube(aid)
    p = channel.paths(aid)
    topic = topic_of(aid)
    # style.json: skill (= engine), look, voice tone, style id
    st = channel.read_json(p["style"], {})
    st.update(engine=s.get("skill") or DEFAULT_ENGINE, skill=s.get("skill") or DEFAULT_ENGINE, style_id=s["id"], style_name=o["name"], look=s["look"], voice_tone=o["tone"],
              art_style=s["id"])
    own = own_prompt_path(s["id"]) if s.get("source") == "own" else None
    if own:   # the owner's own look: the crew reads it from the agent folder, not from the skill's styles/
        shutil.copy(own, p["n"] / "style-prompt.md")
        st.update(prompts="neesmo/style-prompt.md")
    channel.write_json(p["style"], st)
    # strategy.json
    strat = {"formats": ["short", "long"] if yt else ["short"], "long_every": LONG_EVERY,
             "long": k.get("long") if yt else None, "short": k.get("short") if yt else f"Shorts that fit: {topic}"}
    if not yt:
        strat.pop("long")
    channel.write_json(p["n"] / "strategy.json", strat)
    # brief: topic, style, strategy
    text = p["brief"].read_text() if p["brief"].exists() else "# Channel\n"
    text = _set_section(text, "What the owner asked", topic)
    text = _set_section(text, "Style", f"{o['name']} ({s['name']}, skill `{s.get('skill') or DEFAULT_ENGINE}`). {s['look']}\nWhy: {o['why']}\nVoice tone: {o['tone']}\nExample hook: {o['hook']}")
    if own:
        text = _set_section(text, "Style", f"{o['name']} (the owner's own cinematic style, skill `neesmo-higgsfield`). Use `neesmo/style-prompt.md` as the look file "
                            f"instead of the skill's styles/<id>.md, and keep its style sentences word for word.\nVoice tone: {o['tone']}")
    body = strategy_text(yt)
    if yt:
        body += f"\nLong videos: {strat.get('long')}\nShorts: {strat.get('short')}"
    p["brief"].write_text(_set_section(text, "Strategy", body))
    channel.board_post(aid, "owner", f"@all Kickoff done. Topic: {topic[:200]}. Style: {o['name']} ({s.get('skill') or DEFAULT_ENGINE}), voice tone: {o['tone']}. "
                       + ("Strategy: long videos and shorts that complement each other (neesmo/strategy.json)." if yt else "Shorts only."))
    if state.channel(aid).get("restyle"):   # changed later from Settings: only the look changes
        state.save_channel(aid, kickoff_done=True, restyle=False)
    else:
        state.save_channel(aid, kickoff_done=True, first_video_started=False, owner_go=False)
    write(aid, status="done", picked=index)
    channel.event(aid, "kickoff", f"Kickoff done: {o['name']}. Waiting for the owner to start the first video.", important=True)
    return {"ok": True, "style": st, "strategy": strat}


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "suggest":
        k = suggest(argv[1], "--others" in argv)
        print(json.dumps({"status": k.get("status"), "error": k.get("error")}))
        return 0 if k.get("status") == "ready" else 1
    if len(argv) == 3 and argv[0] == "pick":
        print(json.dumps(pick(argv[1], int(argv[2])), ensure_ascii=False, default=str))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
