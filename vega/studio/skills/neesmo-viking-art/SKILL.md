---
name: neesmo-viking-art
description: "Viking art style: a Norse folk-art mural panel with flat side-on figures of riveted pewter metal on a grungy rust, ochre and indigo painted surface, silver and red interlaced knot borders, rune rows, flat gold mountains, scattered stars, tiny marching stick-figure warriors, and spiral-jointed wolves chasing the sun and moon. Drawn fully in code (Canvas2D in headless Chromium), no AI images. Use for Norse myths and sagas, smiths, warriors, wolves, runes, old-world and fantasy tales."
---

# Viking art

Vertical 1080x1920 reel at 30 fps, drawn fully in code. `examples/reference.jpg` is a 5-frame sheet of the working demo (a smith hammers a glowing sword, raises it, the sun rises while a wolf chases it round the sky and tiny warriors march below).

## Look (match this level of detail)
- Two clearly separate layers: a flat PAINTED background (brushy grungy paint, bristle streaks, worn chips, scratches, vignette; indigo sky turning rust/ochre/red at dawn) and raised cut-metal pieces HAMMERED on top. The grunge is applied to the paint layer only; metal gets just a light patina.
- Every metal piece (`pew`, `seg`, `shoe`, `spike`, `hinge`): sharp polygon, gradient pewter fill, hammered dent texture, bevel (light top-left, dark bottom-right), dark outline, and a drop shadow onto the painted surface. Large domed rivets (highlight, shadow) at joints, corners and hems (`rivet`, `rivets`).
- Angular folk-art figures, like the references: pointed cap/hood, beak nose, long pointed beard, spiky hair, triangular tunic with zigzag hem, tapered kite-shaped limbs with sharp elbow/knee spikes, pointy shoes with upturned toes, pointed mitten hands. No rounded tube limbs.
- Wolves: polygon body with sawtooth fur, pointed ears, long snout, bushy pointed tail, tapered legs with pointed paws, spirals on shoulder, hip, tail and ear. Tiny warriors: pointed helmets, triangular tunics, leaf-tip spears, pointy shoes, small shadow.
- Knotwork: the red interlaced frame is washed down: muted brick/rust (#7b3a30), 82% opacity, grey-brown wash, paint-wear streaks and blotches, so it sits back behind the metal story. Silver braid at the bottom has hinge end plates, hex plates with rivets and a strap; the sky medallion braid has riveted plates at 8 points. All braids use over/under crossings.
- Rune rows engraved in ochre on the ground, in blocks in the sky corners, big single runes on the mountains.
- Flat ochre/gold mountain range with a crown-like spire, dark pines, a muted green hill, a dusky back range.
- Four-point silver stars that twinkle (fade at dawn); sun and moon discs with a three-spiral symbol; iron corner clasps with rivets and spirals.

## Engine (`engine/`)
- `scene.html` is the working demo. Copy it per video, keep the helpers (`pew`, `seg`, `shoe`, `spike`, `ik`, `braid`, `rune`/`runeRow`, `wolf`, `tinyMan`/`marchRow`, `star`, `spiral`, `rivet`), swap the subject and rewrite the timeline in `window.frame(t)` (deterministic: seeded random only, no real clock).
- Stills: `PW_DIR=/usr/local/lib NODE_PATH=/usr/local/lib/node_modules node engine/render.js <scene.html> <outdir> 30 <seconds> 0.5,2.5,4.5`. The frame draws in two passes (paint, then metal via `cam(...)`); keep that order. Check them against `examples/reference.jpg` before the full render.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 <seconds>` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`. Delete the frames afterwards. Rendering takes about 1.4 s per frame.
- Sound: use the `sound-effects` skill (anvil ring on each hammer hit, low drone and drum bed).

## Rules
- Every story gets its own original cast and scenery in this look. Norse motifs (runes, knotwork, Skoll and Hati, smiths) are free; do not copy any game's or film's panels or characters.
- Every shot moves: limbs swing (IK arms, galloping legs), sparks and embers, marching rows, scrolling braids, turning sun and moon, slow camera push, hit shake.
- Give each story a beginning, middle and end (work, reveal, payoff); sky and mountain colour shifts with the story.
