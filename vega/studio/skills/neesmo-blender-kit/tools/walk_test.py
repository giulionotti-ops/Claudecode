"""Cheap rig + texture-fit test for a Rigify-rigged quadruped (run inside Blender). No final render.

blender -b --factory-startup -P tools/walk_test.py -- --blend assets/X_rigified.blend --out DIR
    [--cycles 2] [--seconds 4] [--fps 24] [--stride 0.5] [--head=+x] [--no-walk] [--no-fit]
    [--views REFINED_DIR] [--stills]

Makes DIR/rig-walk-test.mp4: a looping four-leg walk on the Rigify controls (foot_ik / hand_ik with a lateral
sequence gait, body bob on `torso`, tail sway, head nod), planted feet (the root travels at the stance speed),
side 3/4 view, Workbench texture view (fast), the lion alone on a plain neutral background (no ground or set), 540x960.
Makes DIR/texture-fit.jpg: front, side, back and 3/4 stills of the textured mesh in the same fast mode.
Prints FOOT lines: the worst stance-foot slide in metres (0 = planted). Temporary frames are deleted.
"""
import bpy, sys, os, math, shutil, tempfile
import numpy as np
from mathutils import Vector, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default=None):
    for i, a in enumerate(argv):
        if a == name and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return default


blend, outdir = opt("--blend"), opt("--out")
CYCLES, SECONDS, FPS = int(opt("--cycles", 2)), float(opt("--seconds", 4)), int(opt("--fps", 24))
STRIDE_ARG = opt("--stride")
W, H = 540, 960
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
rig = bpy.data.objects["Rig"]
mesh = bpy.data.objects["Creature"]
for o in list(bpy.data.objects):
    if o.type == "ARMATURE" and o is not rig:
        o.hide_render = True          # the metarig stays out of the picture
pb = rig.pose.bones
VIEWS = opt("--views")          # a folder of refined front/back/left/right PNGs: swapped in for the paint images
if VIEWS:
    for im in bpy.data.images:
        base = im.name.split(".")[0]
        p = os.path.join(VIEWS, base + ".png")
        if base in ("front", "back", "left", "right") and os.path.exists(p):
            im.unpack(method="USE_ORIGINAL") if im.packed_file else None
            im.filepath, im.source = p, "FILE"
            im.reload()

# ---------------------------------------------------------------- scene: Workbench texture view, grey ground
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_shadows, sh.show_cavity = "STUDIO", "TEXTURE", False, False
sh.show_object_outline = False
sc.display.render_aa = "8"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.fps = FPS
sc.view_settings.view_transform = "Standard"
sc.world = bpy.data.worlds.new("w") if sc.world is None else sc.world
sc.world.color = (0.78, 0.78, 0.80)
sc.render.film_transparent = False

# the owner wants ONLY the lion on a plain neutral background: no ground, set, props or sky

# ---------------------------------------------------------------- helpers
def axis_local(bone, axis_world):
    """A world axis expressed in the bone's own rest frame (pose rotations/locations live there)."""
    m = (rig.matrix_world @ bone.bone.matrix_local).to_3x3()
    return (m.inverted() @ Vector(axis_world)).normalized()


def vec_local(bone, v_world):
    m = (rig.matrix_world @ bone.bone.matrix_local).to_3x3()
    return m.inverted() @ Vector(v_world)


def rot(name, axis_world, angle):
    b = pb[name]
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = Quaternion(axis_local(b, axis_world), angle)
    b.keyframe_insert("rotation_quaternion", frame=cur)


def loc(name, d_world):
    b = pb[name]
    b.location = vec_local(b, d_world)
    b.keyframe_insert("location", frame=cur)


def reset_all():
    for b in pb:
        b.location = (0, 0, 0)
        b.rotation_quaternion = (1, 0, 0, 0)
        b.rotation_euler = (0, 0, 0)
        b.scale = (1, 1, 1)


