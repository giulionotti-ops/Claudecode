---
name: neesmo-tarot-card
description: "Tarot card style (v2): classic vintage Rider-Waite style tarot cards in woodcut/engraving print. Aged cream card stock, black keyline, Roman numeral top, serif title bottom, ONE frontal symbolic figure with props, dense hatching, flat muted print colours. Drawn fully in code (Canvas2D in headless Chromium), no AI images. The video is a sequence of cards, one on screen at a time. Use for fortune, fate, myth, mystic and symbolic stories."
---

# Tarot card

Vertical 1080x1920, 30 fps, drawn in code. `examples/reference.png` is the look to match; `examples/f1..f4.jpg` are frames of the working demo (Death, Justice, The Emperor, The Tower). Never draw real people, franchise characters, logos or costumes.

## Look
- Card: aged cream stock with stains + speckle grain, rounded corners, thick black outer keyline, thin inner line, framed picture window. Top band: Roman numeral (bold serif, centred, optional tiny symbols in corners: sun, crown, flames). Bottom band: title in big serif caps.
- Picture: ONE near-frontal symmetric figure filling most of the window, with symbolic props (sword, scales, scythe, sceptre, orb, hourglass). Setting: pillars, curtain, sun with thin straight rays, mountains, castle towers, winding path, lilies, roses, laurel, stars, crescent moon.
- Drawing: heavy black outlines, engraved hatching and cross-hatching for all shading (hatch density follows the shadow side), stipple, flowing fold strokes on robes (light strokes on black robes). Flat muted colours only: brick red, mustard, sage/olive, dusty blue-grey, warm grey, black, cream. Fills are offset 1-2 px from the ink (colour misregistration), grain overlay on top. No gradients on art, no glossy shading.
- Natural proportions: head ~1/7 of standing/robed height, shoulders ~2.5 heads, upper arm ~1.4 head, forearm ~1.1 head, fist ~half head width. Check on stills.
- Each card has its own palette and an original cast (Death: black/cream/sage/mustard; Justice: red/grey/blue-grey/mustard; Emperor: mustard/red/grey; Tower: slate/red/mustard).

## Video format
5 s = 3-4 cards, ONE card on screen at a time (about 1.2-1.5 s each), filling ~93% of frame width. Transitions: deal-in from below with back-face then flip; slide-out left / slide-in right with rotation; Y-axis flip; drop-out down / drop-in from above. Every card animates while visible: robe/hem sway, scythe sway, falling rose petals, hourglass sand, tipping scales, raised sceptre, rotating sun rays, drifting clouds, twinkling stars, flickering flames, lightning flashes, falling figures, sparks. Slow push + drift on the camera; last card's title glows.

## Engine (`engine/`)
- lib.js: helpers (shape with misregistered fill, hatchP, stip, drape fold strokes, limb, face, fist, flame, pillar, mountain, cloud, chrome = card frame). Card drawn in logical 400x628 coords at SC=2.5.
- death.js, justice.js, emperor.js, tower.js: one `drawX(c,t)` per card (deterministic in t). New cards: copy one, keep chrome(), swap picture.
- scene.html: back face, grain, dark linen background, per-card `pose()` timeline, `window.frame(t)`.
- Copy `engine/` per video. Render: `node engine/render.js <scene.html> <outdir>/frames 30 5` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`. Stills: pass a comma list of times as 5th arg. Software canvas is slow: ~150 frames take 10-40 min on CPU.
- Sound: soft drone + wind bed and a paper-swish/thwack per card flip (see audio generation snippet: numpy noise bursts).
