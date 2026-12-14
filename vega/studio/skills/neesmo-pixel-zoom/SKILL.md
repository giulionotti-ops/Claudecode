---
name: neesmo-pixel-zoom
description: "Pixel Zoom explainer style: a cutscene-style 16-bit pixel-art character (Cloudflare FLUX.2 klein, expression variants edited from one base so face and background match) that the camera dives into through iris transitions: a cross-section 'cube' scene, then a cell/micro close-up, with code-animated layers (particles, receptors, lightning, signal pulses), typewriter 5x7 bitmap labels with dotted leader lines, punch zooms and screen shake, ending back on the character with a reaction and one big yellow payoff word. 9:16 1080x1920, 24 fps, chiptune SFX made in numpy. Use for body, biology, medicine and everyday-science why/how explainers (why bites itch, why we yawn, what a sneeze is) as 10-15 s shorts."
---

# Pixel Zoom

Pixel-art cutscene character + zoom-into-the-body science explainer. Worked example: `examples/mosquito-itch/` ("Why do mosquito bites itch?", 12.5 s; story beats in its README). `template.html` is that example as the engine, with markers to swap per video.

## Look
- Outlined 16-bit cutscene art: bold black pixel outlines, 3-tone cel shading, chunky visible pixels, ~64 colours total (one shared palette), muted warm dusk palettes (orange sky, deep green trees, mustard shirt). Fireflies/particles are 1-3 px squares.
- Scenes are drawn at 270x480 native, shown at 540x960, ffmpeg upscales x2 nearest to 1080x1920. Never smooth, never anti-alias.
- Science layers are drawn in code on flat colour fields: cross-section (skin layers, capillaries, cells) then cell micro (membrane, granules, nerve). Keep the colour of each actor consistent (saliva green, mast cell purple, histamine pink, signal pale yellow).
- Text: 5x7 bitmap font (A-Z 0-9 ! ? . , - + % :), 3x scale for labels, 7x for the payoff word, white with black drop shadow, payoff in yellow #FFE040.

## Story recipe (10-15 s, one idea)
1. Hook, character beat (0-3 s): character in a calm dusk scene, something happens to the body (bite, sneeze, yawn). Reaction frame (surprised) + punch zoom.
2. Zoom 1 (3-6 s): camera dives into the spot (exponential zoom), iris reveals the cross-section "cube" scene. Layer 1 science: the intruder acts (needle, saliva particles). 1-2 labels.
3. Zoom 2 (6-9.5 s): zoom into a target, iris reveals the cell/micro scene. Layer 2 science: the reaction chain (granules, receptors, lightning, signal pulses). Shake on the climax.
4. Payoff (9.5-12.5 s): iris back to the character, reaction loop (scratching, annoyed face) + flash + one big yellow payoff word ("ITCH!"). Optionally loop into frame 0.
Rules: every named thing gets a label (typewriter + dotted leader line), max ~1 per 1.2 s, at most 2 words. True facts only.

## Pipeline
1. Art (scripts need CLOUDFLARE_AI_TOKEN + CLOUDFLARE_ACCOUNT_ID, read from env or ~/.env (the app saves them there when the owner connects Cloudflare in Settings › System › Logins), never print them):
   - Base character: `python3 scripts/cfedit.py base.png "<style prefix> + subject" 576 1024` (no input images = text to image).
   - Variants: `python3 scripts/cfedit.py annoyed.png "<edit prefix> ... Only change his expression to annoyed" 576 1024 base.png`.
   - Backgrounds/props: `python3 scripts/cfimg.py out.png "prompt"` (schnell, 1024x1024) or cfedit.
2. `python3 scripts/char_frames.py art/ base.png surprised.png annoyed.png scratch.png` aligns variants to the base (scale/offset search), BOX-downscales to 270x480, quantizes everything to one 64-colour palette and keeps base pixels wherever the variant matches, so background never jitters. Writes `char_<name>.png`.
3. Copy `template.html` next to your art (set `window.ART_DIR` and `window.ART` at the bottom), edit cam / anim / LABELS / geometry (search the [ART] [GEOM] [SCENE] [CAM] [ANIM] [LABELS] [FX] markers). Cube and micro scenes can be code-drawn (see drawSkin/drawTissue) or an AI art sprite pixelated the same way.
4. `python3 scripts/sfx.py sfx.wav <seconds>` after editing the CUES times to match labels/whooshes.
5. `node render.js scene.html <frames> frames/` (~300 frames = ~30 s), then `./encode.sh frames out.mp4 sfx.wav`.
   (encode = `ffmpeg -framerate 24 -i frames/f%04d.png -i sfx.wav -vf "scale=1080:1920:flags=neighbor,format=yuv420p" -c:v libx264 -crf 16 -preset slow -c:a aac -b:a 160k -movflags +faststart -shortest out.mp4`). Voice can be mixed in later.

## Prompt templates that worked
- Style prefix (base character and scenes): `detailed 16-bit pixel art, bold black pixel outlines, cel shading with 3 tones, muted warm palette, chunky visible pixels, indie game cutscene style, no text` + subject and setting ("a young man leaning on a wooden porch railing at dusk, orange sky, fireflies, full body from knees up, vertical").
- Edit prefix (expression/pose variants): `keep this exact image: same man, same pixel art style, same outlines, same colours, same framing, same background ... Only change his expression to <annoyed / surprised>` (or "only change his right hand so he scratches his forearm").
- Cross-section / micro scenes: describe as a "cross-section diagram" in the same style prefix.

## Gotchas
- schnell (cfimg.py) rejects width/height/seed: prompt + steps only, always 1024x1024. klein (cfedit.py) takes any w/h and optional input images.
- The Cloudflare NSFW filter false-positives on "pink tissue" / "body tissue" style words. Say "cross-section diagram", "skin layers diagram", "cell diagram".
- Iris transitions: the next scene must be revealed already full-screen at z=1 (iris circle grows over it); only start its zoom/pan AFTER the reveal. Zooming during the reveal looks broken.
- Animate hands/small motion by jiggling a cropped sprite of the edited frame (template: `hand` crop of char_scratch1 with a 4-step offset loop) instead of generating more frames: every extra edit drifts in scale/pose.
- Keep characters proportionate (klein sometimes gives big heads/tiny hands; reroll or edit "natural proportions").
- Original characters only, no IP (no copies of existing game/anime characters). New character + scenes per story.
- Variants must be generated from the SAME base image as input; edit prompts that change composition break the merge (more than ~15% changed pixels is a warning sign).
- Only the characters in font F render; add glyphs to F for other symbols. Everything is deterministic in t, so re-render single frames freely.

## Cost and speed
- Cloudflare Workers AI free tier: 10,000 neurons/day. klein ~60 neurons per 576x1024 image, schnell ~58. A full short (base + 3 variants + 2 backgrounds) is ~350 neurons; reroll freely.
- Render: ~300 frames = ~30 s (PixiJS in headless Chromium, swiftshader). Encode a few seconds. SFX instant.

## Dependencies
- `node_modules` symlink points at `../../neesmo-3d/engine/node_modules` like the sibling skills; if `pixi.js` is not there, render.js falls back to `$PIXI_ROOT`, then `/root/glazier-40k/pixel-test/node_modules` (pixi.js ^8.23). Fix with `npm i pixi.js playwright` in this folder (remove the symlink first).
- Python: numpy, Pillow. ffmpeg. playwright (chromium) for Node.
