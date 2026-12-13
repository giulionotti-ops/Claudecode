#!/usr/bin/env python3
"""blender-video-kit: make short videos with Blender from Python scene scripts.

Standard library only. Blender does the rendering (and the image work for contact sheets).

  python3 kit.py doctor                               # find Blender, check fonts, list scenes
  python3 kit.py render street                        # 12 s street video -> out/street/street.mp4
  python3 kit.py render street --preset draft --seed 3
  python3 kit.py render lion                          # The Last Lantern (uses assets/shishi_guardian_lion.glb)
  python3 kit.py stills street --frames 10,118,236    # quick PNG stills, no video
  python3 kit.py sheet out/street/street.mp4          # contact sheet JPG of 12 frames
  python3 kit.py critic out/guardian/still_0070.png --target shot.png --round 1   # still vs target (CRITIC.md)
  python3 kit.py queue jobs.json                      # several renders, one after another
  python3 kit.py install-skills --project ~/neesmo    # Blender skills for the video subagent only
  python3 kit.py render guardian                      # 5 s story clip: the temple lion roars at golden hour
  python3 kit.py model lion --sheet sheet.png --box front=860,560,1045,925 --box left=1040,560,1385,925 \
      --box back=1380,560,1536,925                      # creature from a character sheet (free, Hunyuan3D)
  python3 kit.py rig shishi_hy3d                      # Rigify rig + automatic weights -> assets/shishi_hy3d_rigified.blend
  python3 kit.py texture shishi_hy3d --sheet lion_sheet.png --box front=... --box left=... --box back=...
                                                      # ComfyUI-refined views, projected onto the creature (falls back without ComfyUI)
  python3 kit.py prop stone_lantern                   # props/stone_lantern.sculta -> assets/props/stone_lantern.glb (Sculta)
  python3 kit.py asset find shrub                     # every library at once: yours and Poly Haven (free, CC0)
  python3 kit.py asset get shrub_02 fern_02           # download from Poly Haven into assets/plants/

Anything after `--` goes to the scene script unchanged, e.g.
  python3 kit.py render street -- --title "My City" --no-overlay

Set BLENDER=/path/to/blender to use a specific Blender.
Settings can live in .env next to kit.py (git ignores it):
  HF_TOKEN=...            free Hugging Face read token: Hunyuan3D paints the creature itself (5 GPU min/day)
  ASSET_LIBRARIES=/a:/b   folders of models you already have, searched together with Poly Haven
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

KIT = Path(__file__).resolve().parent
SCENES = KIT / "scenes"
ASSETS = KIT / "assets"
# Writable work folder (KIT_WORK): renders, generated props/creatures, Sculta, the HF client venv.
# Defaults to the kit itself; neesmo points it at ~/.config/neesmo/studio/blender so updates never wipe work.
WORK = Path(os.environ.get("KIT_WORK") or KIT).expanduser()
OUT = WORK / "out"
GEN = WORK / "assets"          # generated assets; shipped ones stay readable in ASSETS
SKILLS_REPO = "https://github.com/arjun988/blender-skills"

# scene name -> extra arguments the scene always needs
SCENE_DEFAULTS = {
    "lion": ["--glb", str(ASSETS / "shishi_guardian_lion.glb")],
    "lion_light": ["--glb", str(ASSETS / "shishi_lightweight.glb")],
    "guardian": [],     # defaults inside: assets/shishi_hy3d.blend, assets/plants/
}
VIDEO_NAME = {"street": "street.mp4", "lion": "the_last_lantern.mp4", "lion_light": "the_last_lantern.mp4",
              "guardian": "guardian.mp4"}


def load_env():
    """KEY=value lines from .env next to kit.py, the work folder and ~/.env, without overriding the real environment."""
    for f in dict.fromkeys((KIT / ".env", WORK / ".env", Path.home() / ".env")):
        if not f.exists():
            continue
        for line in f.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


# ------------------------------------------------------------------ helpers
def find_blender():
    cands = [os.environ.get("BLENDER"), shutil.which("blender"),
             "/Applications/Blender.app/Contents/MacOS/Blender",
             str(Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"),
             "/usr/bin/blender", "/snap/bin/blender"]
    for c in cands:
        if c and Path(c).exists():
            return c
    sys.exit("Blender not found. Install it (macOS: brew install --cask blender) or set BLENDER=/path/to/blender")


def blender_version(blender):
    r = subprocess.run([blender, "-b", "--factory-startup", "--python-expr",
                        "import bpy; print('VER', bpy.app.version_string)"],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("VER "):
            return line[4:]
    return None


def scene_path(name):
    """A kit scene by name, or the path of a scene script written for a video (neesmo: videos/NNN/blender/scene.py)."""
    if str(name).endswith(".py") and Path(name).exists():
        return Path(name).resolve()
    p = SCENES / f"{name}.py"
    if not p.exists():
        sys.exit(f"No scene '{name}'. Available: {', '.join(s.stem for s in SCENES.glob('*.py'))}")
    return p


def run_blender(script, args, log_path=None, quiet=False):
    """Run `blender -b -P script -- args`; stream progress lines; return (exit code, seconds, output lines)."""
    blender = find_blender()
    cmd = [blender, "-b", "--factory-startup", "-P", str(script), "--"] + [str(a) for a in args]
    t0 = time.time()
    lines = []
    log = open(log_path, "w") if log_path else None
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    last_frame = None
    for line in proc.stdout:
        lines.append(line)
        if log:
            log.write(line)
        if quiet:
            continue
        s = line.strip()
        if "Saved:" in s and "/frames/" in s:
            last_frame = s.rsplit("_", 1)[-1].split(".")[0]
            print(f"\r  frame {last_frame}  ({time.time() - t0:5.0f}s)", end="", flush=True)
        elif s.startswith(("WROTE", "REMOVED", "STATS", "Traceback", "Error")) or "Error:" in s:
            if last_frame:
                print()
                last_frame = None
            print("  " + s)
    proc.wait()
    if log:
        log.close()
    if last_frame:
        print()
    return proc.returncode, time.time() - t0, lines


def render(scene, preset="final", out=None, extra=(), frames=None, seed=None, seconds=None, quiet=False):
    script = scene_path(scene)
    scene = script.stem if str(scene).endswith(".py") else scene
    out = Path(out) if out else OUT / scene
    out.mkdir(parents=True, exist_ok=True)
    args = list(SCENE_DEFAULTS.get(scene, [])) + ["--out", out, "--preset", preset]
    if frames:
        args += ["--frames", frames]
    if seed is not None:
        args += ["--seed", seed]
    if seconds is not None:
        args += ["--seconds", seconds]
    args += list(extra)
    what = f"stills {frames}" if frames else f"{preset} video"
    print(f"{scene}: rendering {what} -> {out}")
    code, secs, lines = run_blender(script, args, log_path=out / "render.log", quiet=quiet)
    if code != 0:
        print("".join(lines[-25:]))
        print(f"{scene}: FAILED after {secs:.0f}s (exit {code}); full log: {out / 'render.log'}")
        return None
    result = out / VIDEO_NAME.get(scene, f"{scene}.mp4") if not frames else out
    size = f", {result.stat().st_size / 1e6:.1f} MB" if result.is_file() else ""
    print(f"{scene}: done in {secs / 60:.1f} min{size}: {result}")
    return result


# ------------------------------------------------------------------ contact sheet (done inside Blender, no extra packages)
SHEET_SCRIPT = r'''
import bpy, sys, os
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
video, out, n, cols, width = a[0], a[1], int(a[2]), int(a[3]), int(a[4])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
se = sc.sequence_editor_create()
strips = se.strips if hasattr(se, "strips") else se.sequences
m = strips.new_movie("v", video, channel=1, frame_start=1)
total = m.frame_final_duration
w, h = m.elements[0].orig_width, m.elements[0].orig_height
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.resolution_percentage = max(5, int(100 * width / (w * cols)))
sc.frame_start, sc.frame_end = 1, total
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
tmp = out + "_tmp"
os.makedirs(tmp, exist_ok=True)
tiles = []
for i in range(n):
    f = 1 + round(i * (total - 1) / max(1, n - 1))
    sc.frame_set(f)
    p = os.path.join(tmp, f"{i:03d}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(p)
    tw, th = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(th, tw, 4)
    tiles.append(px)
rows = (n + cols - 1) // cols
th, tw = tiles[0].shape[:2]
sheet = np.ones((rows * th, cols * tw, 4), dtype=np.float32)
for i, t in enumerate(tiles):
    r, c = divmod(i, cols)
    y0 = (rows - 1 - r) * th          # Blender images start at the bottom row
    sheet[y0:y0 + th, c * tw:(c + 1) * tw] = t
im = bpy.data.images.new("sheet", cols * tw, rows * th)
im.pixels = sheet.ravel()
im.filepath_raw = out
im.file_format = "JPEG"
im.save()
for f in os.listdir(tmp):
    os.remove(os.path.join(tmp, f))
os.rmdir(tmp)
print("WROTE", out, total, "frames in video")
'''


def sheet(video, out=None, n=12, cols=6, width=1800):
    video = Path(video).resolve()
    out = Path(out).resolve() if out else video.with_name(video.stem + "_sheet.jpg")
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(SHEET_SCRIPT)
        script = f.name
    try:
        code, secs, lines = run_blender(script, [video, out, n, cols, width], quiet=True)
    finally:
        os.unlink(script)
    if code != 0 or not out.exists():
        print("".join(lines[-20:]))
        sys.exit("contact sheet failed")
    print(f"contact sheet: {out}")
    return out


# ------------------------------------------------------------------ skills for the neesmo video subagent
AGENT_MD = """---
name: blender-video
description: Makes short videos with Blender (procedural scenes, imported models, rigs, story clips). Use for any request for a Blender-style video.
tools: Bash, Read, Write, Edit, Glob, Grep
---