# which way the head points (world X sign): from the head bone
FWD = Vector((1, 0, 0)) if (rig.matrix_world @ pb["head"].head).x > (rig.matrix_world @ pb["torso"].head).x else Vector((-1, 0, 0))
if opt("--head"):
    FWD = Vector((1, 0, 0)) if opt("--head") == "+x" else Vector((-1, 0, 0))
UP, SIDE = Vector((0, 0, 1)), Vector((0, 1, 0))
bpy.context.view_layer.update()
reset_all()
bpy.context.view_layer.update()
legs = {}
for n in ("foot_ik.L", "foot_ik.R", "hand_ik.L", "hand_ik.R"):
    legs[n] = Vector(rig.matrix_world @ pb[n].head)
length = max(mesh.dimensions[0], mesh.dimensions[1])
stride = float(STRIDE_ARG) if STRIDE_ARG else 0.26 * length
DUTY = 0.6
# lateral sequence: left hind, left fore, right hind, right fore, a quarter cycle apart
PHASE = {"foot_ik.L": 0.0, "hand_ik.L": 0.25, "foot_ik.R": 0.5, "hand_ik.R": 0.75}
lift = 0.07 * length

def foot_path(u):
    """(forward offset, lift) of a foot in the root frame at cycle phase u; stance goes backwards at speed v."""
    u %= 1.0
    if u < DUTY:                                    # stance: foot planted, root moves forward over it
        return stride / 2 - stride * (u / DUTY), 0.0
    s = (u - DUTY) / (1 - DUTY)                     # swing: forward and up
    ease = 0.5 - 0.5 * math.cos(math.pi * s)
    return -stride / 2 + stride * ease, lift * math.sin(math.pi * s)

total = int(round(SECONDS * FPS))
per_cycle = total / CYCLES
cycle_time = per_cycle / FPS
v = stride / (DUTY * cycle_time)                    # m/s the root travels (no slide)

# ---------------------------------------------------------------- walk animation
sc.frame_start, sc.frame_end = 1, total + 1
rig.animation_data_create()
for cur in range(1, total + 2):
    t = (cur - 1)
    u0 = t / per_cycle
    reset_all()
    bpy.context.view_layer.update()
    loc("root", FWD * v * (t / FPS))
    for n, rest in legs.items():
        fx, fz = foot_path(u0 + PHASE[n])
        loc(n, FWD * fx + UP * fz)
    ph = 2 * math.pi * u0
    bob = 0.012 * length * math.cos(2 * ph + 0.6)          # one bounce per footfall
    sway = 0.008 * length * math.sin(ph)
    loc("torso", UP * bob + SIDE * sway)
    rot("chest", UP, math.radians(2.5) * math.sin(ph))
    rot("hips", UP, -math.radians(2.0) * math.sin(ph))
    rot("neck", SIDE, math.radians(3.0) * math.sin(2 * ph + 1.0))
    rot("head", SIDE, math.radians(4.0) * math.sin(2 * ph + 1.6))
    for i, tn in enumerate(("tail.001", "tail.002", "tail.003", "tail.004")):
        if tn in pb:
            rot(tn, UP, math.radians(6.0) * math.sin(ph - 0.7 * i))
if rig.animation_data and rig.animation_data.action:
    for fc in rig.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR" if "root" in fc.data_path else "BEZIER"

# stance-foot slide check: world x of each foot while in stance should follow the ground (no travel)
worst = 0.0
for n in legs:
    prev = None
    for cur in range(1, total + 2):
        sc.frame_set(cur)
        u = (((cur - 1) / per_cycle) + PHASE[n]) % 1.0
        p = (rig.matrix_world @ pb[n].head)
        if u < DUTY - 0.02 and prev is not None and prev[0] < DUTY - 0.02:
            worst = max(worst, abs((p - prev[1]).dot(FWD)))      # per-frame travel of a planted foot
        prev = (u, p)
print(f"FOOT worst per-frame drift of a stance foot: {worst * 1000:.1f} mm (stride {stride:.2f} m, speed {v:.2f} m/s)")

