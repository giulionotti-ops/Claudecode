---
name: neesmo-block-craft
description: "Block craft style: a cinematic block-game look rendered in Blender Cycles. Worlds built on a true block grid (1 block = 1 m, 16 px per face, hard nearest-neighbour pixels), characters on the standard 64x64 player model with layered skins and extra 3D armour pieces, and moody film lighting: fire and torch glow, moonlight shafts through volumetric haze, bloom, depth of field. Use for medieval, samurai, knight, survival, adventure, mystery and game-flavoured stories."
---

# Block craft

Cinematic block-game look, drawn fully in code in Blender 4.3 (Cycles, CPU is fine). No AI images.
`examples/` shows the bar: `1_wide.jpg`, `2_fire.jpg`, `3_kage.jpg`, `5_roof.jpg` (samurai stills), `templars_face.jpg` (episode frame), `skins_layered.png` (layered skins).

## Look (match this level)
- **Block grid.** Every world is voxels: 1 block = 1 m, every face a 16x16 texture with hard pixels (`interpolation='Closest'`). Ruins, caved-in walls, roof holes and props are made of blocks and pixel-true boxes.
- **Characters.** The standard player model: 64x64 skin, 8 px head, 4 px arms and legs (pixel size `P=.9375/16`), overlay layer inflated .25 px (hat .5).
- **Bendable rig (always for animation).** Arms and legs are two 6 px segments each (`bendlimb` in `engine/rig/scene.py`): knees pivot on the front edge and bend back (positive x), elbows pivot on the back edge and bend forward (negative x), so the joint never opens a gap. Walks bend the swing knee (up to ~.9 rad) and bob the hips; crouches use the two-bone IK (`ik(H)`: thigh `-a`, knee `2a`) with the torso leaning forward. Held props follow the hand every frame (`hand matrix @ OFF`) and ease from the floor into the hand over 5 frames.
- **Animated faces.** The head front is painted as plain skin; eyes, brows, nose and mouth live on 16x16 expression sheets (`faces/<name>.png`, half-pixel detail) on a plane just in front of the face, one shown per frame (`hide_render` keys, constant). Standard set: neutral, blink, look_side, look_down, surprise, focus, focus_blink, grin, smile, smile_blink, proud, sad, talk_open/mid/wide/o/closed. Blink every 2-4 s; for dialogue map Rhubarb mouth cues to the talk_* sheets (A/X closed, B mid, C/D open/wide, E/F o).
- **Always add extra layers.** Every character gets overlay layers (hat, jacket, sleeves, pants), painted like the best library skins: only on raised parts (plates, hems, crests, ears, hoods), the rest left transparent so the base shows through; jagged or torn hems; bright edge highlights and dark outlines. Add extra 3D pieces where they help: shoulder plates, helmet horns, capes, swords, scabbards, belts.
- **Lighting is the point.** Warm fire or torch light inside (point lights with `visible_volume_scatter=False` so the haze stays clean), cold moon or sun outside (SUN light, small angle) cutting shafts through a Principled Volume haze box (density ~.06, anisotropy ~.45). AgX "Medium High Contrast", FOG_GLOW bloom in the compositor, depth of field on close shots.
- **Fire.** Use the pack's campfire flame frame on crossed planes with a pure Emission + Transparent material that casts no shadow; glowing lit logs and embers under it; light sits just above the flame, never inside it.
- Every story gets its own original cast, skins and set (no copies of existing characters, franchises or player skins).

## Engine (`engine/`)
Blender: use the Blender 4.3 binary on the machine (`blender -b ...`). Python with PIL for skins.
- `get_blocks.sh <episode dir>` - downloads the vanilla block textures into `<dir>/blocks` (from Mojang's public bedrock-samples repo) and copies our painted blocks (`custom_blocks/`: shoji, torn shoji, tatami, banners). Textures are fetched per job, never committed.
- `parts.py` - shared helpers, split on `#---`: [0] obj/key/ease/curve/texmat/colmat/blk, [1] voxel face builder (only visible faces), [2] player model (`PARTS`, `skinbox`, `player`) with overlay layers. Scenes `exec` these parts.
- `stills/` - samurai stills scene: `scene.py` (half-ruined room, irori fire, moon through the roof, two samurai, shots in `SHOTS`), `skins.py` (Skin painter + the layered samurai skins, cape). Copy `engine/stills/` to the job folder plus `engine/parts.py` as `scene_parts.py`, run `get_blocks.sh <job folder>`, then: `python3 skins.py && SAMPLES=16 PCT=40 blender -b -t 8 -P scene.py` for tests, `SAMPLES=48` for finals. Env: `SHOT` (comma list), `FIRE`, `MOON`, `HAZE`, `FLAME`.
- `episode/` - animated dialogue episode (Templar hall; copy it to the job folder and run `get_blocks.sh` there): `scene.py`, `skins.py`, `episode.json` (`seconds`), `dialog.json` (`[start_s, speaker, line]`). For each line make a voice wav named `<start>.wav` and Rhubarb mouth cues `rhubarb -f json <start>.wav -o <start>.json`; `scene.py` builds and saves `episode.blend` with the lip sync and camera keyed. Render `blender -b episode.blend -o frames/ -a`, then encode 24 fps with ffmpeg and mix the voices plus a bed and SFX (`sound-effects` skill).
- `rig/` - bendable rig reference and test (grey studio, shadow-catcher floor composited over flat grey): `skins.py` paints an example character (Wren) with layered skin, the face sheets and a pixel sword; `scene.py` builds the rig, the walk -> crouch -> pick up sword -> talk performance and the camera. `python3 skins.py && SAMPLES=8 PCT=40 STILLS=1,4.3,6.5 blender -b -P scene.py` for test stills, without `STILLS` it saves `rig.blend` to render with `-a`. Reuse `bendlimb`, the face planes and the hand-follow code in every new scene. Example: `examples/rig_test.mp4`.
- `get_skin.sh <dir> name|mineskin|texture ...` - reference skins into `<dir>/ref_skins`: `name` = any player's current skin by Minecraft name (official Mojang API), `mineskin <n>` = latest public uploads from MineSkin's open API (unlabelled, good for variety), `texture <hash>` = by textures.minecraft.net hash. Old skins come as 64x32 (no overlay layers): upgrade them to 64x64 before use.
- Skin sources: open to agents = Mojang API, MineSkin (mineskin.org), Crafatar / mc-heads / Minotar (skin by player name), SkinMC (skinmc.net, browse). laby.net, NameMC, the Skindex, Planet Minecraft and NovaSkin have a human check: never try to get around it; ask the owner to browse there and send player names (then `get_skin.sh name`) or the PNGs.
- Use reference skins to study layering and as a base the owner picked; new characters still get their own painted skin.
- Check test stills (low samples) against `examples/` before any full render.

## Rules
- Characters keep player-model proportions; props and doors at true block size.
- Skins: paint with `Skin.paint(part, fn)`; check the 64x64 sheet scaled 8x before rendering.
- Every shot has light contrast (warm inside vs cold outside) and some motion in episodes (camera drift, flicker, breathing idle).
