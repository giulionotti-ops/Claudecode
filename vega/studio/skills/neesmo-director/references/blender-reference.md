# Blender as the reference for every shot (from Dan Kieft, "Claude + Blender Is The Best Way To Make AI Videos")

Source: https://youtu.be/OO6J2w_FBnE and its prompt page https://claude-and-blender.vercel.app/ (studied 2026-11-29).

## The idea
A prompt alone can't hold a camera path or keep a set the same from shot to shot. A rough 3D scene can. Build the
shot as a **low-poly blockout in Blender**, render it as a moving reference, then hand that reference plus still
"visual anchors" to the video model (or to our own `neesmo-3d` / `neesmo-blender` render). The model copies the
camera move, timing and blocking exactly and adds the detail on top.

Two wins: the same set and characters in every shot (built once in 3D), and the camera does exactly what the
film script says instead of what the model guesses. It also saves credits: fewer re-rolls.

## The workflow (adapted to Neesmo)
1. **Idea and storyboard first. You decide, not the AI.** Write the film script (`film_script.md`) before any
   3D. If a shot is hard to picture, sketch a storyboard frame (Claude Drawing is fine) and keep it with the refs.
2. **Location sheet.** One text-to-image prompt for a four-panel location sheet (one wide panel on top, three
   close-ups below). Try it on more than one image model and keep the best. Free route: draw it, or skip and
   describe the set in words.
3. **Blockout in Blender** with `studio/skills/neesmo-blender/nzb.py` (headless, `blender -b -P shot.py`):
   - Say **low poly**. Layout and scale only: walls, doors, big props, where people stand. No bushes or
     tiny props: the detail comes later. Too much detail just slows the render.
   - Make the set **big enough for the camera move** (the video's first terrarium was too small and too
     cluttered for a chase, and had to be rebuilt 4x larger and emptier).
   - Characters are simple stand-ins (blocks or a basic `nzb.human`) with the right height and position.
   - Key the camera exactly as the film script says (`nzb.camera`, `nzb.key`, `nzb.handheld`): heights in
     metres, lens in mm, timed moves. This is the part the model will copy.
   - Iterate in words: "remove the top, make it 4x bigger, 50% more detail on the waterfall".
4. **Render the reference**: MP4, H.264, medium quality, same length as the final shot (`nzb.render`).
   Glitchy is fine: it's a reference, not the film.
5. **Visual anchors.** Take a still of each key set from the blockout and turn it into a realistic frame
   (image-to-image: "change @image1, this low-poly scene of <place>, into a cinematic, realistic live-action
   still"). These lock what the place looks like.
6. **Character sheets.** One three-panel sheet per character on a flat 18% grey background: full body front,
   full body back, face close-up. Same outfit in every panel.
7. **Voice anchors** (optional): a short audio clip per speaking character keeps the voice the same.
8. **Write the video prompt** with the `seedance-2-5-prompter` skill format (works as a director's brief for
   any reference-driven video model): GOAL, REFERENCES (each `@video1` / `@image1` / `@audio1` named and given
   one role, e.g. "@video1: use only the camera path, framing and timing; not its look"), CONTINUITY, timed
   STAGE blocks (one block = one continuous camera shot), VISUAL STYLE, AUDIO, EXCLUSIONS only if needed,
   MAINTAIN CONSISTENCY. Match the duration to the reference.
9. Check every reference number matches the right upload before generating. Draft first, then full quality.

## What the frames show (watched the course clips and images with the huashu-art-motion breakdown)
- **Blockout vs final, 25 s POV apartment shot:** the final copies the Blender camera path, door positions,
  corridor depth and when the wife steps in, frame for frame. The blockout is flat white and grey boxes, a black
  ceiling, one-colour props and a crude block figure. The video model adds the rest: stained plaster, cardboard
  boxes where the grey cubes were, a warm ceiling practical, the baby, RGB light in the gaming room. So the
  blockout only needs **camera, layout, scale and timing**. Everything else is anchors and prompt.
- **Visual anchor = blockout still repainted:** the realistic hallway keeps the exact composition of the Blender
  still (same door on the left, boxes at the same spot, same vanishing point). Composition from 3D, look from AI.
- **Storyboard first:** a numbered 12-panel grid (3 x 4) of the hero beats before any 3D.
- **Location sheet:** one wide establishing panel on top, three close-ups (waterfall, branch, roots) below.
- **Character sheet:** front full body, back full body, face close-up, flat grey, neutral pose and expression.
- **Creature sheet:** side view on grey with a **cm ruler** for scale, plus four macro close-ups (eye, skin,
  foot, tail). The scale bar tells the model how big it is next to the humans.
- **Blockout iteration:** v1 terrarium was a box packed with trees; v2 was emptier with one tree and a waterfall,
  bigger and open on top. Empty sets give the camera room; the model fills them later.
- **The chase (10 s, one continuous move):** top-down overhead on the forest floor with the creature small in
  frame, descend to ground level, close-up on the man ducking, pan to the companion, tilt up to the creature,
  tongue strike into the lens at the end. One camera path, each beat a new subject: overhead -> descend ->
  close-up -> pan -> tilt -> hit.

## Rules to keep
- Tag every reference and say what it is for. Untagged references get misread.
- Bind each character, prop and place by name; never "images 1-4 are four characters".
- Translate emotions into visible cues (breathing, gaze, hands), never just "sad".
- Keep designs original: no franchise names or signature markings in prompts (also avoids IP blocks).
- Most detail is added at generation time; the blockout only carries layout, scale, blocking and camera.

## Tools named in the video (and what we do instead)
| In the video | Neesmo / this server |
|---|---|
| Blender (free) | installed, Blender 4.5 LTS, driven headless by `neesmo-blender/nzb.py` |
| Blender MCP connector in Claude (Settings > Customize > Connectors > Blender; install add-on, Allow Online Access, start the bridge) | for a desktop Claude with Blender open; on the server we script Blender directly, same result |
| Higgsfield Blender plugin + Scene Builder (paid) | not installed: paid. Claude writes the `nzb.py` scene instead |
| Seedance 2.5 Prompter skill | installed: `studio/skills/seedance-2-5-prompter` |
| Seedance 2.5, Nano Banana Pro, Seedream 5.0 (paid generators) | owner's choice; free route is our own render |