# ---------------------------------------------------------------- camera and a travelling target
cam_data = bpy.data.cameras.new("cam")
cam_data.lens, cam_data.sensor_fit, cam_data.sensor_width = 50, "HORIZONTAL", 36
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
tgt = bpy.data.objects.new("tgt", None)
sc.collection.objects.link(tgt)
cons = cam.constraints.new("TRACK_TO")
cons.target, cons.track_axis, cons.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
bbox_h = mesh.dimensions[2]
centre = Vector((0, 0, bbox_h * 0.45))


def place_cam(az_deg, dist, elev=0.18, travelling=False):
    """Camera at azimuth az (0 = looking at the creature's left side, 90 = from in front) around the target."""
    a = math.radians(az_deg)
    f, s = FWD, Vector((0, 1, 0)) * -1  # s = creature's left side direction seen from the camera
    d = (s * math.cos(a) + f * math.sin(a)) * dist
    cam.location = centre + d + UP * dist * elev
    cam.parent = tgt if travelling else None
    if travelling:
        cam.location = d + UP * dist * elev
    bpy.context.view_layer.update()


if "--no-walk" not in argv:
    sc.frame_set(1)
    tgt.location = centre
    for cur in range(1, total + 2):
        tgt.location = centre + FWD * v * ((cur - 1) / FPS)
        tgt.keyframe_insert("location", frame=cur)
    for fc in tgt.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    # the camera sits off the travelling target, side 3/4 (a little in front of the beam)
    a = math.radians(55)
    off = (Vector((0, -1, 0)) * math.cos(a) + FWD * math.sin(a)) * (length * 1.75)
    cam.parent = tgt
    cam.location = off + UP * length * 0.22
    cam.matrix_parent_inverse.identity()
    if "--stills" in argv:           # two posed stills of the rigged lion mid-stride (PNG, same fast view)
        sc.render.image_settings.file_format = "PNG"
        for k, fr in enumerate((1, int(per_cycle * 0.3) + 1)):
            sc.frame_set(fr)
            sc.render.filepath = os.path.join(outdir, f"rigged_still_{k + 1}.png")
            bpy.ops.render.render(write_still=True)
            print("WROTE", sc.render.filepath)
    sc.frame_start, sc.frame_end = 1, total
    sc.render.image_settings.file_format = "FFMPEG"
    sc.render.ffmpeg.format, sc.render.ffmpeg.codec = "MPEG4", "H264"
    sc.render.ffmpeg.constant_rate_factor = "MEDIUM"
    sc.render.filepath = os.path.join(outdir, "rig-walk-test.mp4")
    bpy.ops.render.render(animation=True)
    print("WROTE", sc.render.filepath)

# ---------------------------------------------------------------- texture-fit stills (rest pose, turntable)
if "--no-fit" not in argv:
    rig.animation_data_clear()
    reset_all()
    bpy.context.view_layer.update()
    tgt.animation_data_clear()
    tgt.location = centre
    cam.parent = None
    cam.matrix_parent_inverse.identity()
    sc.render.image_settings.file_format = "PNG"
    tmp = tempfile.mkdtemp(prefix="fit_")
    frames = []
    for label, az, elev, dist in (("front", 90, 0.10, 2.4), ("side", 0, 0.10, 2.8), ("back", 270, 0.10, 2.4), ("three-quarter", 40, 0.25, 2.6)):
        a = math.radians(az)
        d = (Vector((0, -1, 0)) * math.cos(a) + FWD * math.sin(a)) * (length * dist)
        cam.location = centre + d + UP * length * dist * elev
        sc.frame_set(1)
        p = os.path.join(tmp, label + ".png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        frames.append(p)
    imgs = []
    for p in frames:
        im = bpy.data.images.load(p)
        arr = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
        imgs.append(arr)
    sheet = np.concatenate(imgs, axis=1)
    out = bpy.data.images.new("fit", sheet.shape[1], sheet.shape[0])
    out.pixels[:] = sheet.ravel()
    out.filepath_raw = os.path.join(outdir, "texture-fit.jpg")
    out.file_format = "JPEG"
    out.save()
    shutil.rmtree(tmp, ignore_errors=True)
    print("WROTE", out.filepath_raw)
