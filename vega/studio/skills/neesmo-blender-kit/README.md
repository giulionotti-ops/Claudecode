# blender-video-kit

Short videos made with Blender from Python. Architecture and materials are built in code; hard-surface
props are modelled in Sculta; plants and other organic things come from your model libraries and Poly
Haven (free, CC0), searched together;
creatures come from a character sheet through Hunyuan3D (free). Eevee renders, Blender encodes H.264,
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
python3 kit.py model lion --sheet sheet.png --box front=... --box left=... --box back=...
python3 kit.py rig shishi_hy3d                 # Rigify rig + automatic weights -> assets/shishi_hy3d_rigified.blend
python3 kit.py texture shishi_hy3d --sheet lion_sheet.png --box front=... --box left=... --box back=...   # ComfyUI-refined paint
python3 kit.py prop stone_lantern              # props/stone_lantern.sculta -> assets/props/stone_lantern.glb
python3 kit.py asset find shrub                # all libraries at once, Poly Haven included
python3 kit.py asset get shrub_02 fern_02      # Poly Haven, CC0, 1k textures -> assets/plants/
python3 kit.py install-skills --project ~/neesmo
```
Settings go in `.env` (copy `.env.example`; git ignores `.env`): `HF_TOKEN` (free Hugging Face read
token) and `ASSET_LIBRARIES` (your model folders).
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

- `scenes/guardian.py`: *The Guardian*, 5 s. The Hunyuan3D lion (`assets/shishi_hy3d.blend`), rigged in
  the script, lifts its head to the lanterns and roars in a temple courtyard built in code (granite,
  marble terrace and stairs, lacquer columns, lattice doors over lit paper, painted beams, bracket sets,
  curved glazed-tile roof, silk lanterns, stone lantern, bronze incense burner with smoke) with Poly
  Haven plants in stone planters. `--blocking` renders the key poses stepped in grey.

## Creatures from a character sheet
`kit.py model <name> --sheet <png> --box view=x0,y0,x1,y1 ...` (front, left, back; right = left mirrored):
1. cuts the views (tools/crop_views.py, inside Blender);
2. sends them to the free Hunyuan3D 2.1 Space on Hugging Face (the views leave this computer);
3. with `HF_TOKEN` set, Hunyuan paints the model too (about 4.5 of the free account's 5 GPU minutes a
   day); without it, or if the Space refuses, the shape only (about 30 s, fits the anonymous quota);
4. tools/project_texture.py cleans it (drops crumbs, 120k faces, feet on the floor, head +X, metres) and,
   for a shape only, paints it from the sheet: each face from the sharpest view that can see it.
Result: `assets/<name>.blend` with one object, `Creature`. Rig it in the scene script (see guardian.py).
Sheets work best as clean orthographic front, side and back views, neutral pose, mouth closed, even light.
With projected paint keep the face within ~30 degrees of a side view: frontal faces read muddled.

## Rigging with Rigify, textures with ComfyUI
- `kit.py rig <name>` (tools/rigify_rig.py): adds Blender's built-in Rigify metarig (quadruped: cat by default,
  wolf and horse too; `--kind human` for people), turns it to the kit's frame, fits it to the mesh (bounding boxes,
  then a landmarks JSON of exact joints, e.g. `assets/shishi_landmarks.json`), drops the finger and face bones,
  generates the rig (IK legs, FK/IK, spine, neck, head, jaw, tail controls) and skins the mesh with automatic weights
  (envelope, then nearest bone, if that fails). `guardian.py` rigs through it by default (`--rig rigify`) and is
  animated through the Rigify controls (`neck`, `head`, `jaw`, `chest`, `tail.001..004`, `brow.L/R`); `--rig hand`
  keeps the older hand-placed rig, and a Rigify failure falls back to it by itself. Rigify is part of Blender
  (GPL-3.0-or-later); the rigs you make are yours.
- `kit.py texture <name> --sheet ... --box ...` (tools/comfy_texture.py): sends the sheet's four views to a local
  ComfyUI (`/prompt` with `workflows/texture_img2img_api.json`: SD 1.5 img2img, denoise 0.35, 512 px, standard
  library only), then paints the mesh from the refined views with tools/project_texture.py. If ComfyUI is not
  running it prints how to start it (`main.py --cpu --listen 127.0.0.1 --port 8188`) and projects the plain views.
  Server install notes: `/root/comfyui/START.md`. Licences: ComfyUI GPL-3.0; Stable Diffusion 1.5 weights
  (Comfy-Org/stable-diffusion-v1-5-archive, fp16) CreativeML OpenRAIL-M (free, commercial use allowed, with use
  restrictions). Nothing is sent off the computer.
- GPU notes: this server has none, so ComfyUI runs on the CPU (measured: about 40 s per sampling step, 7 to 11 min per 512 px view at 10 steps; the whole lion sheet took 36 min) and Eevee renders are
  slow (minutes per frame). On a user's NVIDIA GPU ComfyUI takes seconds per view (drop `--cpu`, use CUDA PyTorch)
  and Eevee renders in real time. UniRig stays optional (needs CUDA); Rigify needs none.
  Measured result on the lion: at denoise 0.35 SD 1.5 repaints details (jade medallion lost, back view turned into a different creature), so the original paint was kept for the render; use `--denoise 0.2` or skip the texture step unless the sheet is rough.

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
