"""Read-only status of the server's Claude agents for Neesmo's agent cards and report view.

Sources (all local, nothing is sent anywhere): each project's newest Claude Code transcript in
~/.claude/projects, its git checkout, and whether a Remote Control worker process runs in it.
"""
import datetime
import json
import os
import re
import subprocess
import time
from collections import Counter
from pathlib import Path

HOME = Path.home()
NEESMO_DIR = Path(os.environ.get("NEESMO_DIR", HOME / ".config" / "neesmo"))
CONFIG = NEESMO_DIR / "agents.json"   # made by the setup wizard / Settings → Agents
AGENT_HOME = Path(os.environ.get("NEESMO_AGENT_HOME", HOME / "neesmo-agents"))  # default folder for new agents
COLORS = ["#EF8746", "#E5674F", "#E2AE4A", "#7FAF7A", "#5FA8A0", "#6E9CC9", "#9D86C4", "#D9829B"]


def _private() -> dict:
    try:
        d = json.loads((NEESMO_DIR / "private.json").read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


PRIVATE = _private()   # the owner's own setup (never shipped); without agents.json a product copy has no agents
DEFAULTS = PRIVATE.get("agents") if isinstance(PRIVATE.get("agents"), list) else []
_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,23}$")
ORDER = NEESMO_DIR / "agent_order.json"  # drag-and-drop card order


def _raw() -> list[dict]:
    try:
        items = json.loads(CONFIG.read_text())
        return items if isinstance(items, list) else DEFAULTS
    except (OSError, ValueError):
        return DEFAULTS


def load() -> list[dict]:
    items = _raw()
    try:
        order = json.loads(ORDER.read_text())
    except (OSError, ValueError):
        return items
    rank = {a: i for i, a in enumerate(order) if isinstance(a, str)} if isinstance(order, list) else {}
    return sorted(items, key=lambda a: rank.get(a.get("id"), len(rank)))


def set_order(ids: list[str]) -> list[str]:
    known = [a["id"] for a in _raw()]
    order = [i for i in dict.fromkeys(ids) if i in known] + [i for i in known if i not in ids]
    NEESMO_DIR.mkdir(parents=True, exist_ok=True)
    tmp = ORDER.with_suffix(".tmp")
    tmp.write_text(json.dumps(order))
    os.replace(tmp, ORDER)
    _cache.clear()
    return order


def configured() -> bool:
    return CONFIG.exists()


def instructions(a: dict) -> str:
    """The dedicated agent's brief: what it is for and how it finishes a job."""
    return (a.get("instructions") or "").strip() or (
        f"You are {a['name']}, a dedicated Neesmo agent. Your job area: {a.get('role') or a['name']}. "
        "When given a task, finish it end to end on your own: work out the steps, do them, check the result works, "
        "and commit your work if this folder is a git repository. Ask the owner only for things that cost money, "
        "publish something, or delete data. "
        "When you are unsure what the owner wants, ask through a Neesmo review with pictures of the options (mockups, frames, test renders) "
        "so the owner sees what you are asking about: run curl -s -X POST http://127.0.0.1:8080/api/reviews -H 'Content-Type: application/json' "
        "-H \"X-Neesmo-Hook: $(cat ~/.config/neesmo/hook_token)\" -d '{\"title\":\"<short question>\",\"name\":\"<what it is about>\",\"details\":\"<options>\",\"media\":[\"/abs/path/a.png\"],\"agent\":\"<this folder>\"}'. "
        "Everything the owner will read (questions, review titles, reports) is one or two plain sentences in the owner's language: "
        "no code, commands, file paths, JSON, flags or tech jargon; keep technical detail in the hidden details field. "
        "End with a 2-3 line report: what you did, what is left, and anything the owner must do.")


