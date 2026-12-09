"""License keys, checked offline.

A key is "NEESMO-<payload>.<signature>" (base64url): payload JSON like {"id", "plan", "to", "issued"}, signature
Ed25519 over the payload bytes. Only the seller holds the private key, so no server is needed to check a key.

Every copy is a trial until it has a key. The seller's server holds owner.key: a signed key tied to that one machine.
Two kinds of key:
- Store keys (Polar, "NEESMO-YT-..." or "NEESMO-IG-..."): activated once online (one of 2 seats), re-checked weekly,
  30 days of grace offline. Removing the key frees the seat. The prefix says the edition (YT youtube, IG instagram).
- Signed keys (Stripe sales via scripts/seller, gifts, press, manual sales): checked offline, never call home.
  Stripe keys carry an "edition" field (youtube | instagram); the edition itself is set by the build (NEESMO_EDITION).

Seller side (keep the private key off the repo):
    python3 license.py issue --plan pro --to "Buyer name"
    python3 license.py check NEESMO-...
"""
import base64
import datetime
import hashlib
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

PUBLIC_KEY = "6q10xKeKwpPQR9GmAD5KbimjDo1xa2G28RUclx7oEwI="
PRIVATE_KEY = Path(os.environ.get("NEESMO_SELLER_KEY", Path.home() / ".config" / "neesmo-seller" / "license_private.pem"))
DIR = Path(os.environ.get("NEESMO_DIR", Path.home() / ".config" / "neesmo"))
FILE = DIR / "license.json"
TRIAL_DAYS = 14
# Polar sells the keys. The customer-portal license endpoints are public: no secret token ships in the app.
STORE = os.environ.get("NEESMO_POLAR_API", "https://api.polar.sh") + "/v1/customer-portal/license-keys"
POLAR_ORG = os.environ.get("NEESMO_POLAR_ORG", "2ebf20eb-accd-49e8-b82d-bba9486ddaa6")   # keys from other Polar shops are refused
CHECKOUT = "https://buy.stripe.com/fZu8wPgDbfiU6Xv9iY0Fi09"
BUY_URLS = {"youtube": CHECKOUT, "instagram": "https://buy.stripe.com/bJe4gz5Yx9YAepXdze0Fi08"}
BUY_URL = os.environ.get("NEESMO_BUY_URL") or BUY_URLS.get(os.environ.get("NEESMO_EDITION", "youtube"), BUY_URLS["youtube"])   # "Buy a key" in Settings
RECHECK_DAYS, GRACE_DAYS = 7, 30
_STOREKEY = re.compile(r"^NEESMO-(YT|IG)-[0-9A-Za-z-]{8,}$", re.I)   # Polar keys: prefix per edition, no "." (signed keys have one)
EDITION_OF = {"YT": "youtube", "IG": "instagram"}
OWNER_FILE = DIR / "owner.key"
MARK = Path.home() / ".local" / "state" / "neesmo" / "first"   # second copy of the trial start, outside the settings folder


def _host() -> str:
    """A fingerprint of this machine, so an owner key copied to another server is refused."""
    for f in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            return hashlib.sha256(("neesmo:" + Path(f).read_text().strip()).encode()).hexdigest()[:24]
        except OSError:
            pass
    return ""


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _owner() -> bool:
    try:
        p = verify(OWNER_FILE.read_text().strip())
        return p.get("plan") == "owner" and bool(p.get("host"))
    except (OSError, ValueError):
        return False


def _edition_file() -> Path:
    return DIR / "studio" / "state.json"


def _edition() -> str:
    """The install's edition, as the installer / app stores it (studio/state.json), else the build's env."""
    try:
        return json.loads(_edition_file().read_text()).get("edition") or os.environ.get("NEESMO_EDITION", "youtube")
    except (OSError, ValueError):
        return os.environ.get("NEESMO_EDITION", "youtube")


def _set_edition(ed: str) -> None:
    """A paid key decides the edition: a Socials key turns a copy installed as YouTube into Socials Studio."""
    f = _edition_file()
    try:
        st = json.loads(f.read_text())
    except (OSError, ValueError):
        st = {}
    if st.get("edition") != ed:
        st["edition"] = ed
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(st, indent=1))


def _note_edition(d: dict, key: str, owned: set) -> None:
    """Remember every edition a buyer activates on this install. Owning BOTH YouTube and
    Socials turns the install into a Director Studio (one video to every platform, shown as
    'Director'). Director is sticky: once earned it is never downgraded by a later single key."""
    te = _key_edition(key)
    if not te:
        try:
            p = verify(key, check_edition=False) or {}
            if p.get("plan") != "owner":
                te = p.get("edition")
        except ValueError:
            te = None
    if te in ("youtube", "instagram"):
        owned.add(te)
    if owned:
        d["editions"] = sorted(owned)
    if {"youtube", "instagram"} <= owned:
        _set_edition("director")


