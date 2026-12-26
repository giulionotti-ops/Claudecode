---
name: neesmo-thornfall
description: "Thornfall style: matte faceted low-poly 3D fantasy (flat-shaded facets, vertex colours, no textures). Two looks: soft studio light, and the cinematic river look (emerald forest, light shafts, mirror water). Comes with a character library (knight, red knight, Rowan plain and in spiked fur-and-iron armour, three orc warriors, dark knight, lion knight, wrath knight, king knight, Ragecleaver, horned knight, furnace knight, dragon, mushroom and frog wanderers, man, woman, Vera, two teens, girl, boy) moving on the Quaternius animation libraries, plus a story-writing workflow. Includes picture-to-creature: give it one picture of a creature or character and it builds an accurate, rigged 3D model in matte faceted low-poly (flat-shaded facets, vertex colours, no textures), then animates it in short 3D story clips. CPU only, no Blender, no paid AI. Use for fantasy creatures, monsters, mascots, critters, dragons, knights, orcs and armour, moody forest tales and cute or quirky character stories."
---

# Thornfall

One Neesmo style with two tools:
- **Picture-to-creature** (`engine/`): one picture becomes a rigged creature, the same full light in a studio, a meadow or the forest.
- **River look** (`engine/river/`): cinematic forest films with a ready cast. See "River look" below.

Pick the river look for stories with people, knights, a place and a mood. Pick picture-to-creature for a single creature or mascot. A creature made there can also walk into a river scene: use `clip.Creature`, see "Animate".

From **one picture** to an accurate, rigged, animated 3D creature. The look is matte faceted low-poly: every facet flat-shaded, colour painted per vertex (stripes, blushes, bands), no textures, soft studio light.
Everything is code: Python builds the mesh and rig and renders the clips; Node only draws the review pictures. No Blender, no GPU, no paid or AI image/video services.

`examples/` shows the bar: `morel_story.mp4` (5 s story test) and `morel_story.json` (its shot). The engine's three examples (`engine/examples/Reed`, `Morel`, `Ashwing`) are the modelling quality to match.

## Picture-to-creature (part of Thornfall)
Work in `engine/` (copy it to the job folder first). Read `engine/STUDIO.md` and follow it exactly: it is the full modelling method.
1. Pick the closest template: **Reed** tall dressed bipeds, **Morel** short chunky bipeds with big heads or hats, straps and back-worn props, **Ashwing** tails, wings, quadrupeds.
2. `python studio.py new <Name> <Template>` then copy the picture to `work/<Name>/reference.png` (never shipped).
3. Rewrite `work/<Name>/model.py` for the new design: landmarks in picture pixels (x right, y down, z toward viewer), tube paths for body and limbs, lathe/oval/quad parts, vertex colours, about 18-30k triangles, bones at real pivots, props parented to the gripping hand.
4. `python studio.py review <Name>` and really look at `work/<Name>/review.png` (5 views + the picture). Fix the biggest differences (silhouette, proportions, colour breaks, expression), review again. Repeat until it matches.
5. Test bends in `pose.json` (`[joint, deg, axis]`; axis 0 = XY, 1 = YZ, 2 = ZX).

The picture is only a reference. If it is someone else's artwork, make an inspired original (own name, own details), credit the artist in the notes and never ship their image.