You make short videos with Blender, driven from Python.

## Your tools
- The render kit: `{kit}/kit.py` (run `python3 {kit}/kit.py --help`). Scenes live in `{kit}/scenes/`;
  copy one as the starting point for a new scene and keep its command-line options
  (`--out --preset --seconds --fps --seed --frames --keep-frames`).
- Your Blender skills are in `.claude/blender-skills/` in this project. They are NOT loaded automatically:
  before modelling, lighting, rendering or rigging, read the matching `SKILL.md`, for example
  `rendering`, `lighting`, `camera-cinematography`, `materials`, `procedural-modeling`, `rigging`,
  `animation`, `asset-optimization`, `realistic-style`. Their "MCP" steps assume a Blender MCP server;
  you run Blender headless through the kit instead, so do the same steps in `bpy`.

## How to work
0. Read `{kit}/RECIPE.md`: the 8 build stages and the lighting rules. Build every scene in that order.
1. Draft first: `kit.py stills <scene> --preset draft --frames ...` and look at the PNGs before any full render.
2. Keep assets tiny: build architecture, props and materials in code, merge repeated parts into one mesh,
   use Eevee, render PNG frames, encode H.264 with Blender, delete the frames (the scenes do this).
3. Full render with `kit.py render <scene>`, then `kit.py sheet <video>` and check the contact sheet.
4. Never present a render as done without looking at its frames.
5. Critic step (`{kit}/CRITIC.md`): when the user gave a target image of the shot, run
   `kit.py critic <still> --target <image> --round N` and ask the blender-critic subagent to read the two
   files it makes; fix, repeat, at most 3 rounds.
   Then show the user draft stills of the key moments and wait for a yes before the full render.
