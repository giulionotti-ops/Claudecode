---
name: neesmo-off-trend
description: "Off-Trend motion-graphics style: fast-cut 5 s vertical shorts that mix glowing orange/crimson gradient stages with halftone dot grids, a crisp pixel-art character (nearest-neighbour, dark outline) that assembles from and breaks into pixel particles, and a lit voxel 3D room, with simple Inter text (flat white, left-aligned, fade and slide-up lines, one red accent word). Drawn fully in code (canvas 2D + three.js in headless Chromium) plus two free CC0 photos. Use for creator and self-improvement stories, motivation, tech and internet culture, punchy opinion hooks."
---

# Off-Trend

Vertical 1080x1920, 30 fps, 5 s, drawn in code. Worked example: `examples/dont-chase-the-trend/` ("Everyone's chasing the same trend. WRONG move. So she stopped. And she built her own STYLE."): `scene.html`, `free_photos/` + `CREDITS.md`, `preview.mp4`, `contact.jpg`. `engine/template.html` is the same scene with a header comment listing what to keep and what to swap.

## Look
- Three worlds, cut fast: (1) flat glowing gradient stages (hot orange #FF5A1A centre to #3A0A05 edges; or crimson #D8263A to #5A0712) with amber halftone dot grids whose squares shrink away from one edge; (2) a pixel-art character, about 48x64 sprite scaled x12, dark outline, hard pixels, idle bob + blink, a 2-frame shocked pose, typing pose; (3) a lit voxel 3D room: warm desk, monitor with typing text, lamp, plant, mug, character from behind, bokeh lights, slow push-in with depth of field.
- The character assembles from hundreds of its own pixel squares and later blows apart into them, with orange embers. Make a NEW original character per story.
- Camera: constant slight push and drift, snap zoom + short shake on the hit word, whip-pan between stages, 2-frame white flash on the hard cut.

## Type rules (strict)
- One font: Inter 700/800 (bundled in `engine/fonts/`, OFL). Flat white, left-aligned at x about 90, no outlines, no gradients, no per-letter pops, no script or impact faces.
- Each line fades in and slides up about 20 px in 0.25 s; lines leave with a quick fade. Sizes: small line 64 px / 700, big word 190 px / 800.
- ONE accent word per video in red (#FF3B30), usually the payoff ("STYLE.").
- Max 3 text lines on screen. Hook line at the top third, away from the character.

## Timeline grammar (5 s)
1. Hook, 0 to 1.7 s: orange stage with halftone grid; character assembles from pixels (0 to 0.5 s); hook text in 3 lines (small, small, big); snap zoom + shake on the big word.
2. Twist, 1.7 to 3.1 s: whip-pan to the crimson stage; the twist word big ("WRONG") with a small line under it; character shocked, then bursts into pixels at about 2.4 s; the words fall away. Dark beat (2.8 to 3.1 s): near black, red glow, one white line ("So she stopped.").
3. Payoff, 3.1 to 5.0 s: flash cut to the voxel room; screen lines type in (the new approach, 2 or 3 short steps); payoff lines "and she built / her own / **STYLE.**"; push into the monitor and flash out at the loop point.
Swap the story but keep the three beats and the stage colours.

## Sound
Use the `sound-effects` skill (`../sound-effects/SKILL.md`): whoosh build and pixel-snap on the assemble, pop per line, deep boom + short riser on the big word, glass crash and bass drop on the twist, granular crumble on the burst, near silence on the dark beat, keyboard clicks and warm room tone in the room, final ding + sub on the accent word. Master to -16 LUFS, peak at or under -1 dBTP. All sounds synthesised, no samples from other people's videos.

## Engine (`engine/`)
- `template.html` / `scene.html`: deterministic (seeded `mb()`, no real clock). `window.frame(t)` draws time t; `window.ready` loads fonts and photos. Copy per video to `engine/<name>.html` or `examples/<name>/scene.html`.
- `node_modules` links to `../../neesmo-3d/engine/node_modules` (run the neesmo-3d install once). `render.js` serves the skill folder over http, with `/node_modules`, `/fonts` and `/snoise.glsl` falling back to `engine/`.
- Stills first: `node engine/render.js examples/<name>/scene.html /tmp/o 30 5 0.8,1.4,2.2,4.3` and compare with `examples/dont-chase-the-trend/contact.jpg`.
- Full: `node engine/render.js examples/<name>/scene.html /tmp/o/frames 30 5`, then `engine/encode.sh /tmp/o/frames out.mp4 [audio.wav]` (libx264 crf 18). WebGL runs on SwiftShader; run from the skill folder.
- Photos: use only free/CC0 images or your own; record author, licence and source in a `CREDITS.md` next to them (see the example; `tools/make_free_photos.py` shows how the two photos were graded and composited).

## Rules
- Every topic gets its own story, character, room props and copy; no copies of existing brands, characters or franchises.
- Keep it dense: gradients with glow and grain, particles, motion blur, a real lit 3D room. Keep the text simple.
