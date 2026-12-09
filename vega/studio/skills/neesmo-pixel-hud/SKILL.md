---
name: neesmo-pixel-hud
description: "Pixel HUD explainer style: a real lit three.js 3D mechanism rendered tiny (270x480) and upscaled with nearest-neighbour, Bayer-dithered to a limited palette (violet hatched girders, chrome, teal, amber), with a bitmap HUD on black bars: all-caps headline, speed tag, big counter with segmented meter, step chips, callout chips and pixel comic words (BANG!, WHOOSH!). Real-speed vs slow-mo is the story. Drawn fully in code (three.js in headless Chromium), no AI images. Use for how-does-X-work explainers, machines, mechanisms, science and tech, gadgets and gaming topics."
---

# Pixel HUD

Vertical 1080x1920 explainer, 30 fps, drawn fully in code. Worked example: `examples/jet-engine/` (`scene.html`, `audio.py`, `preview.mp4`, `contact.jpg`) is "How does a jet engine work?", 5 s, loopable. `engine/template.html` is the same scene with a header comment listing what to keep and what to swap.

## Look (match this level of detail)
- Real lit 3D scene (three.js) rendered at about 270x480, upscaled x4 with nearest-neighbour, then posterized to a limited palette with Bayer 4x4 ordered dithering. Hot white speculars.
- Palette: violet panels #5B2DB8 / #7A45E0 with 1 px dark hatch lines every 3 px, navy shadows #141A3A, chrome #9FB4D8 to white, teal glow #3EE0C8 / #5FF5D8, amber #FF9A2E / #FFC24A, red-brown #8A3A2A girders.
- Set: camera very close, dutch angle ~12 deg, slow orbit, inside a giant machine: chunky out-of-focus violet panels and girders, a few teal light strips.
- Hero object: a cutaway of the mechanism, chrome-blue with teal rim light, orange casing edges, glowing amber where energy is released. Particles are small pixel squares (white/teal for the thing flowing, orange when it heats, a fiery plume out).
- Everything dense at once: girders, hatching, particles, sparks, labels and HUD, like a retro game screen.

## Timeline grammar (5 s, 3 beats, loops into frame 0)
1. Hook at REAL speed (0 to ~1.4 s): subject at full speed, motion-blur smears, shake 3-4 px, pixel smoke. Headline asks the question ("HOW DOES A / **JET** ENGINE / WORK?") plus a big-number line ("10,000 RPM: 166 SPINS A SECOND"). Tag "REAL SPEED", counter full, meter red.
2. Slow-mo steps 1..4 (~1.4 to ~4.3 s): tag flips to "SLOWING..." then "SLOW-MO 1/64", counter rolls down fast, blur clears, camera glides closer. Headline swaps to the answer in 3-4 verbs ("SUCK, SQUEEZE, / **BANG, BLOW**"). Step chip bottom-left changes per step ("1 FAN", "2 COMPRESS", "3 FUEL + FIRE", "4 BLOW"). Each step gets a callout chip pinned to the part and a visible change in the particles. The key step gets a pixel comic word ("BANG!") with flash ring and sparks.
3. Payoff (~4.3 to 5 s): headline "...THEN IT DOES IT / **166 TIMES A SECOND**", tag back to "REAL SPEED", counter rockets back up, blur and shake return, so the last frame matches the first (loop).
Every cut: 3-frame scan-jitter. Every HUD change stamps in with a 2-frame flicker.

## HUD text rules
- Fonts: Press Start 2P (headline, counter, tags) and Silkscreen (small labels), both OFL, bundled in `engine/fonts/`. All caps, integer pixel scale only.
- Text always sits on solid black bars hugging each line. Headline top-left, 2-3 lines, white with the key word in amber (#FFB13B), teal (#4FF0C8) or orange-red (#FF6A3D).
- Bottom-left block: speed tag (teal on black), big counter box (huge white digits + small unit) with a 16-cell segmented meter going teal to amber to red with speed, then the step chip (amber number + label).
- Callout chips: small text on a black chip, 1 px teal outline, a thin leader line to the part. Max 2 words ("FAN", "SQUEEZED", "FUEL IN").
- Pick one hero number that really changes (RPM, pressure, voltage, temperature, speed) and make the counter and meter follow it. Use true facts only.
- Pixel comic words (BANG!, WHOOSH!, ZAP!, CLICK!) in amber with dark outline and dithered shadow, once or twice per video.

## Engine (`engine/`)
- `template.html` (or `examples/jet-engine/scene.html`): three.js scene + HUD. Copy it per video; swap the hero object, the timeline curves, camera keys and HUD copy as listed in its header. Deterministic only: seeded `mb()`, no real clock. `window.frame(t)` draws time t; `window.ready` loads the fonts.
- `node_modules` links to `../../neesmo-3d/engine/node_modules` (run the neesmo-3d install once); `render.js` serves the skill folder over http, with `/node_modules` and `/fonts` falling back to `engine/`. Put your scene anywhere under the skill folder or a copy of it (e.g. `engine/myvideo.html`).
- Stills first: `node engine/render.js <scene.html> <outdir> 30 5 0.5,2.0,3.4` and check them against `examples/jet-engine/contact.jpg`.
- Full: `node engine/render.js <scene.html> <outdir>/frames 30 5` then `engine/encode.sh <outdir>/frames <out.mp4> [mix.wav]`. WebGL runs on SwiftShader (about 1 s per frame); keep 2D canvases used as textures on the CPU (`willReadFrequently:true`).
- Sound: `examples/jet-engine/audio.py` (numpy + scipy) builds the roar whose pitch and filter follow the speed curve, chip blips on each HUD stamp, a pitch-down sweep at the slow-down and a bitcrushed boom on the bang; copy and retune the curve to your timeline, or use the `sound-effects` skill.

## Rules
- Every topic gets its own original hero object and copy in this look (no copies of existing products' branding or franchises).
- Speed change is the story: real speed = smear + noise + shake, slow-mo = crisp. Never skip the slow-down.
- Keep pixels hard and one consistent pixel size; no smooth scaling, no anti-aliased text.
- Every shot moves: camera drift, particles, flicker. Keep it loopable.
