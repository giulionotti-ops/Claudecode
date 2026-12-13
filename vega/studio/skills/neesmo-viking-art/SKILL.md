---
name: neesmo-viking-art
description: "Viking art style: a Norse folk-art mural panel with flat side-on figures of riveted pewter metal on a grungy rust, ochre and indigo painted surface, silver and red interlaced knot borders, rune rows, flat gold mountains, scattered stars, tiny marching stick-figure warriors, and spiral-jointed wolves chasing the sun and moon. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for Norse myths and sagas, smiths, warriors, wolves, runes, old-world and fantasy tales."
---

# Viking art

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.jpg` is a 5-frame sheet of the working demo (a smith hammers a glowing sword, raises it, the sun rises while a wolf chases it round the sky and tiny warriors march below).

## Look (match this level of detail)
- Painted, grungy panel: deep indigo sky turning rust, ochre and red at dawn; overlay of stains, scratches, fine speckle and a dark vignette. Plain flat areas break the style.
- Figures are flat, side-on folk-art shapes cut from pewter metal: grey-silver gradient, dark outline, light top-left bevel, dark bottom-right bevel, rivets at joints and hems, simple line details (belt, hem zigzag, chest spirals, braided hair).
- Knotwork: thick red two-strand braids as the left, right and top frame; thin silver braid along the bottom and around the sky medallion; braids tether wolves to the sun and moon. All use over/under crossings with outline and highlight.
- Rune rows: elder-futhark glyphs between two rules, engraved in ochre on the ground, in blocks in the sky corners, big single runes carved on the mountains.
- Flat ochre/gold mountain range with a crown-like spire, dark pines, a muted green hill, a dusky back range.
- Scattered four-point silver stars that twinkle (fade at dawn).
- Spiral-jointed beasts: wolves in pewter or gold with spirals on shoulder, hip, tail and ear, galloping legs by two-bone IK; sun and moon discs carry a three-spiral symbol.
- Tiny stick-figure warriors in rows of five, marching with spears (spears go up when they cheer).
- Iron corner clasps with rivets and spiral ends.

## Engine (`engine/`)
- `scene.html` is the working demo. Copy it per video, keep the helpers (`pew`, `limb`, `ik`, `braid`, `rune`/`runeRow`, `wolf`, `tinyMan`/`marchRow`, `star`, `spiral`, `rivet`), swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock).
- Stills: `PW_DIR=/usr/local/lib NODE_PATH=/usr/local/lib/node_modules node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5`. Check them against `examples/reference.jpg` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`. Delete the frames afterwards. Rendering takes about 1.4 s per frame.
- Sound: use the `sound-effects` skill (anvil ring on each hammer hit, low drone and drum bed).

## Rules
- Every story gets its own original cast and scenery in this look. Norse motifs (runes, knotwork, Skoll and Hati, smiths) are free; do not copy any game's or film's panels or characters.
- Every shot moves: limbs swing (IK arms, galloping legs), sparks and embers, marching rows, scrolling braids, turning sun and moon, slow camera push, hit shake.
- Give each story a beginning, middle and end (work, reveal, payoff); sky and mountain colour shifts with the story.
