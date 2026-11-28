"""Render a neesmo-3d film shot by shot, then join the shots with hard cuts.

One long camera move through the whole film hides the director's cuts. This script renders every shot in
shotlist.json on its own (render.js --from <start> --to <end>) and joins them, so each planned cut really is a cut.

  python3 -m studio.shotrender videos/<NNN> scene.html [--w 540 --h 960 --fps 15] [--only 4B,7A] [--out picture.mp4]
                                [--jobs 3] [--scale 0.75]

- Fast: shots are cut into ~3 s pieces rendered in parallel (--jobs, default half the CPU cores, max 4).
  Drafts (draft.json) draw at --scale 0.75 and upscale; finals at 1.

- Runs studio.looklint on the scene first and stops if the film-look basics are missing (--force skips it).

- The scene page still holds the whole timeline; window.seek(t) must jump straight to any time (the contract).
- Shots already rendered are kept (shots/<id>.mp4); --only re-renders just those shots, e.g. after a fix.
- Writes <video>/shots/<id>.mp4 and <video>/<out> (picture only, no sound; mix sound and captions after).
"""
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).parent / "skills" / "neesmo-3d" / "engine" / "render.js"
CHUNK = 3.0   # seconds per parallel piece


def _opt(argv: list[str], key: str, default: str) -> str:
    if key in argv:
        i = argv.index(key)
        if i + 1 < len(argv):
            v = argv[i + 1]
            del argv[i:i + 2]
            return v
    return default


def render(vdir: Path, scene: Path, w: int, h: int, fps: int, only: set[str], out: str,
           jobs: int = 1, scale: float = 1.0) -> int:
    sl = json.loads((vdir / "shotlist.json").read_text())
    shots = sl.get("shots") or []
    if not shots:
        print("shotlist.json has no shots")
        return 1
    ids = [str(s.get("id") or "") for s in shots]
    bad = [i for i in ids if not re.fullmatch(r"[A-Za-z0-9_-]+", i)]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if bad or dup:
        print(f"shot ids must be unique letters/numbers: bad {bad or '-'}, repeated {dup or '-'}")
        return 1
    sd = vdir / "shots"
    sd.mkdir(exist_ok=True)
    # a kept clip is reused only if the scene, the size and the shot times are exactly what made it
    scene_hash = hashlib.md5(scene.read_bytes()).hexdigest()
    done, todo = [], []   # todo: (sid, want, [(piece file, from, to)])
    for s, sid in zip(shots, ids):
        try:
            a, b = float(s.get("start") or 0), float(s.get("end") or 0)
        except (TypeError, ValueError):
            print(f"shot {sid}: start/end are not numbers")
            return 1
        if b - a < 1 / fps:
            print(f"shot {sid}: end must be after start ({a}-{b}); fix shotlist.json")
            return 1
        f, meta = sd / f"{sid}.mp4", sd / f"{sid}.json"
        want = {"start": a, "end": b, "w": w, "h": h, "fps": fps, "scene": scene_hash, "scale": scale}
        try:
            same = json.loads(meta.read_text()) == want
        except (OSError, ValueError):
            same = False
        done.append(f)
        if same and f.exists() and sid not in only:
            continue
        n = round((b - a) * fps)
        step = max(1, round(CHUNK * fps)) if jobs > 1 else n
        pieces = [(sd / f"{sid}.p{k:02d}.mp4", a + i / fps, a + min(n, i + step) / fps)
                  for k, i in enumerate(range(0, n, step))]
        todo.append((sid, want, pieces))

    def one(piece: tuple[Path, float, float]) -> bool:
        pf, fa, fb = piece
        pf.unlink(missing_ok=True)
        r = subprocess.run(["node", str(ENGINE), str(scene), str(pf), "--w", str(w), "--h", str(h), "--fps", str(fps),
                            "--from", f"{fa:.6f}", "--to", f"{fb:.6f}", "--scale", str(scale)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        ok = not r.returncode and pf.exists() and pf.stat().st_size > 1000
        if not ok:
            print(f"piece {pf.name} failed: {(r.stderr or '').strip()[-300:]}", flush=True)
        return ok

    allp = [p for _, _, ps in todo for p in ps]
    if allp:
        print(f"rendering {len(todo)} shots as {len(allp)} pieces, {jobs} at a time (scale {scale:g})", flush=True)
    with ThreadPoolExecutor(max(1, jobs)) as ex:
        res = dict(zip([p[0] for p in allp], ex.map(one, allp)))
    failed = []
    for sid, want, pieces in todo:
        if not all(res.get(p[0]) for p in pieces):
            failed.append(sid)
            continue
        f = sd / f"{sid}.mp4"
        if len(pieces) == 1:
            pieces[0][0].replace(f)
        else:
            pl = sd / f"{sid}.pieces.txt"
            pl.write_text("".join(f"file '{p[0].name}'\n" for p in pieces))
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(pl), "-c", "copy",
                                str(f)])
            if r.returncode:
                failed.append(sid)
                continue
            for p in pieces:
                p[0].unlink(missing_ok=True)
            pl.unlink(missing_ok=True)
        (sd / f"{sid}.json").write_text(json.dumps(want))
        print(f"shot {sid} done", flush=True)
    if failed:
        print(f"shots {', '.join(failed)} failed; fix the scene and run again (finished shots are kept)")
        return 1
    lst = sd / "concat.txt"
    lst.write_text("".join(f"file '{f.name}'\n" for f in done))
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c:v", "libx264", "-preset", "veryfast" if w <= 720 else "medium", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-r", str(fps), str(vdir / out)])
    if r.returncode:
        print("joining the shots failed")
        return 1
    print(f"{vdir / out}: {len(done)} shots joined with hard cuts")
    return 0


def main(argv: list[str]) -> int:
    try:
        w, h, fps = int(_opt(argv, "--w", "540")), int(_opt(argv, "--h", "960")), int(_opt(argv, "--fps", "15"))
    except ValueError:
        print("--w, --h and --fps need whole numbers")
        return 2
    only = {x.strip() for x in _opt(argv, "--only", "").split(",") if x.strip()}
    out = _opt(argv, "--out", "picture.mp4")
    try:
        jobs = int(_opt(argv, "--jobs", str(max(1, min(4, (os.cpu_count() or 2) // 2)))))
        scale = float(_opt(argv, "--scale", "0"))
    except ValueError:
        print("--jobs needs a whole number, --scale a number")
        return 2
    force = "--force" in argv
    if force:
        argv.remove("--force")
    if len(argv) != 2:
        print(__doc__)
        return 2
    vdir, scene = Path(argv[0]), Path(argv[1])
    if not (vdir / "shotlist.json").exists():
        print(f"no shotlist.json in {vdir}")
        return 1
    if not scene.exists():
        scene = vdir / argv[1]
    if not scene.exists():
        print(f"no such scene page: {argv[1]}")
        return 1
    try:
        from .looklint import check
    except ImportError:
        from looklint import check
    errs = check(scene)
    if errs and not force:
        print("LOOK NOT OK - fix these before rendering:\n- " + "\n- ".join(errs))
        return 1
    if errs:
        (vdir / "look_skipped.txt").write_text("\n".join(errs))
    if not scale:
        scale = 0.75 if (vdir / "draft.json").exists() else 1.0
    return render(vdir, scene.resolve(), w, h, fps, only, out, jobs, scale)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