def save(items: list[dict]) -> list[dict]:
    """Validate and store the agent list. New agents get a folder under ~/neesmo-agents."""
    out, seen = [], set()
    for i, raw in enumerate(items[:16]):
        name = str(raw.get("name", "")).strip()[:40]
        aid = str(raw.get("id") or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"))[:24]
        if not name or not _ID.match(aid):
            raise ValueError(f"agent {i + 1}: give it a name that starts with a letter or number")
        if aid in seen:
            raise ValueError(f"{name}: another agent already uses this name")
        seen.add(aid)
        folder = Path(os.path.expanduser(str(raw.get("folder") or AGENT_HOME / aid))).resolve()
        if folder != HOME and HOME not in folder.parents:
            raise ValueError(f"{name}: folder must be inside {HOME}")
        folder.mkdir(parents=True, exist_ok=True)
        color = str(raw.get("color") or COLORS[i % len(COLORS)])
        if not re.match(r"^#[0-9a-fA-F]{6}$", color):
            raise ValueError(f"{name}: colour must look like #33ff99")
        out.append({"id": aid, "name": name, "folder": str(folder), "role": str(raw.get("role", "")).strip()[:120],
                    "short": (str(raw.get("short") or name.split()[0]).strip())[:10], "color": color,
                    "instructions": str(raw.get("instructions", "")).strip()[:4000],
                    **({"hidden": True} if raw.get("hidden") else {}), **({"dev": True} if raw.get("dev") else {}),
                    **({"kind": "channel"} if raw.get("kind") == "channel" else {})})
    NEESMO_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(out, indent=1))
    _cache.clear()
    return out


def folders() -> dict[str, Path]:
    return {a["id"]: Path(a["folder"]) for a in load()}


def _get(aid: str) -> dict | None:
    return next((a for a in load() if a["id"] == aid), None)


TAIL_BYTES = 6 * 1024 * 1024   # enough for today's activity without reading whole multi-MB logs
_cache: dict[str, tuple[float, dict]] = {}


_sess: tuple[float, list[dict]] = (0.0, [])


def _sessions() -> list[dict]:
    """The Claude session files, read once a second at most (every agent card and chat poll asks)."""
    global _sess
    if time.monotonic() - _sess[0] < 1.0:
        return _sess[1]
    out = []
    for f in (HOME / ".claude" / "sessions").glob("*.json"):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(d, dict):
            out.append(d)
    _sess = (time.monotonic(), out)
    return out


def _live_session(folder: Path) -> str | None:
    """Id of the conversation a running interactive Claude session (terminal or Claude app) has open in this folder,
    so Neesmo shows the same conversation the app shows. The most recently active one wins."""
    best = None
    for d in _sessions():
        try:
            if d.get("cwd") != str(folder) or d.get("kind") != "interactive" or not Path(f"/proc/{d['pid']}").exists():
                continue
            key = int(d.get("updatedAt") or d.get("startedAt") or 0)
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if d.get("sessionId") and (best is None or key > best[0]):
            best = (key, d["sessionId"])
    return best[1] if best else None


def _log_file(folder: Path) -> Path | None:
    d = HOME / ".claude" / "projects" / ("-" + str(folder).strip("/").replace("/", "-"))
    sid = _live_session(folder)
    if sid and (d / f"{sid}.jsonl").is_file():
        return d / f"{sid}.jsonl"
    logs = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True) if d.exists() else []
    for p in logs:  # skip the nightly chat-refresh helper's own chats
        with open(p, "rb") as f:
            if b"NIGHTLY-CHAT-REFRESH" not in f.read(30000):
                return p
    return None


def _entries(path: Path) -> list[dict]:
    size = path.stat().st_size
    with open(path, "rb") as f:
        if size > TAIL_BYTES:
            f.seek(size - TAIL_BYTES)
            f.readline()  # skip the partial first line
        raw = f.read()
    out = []
    for line in raw.splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


_procs: tuple[float, dict[str, tuple[bool, list[str]]]] = (0.0, {})


def _proc_map() -> dict[str, tuple[bool, list[str]]]:
    """One /proc walk for all folders, reused for a second: polls for many agents no longer rescan every process."""
    global _procs
    if time.monotonic() - _procs[0] < 1.0:
        return _procs[1]
    out: dict[str, tuple[bool, list[str]]] = {}
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            cwd = os.readlink(f"/proc/{pid}/cwd")
            raw = Path(f"/proc/{pid}/cmdline").read_bytes()
            argv = raw.split(b"\0")
            if b"--sdk-url" in raw:
                out[cwd] = (True, out.get(cwd, (False, []))[1])
            elif b"claude" in b" ".join(argv[:2]) and not {b"-p", b"--print", b"remote-control"} & set(argv):
                tty = os.readlink(f"/proc/{pid}/fd/0")
                if tty.startswith("/dev/pts/"):
                    w, t = out.get(cwd, (False, []))
                    out[cwd] = (w, t + [tty])
        except OSError:
            continue
    _procs = (time.monotonic(), out)
    return out


