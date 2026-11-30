---
name: neesmo-cel-cartoon
description: "Cartoon style (old hand-inked cartoon cel, drawn fully in code). The PREFERRED style for stories about characters: fables, legends, folk tales, funny or dark stories with a cast. Python SVG -> librsvg -> Pillow/numpy finish -> ffmpeg, plus designed SFX from the sound-effects skill. No AI images, no stock, no photos. Use when a video tells a story through characters, or the user asks for 'cartoon', 'cel', 'old cartoon', 'hand-inked'."
---

# Cartoon style (cel cartoon)

Slug `cel-cartoon`. Old hand-inked cartoon cel: thick wobbly ink, 4-5 locked colours,
night light split salmon / cobalt, chunky yellow captions, whip pans between shots.
Every pixel is drawn by code. A full worked example ("The Mouse Tower", 10.5 s, 1080x1920)
is in `demo/` and `examples/`.

**Preferred for stories about characters.** When a video idea is a story with a cast
(fable, legend, folk tale, history told through people, a funny or dark tale), offer this
style first among the style picks. For explainers with no cast, data, or real footage, use
another style.

## Files

| Path | What |
|---|---|
| `STYLE.md` | the style's invariants (Lemo-Opuscar shape, 11 sections). Read it in full first |
| `style.json` | style card (slug, names, uses, size) |
| `demo/kit.py` | the drawing kit: ink polygons, outlines, shapes with flat diagonal shading, ticks, fur, masonry, eyes, teeth, fingers, hands, librsvg rasterizer |
| `demo/cast.py` | how to build a cast: heads with expression tables, bodies, arms as tubes, props (lantern), mice with run cycle and swim |
| `demo/sets.py` | parallax sets: night sky, hills, flames, embers, smoke, river, tower, stair |
| `demo/finish.py` | the old-cartoon finish pass and the captions (Fredoka Bold) |
| `demo/render.py` | shots, rigs, camera, springs, whips, captions, multiprocess render, concat |
| `demo/sheet.py` | design sheet (cast, expressions, hands, sets, palette) |
| `demo/mix.py` | places each SFX so its peak lands on its impact frame |
| `demo/sfx/project.json` | the sound-effects project for the demo |
| `demo/build.sh` | one command rebuilds the demo |
| `examples/` | design sheet, contact sheet, style frame, poster, test film |

## Workflow (wait for the user's yes at each step unless told to auto-approve)

1. **Script.** Short lines, one caption chunk per beat (~1.1 s each).
2. **Design sheet.** New original cast for every story: never reuse the demo cast, never
   copy existing characters, never draw a real person. Copy `demo/` into the project
   folder, rewrite `cast.py` and `sets.py`, run `python3 sheet.py`. Show the sheet.
3. **Shot list + contact sheet.** Rewrite SHOTS / CHUNKS / shotN in `render.py`,
   run `python3 render.py contact`. Show it.
4. **Render.** `python3 render.py all` (Pool(6), ~8 s per frame per process at 1080x1920).
5. **Sound.** Design SFX with the `sound-effects` skill (`sfx/project.json`,
   `sfx.py render sfx/project.json --output sfx/render`), set EVENTS in `mix.py`, mux.
6. **Deliver** a web copy (CRF 24) besides the CRF 17 master.

## Lessons from the demo (gotchas)

- Characters standing on stairs: place each foot on the tread, check with a single frame.
- Anything in water: clip it at the waterline with a clipPath, never cover it with a rectangle.
- Moving extras that use global time vanish in later shots: use shot-local time.
- Draw crowds after the hero only if they never cover the hero's face; check the arch/frame edges.
- Keep characters to scale with their props (a huge figure in a small boat reads wrong).
- Blur whips made of 7 rolled copies show stepped ghosts: use more copies or a zoom whip.
- Give every swarm a beat aimed at the goal so the action reads.
- The model cannot hear: report SFX by measurement, let the user judge.