## Animate (story clips)
**`python engine/river/make.py clip <creature.glb> shot.json out.mp4` does every step**: loose parts and feet check, preview sheet, render, file check, contact strip. Look at the sheet and the strip, it cannot judge them. It stops when a part floats free: fix that in `model.py` (a strap must run all the way round, a sword needs straps to the body), `--force` only for parts meant to fly.
Single steps: `make.py check | sheet | compare | strip` (help at the top of the file). One frame only: `clip.py <creature.glb> shot.json out.jpg 2`. Same light and Python setup as the river look below.
- `shot.json`: `{w,h,fps,seconds,widthM,bg:[top,bottom],set,look,height,keys:[{t,yaw,zoom,lift,pose:[[joint,deg,axis],..]}],loops:[[joint,amp,axis,period,phase],..]}`.
- `set`: `studio` (default: a seamless backdrop in the `bg` colours) or `meadow`. `look`: `meadow`, `dusk`, `night`, `winter`. `height`: metres, default 1.8.
- Keys ease with smoothstep; joints missing from a key go back to rest. `loops` add life on top (breathing on Chest, wobble on hats, ears, tails).
- Framing is fixed from the rest pose; set `widthM` (metres) for wide props or wings so nothing leaves the frame. Keep `zoom` at 1.15 or less.
- 5 s at 540x960 renders in under a minute on 6 cores.
- In your own scene: `c=clip.Creature("x.glb",height=1.2)`, `c.draw({("Head",2):-20},loc,facing)`, `done(matte=True)`.

## River look (cinematic forest, people, knights)
Folder `engine/river/`, copy it to the job folder first. CPU only (Mesa llvmpipe), about 1 s per 1440x600 frame with a character on 6 cores.
**One renderer for every scene: `light.py`.** Soft shadows, contact shade, light through leaves and grass, a warm edge on skin, light nets on the water, glow with bloom, lamps, colour grade. Never write another renderer and never grade the picture afterwards: the grade is part of `look`.
- `look('night')` picks the light: `forest`, `meadow`, `dusk`, `night`, `winter`, `cave`, `studio`; change single values with `look('dusk', mist=.02)`.
- New place: copy `meadow.py` or `ruins.py`, build the ground and props, `stage()`, then `look(...)`. Water at y=0: draw its surface, `stage(water=True)`.
- `size(w, h)` sets the picture size, e.g. `size(1080, 1920)` for 9:16.
- `film(frame, seconds, 'frames')` renders a shot on all cores at once. Always use it for a shot, never your own loop over the frames. Keep it at the end of the script, under `if __name__=='__main__':`. Check motion first with `TF_DRAFT=1 python shot.py`: half size, every second picture, same length. Delete the draft frames, then render without it.
- **Surfaces**: `pbr(colour, rough, metal)` wherever a colour goes: steel `.35,1`, polished wood `.4`, cloth `.95`. Leaves and grass: `sway=True` (plants from `flora.py` and `build.py` bend in gusts by themselves). Plain colours stay matte as before.
- **Things that shine**: `glow(colour, strength)` for the thing itself, plus `lamp(pos, colour, strength, flicker=)` for the light it throws. `stay=True` = part of the set, without it = this frame only (a staff, a torch in a hand). The 8 most important lamps count per frame; they throw no shadow, only the sun does.
- **Weather and grade** are values of the look: `wet=.8` (rain, puddles), `snow=.8` (snow lies on everything that faces up), `bump` (surface relief), `bloom`, `contrast`, `sat`, `temp`, `shadows`, `lights`. Small steps: contrast 1.05, not 1.3.
- `soft(...)` draws see-through dust and spray, rings with strength above 1 are heavy splashes.

**Every scene uses all of these. Always, not only when asked.** Tick the list before the full render; leave one out only when the place makes it impossible (no water indoors: use a puddle, a bowl or wet stone).
1. Noise displacement: ground, rocks and cliffs from `build.py` (`terrain`, `rock`, `cliff`), `bump` in the look
2. Procedural modelling: the set grown from noise and a seed (`build.py`), spread with `scatter`
3. PBR materials: `pbr()` on steel, wood, stone, cloth and leather
4. Shadow mapping: sun shadows on (`shadows`), contact shade under every foot and prop
5. Emissive light: at least one `glow()` with its `lamp()` (lantern, fire, mushroom, crystal, staff, window)
6. Particles: one or two kinds from `particles.py` that suit the place and weather
7. Colour grade and bloom: from the look, small steps
8. Water that mirrors and moves: `stage(water=True)`, ripples and splashes at real contacts
9. Steps and hits from `effects.py`: splashes, waves, dust, pebbles
10. Light shafts and mist, light through leaves
11. Instanced foliage that sways: grass, ferns, bushes, trees (`sway=True`)