def scan(folder: Path) -> tuple[bool, list[str]]:
    """(a Remote Control worker runs here, terminals of interactive claude sessions here: not -p runs, not Remote Control)."""
    w, t = _proc_map().get(str(folder), (False, []))
    return w, list(t)


def _online(folder: Path) -> bool:
    worker, ttys = scan(folder)
    return worker or bool(ttys)


def _git(folder: Path, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _ts(e: dict) -> datetime.datetime | None:
    try:
        return datetime.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).astimezone()
    except (KeyError, ValueError, AttributeError):
        return None


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


RELAY_TAG = "[Owner, typed in Neesmo]"


def _owner_relay(t: str) -> str | None:
    """The owner's words when Neesmo passed them to a session it can't type into; None otherwise."""
    m = re.search(r"<cross-session-message[^>]*>\s*" + re.escape(RELAY_TAG) + r"\n(.*?)\s*</cross-session-message>", t, re.S)
    return m.group(1) if m else None


def _note(t: str) -> str | None:
    """Claude Code's own machine messages (a helper finished, another session wrote) as one plain line. None for the owner's words."""
    t = t.strip()
    if _owner_relay(t) is not None:
        return None
    if t.startswith("<task-notification"):
        m = re.search(r"<summary>(.*?)</summary>", t, re.S)
        s = m.group(1).strip() if m else ""
        bad = bool(re.search(r"\b(failed|error|killed|terminated|exit code [1-9])", s))
        job = re.match(r'Agent "(.*?)"', s)
        if job:
            return ("Helper stopped early: " if bad else "Helper finished: ") + job.group(1)[:120]
        return "A background task failed" if bad else "A background task finished"
    if t.startswith("Another Claude session sent a message:") or t.startswith("<agent-message"):
        return "A helper reported back" if "[Subagent hand-back]" in t else "Another agent sent a message"
    if t.startswith("<cross-session-message"):
        body = t.split("\n\n", 1)[-1].rsplit("</cross-session-message>", 1)[0].strip()
        return "Message from another agent: " + body[:600]
    if t.startswith("This session is being continued from a previous conversation"):
        return "Long chat tidied up to save memory"
    if re.match(r"<[a-z][a-z-]*[ >]", t):   # any other tagged block is the tool talking to itself
        return ""
    return None


def _clean_prompt(t: str) -> str:
    """The owner's own words, or "" for anything Claude Code wrote into the conversation itself."""
    t = t.strip()
    own = _owner_relay(t)
    if own is not None:
        return own
    if _note(t) is not None:
        return ""
    if t.startswith("[Image"):
        return "(sent an image)"
    return t


def _tool_label(b: dict) -> str:
    i = b.get("input") or {}
    detail = i.get("description") or Path(i.get("file_path") or "").name or i.get("pattern") or i.get("query") or i.get("url") or ""
    return f"{b.get('name', '?')}: {str(detail)[:90]}".rstrip(": ")


def _hm(ts: datetime.datetime | None, fmt: str) -> str:
    return ts.strftime(fmt) if ts else ""


