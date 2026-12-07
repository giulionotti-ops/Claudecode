---
name: neesmo-stained-glass
description: "Stained glass style: A cathedral window in a stone wall: hundreds of small irregular glass pieces in rich jewel colours, thick dark lead lines, light glowing through, scenes built in layers (sky, mountains, sea) with a few bold animals or figures. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for myths, legends, saints and miracles, sea and nature tales, calm or epic stories."
---

# Stained glass

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the working demo (A whale leaps from a glass sea under a sun and lands back as a butterfly flies off.).

## Look (match this level of detail)
- Hundreds of small irregular glass pieces (Voronoi-like polygons, 4-7 sides, ~30-70 px at 1080 wide), separated by thick dark lead lines (~5-8 px, near-black brown, rounded joins).
- Pieces are not flat: subtle internal gradient, faint streaky/seedy glass texture, fine diagonal brush streaks, brightness variation piece to piece, backlit glow (lighter centres).
- Palette: deep cobalt/ultramarine sky made of long horizontal shard strips with diagonal light rays; sun in a top corner as a yellow disc of wedge pieces with radiating ray pieces; lilac, violet, peach and amber mountains and clouds; warm amber and purple lower areas.
- Big subject made of larger pieces with lead outline, segmented belly bands, highlight pieces.
- Frame: thin inner border band with alternating red/white/blue dots; outer dark weathered stone/brick wall around a rounded-corner window.
- Motion: subject moves across the window, light shimmers across pieces (moving highlight band), sun rays pulse, gentle camera drift/zoom. Background pieces stay put; the subject is its own leaded panel.

## Engine (`engine/`)
- `scene.html` - the working demo. Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).