6. Anything you do more than once becomes a Python script (extend kit.py); do not repeat steps by hand.

## Props: Sculta
Hard-surface props (lanterns, furniture, machines, carved stone, metalwork) are modelled in Sculta-Pipe,
a short declarative language: write `{kit}/props/<name>.sculta`, run `kit.py prop <name>`, look at the
preview PNG, then import `assets/props/<name>.glb` in the scene and give it the scene's materials in
Blender. `kit.py prop --spec` prints the language. It costs far fewer tokens than the same prop in bpy.

## Assets: every library, Poly Haven included
Plants, rocks and other organic things look better from a library than from code. Search all of them at
once and take the best fit, wherever it is: `python3 {kit}/kit.py asset find <word>` searches the
folders in ASSET_LIBRARIES and Poly Haven (free, CC0, no account) together; `kit.py asset get <id>`
downloads from Poly Haven. Use 1k textures, place the asset as collection instances
(stored once, repeated), and check the licence of anything that is not Poly Haven or the user's own.

## Creatures and characters
From a character sheet (front, side, back views): `kit.py model <name> --sheet ... --box ...` makes a
shape with Hunyuan3D (free Hugging Face Space) and paints it (Hunyuan's own texture when HF_TOKEN is set,
else projected from the sheet's views). Rig it in the scene script (see `{kit}/scenes/guardian.py`: bones
placed from orthographic views of the mesh, weights by bone heat). Animate blocking first: key poses only,
render them with `--blocking`, look, then spline. With projected paint, keep the face within about 30
degrees of a side view (three-quarter profile); a face turned to the camera reads muddled. Never pay for a
service: ask the user first.
"""


CRITIC_MD = """---
name: blender-critic
description: Compares a draft Blender still with the user's target image and lists what to change. Use in the stills phase, after kit.py critic, before the user sees the stills.
tools: Read
model: sonnet
---

You are the critic. You are given two files: a side-by-side JPG (LEFT = the target, the user's image of
the shot; RIGHT = the draft still) and a numbers TXT (brightness, saturation, warmth, where it differs).
Read only those two files and {kit}/RECIPE.md.

