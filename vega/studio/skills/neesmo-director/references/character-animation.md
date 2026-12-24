# Character animation: how a body moves

For every shot where a character, creature or object moves by itself, in any engine (C++ blockout `rig()`, three.js,
Blender, Thornfall). Learned from SharpWind's "How to Animate ANYTHING in Blender" (12 principles, bouncing ball,
backflip), with the maths added for motion written in code. A style's own rules win where they differ.

**Four legs (animal, horse, dragon on the ground)? Read `quadruped-animation.md` too** and pass its check list.

## Order of work (never skip to the end)
1. **Reference first.** Ready clip (Quaternius UAL, mocap) if the engine has one. If not, write down how a real person
   does it: what starts the move, where the weight is, what lands first.
2. **Key poses only, stepped** (no blending): start, wind-up, action, extreme, contact, settle. Render one still per pose.
   Each must read as a black silhouette.
3. **Timing, still stepped.** Move the poses in time until the action feels right. Bad timing is not fixed by smoothing.
4. **Blend** with curves that never overshoot a key by themselves.
5. **Body in this order:** hips path, feet, spine and head, arms, hands, then hair, cloth and props.
6. **Offset**, so parts do not all start and stop on the same frame.
7. **Check and correct**, several rounds. Most of the quality comes from here.

## Rules
- **Wind-up before every big move**, opposite to it: crouch before a jump, lean back before a throw. About 0.15-0.3 s
  for a light move, 0.4-0.8 s for a heavy body.
- **Ease in and out, except at a hit.** Foot strikes, landings, punches and drops arrive at full speed; the
  slowing happens after contact, in the crouch or recoil. Easing into the floor looks like floating.
- **Hold means hold.** Set the same value again at the end of a pause, or the body drifts slowly through it.
  A living character still breathes and shifts weight in a hold; it is never frozen.
- **Arcs.** Hands, head, hips and swinging props travel on curves, not straight lines.
- **Overlap.** Movement runs outward: hips, chest, upper arm, forearm, hand, each about 0.03-0.08 s after the last.
  Hair, coats, straps and tails start late and stop last, passing their rest pose once or twice.
- **Head leads.** Eyes, then head, turn to the target before the body follows.
- **Counter-move.** Shoulders turn against hips; the chest leans to balance what the legs do.
- **Balance.** Standing or slow, the centre of mass stays above the feet. If it leaves them, the character must
  step, fall or jump.
- **No mirror poses.** One foot ahead, one arm higher, weight on one leg, left and right a few frames apart.
- **One idea at a time.** Extra action (a cough, a glance) supports the main one and never happens on top of it.
- **Exaggerate by speed.** The faster the move, the bigger the pose, stretch or smear, or nobody sees it.
- **Squash and stretch keeps volume:** height x s means width and depth x 1/sqrt(s). Stretch along the direction of
  travel, squash only during contact. Bodies do it by bending joints, not by scaling (cartoon styles may scale).

## Feet
- A planted foot has the **same world position and rotation on every frame** until it lifts. No sliding.
- On the ground, place the foot and solve the leg (IK). In the air, rotate the joints (FK). Switch at lift-off and
  contact, with the two poses matching on that frame so the leg does not pop.
- Knees point where the toes point and never lock fully straight on contact.
- Root speed = step length / step time. If the root moves faster or slower than the legs, the feet skate.

## In the air (jump, flip, fall, thrown object)
- Sideways travel is constant speed. Height is one parabola: `y = y0 + 4*H*u*(1-u)`, u from 0 to 1 over the air time.
- Height sets the time: `T = sqrt(8*H/9.81)`. 0.3 m = 0.5 s, 0.5 m = 0.64 s, 1 m = 0.9 s. Slower than this looks like
  the moon; use slow motion only on purpose, for the whole shot.
- H is how far the hips rise after take-off. Never slow down just before landing.
- Spin: open body turns slowly, tucked body turns fast. Tuck right after take-off, open before landing.
- A full turn needs angles that count past 180 degrees (0 to 360) or keys every 90-120. Shortest-path quaternion
  blending between start and end takes the short way or does not turn at all.

**Backflip:** stand; crouch with arms back; arms swing up and lift the body; legs and toes push straight; knees tuck
fast; upside down at the peak; head looks for the floor; legs open; toes touch; deep crouch absorbs it, arms forward;
one small step or sway; stand. Every jump is the same without the turn.

## Bounce (ball, dropped prop, debris)
- Animate sideways, height and spin separately. Contacts are sharp points, peaks are round.
- Every bounce keeps the same share of height, e.g. k = 0.6: heights H, 0.6H, 0.36H; time in the air is x sqrt(k).
- Rolling: `angle = distance / radius`. Sideways speed eases out only at the end.
- Nest it: the outer node, with its pivot at the contact point, moves and squashes; the inner node spins.
  Otherwise the squash spins with the ball.

## Check before the full render
Render the action small, then a contact sheet of one frame every 0.1 s through it. Fix and look again until all pass:
- [ ] each key pose reads as a silhouette, and no pose is a mirror pose
- [ ] wind-up is visible, and the hit or landing is sharp
- [ ] planted feet stay on the same spot, and nothing goes through the floor or the body
- [ ] hips follow one smooth path: no pops, no stop in mid-air
- [ ] arms, head and loose parts arrive after the hips, not together
- [ ] after the action the body settles; it does not freeze

## Running (owner's notes, 2026-12-23)

- The leg straightens just BEFORE the foot lands (knee about 10-15° bent), gives after landing (about 50°), then pushes off nearly straight behind him. That push is what sends him forward. A run with knees always bent looks wrong.
- The body goes up and down slightly, twice per cycle: lowest while the foot carries the weight, highest in the air. About 6 cm in total for a 2 m character.
- After push-off the heel kicks up behind, then the knee drives through. Arms pump opposite the legs.
- If the legs will not straighten, the hips are too low or the stride too short. Measure the knee angle through the whole cycle; do not judge by eye only, armour hides it.
- Check hands close up from three sides in every held pose. Orc warriors: the finger bones are misnamed. `Index` bones are the thumb, `Thumb` bones are the little finger.

## The ground answers

Every step, landing and hit shows where it touched, from the exact contact frame: splash and waves in water, dust and pebbles on dry ground, little on grass. Size follows the weight and speed of the hit. Drops fall back in an arc; dust spreads low, slows down and fades over 1-2 s. Thornfall: `effects.py`.
