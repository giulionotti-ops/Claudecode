# Four-legged animation: walks with weight

For every animal or creature on four legs (lion, wolf, horse, cow, dragon on the ground), in any engine. Read
`character-animation.md` first; its rules still hold. Learned from Marco Foglia's quadruped walk course and a Final IK horse
setup video. Lines marked * are our own numbers for motion written in code, a starting point and not from the course.

The same rules fit every species; proportions and amounts change. Use a video of the real animal when there is one: one main
clip for the walk, small extra ones for details (paw plant, head).

## Know the leg
| Foot type | Animals | Stands on |
|---|---|---|
| plantigrade | squirrel, bear, human | whole foot, heel down |
| digitigrade | dog, cat, lion, wolf | toes only; the heel (hock) is up in the air |
| unguligrade | horse, cow, deer, giraffe | tip of the toe (hoof); very long foot bones |

- **Front leg:** what looks like the knee is the **wrist**. It folds the lower leg backward. The real elbow sits high against the
  chest and points back. Upper arm and shoulder blade are hidden under skin, but they move.
- **Hind leg:** a zigzag. Real knee high up, pointing forward; hock pointing back. It sits in a hip socket and is the motor.
  Front legs steer and carry.
- **The shoulder blade lies on the side of the ribs and no bone ties it to the body.** It slides and turns freely. A rig
  without a moving shoulder blade cannot show weight in front: add that joint.
- The withers are a fixed bump on the back. Do not mistake them for the shoulder blade moving.
- **Predators:** slim from the front, bendy spine. **Plant eaters:** barrel chest, stiffer spine. In a run a cat's back goes far
  between round and stretched; a cow's or horse's only a little.

## Footfall
- Think **left legs, right legs, left legs, right legs**, with the hind foot a little ahead of the front foot on the same side.
- Per side: hind foot lifts; when it passes the standing leg the front foot lifts; hind foot lands; then front foot lands.
- So **when the hind legs pass, the front legs are in contact, and the other way round.** Never the same phase front and back.
- * Landing times in the cycle: left hind 0, left front .25, right hind .5, right front .75. Each foot is down about .62-.70 of a
  walk, so two or three feet always carry. Planted feet do not slide.

## Hips: turn with the legs, all three axes
People forget an axis; then the legs do not reach and the weight is gone.
1. **Twist** (from above): towards the hind leg that swings forward.
2. **Tilt** (from behind): drops on the side about to land, then pops up as that leg takes the weight. Subtle; add a little even
   when the reference hides it under fur or fat.
3. **Pitch** (from the side), the one most often forgotten: the tail end tips down just before landing and **lifts as the leg takes
   the weight**, neutral while passing. The tail base rises on every step.

Pitch and height are two separate curves with their own timing. In a reference, read height at the bony point on top of the
hips, and pitch from the tail base compared with that point.

## Chest: keep it quiet
- Start with up and down only. Add a little side to side later, rotation last.
- **Never pitch the chest forward (dipping).** It adds no weight and the neck and head inherit it. A small roll left and right helps
  most; the turn seen from above stays very small. The ribs bulge slightly towards the front leg that reaches forward.
- Shoulder blades and legs do the work, not the chest.

## Spine
- Hips and chest both rise and fall twice per cycle: low around contact, high around passing. Because the feet are offset,
  **hips and chest peak at different times**. This is the first thing to get right; without it the back is a plank.
- **Hips move about 10-15% more than the chest.** Smaller in cows and horses, but always there.
- **Never a clean sine wave or even spacing.** Real bodies hang at the top a little longer than expected, or bounce harder on one
  step. Take those irregularities from the reference and give hips and chest more keys if needed.

## Taking the weight
**Hind foot lands:** the hips **keep sinking about 2 more frames** (0.07-0.08 s) while the **hock compresses**, a quick small hit.
Only then do the hips rise, tilt and lift the tail. Rising on the contact frame kills the weight.

**Front foot lands:** the leg straightens as it reaches and stays **stiff like a stilt** while it carries. The chest sinks about
2 frames into it, and the **shoulder blade pops up** at the same moment (strong in cats, small in cows and horses). The paw joint
opens and sinks a little. The leg stays stiff until the shoulder blade lets the weight go, then it bends again.