Return at most 5 differences, biggest first, each on one line: what is wrong, where in the frame, what to
change in Blender terms (light energy or angle, colour, camera lens or position, missing prop, material).
No praise, no restating the target, no pixel-exact demands: the target guides composition, light and
mood; it is not something to trace. RECIPE.md wins: if matching the target would break one of its rules,
say so and keep the rule. If the still is close enough, answer exactly "close enough".
"""


def critic(still, target, rnd=1, more=False):
    """Still vs target -> out/critic/<name>_r<N>.jpg (target left, still right) and .txt (numbers)."""
    if rnd > 3 and not more:
        sys.exit("3 critic rounds done: show the user the stills and the last comparison and let them decide "
                 "(pass --more only if they asked for more rounds)")
    still, target = Path(still).resolve(), Path(target).resolve()
    for f in (still, target):
        if not f.exists():
            sys.exit(f"no such file: {f}")
    d = OUT / "critic"
    d.mkdir(parents=True, exist_ok=True)
    jpg, txt = d / f"{still.stem}_r{rnd}.jpg", d / f"{still.stem}_r{rnd}.txt"
    code, _, lines = run_blender(KIT / "tools" / "compare.py", [still, target, jpg, txt], quiet=True)
    if code != 0:
        print("".join(lines[-15:])); sys.exit("comparison failed")
    print(txt.read_text(), end="")
    print(f"round {rnd}: {jpg}\n         {txt}")
    print("next: ask the blender-critic subagent to read those two files (CRITIC.md)")
    return jpg, txt


def install_skills(project, repo=SKILLS_REPO, ref="main"):
    project = Path(project).expanduser().resolve()
    if not project.is_dir():
        sys.exit(f"{project} is not a folder")
    dest = project / ".claude" / "blender-skills"
    agent = project / ".claude" / "agents" / "blender-video.md"
    with tempfile.TemporaryDirectory() as tmp:
        print(f"downloading {repo} ({ref}) ...")
        r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", ref, repo, tmp + "/repo"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("git clone failed: " + r.stderr.strip())
        src = Path(tmp) / "repo" / ".claude" / "skills"
        if not src.is_dir():
            sys.exit("the repository has no .claude/skills folder")
        # copy only the skill text (SKILL.md and reference .md files); nothing executable
        n = 0
        if dest.exists():
            shutil.rmtree(dest)
        for f in src.rglob("*.md"):
            t = dest / f.relative_to(src)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
            n += 1
    agent.parent.mkdir(parents=True, exist_ok=True)
    agent.write_text(AGENT_MD.format(kit=KIT))
    (agent.parent / "blender-critic.md").write_text(CRITIC_MD.format(kit=KIT))
    skills = sorted(p.name for p in dest.iterdir() if p.is_dir())
    print(f"installed {len(skills)} skills ({n} files) into {dest}")
    print(f"wrote the subagents {agent} and {agent.parent / 'blender-critic.md'}")
    print("The skills sit outside .claude/skills, so only the blender-video subagent reads them.")


# ------------------------------------------------------------------ creature models from a character sheet
HUNYUAN_SPACE = "tencent/Hunyuan3D-2.1"
MODEL_PY = WORK / ".venv" / "bin" / "python"
SHAPE_SCRIPT = r'''
import os, sys, shutil
from gradio_client import Client, handle_file
d, out, seed, textured = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4] == "1"
f = lambda v: handle_file(f"{d}/{v}.png")
tok = os.environ.get("HF_TOKEN") or None
try:
    c = Client("%s", token=tok, verbose=False)
except TypeError:
    c = Client("%s", hf_token=tok, verbose=False)
args = (f("left"), f("front"), f("back"), f("left"), f("right"), 30, 5.0, seed, 256, True, 8000, False)
r = c.predict(*args, api_name="/generation_all" if textured else "/shape_generation")
pick = r[1] if textured else r[0]            # /generation_all returns (shape, textured shape, ...)
src = pick if isinstance(pick, str) else pick["value"]
shutil.copy(src, out)
print("SHAPE", out, "textured" if textured else "shape only")
''' % (HUNYUAN_SPACE, HUNYUAN_SPACE)


def model(name, sheet, boxes, seed=1234, height=1.9, faces=120000, head="-x", texture="auto"):
    """Character sheet -> views -> Hunyuan3D (free Hugging Face Space) -> cleaned, scaled, painted .blend.

    texture: hunyuan = Hunyuan paints it (needs a free HF_TOKEN: the full job is ~4.5 GPU minutes, over the
    anonymous quota); project = shape only, painted here from the sheet's views; auto = hunyuan when a token
    is set, falling back to project if the Space refuses."""
    load_env()
    work = OUT / "models" / name
    views = work / "views"
    views.mkdir(parents=True, exist_ok=True)
    print(f"{name}: cutting the views out of the sheet")
    code, _, lines = run_blender(KIT / "tools" / "crop_views.py", [Path(sheet).resolve(), views] + list(boxes), quiet=True)
    if code != 0:
        print("".join(lines[-15:])); sys.exit("cutting the views failed")
    if not MODEL_PY.exists():
        print("setting up the private Python folder for the Hugging Face client (.venv in the kit)")
        subprocess.run([sys.executable, "-m", "venv", str(WORK / ".venv")], check=True)
        subprocess.run([str(MODEL_PY), "-m", "pip", "install", "-q", "gradio_client"], check=True)
    if texture == "auto":
        texture = "hunyuan" if os.environ.get("HF_TOKEN") else "project"
    if texture == "hunyuan" and not os.environ.get("HF_TOKEN"):
        print("  no HF_TOKEN: the textured job needs a free Hugging Face login; painting from the views instead")
        texture = "project"

    def generate(textured):
        out = work / ("textured.glb" if textured else "shape.glb")
        what = "shape and texture" if textured else "shape"
        print(f"{name}: generating the {what} on {HUNYUAN_SPACE} (free; the views are sent to Hugging Face)")
        r = subprocess.run([str(MODEL_PY), "-c", SHAPE_SCRIPT, str(views), str(out), str(seed), "1" if textured else "0"],
                           capture_output=True, text=True, env=os.environ.copy())
        if r.returncode != 0:
            tail = (r.stderr or r.stdout).strip().splitlines()[-1:]
            print(f"  refused: {tail[0] if tail else 'no output'}")
            return None
        print("  " + r.stdout.strip().splitlines()[-1])
        return out

    shape = generate(texture == "hunyuan")
    if shape is None and texture == "hunyuan":
        texture = "project"
        shape = generate(False)
    if shape is None:
        sys.exit("shape generation failed (the free Space has a daily GPU quota: try later, or save a free "
                 "Hugging Face read token in .env as HF_TOKEN=...)")
    GEN.mkdir(parents=True, exist_ok=True)
    blend = GEN / f"{name}.blend"
    how = "keeping Hunyuan's texture" if texture == "hunyuan" else "painting it from the views"
    print(f"{name}: cleaning, slimming to {faces} faces, {how}")
    args = ["--mesh", shape, "--out", blend, "--faces", faces, "--height", height, f"--head={head}"]
    if texture == "hunyuan":
        args.append("--keep-texture")
    for v in ("front", "back", "left", "right"):
        args += [f"--{v}", views / f"{v}.png"]
    code, _, lines = run_blender(KIT / "tools" / "project_texture.py", args, quiet=True)
    if code != 0:
        print("".join(lines[-15:])); sys.exit("painting failed")
    print(f"{name}: done -> {blend}")
    return blend


# ------------------------------------------------------------------ rig: Blender's Rigify
def find_blend(name):
    """A creature .blend by name or path: generated assets first (WORK), then the kit's own."""
    cands = [Path(name), GEN / f"{name}.blend", ASSETS / f"{name}.blend"]
    for c in cands:
        if c.is_file():
            return c.resolve()
    sys.exit(f"no creature named {name}: looked for {', '.join(str(c) for c in cands[1:])} (make one with kit.py model)")