def verify(key: str, check_edition: bool = True) -> dict:
    """The key's payload, or ValueError."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    key = "".join(key.split())
    if not key.startswith("NEESMO-") or "." not in key:
        raise ValueError("that is not a Neesmo license key")
    body, _, sig = key[7:].partition(".")
    try:
        raw = _b64d(body)
        Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY)).verify(_b64d(sig), raw)
        data = json.loads(raw)
    except (InvalidSignature, ValueError):
        raise ValueError("this key is not valid")
    if data.get("expires") and data["expires"] < _today():
        raise ValueError(f"this key expired on {data['expires']}")
    if data.get("host") and data["host"] != _host():
        raise ValueError("this key belongs to another server")
    ed, mine = data.get("edition"), _edition()
    if check_edition and ed and mine != "director" and ed != mine and data.get("plan") != "owner":
        raise ValueError(f"this key is for {ed.title()} Studio, but this copy is {mine.title()} Studio")
    return data


def _today() -> str:
    return datetime.date.today().isoformat()


PRODUCT = not _owner()   # every copy is a product copy unless it holds the seller's owner key for this machine


def _store(action: str, **body) -> dict:
    """One call to Polar's license API. ValueError with a plain message on a refusal, OSError when offline."""
    import httpx
    try:
        r = httpx.post(f"{STORE}/{action}", json={**body, "organization_id": POLAR_ORG},
                       headers={"Accept": "application/json"}, timeout=15)
    except httpx.HTTPError as e:
        raise OSError(f"could not reach the store: {e}") from e
    if r.status_code == 204:
        return {}
    if r.status_code >= 500 or r.status_code in (401, 408, 429):   # store trouble, not a verdict on the key
        raise OSError(f"the store answered {r.status_code}")
    try:
        d = r.json()
    except ValueError:
        raise OSError(f"the store answered {r.status_code}")
    if r.status_code == 404:
        raise ValueError("this key is not valid")
    if r.status_code == 403:
        det = d.get("detail") if isinstance(d, dict) else None
        if isinstance(det, str) and "limit" not in det.lower():   # e.g. activations not set up on the Polar benefit
            raise ValueError(f"the store refused this key ({det}). Email assistance@neesmo.eu")
        raise ValueError("this key is already on 2 computers. Remove it from one of them, or email assistance@neesmo.eu")
    if r.status_code >= 400:
        det = d.get("detail") if isinstance(d, dict) else None
        raise ValueError(det if isinstance(det, str) else "this key is not valid")
    lk = d.get("license_key") or d
    if lk.get("status") and lk["status"] != "granted":   # refunded or disabled in Polar
        raise ValueError(f"this key is {lk['status']}")
    return d


def _who(d: dict) -> str:
    c = (d.get("license_key") or d).get("customer") or {}
    return c.get("name") or c.get("email") or ""


def _key_edition(key: str) -> str:
    m = _STOREKEY.match(key)
    return EDITION_OF[m.group(1).upper()] if m else ""


def _load() -> dict:
    try:
        return json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}


def _save(d: dict) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp")   # holds the license key: owner-only
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, FILE)


def _age(day) -> int:
    """Days since an ISO date; a missing or edited value counts as very old. A clock set back counts as old too."""
    try:
        n = (datetime.date.today() - datetime.date.fromisoformat(day)).days
    except (TypeError, ValueError):
        return 9999
    return n if n >= 0 else 9999


_lock = threading.Lock()


def _store_status(d: dict) -> dict:
    s = d["store"]
    if _age(s.get("checked")) >= RECHECK_DAYS and time.time() - s.get("last_try", 0) > 3600:   # at most one try an hour
        s["last_try"] = time.time()
        try:
            r = _store("validate", key=d["key"], activation_id=s["instance"])
            s.update(checked=_today(), to=_who(r) or s.get("to", ""))
            s.pop("error", None)
        except ValueError as e:   # refunded, disabled, seat removed in the store
            s["error"] = str(e)
        except OSError:
            pass   # offline: keep going inside the grace period
        _save(d)
    if s.get("error"):
        return {"state": "invalid", "error": s["error"]}
    if _age(s.get("checked")) > GRACE_DAYS:
        return {"state": "invalid", "error": "could not check the key with the store for 30 days; check the internet connection"}
    return {"state": "licensed", "plan": "pro", "to": s.get("to", ""), "id": s.get("instance", "")[:8],
            "edition": ("director" if _edition() == "director" else (_key_edition(d["key"]) or None)),
            "expires": None, "key_end": d["key"][-6:], "store": True}


def status() -> dict:
    with _lock:
        return _status()


def _status() -> dict:
    d = _load()
    if d.get("key") and d.get("store"):
        return _store_status(d)
    if d.get("key"):
        try:
            p = verify(d["key"])
            return {"state": "licensed", "plan": p.get("plan", "pro"), "to": p.get("to", ""), "id": p.get("id", ""),
                    "edition": ("director" if _edition() == "director" else p.get("edition")),
                    "expires": p.get("expires"), "key_end": d["key"][-6:]}
        except ValueError as e:
            return {"state": "invalid", "error": str(e)}
    if not PRODUCT:
        return {"state": "owner"}
    left = TRIAL_DAYS - _age(_first_run(d))
    return {"state": "trial" if left > 0 else "expired", "days_left": max(0, left)}


