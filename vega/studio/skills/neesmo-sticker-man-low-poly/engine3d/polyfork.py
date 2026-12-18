#!/usr/bin/env python3
"""Polyfork low-poly props for the 3D world (free, CC BY 4.0, no key).
  python3 polyfork.py search lighthouse rowboat        -> id, title, size in metres
  python3 polyfork.py get <id> [<id> ...] [--out models] -> models/<id>.glb + CREDITS.txt lines
  python3 polyfork.py thumbs <id> ... [--out thumbs]    -> hero renders, to look before you pick
"""
import json, os, sys, urllib.parse, urllib.request
API = "https://polyfork.dev"
UA = {"User-Agent": "neesmo-studio"}

def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()

def search(words, n=12):
    q = urllib.parse.urlencode({"q": " ".join(words), "per_page": n})
    d = json.loads(_get(f"{API}/api/assets?{q}"))
    for a in d.get("assets", d.get("data", d if isinstance(d, list) else [])):
        s = a.get("size_m") or {}
        print(f"{a['id']:45s} {a.get('title','')[:34]:34s} {s.get('x','?')}x{s.get('y','?')}x{s.get('z','?')} m")

def info(i):
    d = json.loads(_get(f"{API}/api/assets/{i}"))
    return d.get("asset", d)

def get(ids, out):
    os.makedirs(out, exist_ok=True)
    cred = os.path.join(os.path.dirname(os.path.abspath(out)), "CREDITS.txt")
    have = open(cred).read() if os.path.exists(cred) else ""
    with open(cred, "a") as f:
        for i in ids:
            open(os.path.join(out, i + ".glb"), "wb").write(_get(f"{API}/cdn/{i}.glb"))
            a = info(i)
            line = f"{a.get('title', i)} by Polyfork ({API}/asset/{i}), CC BY 4.0"
            if line not in have:
                f.write(line + "\n")
            print(i, a.get("size_m"), "origin_y", a.get("origin_y"))
    print("credits ->", cred)

def thumbs(ids, out):
    os.makedirs(out, exist_ok=True)
    for i in ids:
        open(os.path.join(out, i + ".png"), "wb").write(_get(f"{API}/files/{i}/renders/hero.png"))
        print(os.path.join(out, i + ".png"))

if __name__ == "__main__":
    a = sys.argv[1:]
    out = None
    if "--out" in a:
        k = a.index("--out"); out = a[k + 1]; del a[k:k + 2]
    if not a or a[0] not in ("search", "get", "thumbs"):
        sys.exit(__doc__)
    cmd, rest = a[0], a[1:]
    if cmd == "search": search(rest)
    elif cmd == "get": get(rest, out or "models")
    else: thumbs(rest, out or "thumbs")
