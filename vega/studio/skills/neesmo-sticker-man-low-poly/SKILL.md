---
name: neesmo-sticker-man-low-poly
description: "Sticker Man Low Poly style (was Cel Quest): an adventure reel where viewers vote on what happens next. The world is real 3D low-poly (three.js: faceted mountains and cliffs, pine forests, wind-blown grass, faceted water and cloud sea, block clouds, warm sun and lavender shade), plus ready low-poly props and buildings from Polyfork, with a moving camera; characters are flat cartoon stickers (thick dark outline, soft shading, drop shadow, NO white border) standing in the 3D world. Game HUD, yellow-word punch captions, battle screen and a vote card for the next part. Drawn fully in code in headless Chromium, no AI images. Use for interactive story series, 'choose what happens next' reels, creature, fantasy, survival and game-like adventures."
---

# Sticker Man Low Poly

Vertical 1080x1920 reel, 10-20 s per part. Each part ends on a vote (comment 1, 2 or 3); the next part opens with the result.
`examples/reference-lowpoly.png` is the world look to match; `examples/lowpoly-f1..f3.jpg` are frames of the working demo (Mira and Fizz chase a kite to a cliff edge).

## World engine (`engine3d/`) - use this for every shot
- `scene.html` - three.js scene: `buildTerrain()` (non-indexed faceted terrain from `Hgt(x,z)`, flat-shaded Lambert, per-face colour by height and slope), `facetPlane()` for water and cloud sea, block clouds, cone pines, rock and grass `InstancedMesh` (grass sways with gusts every frame), fog, sky gradient, kite with tail and string. `camAt(t)` keeps the camera relative to the ground under the hero. Copy it per video and rewrite the set, camera and timeline in `window.frame(t)`.
- `chars.js` - the cast drawn as SVG (`mira()`, `fizz()`, poses). `sticker()` turns each pose into a canvas texture with a soft drop shadow; characters are `THREE.Sprite` billboards anchored at the feet with a blob shadow on the ground.
- Render: `node engine3d/render.js <scene.html> <outdir> 30 <seconds> [t1,t2]`, then `engine3d/encode.sh <frames> <out.mp4> [mix.wav]`. `node_modules` links to `../../neesmo-3d/engine/node_modules`.
- WebGL runs on SwiftShader: keep every 2D canvas on the CPU (`getContext('2d',{willReadFrequently:true})`) or the first render stalls; about 1 s per frame.

## Props and sets (Polyfork)
Buildings, furniture, boats, rocks and other props come from Polyfork (polyfork.dev): about 1,000 free low-poly GLBs in real metres, CC BY 4.0, no key. Full API in `references/polyfork.md`.
- Find: `python3 engine3d/polyfork.py search <words>` (id, title, size in m); `thumbs <id>...` saves hero renders to check before picking.
- Fetch into the video's scene folder: `python3 engine3d/polyfork.py get <id>... --out models`. It writes `models/<id>.glb` and appends the credit lines to `CREDITS.txt`. Put those lines in the video description.
- Place: never rescale a model (real metres; size the cast to them). Base is y=0. For small props on rocks or decks, set y from a downward raycast on the big pieces (`groundY()` in the demo). Keep `NoToneMapping` (no ACES).
- Worked demo: `engine3d/scene_props.html` (lighthouse at dusk, Mira and Fizz relight the lamp; frame in `examples/props-lighthouse.jpg`). Its header lists the model ids to fetch. It shows:
  - the `PLACE` list `[id, x, y|'g', z, rotY]`;
  - `paperize()`: Lambert flat shading, paper-grain map, faint light cut edges;
  - the faceted animated sea;
  - the sweeping lamp beam;
  - the HUD paper-grain overlay;
  - the code-drawn cast redrawn every frame (`put()` with `chars.js`).
- Use Polyfork for man-made things and set dressing; keep the coded terrain, water and sky for big landscapes. Mix both freely.
- Cast stays the code-drawn sticker cast (`chars.js`) or new code-drawn characters, not AI images.

## Rules of the look
- Everything except the characters is 3D low-poly: hard flat facets, no outlines, no textures, warm sunlit faces and cool lavender shade, aerial haze on far ridges.
- Characters stay flat stickers: thick dark outline, soft cel shading, many small details (seams, pockets, fluff, eye highlights), drop shadow, no white die-cut border.
- Never put scenery between the camera and the hero; frame the hero in the lower third with the goal (kite, monster, door) above.
- Every shot moves the camera: track with running, push in on reveals, pull back and lift on big moments, small shake on landings.
- HUD (name, level, hearts, % bar, day/time/place) top, captions low (y ~1600), key word yellow.
- The older 2.5D SVG engine in `engine/` (HUD, battle, vote card, `mix.py` sound mix, dock look) still works; reuse its UI and mix, but build the world in `engine3d/`.

## Cast
The default cast is original (Mira, Fizz, Tidewyrm). Design new characters per story with the same detail level.

### When the owner gives a reference image
Make a character inspired by it, never a copy or look-alike:
- Keep the mood and broad traits: colour scheme, body type, pose, attitude, power theme.
- Redraw every feature in our own shapes. Change the single most recognisable mark of the original (its exact crest, face, emblem or pattern) on purpose.
- New name, never the original's name, in captions, battle text and titles.
- Check: it should remind a fan of the reference, but nobody should be able to say "that IS character X".
- Show one still at 540 first and let the owner steer feature by feature (eyes, crest, jaw, fins) before any full render.
If the owner asks for an exact copy of a franchise character, tell them the rights and risk are theirs (strikes, demonetisation); they supply that art themselves.

## Long form (16:9, 3-12 min)
- Set `W=1920,H=1080` in `world.js`, change the stage size in `scene3d.html` and the viewport ratio in `render.js` (`w*9/16`), and the layer centre in `layer()` to `(960,540)`. Scenery already spans x -900..1980; shift the camera `CAM.y` down about 400 so the horizon sits at the upper third.
- Re-lay the UI for wide: HUD top-left, battle boxes left/right of centre, captions at y 950, vote card centred.
- One episode = several parts in a row (walk, encounter, battle, twist), each 30-90 s, with a chapter title card between parts. Keep the camera moving in every shot and end on the vote.
- Render in chunks of about 60 s (one `frame()` file per chunk), mix each, then join with ffmpeg concat.

## Steps
1. Write the lines (hook, stakes, reveal, battle, low-HP cliffhanger, vote with 3 options). Make the voice with the channel's voice tool, speed 1.1x, save `voice/f1..fN.wav`, write `timing.json` + `timing.js` (`window.TM={lines,starts,end}`).
2. Rewrite `shots3d.js` for the story. Render stills at 540 for each shot, check them, fix.
3. Full render at the target width, `python3 mix.py`, then `ffmpeg -framerate 30 -i out/f%04d.png -i mix.wav -vf scale=W:H(even) -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest out.mp4`.

## Harbour-dock look (engine/dock.js)

Dusk harbour scene: big ship wall with tiers, portholes and lifeboats, wide dark plank deck, crates, soft-shaded thin-outlined characters, HUD boxes, dark-teal dialog box, smoke puff, bold white/yellow captions. Render with `SCENE=scene_dock.html node render.js 1080 out 1` (`?mode=b` for dialog + smoke). Stills in `examples/dock_a.png`, `dock_b.png`. Use original ship name, characters and creatures only.
