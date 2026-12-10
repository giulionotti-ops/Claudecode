"""Fetch free CC0 models from Poly Haven (polyhaven.com): no account, no key.

python3 tools/polyhaven.py list [plants]          # model ids, optionally filtered by a word
python3 tools/polyhaven.py size shrub_02 fern_02  # download size at 1k
python3 tools/polyhaven.py get shrub_02 fern_02 [--res 1k] [--dir assets/plants]

Each model lands in <dir>/<id>/ as a glTF (.gltf + .bin + textures), ready for bpy.ops.import_scene.gltf.
Poly Haven assets are CC0: free for any use, credit appreciated but not required.
"""
import argparse, json, os, subprocess, sys

API = "https://api.polyhaven.com"
UA = {"User-Agent": "blender-video-kit"}
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fetch(url, path=None):
    """curl, so the system's certificates are used (python.org Pythons often have none)."""
    cmd = ["curl", "-sfL", "--retry", "3", "-A", UA["User-Agent"], url]
    if path:
        return subprocess.run(cmd + ["-o", path], check=True)
    return subprocess.run(cmd, check=True, capture_output=True).stdout


def get_json(url):
    return json.loads(fetch(url))


def files(asset, res):
    d = get_json(f"{API}/files/{asset}")["gltf"]
    if res not in d:
        res = sorted(d, key=lambda k: int(k[:-1]))[0]
    g = d[res]["gltf"]
    parts = [(os.path.basename(g["url"]), g["url"], g["size"])]
    parts += [(rel, x["url"], x["size"]) for rel, x in g.get("include", {}).items()]
    return res, parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["list", "size", "get"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--res", default="1k")
    ap.add_argument("--dir", default=os.path.join(KIT, "assets", "plants"))
    a = ap.parse_args()
    if a.cmd == "list":
        d = get_json(f"{API}/assets?type=models")
        word = a.ids[0].lower() if a.ids else ""
        for k, v in sorted(d.items()):
            text = " ".join([k, v["name"]] + v.get("categories", []) + v.get("tags", [])).lower()
            if word in text:
                print(f"{k:28s} {v['name']}  [{', '.join(v.get('categories', [])[:3])}]")
        return
    total = 0
    for asset in a.ids:
        res, parts = files(asset, a.res)
        size = sum(p[2] for p in parts)
        total += size
        if a.cmd == "size":
            print(f"{asset:28s} {size / 1e6:6.1f} MB at {res}")
            continue
        out = os.path.join(a.dir, asset)
        for rel, url, n in parts:
            path = os.path.normpath(os.path.join(out, rel))
            if not path.startswith(os.path.normpath(out) + os.sep):
                sys.exit(f"refusing a path outside {out}: {rel}")
            if os.path.exists(path) and os.path.getsize(path) == n:
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            fetch(url, path)
        print(f"{asset:28s} {size / 1e6:6.1f} MB -> {out}")
    print(f"total {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
