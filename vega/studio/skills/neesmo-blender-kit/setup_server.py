#!/usr/bin/env python3
"""Set the Blender video kit up on the neesmo server in one go. Standard library only.

  python3 setup_server.py --neesmo /path/to/neesmo [--libraries /models/a:/models/b] [--test]

1. checks Python 3.11+, Blender 5.x, git and Node (says what is missing and how to get it)
2. makes .env from .env.example if there is none, with ASSET_LIBRARIES filled in from --libraries
   (HF_TOKEN stays empty: the user saves their own token there when they pick this style)
3. installs the Blender skills and the blender-video and blender-critic subagents into neesmo
4. builds the Sculta stone lantern (installs Sculta into .tools on first use)
5. with --test, renders draft stills of street and guardian to prove Blender works

Run it from where the kit will stay: the subagents record this folder's path.
Then read HANDOFF.md and fit the style into neesmo.
"""
import argparse, os, shutil, subprocess, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
KITPY = [sys.executable, str(KIT / "kit.py")]


def step(msg):
    print(f"\n== {msg}", flush=True)


def check_tools():
    ok = True
    if sys.version_info < (3, 11):
        print(f"Python {sys.version.split()[0]}: needs 3.11 or newer"); ok = False
    else:
        print(f"Python {sys.version.split()[0]}: ok")
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    print(f"Blender: {blender or 'MISSING (install Blender 5.x, or set BLENDER=/path/to/blender)'}")
    ok &= bool(blender)
    for tool, why in (("git", "install-skills"), ("node", "Sculta props"), ("npm", "installing Sculta")):
        p = shutil.which(tool)
        print(f"{tool}: {p or 'MISSING (needed for ' + why + ')'}")
        ok &= bool(p)
    if sys.platform.startswith("linux"):
        noto = list(Path("/usr/share/fonts").rglob("NotoSansCJK*")) if Path("/usr/share/fonts").exists() else []
        print("Noto CJK font:", "ok" if noto else "missing (signs fall back to Blender's font; "
              "Debian/Ubuntu: fonts-noto-cjk)")
    return ok


def make_env(libraries):
    env, example = KIT / ".env", KIT / ".env.example"
    if env.exists():
        print(".env exists: left as it is")
        return
    text = example.read_text()
    if libraries:
        missing = [p for p in libraries.split(os.pathsep) if p and not Path(p).expanduser().is_dir()]
        for p in missing:
            print(f"warning: library folder not found: {p}")
        text = text.replace("ASSET_LIBRARIES=\n", f"ASSET_LIBRARIES={libraries}\n")
    env.write_text(text)
    env.chmod(0o600)
    print(f"wrote {env} (HF_TOKEN empty: the user saves their own when they pick the style)")


def run(args, what):
    r = subprocess.run(KITPY + args)
    if r.returncode != 0:
        sys.exit(f"stopped: {what} failed (exit {r.returncode})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--neesmo", required=True, help="the neesmo project folder")
    ap.add_argument("--libraries", default="", help="model library folders, separated by ':'")
    ap.add_argument("--test", action="store_true", help="also render draft stills to prove it works")
    a = ap.parse_args()
    neesmo = Path(a.neesmo).expanduser().resolve()
    if not neesmo.is_dir():
        sys.exit(f"no folder {neesmo}")

    step("1. tools")
    if not check_tools():
        sys.exit("stopped: install what is missing above, then run this again")
    step("2. settings (.env)")
    make_env(a.libraries)
    step("3. doctor")
    run(["doctor"], "doctor")
    step(f"4. skills and subagents into {neesmo}")
    run(["install-skills", "--project", str(neesmo)], "install-skills")
    step("5. Sculta prop")
    run(["prop", "stone_lantern"], "building the Sculta stone lantern")
    if a.test:
        step("6. test stills")
        run(["stills", "street", "--frames", "10,236"], "street stills")
        run(["stills", "guardian", "--frames", "70"], "guardian still")
        print(f"look at {KIT / 'out' / 'street'} and {KIT / 'out' / 'guardian'}, compare with {KIT / 'reference'}")
    print(f"\nDone. Next: read {KIT / 'HANDOFF.md'} and fit the style into neesmo.")


if __name__ == "__main__":
    main()
