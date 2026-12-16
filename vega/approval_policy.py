"""Which permission prompts Neesmo answers itself and which it shows the owner.

Routine work (reading, searching, edits and scripts inside the agent's own folder or /tmp) is
allowed silently. Only video publishing and genuinely risky actions reach the owner, each with
one plain sentence (`ask`, English) plus a key and target the app translates into its language.
"""
import os
import re
import shlex
from pathlib import Path

SAFE_TOOLS = {"Read", "Glob", "Grep", "LS", "NotebookRead", "Monitor", "TaskStop", "TaskOutput", "TaskList",
              "TaskGet", "TaskCreate", "TaskUpdate", "TodoWrite", "WebFetch", "WebSearch", "ToolSearch", "Skill",
              "Agent", "Task", "BashOutput", "KillShell", "KillBash", "ExitPlanMode", "AskUserQuestion"}
WRITE_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
SECRET_RE = re.compile(r"(^|/)(\.env\b[^/]*|\.ssh|\.aws|\.gnupg|id_rsa\w*|api\.key|hook_token|owner\.key|vapid_private\.pem|[^/]*\.pem|[^/]*secret[^/]*|[^/]*credentials[^/]*|\.netrc|\.npmrc)(/|$)", re.I)
CONFIG_RE = re.compile(r"(^|/)(etc|\.claude/settings[^/]*|\.bashrc|\.profile|\.zshrc|\.bash_profile|crontab|authorized_keys)(/|$)")
PLATFORM_RE = re.compile(r"youtube|youtu\.be|tiktok|instagram|\breels?\b|facebook|\bshorts\b", re.I)
ACTION_RE = re.compile(r"(?<![A-Za-z])(upload\w*|publish\w*|post\w*|schedul\w*|videos\.insert)(?![A-Za-z])", re.I)
UPLOAD_SCRIPT_RE = re.compile(r"(?<![A-Za-z])(upload|publish)\w*\.(py|sh|js)\b|googleapis\.com/upload|open\.tiktokapis|graph\.facebook", re.I)
SPEND_RE = re.compile(r"runpodctl\s+(create|start|deploy)|runpod\w*\s+(create|start|deploy|pod)|api\.runpod\.(io|ai)|rest\.runpod|\bpodCreate|podFindAndDeploy|vast(ai)?\s+(create|launch)|elevenlabs.*(generate|text-to-speech)|api\.openai\.com|api\.anthropic\.com", re.I)
MESSAGE_RE = re.compile(r"\b(sendmail|mailx?|msmtp|swaks)\b|smtp|hooks\.slack\.com|api\.telegram\.org|discord(app)?\.com/api|twilio|api\.sendgrid", re.I)
SYSTEM_RE = re.compile(r"\b(systemctl|service\s+\w+\s+(start|stop|restart)|crontab|apt(-get)?\s+(install|remove|purge)|ufw|iptables|chown|mount|umount|useradd|passwd|visudo|ssh-keygen|reboot|shutdown)\b")
SECRET_CMD_RE = re.compile(r"(\.env\b|\.ssh/|\.aws/|id_rsa|api\.key|hook_token|owner\.key|vapid_private|\.netrc|printenv|\benv\b\s*(\||$)|secret|credentials)", re.I)
MUTATORS = {"rm", "mv", "cp", "tee", "chmod", "ln", "mkdir", "touch", "truncate", "dd", "rsync", "install", "rmdir", "unlink", "shred", "sed", "scp"}
TMP = ("/tmp", "/var/tmp")


def _inside(path: str, roots: list[str]) -> bool:
    p = os.path.normpath(path)
    return any(p == r or p.startswith(r.rstrip("/") + "/") for r in roots)


def _abs(tok: str, cwd: str) -> str:
    t = os.path.expanduser(tok.replace("$HOME", "~"))
    return os.path.normpath(t if os.path.isabs(t) else os.path.join(cwd or "/", t))


def _res(decision: str, kind: str = "", key: str = "", t: str = "", ask: str = "") -> dict:
    return {"decision": decision, "kind": kind, "key": key, "target": t, "ask": ask}


def _short(t: str, n: int = 60) -> str:
    t = " ".join(str(t).split())
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def _desc_sentence(name: str, desc: str, fallback: str) -> str:
    d = re.sub(r"[`*_#>\[\]{}]", "", desc or "").strip().rstrip(".")
    if d and len(d) <= 90:
        return f"{name} wants to {d[0].lower() + d[1:]}"
    return fallback


