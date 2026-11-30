# The film script (`film_script.md`): the level of detail every video is written at

The owner's examples are the bar. **Read at least one in full before writing:** `examples/the-thing-in-the-woods.md`,
`examples/the-last-house.md`, `examples/dont-answer-the-radio.md` (in this folder). Match their density: every
shot builds the set in metres and materials, names the light, the camera, the sound and the exact moments. A film
script is not a list of beats: it is a shooting script a VFX team could build from without asking a question.
The director writes it after the script review passes; the producer builds each shot from its block; the
supervisor checks the render against it, shot by shot. `python3 -m studio.filmscript check videos/<NNN>` enforces
the shape below; the craft is yours.

## The owner's brief (standing instruction for every film script)

Write every film script as if the owner had sent you this, with `<video idea>` = this video's topic and angle
from `script.json`:

> write a script for a short like a minute of footage about '<video idea>', describe the scenes as if I was the
> vfx artist that had to make it and you were the writer trying to really get me to create exactly what you
> imagined, so animation style, details explained the fullest, lighting, camera angle, sfx. And make sure the
> script follow the marketing rules and skills

What that means in practice:
- **You are the writer, the reader is the VFX artist.** Write to make them build exactly what you see: name the
  animation style (3D realistic, stop-motion clay, painted 2D, x-ray HUD ...) in the header and keep it for the
  whole film; every shot gives the camera angle and height, lens, move, the light, and the SFX with times.
- **Details explained the fullest:** materials, scale in metres, wear, what moves and how fast, what is NOT there.
- **Marketing rules and skills:** the hook is a picture in the first 1.5 s, stakes rise every 8-10 s, the payoff
  answers the hook and loops into frame one, on-screen text follows `neesmo-viral-rules` and the viral skills
  the marketer used (`skills_used` in `script.json`). The film script never breaks a rule the marketer followed.
- Plan the shots so they can be blocked out in 3D first (`references/blender-reference.md`): one continuous
  camera move per SHOT, exact camera heights and paths, sets big enough for the move.

## Shape (markdown, exactly these headings)

```
# SHORT FILM: <TITLE>            (or "# EXPLAINER: <TITLE>" for a fact video)
<genre line>
<length, e.g. 60 seconds>

**Creative direction:** <two references it sits between, the look in one sentence, what it is NOT>
**The premise:** <the story or the fact in 2-3 sentences>
**The most important thing:** <the one idea the viewer must feel / remember>

# SCENE 01 — <NAME>
00:00–00:12

**SHOT 1 — <SIZE AND ANGLE> (00:00–00:04)**
<the set, built in words: what is in foreground, midground, background; sizes in metres; materials; wear;
 what has happened to this place; where the camera stands and how high>
<characters: age, clothes, how wet/dirty, skin, eyes, posture, what they carry, how it moves>
**Lighting and atmosphere:**
- <time of day / motivated source>
- <palette>
- <quality: soft/hard, volumetric rays, fog layers, wet speculars, what is NOT there ("no artificial lights")>
**Camera movement:** <move, speed, lens feel, handheld or locked, where it ends>
**Sound:** <the bed, the details, the one cue and its exact time>
**CHARACTER (O.S., distant):** "<line>"   <how it is delivered: pauses, what is slightly wrong>
Cut.     (or: Cut to black for three frames. / Hard cut to absolute black.)
```

Every shot has: a heading with its size/angle and exact time range, at least 60 words of picture description,
a `Lighting` block (or one line that says the light carries over and what changed), `Camera movement`, `Sound`,
and an exit (`Cut.`, `Cut to black ...`, `Hard cut ...`, `Smash cut ...`, `Match cut ...`). Times run without
gaps from 00:00 to the end. Name exact moments inside a shot ("At 00:21, her head moves 15 degrees left. The rest
of her body doesn't move.") - those moments are what the supervisor checks.

## The closing notes (after the last scene)

```
# VFX ARTIST — EXECUTION NOTES
## <Hero asset> design        what it is, what it is NOT, the detail that must survive an extreme close-up
## Environmental VFX          bullet list: fog layers, particles, wet shaders, depth planes ...
## Colour grading             **Target colour palette** <5 named colours> + what to avoid
## Editing rhythm             a table: | Time | Editing | covering the whole runtime
**One final creative instruction:** <the detail the audience must remember after it ends>
```

## Craft rules (from the examples)
- Withhold. The thing the film is about is shown late, partly, in shadow first ("Do not reveal her face").
- One shot carries the film ("This is the most important shot of the entire short"): say which and why.
- Sound does half the work: name silences ("No birds. No wind. Nothing.") and where the one loud hit lands.
- Specific numbers: 3 m camera height, 25 m away, 15 degrees, three frames of black, 2 metres behind.
- Behaviour over spectacle: what is wrong is small and precise (a pause, a delayed movement), not a jump.
- For a fact video the same bar applies: the hero object is the creature - its materials, wear, scale, the
  macro detail that must hold up, the reveal shot, the one silence before the payoff.
