# Blocky 3D (toy cartoon) · 方块3D卡通

Slug `blocky-3d`. Base: none (own style, Lemo-Opuscar shape). Default 1080x1920, 30 fps.
The look of the Instagram reels. Preferred style for 3D animation.

## 1. Essence, and what it is not
A bright toy world: chunky rounded-box people with big flat cartoon faces, acting in simple readable
poses inside small diorama sets, cut fast with pop captions. Friendly, punchy, instantly readable on a phone.
It is not photoreal (that is `neesmo-3d`), not low-poly faceted, not voxel/Minecraft, not anime, and never a copy
of any game's or studio's characters. No AI images, stock, scanned models or logos.

## 2. Materials & rendering
Three.js 0.170, WebGL in headless Chromium (swiftshader), pixel ratio 1, PCF soft shadows, sRGB out,
**no tone mapping**. Every solid is `box()`: RoundedBoxGeometry with bevel `min(.22, smallest side × .2)`
(slabs under .12 stay sharp), `MeshLambertMaterial` flat colour, cast + receive shadow. No PBR, no textures on
solids. Canvas textures only for faces, screens, signs, labels, skies/city windows. Lights: one hemisphere
(sky warm white, ground tinted with the floor/wall hue, 1.4-1.7) + one directional sun (1.5-1.8) with 2048 shadow map.
Emissive only for lamps/screens.

## 3. Proportions (keep for every new character or prop)
1 unit ≈ 30 cm. Adult 3.3 tall: head 1.25×1.2×1.15 (about a third of the body: big-head toy ratio), torso
1.3×1.25×.8, two-segment arms and legs, chunky white shoes, hand = small skin box. Hair/caps are stacked boxes
on the head. Kid = adult ×.72 with head ×1.25. Creatures: box body, box legs with pale paws, box head with the
same canvas face. Props scaled to the people (sofa 5.6 wide, table top at 1.9-2.0, door 4.2 tall).
Origin at the floor, centred; parts in Groups at their pivot (shoulder, elbow, hip, knee, neck, tail).

## 4. Faces
Painted on the front of the head box (256² canvas, `faceMaterial(kind, skin)`): tall rounded black eyes with one
white highlight, short thick brown brows, simple mouth, pink blush ovals on happy faces.
Kinds: neutral, happy, smug, wink, surprised, bored, stars. Change faces on beats (`faces: [{at, face}]`); new
kinds go in `drawFace` with the same stroke weights.

## 5. Colour logic
Saturated, flat, cheerful. 2-4 colours per object, shades by `offsetHSL(0,0,±.06-.15)`, never gradients on solids.
Stock palette: teal `#22a597`, orange `#f08a24`, raspberry `#d93a54`, purple wall `#6c4bd1`, yellow `#ffd23f`,
money green `#33c26b`, night indigo `#2a1f6e`, skins `#f2c39b` / `#8d5a3b`, ink `#1d1d1d`. Interiors: one bold
wall colour + warm wood floor. Night: indigo/purple sky with lit windows (yellow, orange, pink, cyan).
Day: sky `#8fd3ff`, grass `#66cc4f`.

## 6. Type & captions
Captions: Baloo 2 ExtraBold, 1-2 words at a time (short words pair), white→yellow `#ffe56b` gradient, thick
dark-brown stroke (20% of size), soft drop shadow, centred at y≈1340 (phone scenes 1640), pop-in with overshoot.
UI text, signs, badges, cards: Nunito 900. Badges are pills (green/red/yellow/white) with a white inner stroke,
pop in on their cue. End card: yellow card with dark shadow plate.

## 7. Motion quality
Everything is a pure function of time t (seekable). Pops use the overshoot curve `pop()` (0→1.12→1); moves use
`ease`/`easeOut`. Held characters always idle (head and torso sway, tiny bounce). Gestures snap in ~0.3-0.4 s.
Creatures walk with diagonal leg pairs and a wagging tail.

## 8. Camera grammar
Perspective 40°, framed for vertical. Every shot drifts: slow push-in or preset-to-preset move (wide → close).
Cuts land on the first word of the new line, each with a 0.22 s punch-in (zoom 1.06→1) and a 0.1 s white flash.
Jump cuts alternate wide/tight (`cuts`, `cutZoom`). Shots last one or two sentences (2-4 s).

## 9. Sound palette
Synth music bed + sfx from `mix.py` (royalty-free): whoosh on every cut, pop on badges/gives, ding, coin, click,
type, flip, rise, down. Voice ducks music. Loudness −14 LUFS. Richer designed sfx: `sound-effects` skill.

## 10. Pitfalls
- Keep new things inside the box rule: a sphere, a smooth mesh or a PBR material breaks the look at once.
- Thin parts (<.12) are sharp boxes: fine for screens and cards, wrong for limbs.
- Faces read only from the front: turn heads toward camera (≤ 35°) on face beats.
- Captions must not cover faces: set `captionY` per scene.
- Text on canvases: `fitText` so long words shrink instead of overflowing.
- Badges are sprites with depthTest off: place them above heads, not in front of faces.
- Never draw real brand logos or copied app screens; game/brand names only with permission/disclaimer.

## 11. Script format (reels)
`episodes/<ep>/script.json`: `title`, `cast` (hero/friend colours), `tail`, `lines[]` with `text` (caption),
optional `say` (pronunciation), `scene` (type + params, starts a new shot). Optional `brand` override, `post`,
`hashtags`, `captionStyle: "top"`, `loop`. Referral/ad reels must keep the disclosure top bar (`brand.adLabel`).
