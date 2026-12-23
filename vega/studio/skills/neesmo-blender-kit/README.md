# blender-video-kit

Short videos made with Blender from Python. Architecture and materials are built in code; hard-surface
props are modelled in Sculta; plants and other organic things come from your model libraries and Poly
Haven (free, CC0), searched together;
creatures are the owner's own models or free library models (Quaternius, Poly Pizza, Kenney, Sketchfab
with a checked licence), rigged with Rigify. No AI-generated models. Eevee renders, Blender encodes H.264,
and the PNG frames are deleted.

Read RECIPE.md first: the stages and rules every video follows.

## Commands
```
python3 kit.py doctor                          # Blender found? fonts? scenes?
python3 kit.py stills street --frames 10,118   # quick draft PNGs (seconds)
python3 kit.py render street --sheet           # 12 s video + contact sheet -> out/street/
python3 kit.py render street --seed 21 -- --title "Night Shift"
python3 kit.py render lion -- --save-blend     # The Last Lantern + the rigged lion .blend
python3 kit.py sheet out/street/street.mp4     # contact sheet of any video
python3 kit.py critic out/guardian/still_0070.png --target shot.png --round 1   # still vs target
python3 kit.py queue jobs.example.json         # several renders back to back
python3 kit.py render guardian                 # 5 s story clip: the temple lion roars at golden hour
python3 kit.py render guardian -- --blocking --preset draft --frames 1,49,69   # grey key poses
python3 kit.py rig shishi_hy3d                 # Rigify rig + automatic weights -> assets/shishi_hy3d_rigified.blend
python3 kit.py prop stone_lantern              # props/stone_lantern.sculta -> assets/props/stone_lantern.glb
python3 kit.py asset find shrub                # all libraries at once, Poly Haven included
python3 kit.py asset get shrub_02 fern_02      # Poly Haven, CC0, 1k textures -> assets/plants/
python3 kit.py install-skills --project ~/neesmo
```
Settings go in `.env` (copy `.env.example`; git ignores `.env`): `ASSET_LIBRARIES` (your model folders).
Everything after `--` goes to the scene script. Each scene's options are in its docstring.

## Scenes
- `scenes/street.py`: a city street built up on camera in 8 stages (Blockout, Detail, Color, Texture,
  Materials, Sky, Sun, Air), with title, progress bar, labels and captions. `--seed` gives a new street.
- `scenes/lion.py`: the Shishi guardian lion refined (merged mesh, fur, flowing mane, emerald eyes,
  full rig with foot IK, tail and face controls) in a 16 s story, *The Last Lantern*.
  Needs `assets/shishi_guardian_lion.glb`.
- `scenes/lion_light.py`: the same story with `assets/shishi_lightweight.glb` (gold collar, bells,
  anklets, jade, tassels on the rig) and the faster settings: 30% less fur, lighter fog, shadows on
  the 3 nearest lanterns only.

- `scenes/guardian.py`: *The Guardian*, 5 s. The lion (`assets/shishi_hy3d.blend`), rigged in
  the script, lifts its head to the lanterns and roars in a temple courtyard built in code (granite,
  marble terrace and stairs, lacquer columns, lattice doors over lit paper, painted beams, bracket sets,
  curved glazed-tile roof, silk lanterns, stone lantern, bronze incense burner with smoke) with Poly
  Haven plants in stone planters. `--blocking` renders the key poses stepped in grey.

## Creatures
Use the owner's models, or pick one from a free library into a folder under `ASSET_LIBRARIES`. Save it as
`assets/<name>.blend` with one object, `Creature`, then rig it with Rigify (below). Never swap Rigify for
another rigger, and never generate models with AI (owner rules).

## Rigging with Rigify
- `kit.py rig <name>` (tools/rigify_rig.py): adds Blender's built-in Rigify metarig (quadruped: cat by default,
  wolf and horse too; `--kind human` for people), turns it to the kit's frame, fits it to the mesh (bounding boxes,
  then a landmarks JSON of exact joints, e.g. `assets/shishi_landmarks.json`), drops the finger and face bones,
  generates the rig (IK legs, FK/IK, spine, neck, head, jaw, tail controls) and skins the mesh with automatic weights
  (envelope, then nearest bone, if that fails). `guardian.py` rigs through it by default (`--rig rigify`) and is
  animated through the Rigify controls (`neck`, `head`, `jaw`, `chest`, `tail.001..004`, `brow.L/R`); `--rig hand`
  keeps the older hand-placed rig, and a Rigify failure falls back to it by itself. Rigify is part of Blender
  (GPL-3.0-or-later); the rigs you make are yours.
- `tools/walk_test.py` (cheap rig test, Workbench, no ground or set, the lion alone on a plain background):
  `blender -b --factory-startup -P tools/walk_test.py -- --blend assets/X_rigified.blend --out DIR [--stills]`
  writes `rig-walk-test.mp4` (540x960 walk, planted feet), `texture-fit.jpg` (front/side/back/3-4) and posed stills.
- `tools/biped.py` (people): `Biped(rig, mesh)` with `run`, `jump` and `pose` on the Rigify controls; hips and stride are fitted to the leg
  length of each character (`tools/gait.py`, the same run as Thornfall). `--prepare hero.glb --out assets/hero.blend` takes the exact joints from a
  UE-style skeleton (Quaternius), then `kit.py rig hero --kind human`. `--blend X_rigified.blend --out DIR` = test clip, sheet, knee and foot numbers.
- Rigify needs no GPU. No GPU here, so Eevee renders are slow (minutes per frame).

## Critic step
In the stills phase, when the user gives a target image of the shot (made with ChatGPT), `kit.py critic`
puts target and still side by side with brightness, saturation and warmth numbers, and the
`blender-critic` subagent (written by `install-skills`) lists up to 5 things to change. At most 3 rounds,
then the user decides. Details in `CRITIC.md` (idea from github.com/achimala/dream-loop).

## Props (Sculta)
Hard-surface props are written in Sculta-Pipe (`props/<name>.sculta`, about 1.5 KB for the stone
lantern) and built with `kit.py prop <name>`: a watertight glTF in `assets/props/` and a preview PNG in
`out/props/`. Sculta (github.com/wrong-nebula/sculta, GPL-3.0 tool, pinned 0.4.6) installs itself into
`.tools/` through npm the first time; it needs Node. Scenes import the glTF and set its materials in
Blender. `kit.py prop --spec` prints the language.

## Assets
`kit.py asset find <word>` searches the folders in `ASSET_LIBRARIES` and Poly Haven together; take the
best fit from any of them. `kit.py asset get <ids>` downloads Poly Haven glTFs (1k) into `assets/plants/`. Scenes place assets as collection instances: stored once, repeated.

## Making a new scene
Copy a scene, keep its options (`--out --preset --seconds --fps --seed --frames --keep-frames`), and
the kit runs it like the others: `python3 kit.py render myscene`.

## Skills for neesmo
`install-skills` copies the skill text from github.com/arjun988/blender-skills into
`<project>/.claude/blender-skills/` and writes the subagent `<project>/.claude/agents/blender-video.md`.
The skills sit outside `.claude/skills`, so only that subagent reads them.