def _first_run(d: dict) -> str:
    """The day the trial began: the earliest of the two saved copies, so deleting one does not restart it."""
    days = []
    for v in (d.get("first_run"), MARK.read_text().strip() if MARK.is_file() else None):
        try:
            days.append(datetime.date.fromisoformat(v).isoformat())
        except (TypeError, ValueError):
            pass
    first = min(days) if days else _today()
    if d.get("first_run") != first:
        d["first_run"] = first
        _save(d)
    try:
        if not MARK.is_file() or MARK.read_text().strip() != first:
            MARK.parent.mkdir(parents=True, exist_ok=True)
            MARK.write_text(first)
    except OSError:
        pass
    return first


def activate(key: str) -> dict:
    with _lock:
        _activate(key)
    return status()


def _activate(key: str) -> None:
    key = "".join(key.split())
    d = _load()
    owned = set(d.get("editions") or [])
    if _edition() in ("youtube", "instagram"):
        owned.add(_edition())
    if _STOREKEY.match(key):
        import socket
        if d.get("key") == key and d.get("store", {}).get("instance"):   # already this server's seat: just re-check it
            d["store"]["checked"] = "2000-01-01"
            d["store"].pop("last_try", None)
            _save(d)
            return
        try:
            r = _store("activate", key=key, label=f"neesmo@{socket.gethostname()}"[:100])
        except OSError as e:
            raise ValueError(f"{e}. Activation needs the internet once.")
        if not r.get("id"):
            raise ValueError("the store did not register this server; try again")
        ed = _key_edition(key)
        if ed and _edition() != "director":
            _set_edition(ed)
        _release(d)
        d["key"], d["store"] = key, {"instance": r["id"], "checked": _today(), "to": _who(r)}
    else:
        data = verify(key, check_edition=False)   # signature, expiry and host first
        if data.get("edition") and data.get("plan") != "owner" and _edition() != "director":
            _set_edition(data["edition"])
        verify(key)
        _release(d)
        d["key"] = key
        d.pop("store", None)
    _note_edition(d, key, owned)
    _save(d)


def _release(d: dict) -> None:
    """Free this server's seat in the store (best effort)."""
    if d.get("key") and d.get("store", {}).get("instance"):
        try:
            _store("deactivate", key=d["key"], activation_id=d["store"]["instance"])
        except (OSError, ValueError):
            pass


def remove() -> dict:
    with _lock:
        d = _load()
        _release(d)
        d.pop("key", None)
        d.pop("store", None)
        _save(d)
    return status()


def allowed() -> bool:
    """False only for a product copy whose trial ended with no working key."""
    return status()["state"] in ("owner", "licensed", "trial")


def issue(plan: str, to: str, expires: str | None = None, host: str = "", edition: str = "") -> str:
    import secrets
    from cryptography.hazmat.primitives import serialization
    k = serialization.load_pem_private_key(PRIVATE_KEY.read_bytes(), password=None)
    p = {"id": secrets.token_hex(4), "plan": plan, "to": to, "issued": _today()}
    if expires:
        p["expires"] = expires
    if host:
        p["host"] = host
    if edition:
        p["edition"] = edition
    raw = json.dumps(p, separators=(",", ":")).encode()
    return "NEESMO-" + _b64e(raw) + "." + _b64e(k.sign(raw))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Neesmo license keys")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("issue"); i.add_argument("--plan", default="pro"); i.add_argument("--to", default="")
    i.add_argument("--expires", help="YYYY-MM-DD, leave out for a lifetime key")
    c = sub.add_parser("check"); c.add_argument("key")
    sub.add_parser("owner", help="make this server the owner's copy (needs the private key)")
    sub.add_parser("selftest")
    a = ap.parse_args()
    if a.cmd == "issue":
        print(issue(a.plan, a.to, a.expires))
    elif a.cmd == "owner":
        DIR.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(OWNER_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(issue("owner", "Owner", host=_host()))
        print("owner key written to", OWNER_FILE)
    elif a.cmd == "check":
        try:
            print(verify(a.key))
        except ValueError as e:
            sys.exit(str(e))
    else:
        k = issue("pro", "Test")
        assert verify(k)["to"] == "Test"
        try:
            verify(issue("owner", "x", host="another-machine")); sys.exit("owner key accepted on the wrong machine")
        except ValueError:
            pass
        import tempfile
        t = Path(tempfile.mkdtemp()); FILE = t / "license.json"; MARK = t / "mark"
        old = (datetime.date.today() - datetime.timedelta(days=20)).isoformat()
        assert _first_run({}) == _today()
        MARK.write_text(old); FILE.unlink()
        assert _first_run({}) == old and json.loads(FILE.read_text())["first_run"] == old
        MARK.unlink()
        assert _first_run(_load()) == old and MARK.read_text() == old
        bad = k[:-4] + ("AAAA" if not k.endswith("AAAA") else "BBBB")
        for b in (bad, "hello", "NEESMO-x.y"):
            try:
                verify(b); sys.exit("bad key accepted: " + b)
            except ValueError:
                pass
        print("ok")
