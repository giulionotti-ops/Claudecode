---
name: neesmo-chinese-ink
description: "Chinese ink style: Chinese ink-wash painting on rice paper: misty grey mountain layers fading to white, dry-brush ridges, tiny pines, sparse figures, a red seal stamp, lots of empty space. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for Chinese and East Asian legends, poems, calm wisdom tales, journeys, nature stories."
---

# Chinese ink

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the working demo (A ferryman poles his boat through mist as a crane glides down across the mountains.).

## Look (match this level of detail)
- Warm rice-paper base (pale beige-grey) with soft fibre texture and subtle vignette; rounded-corner picture.
- Ink-wash mountains: layered peaks, each with a confident dark brush outline (varying width, dry-brush breaks) on the ridge, and soft grey wash fading downward into mist; far layers very pale, near layers darker; mist bands between layers.
- Little pine trees drawn as stacked horizontal brush dabs on thin trunks on ridges; small dots/moss marks on slopes.
- Auspicious curl clouds: outlined spiral cloud shapes (ink line, unfilled).
- Red square seal stamp with a spiral glyph in the top-right corner.
- Subject in ink: dark line drawing with grey wash shading, fine scale or feather texture lines, darker accents; slightly transparent like ink on paper.
- Motion: subject moves through, mist drifts, slight parallax, ink strokes can "paint in".

## Engine (`engine/`)
- `scene.html` - the working demo. Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).
