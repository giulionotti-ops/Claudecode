"""Blockout of "The Thing in the Woods" (owner example script 1): camera, layout, scale and timing only.

    blender -b -P woods_blockout.py -- --out /tmp/woods/blockout [--fps 12]

Low-poly stand-ins (boxes and cylinders), Workbench render, one camera per SHOT cut at the script's exact times,
shot name burnt into the frame. This is the reference a video model copies (camera path + blocking); the look
comes later from anchors and the prompt (see neesmo-director/references/blender-reference.md).
World: the road runs along +Y. The man walks up +Y; his right is +X. 1 unit = 1 metre.
"""
import math
import random
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
A = {A[i].lstrip("-"): A[i + 1] for i in range(0, len(A) - 1, 2)}
OUT = Path(A.get("out", "/tmp/woods/blockout"))
FPS = int(A.get("fps", 12))
F = lambda t: int(round(t * FPS)) + 1

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "OBJECT"
sc.display.shading.show_shadows = True
sc.display.shading.show_cavity = True
sc.render.resolution_x, sc.render.resolution_y = int(A.get("w", 540)), int(A.get("h", 960))
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, F(60) - 1
sc.world = bpy.data.worlds.new("w")
sc.world.color = (0.55, 0.6, 0.62)
sc.display.shading.background_type = "WORLD"
sc.render.use_stamp = True
for k in ("date", "time", "render_time", "frame", "scene", "memory", "lens", "filename", "hostname", "camera"):
    setattr(sc.render, f"use_stamp_{k}", False)
sc.render.use_stamp_marker = True
sc.render.use_stamp_frame_range = False
sc.render.stamp_font_size = 22


def mat(col):
    return col + (1,) if len(col) == 3 else col


def box(name, size, loc, col=(0.8, 0.8, 0.8), rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=[math.radians(r) for r in rot])
    o = bpy.context.object
    o.name, o.scale, o.color = name, size, mat(col)
    if parent:
        o.parent = parent
    return o


def cyl(name, r, h, loc, col=(0.8, 0.8, 0.8), rot=(0, 0, 0), verts=8, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc,
                                        rotation=[math.radians(x) for x in rot])
    o = bpy.context.object
    o.name, o.color = name, mat(col)
    if parent:
        o.parent = parent
    return o


