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

## Characters: always the jointed rig (owner's rule)
Never a box-and-ball person. `Rig r = rig(g, {x,0,z}, Look{...})` builds a 1.78 m mannequin with real joints
(neck, shoulders, elbows, wrists, hips, knees, ankles), a nose and jaw so the facing reads, and joint balls so the
AI video model sees the pose. `Look`: top/legs/skin colours, `h` height, `ry` facing, `coat`, `pack`, `hood`, `cap`.
Keep it in `g->rigs["name"]` and pose it every frame in the anim: `pose(r)` first, then any mix of
`walk(r, t, pace, amt, run)`, `shamble(r, t)` (infected/turned), `cough(r, k)`, `crouch(r, k)`, `reach(r, side, k, up)`,
`lookTo(r, yaw, pitch)`, `idle(r, t)`, or set any joint by hand (`r.elR->rot.x = -1.2f`; rot.x < 0 swings forward).
Move the root (`r.root->pos`) at the same speed the legs walk (about 1.3 m/s at pace 1.8) so feet do not slide.

## Every shot must read on its own (owner's rule)
A blockout shot that "almost means nothing" is a failed shot. Someone who only sees the still and the script line
must say "yes, that is it".
- Build the subject the line names from several parts, at true size: a house has walls, a pitched roof, a door,
  windows; a knife has a blade, guard and handle; a bottle has body, neck and cap; shelves hold rows of tins.
- Close-ups show the whole thing in frame with some context (a face = head with nose/jaw + shoulders, not a sphere
  filling the frame; a hand = the rig's hand holding the prop).
- Never an empty or near-black frame. "Something moves inside" = a window, the dark room behind it and a rig shape
  passing it, lit enough to see.
- Use the rig's pose to tell the beat (cough, crouch, reach, look back), and the camera from the shot list.
- Check: render `--stills` at each shot's middle, look at them as one contact sheet, fix every shot that does not
  read before you send the blockout.

## Making a good blockout (owner's rules)
- **Frame = the video's format.** Shorts are 9:16 (1080x1920, test at 720x1280); compose every shot for the vertical
  frame (subject centred, headroom, no key action cut off at the sides). Only long-form is 16:9.
- **Good models, real motion.** Stylized CC0 models and mocap-driven characters beat primitives. It renders on the
  CPU, no GPU needed.
- **No crooked poses.** Limbs bend the right way, joints stay natural, feet stay planted (no skating).
- **No clipping.** Bodies, hands, props, walls and the camera never pass through each other. Check the first, middle
  and last frame of each shot.
- **Actions read the real way.** Do each action the way a person really does it, with the right body parts in
  contact (a hand at the mouth, an object held in the fist, not floating beside it).
- **True size and scale.** Props, characters and places keep their real size, and a place looks like what the script
  says it is (a city is not a village, a fortress is not a garden fence).
- **Transitions take their time and vary.** Cuts and wipes are calm, not rushed. Don't reuse the same trick or the
  same object every time; motivate it with something that belongs in the scene, and keep it from overpowering
  the frame.
- **Never repeat yourself.** No location or shot idea twice in a row, and one action belongs in one shot.
- **Movement is alive, never a loop.** Repeated actions vary in timing and strength, and still characters breathe
  and shift a little. Interactions between characters are a real back-and-forth (action, reaction).
- **No stuck-on details.** Small details (eyes, wounds, marks) sit flat on the surface or are left out; nothing that
  looks glued on.
- **Show only what the script shows.** When something is hinted, heard or half-seen, keep it a hint and show the
  reaction instead.
- **Check before sending:** contact sheet of every shot plus close checks of hands, props and contact points.

## What each input means to the AI video model (owner's rule)
Say this with every job, so the model uses each input for its job only:
- **Blockout = the skeleton.** Follow its camera angles and moves, story beats, timing, lighting and character
  blocking and animation as a guide, but make the movement realistic. Do NOT copy the clay/grey look.
- **Script = the story** (what happens and why).
- **Character and scene sheets = consistency:** every character and place looks the same in every shot.
- **Style prompt = the look:** design everything else (materials, light, colour, detail) in this style.
