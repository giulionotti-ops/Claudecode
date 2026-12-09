""""The key is already on Claude": find an API key the owner already has on this computer, check it works, save it.

A plain Python scan, no AI (fast, and the key never goes to a model):
  1. The places Claude keeps keys: Claude Code settings `env`, MCP server configs, .env files.
  2. The owner's folders: small text files that name the key (skips node_modules, .git, caches, renders, logs).
  3. Every key found is checked with the service; the first that works is saved.
It runs in the background; the UI polls status() for the stage and a real progress number. When nothing works, the
error says what was searched and what is most likely wrong (no key saved here, a key the service rejects, a key that
only lives in a Claude cloud environment, no internet).

  python3 -m studio.keyfind elevenlabs|google
"""
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

from . import state

HOME = state.HOME
KINDS = ("elevenlabs", "google")
_EL = re.compile(r"(?:ELEVEN_?LABS_?API_?KEY|ELEVEN_API_KEY|XI_API_KEY|xi-api-key)[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-]{20,128})", re.I)
_SK = re.compile(r"\bsk_[a-f0-9]{40,64}\b")
_EL_NAME = re.compile(rb"ELEVEN_?LABS_?API_?KEY|XI_API_KEY|ELEVEN_API_KEY", re.I)
_PLACEHOLDER = re.compile(r"(?i)(your|xxx|changeme|placeholder|proxy|example|dummy|test|<)[\w-]*")
SKIP = {"node_modules", ".git", ".cache", ".venv", "venv", "__pycache__", ".npm", ".bun", "site-packages", "dist",
        "build", "out", "frames", "renders", "graphify-out", ".claude-mem", ".omniroute", "Trash", ".nv",
        "proc", "snap", ".rustup", ".cargo", "go", ".gradle", ".m2", "Library", "AppData", ".Trash", "Pictures", "Music",
        "Movies", "Videos"}
EXT = {".env", ".json", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".conf", ".sh", ".txt", ".key", ".py", ".js",
       ".mjs", ".ts", ".zshrc", ".bashrc", ".profile"}
MAX_BYTES, MAX_DEPTH, MAX_SECS = 512_000, 7, 90
_JOBS: dict = {}
_LOCK = threading.Lock()


def _tilde(p) -> str:
    return str(p).replace(str(HOME), "~", 1)


def _read(p: Path) -> str:
    try:
        return p.read_text(errors="ignore")[:2_000_000]
    except OSError:
        return ""


def _claude_places() -> list[Path]:
    out = [HOME / ".claude" / "settings.json", HOME / ".claude" / "settings.local.json", HOME / ".claude.json",
           HOME / ".mcp.json", HOME / ".env", HOME / ".config" / "elevenlabs" / "api_key", HOME / ".bashrc",
           HOME / ".zshrc", HOME / ".profile"]
    out += sorted(HOME.glob("*/.mcp.json"))[:40] + sorted(HOME.glob("*/.env"))[:40] + sorted(HOME.glob("*/.claude/settings*.json"))[:40]
    return [p for p in out if p.is_file()]


def _el_candidates(text: str) -> list[str]:
    seen = []
    for k in [m.group(1) for m in _EL.finditer(text)] + _SK.findall(text):
        if k not in seen and not _PLACEHOLDER.fullmatch(k):
            seen.append(k)
    return seen


def _google_kind(p: Path) -> str:
    """'ok' for an OAuth client file, 'service' for a service-account key, '' for anything else."""
    try:
        j = json.loads(_read(p))
    except ValueError:
        return ""
    if not isinstance(j, dict):
        return ""
    if any(isinstance(j.get(k), dict) and j[k].get("client_id") for k in ("installed", "web")):
        return "ok"
    return "service" if j.get("type") == "service_account" else ""


def _walk(job: dict, want):
    """Yield small text files under HOME worth opening. Updates job progress by top-level folder."""
    tops = [p for p in sorted(HOME.iterdir()) if p.name not in SKIP and not p.is_symlink()] if HOME.is_dir() else []
    t0 = time.time()
    for i, top in enumerate(tops):
        job["pct"] = 15 + 70 * i / max(1, len(tops))
        if top.is_file():
            if want(top):
                yield top
            continue
        for root, dirs, files in os.walk(top):
            depth = Path(root).relative_to(HOME).parts
            dirs[:] = [d for d in dirs if d not in SKIP and len(depth) < MAX_DEPTH]
            for f in files:
                p = Path(root) / f
                job["checked"] += 1
                if want(p):
                    yield p
            if time.time() - t0 > MAX_SECS:
                job["cut"] = True
                return


def _small(p: Path) -> bool:
    try:
        return 0 < p.stat().st_size <= MAX_BYTES
    except OSError:
        return False


