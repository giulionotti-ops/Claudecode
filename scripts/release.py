#!/usr/bin/env python3
"""Seller only: ship the current vega/ to every buyer in one step.

  python3 scripts/release.py --notes "what's new"   [--no-harden]

1. bumps vega/VERSION to today's date (YYYY.MM.DD, or .N when released twice in a day) and commits it,
2. builds the buyer zip (hardened by default) with build_zip.py,
3. signs it with publish_update.py into dist/updates/ (served by the seller service at
   https://keys.neesmo.eu/updates/latest.json; the zip and the style packs only to valid license keys),
4. points dist/neesmo-LATEST.zip at it, so new buyers download the same version.

Buyers' Neesmo checks once a day and shows it in Settings > Updates (or installs it by itself).
Commit everything else under vega/ first: build_zip refuses a dirty tree.
"""
import argparse
import datetime
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VER = ROOT / "vega" / "VERSION"


def run(*cmd: str) -> str:
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
    return r.stdout


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes", required=True, help="one line for buyers: what's new")
    ap.add_argument("--no-harden", action="store_true")
    a = ap.parse_args()
    if run("git", "status", "--porcelain", "--", "vega").strip():
        sys.exit("vega/ has uncommitted changes: commit them first (they would not be in the release).")
    old = VER.read_text().strip()
    new = datetime.date.today().strftime("%Y.%m.%d")
    if old == new or old.startswith(new + "."):
        n = int(old.split(".")[3]) + 1 if old.count(".") == 3 else 1
        new = f"{new}.{n}"
    VER.write_text(new + "\n")
    run("git", "commit", "-q", "-m", f"Release {new}: {a.notes}", "--", "vega/VERSION")
    out = run(sys.executable, "scripts/build_zip.py", *([] if a.no_harden else ["--harden"]))
    zp = Path(out.strip().splitlines()[-1].split()[0])
    print(run(sys.executable, "scripts/publish_update.py", str(zp), "--notes", a.notes).strip())
    latest = ROOT / "dist" / "neesmo-LATEST.zip"
    latest.unlink(missing_ok=True)
    latest.symlink_to(zp.resolve())
    print(f"released {new}: {zp.name}. Push the branch so the commit is saved.")


if __name__ == "__main__":
    main()
