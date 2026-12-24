# Camera moves and angles: pick the one that carries the emotion

Every shot names ONE angle and ONE move (or "locked off") from this list, and why it fits the beat.
Pick from the emotion, never at random.

**Owner's rule: don't overdo camera motion.**
- Calm beats (setting up, talking, waiting, exploring): a STATIC shot. Vary the angle instead of moving:
  eye level, over-the-shoulder, worm's-eye, low/high angle, bird's-eye, POV, close-up, wide - all locked off
  (a slow, barely-felt drift is the most a calm shot gets).
- Dynamic moves (dolly in/out, dolly zoom, crane, whip pan, handheld, orbit, tracking, zoom) only for STRONG
  emotion: dread building, shock, panic, a chase, awe, a big decision.
- At most about 1 shot in 3 moves; never more than two moving shots in a row, never the same move twice in a row.
- If the channel's style prompt has a CAMERA section, that is the base look for framing and angles; you may still
  experiment a little where the story earns it.
- Check it: `python3 -m studio.camcheck videos/<NNN>` must say ok.

## Angles (where the camera is)
| Angle | What it does | Use it for |
|---|---|---|
| Eye level | neutral, honest | calm, dialogue, the baseline |
| Low angle | subject looks big, strong, threatening | a monster, a hero's decision, power |
| Worm's-eye (on the ground, looking up) | towering, overwhelming | giant things, a body falling on us, awe |
| High angle | subject looks small, weak, watched | loneliness, danger from above, defeat |
| Bird's-eye / top-down | detached, map-like, fate | world scale, patterns (moss spreading), opening and closing shots |
| Dutch angle (tilted) | wrong, unstable | infection, madness, the moment it goes bad |
| Over-the-shoulder (OTS) | we stand with one character facing another or a thing | confrontations, a door, "what is in there" |
| POV (we are the character's eyes) | we live it, no escape | fear, discovery, a mask fogging, a hand reaching |
| Close-up / extreme close-up | emotion, a detail that matters | eyes, a cough, a spore, a knife |
| Wide / extreme wide | place, scale, isolation | establishing, one figure in a huge world |

## Moves (how the camera travels)
| Move | What it does | Use it for |
|---|---|---|
| Dolly in (push in) | tension builds, we lean in | realisation, dread, a decision |
| Dolly out (pull back) | reveal, loneliness | showing what surrounds the character, endings |
| Dolly zoom (dolly out + zoom in) | the world warps | shock, vertigo, the instant he understands |
| Zoom (lens only) | sudden attention, documentary feel | snap to a detail, found-footage |
| Crane up / down | grand scale, leaving or arriving | rising over the world, descending into a scene |
| Pan (turn left/right) | following, scanning | searching a room, showing two things are linked |
| Whip pan | sudden shift | a noise behind, a jump between moments |
| Tilt (up/down) | measuring something tall, a reveal | a towering creature, from boots to face |
| Tracking / truck (moves beside) | travelling with them | walking, running, chases |
| Handheld | nervous, real, close | panic, fights, fear |
| Orbit (arc around) | importance, a moment frozen | a hero beat, a transformation |
| Locked off (static) | stillness, waiting, unease | something about to happen, horror holds |
| Rack focus | moves our attention in depth | the threat behind the character |

## Writing it
In the film script and shot list, write the angle + move + speed + why, e.g.
`LOW ANGLE, slow DOLLY IN 1.5 m over 4 s - Daniel looks bigger as he decides to leave.`
In the shot list `camera` field use the same words; the blockout must perform exactly that move.
