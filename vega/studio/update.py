"""Free updates for every buyer: check, verify, back up, install, restart. Owner data is never touched.

The seller publishes `latest.json` (signed with the seller's private key by scripts/publish_update.py) and the
zip next to it. Neesmo checks once a day and installs a new version by itself when no video is being made; the
owner can turn that off in Settings > Updates and press "Update" there instead. Only files inside the app folder are replaced; settings, agents, channels and keys live
in ~/.config/neesmo and the agent folders, so they stay as they are.

  python3 -m studio.update check | apply
"""
import base64
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from . import state, stylepack

APP = state.APP
VERSION_FILE = APP / "VERSION"
UPDATE_URL = os.environ.get("NEESMO_UPDATE_URL", "https://keys.neesmo.eu/updates/latest.json")
DIR = state.DIR / "updates"
KEEP = {".venv", "private", "__pycache__"}   # never replaced or deleted


def version() -> str:
    try:
        return VERSION_FILE.read_text().strip()
    except OSError:
        return "0"


def _newer(a: str, b: str) -> bool:
    """Versions are dates with an optional patch: 2026.11.23 or 2026.11.23.2."""
    def parts(v: str) -> list[int]:
        return [int(x) for x in v.split(".") if x.isdigit()]
    return parts(a) > parts(b)


def _verify(doc: dict) -> dict:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from license import PUBLIC_KEY
    m = doc["manifest"]
    body = json.dumps(m, sort_keys=True, separators=(",", ":")).encode()
    Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY)).verify(base64.b64decode(doc["sig"]), body)
    return m


def _license_key() -> str:
    """The buyer's license key (the update zip is only served to valid keys). Never logged."""
    try:
        import license
        return license._load().get("key") or ""
    except Exception:
        return ""


def _get(url: str, limit: int = 300 << 20, auth: bool = False) -> bytes:
    h = {"User-Agent": f"neesmo/{version()}"}
    if auth and (k := _license_key()):
        h["X-Neesmo-License"] = k
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("download too large")
    return data


def check() -> dict:
    """{"current", "latest", "available", "notes"}; cached in updates/check.json for the UI."""
    out = {"current": version(), "latest": None, "available": False, "notes": "", "error": None}
    try:
        m = _verify(json.loads(_get(UPDATE_URL, 1 << 20)))
        out.update(latest=m["version"], available=_newer(m["version"], version()), notes=m.get("notes", ""))
    except Exception as e:
        out["error"] = str(e)[:200]
    DIR.mkdir(parents=True, exist_ok=True)
    (DIR / "check.json").write_text(json.dumps({**out, "checked": state.now().isoformat(timespec="seconds")}))
    return out


def _backup() -> Path:
    DIR.mkdir(parents=True, exist_ok=True)
    out = DIR / f"backup-{version()}-{state.now():%Y%m%d%H%M%S}.tar.gz"
    unpacked = {f"studio/skills/{n}" for n in stylepack.index()}   # downloaded, not part of the app itself
    with tarfile.open(out, "w:gz") as t:
        for p in APP.iterdir():
            if p.name not in KEEP:
                t.add(p, arcname=p.name, filter=lambda ti: None if ti.name.endswith(("__pycache__", "/node_modules")) or ti.name in unpacked else ti)
    for old in sorted(DIR.glob("backup-*.tar.gz"), key=lambda f: f.stat().st_mtime)[:-1]:   # rollback only uses the newest
        old.unlink()
    return out


def _dev_copy() -> bool:
    """A git checkout (the seller's own server or a developer): never overwrite it with a buyer zip."""
    return any((d / ".git").exists() for d in (APP, *APP.parents))