If the rig allows, the shoulder blades also spread slightly apart to let the chest sink between them.

## Legs
- **Thigh and lower hind leg (hock to foot) stay about parallel on every frame**; a tendon links them. IK does not do this by
  itself: solve the hock angle from the thigh angle, and check the in-betweens too. Real animals show the mistake at once.
  Exceptions: some runs, jumps, climbing.
- **Side view:** the foot reaches its furthest point, almost stops moving forward, then **stomps straight down** in the last frame.
  It never glides forward into the ground. In a run it swings past and comes back to match the ground speed.
- **Front view:** the foot swings out around the standing leg, furthest out at passing, then **swings in and plants under the body**.
  The swing in matters most.
- **Elbow** (more in big animals): tucked at passing, out just before landing, in after the compression; heavy animals get a small
  jiggle that dies away.
- **Toes:** closed in the air, opening slightly on the frame before contact, **wide open on the contact frame**, then easing a bit
  further. Not a few frames later. Hooves only a little.

## Side to side
Small and tight. Show the shift **at the impact**, when the body moves over the leg that landed; hide the way back. An even, floating
sway looks weightless. Less and less as the animal goes faster: a gallop has almost none.

## Head
- Heavy, held fairly still, reacting to the chest: chest rises, head dips; chest sinks, head drags behind, then bumps.
- Two pivots: base of the neck carries it through space, base of the skull turns it. The neck swings over the front leg that just
  took the weight.
- **Use the tilt** (one ear lower than the other): it is the most forgotten axis and gives weight. Keep the nose's left-right swing
  small or the animal looks unfocused.
- **Predators:** head steady, eyes level, locked on the target. Cows and horses bob more.
- Everybody looks at the face. A head that is too clean gives the animation away: add a late, early or double bounce.

## Flying creatures (owner's notes, 2026-12-23)
- **Changing direction: the head goes first.** Eyes and head turn to the new way about 0.9 s before the body (5 m dragon), then the neck
  from skull to shoulders, then he leans into the turn, the body follows, the tail swings through last. The nose stays level.
- Straight flight: nose, neck, back and tail in one line, chest not pushed out. Loose, not stiff: each wing beat runs through
  the back and out along the tail, later and wider towards the tip. No two beats exactly alike.
- Back skin never stretches into streaks: pin little skin to single joints and let it slide.
- A dragon's neck is not a snake: it coils back and strikes forward, it does not wave from side to side.
- Open mouth: red skin stretched in the corners between the jaws. Hinge at the back of the head, not the middle of the cheek.

## IK on uneven ground
- One IK chain per leg from thigh or upper arm to foot, plus ground height under each foot, plus the pelvis and spine following the
  slope.
- **Front legs bend the wrong way by default:** give each its own bend target so the elbow points back.
- Only one system may turn the body to the slope. Two at once make it shake.

## Order of work
Footfall -> hips and chest height -> hip rotation -> legs with parallel hocks -> compression and shoulder pop -> side to side ->
neck and head -> chest roll, elbows, toes, tail (loose, later than the hips).

- First a rough pass over the whole animal. Then **get hips and chest as good as they can be before polishing any leg**: every later
  change there breaks the legs again, and you go round in circles.
- **A leg looks wrong (elbow pops, uneven shoulder blade, leg too short)? Look at the body first.** Usually the chest is at the wrong
  height or the hips at the wrong angle on that frame. Fix that, then the leg.

## Check before the full render (side, front and back views)
- [ ] hind pair and front pair are never in the same phase; planted feet do not slide
- [ ] hips and chest peak at different times, hips a little more, and neither curve is a clean even wave
- [ ] all three hip axes move, and the tail base lifts on each hind step
- [ ] after each landing the body sinks about 2 frames before it rises
- [ ] thigh and lower hind leg parallel on every frame, in-betweens too
- [ ] shoulder blade pops up while the chest sinks; front leg stiff while it carries
- [ ] feet stomp down, plant under the body, toes open on contact
- [ ] knees, hocks, elbows and wrists all bend the right way
- [ ] head: small tilt, not too clean; a predator's eyes stay level
