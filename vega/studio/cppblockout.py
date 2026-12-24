"""C++ blockout: build videos/NNN/blockout/scene.cpp with the neesmo-3d C++ engine and render the grey-box video.

python3 -m studio.cppblockout videos/NNN [--frame 9:16|16:9] [--fps 16] [--out draft/blockout.mp4] [--stills 1.2,4.5]
The scene is one C++ file (same shot helpers as the three.js blockout: B S C P I T, person, CAM, mossOn) that reads
blockout/timeline.json. Software rendering on every CPU core, no GPU, no browser; captions burned from the timeline.
Engine: studio/skills/neesmo-3d/cpp/blk.h (see README.md there).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ENGINE = Path(__file__).parent / "skills" / "neesmo-3d" / "cpp"
SIZE = {"9:16": (540, 960), "16:9": (960, 540)}


def run(vdir: Path, frame: str = "9:16", fps: int = 16, out: str = "draft/blockout.mp4", stills: str = "") -> dict:
    vdir = Path(vdir)
    src = vdir / "blockout" / "scene.cpp"
    if not src.exists():
        return {"ok": False, "error": f"missing {src}"}
    exe = vdir / "blockout" / ".scene"
    t0 = time.time()
    b = subprocess.run(["nice", "-n", "15", "g++", "-O3", "-march=native", "-std=c++17", "-pthread", f"-I{ENGINE}", str(src), "-o", str(exe)],
                       capture_output=True, text=True)
    if b.returncode:
        return {"ok": False, "error": "compile failed", "log": b.stderr[-3000:]}
    tb = time.time() - t0
    w, h = SIZE.get(frame, SIZE["9:16"])
    dest = vdir / out
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["nice", "-n", "15", str(exe.resolve()), "--w", str(w), "--h", str(h), "--fps", str(fps), "--timeline", "timeline.json", "--out", str(dest.resolve())]
    if stills:
        cmd += ["--stills", stills]
    t1 = time.time()
    r = subprocess.run(cmd, cwd=vdir / "blockout", capture_output=True, text=True)
    return {"ok": r.returncode == 0, "out": str(dest) if not stills else r.stdout.split(),
            "compile_s": round(tb, 1), "render_s": round(time.time() - t1, 1), "log": (r.stdout + r.stderr)[-1500:]}


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    kw = {}
    for k, cast in (("frame", str), ("fps", int), ("out", str), ("stills", str)):
        if f"--{k}" in argv:
            i = argv.index(f"--{k}")
            kw[k] = cast(argv[i + 1])
            del argv[i:i + 2]
    res = run(Path(argv[0]), **kw)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