def ball(name, r, loc, col, parent=None, sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.object
    o.name, o.color = name, mat(col)
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    sc.collection.objects.link(o)
    o.location = loc
    return o


def key(o, t, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert("location", frame=F(t))
    if rot is not None:
        o.rotation_euler = [math.radians(r) for r in rot]
        o.keyframe_insert("rotation_euler", frame=F(t))
    if scale is not None:
        o.scale = (scale,) * 3
        o.keyframe_insert("scale", frame=F(t))


HOLDS = []


def hold(o, t):
    """Step change after the key at t (applied at the end: new keys copy their neighbour's interpolation)."""
    HOLDS.append((o, t))


def apply_holds(linear_cams=("S02",)):
    """People and props move at constant speed (walks, not eases); cameras ease, except tracking shots."""
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action and (o.type != "CAMERA" or o.name in linear_cams):
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
    for o, t in HOLDS:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - F(t)) < 0.5:
                    kp.interpolation = "CONSTANT"


# ---------------- SET (scene 01-04, one forest, built once) ----------------
GREEN, BARK, ASPH = (0.35, 0.45, 0.33), (0.36, 0.3, 0.25), (0.42, 0.43, 0.44)
box("ground", (200, 200, 0.1), (0, 50, -0.05), (0.3, 0.36, 0.27))
box("road", (6.5, 140, 0.02), (0, 50, 0.0), ASPH)
for y in range(-8, 110, 6):                                      # centre line, faded
    box(f"line{y}", (0.12, 2.5, 0.01), (0, y, 0.02), (0.6, 0.6, 0.55))
for i, (x, y, r) in enumerate([(1.8, 6, 0.6), (-1.2, 11, 0.4), (2.2, 17, 0.8), (-2, 24, 0.5), (0.6, 30, 0.7)]):
    box(f"puddle{i}", (r * 2, r * 1.4, 0.005), (x, y, 0.025), (0.62, 0.66, 0.7))   # puddles reflect the sky

car = empty("car", (-4.6, 16, 0))                                # overturned on the left, roof down
box("car_body", (1.8, 4.4, 0.9), (0, 0, 0.75), (0.48, 0.3, 0.2), parent=car)
box("car_cabin", (1.6, 2.4, 0.6), (0, -0.2, 0.15), (0.45, 0.28, 0.2), parent=car)
box("car_moss", (1.7, 2.3, 0.08), (0, -0.2, -0.13), GREEN, parent=car)
for wx in (-0.85, 0.85):
    for wy in (-1.4, 1.4):
        cyl("wheel", 0.36, 0.25, (wx, wy, 1.3), (0.12, 0.12, 0.12), rot=(0, 90, 0), parent=car)
car.rotation_euler = (0, 0, math.radians(12))

random.seed(7)
for i in range(170):                                             # dense trees, kept off the road and off the set
    side = random.choice((-1, 1))
    x = side * random.uniform(4.2, 45)
    y = random.uniform(-15, 120)
    if 10 < x < 22 and 26 < y < 40:                              # clearing where the woman stands
        continue
    if abs(x) < 4.2:
        continue
    ax, ay, bx, by = 0.4, 13.0, 15.0, 33.5                       # keep the man's line of sight to the woman clear
    u = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
    if math.hypot(x - ax - u * (bx - ax), y - ay - u * (by - ay)) < 3.0:
        continue
    r, h = random.uniform(0.3, 0.9), random.uniform(16, 26)
    cyl(f"tree{i}", r, h, (x, y, h / 2), BARK, verts=6)
    ball(f"crown{i}", random.uniform(3.5, 6), (x - side * 1.5, y, h - 1), GREEN)   # crowns lean over the road
for x, y in ((11, 31), (19, 31)):                                # the two big trees framing the woman
    cyl("frame_tree", 1.1, 24, (x, y, 12), BARK, verts=8)

# fog: a few big transparent-looking pale slabs between tree rows (blockout cue only)
for y in (35, 55, 75):
    box(f"fogcard{y}", (90, 0.05, 2.5), (0, y, 1.2), (0.7, 0.74, 0.74))
# light strip behind the woman (opening in the canopy)
box("daylight_strip", (2.2, 0.1, 12), (15, 34.5, 6), (0.95, 0.95, 0.9))

# ---------------- PEOPLE (block stand-ins, real heights) ----------------
SKIN, JACKET = (0.75, 0.6, 0.5), (0.42, 0.3, 0.18)


def person(name, h=1.8, body=JACKET, legs=(0.2, 0.2, 0.22)):
    root = empty(name)
    box(f"{name}_legs", (0.36, 0.22, h * 0.47), (0, 0, h * 0.235), legs, parent=root)
    box(f"{name}_torso", (0.48, 0.28, h * 0.33), (0, 0, h * 0.63), body, parent=root)
    head = empty(f"{name}_neck", (0, 0, h * 0.82))
    head.parent = root
    ball(f"{name}_head", h * 0.068, (0, 0, h * 0.075), SKIN, parent=head)
    for ex in (-0.035, 0.035):                                   # eyes, so you can read where a head looks
        ball(f"{name}_eye", 0.016, (ex, h * 0.062, h * 0.085), (0.05, 0.05, 0.05), parent=head)
    return root, head


man, man_head = person("man")
box("backpack", (0.4, 0.22, 0.5), (0, -0.25, 1.15), (0.3, 0.32, 0.22), parent=man)
rifle = empty("rifle", (0.28, 0.1, 1.05))
rifle.parent = man
box("rifle_stock", (0.06, 0.35, 0.1), (0, -0.15, 0), (0.45, 0.3, 0.15), parent=rifle)
box("rifle_barrel", (0.04, 0.8, 0.04), (0, 0.4, 0.03), (0.1, 0.1, 0.1), parent=rifle)
hand = box("hand_on_grip", (0.09, 0.11, 0.08), (0, -0.02, -0.05), SKIN, parent=rifle)

woman, woman_head = person("woman", h=1.65, body=(0.68, 0.66, 0.62), legs=(0.66, 0.64, 0.6))
box("woman_hair", (0.24, 0.12, 0.5), (0, 0.05, -0.15), (0.08, 0.06, 0.05), parent=woman_head)
woman.location = (15, 33.5, 0)
woman.rotation_euler = (0, 0, 0)                                 # back to the man (she faces +Y, away)

creature, creature_head = person("creature", h=1.78, body=(0.3, 0.33, 0.25), legs=(0.25, 0.27, 0.2))
ball("fungus_cap", 0.2, (0.02, 0.05, 0.12), (0.85, 0.78, 0.55), parent=creature_head)
ball("fungus_jaw", 0.1, (0.05, 0.1, -0.05), (0.5, 0.3, 0.25), parent=creature_head)
creature.rotation_euler = (0, 0, math.radians(8))                # faces the man's back (+Y), slightly turned

flash = bpy.data.lights.new("muzzle", "POINT")                   # Workbench ignores lights: a white card stands in
flash_card = box("MUZZLE_FLASH", (0.7, 0.7, 0.7), (0.55, 13.3, 1.2), (1, 0.95, 0.7))

# ---------------- ACTION (times from the script) ----------------
Y0, YSTOP, YSTEP = 3.0, 13.0, 13.6
key(man, 0, loc=(0.4, -30, 0))                                   # off screen in shot 1
key(man, 4 - 1 / FPS, loc=(0.4, -30, 0)); hold(man, 4 - 1 / FPS)
key(man, 4.0, loc=(0.4, Y0, 0))                                  # S2: enters, walks slowly (~1.4 m/s)
key(man, 10.5, loc=(0.4, YSTOP, 0))                              # S2: suddenly stops
key(man, 25.0, loc=(0.4, YSTOP, 0))
key(man, 25.6, loc=(0.4, YSTEP, 0))                              # S5: one step forward
key(man_head, 0, rot=(0, 0, 0)); key(man_head, 10.8, rot=(0, 0, 0))
key(man_head, 11.4, rot=(0, 0, -20))                             # S2: head turns slightly right
key(man_head, 44.5, rot=(0, 0, -20)); key(man_head, 46.5, rot=(0, 0, -45))   # S8: eyes/head toward the creature
key(rifle, 0, rot=(0, 0, 0)); key(rifle, 13.0, rot=(0, 0, 0))
key(rifle, 15.5, loc=(0.22, 0.15, 1.38), rot=(-5, 0, 0))         # S3: slowly raises the rifle
key(woman_head, 0, rot=(0, 0, 0)); key(woman_head, 20.8, rot=(0, 0, 0))
key(woman_head, 21.3, rot=(0, 0, 15))                            # S4 00:21: head 15 degrees left, body still

key(creature, 0, loc=(0.75, -40, 0)); key(creature, 25 - 1 / FPS, loc=(0.75, -40, 0)); hold(creature, 25 - 1 / FPS)
key(creature, 25.0, loc=(0.75, YSTEP - 0.8, 0))                  # S5 00:25: it is there, < 1 m behind his right shoulder
key(creature, 47.9, loc=(0.75, YSTEP - 0.8, 0))
key(creature, 48.4, loc=(0.6, YSTEP - 0.35, 0))                  # S8: head jerks forward
key(creature, 50.0, loc=(0.4, YSTEP + 0.1, 0))                   # S9: lunge / collision
key(creature_head, 0, rot=(0, 0, 0)); key(creature_head, 34.0, rot=(0, 0, 0))
key(creature_head, 36.5, rot=(0, 18, 0))                         # S7: slowly tilts its head (no jump)
key(creature_head, 47.9, rot=(0, 18, 0)); key(creature_head, 48.2, rot=(-25, 0, 0))
key(man, 50.0, loc=(0.4, YSTEP, 0), rot=(0, 0, 0))
key(man, 51.5, loc=(0.6, YSTEP + 0.9, 0.15), rot=(-80, 0, 10))   # S9: knocked down
key(man, 57.5, loc=(0.6, YSTEP + 0.9, 0.15), rot=(-80, 0, 10))
key(creature, 0, rot=(0, 0, 8)); key(creature, 50.0, rot=(0, 0, 8))      # upright until the lunge
key(creature, 51.5, loc=(0.5, YSTEP + 0.6, 0), rot=(-35, 0, 8))  # S10: on top of him
key(creature, 57.5, loc=(0.5, YSTEP + 0.6, 0), rot=(-35, 0, 8))
key(creature, 58.4, loc=(1.45, YSTEP + 1.2, -1.3), rot=(-30, 0, 0))     # S11: crouches, face 0.6 m from the lens
key(flash_card, 0, scale=0.0); key(flash_card, 51 - 1 / FPS, scale=0.0); hold(flash_card, 51 - 1 / FPS)
key(flash_card, 51.0, scale=1.0); hold(flash_card, 51.0)
key(flash_card, 51.1, scale=0.0); hold(flash_card, 51.1)         # one frame of muzzle flash at 00:51

# ---------------- CAMERAS: one per SHOT, cut by markers ----------------
SHOTS = []


def shot(n, name, t0, t1, lens, keys, shake=0.0, roll=0.0):
    c = bpy.data.objects.new(f"S{n:02d}", bpy.data.cameras.new(f"S{n:02d}"))
    sc.collection.objects.link(c)
    c.data.lens = lens
    for t, loc, look, *ln in keys:
        c.location = loc
        d = Vector(look) - Vector(loc)
        q = d.to_track_quat("-Z", "Y")
        e = q.to_euler()
        e.rotate_axis("Z", math.radians(roll))
        c.rotation_euler = e
        c.keyframe_insert("location", frame=F(t))
        c.keyframe_insert("rotation_euler", frame=F(t))
        if ln:
            c.data.lens = ln[0]
            c.data.keyframe_insert("lens", frame=F(t))
    if shake:
        for fc in c.animation_data.action.fcurves:
            m = fc.modifiers.new("NOISE")
            m.scale, m.strength = 3 + fc.array_index, shake if fc.data_path == "location" else shake * 0.6
    m = sc.timeline_markers.new(f"SHOT {n} - {name} ({t0:05.2f}-{t1:05.2f})", frame=F(t0))
    m.camera = c
    SHOTS.append(c)


MAN_EYE = lambda y=YSTOP: (0.4, y + 0.1, 1.63)
shot(1, "EXTREME WIDE, 3 m, slow dolly", 0, 4, 24,
     [(0, (0.3, -8, 3), (0, 60, 2.2)), (4, (0.3, -7.2, 3), (0, 60, 2.2))])
shot(2, "MEDIUM REAR TRACK, 2 m behind, handheld", 4, 12, 35,
     [(4, (0.55, Y0 - 3.5, 1.6), (0.4, Y0 + 6, 1.4)), (10.5, (0.55, YSTOP - 2.0, 1.6), (0.4, YSTOP + 6, 1.4)),
      (12, (0.55, YSTOP - 1.9, 1.6), (0.4, YSTOP + 6, 1.4))], shake=0.015)
shot(3, "CLOSE-UP, LEFT PROFILE, 85 mm", 12, 17, 85,
     [(12, (-1.3, YSTOP + 0.05, 1.68), MAN_EYE()), (17, (-1.2, YSTOP + 0.15, 1.66), MAN_EYE())])
shot(4, "MAN'S POV, slow zoom on the woman 25 m", 17, 22, 40,
     [(17, (0.45, YSTOP + 0.1, 1.7), (15, 33.5, 1.2), 40), (22, (0.45, YSTOP + 0.1, 1.7), (15, 33.5, 1.2), 135)])
shot(5, "EXTREME CLOSE-UP, HAND ON GRIP", 22, 27, 70,          # from his right, behind the grip
     [(22, (1.1, YSTOP - 0.05, 1.38), (0.62, YSTOP + 0.13, 1.33)),
      (27, (1.1, YSTEP - 0.05, 1.38), (0.62, YSTEP + 0.13, 1.33))])
shot(6, "EXTREME CLOSE-UP, EYES", 27, 31, 135,
     [(27, (0.4, YSTEP + 1.3, 1.69), MAN_EYE(YSTEP)), (31, (0.4, YSTEP + 1.25, 1.69), MAN_EYE(YSTEP))])
# S7: slow 180 orbit from his left profile, round the front, to the right where the creature stands behind him.
orbit = []
for i in range(8):
    t = 31 + i
    a = math.radians(180 - 180 * (i / 7) ** 1.3)                 # 180 deg (left) -> 0 deg (right), easing
    orbit.append((t, (0.4 + 1.7 * math.cos(a) + 0.2, YSTEP + 1.7 * math.sin(a) * 0.9 + 0.1, 1.62),
                  (0.6, YSTEP - 0.4, 1.62)))
orbit[-1] = (38, (2.8, YSTEP - 0.2, 1.62), (0.6, YSTEP - 0.4, 1.6))      # ends on his right: him + it behind him
orbit.append((45, (2.6, YSTEP - 0.2, 1.62), (0.6, YSTEP - 0.4, 1.6)))   # 38-45: hold, tiny push in
shot(7, "SLOW 180 ORBIT - THE REVEAL (hero) + hold", 31, 45, 35, orbit)
shot(8, "MEDIUM CLOSE-UP, terror", 45, 49, 65,
     [(45, (0.2, YSTEP + 1.6, 1.62), (0.55, YSTEP - 0.2, 1.62)), (49, (0.2, YSTEP + 1.5, 1.62), (0.55, YSTEP - 0.2, 1.62))])
shot(9, "EXTREME HANDHELD - lunge, muzzle flash 00:51, camera falls", 49, 54, 24,
     [(49, (1.2, YSTEP + 1.3, 1.5), (0.5, YSTEP, 1.4)), (51.5, (1.0, YSTEP + 1.6, 1.2), (0.5, YSTEP + 0.5, 0.6)),
      (53.0, (1.3, YSTEP + 2.4, 0.12), (0.5, YSTEP + 0.5, 0.3))], shake=0.08)
shot(10, "GROUND-LEVEL POV, camera on its side", 54, 58, 24,
     [(54, (1.5, YSTEP + 2.6, 0.1), (0.4, YSTEP + 0.6, 0.35)), (58, (1.5, YSTEP + 2.6, 0.1), (0.4, YSTEP + 0.6, 0.35))],
     roll=90)
shot(11, "FINAL IMAGE - face in the lens", 58, 60, 24,
     [(58, (1.5, YSTEP + 2.6, 0.1), (0.4, YSTEP + 0.6, 0.35)), (60, (1.5, YSTEP + 2.6, 0.1), (0.4, YSTEP + 0.6, 0.35))],
     roll=90)

sc.camera = SHOTS[0]
apply_holds()

OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT.parent / "woods_blockout.blend"))
if "still" in A:
    sc.frame_set(F(float(A["still"])))
    sc.render.filepath = str(OUT) + f"_{A['still']}.png"
    bpy.ops.render.render(write_still=True)
    sys.exit(0)
sc.render.filepath = str(OUT) + "/"
sc.render.image_settings.file_format = "PNG"
bpy.ops.render.render(animation=True)
BLACK = [(F(12) - 4, F(12) - 2), (F(60) - 4, F(60) - 2)]         # "Cut to black for three frames" + final hard black
vf = "drawbox=c=black:t=fill:enable='" + "+".join(f"between(n,{a},{b})" for a, b in BLACK) + "'"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(OUT / "%04d.png"),
                "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(OUT) + ".mp4"], check=True)
print("BLOCKOUT_DONE", str(OUT) + ".mp4")
