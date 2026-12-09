""""The key is already on Claude": find an API key the owner already gave Claude, check it works, save it.

1. Plain look in the places Claude keeps keys (Claude Code settings `env`, MCP server configs, .env files).
2. Not there: a Claude helper looks for the FILE that holds it. It may only list file names (find, ls, grep -l),
   never print file contents, so the key itself never goes to a model.
3. Neesmo reads the key from that file here, checks it with the service, and saves it.

  python3 -m studio.keyfind elevenlabs|google
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import state

HOME = state.HOME
KINDS = {
    "elevenlabs": {"what": "an ElevenLabs API key (a variable like ELEVENLABS_API_KEY, or a value starting with sk_)",
                   "hint": "grep -rlE 'ELEVEN|elevenlabs|XI_API_KEY'"},
    "google": {"what": "a Google OAuth client file for YouTube (JSON with \"installed\" or \"web\" and a client_id, "
                       "often named client_secret*.json)",
               "hint": "grep -rl --include='*.json' 'client_secret'"},
}
_EL = re.compile(r"(?:ELEVEN_?LABS_?API_?KEY|ELEVEN_API_KEY|XI_API_KEY|xi-api-key)[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-]{20,128})", re.I)
_SK = re.compile(r"\bsk_[a-f0-9]{40,64}\b")


def _claude_places() -> list[Path]:
    out = [HOME / ".claude" / "settings.json", HOME / ".claude" / "settings.local.json", HOME / ".claude.json",
           HOME / ".mcp.json", HOME / ".env", HOME / ".config" / "elevenlabs" / "api_key"]
    out += sorted(HOME.glob("*/.mcp.json"))[:40] + sorted(HOME.glob("*/.env"))[:40] + sorted(HOME.glob("*/.claude/settings*.json"))[:40]
    return [p for p in out if p.is_file()]


def _read(p: Path) -> str:
    try:
        return p.read_text(errors="ignore")[:2_000_000]
    except OSError:
        return ""


def _el_candidates(text: str) -> list[str]:
    seen = []
    for k in [m.group(1) for m in _EL.finditer(text)] + _SK.findall(text):
        if k not in seen and not re.fullmatch(r"(?i)(your|xxx|changeme|placeholder)[\w-]*", k):
            seen.append(k)
    return seen


def _google_ok(p: Path) -> bool:
    try:
        j = json.loads(_read(p))
        return isinstance(j, dict) and any(isinstance(j.get(k), dict) and j[k].get("client_id") for k in ("installed", "web"))
    except ValueError:
        return False


def _try(kind: str, files: list[Path]) -> dict | None:
    from . import eleven, youtube
    for f in files:
        f = f.expanduser()
        if not f.is_file() or not f.resolve().is_relative_to(HOME.resolve()):
            continue
        if kind == "google":
            if _google_ok(f):
                youtube.SECRET.parent.mkdir(parents=True, exist_ok=True)
                youtube.SECRET.write_bytes(f.read_bytes())
                youtube.SECRET.chmod(0o600)
                return {"ok": True, "where": str(f).replace(str(HOME), "~", 1)}
            continue
        for k in _el_candidates(_read(f)):
            try:
                v = eleven.save_key(k)   # checks the key with ElevenLabs before saving
            except ValueError:
                continue
            return {"ok": True, "where": str(f).replace(str(HOME), "~", 1), "voices": v}
    return None


def _ask_claude(kind: str) -> list[Path]:
    """Ask a Claude helper which files hold the key. It can only list names, not read contents."""
    claude = shutil.which("claude") or str(HOME / ".local" / "bin" / "claude")
    k = KINDS[kind]
    prompt = (f"The owner says {k['what']} is already on this computer, somewhere Claude has it (Claude Code settings, "
              f"an MCP server config, a .env file, a project folder...). Search under {HOME} and find the file(s) that "
              f"contain it. You may only list file names: use find, ls and grep -l (e.g. {k['hint']} <folder>); skip "
              "node_modules, .git, .cache and .venv. Never print or read file contents. Reply with JSON only: "
              '{"files": ["/full/path", ...]} (best match first, at most 5; empty list if none).')
    tools = ["Glob", "Bash(find:*)", "Bash(ls:*)", "Bash(grep -l:*)", "Bash(grep -rl:*)", "Bash(grep -rlE:*)", "Bash(grep -rli:*)"]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            r = subprocess.run([claude, "-p", prompt, "--model", "haiku", "--output-format", "json",
                                "--allowedTools", ",".join(tools), "--disallowedTools", "Read,Grep,Edit,Write,WebFetch,WebSearch",
                                "--add-dir", str(HOME), "--settings", json.dumps({"enabledPlugins": {}})],
                               cwd=tmp, capture_output=True, text=True, timeout=180)
            res = str(json.loads(r.stdout or "{}").get("result") or "")
            m = re.search(r"\{.*\}", res, re.S)
            return [Path(x) for x in json.loads(m.group(0)).get("files", [])][:5] if m else []
        except (subprocess.TimeoutExpired, ValueError, OSError, AttributeError):
            return []


def fetch(kind: str) -> dict:
    if kind not in KINDS:
        return {"ok": False, "msg": "Unknown key."}
    if kind == "google":
        from . import youtube
        f = youtube.find_client()
        hit = _try(kind, [Path(f)] if f else []) or _try(kind, _claude_places())
    else:
        hit = _try(kind, _claude_places())
    hit = hit or _try(kind, _ask_claude(kind))
    if hit:
        return hit
    name = "ElevenLabs key" if kind == "elevenlabs" else "Google key file"
    return {"ok": False, "msg": f"Claude couldn't find a working {name} on this computer. Paste it here instead."}


if __name__ == "__main__":
    print(json.dumps({k: v for k, v in fetch(sys.argv[1]).items() if k != "voices"}))
