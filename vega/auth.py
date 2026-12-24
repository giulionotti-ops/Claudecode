"""Password login with remembered devices (product mode only).

Off unless NEESMO_AUTH=1, so a private Neesmo behind Tailscale keeps working as before.
On: the first visit sets the owner password (with the one-time setup code printed in the server log),
then each device logs in once and gets a long-lived cookie. Devices can be listed and signed out.
"""
import datetime
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

ENABLED = os.environ.get("NEESMO_AUTH", "") == "1"
DIR = Path(os.environ.get("NEESMO_DIR", Path.home() / ".config" / "neesmo"))
FILE = DIR / "auth.json"
COOKIE = "neesmo_device"
DEVICE_DAYS = int(os.environ.get("NEESMO_DEVICE_DAYS", 365))
_lock = threading.Lock()
_fails: dict[str, list[float]] = {}
_flock = threading.Lock()   # guards _fails, so guesses sent all at once can't slip past the counter
MAX_TRIES, ALL_TRIES = 5, 30   # per address, and across all addresses, every 10 minutes
SETUP_CODE = secrets.token_hex(6) if ENABLED else ""


def _load() -> dict:
    try:
        return json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {"password": None, "devices": []}


def _save(d: dict) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, FILE)


def _hash_pw(pw: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1)
    return salt.hex() + "$" + h.hex()


def _check_pw(pw: str, stored: str) -> bool:
    salt, _, h = stored.partition("$")
    return hmac.compare_digest(_hash_pw(pw, bytes.fromhex(salt)).partition("$")[2], h)


def _tok_hash(tok: str) -> str:
    return hashlib.sha256(tok.encode()).hexdigest()


def has_password() -> bool:
    return bool(_load().get("password"))


def _recent(key: str, now: float) -> list[float]:
    ts = [t for t in _fails.get(key, []) if now - t < 600]
    if ts:
        _fails[key] = ts
    else:
        _fails.pop(key, None)
    return ts


def limited(ip: str) -> bool:
    """At most 5 wrong passwords per 10 minutes per address."""
    with _flock:
        return len(_recent(ip, time.time())) >= MAX_TRIES


def _reserve(*keys: str) -> float:
    """Counts a try before the password is checked, so parallel guesses can't all pass. Raises when over the limit."""
    with _flock:
        now = time.time()
        if len(_fails) > 2000:   # many addresses: drop the stale ones
            for k in list(_fails):
                _recent(k, now)
        for k in keys:
            if len(_recent(k, now)) >= (ALL_TRIES if k == "*" else MAX_TRIES):
                raise PermissionError("too many tries, wait 10 minutes")
        for k in keys:
            _fails.setdefault(k, []).append(now)
        return now


def _unreserve(t: float, *keys: str) -> None:
    """The password was right: that try doesn't count."""
    with _flock:
        for k in keys:
            try:
                _fails[k].remove(t)
            except (KeyError, ValueError):
                pass
            _recent(k, time.time())


def _new_device(d: dict, name: str) -> str:
    tok, now = secrets.token_urlsafe(32), time.time()
    d["devices"].append({"id": secrets.token_hex(6), "name": (name or "Device")[:60], "hash": _tok_hash(tok),
                         "created": now, "seen": now})
    return tok


def setup(code: str, pw: str, name: str) -> str:
    """Set the owner password the first time. Returns a device token."""
    if len(pw) < 8:
        raise ValueError("use at least 8 characters")
    with _lock:
        d = _load()
        if d.get("password"):
            raise ValueError("password already set")
        try:   # one shared counter: the code can't be guessed from many addresses
            t = _reserve("setup")
        except PermissionError as e:
            raise ValueError(str(e))
        if not hmac.compare_digest(code.strip().lower().encode(), SETUP_CODE.encode()):
            raise ValueError("wrong setup code (see the Neesmo server log)")
        _unreserve(t, "setup")
        d["password"] = _hash_pw(pw)
        tok = _new_device(d, name)
        _save(d)
        return tok