Setup: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`. Linux needs `libegl1 libegl-mesa0 libgl1-mesa-dri ffmpeg`.

| File | What |
|---|---|
| `light.py` | **the renderer**: `look`, `size`, `stage`, `done`, `shoot`, `film` |
| `meadow.py` | open field with trees and hills, no water: the set to copy for a new place |
| `build.py` | **pieces grown from noise and a seed**: `terrain` `hills` `rock` `cliff` `tree` (pine, oak, birch, dead) `bush` `grass` `fern` `log` `mushroom` `crystal` `wall` `column` `arch` `slabs` `steps` `lantern` `torch` `firewood`, and `scatter` to spread them. `python build.py` shows them. Use these for new places before modelling by hand |
| `flora.py` | **detailed plants**, already used by `build.tree`, `bush`, `grass` and all sets: `pine` `leafy` (birch, oak) `leafball` (one leafy ball for a hand-made crown) `tufts` (creased blades: `area=` for even cover, or `eye` for a meadow thick near the camera) `spikes` (flower spikes in patches). Real geometry, no alpha masks. Hero meadow: tall `tufts` over a short thick layer on dark ground, `size(1080,1920)` and shrink. Trees far away: `tree(...,n=110)`. Never go back to plain blobs for crowns or flat triangles for grass |
| `particles.py` | **weather, fire, air**: `snow` `rain` `leaves` `pollen` `fireflies` `embers` `fire` `campfire` `smoke` `steam` `mist`. Call each frame before `shoot` |
| `ruins.py` | night ruins with campfire, lanterns and glowing mushrooms: the example for all of these. `python ruins.py rain` (also night, dusk, winter) |
| `road.py` | dusty forest road, 3 m wide along X, no water: runs, rides, chases, dry landings |
| `effects.py` | **splashes, waves, dust and pebbles** at every step, landing and hit (see below) |
| `make.py` | **the steps around a clip, one command each**: `clip`, `check`, `sheet` (also for ready characters: `sheet knight out.jpg walk`), `compare`, `strip` |
| `clip.py` | creatures from picture-to-creature: story clips, or in your own scene |
| `forest.py` | the river set: stream, trees, grass. `python forest.py` = 3 stills, `full` = 6 s demo |
| `characters.py` | **the character library: start here.** Draws any ready character with one call (see below) |
| `orcs.py` | the three orc warriors (`cast/Orc-Warrior*.glb`), coloured, eyes at 2.05 m |
| `people.py` | man, woman and Vera, plain or dressed, and two dressed teens. Colours in `COLOURS`, sizes in `HEIGHT` |
| `champions.py` | dark knight, lion knight, wrath knight, king knight, Ragecleaver, horned knight and furnace knight (`cast/*-Knight.glb`), with their weapons in the fist. `walk` and `stand` only. The first walk takes a few seconds, the closed fist is solved once |
| `knight.py` | the knight: plate, torn tabard, cape, sheathed sword, second helmet on his belt. `walk`, `stand`, or an authored `kneel`/`sit` |
| `red_knight.py` | the red knight: pale steel, slotted helm, red cloth, two-handed sword. `walk`, `stand`, or an authored `kneel`/`sit` |
| `creatures.py`, `dragon.py` | Morel, Reed and the dragon with their own hand-written walk and stand; the dragon also looks round, roars, breathes fire and flies (`mouth.py` = his mouth, `breath.py` = flames, smoke, sparks and their light) |
| `rowan.py`, `rowan_armor.py` | Rowan plain, or in spiked horned armour with fur and a slab greatsword (`dress(W, sword='hand')`; `glb` exports a rigged file). They render in the grey studio (`studio.py`) |
| `kid.py`, `kid2.py`, `boy.py`, `kids.py` | girl 1.2 m and boy 1.25 m, hands that reach and hold; `kids.py` shows both |
| `qchar.py` | loads a 65-joint body and retargets any Quaternius clip: `Character(path).retarget('Walk_Loop', t)` |
| `motion.py`, `gait.py` | **the run** for every body (straight leg just before landing and at push-off, body bounce, no foot slide), leg solver, `orc_hand` (open, loose, fist). `python motion.py` prints knee, slide and floor numbers |
| `leap.py` | orc warrior: run, jump, fist into the ground, gets up (6.6 s). The example to copy for any big move |
| `writing/` | story workflow and checklist. Read `writing/SKILL.md` before writing any story |

### Character library
`import characters as L`, then `L.put(name, action, t, [x, y, z], facing)`; it draws him and calls `done()` itself. `L.speed(name, action)` gives metres per second, so feet do not slide. `python characters.py` renders the pictures and prints the speeds.

| Name | Who | Height | Actions |
|---|---|---|---|
| `knight` | plate, torn tabard, cape, second helmet | 1.9 m | stand, walk (kneel, sit in `knight.py`) |
| `red_knight` | pale steel plate, slotted helm, ruby shield and thorn leaves on one shoulder, red shoulder cloth, tabard and cape, two-handed sword | 1.9 m | stand (sword planted), walk (kneel, sit in `red_knight.py`) |
| `morel` | mushroom wanderer, mossy cap, green tunic, sword on his back | 1.24 m | stand, walk |
| `reed` | frog wanderer with a glowing staff | 2.05 m | stand, walk |
| `dragon` | blue-grey winged dragon, 7.7 m long. His mouth opens on a tongue, teeth and red skin in the corners. His neck is a dragon's, not a snake's: it coils back and strikes. In the air nose, neck, back and tail are one line. Fly him round with `way=` (heading in degrees over time): head first, then neck, lean, body, tail | 5 m | stand, walk, look, roar (6 s), fire (7.2 s, flames 1.9-4.75 s, included), fly (on the spot: move `loc` yourself; when turning `loc=dragon.along(way,t)`). Fire from the air: `Dragon.breath`, see the top of `dragon.py` |
| `rowan` | plain body, a base to dress. Never show him undressed in a film | 2.24 m | stand, walk, run, any Quaternius clip |
| `rowan_armor` | spiked horned armour with fur; `sword=True` = greatsword in hand | 2.3 m | stand, walk, run, any Quaternius clip |
| `dark_knight` | tall horned helm, hooded purple cape and robe, bone armour, big black axe | 2.1 m | stand (one hand raised), walk |
| `lion_knight` | bare chest, brass helm and guards, navy cloth, long sword | 2.2 m | stand (one arm out), walk |
| `wrath_knight` | pale green and gold armour, one curved horn, red plume, dark red cape, burning sword and long red kite shield | 2.1 m | stand, walk |
| `king_knight` | broad king in dark red plate, spiked crown helm with two small eyes, one huge shoulder plate, flail with a burning head in his left hand (it glows but lights nothing: add a `lamp()` in dark scenes) | 2.1 m | stand, walk |
| `ragecleaver` | horned demon woman, red and gold skin, long dark red hair, bone and iron armour, great glowing blade in her left hand (across the shoulders standing, at her side walking; it lights nothing either). Her spiked tail swings by itself, joint after joint, and she has her own walk | 1.8 m, horns above | stand, walk |
| `horned_knight` | yellow armour, bone skull face with pointed cheekbones, long horns arched back, teal tabard, torn blue cape; long axe in his right hand, tall iron shield with a hanging skull on his left arm (seen from his left, the shield hides him) | 2.1 m, horns above | stand, walk |
| `furnace_knight` | huge knight in grey plate over yellow, steel skull with small amber eyes, ridged horns, yellow barrel filters, amber cape; long double axe low in his left hand | 2.1 m, horns above | stand (one hand raised), walk |
| `orc_warrior` | wolf-head belt, red shoulder cloth, long hair | 2.25 m | stand, walk, run, leap, any Quaternius clip |
| `orc_fur` | white fur collar, ponytail | 2.28 m | same |
| `orc_spiked` | spiked shoulder, skull belt, short hair | 2.26 m | same |
| `man`, `woman`, `vera` | plain bodies without face or hair, a base to dress. Never show them undressed in a film | 1.85, 1.71, 1.91 m | stand, walk, run, any Quaternius clip |
| `fat_man`, `fat_woman` | the same kind of plain body, heavy: a big round-bellied man, a big full-figured woman in heels. Never show them undressed in a film | 1.9, 1.9 m | stand, walk, run, any Quaternius clip |
| `man_dressed`, `woman_dressed`, `vera_dressed` | the same three in tunic, belt, trousers and boots | same | same |
| `teen_girl`, `teen_boy` | teens, always dressed the same way | 1.45, 1.54 m | same |
| `girl`, `boy` | village children, hands that reach (`rh=`, `lh=`) | 1.2, 1.25 m | stand |

Clip examples: `Sword_Attack`, `Idle_Loop`; list them with `qchar.libs()[0].clips`. The orcs' hair, skirts and cloth follow the body, they have no swing of their own. They carry no weapon. The people have no face or hair: add your own for a main character. When a knee comes up high (sprint, low lunge) it pushes past the tunic; the trousers are under it.

What it looks like: `examples/ruins.webp` (night, rain, snow, dusk), `build.webp` (the ready pieces), `cast.webp` (everybody but the dragon in one row), `creatures.webp` (dragon, red knight, Morel, Reed), `people.webp`, `bases.webp`, `orcs.webp`, `champions.webp` (horned, dark, wrath, lion and king knight, Ragecleaver, furnace knight), `river_knight.webp`, `knight.webp`, `rowan_armor.webp`, `kids.webp`.

**Splashes and dust are always on.** Whatever touches the ground answers: water splashes and makes waves, dry ground gives dust and pebbles, grass a little dust. The effects find out by themselves what is under the foot.
- Character: `L.put(n,'run',t,where(t),f); R=E.steps(n,'run',t,where(0),f,where=where)`, then `shoot(t,eye,target,zoom,R)`. Works for walk, run and leap, strength follows the speed. `dust=1.6` for a very dry road.
- Anything else that hits (sword, rock, body): `R+=E.hit(t, t0, [x,y,z], strength, f)`, t0 = moment of contact, strength 0.3 step, 1 heavy, 2.4 orc landing.
- Always give the returned rings to `shoot`, or the water has a splash but no waves.
- Film dust from the front or side, 4-7 m away. From the far side, grass hides it.
- New set: after `stage()` set `light.land=ground` and `light.dry=lambda x,z:(how dusty 0-2, colour)`, see the end of `meadow.py`.

How to make a film:
1. Write it with `writing/SKILL.md`, check it with `writing/CHECKLIST.md`, then split it into shots of 2-8 s.
2. One copy of `forest.py` or `meadow.py` per shot. Block in metres, Y up, water at y=0. Change the camera path and the characters, keep `light.py` as it is and choose a `look`.
3. Each frame: draw the metal characters, `done()`; draw skin, cloth and props, `done(matte=True)`; then `shoot(t, eye, target, zoom, rings)`.
4. Render first, contact, middle and last frame, look at them big, fix, then render the shot with `film`. Cut on action.
5. Encode: `ffmpeg -framerate 24 -i frames/f%03d.jpg -i audio.wav -vf "format=yuv420p,hqdn3d=3:2:2:2,scale=1200:500:flags=lanczos" -c:v libx264 -crf 15 -c:a aac out.mp4`. For 9:16 use `size(1080, 1920)` and leave the scale out.

**Always animate by the lessons, no exceptions.** Read `neesmo-director/references/character-animation.md` (wind-up, timing, jump arcs, hits, overlap, running) before anything moves: walks, idles, gestures and creatures too, not only action. Go through its checklist before the full render.

**New characters**
- A human always starts from the adult `man` or `woman`, resized to the wanted height, unless the user asks for another model.
- If the user brings armour or clothes, keep their look and only fit them to that body.
- **Every character, human or creature, gets the detail level of the orcs. Always.** Small facets, each in its own painted tone, light worn edges, dark grooves, overlapping plates or scales, layered straps and clothes, folds, rivets, stitches, stains. No big smooth plates in one flat colour, no plastic shine. Put a close-up next to an orc close-up before you call it done. Nothing floats free.
- **Never make a character too dark.** Metal, cloth and skin sit in readable mid to light tones; dark belongs only in grooves, gaps and shadows. Rust and dirt are a trace unless the user asks for more. Check him against the darkest background he will stand on, from the shadow side too.
- **Upright by default.** The library walk and idle clips lean the chest 15-20 degrees forward; under armour that reads as a hunch. Look from the side and turn the spine back.
- Necks, tails and other long parts get a chain of joints (8 or more), never one stiff bone.

Lessons that cost us time:
- **Running**: use `L.put(name, 'run', ...)` and move him `L.speed(name, 'run')` metres per second. Never `Sprint_Loop` by itself: its knees stay bent and the body does not bounce.
- **Leap**: `L.put('orc_warrior', 'leap', t, start, facing)`, `start` stays the same, he travels 11.6 m himself. The first call takes about half a minute (hair and cloth). Beats are in `leap.py`: dust, sound and shake on `L` and `HIT`.
- **Orc hands**: `Index` bones are the thumb, `Thumb` bones the little finger. Close hands with `motion.orc_hand`, look at them from three sides.
- **Motion**: Quaternius clips first, hand-made keys only for contacts (kneel, reach, hold). Move the body exactly `STRIDE` metres per walk cycle or the feet slide. Ripples come from the real boot contacts.
- **Bodies**: keep natural proportions, build armour onto the body, never stretch the body to fit armour. Kids are a teen body made smaller, with a bigger head and shorter neck.
- **Armour**: check elbows and shoulders from four sides in walk, stand and kneel. Keep scarf and fur clear of the helmet. Slits and spikes sit on the helmet's centre line.
- **Sword**: sheathed on the hip, the flat of the blade lies against the leg. In the hand, the cutting edge points down or forward, never up.
- **Props**: one of each. If he takes the helmet off his belt, do not draw it on the belt too (`spare=False`).
- **Arms**: blend hand targets with a smooth 0-1 weight, never switch them on in one frame, or the arm twitches.
- **Between clips**: last frame of one and first frame of the next must match in pose, side, props and light.
- **Sitting**: give him a real seat; the cape lies on it (`capefloor` = seat height).
- The gold edge on Rowan's armour is light, not paint.

Do not redesign the ready characters in place. Copy the file for a variation, and give a new story its own cast.
Bodies and motion come from Quaternius (CC0, `QUATERNIUS-LICENSE.txt`, `ual/License.txt`). The red knight, the three orcs, the dragon, Morel and Reed are the owner's own characters: never add a credit for them or name the tool they were made with in videos, descriptions or posts.
The dark, lion, wrath, king, horned and furnace knights, Ragecleaver and their weapons are the owner's models after drawings by Rolo (@rolo_things). The owner has permission (2026-12-25). Keep that credit in notes.

## Rules
- Every style test is a 5 s little story with a beginning, middle and end (e.g. idle -> hears a noise and looks -> reaches for the sword -> ready stance), with the character moving the whole time.
- Characters stay proportionate; poses must not break the mesh (check frames for gaps and arms through the body).
- Every story gets its own original cast; no copies of existing characters or franchises.
- Deliver the GLB plus editable `model.py`, `pose.json` and notes; verify ZIPs.