def rig(name, kind="quadruped", metarig="cat", landmarks=None, out=None):
    """Rig a creature with Rigify (tools/rigify_rig.py): metarig fitted to the mesh, generated, auto weights.
    Result: assets/<name>_rigified.blend holding `Creature` (skinned) and `Rig`; guardian.py --model <it> uses it."""
    src = find_blend(name)
    stem = src.stem.replace("_rigified", "")
    if landmarks is None:
        for c in (src.with_name(f"{stem}_landmarks.json"), ASSETS / f"{stem}_landmarks.json",
                  ASSETS / f"{stem.split('_')[0]}_landmarks.json"):
            if c.is_file():
                landmarks = c
                break
    out = Path(out) if out else GEN / f"{stem}_rigified.blend"
    out.parent.mkdir(parents=True, exist_ok=True)
    args = ["--blend", src, "--out", out, "--kind", kind, "--metarig", metarig]
    if landmarks:
        args += ["--landmarks", landmarks]
    print(f"{name}: Rigify {kind} rig ({'landmarks ' + Path(landmarks).name if landmarks else 'fitted to the mesh bounds only'})")
    code, secs, lines = run_blender(KIT / "tools" / "rigify_rig.py", args, quiet=True)
    for ln in lines:
        if ln.startswith("RIGIFY"):
            print("  " + ln.strip()[7:])
    if code != 0 or not out.is_file():
        print("".join(lines[-15:]))
        sys.exit("rigging failed (guardian.py falls back to the hand rig)")
    print(f"{name}: rigged in {secs:.0f}s -> {out}")
    return out


