"""ElevenLabs voices for channel agents (optional, the owner's own paid account).

The key is found where it already is (the ELEVENLABS_API_KEY environment variable, a line in ~/.env, or
~/.config/elevenlabs/api_key) or saved by the owner in <conf>/studio/elevenlabs.key. Once found it is put in this
process's environment, so the role sessions (which inherit it) can call ElevenLabs when an agent's style.json
says "voice": "elevenlabs".
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import state

KEY_FILE = state.DIR / "elevenlabs.key"
API = "https://api.elevenlabs.io/v1"
_VOICES: dict = {}


def _scan() -> str:
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"].strip()
    for f in (KEY_FILE, state.HOME / ".config" / "elevenlabs" / "api_key"):
        try:
            k = f.read_text().strip()
            if k:
                return k
        except OSError:
            pass
    try:
        m = re.search(r"^\s*(?:export\s+)?(?:ELEVENLABS_API_KEY|ELEVEN_API_KEY|XI_API_KEY)\s*=\s*['\"]?([^'\"\s#]+)",
                      (state.HOME / ".env").read_text(), re.M)
        if m:
            return m.group(1)
    except OSError:
        pass
    return ""


def key() -> str:
    k = _scan()
    if k:
        os.environ.setdefault("ELEVENLABS_API_KEY", k)   # role sessions inherit it
    return k


def voices(k: str | None = None, fresh: bool = False) -> list[dict]:
    """The voices on the owner's account: [{id, name, kind}]. Raises ValueError on a bad key or no connection."""
    k = k or key()
    if not k:
        return []
    if not fresh and _VOICES.get("k") == k and time.time() - _VOICES.get("t", 0) < 300:
        return _VOICES["v"]
    req = urllib.request.Request(f"{API}/voices", headers={"xi-api-key": k, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ValueError("ElevenLabs did not accept that key." if e.code in (401, 403) else f"ElevenLabs error {e.code}.")
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ValueError("Could not reach ElevenLabs. Check the internet connection.")
    def row(v: dict) -> dict:
        lb = v.get("labels") or {}
        desc = ", ".join(x for x in (lb.get("description") or lb.get("descriptive"), lb.get("accent"), lb.get("age")) if x)
        return {"id": v.get("voice_id"), "name": v.get("name") or "Voice", "kind": v.get("category") or "",
                "gender": lb.get("gender") or "", "use_case": lb.get("use_case") or "", "desc": desc,
                "preview": v.get("preview_url") or "",
                "lang": (lb.get("language") or next((x.get("language") for x in v.get("verified_languages") or [] if x.get("language")), None) or "en").split("-")[0].lower()}
    out = [row(v) for v in data.get("voices", []) if v.get("voice_id")]
    out.sort(key=lambda v: (v["kind"] not in ("cloned", "generated", "professional"), v["name"].lower()))   # own voices first
    _VOICES.update(k=k, t=time.time(), v=out)
    return out


def save_key(k: str) -> list[dict]:
    k = k.strip()
    if not re.fullmatch(r"[A-Za-z0-9_\-]{20,128}", k):
        raise ValueError("That doesn't look like an ElevenLabs API key.")
    v = voices(k, fresh=True)   # check it works before saving
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    KEY_FILE.write_text(k)
    KEY_FILE.chmod(0o600)
    os.environ["ELEVENLABS_API_KEY"] = k
    return v


key()   # put an already-present key in the environment at start