def apply() -> dict:
    if _dev_copy():
        return {"ok": False, "msg": "This copy runs from git: update it with git, not from here."}
    doc = json.loads(_get(UPDATE_URL, 1 << 20))
    m = _verify(doc)
    if not _newer(m["version"], version()):
        return {"ok": True, "msg": "Already up to date.", "version": version()}
    url = m["url"] if "://" in m["url"] else UPDATE_URL.rsplit("/", 1)[0] + "/" + m["url"]
    for left in (2, 1, 0):      # a dropped connection gives a cut file or an error: try again
        try:
            data = _get(url, auth=True)
            if hashlib.sha256(data).hexdigest() != m["sha256"]:
                raise ValueError("the download does not match the signed update; nothing was changed")
            break
        except urllib.error.HTTPError:
            raise               # the server said no (license): asking again does not help
        except Exception:
            if not left:
                raise
            time.sleep(5)
    backup = _backup()
    try:
        _install(zipfile.ZipFile(io.BytesIO(data)), m)
    except Exception:
        rollback()
        raise
    try:
        import agents
        from . import channel
        for a in agents.load():
            if channel.is_channel(a):
                channel.refresh(a["id"])
    except Exception:
        pass
    return {"ok": True, "msg": f"Updated to {m['version']}.", "version": m["version"], "backup": str(backup),
            "notes": m.get("notes", "")}


def _install(z: zipfile.ZipFile, m: dict) -> None:
    prefix = "neesmo/"
    for info in z.infolist():
        name = info.filename[len(prefix):] if info.filename.startswith(prefix) else info.filename
        parts = Path(name).parts
        if not name or info.is_dir() or not parts or parts[0] in KEEP or ".." in parts or name.startswith("/"):
            continue
        dest = APP / name
        if dest.is_symlink():
            dest.unlink()
        dest.parent.mkdir(parents=True, exist_ok=True)
        if APP.resolve() not in dest.resolve().parents:
            continue
        dest.write_bytes(z.read(info))
        mode = (info.external_attr >> 16) & 0o777
        if mode:
            dest.chmod(mode)
    for rel in m.get("removed", []):   # files a release dropped
        p = (APP / rel).resolve()
        if p.is_file() and APP in p.parents and Path(rel).parts[0] not in KEEP:
            p.unlink()
    pip = APP / ".venv" / "bin" / "pip"
    if pip.exists():
        subprocess.run([str(pip), "install", "-q", "--no-cache-dir", "-r", str(APP / "requirements.txt")], timeout=900, check=True)
    # new skills/tools from the manifest (a missing optional tool is not fatal; install.py reports it)
    subprocess.run([sys.executable, "-m", "studio.install"], cwd=APP, timeout=1800)
    VERSION_FILE.write_text(m["version"] + "\n")   # last: only a finished update counts


def rollback() -> dict:
    backups = sorted(DIR.glob("backup-*.tar.gz"), key=lambda f: f.stat().st_mtime)
    if not backups:
        return {"ok": False, "msg": "No backup to go back to."}
    with tarfile.open(backups[-1]) as t:
        names = set(t.getnames())
        styles = tuple(f"studio/skills/{n}/" for n in stylepack.index())   # downloaded ones are not in the backup: keep them
        styles = tuple(d for d in styles if not any(x.startswith(d) for x in names))
        for top in APP.iterdir():   # drop files the failed update added (never .venv or private)
            if top.name in KEEP:
                continue
            for f in ([top] if top.is_file() else top.rglob("*")):
                rel = f.relative_to(APP).as_posix()
                if f.is_file() and rel not in names and "__pycache__" not in rel and not rel.startswith(styles):
                    f.unlink()
        t.extractall(APP, filter="data")
    return {"ok": True, "msg": f"Went back to {version()}."}


def restart() -> None:
    """systemd (Restart=always) brings the server back; without it, replace this process."""
    if os.environ.get("INVOCATION_ID"):   # set by systemd
        os._exit(0)
    os.execv(sys.executable, [sys.executable, *sys.argv])


if __name__ == "__main__":
    cmd = (sys.argv[1:] or ["check"])[0]
    print(json.dumps({"check": check, "apply": apply, "rollback": rollback}[cmd]()))
