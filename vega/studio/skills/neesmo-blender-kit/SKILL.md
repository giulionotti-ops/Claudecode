---
name: neesmo-blender-kit
description: Golden Blender style - story clips built in Blender (bpy) in the approved old-gold look (RECIPE.md), with Sculta props, Poly Haven and library assets, Hunyuan3D creatures, a critic step and stills approval before the full render. Use when neesmo/style.json engine is neesmo-blender-kit.
---

# Golden Blender (neesmo-blender-kit)

A rendering style only. neesmo's marketer and director still write the story, script, captions and title.
This skill turns the decided story (`script.json` + `shotlist.json`) into the picture.

Read first, every time: `RECIPE.md` (every rule is a mistake the owner rejected: never relax one), then
`README.md` for the tools, `CRITIC.md` for the critic step. `reference/guardian.mp4` is what a finished clip
looks like; `reference/street.mp4` is the approved look and build method.

## Commands (run from the role folder; scripts do the work, you write the scene)
Everything goes through `python3 -m studio.blenderkit`, which calls the kit with neesmo's work folder
(`~/.config/neesmo/studio/blender`), the owner's Hugging Face login and model libraries:

| Step | Command |
|---|---|
| Check the tools | `python3 -m studio.blenderkit doctor` |
| Story -> scene arguments (length, fps, key frames, title) | `python3 -m studio.blenderkit args videos/NNN` |
| Hard-surface prop (Sculta) | write `~/.config/neesmo/studio/blender/props/<name>.sculta`, then `python3 -m studio.blenderkit kit prop <name>` (`kit prop --spec` = language) |
| Plants, rocks, trees: every library + Poly Haven | `python3 -m studio.blenderkit kit asset find <word>`, `... kit asset get <id> --dir videos/NNN/blender/assets` |
| Creature from a character sheet | `python3 -m studio.blenderkit kit model <name> --sheet <png> --box front=... --box left=... --box back=...` |
| Rig a creature (Blender's Rigify, auto weights) | `python3 -m studio.blenderkit kit rig <name>` (the scene script can also rig inline: guardian.py `--rig rigify`, the default; `--rig hand` = old rig) |
| Texture a creature (ComfyUI img2img on the sheet views, then projection) | `python3 -m studio.blenderkit kit texture <name> --sheet <png> --box front=... --box left=... --box back=...` (needs ComfyUI on :8188, else it prints how to start it and falls back to plain projection) |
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
- Creatures: rig in the scene through Rigify (guardian.py does: `tools/rigify_rig.py`, animate the controls `neck`, `head`,
  `jaw`, `chest`, `tail.001..004`; a landmarks JSON fits it to the mesh), hand rig as fallback; animate blocking first (`--blocking`), then spline.
  Without a Hugging Face login keep the face within ~30 degrees of a side view.
- Blender subagents: `.claude/agents/blender-video.md` (reads `.claude/blender-skills/`) and
  `.claude/agents/blender-critic.md` (cheap, read only) are in the role folder.

## Two phases (the pipeline tells you which)
1. **STILLS PHASE**: props, assets, creature, scene.py, critic step if `inspiration/` has a target image for
   this video, then `stills`. Look at `videos/NNN/blender/stills_sheet.jpg` yourself before stopping. Do NOT
   render the full video: the owner approves the stills first.
2. **RENDER PHASE** (after the owner said yes, or with their notes): `render`, look at
   `videos/NNN/blender/sheet.jpg`, then finish `videos/NNN/video.mp4` the channel's usual way: the picture
   from `blender/picture.mp4` plus the voice, captions, music and SFX the channel always uses, and `poster.jpg`.

GPU: Rigify and the projection need none; ComfyUI runs on the CPU on the server (slow) and fast on a user's GPU; UniRig stays optional (CUDA).

No subscriptions and nothing paid: Hunyuan3D runs on the free Hugging Face Space, Poly Haven is CC0.
Never print or write the Hugging Face token anywhere.
