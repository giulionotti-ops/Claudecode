#!/usr/bin/env python3
"""Seller only: sign a release so every buyer's Neesmo can update itself for free.

  python3 scripts/publish_update.py <zip from build_zip.py> [--notes "what's new"] [--out dist/updates]

Writes <out>/latest.json (signed manifest) and copies the zip and the style packs it lists (from packs/ next to
the zip) next to it. Older packs stay: buyers who have not updated yet still need them. Upload everything to the
update host (NEESMO_UPDATE_URL points at latest.json). The private key stays on the seller's machine:
~/.config/neesmo-seller/license_private.pem (never in the repo or the zip).
"""
import argparse
import base64
import datetime
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "vega"))
from studio.stylepack import pack_file  # noqa: E402

KEY = Path.home() / ".config" / "neesmo-seller" / "license_private.pem"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("zip")
    ap.add_argument("--notes", default="")
    ap.add_argument("--out", default=str(ROOT / "dist" / "updates"))
    a = ap.parse_args()
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    zp = Path(a.zip)
    all_names = zipfile.ZipFile(zp).namelist()
    if any(not n.startswith("neesmo/") for n in all_names):
        raise SystemExit("every file in the zip must sit under neesmo/")
    names = {n[len("neesmo/"):] for n in all_names if not n.endswith("/")}
    styles = json.loads(zipfile.ZipFile(zp).read("neesmo/studio/packs/index.json"))
    packs = [zp.parent / "packs" / pack_file(n, m["sha"]) for n, m in styles.items()]
    for p, m in zip(packs, styles.values()):
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != m["sha"]:
            raise SystemExit(f"style pack missing or changed: {p}. Build the zip again.")
    version = (ROOT / "vega" / "VERSION").read_text().strip()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    prev = out / "latest.json"
    removed: list[str] = []
    if prev.exists():   # files the last release had that this one drops
        old = json.loads(prev.read_text())["manifest"]
        p = lambda v: [int(x) for x in v.split(".")]
        if p(version) <= p(old["version"]):
            raise SystemExit(f"bump vega/VERSION first: {version} is not newer than {old['version']}")
        removed = sorted(set(old.get("files", [])) - names)
        # styles that are downloads now: stylepack.tidy() handles their folders, a copy in use must not lose files
        removed = [f for f in removed if f.split("/")[:2] != ["studio", "skills"] or f.split("/")[2] not in styles]
    manifest = {"version": version, "url": zp.name, "sha256": hashlib.sha256(zp.read_bytes()).hexdigest(),
                "notes": a.notes, "date": datetime.date.today().isoformat(), "files": sorted(names), "removed": removed,
                "commit": subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                                         capture_output=True, text=True).stdout.strip()}
    key = load_pem_private_key(KEY.read_bytes(), None)
    sig = key.sign(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode())
    for f in [*packs, zp]:     # latest.json goes last: nobody sees a release before its files are there
        if not (out / f.name).exists() or f is zp:
            shutil.copy(f, out / f.name)
    prev.write_text(json.dumps({"manifest": manifest, "sig": base64.b64encode(sig).decode()}, indent=1))
    print(f"{prev}  version {version}  ({len(names)} files, {len(removed)} removed)")


if __name__ == "__main__":
    main()