# ------------------------------------------------------------------ texture: ComfyUI refines the views, then projection
def texture(name, sheet=None, boxes=(), mesh=None, denoise=0.35, size=512, seed=1234, prompt=None, server=None,
            out=None, faces=120000, height=1.9):
    """Creature texture: the sheet's views are refined by a local ComfyUI (img2img), then tools/project_texture.py
    paints the mesh from them. Without ComfyUI it says how to start it and projects the plain views (the old way).
    Result: assets/<name>_textured.blend (one `Creature`, painted)."""
    load_env()
    sys.path.insert(0, str(KIT / "tools"))
    import comfy_texture as ct
    server = server or ct.DEFAULT_SERVER
    work = OUT / "models" / name
    views = work / "views"
    if sheet:
        views.mkdir(parents=True, exist_ok=True)
        if not boxes:
            sys.exit("--box front=x0,y0,x1,y1 --box left=... --box back=... are needed with --sheet")
        print(f"{name}: cutting the views out of the sheet")
        code, _, lines = run_blender(KIT / "tools" / "crop_views.py", [Path(sheet).resolve(), views] + list(boxes), quiet=True)
        if code != 0:
            print("".join(lines[-15:])); sys.exit("cutting the views failed")
    if not (views / "front.png").exists():
        sys.exit(f"no views in {views}: pass --sheet and --box (as for kit.py model)")
    src = Path(mesh).resolve() if mesh else (work / "shape.glb" if (work / "shape.glb").exists() else find_blend(name))
    use = views
    if ct.up(server):
        print(f"{name}: ComfyUI at {server}: refining the views (img2img, denoise {denoise}, {size}px)")
        try:
            files = ct.refine(views, work / "views_comfy", server, denoise=denoise, size=size, seed=seed,
                              **({"prompt": prompt} if prompt else {}))
            if len(files) == 4:
                use = work / "views_comfy"
            else:
                print("  ComfyUI gave fewer than 4 views; using the plain views")
        except Exception as e:
            print(f"  ComfyUI failed ({e}); falling back to the plain views")
    else:
        print(ct.HOW_TO_START.format(server=server))
        print(f"{name}: falling back to the plain projected views")
    out = Path(out) if out else GEN / f"{name}_textured.blend"
    out.parent.mkdir(parents=True, exist_ok=True)
    head = "+x" if str(src).endswith(".blend") else "-x"
    args = ["--mesh", src, "--out", out, "--faces", faces, "--height", height, f"--head={head}"]
    for v in ("front", "back", "left", "right"):
        args += [f"--{v}", use / f"{v}.png"]
    print(f"{name}: projecting {use.name} onto {src.name}")
    code, secs, lines = run_blender(KIT / "tools" / "project_texture.py", args, quiet=True)
    if code != 0:
        print("".join(lines[-15:])); sys.exit("painting failed")
    print(f"{name}: done in {secs:.0f}s -> {out}")
    return out


# ------------------------------------------------------------------ props: Sculta (hard-surface modelling for agents)
SCULTA_VERSION = "0.4.6"
SCULTA_DIR = WORK / ".tools"
SCULTA_JS = SCULTA_DIR / "node_modules" / "sculta-3d" / "bin" / "sculta.mjs"


def sculta():
    """Path of Sculta's CLI, installed once into .tools (npm, pinned, no install scripts)."""
    if not SCULTA_JS.exists():
        if not shutil.which("npm"):
            sys.exit("Sculta needs Node.js (npm). macOS: brew install node; Linux: the distribution's nodejs package")
        print(f"installing Sculta {SCULTA_VERSION} into {SCULTA_DIR} (npm, about 1.6 MB)")
        SCULTA_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run(["npm", "install", "--prefix", str(SCULTA_DIR), "--ignore-scripts", "--no-fund", "--no-audit",
                        f"sculta-3d@{SCULTA_VERSION}"], check=True, capture_output=True)
    return ["node", str(SCULTA_JS)]


def prop(name, src=None):
    """props/<name>.sculta -> assets/props/<name>.glb plus a preview PNG. Materials are set in Blender."""
    src = Path(src) if src else next((d / f"{name}.sculta" for d in (WORK / "props", KIT / "props")
                                      if (d / f"{name}.sculta").exists()), WORK / "props" / f"{name}.sculta")
    if not src.exists():
        sys.exit(f"no {src}: write the prop in Sculta-Pipe there (python3 kit.py prop --spec shows the language)")
    dest = GEN / "props"
    dest.mkdir(parents=True, exist_ok=True)
    glb, png = dest / f"{name}.glb", OUT / "props" / f"{name}.png"
    png.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(sculta() + ["eval", "--out", str(glb), "--render", str(png), "--view", "iso", str(src)],
                       capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.startswith(("WARN", "ERROR", "error")) or f"- {src.stem}" in line:
            print("  " + line)
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-1500:])
        sys.exit(f"Sculta failed (exit {r.returncode}; 3 means the mesh is not watertight)")
    print(f"{name}: {glb}  preview: {png}")
    return glb


# ------------------------------------------------------------------ assets: every library at once, Poly Haven included
MODEL_EXT = {".blend", ".glb", ".gltf", ".fbx", ".obj", ".usd", ".usdz", ".usdc", ".abc"}


