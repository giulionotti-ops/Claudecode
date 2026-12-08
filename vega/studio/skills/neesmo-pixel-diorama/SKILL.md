---
name: neesmo-pixel-diorama
description: "Pixel diorama style: crisp pixel-art sprites with dark outlines (nearest-neighbour pixels) standing in a lit three.js 3D diorama: blocky ruined walls and towers, chunky yellow-green pixel grass in depth layers with blurred foreground, warm low sun with big bloom, haze, depth of field, fireflies. Drawn fully in code (three.js in headless Chromium), no AI images. Use for fantasy, ruins, quests, retro-game flavoured legends, adventure and mystery tales."
---

# Pixel diorama

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the working demo.

## Look (match this level of detail)
- Pixel-art sprites (characters, creatures, props) with dark outlines and hard nearest-neighbour pixels, no smoothing, standing as billboards inside a real lit 3D scene.
- Blocky ruined walls, towers and stone steps built from boxes with chunky pixel-style textures, broken tops, moss.
- Chunky yellow-green pixel grass planted in several depth layers; the nearest layer is blurred in the foreground.
- Warm low sun with a big bloom, long soft shadows, golden haze fading into the distance, depth of field.
- Fireflies and dust motes drifting through the light.
- Motion: sprites walk or idle with a few pixel frames, slow camera push or orbit, grass sways, light flickers.

## Engine (`engine/`)
- `scene.html` - the working demo (three.js WebGL). Copy it per video, keep its helpers, swap the cast and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- `node_modules` links to `../../neesmo-3d/engine/node_modules` (run the neesmo-3d install once); the scene loads three.js from `/node_modules/three/...` and `render.js` serves the folder over http. WebGL runs on SwiftShader: keep 2D canvases used as textures on the CPU (`getContext('2d',{willReadFrequently:true})`).
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep sprite pixels hard and a consistent pixel size; no smooth scaling.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, grass, fireflies).