def _summarise(aid: str, name: str, folder: Path, role: str) -> dict:
    log, online = _log_file(folder), _online(folder)
    rep: dict = {"id": aid, "name": name, "role": role, "folder": str(folder), "online": online,
                 "status": "idle" if online else "offline"}
    if log is None:
        return rep
    entries = _entries(log)
    now = datetime.datetime.now().astimezone()
    today = now.date()
    last_ts, last_reply, last_reply_at, last_request, last_request_at = None, "", None, "", None
    requests, tools, model, stop, context = [], [], "", "", 0
    tool_counts, day = Counter(), Counter()
    for e in entries:
        t = e.get("type")
        ts = _ts(e)
        if t == "custom-title" and e.get("customTitle"):
            rep["name"] = e["customTitle"].replace(" (server)", "")
        if t not in ("user", "assistant") or e.get("isSidechain"):
            continue
        if ts:
            last_ts = ts
        msg = e.get("message") or {}
        content = msg.get("content")
        if t == "user":
            if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
                continue
            txt = _clean_prompt(_text(content))
            relayed = _note(_text(content)) or ""
            if relayed.startswith("Message from another agent: "):   # a job passed on by Neesmo counts as a request
                txt = relayed.split(": ", 1)[1]
            if not txt:
                continue
            last_request, last_request_at = txt, ts
            requests.append({"at": _hm(ts, "%d %b %H:%M"), "text": txt[:400]})
            if ts and ts.date() == today:
                day["requests"] += 1
        else:
            model = msg.get("model") or model
            stop = msg.get("stop_reason") or stop
            u = msg.get("usage") or {}
            ctx = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            if ctx:
                context = ctx
            if ts and ts.date() == today:
                day["output_tokens"] += u.get("output_tokens", 0)
                day["input_tokens"] += u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                day["cached_tokens"] += u.get("cache_read_input_tokens", 0)
            for b in content or []:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and b.get("text", "").strip():
                    last_reply, last_reply_at = b["text"].strip(), ts
                elif b.get("type") == "tool_use":
                    tools.append({"at": _hm(ts, "%H:%M"), "label": _tool_label(b)})
                    if ts and ts.date() == today:
                        tool_counts[b.get("name", "?")] += 1
                        day["tool_calls"] += 1
    age = (now - last_ts).total_seconds() if last_ts else None
    if online and (time.time() - log.stat().st_mtime < 45 or (stop == "tool_use" and age is not None and age < 900)):
        rep["status"] = "working"
    behind_ahead = _git(folder, "rev-list", "--left-right", "--count", "@{u}...HEAD").split()
    commits = [dict(zip(("hash", "ago", "subject"), l.split("\x1f", 2)))
               for l in _git(folder, "log", "-8", "--format=%h\x1f%cr\x1f%s").splitlines() if l]
    changed = [l for l in _git(folder, "status", "--porcelain").splitlines() if l]
    rep.update({
        "last_active": last_ts.isoformat() if last_ts else None,
        "last_active_ago": _ago(age),
        "model": model, "context_tokens": context,
        "last_reply": last_reply[:2000], "last_reply_at": _hm(last_reply_at, "%d %b %H:%M"),
        "last_request": last_request[:600], "last_request_at": _hm(last_request_at, "%d %b %H:%M"),
        "requests": requests[-6:][::-1], "tools": tools[-12:][::-1],
        "today": dict(day), "tool_counts": tool_counts.most_common(6),
        "git": {"branch": _git(folder, "branch", "--show-current"), "commits": commits,
                "uncommitted": len(changed), "unpushed": int(behind_ahead[1]) if len(behind_ahead) == 2 else None},
    })
    return rep


def _ago(sec: float | None) -> str:
    if sec is None:
        return "never"
    if sec < 60:
        return "just now"
    for unit, n in (("d", 86400), ("h", 3600), ("m", 60)):
        if sec >= n:
            return f"{int(sec // n)}{unit} ago"
    return ""


def report(aid: str, a: dict | None = None) -> dict | None:
    a = a or _get(aid)
    if a is None:
        return None
    folder = Path(a["folder"])
    log = _log_file(folder)
    key = (log.stat().st_mtime if log else 0, _online(folder))
    hit = _cache.get(aid)
    if hit and hit[0] == key and time.time() - hit[1]["_at"] < 60:
        return hit[1]
    rep = _summarise(aid, a["name"], folder, a.get("role", ""))
    rep.update(color=a.get("color"), short=a.get("short"), dev=bool(a.get("dev")))
    rep["_at"] = time.time()
    _cache[aid] = (key, rep)
    return rep


def overview() -> list[dict]:
    keep = ("id", "name", "role", "online", "status", "last_active_ago", "last_reply", "model", "today", "git",
            "color", "short", "dev")
    out = []
    for a in load():
        if a.get("hidden"):
            continue
        r = report(a["id"], a) or {}
        card = {k: r.get(k) for k in keep}
        card["last_reply"] = (card.get("last_reply") or "")[:160]
        try:   # video channels: paused setting, and a video being made counts as working
            from studio import channel as _ch, state as _st
            if _ch.is_channel(a):
                card["paused"] = bool(_st.channel(a["id"]).get("paused"))
                if any(v.get("status") == "making" for v in _ch.queue(a["id"])):
                    card["status"] = "working"
        except Exception:
            pass
        out.append(card)
    return out
