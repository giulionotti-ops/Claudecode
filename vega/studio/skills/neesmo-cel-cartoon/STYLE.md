# Cartoon (cel cartoon) · 赛璐璐卡通

Slug `cel-cartoon`. Base: none (own style, Lemo-Opuscar shape). Default size 1080x1920, 30 fps.
Preferred style for stories about characters.

## 1. Essence, and what it is not

An old hand-inked cartoon cel brought to life by code: a cast with big readable faces and
hands, acting in strong poses, under hard night light. It is a story told by characters.
It is not anime, not flat vector, not 3D, not a storybook watercolour, not a remake of any
studio's characters. No AI images, no stock art, no photos.

## 2. Materials & rendering

Python builds SVG; librsvg rasterizes; Pillow/numpy finish; ffmpeg encodes.
Every line is a variable-width filled polygon (tapered ends, slight wobble, a few breaks),
ink `#170b08`, fine strokes (ticks, folds, fur, grain) `#4d140a`. Flat fills with one flat
diagonal shadow shape clipped inside each part (clipPath), hard edge. Each part has its own
seeded RNG so lines stay put frame to frame. Finish pass: ink softened ~1 px + unsharp rim,
slow mottling on fills, chroma blurred and 2 px off-register, gentle bloom, warm tone,
blacks lifted to deep brown, vignette, fine luma grain.

## 3. Colour logic

4-5 locked colours plus their shade/light: cobalt `#2f4aa0`, skin/salmon `#e97d64`,
cream `#f0e2c0`, gold `#d8a22e`, red `#b3302a` (eye whites lilac `#d6c6e6`).
Night lighting: lit surfaces salmon, shadow cobalt, hard diagonal split. Fire and lanterns
are the only warm sources. A new story may swap the hues but keeps the count and the logic.

## 4. Type & subtitles

Fredoka Bold, yellow `#ffe21a`, thick dark outline (stroke 10) and soft drop shadow, lower
middle (per-shot `cap_y` so it never covers a face). Each chunk arrives dim for 3 frames,
then full; ~1.1 s per chunk. No other text on screen.

## 5. Motion quality

Pose to pose with spring overshoot on every snap; expressions switch on a schedule;
held poses breathe (handheld drift). Flames, embers, smoke and water loop slowly.
Extras (mice, crowds) run on cycles of 4 drawings.

## 6. Camera grammar

Parallax layers sky/back/mid/act/fore at .35/.65/1/1/1.3; camera clamped per layer so no
edge shows. Slow push-ins on faces for the beat; wide for the place. Whips of 4-6 frames
between shots (zoom whip = averaged scaled crops; blur whip = averaged shifted copies).

## 7. Sound palette

Designed SFX only (sound-effects skill): squeaks, whooshes on whips, low whoomps, stings,
splashes, clangs. About 8 SFX per 10 s, each peaking on its impact frame. Added last over
the silent cut.

## 8. Native moves

- The spring snap: a pose lands, overshoots, settles.
- The face push: camera creeps to a face as the expression flips.
- The whip cut: 4-6 frame blur or zoom between shots, with a whoosh.
- The swarm: many small figures on a cycle pouring over a set piece.
- The dim-then-bright caption chunk.

## 9. Pitfalls of the medium

Figures floating off stairs or floors; objects in water not clipped at the waterline;
extras driven by global time disappearing in later shots; crowds covering the hero's face;
wrong scale between characters and props; stepped ghosts in blur whips; captions over faces.
Check single frames and a contact sheet before the full render.

## 10. Engine

`demo/kit.py` (drawing kit + ctypes librsvg), `demo/cast.py`, `demo/sets.py`,
`demo/finish.py`, `demo/render.py` (one mp4 per shot at CRF 17, concat), `demo/mix.py`.
Python 3, numpy, scipy, Pillow, librsvg, ffmpeg.

## 11. Variation space

New cast, sets and palette hues every story; day scenes may flip the light (lit cream/gold,
shadow cobalt); vertical or 16:9; any length (keep ~1.1 s per caption chunk and a whip
every shot change).
