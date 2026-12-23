# The build recipe

Learned from two references (a city street and a moonlit pagoda, both "Claude + Blender" build videos).
Every video the kit makes is built in this order. A *build* video (like `street`) shows the stages on
screen; a *story* video (like `lion`) uses the same stages behind the scenes and shows only the result.

## The stages

| # | Stage | What it adds | Light changes? |
|---|---|---|---|
| 1 | **Blockout** | grey boxes: the big masses, the camera path, the composition | no |
| 2 | **Model / Detail** | real shapes and small parts: ledges, railings, signs, lanterns, props | no |
| 3 | **Color** | flat base colour per material, no pattern | no |
| 4 | **Texture** | procedural patterns: bricks, stone, grime, window grids, kanji (0 image textures) | no |
| 5 | **Materials** | PBR: bump, roughness variation, metal and glass | **no** |
| 6 | **Life** (Bloom, Sky…) | the organic or atmospheric layer: blossoms grow, clouds, fur | no |
| 7 | **Light** (Sun, Night…) | the key light, glow (windows, lanterns, neon, eyes), moon or sun | **yes, only here** |
| 8 | **Air** | volume haze or mist, falling particles (petals, dust) | slightly |

Then an end card (title, or a call to action) over the finished shot. A build video opens on the finished
shot for about 1.5 s, cuts to grey and builds it back up.

## Rules (each one a mistake that was fixed)

1. **Stages 1–6 share one flat, neutral light.** Overcast grey ambient plus a weak white key. Only
   stage 7 changes the light. If an earlier stage makes the frame brighter, it is a bug.
2. **Nothing glows before the Light stage.** Every emission strength is multiplied by the light-stage
   control: signs, neon, windows, lanterns, screens, eyes.
3. **Materials must not change colour or brightness.** Painted things stay matte (roughness ≥ 0.75,
   specular about 0.3). Gloss at grazing angles mirrors the sky and washes out colours. Only metal and
   glass get low roughness.
4. **The sky is for the camera and reflections, not the lighting.** World shader: Light Path
   (Is Camera Ray or Is Glossy Ray) picks the sky, every other ray gets the same flat ambient.
5. **A low sun at the end of a street is shaded by the buildings** unless it lines up with the street.
6. **Air is light.** Haze stays near the ground (below the rooftops, about 160 m deep), density about
   0.001. If the sky looks smoggy, there is too much.
7. **Strong paint, not pastels.** Sun 9 with gold (1.0, 0.66, 0.36). Pick sign colours with a CONSTANT colour
   ramp: a smooth ramp blends neighbouring colours (and white) into pastels before any light hits them.
8. **No metal mirrors on the ground**: manhole covers and drains are rough cast iron.
9. **Eevee:** a world volume hides the sky, so haze goes in a volume box with `visible_shadow = False`.
10. **Story lighting needs a key on the hero** when the practical lights go out (a dark beat still needs
   a rim or moon key, or the subject reads black).

11. **Organic things come from libraries.** Plants, rocks and trees from every library available, the
   user's own and Poly Haven (CC0) alike: search them all, take the best fit; placed as collection
   instances. **Hard-surface props come from Sculta** (`kit.py prop`). Code builds the architecture.
12. **Creatures:** owner's model or a free library model → Rigify (`kit.py rig`, never swapped) → **blocking first** (key poses, stepped,
   grey: `--blocking`), look, then spline. People run and jump with `tools/biped.py`: straight leg before landing and at push-off,
   body bounce, planted feet, wind-up before every big move.
13. **Critic before the user** (`CRITIC.md`): draft stills are compared with the user's target image
   (`kit.py critic`), up to 3 rounds; RECIPE rules win over the target.
14. **Story clips** (like `guardian`) build the same stages behind the scenes and show only the result,
   with the end card over the last ~0.7 s.

## Overlay (build videos)

- Title pill "Claude + Blender" at the start and at the end.
- Progress bar with an `0N/08` counter, one segment per stage: done white, current accent, the rest grey.
- Numbered badge and stage name; under it a monospace caption typed in, naming the stage's script and a
  real number, e.g. `pagoda_bloom.py 1.3M flowers · 16 trees`, `street.py 150 props · signs, rails, lamps`.
- End card: the finished shot with a line such as `no scans · no downloaded textures · no AI video`.

## Size and speed

Procedural everything (no image textures), repeated parts merged into one mesh, Eevee, PNG frames
encoded to H.264 by Blender and then deleted. When rendering is slow, cut in this order: fur strand
count, volume samples, shadows on far lights.
