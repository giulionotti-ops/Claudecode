---
name: neesmo-chinese-ink
description: "Chinese ink style: Chinese ink-wash painting on rice paper: misty grey mountain layers fading to white, dry-brush ridges, tiny pines, sparse figures, a red seal stamp, lots of empty space. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for Chinese and East Asian legends, poems, calm wisdom tales, journeys, nature stories."
---

# Chinese ink

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the current `engine/scene.html` (misty peaks, waterfall, pagoda, bamboo, sun). The older ferryman/crane demo is kept as `engine/scene-ferryman.html`.

## Look (match this level of detail)
- Near-white rice paper (#fbfaf7) with faint fibres, speckle and a soft warm vignette; no frame.
- Tall misty grey mountains: each mass is a wash that is dark at the crest and fades to nothing toward the base, covered with dry-brush strokes (many thin vertical strokes plus a few long wide folds) and a broken dark outline on the ridge. Far peaks very pale, near cliffs dark with crack marks.
- Soft white mist bands drift between layers and swallow the lower half of the peaks; plenty of empty paper.
- Waterfall: white ribbon between dark cliffs with falling streaks and rising spray at the foot, into a pale river with drifting ripple strokes.
- Pagoda with upturned roofs on a cliff among pines (stacked needle tufts on thin trunks) and round foliage clumps with bare twigs.
- Big red sun (rough edge, brush-mottled) in the top corner, a small flock of birds with flapping wings.
- Bamboo in the foreground: ink stalks with nodes and many pointed leaves that sway in the wind.
- Tiny boat with a standing boatman bobbing on the river; ripples behind it.
- Two small red seal stamps in the bottom-left corner.
- Motion: mist drift, water streaks, leaf sway, wing flaps, boat bob, slow parallax camera drift and push.

## Engine (`engine/`)
- `scene.html` - the default demo (authored in 686x1056 ref units, scaled to 1080x1920; render.js launches plain `chromium.launch()`). Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).

## Story scene (`engine/scene-story.html`)
A 5 s "little story" built on `scene.html` (same landscape, `scene.html` untouched): a fisherman rows out of morning mist toward the waterfall (oar strokes, ripples, wake), a red-crowned crane lifts off a pine and glides past him, he stops rowing and turns to look up as the red sun breaks through the mist, then the crane crosses the sun. Camera pushes in and drifts. Beats are timed in `window.frame(t)`: rowing model `oarTip/boatX`, crane path `CP` keypoints, sun `rise`. Reuse by swapping the cast and editing those timings. Figures are scaled large (boat 3.4x, crane 1.9x) so they read at 1080x1920. Render takes ~4 min for 150 frames.
