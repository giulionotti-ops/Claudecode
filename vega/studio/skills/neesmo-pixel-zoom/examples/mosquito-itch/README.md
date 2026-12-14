# Example: "Why do mosquito bites itch?" (12.5 s, 24 fps)

Inputs in `art/` (all 270x480 native pixel art, sprites 95x94): `char_a` (calm), `char_slap` (surprised), `char_annoyed`, `char_scratch1` (hand is jiggled in code),
`scene2` (skin cross-section "cube"), `scene3` (mast cell/nerve tissue), `mosquito`, `mosquito_nowing` (wing-flap frames).
Run: `node render.js template.html 300 /tmp/f && ./encode.sh /tmp/f out.mp4 sfx.wav` (sfx via `python3 scripts/sfx.py sfx.wav`).

Story beats (t in seconds)
- 0.0-1.5 Character calm on porch at dusk, fireflies; mosquito flies in on a curve, buzz.
- 1.5-1.8 Bite: bump grows, yellow rings, label BITE (typewriter + dotted leader).
- 1.8-2.2 Character switches to surprised (boing), small punch zoom (1.12 -> 1.2).
- 2.2-3.4 Camera zooms into the bite spot (exponential zoom to 18x).
- 2.85-3.35 Iris reveals scene 2 (skin cross-section) at z=1.
- 3.3-5.0 Needle slides in, SALIVA label, green saliva particles spread.
- 5.0-6.85 Particles hit MAST CELL (purple), label; zoom into it.
- 6.3-6.8 Iris reveals scene 3 (cell micro) at z=1.
- 7.05-8.3 HISTAMINE: granules burst out in pink, bleeps rising.
- 8.3-9.6 They hit the nerve: lightning flashes, NERVE SIGNAL label, signal pulses along the nerve, shake.
- 9.4-9.9 Iris back to the character (annoyed).
- 10.4-12.5 Scratching (hand jiggle + motion lines), white flash, shake, big yellow ITCH! payoff word.