def login(ip: str, pw: str, name: str) -> str:
    t = _reserve(ip, "*")
    with _lock:
        stored = _load().get("password")
    if not stored or not _check_pw(pw, stored):   # the slow hash runs outside the lock: other requests don't wait
        raise ValueError("wrong password")
    _unreserve(t, ip, "*")
    with _lock:
        d = _load()
        tok = _new_device(d, name)
        _save(d)
        return tok


def device_for(tok: str | None) -> dict | None:
    if not tok:
        return None
    h = _tok_hash(tok)
    with _lock:
        d = _load()
        dev = next((x for x in d["devices"] if hmac.compare_digest(x["hash"], h)), None)
        if dev is None or time.time() - dev["seen"] > DEVICE_DAYS * 86400:
            return None
        if time.time() - dev["seen"] > 3600:  # keep "last seen" fresh without writing on every request
            dev["seen"] = time.time()
            _save(d)
        return dev


def devices(current: dict | None) -> list[dict]:
    fmt = lambda t: datetime.datetime.fromtimestamp(t).strftime("%d %b %Y")
    return [{"id": x["id"], "name": x["name"], "created": fmt(x["created"]), "seen": fmt(x["seen"]),
             "current": bool(current and current["id"] == x["id"])} for x in _load()["devices"]]


def forget(dev_id: str) -> bool:
    with _lock:
        d = _load()
        kept = [x for x in d["devices"] if x["id"] != dev_id]
        found = len(kept) < len(d["devices"])
        d["devices"] = kept
        _save(d)
        return found


def change_password(old: str, new: str, keep: str | None = None) -> None:
    """Sets a new password and signs out every device except `keep` (the one changing it)."""
    if len(new) < 8:
        raise ValueError("use at least 8 characters")
    try:
        t = _reserve("password")
    except PermissionError as e:
        raise ValueError(str(e))
    with _lock:
        d = _load()
        if not d.get("password") or not _check_pw(old, d["password"]):
            raise ValueError("wrong password")
        _unreserve(t, "password")
        d["password"] = _hash_pw(new)
        d["devices"] = [x for x in d["devices"] if x["id"] == keep]
        _save(d)


def _try_login(ip: str) -> str:
    try:
        login(ip, "wrong-guess", ""); return "ok"
    except PermissionError:
        return "limited"
    except ValueError:
        return "wrong"


if __name__ == "__main__":  # self-check: python3 auth.py
    import tempfile
    DIR = Path(tempfile.mkdtemp()); FILE = DIR / "a.json"; SETUP_CODE = "abcd1234"
    try:
        setup("nope", "longpassword", "x"); raise SystemExit("bad code accepted")
    except ValueError:
        pass
    t = setup("ABCD1234", "longpassword", "iPhone")
    assert device_for(t)["name"] == "iPhone" and device_for("x") is None
    t2 = login("1.1.1.1", "longpassword", "Laptop")
    assert len(devices(device_for(t2))) == 2
    for _ in range(5):
        try: login("2.2.2.2", "wrong", "")
        except ValueError: pass
    assert limited("2.2.2.2")
    try: login("2.2.2.2", "longpassword", ""); raise SystemExit("limit ignored")
    except PermissionError: pass
    from concurrent.futures import ThreadPoolExecutor   # 20 guesses at once: only 5 get checked
    with ThreadPoolExecutor(20) as ex:
        res = list(ex.map(lambda _: _try_login("4.4.4.4"), range(20)))
    assert res.count("wrong") == 5 and res.count("limited") == 15, res
    assert forget(device_for(t)["id"]) and device_for(t) is None
    change_password("longpassword", "newpassword1", device_for(t2)["id"]); login("3.3.3.3", "newpassword1", "")
    assert device_for(t2) and len(devices(None)) == 2
    change_password("newpassword1", "newpassword2"); assert device_for(t2) is None
    for _ in range(5):
        try: change_password("wrong", "newpassword3")
        except ValueError: pass
    assert limited("password")
    print("ok")