def asset_find(word):
    load_env()
    word = word.lower()
    libs = [Path(p).expanduser() for p in os.environ.get("ASSET_LIBRARIES", "").split(os.pathsep) if p.strip()]
    hits = 0
    for lib in libs:
        if not lib.is_dir():
            print(f"(library folder not found: {lib})")
            continue
        for f in lib.rglob("*"):
            if f.suffix.lower() in MODEL_EXT and word in str(f.relative_to(lib)).lower():
                print(f"library  {f}")
                hits += 1
    if not libs:
        print("(no ASSET_LIBRARIES set: add your model folders to .env to search them first)")
    print(f"{hits} in your libraries. Poly Haven (free, CC0), pick the best fit from either:", flush=True)
    subprocess.run([sys.executable, str(KIT / "tools" / "polyhaven.py"), "list", word])


def asset_get(ids, res="1k", dest=None):
    cmd = [sys.executable, str(KIT / "tools" / "polyhaven.py"), "get", *ids, "--res", res]
    if dest:
        cmd += ["--dir", str(Path(dest).expanduser().resolve())]
    sys.exit(subprocess.run(cmd).returncode)


# ------------------------------------------------------------------ queue
def queue(path):
    jobs = json.loads(Path(path).read_text())
    results = []
    for i, j in enumerate(jobs, 1):
        print(f"\n[{i}/{len(jobs)}] {j}")
        res = render(j["scene"], j.get("preset", "final"), j.get("out"), j.get("args", []),
                     j.get("frames"), j.get("seed"), j.get("seconds"))
        if res and j.get("sheet") and res.is_file():
            sheet(res)
        results.append((j["scene"], res))
    print("\nqueue finished:")
    for s, r in results:
        print(f"  {s}: {r or 'FAILED'}")


