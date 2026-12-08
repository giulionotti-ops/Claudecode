---
name: neesmo-cinematic-realism
description: "Cinematic realism style: Film-like 3D realism: golden-hour light, volumetric clouds and mist, jagged mountain ranges, soft depth of field and a slow drifting camera, like a nature film shot. Drawn fully in code (Canvas2D + three.js in headless Chromium), no AI images. Use for travel, nature, history and mystery stories, big landscapes, calm awe moments."
---

# Cinematic realism

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the working demo (A striped hot-air balloon rises out of a sea of clouds into the sunrise over the peaks.).
For shots with a character, also study `examples/ref_character_1..3.png` (look only, never copy that character): toy-like realistic materials (brushed metal, cloth), strong warm rim light and god rays through haze, shallow depth of field with a soft background, light motion blur on fast moves, bloom on highlights.

## Look (match this level of detail)


## Engine (`engine/`)
- `scene.html` - the working demo. Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- three.js scene (WebGL). `node_modules` links to `../../neesmo-3d/engine/node_modules` (run the neesmo-3d install once). WebGL runs on SwiftShader: keep 2D canvases used as textures on the CPU (`getContext('2d',{willReadFrequently:true})`) or the first render stalls.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).
