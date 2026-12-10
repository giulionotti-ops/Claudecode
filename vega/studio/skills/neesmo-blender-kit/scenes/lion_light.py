"""The Last Lantern: a stone guardian lion wakes, roars and relights a temple courtyard.

Builds a refined, rigged creature from the imported Shishi guardian lion GLB:
  * merges the primitive body parts into one watertight mesh (voxel remesh + smoothing)
  * keeps the carved, curled mane (the traditional Chinese guardian-lion look) and adds
    flowing hair strands over it, short golden-brown fur over the body
  * PBR materials, emerald eyes, ivory fangs and claws; a stone <-> fur "awaken" mask
  * a quadruped armature: spine, neck, head, 4 legs with foot IK, 7-bone tail,
    face controls (jaw, brows, ears, muzzle snarl, eye look-at target)
  * a 16 s story on a procedural temple courtyard at night, subtitled

Run:
  blender -b --factory-startup -P lion.py -- --glb lion.glb --out OUT [--preset draft|final]
          [--frames 1,120] [--seconds 16] [--save-blend] [--no-fur] [--keep-frames]
"""
import argparse, math, os, random, shutil, sys
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--glb", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--preset", choices=["draft", "final"], default="final")
ap.add_argument("--seconds", type=float, default=16.0)
ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--frames", default="")
ap.add_argument("--save-blend", action="store_true")
ap.add_argument("--no-fur", action="store_true")
ap.add_argument("--keep-frames", action="store_true")
A = ap.parse_args(argv)
OUT = os.path.abspath(A.out)
os.makedirs(OUT, exist_ok=True)
random.seed(3)
W, H, SAMPLES = {"draft": (360, 640, 8), "final": (720, 1280, 32)}[A.preset]
N = round(A.seconds * A.fps)
FONT_UI = next((p for p in ("/System/Library/Fonts/SFNS.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if os.path.exists(p)), "")  # macOS, then Noto (Linux)


def T(sec):  # seconds -> frame
    return 1 + round(sec * A.fps)


def setattr_safe(obj, name, value):
    if hasattr(obj, name):
        try:
            setattr(obj, name, value)
        except Exception:
            pass


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
vl = bpy.context.view_layer
sc.frame_start, sc.frame_end = 1, N
sc.render.fps = A.fps

# ================================================================ import + stand it up
bpy.ops.import_scene.gltf(filepath=os.path.abspath(A.glb))
def _avg(prefix, axis):
    vs = [(o.matrix_world @ v.co)[axis] for o in sc.objects if o.type == "MESH" and o.name.startswith(prefix) for v in o.data.vertices]
    return sum(vs) / max(len(vs), 1)


# some exports have "up" along -Y, others already +Z: stand it up only if the head is not above the paws
Z_UP = _avg("head", 2) - _avg("paw", 2) > 0.5
R = Matrix.Identity(4) if Z_UP else Matrix.Rotation(-math.pi / 2, 4, "X")
parts = {}
for ob in list(sc.objects):
    if ob.type != "MESH":
        continue
    ob.data = ob.data.copy()
    mw = ob.matrix_world.copy()
    ob.parent = None
    ob.data.transform(R @ mw)
    ob.matrix_world = Matrix.Identity(4)
    parts[ob.name] = ob
for ob in list(sc.objects):
    if ob.type == "EMPTY":
        bpy.data.objects.remove(ob)
PLINTH_H = 1.2
zmin = min((v.co.z for ob in parts.values() for v in ob.data.vertices))
for ob in parts.values():
    ob.data.transform(Matrix.Translation((0, 0, PLINTH_H - zmin)))


def center(name):
    ob = parts[name]
    vs = [v.co for v in ob.data.vertices]
    lo = Vector(map(min, *[(v.x, v.y, v.z) for v in vs])) if False else Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return (lo + hi) / 2, lo, hi


def find(prefix):
    return sorted(n for n in parts if n.startswith(prefix))


RIGID_PREFIX = ("eye", "pupil", "fang", "whisker", "claw", "mane_curl", "mane_lock", "jaw",
                "tail_lock", "tassel", "anklet", "bell", "collar", "chest_")
body_names = [n for n in parts if not n.startswith(RIGID_PREFIX)]

# ================================================================ merge the body: join -> voxel remesh -> smooth
def join(names, new_name):
    obs = [parts[n] for n in names]
    for o in sc.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    vl.objects.active = obs[0]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    obs[0].name = new_name
    for n in names[1:]:
        parts.pop(n, None)
    parts.pop(names[0], None)
    parts[new_name] = obs[0]
    return obs[0]


def bake_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


# keep reference positions before joining
REF = {n: center(n)[0] for n in parts}
REF_BOX = {n: center(n)[1:] for n in parts}

body = join(body_names, "Lion_Body")
m = body.modifiers.new("Remesh", "REMESH")
m.mode, m.voxel_size, m.adaptivity = "VOXEL", 0.035 if A.preset == "final" else 0.05, 0.0
sm = body.modifiers.new("Smooth", "CORRECTIVE_SMOOTH")
sm.factor, sm.iterations, sm.smooth_type = 0.6, 12, "SIMPLE"
setattr_safe(sm, "use_only_smooth", True)
bake_modifiers(body)
lap = body.modifiers.new("Laplace", "LAPLACIANSMOOTH")
lap.iterations, lap.lambda_factor = 3, 0.6
bake_modifiers(body)
for p in body.data.polygons:
    p.use_smooth = True

mane = join(find("mane_curl") or find("mane_lock"), "Lion_ManeCurls")
for p in mane.data.polygons:
    p.use_smooth = True
mane.modifiers.new("Subsurf", "SUBSURF").levels = 1
for n in list(parts):
    for p in parts[n].data.polygons:
        p.use_smooth = True

# ================================================================ awaken controls (shared node group)
CTRL = ["awaken", "eyes", "glow"]
G = bpy.data.node_groups.new("WAKE", "ShaderNodeTree")
for k in CTRL:
    G.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat")
go = G.nodes.new("NodeGroupOutput")
for k in CTRL:
    v = G.nodes.new("ShaderNodeValue")
    v.name = k
    G.links.new(v.outputs[0], go.inputs[k])


def gkey(name, pts):
    s = G.nodes[name].outputs[0]
    for t, val in pts:
        s.default_value = val
        s.keyframe_insert("default_value", frame=T(t))


# story timing (seconds)
B1, B2, B3, B4, B5 = 0.0, 3.0, 6.0, 10.0, 13.0
gkey("awaken", [(B3 + 0.6, 0.0), (B3 + 3.6, 1.0)])
gkey("eyes", [(B3 - 0.2, 0.0), (B3 + 0.4, 1.0), (B4 + 0.3, 1.0), (B4 + 0.6, 1.6), (B5, 1.0)])
gkey("glow", [(B3 + 0.4, 0.0), (B3 + 1.0, 1.0), (B3 + 3.6, 1.0), (B3 + 4.2, 0.0)])

# ================================================================ shader helpers
def node(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def link(nt, a, b):
    nt.links.new(a, b)


def ctrl(nt, name):
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = G
    return g.outputs[name]


def ramp(nt, fac, stops):
    r = node(nt, "ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        el.new(pos).color = (*col, 1)
    link(nt, fac, r.inputs[0])
    return r.outputs[0]


X_FRONT, X_BACK = 2.3, -2.0   # nose ... tail tip, world X


def wake_mask(nt):
    """1 where the creature is alive. A ragged front sweeps from the nose to the tail."""
    geo = node(nt, "ShaderNodeNewGeometry")
    sep = node(nt, "ShaderNodeSeparateXYZ")
    link(nt, geo.outputs["Position"], sep.inputs[0])
    n = node(nt, "ShaderNodeTexNoise", Scale=2.5, Detail=6.0)
    link(nt, geo.outputs["Position"], n.inputs["Vector"])
    nx = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    link(nt, n.outputs["Fac"], nx.inputs[0])
    nx.inputs[1].default_value = 0.7
    link(nt, sep.outputs["X"], nx.inputs[2])
    edge = node(nt, "ShaderNodeMapRange")
    link(nt, ctrl(nt, "awaken"), edge.inputs[0])
    edge.inputs[3].default_value, edge.inputs[4].default_value = X_FRONT + 0.8, X_BACK - 0.6
    d = node(nt, "ShaderNodeMath", operation="SUBTRACT")
    link(nt, nx.outputs[0], d.inputs[0])
    link(nt, edge.outputs[0], d.inputs[1])
    alive = node(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
    link(nt, d.outputs[0], alive.inputs[0])
    alive.inputs[1].default_value, alive.inputs[2].default_value = -0.04, 0.04
    band = node(nt, "ShaderNodeMath", operation="ABSOLUTE")
    link(nt, d.outputs[0], band.inputs[0])
    crack = node(nt, "ShaderNodeMapRange")
    link(nt, band.outputs[0], crack.inputs[0])
    crack.inputs[1].default_value, crack.inputs[2].default_value = 0.0, 0.09
    crack.inputs[3].default_value, crack.inputs[4].default_value = 1.0, 0.0
    cg = node(nt, "ShaderNodeMath", operation="MULTIPLY")
    link(nt, crack.outputs[0], cg.inputs[0])
    link(nt, ctrl(nt, "glow"), cg.inputs[1])
    return alive.outputs[0], cg.outputs[0]


def stone(nt):
    geo = node(nt, "ShaderNodeNewGeometry")
    n = node(nt, "ShaderNodeTexNoise", Scale=9.0, Detail=10.0, Roughness=0.7)
    link(nt, geo.outputs["Position"], n.inputs["Vector"])
    v = node(nt, "ShaderNodeTexVoronoi", Scale=16.0, feature="DISTANCE_TO_EDGE")
    link(nt, geo.outputs["Position"], v.inputs["Vector"])
    col = ramp(nt, n.outputs["Fac"], [(0.3, (0.30, 0.30, 0.29)), (0.55, (0.48, 0.47, 0.45)), (0.75, (0.62, 0.61, 0.58))])
    cracks = ramp(nt, v.outputs["Distance"], [(0.0, (0.55, 0.55, 0.55)), (0.03, (1, 1, 1))])
    mul = node(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mul.inputs["Factor"].default_value = 1.0
    link(nt, col, mul.inputs[6])
    link(nt, cracks, mul.inputs[7])
    bump = node(nt, "ShaderNodeBump", Strength=0.5)
    link(nt, n.outputs["Fac"], bump.inputs["Height"])
    p = node(nt, "ShaderNodeBsdfPrincipled")
    link(nt, mul.outputs[2], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.85
    link(nt, bump.outputs[0], p.inputs["Normal"])
    return p.outputs[0]


def living_material(name, alive_shader, hair=False, crack_color=(1.0, 0.55, 0.15)):
    """mix(stone, alive) by the wake mask, plus a glowing crack line at the front."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = node(nt, "ShaderNodeOutputMaterial")
    alive, crack = wake_mask(nt)
    live = alive_shader(nt)
    base = node(nt, "ShaderNodeBsdfTransparent").outputs[0] if hair else stone(nt)
    mix = node(nt, "ShaderNodeMixShader")
    link(nt, alive, mix.inputs[0])
    link(nt, base, mix.inputs[1])
    link(nt, live, mix.inputs[2])
    em = node(nt, "ShaderNodeEmission", Strength=6.0)
    em.inputs["Color"].default_value = (*crack_color, 1)
    add = node(nt, "ShaderNodeAddShader")
    emm = node(nt, "ShaderNodeMixShader")
    link(nt, crack, emm.inputs[0])
    link(nt, node(nt, "ShaderNodeEmission", Strength=0.0).outputs[0], emm.inputs[1])
    link(nt, em.outputs[0], emm.inputs[2])
    link(nt, mix.outputs[0], add.inputs[0])
    link(nt, emm.outputs[0], add.inputs[1])
    link(nt, add.outputs[0], out.inputs["Surface"])
    setattr_safe(m, "surface_render_method", "DITHERED")
    return m


def fur_colour(nt, dark=(0.30, 0.14, 0.04), mid=(0.62, 0.36, 0.11), light=(0.86, 0.65, 0.33)):
    geo = node(nt, "ShaderNodeNewGeometry")
    sep = node(nt, "ShaderNodeSeparateXYZ")
    link(nt, geo.outputs["Position"], sep.inputs[0])
    # darker along the back, lighter on the belly and legs
    zr = node(nt, "ShaderNodeMapRange")
    link(nt, sep.outputs["Z"], zr.inputs[0])
    zr.inputs[1].default_value, zr.inputs[2].default_value = PLINTH_H + 0.3, PLINTH_H + 2.4
    n = node(nt, "ShaderNodeTexNoise", Scale=4.0, Detail=8.0)
    link(nt, geo.outputs["Position"], n.inputs["Vector"])
    mixf = node(nt, "ShaderNodeMath", operation="MULTIPLY_ADD")
    link(nt, n.outputs["Fac"], mixf.inputs[0])
    mixf.inputs[1].default_value = 0.35
    link(nt, zr.outputs[0], mixf.inputs[2])
    return ramp(nt, mixf.outputs[0], [(0.15, light), (0.55, mid), (1.05, dark)])


def fur_skin(nt):
    col = fur_colour(nt)
    geo = node(nt, "ShaderNodeNewGeometry")
    streak = node(nt, "ShaderNodeTexWave", Scale=60.0, Distortion=8.0, wave_type="BANDS", bands_direction="X")
    link(nt, geo.outputs["Position"], streak.inputs["Vector"])
    bump = node(nt, "ShaderNodeBump", Strength=0.25)
    link(nt, streak.outputs["Fac"], bump.inputs["Height"])
    p = node(nt, "ShaderNodeBsdfPrincipled")
    link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.7
    setattr_safe(p.inputs.get("Sheen Weight"), "default_value", 0.6)
    if "Sheen Tint" in p.inputs:
        p.inputs["Sheen Tint"].default_value = (1.0, 0.8, 0.5, 1)
    link(nt, bump.outputs[0], p.inputs["Normal"])
    return p.outputs[0]


def fur_strand(nt):
    col = fur_colour(nt, dark=(0.34, 0.16, 0.04), mid=(0.70, 0.42, 0.14), light=(0.95, 0.76, 0.42))
    p = node(nt, "ShaderNodeBsdfPrincipled")
    link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.45
    return p.outputs[0]


def mane_strand(nt):
    col = fur_colour(nt, dark=(0.22, 0.09, 0.02), mid=(0.52, 0.27, 0.07), light=(0.85, 0.58, 0.22))
    p = node(nt, "ShaderNodeBsdfPrincipled")
    link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.4
    return p.outputs[0]


def mane_carved(nt):
    col = fur_colour(nt, dark=(0.22, 0.09, 0.02), mid=(0.50, 0.25, 0.07), light=(0.80, 0.52, 0.20))
    geo = node(nt, "ShaderNodeNewGeometry")
    w = node(nt, "ShaderNodeTexWave", Scale=14.0, Distortion=4.0, wave_type="RINGS")
    link(nt, geo.outputs["Position"], w.inputs["Vector"])
    bump = node(nt, "ShaderNodeBump", Strength=0.5)
    link(nt, w.outputs["Fac"], bump.inputs["Height"])
    p = node(nt, "ShaderNodeBsdfPrincipled")
    link(nt, col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.55
    link(nt, bump.outputs[0], p.inputs["Normal"])
    return p.outputs[0]


def simple(color, rough=0.4, sss=0.0, emit=None):
    def f(nt):
        p = node(nt, "ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value = (*color, 1)
        p.inputs["Roughness"].default_value = rough
        if sss and "Subsurface Weight" in p.inputs:
            p.inputs["Subsurface Weight"].default_value = sss
        return p.outputs[0]
    return f


def metal(color, rough=0.3):
    def f(nt):
        p = node(nt, "ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value = (*color, 1)
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = 1.0
        return p.outputs[0]
    return f


def eye_shader(nt):
    """Emerald iris that glows; brightness follows the 'eyes' control."""
    p = node(nt, "ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (0.02, 0.45, 0.18, 1)
    p.inputs["Roughness"].default_value = 0.05
    p.inputs["Emission Color"].default_value = (0.05, 0.9, 0.3, 1)
    s = node(nt, "ShaderNodeMath", operation="MULTIPLY")
    link(nt, ctrl(nt, "eyes"), s.inputs[0])
    s.inputs[1].default_value = 2.5
    link(nt, s.outputs[0], p.inputs["Emission Strength"])
    return p.outputs[0]


def eye_material(name, shader):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = node(nt, "ShaderNodeOutputMaterial")
    mix = node(nt, "ShaderNodeMixShader")
    e = node(nt, "ShaderNodeMath", operation="MINIMUM")
    link(nt, ctrl(nt, "eyes"), e.inputs[0])
    e.inputs[1].default_value = 1.0
    link(nt, e.outputs[0], mix.inputs[0])
    link(nt, stone(nt), mix.inputs[1])
    link(nt, shader(nt), mix.inputs[2])
    link(nt, mix.outputs[0], out.inputs["Surface"])
    return m


MAT = {
    "skin": living_material("Fur_Skin", fur_skin),
    "mane": living_material("Mane_Carved", mane_carved),
    "fur": living_material("Fur_Strands", fur_strand, hair=True),
    "mane_hair": living_material("Mane_Strands", mane_strand, hair=True),
    "ivory": living_material("Ivory", simple((0.92, 0.86, 0.72), 0.3, sss=0.15)),
    "nose": living_material("Nose", simple((0.05, 0.03, 0.025), 0.35)),
    "mouth": living_material("Mouth", simple((0.35, 0.06, 0.06), 0.5)),
    "eye": eye_material("Eye_Emerald", eye_shader),
    "pupil": eye_material("Pupil", simple((0.01, 0.01, 0.01), 0.1)),
    "whisker": living_material("Whisker", simple((0.9, 0.85, 0.75), 0.4)),
    "gold": living_material("Gold", metal((1.0, 0.72, 0.30), 0.28)),
    "jade": living_material("Jade", simple((0.10, 0.55, 0.32), 0.15, sss=0.3)),
    "silk": living_material("Silk", simple((0.75, 0.05, 0.04), 0.55)),
}


def set_mat(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)


set_mat(body, MAT["skin"])
set_mat(mane, MAT["mane"])
for n, ob in parts.items():
    if n.startswith(("fang", "claw")):
        set_mat(ob, MAT["ivory"])
    elif n.startswith("pupil"):
        set_mat(ob, MAT["pupil"])
    elif n.startswith("eye"):
        set_mat(ob, MAT["eye"])
    elif n.startswith("whisker"):
        set_mat(ob, MAT["whisker"])
    elif n == "jaw":
        set_mat(ob, MAT["skin"])
    elif n.startswith(("anklet_jade", "chest_jade")):
        set_mat(ob, MAT["jade"])
    elif n.startswith(("anklet", "bell", "collar", "chest_medallion")):
        set_mat(ob, MAT["gold"])
    elif n.startswith("tassel"):
        set_mat(ob, MAT["silk"])
    elif n.startswith("tail_lock"):
        set_mat(ob, MAT["mane"])

# ================================================================ armature
arm_d = bpy.data.armatures.new("Lion_Rig")
arm = bpy.data.objects.new("Lion_Rig", arm_d)
sc.collection.objects.link(arm)
arm_d.display_type = "STICK"
for o in sc.objects:
    o.select_set(False)
vl.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_d.edit_bones


def bone(name, head, tail, parent=None, deform=True, connect=False, roll=0.0):
    b = eb.new(name)
    b.head, b.tail = Vector(head), Vector(tail)
    b.roll = roll
    b.use_deform = deform
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect
    return b


c = REF
z0 = PLINTH_H
bone("root", (0, 0, z0), (0, -0.8, z0), deform=False)
hip = c["haunch"]; chest = c["chest"]; neck = c["neck"]; head = c["head"]; nose = c["nose"]; jawc = c["jaw"]
bone("hips", (hip.x + 0.2, 0, hip.z), (hip.x - 0.35, 0, hip.z + 0.05), "root")
bone("spine", (hip.x + 0.2, 0, hip.z), (c["torso"].x + 0.3, 0, c["torso"].z + 0.05), "root")
bone("chest", eb["spine"].tail, (chest.x, 0, chest.z + 0.05), "spine", connect=True)
bone("neck", eb["chest"].tail, (neck.x + 0.15, 0, neck.z + 0.2), "chest", connect=True)
bone("head", eb["neck"].tail, (nose.x, 0, nose.z), "neck", connect=True)
bone("jaw", (head.x, 0, jawc.z + 0.12), (jawc.x + 0.4, 0, jawc.z - 0.02), "head")
bone("muzzle", (head.x + 0.35, 0, nose.z - 0.05), (nose.x + 0.05, 0, nose.z - 0.05), "head")
for side, s in (("L", 1), ("R", -1)):
    ear = c["ear1" if s > 0 else "ear-1"]; brow = c["brow1" if s > 0 else "brow-1"]; eye = c["eye1" if s > 0 else "eye-1"]
    bone(f"ear.{side}", (ear.x, ear.y * 0.8, ear.z - 0.15), (ear.x - 0.05, ear.y, ear.z + 0.2), "head")
    bone(f"brow.{side}", (brow.x - 0.15, brow.y, brow.z), (brow.x + 0.15, brow.y, brow.z), "head")
    bone(f"eye.{side}", (eye.x - 0.1, eye.y, eye.z), (eye.x + 0.15, eye.y, eye.z), "head", deform=False)
bone("eye_target", (nose.x + 2.0, 0, c["eye1"].z), (nose.x + 2.0, 0, c["eye1"].z + 0.25), "head", deform=False)

LEGS = {}
for tag, (lx, ly) in {"FL": (0.76, 0.37), "FR": (0.76, -0.37), "BL": (-0.78, 0.37), "BR": (-0.78, -0.37)}.items():
    def key_of(prefix):
        best = min((n for n in REF if n.startswith(prefix)), key=lambda n: (REF[n].x - lx) ** 2 + (REF[n].y - ly) ** 2)
        return best
    up, lo, pw = key_of("upper_leg"), key_of("lower_leg"), key_of("paw")
    u_lo, u_hi = REF_BOX[up]; l_lo, l_hi = REF_BOX[lo]; p_lo, p_hi = REF_BOX[pw]
    ux, uy = REF[up].x, REF[up].y
    parent = "chest" if tag[0] == "F" else "hips"
    knee = Vector((REF[lo].x - (0.06 if tag[0] == "F" else -0.06), uy, l_hi.z - 0.05))
    ankle = Vector((REF[lo].x, uy, l_lo.z + 0.12))
    toe = Vector((p_hi.x - 0.05, uy, p_lo.z + 0.08))
    bone(f"thigh.{tag}", (ux, uy, u_hi.z - 0.15), knee, parent)
    bone(f"shin.{tag}", knee, ankle, f"thigh.{tag}", connect=True)
    bone(f"paw.{tag}", ankle, toe, f"shin.{tag}", connect=True)
    bone(f"foot_ik.{tag}", (ankle.x, uy, ankle.z), (ankle.x + 0.4, uy, ankle.z), "root", deform=False)
    bone(f"pole.{tag}", (knee.x + (0.9 if tag[0] == "F" else -0.9), uy, knee.z), (knee.x + (0.9 if tag[0] == "F" else -0.9), uy, knee.z + 0.2), "root", deform=False)
    LEGS[tag] = (up, lo, pw)

# tail: from the haunch up through the curls to the tuft
tail_pts = [Vector((hip.x - 0.45, 0, hip.z + 0.1))]
if "tail_tuft" in REF:
    for n in sorted((k for k in REF if k.startswith("tail_curl")), key=lambda n: int(n[-1])):
        tail_pts.append(REF[n])
    tail_pts.append(REF["tail_tuft"])
else:   # lightweight model: locks in pairs (tail_lock_-1_i / tail_lock_1_i) along the tail
    idx = sorted({int(k.rsplit("_", 1)[1]) for k in REF if k.startswith("tail_lock")})
    for i in idx:
        pair = [REF[k] for k in REF if k.startswith("tail_lock") and int(k.rsplit("_", 1)[1]) == i]
        tail_pts.append(sum(pair, Vector()) / len(pair))
pts = [tail_pts[0]] + tail_pts[1:-1][::2] + [tail_pts[-1]]
prev = "hips"
for i in range(len(pts) - 1):
    bone(f"tail.{i:02d}", pts[i], pts[i + 1], prev, connect=(i > 0))
    prev = f"tail.{i:02d}"
TAIL = [f"tail.{i:02d}" for i in range(len(pts) - 1)]
bpy.ops.object.mode_set(mode="OBJECT")

# IK on the legs, eyes look at the target
for tag in LEGS:
    pb = arm.pose.bones[f"shin.{tag}"]
    ik = pb.constraints.new("IK")
    ik.target, ik.subtarget = arm, f"foot_ik.{tag}"
    ik.pole_target, ik.pole_subtarget = arm, f"pole.{tag}"
    ik.pole_angle = math.radians(-90)
    ik.chain_count = 2
for side in "LR":
    dt = arm.pose.bones[f"eye.{side}"].constraints.new("DAMPED_TRACK")
    dt.target, dt.subtarget = arm, "eye_target"
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"

# skin: automatic weights for the body, the carved mane follows neck + head
def parent_auto(ob):
    for o in sc.objects:
        o.select_set(False)
    ob.select_set(True)
    arm.select_set(True)
    vl.objects.active = arm
    with bpy.context.temp_override(active_object=arm, selected_objects=[ob, arm], selected_editable_objects=[ob, arm]):
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")


parent_auto(body)
parent_auto(mane)


def parent_bone(ob, bname):
    mw = ob.matrix_world.copy()
    ob.parent = arm
    ob.parent_type = "BONE"
    ob.parent_bone = bname
    ob.matrix_world = mw


for n, ob in list(parts.items()):
    if n.startswith(("fang", "whisker")) or n == "jaw":
        parent_bone(ob, "jaw" if n.startswith("fang") or n == "jaw" else "muzzle")
    elif n.startswith(("eye", "pupil")):
        parent_bone(ob, "eye.L" if REF.get(n, Vector()).y > 0 else "eye.R")
    elif n.startswith("claw"):
        best = min(LEGS, key=lambda t: (REF[n] - REF[LEGS[t][2]]).length)
        parent_bone(ob, f"paw.{best}")

# lightweight model: tail locks follow the tail, jewellery follows the nearest body bone
def nearest_bone(pt, names):
    def d(b):
        bb = arm.data.bones[b]
        return (pt - (bb.head_local + bb.tail_local) / 2).length
    return min(names, key=d)


BODY_BONES = ["hips", "spine", "chest", "neck", "head"] + TAIL + [f"{s_}.{t}" for t in LEGS for s_ in ("thigh", "shin", "paw")]
for n, ob in list(parts.items()):
    if n.startswith("tail_lock"):
        parent_bone(ob, nearest_bone(REF[n], TAIL))
    elif n.startswith(("tassel", "anklet", "bell", "collar", "chest_")):
        parent_bone(ob, nearest_bone(REF[n], BODY_BONES))

# mouth cavity: seen when the jaw opens
jc = REF["jaw"]
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.3, location=(jc.x - 0.05, 0, jc.z + 0.12))
mouth = bpy.context.active_object
mouth.name = "Lion_Mouth"
mouth.scale = (1.2, 0.95, 0.55)
mouth.data.materials.append(MAT["mouth"])
parent_bone(mouth, "head")

# ================================================================ fur (particle hair, follows the rig)
if not A.no_fur:
    vg = body.vertex_groups.new(name="mane_density")
    vg_body = body.vertex_groups.new(name="fur_density")
    neck_c = REF["neck"]; head_c = REF["head"]
    for v in body.data.vertices:
        p = v.co
        d = min((p - neck_c).length, (p - head_c).length * 1.15)
        w = max(0.0, min(1.0, (1.05 - d) / 0.45))
        if p.x > head_c.x - 0.1:   # no long hair on the face
            w = 0.0
        vg.add([v.index], w, "REPLACE")
        vg_body.add([v.index], 1.0 - 0.7 * w, "REPLACE")

    def hair(name, count, length, children, mat, density, kink=None, rough=0.02, radius=0.004, comb=(-0.6, 0.0, -0.4), normal=0.4):
        md = body.modifiers.new(name, "PARTICLE_SYSTEM")
        ps = md.particle_system
        st = ps.settings
        st.type = "HAIR"
        st.count = count
        st.hair_length = length
        st.emit_from = "FACE"
        # with advanced hair, strand length comes from the emission velocity: scale it to `length`
        vel = Vector(comb) + Vector((0, 0, 0))
        mag = math.sqrt(normal ** 2 + vel.length ** 2) or 1.0
        setattr_safe(st, "normal_factor", normal * length / mag)
        setattr_safe(st, "object_align_factor", tuple(c_ * length / mag for c_ in comb))
        setattr_safe(st, "use_advanced_hair", True)
        st.child_type = "INTERPOLATED"
        setattr_safe(st, "child_nbr", 1); setattr_safe(st, "child_percent", 10)
        setattr_safe(st, "rendered_child_count", children)
        setattr_safe(st, "child_length", 1.0)
        setattr_safe(st, "clump_factor", 0.25)
        setattr_safe(st, "roughness_1", rough)
        setattr_safe(st, "roughness_endpoint", rough)
        setattr_safe(st, "root_radius", 1.0)
        setattr_safe(st, "tip_radius", 0.1)
        setattr_safe(st, "radius_scale", radius)
        setattr_safe(st, "display_step", 3)
        setattr_safe(st, "render_step", 4)
        if kink:
            setattr_safe(st, "kink", kink)
            setattr_safe(st, "kink_amplitude", 0.08)
            setattr_safe(st, "kink_frequency", 3.0)
        body.data.materials.append(mat)
        st.material_slot = mat.name
        ps.vertex_group_density = density
        return ps

    k = 1 if A.preset == "final" else 0.4
    hair("Fur", int(9800 * k), 0.032, 8, MAT["fur"], "fur_density", rough=0.004, radius=0.0025, comb=(-0.7, 0.0, -0.5), normal=0.35)
    hair("Mane", int(1750 * k), 0.30, 10, MAT["mane_hair"], "mane_density", kink="CURL", rough=0.02, radius=0.005, comb=(-0.5, 0.0, -0.6), normal=0.6)
    # armature first, so the hair follows the pose
    order = [m_.name for m_ in body.modifiers]
    if "Armature" in order and order.index("Armature") > 0:
        with bpy.context.temp_override(object=body, active_object=body):
            bpy.ops.object.modifier_move_to_index(modifier="Armature", index=0)

# ================================================================ courtyard
def mat_simple(name, color, rough=0.6, emit=0.0, emit_color=None, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metallic
    if emit:
        p.inputs["Emission Color"].default_value = (*(emit_color or color), 1)
        p.inputs["Emission Strength"].default_value = emit
    return m


def box(name, lo, hi, mat):
    x0, y0, z0 = lo; x1, y1, z1 = hi
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    sc.collection.objects.link(ob)
    return ob


def cyl(name, x, y, z0, z1, r, mat, seg=24):
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v += [(x + r * math.cos(a), y + r * math.sin(a), z0), (x + r * math.cos(a), y + r * math.sin(a), z1)]
    for i in range(seg):
        j = (i + 1) % seg
        f.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    f.append(tuple(2 * i for i in range(seg))[::-1])
    f.append(tuple(2 * i + 1 for i in range(seg)))
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for p in me.polygons[:seg]:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    sc.collection.objects.link(ob)
    return ob


# floor: big stone flags
floor_m = bpy.data.materials.new("Flagstones")
floor_m.use_nodes = True
nt = floor_m.node_tree
nt.nodes.clear()
fo = node(nt, "ShaderNodeOutputMaterial")
tc = node(nt, "ShaderNodeTexCoord")
br = node(nt, "ShaderNodeTexBrick", Scale=0.6, **{"Mortar Size": 0.015, "Brick Width": 1.0, "Row Height": 0.6})
br.inputs["Color1"].default_value = (0.16, 0.16, 0.17, 1)
br.inputs["Color2"].default_value = (0.11, 0.11, 0.12, 1)
br.inputs["Mortar"].default_value = (0.03, 0.03, 0.03, 1)
link(nt, tc.outputs["Object"], br.inputs["Vector"])
pr = node(nt, "ShaderNodeBsdfPrincipled", Roughness=0.35)
link(nt, br.outputs["Color"], pr.inputs["Base Color"])
bu = node(nt, "ShaderNodeBump", Strength=0.4)
link(nt, br.outputs["Fac"], bu.inputs["Height"])
link(nt, bu.outputs[0], pr.inputs["Normal"])
link(nt, pr.outputs[0], fo.inputs["Surface"])
box("Floor", (-30, -30, -0.1), (30, 30, 0), floor_m)

plinth_m = living_material  # not used; the plinth stays stone
pm = bpy.data.materials.new("PlinthStone")
pm.use_nodes = True
pnt = pm.node_tree
pnt.nodes.clear()
link(pnt, stone(pnt), node(pnt, "ShaderNodeOutputMaterial").inputs["Surface"])
box("Plinth", (-2.3, -1.15, 0), (2.6, 1.15, PLINTH_H - 0.12), pm)
box("PlinthCap", (-2.45, -1.3, PLINTH_H - 0.12), (2.75, 1.3, PLINTH_H), pm)

# red temple gate behind the lion
red = mat_simple("RedLacquer", (0.45, 0.03, 0.02), 0.35)
gold = mat_simple("Gold", (0.9, 0.6, 0.2), 0.3, metallic=1.0)
tiles = mat_simple("RoofTiles", (0.05, 0.08, 0.07), 0.5)
GX = -6.5
for gy in (-4.5, 4.5):
    cyl(f"Pillar_{gy}", GX, gy, 0, 7.5, 0.35, red)
    box(f"PillarBase_{gy}", (GX - 0.55, gy - 0.55, 0), (GX + 0.55, gy + 0.55, 0.5), pm)
box("Beam1", (GX - 0.3, -6.0, 6.2), (GX + 0.3, 6.0, 6.8), red)
box("Beam2", (GX - 0.3, -5.5, 5.2), (GX + 0.3, 5.5, 5.55), red)
box("Plaque", (GX + 0.31, -1.0, 5.6), (GX + 0.4, 1.0, 6.15), gold)
box("Roof", (GX - 1.4, -7.2, 7.5), (GX + 1.4, 7.2, 7.9), tiles)
box("RoofTop", (GX - 0.6, -6.6, 7.9), (GX + 0.6, 6.6, 8.5), tiles)
# courtyard walls
wall = mat_simple("Wall", (0.35, 0.08, 0.05), 0.8)
box("WallBack", (GX - 0.5, -18, 0), (GX, -4.9, 4.5), wall)
box("WallBack2", (GX - 0.5, 4.9, 0), (GX, 18, 4.5), wall)
box("WallCapA", (GX - 0.9, -18, 4.5), (GX + 0.4, -4.9, 4.9), tiles)
box("WallCapB", (GX - 0.9, 4.9, 4.5), (GX + 0.4, 18, 4.9), tiles)

# lanterns: emissive body + point light, brightness keyed per lantern
LANTERNS = []
lant_pos = [(GX + 0.6, -3.0, 5.0), (GX + 0.6, 3.0, 5.0), (GX + 0.6, 0.0, 4.6),
            (1.5, -5.5, 3.4), (1.5, 5.5, 3.4), (5.0, -6.5, 3.2), (5.0, 6.5, 3.2), (-3.0, -6.0, 3.6), (-3.0, 6.0, 3.6)]
for i, (lx, ly, lz) in enumerate(lant_pos):
    lm = bpy.data.materials.new(f"Lantern_{i}")
    lm.use_nodes = True
    p = lm.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.7, 0.05, 0.02, 1)
    p.inputs["Emission Color"].default_value = (1.0, 0.25, 0.06, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.35, location=(lx, ly, lz))
    lob = bpy.context.active_object
    lob.name = f"Lantern_{i}"
    lob.scale = (1, 1, 1.25)
    lob.data.materials.append(lm)
    for p_ in lob.data.polygons:
        p_.use_smooth = True
    box(f"LanternCap_{i}", (lx - 0.18, ly - 0.18, lz + 0.4), (lx + 0.18, ly + 0.18, lz + 0.5), gold)
    if ly not in (0.0,) or lx > GX + 1:
        box(f"LanternPole_{i}", (lx - 0.04, ly - 0.04, 0), (lx + 0.04, ly + 0.04, lz + 0.5), red) if lx > GX + 1 else None
    pl = bpy.data.lights.new(f"LanternLight_{i}", "POINT")
    pl.color = (1.0, 0.45, 0.18)
    pl.shadow_soft_size = 0.3
    plo = bpy.data.objects.new(f"LanternLight_{i}", pl)
    plo.location = (lx, ly, lz)
    sc.collection.objects.link(plo)
    LANTERNS.append((p, pl))

# keys: on -> flicker out one by one -> dark -> relit by the roar, wave from the lion outward
order = sorted(range(len(LANTERNS)), key=lambda i: (Vector(lant_pos[i]) - Vector((0, 0, 2))).length)
for rank, i in enumerate(order):
    p, pl = LANTERNS[i]
    setattr_safe(pl, "use_shadow", rank < 3)   # speed: only the 3 nearest lanterns cast shadows
    out_t = B2 + 0.25 + rank * 0.28
    if i == order[-1]:
        out_t = B3 - 0.6     # the last lantern
    relit = B4 + 0.35 + rank * 0.12
    pts_ = [(0.0, 1.0), (out_t - 0.3, 1.0), (out_t - 0.2, 0.4), (out_t - 0.1, 0.9), (out_t, 0.0),
            (relit, 0.0), (relit + 0.15, 1.3), (relit + 0.6, 1.0)]
    for t_, v_ in pts_:
        p.inputs["Emission Strength"].default_value = 4.0 * v_
        p.inputs["Emission Strength"].keyframe_insert("default_value", frame=T(t_))
        pl.energy = 500.0 * v_
        pl.keyframe_insert("energy", frame=T(t_))

# warm key from the front right (the lanterns' bounce): dims with them, returns with the roar
kl = bpy.data.lights.new("LGT_Key_Warm", "AREA")
kl.shape, kl.size, kl.color = "DISK", 3.0, (1.0, 0.62, 0.35)
klo = bpy.data.objects.new("LGT_Key_Warm", kl)
klo.location = (7.0, -5.0, 6.0)
klo.rotation_euler = (Vector((0.5, 0, 2.6)) - klo.location).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(klo)
for t_, v_ in ((0.0, 1.0), (B2 + 0.5, 1.0), (B3 - 0.4, 0.12), (B4 + 0.3, 0.12), (B4 + 1.2, 1.15), (A.seconds, 1.0)):
    kl.energy = 700.0 * v_
    kl.keyframe_insert("energy", frame=T(t_))
# cool rim from behind, so the silhouette always reads
rl = bpy.data.lights.new("LGT_Rim_Moon", "AREA")
rl.shape, rl.size, rl.color, rl.energy = "DISK", 4.0, (0.55, 0.68, 1.0), 1800.0
rlo = bpy.data.objects.new("LGT_Rim_Moon", rl)
rlo.location = (-6.0, 3.5, 7.5)
rlo.rotation_euler = (Vector((0.5, 0, 2.6)) - rlo.location).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(rlo)

# moon + night sky with stars
moon = bpy.data.lights.new("Moon", "SUN")
moon.energy, moon.color, moon.angle = 2.5, (0.55, 0.65, 1.0), math.radians(1.0)
mo = bpy.data.objects.new("Moon", moon)
mo.rotation_euler = (math.radians(55), 0, math.radians(-140))
sc.collection.objects.link(mo)
wd = bpy.data.worlds.new("Night")
sc.world = wd
wd.use_nodes = True
nt = wd.node_tree
nt.nodes.clear()
wo = node(nt, "ShaderNodeOutputWorld")
tc = node(nt, "ShaderNodeTexCoord")
sep = node(nt, "ShaderNodeSeparateXYZ")
link(nt, tc.outputs["Generated"], sep.inputs[0])
skyc = ramp(nt, sep.outputs["Z"], [(0.0, (0.06, 0.07, 0.12)), (0.3, (0.025, 0.032, 0.07)), (1.0, (0.008, 0.012, 0.03))])
vor = node(nt, "ShaderNodeTexVoronoi", Scale=220.0)
link(nt, tc.outputs["Generated"], vor.inputs["Vector"])
star = ramp(nt, vor.outputs["Distance"], [(0.0, (3, 3, 3)), (0.04, (0, 0, 0))])
add = node(nt, "ShaderNodeMix", data_type="RGBA", blend_type="ADD")
add.inputs["Factor"].default_value = 1.0
link(nt, skyc, add.inputs[6])
link(nt, star, add.inputs[7])
bg = node(nt, "ShaderNodeBackground", Strength=1.0)
link(nt, add.outputs[2], bg.inputs["Color"])
link(nt, bg.outputs[0], wo.inputs["Surface"])

# low mist
hm = bpy.data.materials.new("Mist")
hm.use_nodes = True
hn = hm.node_tree
hn.nodes.clear()
vs = node(hn, "ShaderNodeVolumePrincipled", Density=0.012, Anisotropy=0.3)
vs.inputs["Color"].default_value = (0.6, 0.65, 0.8, 1)
link(hn, vs.outputs[0], node(hn, "ShaderNodeOutputMaterial").inputs["Volume"])
mist = box("Mist", (-25, -25, -0.2), (25, 25, 9), hm)
mist.visible_shadow = False

# ================================================================ animation
def pkey(bname, t, rot=None, loc=None, scale=None):
    pb = arm.pose.bones[bname]
    if rot is not None:
        pb.rotation_euler = [math.radians(a) for a in rot]
        pb.keyframe_insert("rotation_euler", frame=T(t))
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert("location", frame=T(t))
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert("scale", frame=T(t))


still = [(0.0,), (B3 + 1.5,)]
for b_ in ("head", "neck", "jaw", "brow.L", "brow.R", "ear.L", "ear.R", "muzzle", "chest", "spine"):
    for (t_,) in still:
        pkey(b_, t_, rot=(0, 0, 0), loc=(0, 0, 0), scale=(1, 1, 1))
for tb in TAIL:
    pkey(tb, 0.0, rot=(0, 0, 0)); pkey(tb, B3 + 1.6, rot=(0, 0, 0))
pkey("foot_ik.FL", 0.0, loc=(0, 0, 0)); pkey("foot_ik.FL", B5 + 0.3, loc=(0, 0, 0))

# waking: first breath, head lifts and turns toward the camera
pkey("chest", B3 + 2.2, scale=(1.03, 1.03, 1.03))
pkey("chest", B3 + 3.2, scale=(1.0, 1.0, 1.0))
pkey("neck", B3 + 3.2, rot=(0, 0, -8))
pkey("head", B3 + 3.2, rot=(-6, 0, -18))
pkey("head", B4 - 0.2, rot=(-4, 0, -22))
# the roar
pkey("head", B4 + 0.4, rot=(4, 0, -20))
pkey("neck", B4 + 0.4, rot=(0, 0, -12))
pkey("jaw", B4 - 0.1, rot=(0, 0, 0))
pkey("jaw", B4 + 0.35, rot=(-30, 0, 0))
pkey("jaw", B4 + 2.2, rot=(-32, 0, 0))
pkey("jaw", B4 + 2.8, rot=(0, 0, 0))
for side, s in (("L", 1), ("R", -1)):
    pkey(f"brow.{side}", B4 - 0.1, loc=(0, 0, 0))
    pkey(f"brow.{side}", B4 + 0.35, loc=(0, 0, -0.04))
    pkey(f"brow.{side}", B4 + 2.8, loc=(0, 0, 0))
    pkey(f"ear.{side}", B4 - 0.1, rot=(0, 0, 0))
    pkey(f"ear.{side}", B4 + 0.35, rot=(-35, 0, 0))
    pkey(f"ear.{side}", B4 + 2.8, rot=(0, 0, 0))
pkey("muzzle", B4 + 0.35, scale=(1, 1.05, 1.08))
pkey("muzzle", B4 + 2.8, scale=(1, 1, 1))
pkey("head", B4 + 2.8, rot=(0, 0, -18))
# one step forward to the edge of the plinth, then it settles and looks out over the gate
pkey("foot_ik.FL", B5 + 0.7, loc=(0, 0.25, 0.3))
pkey("foot_ik.FL", B5 + 1.1, loc=(0, 0.45, 0.0))
pkey("head", B5 + 1.5, rot=(-3, 0, -6))
pkey("head", A.seconds, rot=(-3, 0, -4))
pkey("chest", B5 + 1.5, scale=(1.025, 1.025, 1.025))
pkey("chest", A.seconds - 0.4, scale=(1.0, 1.0, 1.0))
# tail: lashes during the roar, then a slow sway
for i, tb in enumerate(TAIL):
    ph = i * 0.12
    for k_, t_ in enumerate([B3 + 2.0, B4, B4 + 0.5, B4 + 1.0, B4 + 1.5, B4 + 2.0, B5, B5 + 1.5, A.seconds]):
        amp = 30 if B4 <= t_ <= B4 + 2.0 else 10
        pkey(tb, t_ + ph, rot=(0, 0, amp * (1 if k_ % 2 else -1)))
# pupils dilate when it wakes, narrow for the roar
for n, ob in parts.items():
    if n.startswith("pupil"):
        s0 = ob.scale.copy()
        for t_, s in ((B3, 1.0), (B3 + 0.8, 1.6), (B4, 1.6), (B4 + 0.35, 0.7), (B5, 1.2)):
            ob.scale = (s0.x * s, s0.y, s0.z)
            ob.keyframe_insert("scale", frame=T(t_))

# ================================================================ camera
cam_d = bpy.data.cameras.new("CAM_Story")
cam_d.sensor_fit = "VERTICAL"
cam_d.sensor_height = 24
cam_d.clip_end = 300
cam = bpy.data.objects.new("CAM_Story", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
HEAD = REF["head"]


def ckey(t, loc, look, lens, cut=False):
    cam.location = loc
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens
    for path, idb in (("location", cam), ("rotation_euler", cam), ("lens", cam_d)):
        idb.keyframe_insert(path, frame=T(t))
    if cut:
        CUTS.append(T(t))


CUTS = []
# 1: wide, the courtyard and its guardian
ckey(0.0, (12.0, -5.5, 2.2), (0.0, 0.0, 3.0), 28)
ckey(B2 - 0.04, (10.5, -4.6, 2.3), (0.0, 0.0, 3.0), 28)
# 2: close on the stone face as the lanterns die
ckey(B2, (5.0, -2.2, HEAD.z + 0.2), (HEAD.x, 0.0, HEAD.z), 50, cut=True)
ckey(B3 - 0.04, (4.6, -2.0, HEAD.z + 0.15), (HEAD.x, 0.0, HEAD.z), 50)
# 3: the waking sweeps from nose to tail
ckey(B3, (8.0, -4.2, 3.0), (0.2, 0.0, 2.6), 32, cut=True)
ckey(B4 - 0.04, (6.8, -5.6, 2.8), (0.3, 0.0, 2.6), 32)
# 4: low hero angle for the roar
ckey(B4, (6.6, -2.2, 2.9), (HEAD.x + 0.3, -0.2, HEAD.z - 0.15), 36, cut=True)
ckey(B5 - 0.04, (6.0, -1.9, 2.7), (HEAD.x + 0.3, -0.2, HEAD.z - 0.1), 36)
# 5: wide again, every lantern burning
ckey(B5, (13.0, 4.5, 2.5), (-1.0, 0.0, 3.2), 26, cut=True)
ckey(A.seconds, (14.5, 5.2, 2.7), (-1.0, 0.0, 3.4), 26)


def fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    fcs = getattr(ad.action, "fcurves", None)
    if fcs is not None:
        return list(fcs)
    return [fc for layer in ad.action.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]


for idb in (cam, cam_d):
    for fc in fcurves(idb):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
            if any(abs(kp.co[0] - (c_ - 1)) < 0.6 for c_ in CUTS):
                kp.interpolation = "CONSTANT"

# ================================================================ render settings
r = sc.render
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
r.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
ee = sc.eevee
for k_, v_ in (("taa_render_samples", SAMPLES), ("use_shadows", True), ("use_raytracing", False),
               ("volumetric_tile_size", "8"), ("volumetric_end", 60.0), ("use_volumetric_shadows", True),
               ("volumetric_samples", 16 if A.preset == "final" else 8)):
    setattr_safe(ee, k_, v_)
setattr_safe(r, "hair_type", "STRAND")
sc.view_settings.view_transform = "AgX"
setattr_safe(sc.view_settings, "look", "AgX - Medium High Contrast")
s = r.image_settings
setattr_safe(s, "media_type", "IMAGE")
s.file_format, s.color_mode, s.compression = "PNG", "RGB", 30

if A.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "lion_rigged.blend"), compress=True)
    print("WROTE", os.path.join(OUT, "lion_rigged.blend"))

print("STATS body_faces", len(body.data.polygons), "bones", len(arm.data.bones), "tail", len(TAIL))

frames_dir = os.path.join(OUT, "frames")
os.makedirs(frames_dir, exist_ok=True)
if A.frames:
    for f in [int(x) for x in A.frames.split(",")]:
        sc.frame_set(f)
        r.filepath = os.path.join(OUT, f"still_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("WROTE", r.filepath)
    sys.exit(0)

r.filepath = os.path.join(frames_dir, "f_")
r.use_overwrite = False   # resume: frames already on disk are skipped
bpy.ops.render.render(animation=True)

# ================================================================ subtitles + encode
ed = bpy.data.scenes.new("Edit")
ed.render.resolution_x, ed.render.resolution_y, ed.render.resolution_percentage = W, H, 100
ed.render.fps = A.fps
ed.frame_start, ed.frame_end = 1, N
ed.view_settings.view_transform = "Standard"
se = ed.sequence_editor_create()
strips = se.strips if hasattr(se, "strips") else se.sequences
files = sorted(f for f in os.listdir(frames_dir) if f.endswith(".png"))
img = strips.new_image("frames", os.path.join(frames_dir, files[0]), channel=1, frame_start=1)
for f in files[1:]:
    img.elements.append(f)
font = bpy.data.fonts.load(FONT_UI) if os.path.exists(FONT_UI) else None


def sub(i, a, b, body_text, y=0.12, size=0.026, bold=False):
    a, b = T(a), T(b)
    try:
        t = strips.new_effect(f"sub_{i}", "TEXT", channel=2 + i % 2, frame_start=a, length=b - a)
    except TypeError:
        t = strips.new_effect(f"sub_{i}", "TEXT", channel=2 + i % 2, frame_start=a, frame_end=b)
    t.text = body_text
    t.font_size = H * size
    t.location = (0.5, y)
    setattr_safe(t, "anchor_x", "CENTER")
    setattr_safe(t, "align_x", "CENTER")
    setattr_safe(t, "anchor_y", "CENTER")
    setattr_safe(t, "use_bold", bold)
    setattr_safe(t, "use_shadow", True)
    setattr_safe(t, "shadow_color", (0, 0, 0, 0.8))
    setattr_safe(t, "wrap_width", 0.86)
    if font:
        setattr_safe(t, "font", font)
    t.blend_type = "ALPHA_OVER"


sub(0, 0.3, B2 - 0.2, "For six hundred years, the stone lion\nguarded the temple gate.")
sub(1, B2 + 0.2, B3 - 0.2, "Tonight, the last lantern went out.")
sub(2, B3 + 0.3, B4 - 0.2, "So the guardian woke.")
sub(3, B4 + 0.4, B5 - 0.2, "Its roar lit every lantern in the city.")
sub(4, B5 + 0.4, A.seconds, "THE LAST LANTERN", y=0.86, size=0.045, bold=True)

er = ed.render
setattr_safe(er.image_settings, "media_type", "VIDEO")
er.image_settings.file_format = "FFMPEG"
er.ffmpeg.format, er.ffmpeg.codec = "MPEG4", "H264"
er.ffmpeg.constant_rate_factor = "HIGH" if A.preset == "final" else "MEDIUM"
er.ffmpeg.ffmpeg_preset = "GOOD"
setattr_safe(er.ffmpeg, "audio_codec", "NONE")
er.filepath = os.path.join(OUT, "the_last_lantern.mp4")
bpy.ops.render.render(animation=True, scene=ed.name)
print("WROTE", er.filepath)
if not A.keep_frames and os.path.getsize(er.filepath) > 0:
    shutil.rmtree(frames_dir, ignore_errors=True)
    print("REMOVED frames")