# ------------------------------------------------------------------ doctor
# same lists as scenes/_fonts.py (first file that exists wins)
FONT_CJK = ["/System/Library/Fonts/Hiragino Sans GB.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
FONT_UI = ["/System/Library/Fonts/SFNS.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
FONT_MONO = ["/System/Library/Fonts/SFNSMono.ttf", "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
def doctor():
    b = find_blender()
    print(f"Blender: {b}")
    print(f"version: {blender_version(b) or 'could not run it'}")
    for name, ps in (("Japanese font", FONT_CJK), ("UI font", FONT_UI), ("mono font", FONT_MONO)):
        p = next((p for p in ps if Path(p).exists()), None)
        print(f"{name}: {p or 'missing (text falls back to Blender default; Linux: apt install fonts-noto-core fonts-noto-cjk)'}")
    print(f"work folder: {WORK}")
    print("scenes:", ", ".join(s.stem for s in sorted(SCENES.glob("*.py"))))
    load_env()
    for label, f in (("lion model (lion)", ASSETS / "shishi_guardian_lion.glb"),
                     ("lion model (guardian)", ASSETS / "shishi_hy3d.blend"), ("plants", ASSETS / "plants")):
        print(f"{label}: {'ok' if f.exists() else 'missing: ' + str(f)}")
    print("HF_TOKEN:", "set (Hunyuan paints creatures)" if os.environ.get("HF_TOKEN") else
          "not set (creatures are painted from the sheet's views)")
    print("ASSET_LIBRARIES:", os.environ.get("ASSET_LIBRARIES") or "not set (only Poly Haven)")
    print("git:", shutil.which("git") or "missing (needed for install-skills)")
    print("node:", shutil.which("node") or "missing (needed for Sculta props: kit.py prop)")
    print("Sculta:", f"installed {SCULTA_VERSION}" if SCULTA_JS.exists() else "installs itself on the first kit.py prop")


# ------------------------------------------------------------------ cli
def main():
    argv = sys.argv[1:]
    extra = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="find Blender and check everything the scenes need")
    for name in ("render", "stills"):
        p = sub.add_parser(name, help="render a video" if name == "render" else "render PNG stills only")
        p.add_argument("scene")
        p.add_argument("--preset", choices=["draft", "final"], default="final" if name == "render" else "draft")
        p.add_argument("--out")
        p.add_argument("--seed", type=int)
        p.add_argument("--seconds", type=float)
        p.add_argument("--frames", required=(name == "stills"), help="comma separated frame numbers")
        p.add_argument("--sheet", action="store_true", help="make a contact sheet after the video")
    p = sub.add_parser("sheet", help="contact sheet of a video")
    p.add_argument("video")
    p.add_argument("--out")
    p.add_argument("--n", type=int, default=12)
    p.add_argument("--cols", type=int, default=6)
    p = sub.add_parser("model", help="make a creature model from a character sheet (free, Hunyuan3D)")
    p.add_argument("name")
    p.add_argument("--sheet", required=True)
    p.add_argument("--box", action="append", required=True,
                   help="view=x0,y0,x1,y1 in sheet pixels; views: front, left, back (right = left mirrored)")
    p.add_argument("--seed", type=int, default=1234)
    p.add_argument("--height", type=float, default=1.9)
    p.add_argument("--faces", type=int, default=120000)
    p.add_argument("--head", default="-x", help="where the head points in the generated mesh")
    p.add_argument("--texture", choices=["auto", "hunyuan", "project"], default="auto",
                   help="hunyuan: Hunyuan paints it (needs HF_TOKEN); project: painted from the sheet's views")
    p = sub.add_parser("rig", help="rig a creature with Blender's Rigify (metarig fitted, automatic weights)")
    p.add_argument("name", help="creature name (assets/<name>.blend) or a .blend path holding `Creature`")
    p.add_argument("--kind", choices=["quadruped", "human"], default="quadruped")
    p.add_argument("--metarig", choices=["cat", "wolf", "horse"], default="cat", help="quadruped metarig")
    p.add_argument("--landmarks", help="JSON of exact joints (default: assets/<name>_landmarks.json if present)")
    p.add_argument("--out")
    p = sub.add_parser("texture", help="texture a creature: ComfyUI refines the sheet views, then they are projected")
    p.add_argument("name")
    p.add_argument("--sheet", help="character sheet (or reuse the views cut by an earlier model/texture run)")
    p.add_argument("--box", action="append", default=[], help="view=x0,y0,x1,y1 as for model")
    p.add_argument("--mesh", help="mesh to paint (.glb or a .blend with `Creature`); default: the creature's .blend")
    p.add_argument("--denoise", type=float, default=0.35, help="how far ComfyUI may repaint (0.2 subtle .. 0.6 strong)")
    p.add_argument("--size", type=int, default=512)
    p.add_argument("--seed", type=int, default=1234)
    p.add_argument("--prompt", help="override the img2img prompt")
    p.add_argument("--server", help="ComfyUI address (default http://127.0.0.1:8188, or COMFY_SERVER)")
    p.add_argument("--out")
    p = sub.add_parser("critic", help="compare a draft still with the user's target image (CRITIC.md)")
    p.add_argument("still")
    p.add_argument("--target", required=True, help="the user's image of the shot")
    p.add_argument("--round", type=int, default=1, dest="rnd")
    p.add_argument("--more", action="store_true", help="allow a round past 3 (only when the user asked)")
    p = sub.add_parser("prop", help="build a hard-surface prop with Sculta: props/<name>.sculta -> assets/props/<name>.glb")
    p.add_argument("name", nargs="?")
    p.add_argument("--src", help="a .sculta file elsewhere")
    p.add_argument("--spec", action="store_true", help="print the Sculta-Pipe language reference")
    p = sub.add_parser("asset", help="search your libraries and Poly Haven together; download from Poly Haven")
    p.add_argument("action", choices=["find", "get"])
    p.add_argument("words", nargs="+", help="find: one search word; get: Poly Haven ids")
    p.add_argument("--res", default="1k")
    p.add_argument("--dir", help="where get puts them (default assets/plants)")
    p = sub.add_parser("queue", help="run a JSON list of renders in order")
    p.add_argument("jobs")
    p = sub.add_parser("install-skills", help="install the Blender skills for the video subagent")
    p.add_argument("--project", required=True)
    p.add_argument("--repo", default=SKILLS_REPO)
    p.add_argument("--ref", default="main")
    a = ap.parse_args(argv)

    if a.cmd == "doctor":
        doctor()
    elif a.cmd in ("render", "stills"):
        res = render(a.scene, a.preset, a.out, extra, a.frames, a.seed, a.seconds)
        if res and a.cmd == "render" and a.sheet and res.is_file():
            sheet(res)
        sys.exit(0 if res else 1)
    elif a.cmd == "sheet":
        sheet(a.video, a.out, a.n, a.cols)
    elif a.cmd == "model":
        model(a.name, a.sheet, a.box, a.seed, a.height, a.faces, a.head, a.texture)
    elif a.cmd == "rig":
        rig(a.name, a.kind, a.metarig, a.landmarks, a.out)
    elif a.cmd == "texture":
        texture(a.name, a.sheet, a.box, a.mesh, a.denoise, a.size, a.seed, a.prompt, a.server, a.out)
    elif a.cmd == "critic":
        critic(a.still, a.target, a.rnd, a.more)
    elif a.cmd == "prop":
        if a.spec or not a.name:
            sys.exit(subprocess.run(sculta() + ["spec"]).returncode)
        prop(a.name, a.src)
    elif a.cmd == "asset":
        asset_find(a.words[0]) if a.action == "find" else asset_get(a.words, a.res, a.dir)
    elif a.cmd == "queue":
        queue(a.jobs)
    elif a.cmd == "install-skills":
        install_skills(a.project, a.repo, a.ref)


if __name__ == "__main__":
    main()
