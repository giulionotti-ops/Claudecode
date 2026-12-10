# The critic step (stills phase)

Borrowed from dream-loop (github.com/achimala/dream-loop, MIT), kept small to save tokens.

**When:** after the draft stills of the key moments, before the user sees them.
**Target:** the user's image of the shot (they make it with ChatGPT, like the character sheets). No
image-generation API, nothing paid. No target, no critic step: show the stills as usual.

## The loop (at most 3 rounds, then the user decides)
1. Render the draft stills: `kit.py stills <scene> --frames ...`
2. For each key still: `kit.py critic <still.png> --target <target.png> --round N`
   → `out/critic/<name>_rN.jpg` (target left, still right) and `out/critic/<name>_rN.txt` (numbers).
3. Ask the **blender-critic** subagent (fresh context, read only) to look at those two files only.
4. Fix what it lists in the scene script. Bugs first (wrong orientation, missing object), then its list.
5. Back to 1. After round 3 (or when the critic says "close enough"), show the user the stills and the
   last comparison; the user decides whether to go on. `kit.py critic` refuses a round 4 without `--more`.

## What the critic is told (the subagent's own instructions say the same)
- Compare RIGHT (the still) with LEFT (the target). Use the numbers file for light and colour.
- Return at most 5 differences, biggest first, each as: what is wrong, where in the frame, what to change
  in Blender terms (light energy or angle, colour, camera lens or position, missing prop, material).
- No praise, no restating the target, no pixel-exact demands: the target is a guide for composition,
  light and mood, not something to trace.
- **RECIPE.md wins.** If matching the target would break a rule (sky lights nothing, matte paint,
  CONSTANT colour ramps, no washed-out sun), say so and keep the rule.
- If the still is close enough, say exactly "close enough" and stop.
