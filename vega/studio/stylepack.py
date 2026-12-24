"""A style is downloaded when someone picks it, not before.

The buyer zip only lists the big style skills, in studio/packs/index.json (made by scripts/build_zip.py). Picking a
style downloads its pack from the update server (with the license key), checks it against the list and unpacks it into
studio/skills/<skill>, once. When an update lists a newer pack, that one replaces it; without internet the old copy
keeps working. A git checkout has no list: every skill is already a plain folder and nothing here does anything.

  python3 -m studio.stylepack            what is here, what is not
  python3 -m studio.stylepack <skill>    get one now
"""
import fcntl
import hashlib
import http.client
import json
import os
import shutil
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import state

SKILLS = state.STUDIO / "skills"
PACKS = state.STUDIO / "packs"
STAMP = ".pack"                 # inside an unpacked skill: which pack it came from
WITH_ANY = ["neesmo-music"]     # every style's videos use these: they come along with the first style
_got: dict[str, int] = {}       # bytes downloaded so far, for the progress in the app
_jobs: dict[str, dict] = {}     # downloads the app started: {"error": None | str, "on": bool}
_jobs_lock = threading.Lock()


def index() -> dict:
    """{skill: {"sha": of the pack, "size": of the pack, "bytes": when unpacked}}; empty in a git checkout."""
    try:
        d = json.loads((PACKS / "index.json").read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def known(name: str) -> bool:
    return (SKILLS / name).exists() or name in index()


def _current(name: str, sha: str) -> bool:
    try:
        return (SKILLS / name / STAMP).read_text().strip() == sha
    except OSError:
        return False


def pack_file(name: str, sha: str) -> str:
    """The pack's name on the server. The sha is in it: an unchanged style is never downloaded twice, and an older
    Neesmo still finds the packs it lists."""
    return f"{name}-{sha[:16]}.tar.gz"


def _download(name: str, meta: dict, out: Path) -> None:
    from . import update     # update imports this module
    h = {"User-Agent": f"neesmo/{update.version()}"}
    if k := update._license_key():
        h["X-Neesmo-License"] = k
    req = urllib.request.Request(update.UPDATE_URL.rsplit("/", 1)[0] + "/" + pack_file(name, meta["sha"]), headers=h)
    for wait in (2, 6, None):     # three tries
        _got[name], sha = 0, hashlib.sha256()
        try:
            with urllib.request.urlopen(req, timeout=30) as r, out.open("wb") as f:
                while (chunk := r.read(1 << 18)) and _got[name] <= meta["size"]:
                    f.write(chunk)
                    sha.update(chunk)
                    _got[name] += len(chunk)
            if sha.hexdigest() == meta["sha"]:
                return
            msg = "The style did not download completely. Try again."
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise ValueError("Styles download with a valid license key. Check yours in Settings.") from e
            if e.code == 404:
                raise ValueError("This style is not on the Neesmo server. Update Neesmo in Settings, then try again.") from e
            msg = "The Neesmo server is busy. Try again in a minute."
        except (OSError, http.client.HTTPException):     # offline, timeout, connection cut
            msg = "This style could not be downloaded. Check the internet connection and try again."
        if wait is None:
            raise ValueError(msg)
        time.sleep(wait)


def _fetch(name: str, meta: dict) -> None:
    need = int(meta["bytes"]) + int(meta["size"])
    if shutil.disk_usage(SKILLS).free < need * 1.1 + (50 << 20):
        raise ValueError(f"Not enough free disk space for this style: it needs {need // (1 << 20) + 50} MB.")
    tmp = Path(tempfile.mkdtemp(prefix=".unpack-", dir=SKILLS))
    try:
        _download(name, meta, tmp / "pack")
        with tarfile.open(tmp / "pack") as t:
            t.extractall(tmp, filter="data")
        (tmp / name / STAMP).write_text(meta["sha"] + "\n")
        dest = SKILLS / name
        if dest.exists():
            if (dest / ".env").is_file():     # the owner's own settings for that style
                shutil.copy2(dest / ".env", tmp / name / ".env")
            os.replace(dest, tmp / "old")
        os.replace(tmp / name, dest)      # whole folder at once: nobody sees a half unpacked style
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _link_node_modules() -> None:
    """Browser-drawn styles use neesmo-3d's npm packages, which setup installs in the kit's copy."""
    here = SKILLS / "neesmo-3d" / "engine" / "node_modules"
    kit = state.KIT / ".claude" / "skills" / "neesmo-3d" / "engine" / "node_modules"
    if here.parent.is_dir() and kit.is_dir() and not here.exists():
        here.unlink(missing_ok=True)
        here.symlink_to(kit)


def ensure(name: str | None) -> None:
    """Make sure studio/skills/<name> is there and up to date. Raises ValueError with a plain message if it cannot."""
    idx = index()
    if not name or not idx:
        return
    try:
        _link_node_modules()
        todo = [n for n in [name, *WITH_ANY] if n in idx]
        if all(_current(n, idx[n]["sha"]) for n in todo):
            return
        with open(PACKS / ".lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for n in todo:
                if _current(n, idx[n]["sha"]):
                    continue
                try:
                    _fetch(n, idx[n])
                except (ValueError, OSError, tarfile.TarError) as e:
                    if not (SKILLS / n / "SKILL.md").is_file():
                        raise
                    print(f"{n}: keeping the older copy for now ({str(e)[:200]})", file=sys.stderr)
    except (tarfile.TarError, EOFError) as e:
        raise ValueError("This style's file is damaged. Update Neesmo, then pick it again.") from e
    except OSError as e:
        raise ValueError(f"This style could not be saved: {str(e)[:200]}") from e


def fetch(name: str) -> dict:
    """For the app's progress: starts the download when it is needed, then says how far it is.
    {"ready": bool, "percent": 0-100, "error": None | message}; after an error the next call starts again."""
    idx = index()
    todo = {n: idx[n] for n in [name, *WITH_ANY] if n in idx}
    if all(_current(n, m["sha"]) for n, m in todo.items()):
        return {"ready": True, "percent": 100, "error": None}

    def work(job: dict) -> None:
        try:
            ensure(name)
        except Exception as e:
            job["error"] = str(e)
        job["on"] = False

    with _jobs_lock:
        job = _jobs.get(name)
        if job and not job["on"]:     # finished: ready (maybe with the older copy), or tell the error once
            del _jobs[name]
            return {"ready": not job["error"], "percent": 100, "error": job["error"]}
        if not job:
            for n, m in todo.items():
                _got[n] = m["size"] if _current(n, m["sha"]) else 0
            job = _jobs[name] = {"error": None, "on": True}
            threading.Thread(target=work, args=(job,), daemon=True).start()
    total = sum(m["size"] for m in todo.values())
    return {"ready": False, "percent": min(99, 100 * sum(_got.get(n, 0) for n in todo) // max(1, total)), "error": None}


def in_use() -> set[str]:
    """The style skills the owner's channels work with."""
    out = set()
    for p in state.AGENT_HOME.glob("*/neesmo/style.json"):
        try:
            out.add(json.loads(p.read_text()).get("engine"))
        except (OSError, ValueError, AttributeError):
            pass
    return {x for x in out if x}


def tidy() -> None:
    """After setup or an update: styles no channel uses are removed (picking one downloads it again); used ones get the new version."""
    idx = index()
    if not idx:
        return
    used = in_use()
    keep = used | (set(WITH_ANY) if used else set())
    for name in idx:
        if name not in keep:
            shutil.rmtree(SKILLS / name, ignore_errors=True)
        kit = state.KIT / ".claude" / "skills" / name     # older versions also kept a second copy in the kit
        if kit.is_symlink():
            kit.unlink()
        else:
            shutil.rmtree(kit, ignore_errors=True)
    for name in sorted(used):
        try:
            ensure(name)
        except ValueError as e:      # tried again when the channel makes its next video
            print(f"{name}: {e}", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if not known(sys.argv[1]):
            sys.exit(f"no skill called {sys.argv[1]}")
        ensure(sys.argv[1])
        print(SKILLS / sys.argv[1])
    else:
        for k, m in sorted(index().items()):
            print(f"{'here' if _current(k, m['sha']) else 'not here':>9}  {m['size'] / 1e6:6.1f} MB  {k}")
