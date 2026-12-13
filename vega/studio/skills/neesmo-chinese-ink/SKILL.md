---
name: neesmo-chinese-ink
description: "Chinese ink style: Chinese ink-wash painting on rice paper: misty grey mountain layers fading to white, dry-brush ridges, tiny pines, sparse figures, a red seal stamp, lots of empty space. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for Chinese and East Asian legends, poems, calm wisdom tales, journeys, nature stories."
---

# Chinese ink

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.png` is the look to match; `examples/f1..f3.jpg` are frames of the current `engine/scene.html` (misty peaks, waterfall, pagoda, bamboo, sun). The older ferryman/crane demo is kept as `engine/scene-ferryman.html`.

## Look (v4: hand-painted with a real brush, sumi-e / shuimo)
Not clean vector. Study refs: monk and fisherman in a few huge loose dry-brush strokes with grey wash inside, misty wet-ink mountains with dark pine accents, bird/branch in a few confident strokes, dragon with feathery dry-brush and splatter.
- Every mark is a brush stroke from `engine/brush.js`: tapered, made of many bristle lines with wobble and dry breaks; wet wash with blurred, grain-eroded edges and a darker pooled rim; ink splatter; rice paper with mottling, fibres and speckle. Ink layers are transparent canvases, multiplied onto the paper.
- Ink density runs from pale grey wash to rich black; most of the paper stays empty; touches of red only (sun, seals, crane crown, berries).
- Mountains: wash that fades to nothing toward the base, dry vertical cun strokes, broken dark ridge line, dark wet accents, pines as stacked side-brush tufts, small pagodas. Mist is a soft white sprite with dry streaks.
- Calligraphy columns (pseudo-characters from strokes) and red carved seals.
- Fisherman: big straw hat, hunched old man: head+hat about a quarter of seated height, sitting low on sloping shoulders with no neck, white beard falling over the coat, sleeves down to hands on the oar, loose raincoat of wide wet strokes with ragged dry-brush hem and side flares; crane: grey wash body, dry-brush wings with black feathery tips, red crown.
- Proportions rule: every character has natural human proportions. A seated figure is about 3.5-4 head-heights tall (hat included), shoulders 2-2.5 head widths, with the coat following the body (sloped shoulders, hunched back, knees under the lap), never a dome or haystack. Figure vs props: the boat is clearly bigger than the person (he is about 1/4-1/3 of its length) and the hull rim covers his lower legs. Check against a real seated person before shipping.
- Motion: rowing, wing flaps, mist drift, slow camera push; static layers are cached to offscreen canvases.
- Weakest spots now: wing shapes are still rod-like, bamboo leaves read stiff, face is a blank paper oval, raincoat is still a smooth dome silhouette (hem flares are faint). Dragon not included.

## Engine (`engine/`)
- `brush.js` (brush toolkit) + `ink-scene.js` (shared painted scene); `scene.html` (landscape demo) and `scene-story.html` (5 s story) are thin wrappers calling `InkScene.init({story})`. Pixel space 1080x1920; render.js serves the engine folder. Old demo: `scene-ferryman.html`.
- (old text) `scene.html` - Copy it per video, keep its drawing helpers, swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock). `window.ready` may preload.
- Stills: `node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5` - check them against `examples/reference.png` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`.
- Sound: use the `sound-effects` skill for a bed plus SFX matched to the action.

## Rules
- Every story gets its own original cast and scenery in this look (no copies of existing characters or franchises).
- Keep the density of small details (pieces, lines, patterns, texture) as high as the reference; plain flat areas break the style.
- Every shot moves: subject motion plus slow camera push or drift, small ambient motion (light, clouds, particles).

## Story scene (`engine/scene-story.html`)
A 5 s "little story" built on `scene.html` (same landscape, `scene.html` untouched): a fisherman rows out of morning mist toward the waterfall (oar strokes, ripples, wake), a red-crowned crane lifts off a pine and glides past him, he stops rowing and turns to look up as the red sun breaks through the mist, then the crane crosses the sun. Camera pushes in and drifts. Beats are timed in `window.frame(t)`: rowing model `oarTip/boatX`, crane path `CP` keypoints, sun `rise`. Reuse by swapping the cast and editing those timings. Figures are scaled large (boat 3.4x, crane 1.9x) so they read at 1080x1920. Render takes ~4 min for 150 frames.