def classify(tool: str, inp: dict, cwd: str, folder: str | None, name: str, media: list[str] | None = None) -> dict:
    """decision is "allow" (answer silently) or "ask" (show the owner); kind is "video" or "risky"."""
    roots = [r for r in ([folder] if folder else []) + list(TMP) if r]
    in_scope = bool(folder) and _inside(cwd or "/", roots)
    if tool in ("Read", "Glob", "Grep"):
        p = _abs(str(inp.get("file_path") or inp.get("path") or ""), cwd) if (inp.get("file_path") or inp.get("path")) else ""
        if p and SECRET_RE.search(p):
            return _res("ask", "risky", "secret", p, f"{name} wants to read a keys or secrets file: {p}")
        return _res("allow")
    if tool in SAFE_TOOLS:
        if tool in ("WebFetch", "WebSearch") and SECRET_CMD_RE.search(json_str(inp)):
            return _res("ask", "risky", "secret", _short(json_str(inp)), f"{name} wants to send something that looks like a secret to the web")
        return _res("allow")
    if tool in WRITE_TOOLS:
        path = _abs(str(inp.get("file_path") or inp.get("notebook_path") or ""), cwd)
        if SECRET_RE.search(path) or CONFIG_RE.search(path):
            return _res("ask", "risky", "config", path, f"{name} wants to change a system or secrets file: {path}")
        if _inside(path, roots):
            return _res("allow")
        return _res("ask", "risky", "outside", path, f"{name} wants to write a file outside its own folder: {path}")
    if tool == "Bash":
        return _bash(inp, cwd, roots, in_scope, name, media or [])
    return _res("ask", "risky", "other", tool, f"{name} wants to use {tool}")


def json_str(inp: dict) -> str:
    import json
    return json.dumps(inp, ensure_ascii=False)


def _bash(inp: dict, cwd: str, roots: list[str], in_scope: bool, name: str, media: list[str]) -> dict:
    cmd, desc = str(inp.get("command", "")), str(inp.get("description", ""))
    low = cmd.lower()
    both = cmd + " " + desc
    if (PLATFORM_RE.search(both) and ACTION_RE.search(both)) or UPLOAD_SCRIPT_RE.search(cmd):
        what = _short(Path(media[0]).name) if media else _short(desc or cmd)
        return _res("ask", "video", "video", what, f"{name} wants to publish a video" + (f": {what}" if media else ""))
    if re.search(r"\bsudo\b", low):
        return _res("ask", "risky", "sudo", _short(cmd), _desc_sentence(name, desc, f"{name} wants to run a command as administrator") + " (uses sudo)")
    if re.search(r"\bgit\s+(\S+\s+)*push\b", low):
        return _res("ask", "risky", "push", _short(cmd), _desc_sentence(name, desc, f"{name} wants to push code to the internet") + " (git push)")
    if SPEND_RE.search(cmd):
        return _res("ask", "risky", "spend", _short(cmd), _desc_sentence(name, desc, f"{name} wants to use a paid service") + " (may cost money)")
    if MESSAGE_RE.search(cmd):
        return _res("ask", "risky", "message", _short(cmd), _desc_sentence(name, desc, f"{name} wants to send a message or email"))
    if SYSTEM_RE.search(cmd):
        return _res("ask", "risky", "config", _short(cmd), _desc_sentence(name, desc, f"{name} wants to change system settings"))
    if SECRET_CMD_RE.search(cmd):
        return _res("ask", "risky", "secret", _short(cmd), _desc_sentence(name, desc, f"{name} wants to touch keys or secrets"))
    if re.search(r"\bcurl\b|\bwget\b", low) and re.search(r"(\s-X\s*(POST|PUT|DELETE|PATCH)|\s(-d|--data\S*|-F|--form\S*|-T|--upload-file)\b)", cmd, re.I) \
            and not re.search(r"(localhost|127\.0\.0\.1)", cmd):
        return _res("ask", "risky", "message", _short(cmd), _desc_sentence(name, desc, f"{name} wants to send data to an outside service"))
    try:
        parts = [p for seg in re.split(r"&&|\|\||;|\n|\|", cmd) for p in [seg.strip()] if p]
    except Exception:
        parts = [cmd]
    for seg in parts:
        try:
            toks = shlex.split(seg)
        except ValueError:
            toks = seg.split()
        while toks and re.match(r"^\w+=", toks[0]):
            toks.pop(0)
        if not toks:
            continue
        prog = os.path.basename(toks[0])
        paths = [_abs(t, cwd) for t in toks[1:] if t and not t.startswith("-") and ("/" in t or t.startswith("~"))]
        redir = [_abs(m, cwd) for m in re.findall(r">>?\s*([^\s&|;<>]+)", seg) if not m.startswith("&")]
        outs = [p for p in paths if not _inside(p, roots)] if prog in MUTATORS else []
        outs += [p for p in redir if p != "/dev/null" and not _inside(p, roots)]
        if prog == "rm" or prog == "rmdir":
            targets = [_abs(t, cwd) for t in toks[1:] if not t.startswith("-")]
            bad = [p for p in targets if not _inside(p, roots) or p in roots or p in ("/", os.path.expanduser("~"))]
            if bad or not targets:
                tgt = _short(bad[0] if bad else seg)
                return _res("ask", "risky", "delete", tgt, _desc_sentence(name, desc, f"{name} wants to delete files outside its own folder: {tgt}"))
        elif outs:
            return _res("ask", "risky", "outside", _short(outs[0]), f"{name} wants to change files outside its own folder: {_short(outs[0])}")
    if in_scope:
        return _res("allow")
    return _res("ask", "risky", "run", _short(cmd), _desc_sentence(name, desc, f"{name} wants to run a command outside its own folder"))
