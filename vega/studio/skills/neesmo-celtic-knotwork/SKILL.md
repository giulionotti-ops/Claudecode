---
name: neesmo-celtic-knotwork
description: "Celtic knotwork style: Old Celtic manuscript panel: cream parchment dotted with tiny spirals, braided knot borders, flat folk mountains and spiral clouds, and creatures whose bodies weave into interlaced knots. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for Celtic and Norse myths, folk legends, sea serpents and dragons, old-world tales."
---

# Celtic knotwork

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the working demo (A small boat sails a dotted sea; a sea serpent rises and ties its body into a knot.).

## Look (match this level of detail)
- Cream/ivory parchment base with faint fine crosshatch/linen texture and paper grain.
- Flat layered horizontal bands like a paper theatre: cream sky band with faint repeated spiral motifs; big puffy cream clouds with dark ink outlines and spiral curls inside; band of mid-blue mountains, darker indigo band, purple band; sea of rows of small repeated ink spiral waves on cream filling the bottom; dark brown jagged rocks at the very bottom.
- Golden sun disc with a triskele symbol and thin radiating rays. Dotted red stitch lines under clouds.
- Subject: flat colour (green, gold, red, orange), bold dark outlines, knotwork/triskele medallions inside, banded belly, interlace pattern along the body.
- Frame: braided rope border (diagonal red/white/blue twist) around the picture, rounded corners.
- Motion: layers slide at different speeds (parallax), spiral waves rotate/scroll gently, clouds drift, subject moves through.

## Engine (`engine/`)
- `scene.html` - the working demo. Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).
