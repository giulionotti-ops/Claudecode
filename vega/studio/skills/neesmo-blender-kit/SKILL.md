---
name: neesmo-blender-kit
description: Golden Blender style - story clips built in Blender (bpy) in the approved old-gold look (RECIPE.md), with Sculta props, Poly Haven and library assets, library or owner-supplied creatures rigged with Rigify, a critic step and stills approval before the full render. Use when neesmo/style.json engine is neesmo-blender-kit.
---

# Golden Blender (neesmo-blender-kit)

A rendering style only. neesmo's marketer and director still write the story, script, captions and title.
This skill turns the decided story (`script.json` + `shotlist.json`) into the picture.

Read first, every time: `RECIPE.md` (every rule is a mistake the owner rejected: never relax one), then
`README.md` for the tools, `CRITIC.md` for the critic step. `reference/guardian.mp4` is what a finished clip
looks like; `reference/street.mp4` is the approved look and build method.

## Commands (run from the role folder; scripts do the work, you write the scene)
Everything goes through `python3 -m studio.blenderkit`, which calls the kit with neesmo's work folder
(`~/.config/neesmo/studio/blender`), and model libraries:

| Step | Command |
|---|---|
| Check the tools | `python3 -m studio.blenderkit doctor` |
| Story -> scene arguments (length, fps, key frames, title) | `python3 -m studio.blenderkit args videos/NNN` |
| Hard-surface prop (Sculta) | write `~/.config/neesmo/studio/blender/props/<name>.sculta`, then `python3 -m studio.blenderkit kit prop <name>` (`kit prop --spec` = language) |
| Plants, rocks, trees: every library + Poly Haven | `python3 -m studio.blenderkit kit asset find <word>`, `... kit asset get <id> --dir videos/NNN/blender/assets` |
| Rig a creature (Blender's Rigify, auto weights) | `python3 -m studio.blenderkit kit rig <name>` (the scene script can also rig inline: guardian.py `--rig rigify`, the default; `--rig hand` = old rig) |
| Move a person (run, jump, own poses) on the Rigify rig | `tools/biped.py`: in the scene script `b = biped.Biped(rig, mesh)`, `b.run(f0, f1, ...)`, `b.jump(f0, ...)`, `b.pose(...); b.key(f)` |
| Critic step (only with an owner target image) | `python3 -m studio.blenderkit kit critic <still> --target <image> --round N`, then the `blender-critic` subagent; max 3 rounds |
| Draft stills of the key moments + sheet | `python3 -m studio.blenderkit stills videos/NNN` |
| Full picture in the channel size + contact sheet | `python3 -m studio.blenderkit render videos/NNN` |

## The scene
- Write `videos/NNN/blender/scene.py`, starting from the kit's `scenes/guardian.py` (story clip) and the
  street's look. Keep its argument list (`--out --preset --seconds --fps --frames --keep-frames --blocking
  --no-overlay --title`), read `videos/NNN/blender/scene_args.json` for length, title and shots, and write the
  video as `<out>/scene.mp4` and stills as `<out>/still_NNNN.png`.
- Vertical 9:16. Old gold sun (energy 9, colour 1.0/0.66/0.36), CONSTANT colour ramps, matte surfaces, a sky
  that lights nothing, light ground haze. Use `--no-overlay` for channel videos (neesmo adds its own captions).
- Assets as collection instances. Check the licence of anything that is not Poly Haven or the owner's own,
  and note it in `SOURCES.md`.
- **Models (owner rule):** use the models the owner gives you; otherwise pick from free libraries (Poly Haven,
  Quaternius, Poly Pizza, Kenney: CC0; Sketchfab only with a checked licence, noted in `SOURCES.md`). Do not
  generate models with AI (Hunyuan3D, Meshy, etc.): the owner found them messy.
- Creatures: **rigging is Rigify (owner rule, do not swap it)**. Rig in the scene through Rigify (guardian.py does: `tools/rigify_rig.py`, animate the controls `neck`, `head`,
  `jaw`, `chest`, `tail.001..004`; a landmarks JSON fits it to the mesh), hand rig as fallback; animate blocking first (`--blocking`), then spline.
- **Movement: read `neesmo-director/references/character-animation.md` before any shot where someone moves.** People run and jump with
  `tools/biped.py` (Rigify controls): leg nearly straight just before landing and at push-off, body bounce, planted feet, wind-up, true jump arc.
  Move him at `b.speed`. Dust, sound and shake go on the `land` frame that `b.jump` returns. Look at the hands close up. Rig people with `--kind human`
  and exact joints: `biped.py --prepare` makes the landmarks from a Quaternius-style skeleton.
- Blender subagents: `.claude/agents/blender-video.md` (reads `.claude/blender-skills/`) and
  `.claude/agents/blender-critic.md` (cheap, read only) are in the role folder.

## Blockout step (owner's rules)
After the owner approves the script, the pipeline asks for a storytelling blockout before any stills or render.
Build it with the neesmo-3d C++ blockout engine (`vega/studio/skills/neesmo-3d/cpp/README.md`), never three.js,
and keep to every rule below. The owner approves the blockout before you move on.
- **Every shot reads on its own.** Someone who sees only the still and the script line says "yes, that is it".
  Build the subject the line names from several parts at true size; close-ups keep the whole thing in frame with
  some context; never an empty or near-black frame. Characters are the jointed `rig()`, posed every frame.
- **Frame = the video's format.** Shorts are 9:16 (test at 720x1280): subject centred, headroom, no key action cut
  off at the sides. Only long-form is 16:9.
- **Good models, real motion.** Stylized CC0 models and mocap-driven characters beat primitives.
- **No crooked poses.** Limbs bend the right way, joints stay natural, feet stay planted (no skating).
- **No clipping.** Bodies, hands, props, walls and the camera never pass through each other. Check the first,
  middle and last frame of each shot.
- **Actions read the real way.** The right body parts touch (a hand at the mouth, an object held in the fist, not
  floating beside it).
- **True size and scale.** Props, characters and places keep their real size, and a place looks like what the
  script says it is (a city is not a village, a fortress is not a garden fence).
- **Transitions take their time and vary.** Calm cuts and wipes, never the same trick or object twice; motivate them
  with something in the scene, and keep them from overpowering the frame.
- **Never repeat yourself.** No location or shot idea twice in a row; one action belongs in one shot.
- **Movement is alive, never a loop.** Repeated actions vary in timing and strength, still characters breathe and
  shift a little, and characters really react to each other.
- **No stuck-on details.** Eyes, wounds and marks sit flat on the surface or are left out.
- **Show only what the script shows.** A hint stays a hint: show the reaction instead.
- **Check before sending:** a contact sheet of every shot's middle frame plus close checks of hands, props and
  contact points. Fix every shot that fails, then send `videos/NNN/draft/blockout.mp4`.
The approved blockout is the skeleton for the Blender scene: keep its shots, camera, timing and staging.

## Two phases (the pipeline tells you which)
1. **STILLS PHASE**: props, assets, creature, scene.py, critic step if `inspiration/` has a target image for
   this video, then `stills`. Look at `videos/NNN/blender/stills_sheet.jpg` yourself before stopping. Do NOT
   render the full video: the owner approves the stills first.
2. **RENDER PHASE** (after the owner said yes, or with their notes): `render`, look at
   `videos/NNN/blender/sheet.jpg`, then finish `videos/NNN/video.mp4` the channel's usual way: the picture
   from `blender/picture.mp4` plus the voice, captions, music and SFX the channel always uses, and `poster.jpg`.

No GPU needed: Rigify runs on the CPU. Cheap rig/walk test: `tools/walk_test.py`. Renders of a creature show ONLY the creature on a plain neutral background (owner rule).

No subscriptions and nothing paid: library models, Poly Haven is CC0.