def _run_elevenlabs(job: dict) -> dict:
    from . import eleven
    tried: dict[str, str] = {}      # key -> where it was found
    reasons: list[str] = []
    mentions: list[str] = []

    def check(k: str, where: str):
        if k in tried:
            return None
        tried[k] = where
        job["stage"] = f"Checking a key from {where} with ElevenLabs…"
        try:
            return {"ok": True, "where": where, "voices": eleven.save_key(k)}
        except ValueError as e:
            reasons.append(f"{where}: {e}")
            return None

    job.update(stage="Looking in Claude's settings…", pct=5)
    if os.environ.get("ELEVENLABS_API_KEY", "").strip() and (hit := check(os.environ["ELEVENLABS_API_KEY"].strip(), "Neesmo's environment")):
        return hit
    for p in _claude_places():
        for k in _el_candidates(_read(p)):
            if hit := check(k, _tilde(p)):
                return hit
    job["stage"] = "Searching your folders…"

    def want(p: Path) -> bool:
        n = p.name.lower()
        return (p.suffix.lower() in EXT or n.startswith(".env") or "api_key" in n or "apikey" in n) and \
            not n.endswith((".jsonl", ".lock")) and _small(p)
    for p in _walk(job, want):
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        if not _EL_NAME.search(raw) and b"sk_" not in raw:
            continue
        ks = _el_candidates(raw.decode(errors="ignore"))
        if not ks and _EL_NAME.search(raw):
            mentions.append(_tilde(p))
        for k in ks:
            if hit := check(k, _tilde(p)):
                return hit
    job["pct"] = 95
    where = f"{job['checked']:,} files in your folders, plus Claude's settings, MCP configs and .env files"
    if tried:
        net = [r for r in reasons if "reach" in r]
        if net and len(net) == len(reasons):
            return {"ok": False, "msg": f"Found {len(tried)} possible key(s), but couldn't reach ElevenLabs to check them. "
                                        "Check the internet connection and try again."}
        return {"ok": False, "msg": f"Found {len(tried)} possible key(s), but ElevenLabs refused them: "
                                    + "; ".join(reasons[:3]) + ". The key may be old or deleted. Make a new one at "
                                    "elevenlabs.io › Profile › API keys and paste it here."}
    msg = f"Searched {where}. No ElevenLabs key is saved on this computer."
    if mentions:
        msg += (f" {len(mentions)} file(s) use ELEVENLABS_API_KEY (like {mentions[0]}) but none holds the key itself. "
                "Your key probably lives only in a Claude cloud environment (claude.ai › Claude Code › environment "
                "settings). Those secrets are added on the way out and can't be read back, so Neesmo can't fetch them.")
    if job.get("cut"):
        msg += f" (The search stopped after {MAX_SECS} s, so some folders weren't checked.)"
    return {"ok": False, "msg": msg + " Copy the key from elevenlabs.io › Profile › API keys and paste it here."}


def _run_google(job: dict) -> dict:
    from . import youtube
    service: list[str] = []

    def use(p: Path) -> dict:
        youtube.SECRET.parent.mkdir(parents=True, exist_ok=True)
        youtube.SECRET.write_bytes(p.read_bytes())
        youtube.SECRET.chmod(0o600)
        return {"ok": True, "where": _tilde(p)}

    job.update(stage="Looking for client_secret files…", pct=5)
    f = youtube.find_client()
    if f and _google_kind(Path(f)) == "ok":
        return use(Path(f))
    job["stage"] = "Searching your folders…"
    for p in _walk(job, lambda p: p.suffix.lower() == ".json" and _small(p)):
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        if b"client_id" not in raw:
            continue
        kind = _google_kind(p)
        if kind == "ok":
            job["stage"] = f"Checking {_tilde(p)}…"
            return use(p)
        if kind == "service":
            service.append(_tilde(p))
    job["pct"] = 95
    msg = (f"Searched {job['checked']:,} files in your folders. No Google OAuth client file was found "
           "(a JSON file with \"installed\" or \"web\" and a client_id, usually named client_secret….json).")
    if service:
        msg += (f" Found a service-account key ({service[0]}), but YouTube uploads need an OAuth client "
                "(type \"Desktop app\"), not a service account.")
    if job.get("cut"):
        msg += f" (The search stopped after {MAX_SECS} s, so some folders weren't checked.)"
    return {"ok": False, "msg": msg + " Open \"How do I get this file?\" to make one, then choose it here."}


def _job(kind: str, job: dict):
    try:
        res = _run_elevenlabs(job) if kind == "elevenlabs" else _run_google(job)
    except Exception as e:   # never leave the UI waiting
        res = {"ok": False, "msg": f"The search broke: {type(e).__name__}: {e}"}
    job.update(result=res, done=True, pct=100 if res.get("ok") else job["pct"], t_end=time.time())


def start(kind: str) -> dict:
    with _LOCK:
        j = _JOBS.get(kind)
        if j and not j["done"]:
            return status(kind)
        _JOBS[kind] = j = {"stage": "Starting…", "pct": 0, "checked": 0, "done": False, "result": None, "t": time.time()}
    threading.Thread(target=_job, args=(kind, j), daemon=True).start()
    return status(kind)


def status(kind: str) -> dict:
    j = _JOBS.get(kind)
    if not j:
        return {"running": False, "done": False}
    out = {"running": not j["done"], "done": j["done"], "stage": j["stage"], "pct": round(j["pct"], 1),
           "checked": j["checked"], "secs": round((j.get("t_end") or time.time()) - j["t"])}
    if j["done"]:
        out["result"] = j["result"]
    return out


def fetch(kind: str) -> dict:
    """Run the search in this thread (command line)."""
    j = {"stage": "", "pct": 0, "checked": 0, "done": False, "result": None, "t": time.time()}
    _job(kind, j)
    return j["result"]


if __name__ == "__main__":
    print(json.dumps({k: v for k, v in fetch(sys.argv[1]).items() if k != "voices"}))
