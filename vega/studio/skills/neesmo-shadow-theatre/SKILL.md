---
name: neesmo-shadow-theatre
description: "Shadow theatre style: Shadow-puppet theatre: black cut-out puppets with lace-like punched patterns and jointed limbs on rods, against a glowing amber paper screen with faint layered scenery. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for folk tales, Asian and Middle-Eastern legends, fables, journeys, spooky or warm stories."
---

# Shadow theatre

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the working demo (A rider on a water buffalo crosses the screen at dusk, raising a lantern as bats fly.).

## Look (match this level of detail)
- A backlit paper screen: warm amber/orange glow, brightest at the upper centre (the lamp), falling to deep brown-orange at the edges; soft vignette; faint paper fibre texture; visible dark wooden screen frame at the edges.
- Background silhouettes in several depths: far mountains as pale soft shapes (blurred, slightly darker than the glow), mid peaks darker, near foreground rocks and grass tufts near black with crisp edges.
- Subject: a shadow puppet (Indonesian/Chinese style, original design) — black silhouette with intricate lace cutouts (dots, scales, spirals, filigree) so light shines through holes; jointed parts (separate head, legs, tail pieces with pivot pins); thin dark control rods running down to the bottom of the screen, swaying.
- Slight lamp flicker (global brightness wobble), soft blur on far objects, crisp on puppets pressed to the screen.
- Motion: puppet pieces move on their joints with the rods; parallax among silhouette layers.

## Engine (`engine/`)
- `scene.html` - the working demo. Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).
