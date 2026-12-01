---
name: neesmo-cel-quest
description: "Cel Quest style: a cel-cartoon adventure reel where viewers vote on what happens next. 2.5D world (layered sky, sea, hills and ground at real depths) with a moving camera (truck, dolly, crane, roll, shake), flat billboard characters that always face the camera, 3D bevel lighting with drop shadows, one very thin black outline on scenery, game HUD (team HP, clock, storm timer), monster battle screen (HP bars, typed dialog), yellow-word punch captions and a vote card for the next part. Drawn fully in code (SVG in headless Chromium), no AI images. Use for interactive story series, 'choose what happens next' reels, creature, fantasy, survival and game-like adventures (not only monster-collector stories)."
---

# Cel Quest

Vertical 1080x1920 reel, 10-20 s per part. Each part ends on a vote (comment 1, 2 or 3); the next part opens with the result.

## Engine (`engine/`)
- `world.js` - defs (gradients, lighting filters f3d/f3b/f3c, drop shadow), camera `CAM={x,y,z,roll}` and `layer(z, svg)`, scenery (sky, sun, clouds, sea, islands, boat, headland with lighthouse and cottage, hills, path, dock, ledge, cliff top, fence, sign, rocks, tufts, flowers, blades), cast (`mira`, `fizz`, `wyrm`, `splash`, `flame`).
- `ui_block.js` - `hud()`, `voteResult()`, `voteOptions()`, `battle()`, `caption()` (`*word*` = yellow, `|` = new line), `badge()`, `fireball()`, `rain()`.
- `shots3d.js` - `frame(t)`: one block per shot, sets `CAM` and stacks layers far to near. Copy and rewrite this per video.
- `scene3d.html` - loads timing.js + the three files. `render.js` - `SCENE=scene3d.html node render.js <width> <outdir> [t1,t2,...]` (no list = full 30 fps).
- `mix.py` - music bed (synth), ducking, voice, synthesized SFX -> mix.wav. Reads `timing.json` and `voice/f1..fN.wav`.

## Rules of the look
- Depth: far layers z 40 (sky), 16/9 (clouds), 6 (sea), 4-5 (headland), 2.2 (hills), 1 (ground + characters), 0.55 (blurred foreground). Parallax comes from z, never fake it.
- Every shot moves the camera: push in on reveals, truck with walking, pull back + crane up + shake on big moments, small roll on tension, crane down on the final vote.
- Characters: flat billboards, thick dark outline, `lit()` bevel lighting, drop shadow. Lots of small shapes (seams, pockets, fluff, scales, highlights in the eyes).
- Scenery and props: wrap in `scen(()=>...)` - rim light top-left, shade bottom-right, ONE very thin black outline, texture details in soft colours (not black).
- Captions centred low (y 1520; 1650 in battle shots), 2 beats per line, key word yellow.
- Battle: enemy box top-left, own creature box right, dialog box bottom, typed text, HP drains with ease, screen shake + white flash on hits.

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
