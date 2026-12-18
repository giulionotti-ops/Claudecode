# Neesmo C++ blockout engine

`blk.h` is one header: a software rasterizer for grey-box blockouts (the control video the AI video model follows).
No GPU, no browser, no libraries: g++ and ffmpeg only.

- The only blockout engine (owner's rule: no three.js blockouts). Look: hemisphere + key light, linear fog, flat grey shapes, alpha haze, billboards,
  2x2 supersampling, split-screen viewports. Captions/subtitles are burned from `timeline.json` by ffmpeg (libass).
- Same helpers, so a scene ports line by line: `B` box, `S` sphere, `C` cylinder, `P` plane, `I` icosahedron,
  `T` torus, `Group`, `CAM(p0,p1,l0,l1,fov,up)`, `mossOn`/`grow`, `rng()` (seeded 7 + id*31 per shot, like the JS).
- Shots: `def(id, build, CAM(...), anim)`; split screens: `defSplit(id, build, camA, camB, draw)` with `blk::view`.
- Speed: frames are split across all cores (one ffmpeg per chunk, joined without re-encoding).

Render a video: `python3 -m studio.cppblockout videos/NNN [--frame 9:16|16:9] [--fps 16] [--stills 1.2,4.5]`
(compiles `videos/NNN/blockout/scene.cpp` with `-O3 -march=native`, writes `draft/blockout.mp4`).
Direct: `./scene --w 540 --h 960 --fps 16 --timeline timeline.json --out blockout.mp4 [--no-captions] [--stills ...]`.
