"""Pinterest references: the owner's Pinterest login (asked at first setup, or later in Settings) lets neesmo
search Pinterest for reference images whenever a video needs more, or when the owner gave no image.

    python3 -m studio.pinterest refs videos/<NNN> "query" ["query" ...] [--n 12]

Saves videos/NNN/refs/pinterest-<query>/01.jpg..., sheet.jpg (numbered) and refs.json (pin links).
The login lives in ~/.config/neesmo/studio/pinterest/ (mode 600); it is never printed, logged or backed up.
Without a login the search still runs logged out (fewer, less personal results).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from . import state

D = state.DIR / "pinterest"
LOGIN = D / "login.json"       # {"email", "password"}: only the headless browser reads it
SESSION = D / "session.json"   # the browser's cookies after a good login
JS = Path(__file__).resolve().parent / "pinterest_browser.mjs"


def _private_write(p: Path, text: str) -> None:
    D.mkdir(parents=True, exist_ok=True)
    os.chmod(D, 0o700)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(text)


def _node(*args: str, timeout: int = 180) -> dict:
    if not shutil.which("node"):
        return {"ok": False, "error": "Node.js is missing (Settings > System > install)."}
    try:
        r = subprocess.run(["node", str(JS), *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Pinterest took too long to answer."}
    for line in reversed(r.stdout.strip().splitlines()):
        try:
            return json.loads(line)
        except ValueError:
            continue
    return {"ok": False, "error": "The browser did not start (Playwright missing? Settings > System > install)."}


def status() -> dict:
    email = ""
    try:
        email = json.loads(LOGIN.read_text()).get("email", "")
    except (OSError, ValueError):
        pass
    masked = re.sub(r"(^.).*(@.*$)", r"\1***\2", email) if email else ""
    return {"connected": SESSION.exists(), "email": masked}


def connected() -> bool:
    return SESSION.exists()


def connect(email: str, password: str) -> dict:
    """Log in once in a headless browser and keep the session. Returns {connected, email} or raises ValueError."""
    email, password = email.strip(), password
    if "@" not in email and not re.fullmatch(r"[A-Za-z0-9_.]{3,}", email):
        raise ValueError("Use the email (or username) you log in to Pinterest with.")
    if not password:
        raise ValueError("Type your Pinterest password.")
    _private_write(LOGIN, json.dumps({"email": email, "password": password}))
    tmp = D / "session.new.json"
    r = _node("login", str(LOGIN), str(tmp))
    if not r.get("ok"):
        tmp.unlink(missing_ok=True)
        LOGIN.unlink(missing_ok=True)
        raise ValueError(r.get("error") or "Pinterest did not accept the login.")
    tmp.replace(SESSION)
    os.chmod(SESSION, 0o600)
    return status()


def forget() -> dict:
    for p in (LOGIN, SESSION):
        p.unlink(missing_ok=True)
    return status()


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48] or "refs"


def refs(vdir: Path, query: str, n: int = 12) -> dict:
    """Up to n Pinterest images for `query` into videos/NNN/refs/pinterest-<query>/ with a numbered sheet.
    Never raises for a Pinterest problem: returns {ok: False, error}."""
    d = Path(vdir) / "refs" / f"pinterest-{_slug(query)}"
    r = _node("search", str(SESSION) if SESSION.exists() else "-", query, str(n))
    if not r.get("ok") or not r.get("pins"):
        return {"ok": False, "query": query, "error": r.get("error") or "no pins found"}
    if r.get("logged_in") is False and SESSION.exists():   # the saved session ran out: log in again, once
        if LOGIN.exists() and _node("login", str(LOGIN), str(SESSION)).get("ok"):
            r = _node("search", str(SESSION), query, str(n))
    d.mkdir(parents=True, exist_ok=True)
    for old in [*d.glob("[0-9][0-9].jpg"), d / "sheet.jpg"]:   # a re-run replaces the old set
        old.unlink(missing_ok=True)
    files, meta = [], []
    for pin in r.get("pins", [])[:n]:
        f = d / f"{len(files) + 1:02d}.jpg"
        try:
            req = urllib.request.Request(pin["img"], headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.pinterest.com/"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            if len(data) < 2000:
                continue
            f.write_bytes(data)
        except Exception:
            continue
        files.append(f)
        meta.append({"n": len(files), "file": f.name, "pin": pin.get("url") or "", "image": pin["img"],
                     "title": pin.get("title") or "", "source": "Pinterest (reference only: do not copy, do not post)"})
    if not files:
        return {"ok": False, "query": query, "error": "the images did not download"}
    from .artrefs import _sheet
    _sheet(files, d / "sheet.jpg")
    out = {"ok": True, "query": query, "dir": str(d), "sheet": str(d / "sheet.jpg"), "logged_in": r.get("logged_in"),
           "refs": meta}
    (d / "refs.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    return out


def main(argv: list[str]) -> int:
    if len(argv) >= 3 and argv[0] == "refs":
        n = 12
        if "--n" in argv:
            i = argv.index("--n")
            n = int(argv[i + 1])
            del argv[i:i + 2]
        for q in argv[2:]:
            r = refs(Path(argv[1]), q, n)
            print(f"{q}: {len(r['refs'])} images -> {r['sheet']}" if r["ok"] else f"{q}: {r['error']}")
        return 0
    if argv[:1] == ["status"]:
        print(json.dumps(status()))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
