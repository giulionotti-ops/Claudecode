---
name: neesmo-tarot-card
description: "Tarot card style: A vintage tarot card filling the screen: aged cream card stock, gold double borders, arched window, roman numeral and title ribbon; inside a muted printed landscape with hatching, puffy outlined clouds and one symbolic hero. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for fortune, fate and mystery stories, myths, symbolic tales, mystic or esoteric topics."
---

# Tarot card

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the working demo (Card XVII THE WANDERER: a white stag with lantern antlers leaps between two peaks.).

## Look (match this level of detail)
- A vintage tarot card: aged cream card stock, thin double gold/brown line borders, arched top window, Roman numeral in a small cartouche at top centre, small ornate sun-wheel corner medallions, thin filigree vines with leaves along the top arch.
- Inside: muted vintage print palette: ochre/orange gradient sky with teal-blue patches, small four-point stars, a sun with long thin ray lines; layered lavender-grey mountains with snow facets and fine hatching; olive-green mid mountains; puffy cream clouds with double ink outlines and soft embossed-looking inner shading; rows of small scalloped wave/cloud patterns; dark brown pointed foreground peaks with hatched shading.
- Subject: clean dark ink outlines, fine repeated scale/fur marks, soft cel shading, warm orange/red accents, muted greens.
- Print feel: paper grain, subtle hatching/halftone in shadows, faint vignette.
- Motion: subject moves, clouds drift, gentle parallax, slow push.

## Engine (`engine/`)
- `scene.html` - the working demo. Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).
