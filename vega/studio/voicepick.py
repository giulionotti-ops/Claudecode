"""ElevenLabs voice for a channel agent: no picking during setup, samples with the first video.

Setup only connects ElevenLabs. The agent starts on a good default from the owner's library (their own voices first),
so the first video can be made. When that first video is ready for review, Neesmo (plain Python, no AI) has a few
library voices read the video's hook, and the owner picks one on the video page. The pick speaks every next video.

Files (agent folder, neesmo/): style.json ("voice": "elevenlabs", "voice_id", "voice_name", "voice_pick":
"samples" until the owner picks, then "done"), voice/samples/<voice_id>.mp3, voice/samples.json.

  python3 -m studio.voicepick samples <aid> <video_id>
"""
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

from . import channel, eleven

OWN = ("cloned", "generated", "professional")
N_SAMPLES = 4
MODEL = "eleven_multilingual_v2"
_GOOD = re.compile(r"narrat|story|social|informative|conversational|educat|video", re.I)


def _style(aid: str) -> dict:
    return channel.read_json(channel.paths(aid)["style"], {})


def _save_style(aid: str, **kw) -> dict:
    st = {**_style(aid), **kw}
    channel.write_json(channel.paths(aid)["style"], st)
    return st


def _dir(aid: str) -> Path:
    return channel.paths(aid)["n"] / "voice"


def choose(lib: list[dict], n: int = N_SAMPLES) -> list[dict]:
    """A short, varied list: the owner's own voices first, then voices made for narration, mixing male and female."""
    own = [v for v in lib if v.get("kind") in OWN]
    rest = sorted((v for v in lib if v.get("kind") not in OWN),
                  key=lambda v: not _GOOD.search(f"{v.get('use_case', '')} {v.get('desc', '')}"))
    picks = own[:2]
    for v in rest:
        if len(picks) >= n:
            break
        g = v.get("gender")
        if g and sum(p.get("gender") == g for p in picks) >= (n + 1) // 2:
            continue   # keep both kinds of voice in the list
        picks.append(v)
    for v in rest:     # not enough variety in the library: fill up anyway
        if len(picks) >= n:
            break
        if v not in picks:
            picks.append(v)
    return picks[:n]


def default_voice() -> dict | None:
    """The voice a new ElevenLabs agent starts on, before the owner picks."""
    try:
        c = choose(eleven.voices())
    except ValueError:
        return None
    return c[0] if c else None


def pending(aid: str) -> bool:
    st = _style(aid)
    return st.get("voice") == "elevenlabs" and st.get("voice_pick") == "samples"


def _line(aid: str, video: dict) -> str:
    """What the samples read: this video's hook (or its opening), so the owner hears the voice on their own words."""
    s = channel.read_json(Path(video.get("dir") or "") / "script.json", {}) if video.get("dir") else {}
    text = (s.get("hook") or "").strip()
    if len(text) < 40 and s.get("script"):
        text = s["script"].strip()
    if not text:
        name = (channel.paths(aid)["brief"].read_text().splitlines() or ["this channel"])[0].lstrip("# ").strip() \
            if channel.paths(aid)["brief"].exists() else "this channel"
        text = f"Hi, I'm the voice of {name}. Here's a taste of what's coming on this channel."
    if len(text) > 240:   # a couple of sentences is enough, and keeps the cost tiny
        cut = max(text.rfind(".", 0, 240), text.rfind("!", 0, 240), text.rfind("?", 0, 240))
        text = text[:cut + 1] if cut > 60 else text[:240].rsplit(" ", 1)[0] + "…"
    return text


def _tts(k: str, voice_id: str, text: str) -> bytes:
    req = urllib.request.Request(f"{eleven.API}/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                                 data=json.dumps({"text": text, "model_id": MODEL}).encode(),
                                 headers={"xi-api-key": k, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def _preview(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "neesmo"}), timeout=30) as r:
        return r.read()


def make_samples(aid: str, video: dict) -> dict:
    """Have a few library voices read this video's hook. Returns samples.json's content."""
    k = eleven.key()
    if not k:
        raise ValueError("ElevenLabs is not connected.")
    lib = eleven.voices(k)
    st = _style(aid)
    picks = choose(lib)
    cur = next((v for v in lib if v["id"] == st.get("voice_id")), None)
    if cur:   # the voice this video was made with comes first
        picks = [cur] + [v for v in picks if v["id"] != cur["id"]][:N_SAMPLES - 1]
    text = _line(aid, video)
    out_dir = _dir(aid) / "samples"
    out_dir.mkdir(parents=True, exist_ok=True)
    samples, errors = [], []
    for v in picks:
        f = out_dir / f"{v['id']}.mp3"
        try:
            f.write_bytes(_tts(k, v["id"], text))
            how = "hook"
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            try:   # ElevenLabs' own free preview of the voice
                if not v.get("preview"):
                    raise
                f.write_bytes(_preview(v["preview"]))
                how = "preview"
            except (urllib.error.URLError, TimeoutError, OSError):
                errors.append(f"{v['name']}: {e}")
                continue
        samples.append({"id": v["id"], "name": v["name"], "desc": v.get("desc") or "", "kind": v.get("kind") or "",
                        "file": str(f.relative_to(channel.paths(aid)["dir"])), "reads": how})
    if not samples:
        raise ValueError("ElevenLabs made no samples: " + "; ".join(errors[:2]))
    data = {"video": video["id"], "text": text, "made_with": st.get("voice_id"), "samples": samples}
    channel.write_json(_dir(aid) / "samples.json", data)
    return data


def samples(aid: str) -> dict | None:
    return channel.read_json(_dir(aid) / "samples.json", {}) or None


def view(aid: str, vid: str) -> dict | None:
    """What the video page shows: the samples made with this video, and which voice the channel uses now."""
    d = samples(aid)
    if not d or d.get("video") != vid:
        return None
    st = _style(aid)
    return {**d, "current": st.get("voice_id"), "done": st.get("voice_pick") == "done"}


def pick(aid: str, voice_id: str) -> dict:
    d = samples(aid) or {}
    v = next((s for s in d.get("samples", []) if s["id"] == voice_id), None)
    if not v:
        raise ValueError("That voice isn't one of the samples.")
    _save_style(aid, voice_id=v["id"], voice_name=v["name"], voice_pick="done")
    channel.board_post(aid, "owner", f"@producer The owner picked the ElevenLabs voice {v['name']} (voice_id {v['id']}). "
                                     "Use it for every video from now on.")
    channel.event(aid, "voice", f"Voice picked: {v['name']}. Every next video uses it.")
    return view(aid, d["video"]) or {}


def on_first_video(aid: str, video: dict) -> bool:
    """Called when the first video goes to the owner. Makes the samples once. True when samples are waiting."""
    if not pending(aid) or samples(aid):
        return bool(samples(aid)) and pending(aid)
    try:
        make_samples(aid, video)
        return True
    except ValueError as e:
        channel.event(aid, "error", f"Voice samples failed: {str(e)[:200]}")
        return False


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "samples":
        v = next((x for x in channel.queue(sys.argv[2]) if x["id"] == sys.argv[3]), None)
        print(json.dumps(make_samples(sys.argv[2], v or {"id": sys.argv[3]}), indent=1))
    else:
        print(__doc__)
