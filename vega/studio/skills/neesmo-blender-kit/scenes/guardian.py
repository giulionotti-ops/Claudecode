"""The Guardian: a temple lion at golden hour turns to the camera and roars. A 5 s story clip.

Built with the street recipe (RECIPE.md), stage by stage in code, shown only as the finished shot:
  Blockout  courtyard, terrace, stairs, hall, camera path
  Detail    lattice doors, gold studs, bracket sets, curved tile roof, rafters, balustrades,
            lanterns, stone lantern, bronze incense burner, planters
  Color / Texture / Materials   procedural granite, marble, lacquer, painted beams, glaze, bronze
  Life      the lion (Hunyuan3D shape painted from the character sheet), Poly Haven plants
  Light     low gold sun, lantern and window glow, a key on the lion's face (rule 10)
  Air       ground haze, incense smoke, dust motes, leaves blown by the roar

The lion is rigged with Blender's Rigify (tools/rigify_rig.py; --rig rigify, the default) and animated through its
controls (neck, head, jaw, brows, chest, tail). --rig hand (or a Rigify failure) uses the older hand-placed rig:
spine, neck, head, jaw, brows, four legs, a 4-bone tail, weights by bone heat.
Animation is keyed as blocking poses first (--blocking renders them stepped), then splined.

Run:
  blender -b --factory-startup -P guardian.py -- --out OUT [--model assets/shishi_hy3d.blend]
          [--plants assets/plants] [--preset draft|final] [--seconds 5] [--frames 1,60,100]
          [--rig rigify|hand] [--landmarks lm.json] [--blocking] [--keep-frames] [--save-blend] [--title "Claude + Blender"] [--no-overlay]
Output: OUT/guardian.mp4
"""
import argparse, glob, math, os, random, shutil, sys
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--model", default=os.path.join(KIT, "assets", "shishi_hy3d.blend"))
ap.add_argument("--lantern-glb", default=os.path.join(KIT, "assets", "props", "stone_lantern.glb"),
                help="stone lantern prop from Sculta (kit.py prop stone_lantern); built in code if missing")
ap.add_argument("--plants", default=os.path.join(KIT, "assets", "plants"))
ap.add_argument("--preset", choices=["draft", "final"], default="final")
ap.add_argument("--seconds", type=float, default=5.0)
ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--frames", default="")
ap.add_argument("--rig", choices=["rigify", "hand"], default="rigify",
                help="rigify: Blender's Rigify rig (falls back to the hand rig if it fails); hand: the old hand-placed bones")
ap.add_argument("--landmarks", default=os.path.join(KIT, "assets", "shishi_landmarks.json"),
                help="joint positions that fit the Rigify metarig to the model (tools/rigify_rig.py)")
ap.add_argument("--blocking", action="store_true", help="stepped key poses, grey workbench render")
ap.add_argument("--keep-frames", action="store_true")
ap.add_argument("--save-blend", action="store_true")
ap.add_argument("--no-overlay", action="store_true")
ap.add_argument("--title", default="Claude + Blender")
A = ap.parse_args(argv)
OUT = os.path.abspath(A.out)
os.makedirs(OUT, exist_ok=True)
random.seed(11)
W, H, SAMPLES = {"draft": (360, 640, 8), "final": (720, 1280, 32)}[A.preset]
N = round(A.seconds * A.fps)
FONT_UI = next((p for p in ("/System/Library/Fonts/SFNS.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf") if os.path.exists(p)), "")  # macOS, then Noto (Linux)


def T(sec):
    """seconds -> frame, scaled so the story fits --seconds (written for 5 s)."""
    return 1 + round(sec * (A.seconds / 5.0) * A.fps)


def setattr_safe(obj, name, value):
    if hasattr(obj, name):
        try:
            setattr(obj, name, value)
        except Exception:
            pass


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
vl = bpy.context.view_layer
sc.name = "Guardian"
sc.frame_start, sc.frame_end = 1, N
sc.render.fps = A.fps

# ================================================================ geometry helpers


class Batch:
    """Many boxes, prisms and spheres in ONE mesh object (small files, few draw calls)."""

    def __init__(self):
        self.v, self.f = [], []

    def box(self, x0, y0, z0, x1, y1, z1):
        b = len(self.v)
        self.v += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        self.f += [(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7), (b, b + 1, b + 5, b + 4),
                   (b + 1, b + 2, b + 6, b + 5), (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)]

    def cbox(self, cx, cy, cz, sx, sy, sz):
        self.box(cx - sx / 2, cy - sy / 2, cz - sz / 2, cx + sx / 2, cy + sy / 2, cz + sz / 2)

    def cyl(self, cx, cy, z0, z1, r0, r1=None, seg=16, axis="z"):
        """A prism (or a frustum when r1 is given) along z, or along y with axis='y'."""
        r1 = r0 if r1 is None else r1
        b = len(self.v)
        for z, r in ((z0, r0), (z1, r1)):
            for i in range(seg):
                a = 2 * math.pi * i / seg
                p = (cx + r * math.cos(a), cy + r * math.sin(a), z) if axis == "z" else \
                    (cx + r * math.cos(a), z, cy + r * math.sin(a))
                self.v.append(p)
        for i in range(seg):
            j = (i + 1) % seg
            self.f.append((b + i, b + j, b + seg + j, b + seg + i))
        self.f.append(tuple(b + i for i in range(seg))[::-1])
        self.f.append(tuple(b + seg + i for i in range(seg)))

    def sphere(self, cx, cy, cz, rx, ry=None, rz=None, seg=10, rings=6):
        ry = rx if ry is None else ry
        rz = rx if rz is None else rz
        b = len(self.v)
        self.v.append((cx, cy, cz - rz))
        for k in range(1, rings):
            ph = -math.pi / 2 + math.pi * k / rings
            for i in range(seg):
                a = 2 * math.pi * i / seg
                self.v.append((cx + rx * math.cos(ph) * math.cos(a), cy + ry * math.cos(ph) * math.sin(a), cz + rz * math.sin(ph)))
        self.v.append((cx, cy, cz + rz))
        top = len(self.v) - 1
        for i in range(seg):
            self.f.append((b, b + 1 + (i + 1) % seg, b + 1 + i))
        for k in range(rings - 2):
            r0, r1 = b + 1 + k * seg, b + 1 + (k + 1) * seg
            for i in range(seg):
                j = (i + 1) % seg
                self.f.append((r0 + i, r0 + j, r1 + j, r1 + i))
        last = b + 1 + (rings - 2) * seg
        for i in range(seg):
            self.f.append((last + i, last + (i + 1) % seg, top))

    def mesh(self, verts, faces):
        b = len(self.v)
        self.v += verts
        self.f += [tuple(b + i for i in f) for f in faces]

    def make(self, name, mat, smooth=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.validate()
        me.update()
        if smooth:
            for p in me.polygons:
                p.use_smooth = True
        ob = bpy.data.objects.new(name, me)
        ob.data.materials.append(mat)
        sc.collection.objects.link(ob)
        return ob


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


def ramp(nt, fac, stops, constant=False):
    r = node(nt, "ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        el.new(pos).color = (*col, 1)
    if constant:
        r.color_ramp.interpolation = "CONSTANT"
    link(nt, fac, r.inputs[0])
    return r.outputs[0]


def objco(nt, scale=1.0):
    tc = node(nt, "ShaderNodeTexCoord")
    if scale == 1.0:
        return tc.outputs["Object"]
    m = node(nt, "ShaderNodeVectorMath", operation="SCALE")
    link(nt, tc.outputs["Object"], m.inputs[0])
    m.inputs["Scale"].default_value = scale
    return m.outputs[0]


def noise(nt, vec, scale, detail=4.0, rough=0.55):
    n = node(nt, "ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough)
    link(nt, vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def bump(nt, height, strength=0.3, distance=0.02):
    b = node(nt, "ShaderNodeBump", Strength=strength, Distance=distance)
    link(nt, height, b.inputs["Height"])
    return b.outputs["Normal"]


def principled(nt, color, rough=0.8, metallic=0.0, normal=None, emit=None, emit_strength=0.0, alpha=None):
    p = node(nt, "ShaderNodeBsdfPrincipled")
    if isinstance(color, tuple):
        p.inputs["Base Color"].default_value = (*color, 1)
    else:
        link(nt, color, p.inputs["Base Color"])
    if isinstance(rough, (int, float)):
        p.inputs["Roughness"].default_value = rough
    else:
        link(nt, rough, p.inputs["Roughness"])
    p.inputs["Metallic"].default_value = metallic
    if metallic == 0.0:
        p.inputs["Specular IOR Level"].default_value = 0.3      # rule 3: painted things stay matte
    if normal is not None:
        link(nt, normal, p.inputs["Normal"])
    if emit is not None:
        if isinstance(emit, tuple):
            p.inputs["Emission Color"].default_value = (*emit, 1)
        else:
            link(nt, emit, p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = emit_strength
    return p


def material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = node(nt, "ShaderNodeOutputMaterial")
    link(nt, build(nt), out.inputs["Surface"])
    return m


def flat(name, color, rough=0.8, metallic=0.0, emit=None, emit_strength=0.0, grime=0.25):
    """A plain colour with a little procedural grime and bump, so nothing reads as CG plastic."""
    def b(nt):
        co = objco(nt)
        g = noise(nt, co, 3.0, 6.0, 0.6)
        dirt = node(nt, "ShaderNodeMixRGB", blend_type="MULTIPLY")
        dirt.inputs[1].default_value = (*color, 1)
        link(nt, ramp(nt, g, [(0.35, (1, 1, 1)), (0.75, (1 - grime, 1 - grime * 1.05, 1 - grime * 1.15))]), dirt.inputs[2])
        dirt.inputs[0].default_value = 1.0
        return principled(nt, dirt.outputs[0], rough, metallic, bump(nt, noise(nt, co, 40.0), 0.08),
                          emit, emit_strength).outputs[0]
    return material(name, b)


# ================================================================ materials
M = {}


def m_granite(nt):
    """Courtyard paving: large granite slabs, mortar lines, worn centre, grime."""
    co = objco(nt)
    br = node(nt, "ShaderNodeTexBrick", Scale=1.0, offset=0.5, squash=1.0)
    br.inputs["Brick Width"].default_value = 1.1
    br.inputs["Row Height"].default_value = 0.75
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Color1"].default_value = (0.27, 0.255, 0.235, 1)
    br.inputs["Color2"].default_value = (0.20, 0.19, 0.18, 1)
    br.inputs["Mortar"].default_value = (0.08, 0.075, 0.07, 1)
    link(nt, co, br.inputs["Vector"])
    speck = noise(nt, co, 90.0, 2.0, 0.9)
    col = node(nt, "ShaderNodeMixRGB", blend_type="OVERLAY")
    col.inputs[0].default_value = 0.35
    link(nt, br.outputs["Color"], col.inputs[1])
    link(nt, ramp(nt, speck, [(0.3, (0.15, 0.15, 0.15)), (0.7, (0.85, 0.85, 0.85))]), col.inputs[2])
    grime = node(nt, "ShaderNodeMixRGB", blend_type="MULTIPLY")
    grime.inputs[0].default_value = 1.0
    link(nt, col.outputs[0], grime.inputs[1])
    link(nt, ramp(nt, noise(nt, co, 0.6, 5.0, 0.65), [(0.35, (1, 1, 1)), (0.7, (0.62, 0.6, 0.55))]), grime.inputs[2])
    h = node(nt, "ShaderNodeMath", operation="ADD")
    link(nt, br.outputs["Fac"], h.inputs[0])
    link(nt, speck, h.inputs[1])
    inv = node(nt, "ShaderNodeMath", operation="SUBTRACT")
    inv.inputs[0].default_value = 1.0
    link(nt, h.outputs[0], inv.inputs[1])
    return principled(nt, grime.outputs[0], 0.82, normal=bump(nt, inv.outputs[0], 0.35, 0.01)).outputs[0]


def m_marble(nt):
    co = objco(nt)
    w = node(nt, "ShaderNodeTexWave", Scale=1.4, Distortion=9.0, Detail=6.0)
    link(nt, co, w.inputs["Vector"])
    col = ramp(nt, w.outputs["Fac"], [(0.0, (0.80, 0.78, 0.74)), (0.86, (0.86, 0.84, 0.80)), (0.97, (0.55, 0.53, 0.52))])
    dirt = node(nt, "ShaderNodeMixRGB", blend_type="MULTIPLY")
    dirt.inputs[0].default_value = 1.0
    link(nt, col, dirt.inputs[1])
    link(nt, ramp(nt, noise(nt, co, 2.5, 6.0, 0.6), [(0.4, (1, 1, 1)), (0.8, (0.7, 0.68, 0.63))]), dirt.inputs[2])
    return principled(nt, dirt.outputs[0], 0.6, normal=bump(nt, noise(nt, co, 25.0), 0.1)).outputs[0]


def m_lacquer(nt):
    """Red temple lacquer, worn to dark wood at the edges of the noise."""
    co = objco(nt)
    wear = noise(nt, co, 5.0, 8.0, 0.65)
    col = ramp(nt, wear, [(0.0, (0.50, 0.02, 0.015)), (0.62, (0.55, 0.03, 0.02)), (0.72, (0.20, 0.06, 0.03))], constant=False)
    return principled(nt, col, 0.55, normal=bump(nt, noise(nt, co, 60.0), 0.06)).outputs[0]


def m_beam(nt):
    """Painted beams (caihua): bands of blue and green with gold lines, CONSTANT ramp (rule 7)."""
    co = objco(nt)
    sep = node(nt, "ShaderNodeSeparateXYZ")
    link(nt, co, sep.inputs[0])
    w = node(nt, "ShaderNodeTexWave", Scale=0.9, Distortion=0.0, wave_type="BANDS", bands_direction="X")
    link(nt, co, w.inputs["Vector"])
    col = ramp(nt, w.outputs["Fac"], [(0.0, (0.02, 0.10, 0.32)), (0.30, (0.85, 0.55, 0.12)), (0.36, (0.01, 0.30, 0.20)),
                                     (0.64, (0.85, 0.55, 0.12)), (0.70, (0.02, 0.10, 0.32)), (1.0, (0.02, 0.10, 0.32))], constant=True)
    return principled(nt, col, 0.7, normal=bump(nt, noise(nt, co, 30.0), 0.05)).outputs[0]


def m_glaze(nt):
    co = objco(nt)
    col = ramp(nt, noise(nt, co, 1.2, 4.0, 0.6), [(0.3, (0.03, 0.16, 0.09)), (0.7, (0.06, 0.24, 0.12))])
    return principled(nt, col, 0.42).outputs[0]


def m_bronze(nt):
    co = objco(nt)
    pat = noise(nt, co, 7.0, 8.0, 0.7)
    col = ramp(nt, pat, [(0.35, (0.11, 0.065, 0.03)), (0.6, (0.07, 0.05, 0.03)), (0.75, (0.04, 0.11, 0.08))])
    met = ramp(nt, pat, [(0.6, (1, 1, 1)), (0.75, (0, 0, 0))])
    p = principled(nt, col, 0.62, 1.0, bump(nt, pat, 0.25))
    link(nt, met, p.inputs["Metallic"])
    return p.outputs[0]


def m_gold(nt):
    co = objco(nt)
    return principled(nt, ramp(nt, noise(nt, co, 9.0), [(0.3, (0.95, 0.65, 0.25)), (0.7, (0.75, 0.48, 0.16))]),
                      0.32, 1.0).outputs[0]


def m_lantern(nt):
    """Red silk with a warm glow from the candle inside; ribs show as darker bands."""
    co = objco(nt)
    w = node(nt, "ShaderNodeTexWave", Scale=4.0, wave_type="RINGS", rings_direction="Z", Distortion=0.0)
    link(nt, co, w.inputs["Vector"])
    rib = ramp(nt, w.outputs["Fac"], [(0.0, (0.85, 0.06, 0.01)), (0.85, (0.85, 0.06, 0.01)), (0.92, (0.2, 0.01, 0.005))])
    p = principled(nt, rib, 0.7, emit=rib, emit_strength=0.8)
    return p.outputs[0]


def m_paper(nt):
    """Paper behind the lattice, lit from inside the hall."""
    co = objco(nt)
    col = ramp(nt, noise(nt, co, 3.0), [(0.3, (1.0, 0.62, 0.30)), (0.7, (1.0, 0.50, 0.22))])
    return principled(nt, (0.9, 0.75, 0.55), 0.9, emit=col, emit_strength=0.9).outputs[0]


def m_leaf(nt):
    i = node(nt, "ShaderNodeObjectInfo")
    col = ramp(nt, i.outputs["Random"], [(0.0, (0.95, 0.55, 0.04)), (0.5, (0.85, 0.30, 0.02)), (1.0, (0.98, 0.72, 0.10))])
    return principled(nt, col, 0.7).outputs[0]


for k, f in (("granite", m_granite), ("marble", m_marble), ("lacquer", m_lacquer), ("beam", m_beam),
             ("glaze", m_glaze), ("bronze", m_bronze), ("gold", m_gold), ("lantern", m_lantern),
             ("paper", m_paper), ("leaf", m_leaf)):
    M[k] = material(k.capitalize(), f)
M["stone"] = flat("Stone", (0.40, 0.38, 0.35), 0.85, grime=0.35)
M["darkstone"] = flat("DarkStone", (0.22, 0.21, 0.20), 0.85)
M["wood"] = flat("Wood", (0.16, 0.07, 0.035), 0.7)
M["teal"] = flat("Teal", (0.01, 0.28, 0.24), 0.7, grime=0.2)
M["blue"] = flat("Blue", (0.02, 0.09, 0.34), 0.7, grime=0.2)
M["wall"] = flat("RedWall", (0.42, 0.06, 0.035), 0.9, grime=0.3)
M["interior"] = flat("Interior", (0.03, 0.015, 0.01), 0.9)
M["tassel"] = flat("Tassel", (0.75, 0.05, 0.02), 0.8)
M["flame"] = flat("Flame", (1.0, 0.55, 0.2), 0.5, emit=(1.0, 0.5, 0.15), emit_strength=25.0)

# ================================================================ Blockout + Detail: the set
# Lion at the origin facing -Y (toward the camera side). Temple hall behind it at +Y.
HX = -2.2            # hall and stairs centre
TER_Y, TER_Z = 3.4, 0.62
FACADE_Y = 5.4
COLS_Y = 4.55
COL_X = [HX + d for d in (-6.0, -3.6, -1.2, 1.2, 3.6, 6.0)]
COL_TOP = 4.3

ground = Batch()
ground.mesh([(-20, -12, 0), (20, -12, 0), (20, 20, 0), (-20, 20, 0)], [(0, 1, 2, 3)])
ground.make("Courtyard", M["granite"])

# terrace with a stone curb, stairs in the middle
ter = Batch()
ter.box(HX - 9, TER_Y, 0, HX + 9, 14, TER_Z)
ter.make("Terrace", M["stone"])
curb = Batch()
curb.box(HX - 9, TER_Y - 0.06, TER_Z - 0.08, HX + 9, TER_Y + 0.25, TER_Z + 0.02)
curb.box(HX - 9, TER_Y - 0.03, 0, HX + 9, TER_Y + 0.02, 0.12)
curb.make("TerraceCurb", M["marble"])
st = Batch()
n_steps = 4
for i in range(n_steps):
    y0 = TER_Y - (n_steps - i) * 0.3
    st.box(HX - 1.5, y0, 0, HX + 1.5, TER_Y + 0.01, TER_Z * (i + 1) / n_steps)
for s in (-1, 1):   # stair cheeks
    st.box(HX + s * 1.5 - 0.15, TER_Y - n_steps * 0.3 - 0.1, 0, HX + s * 1.5 + 0.15, TER_Y + 0.01, TER_Z + 0.08)
st.make("Stairs", M["marble"])

# balustrade along the terrace edge, open at the stairs
bal = Batch()
post_x = [HX - 8.6 + i * 1.15 for i in range(16)]
post_x = [x for x in post_x if abs(x - HX) > 1.75] + [HX - 1.65, HX + 1.65]
for x in post_x:
    bal.box(x - 0.09, TER_Y + 0.02, TER_Z, x + 0.09, TER_Y + 0.2, TER_Z + 0.95)
    bal.cyl(x, TER_Y + 0.11, TER_Z + 0.95, TER_Z + 1.02, 0.1, 0.12, seg=10)
    bal.sphere(x, TER_Y + 0.11, TER_Z + 1.1, 0.09, rz=0.1, seg=10, rings=6)
sx = sorted(post_x)
for a, b in zip(sx[:-1], sx[1:]):
    if b - a > 1.3:
        continue
    bal.box(a + 0.09, TER_Y + 0.05, TER_Z + 0.78, b - 0.09, TER_Y + 0.17, TER_Z + 0.86)     # hand rail
    bal.box(a + 0.09, TER_Y + 0.07, TER_Z + 0.08, b - 0.09, TER_Y + 0.15, TER_Z + 0.62)     # panel
    bal.box(a + 0.2, TER_Y + 0.04, TER_Z + 0.2, b - 0.2, TER_Y + 0.08, TER_Z + 0.5)         # carved inset
    bal.box(a + 0.09, TER_Y + 0.04, TER_Z, b - 0.09, TER_Y + 0.18, TER_Z + 0.08)            # sill
bal.make("Balustrade", M["marble"])

# columns with stone drum bases
col = Batch()
base = Batch()
for x in COL_X:
    col.cyl(x, COLS_Y, TER_Z + 0.28, COL_TOP, 0.24, 0.22, seg=20)
    base.cyl(x, COLS_Y, TER_Z, TER_Z + 0.12, 0.42, 0.42, seg=20)
    base.cyl(x, COLS_Y, TER_Z + 0.12, TER_Z + 0.28, 0.36, 0.3, seg=20)
col.make("Columns", M["lacquer"], smooth=True)
base.make("ColumnBases", M["stone"], smooth=True)

# facade: lattice doors over a lit paper screen, solid lower panels, gold studs on the centre doors
fac = Batch()
lat = Batch()
stud = Batch()
paper = Batch()
inter = Batch()
for a, b in zip(COL_X[:-1], COL_X[1:]):
    x0, x1 = a + 0.24, b - 0.24
    z0, z1 = TER_Z, COL_TOP - 0.1
    fac.box(x0, FACADE_Y, z0, x1, FACADE_Y + 0.12, z0 + 0.25)              # threshold
    fac.box(x0, FACADE_Y, z1 - 0.3, x1, FACADE_Y + 0.12, z1)               # lintel
    n_doors = 4
    dw = (x1 - x0) / n_doors
    centre = abs((a + b) / 2 - HX) < 0.5
    for d in range(n_doors):
        dx0, dx1 = x0 + d * dw, x0 + (d + 1) * dw
        fac.box(dx0, FACADE_Y - 0.02, z0 + 0.25, dx0 + 0.07, FACADE_Y + 0.1, z1 - 0.3)    # stiles
        fac.box(dx1 - 0.07, FACADE_Y - 0.02, z0 + 0.25, dx1, FACADE_Y + 0.1, z1 - 0.3)
        zl = z0 + 0.25 + 1.05
        fac.box(dx0, FACADE_Y - 0.01, z0 + 0.25, dx1, FACADE_Y + 0.1, zl)                 # lower panel
        fac.box(dx0, FACADE_Y - 0.03, zl, dx1, FACADE_Y + 0.1, zl + 0.08)
        fac.box(dx0, FACADE_Y - 0.03, z1 - 0.38, dx1, FACADE_Y + 0.1, z1 - 0.3)
        if centre:
            for i in range(5):
                for j in range(4):
                    stud.sphere(dx0 + dw * (j + 1) / 5, FACADE_Y - 0.03, z0 + 0.45 + i * 0.17, 0.028, seg=8, rings=5)
        # lattice: square grid rotated 45 degrees, thin bars
        lz0, lz1 = zl + 0.08, z1 - 0.38
        step = 0.16
        k = -int((lz1 - lz0) / step) - 2
        while k * step < (dx1 - dx0) + (lz1 - lz0):
            for sgn in (1, -1):
                        # bar from bottom edge: x = dx0 + k*step + sgn*(z - lz0)
                za, zb = lz0, lz1
                xa = dx0 + 0.07 + k * step
                xb = xa + sgn * (zb - za)
                # clip to the door rectangle
                lo, hi = dx0 + 0.07, dx1 - 0.07
                if sgn > 0:
                    if xa < lo:
                        za += lo - xa; xa = lo
                    if xb > hi:
                        zb -= xb - hi; xb = hi
                else:
                    if xa > hi:
                        za += xa - hi; xa = hi
                    if xb < lo:
                        zb -= lo - xb; xb = lo
                if zb - za > 0.02 and lo - 1e-6 <= xa <= hi + 1e-6:
                    L = math.hypot(xb - xa, zb - za)
                    ux, uz = (xb - xa) / L, (zb - za) / L
                    nx, nz = -uz * 0.012, ux * 0.012
                    y0, y1 = FACADE_Y + 0.02, FACADE_Y + 0.06
                    v = [(xa + nx, y0, za + nz), (xb + nx, y0, zb + nz), (xb - nx, y0, zb - nz), (xa - nx, y0, za - nz),
                         (xa + nx, y1, za + nz), (xb + nx, y1, zb + nz), (xb - nx, y1, zb - nz), (xa - nx, y1, za - nz)]
                    lat.mesh(v, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
            k += 1
        paper.box(dx0, FACADE_Y + 0.08, zl, dx1, FACADE_Y + 0.09, z1 - 0.3)
    inter.box(x0, FACADE_Y + 0.12, z0, x1, FACADE_Y + 3.0, z1 + 0.5)
fac.box(HX - 8.0, FACADE_Y + 0.1, TER_Z, HX - 6.25, FACADE_Y + 0.4, COL_TOP)   # end walls
fac.box(HX + 6.25, FACADE_Y + 0.1, TER_Z, HX + 8.0, FACADE_Y + 0.4, COL_TOP)
fac.make("Facade", M["lacquer"])
lat.make("Lattice", M["wood"])
stud.make("DoorStuds", M["gold"], smooth=True)
paper.make("PaperScreens", M["paper"])
inter.make("Interior", M["interior"])

# beams and the bracket sets (dougong) that carry the eaves
beam = Batch()
beam.box(HX - 6.5, COLS_Y - 0.25, COL_TOP, HX + 6.5, COLS_Y + 0.25, COL_TOP + 0.42)
beam.box(HX - 6.5, COLS_Y - 0.2, COL_TOP + 0.42, HX + 6.5, COLS_Y + 0.2, COL_TOP + 0.62)
beam.make("Beams", M["beam"])
brk_a, brk_b, gold_e = Batch(), Batch(), Batch()
bx = COL_X + [(a + b) / 2 for a, b in zip(COL_X[:-1], COL_X[1:])]
for x in bx:
    z = COL_TOP + 0.62
    brk_a.cbox(x, COLS_Y, z + 0.08, 0.42, 0.42, 0.16)                       # cap block
    for tier in range(3):
        zt = z + 0.16 + tier * 0.17
        reach = 0.35 + tier * 0.28
        (brk_b if tier % 2 == 0 else brk_a).cbox(x, COLS_Y - reach / 2, zt + 0.06, 0.16, reach + 0.3, 0.12)   # arm to the front
        (brk_a if tier % 2 == 0 else brk_b).cbox(x, COLS_Y - reach, zt + 0.06, 0.5 + tier * 0.25, 0.16, 0.12)  # cross arm
        for s in (-1, 1):
            brk_a.cbox(x + s * (0.25 + tier * 0.125), COLS_Y - reach, zt + 0.15, 0.13, 0.13, 0.07)       # small blocks
        gold_e.cbox(x, COLS_Y - reach - 0.085, zt + 0.06, 0.5 + tier * 0.25, 0.012, 0.02)
brk_a.make("BracketsTeal", M["teal"])
brk_b.make("BracketsBlue", M["blue"])
gold_e.make("BracketGold", M["gold"])

# curved tile roof: concave slope, eaves that lift at the corners, rows of round tiles
EAVE_Y, RIDGE_Y = COLS_Y - 1.45, FACADE_Y + 3.2
EAVE_Z, RIDGE_Z = COL_TOP + 1.55, COL_TOP + 4.6
RX0, RX1 = HX - 8.2, HX + 8.2


def roof_z(x, y):
    t = min(max((y - EAVE_Y) / (RIDGE_Y - EAVE_Y), 0.0), 1.0)
    z = EAVE_Z + (RIDGE_Z - EAVE_Z) * t ** 1.7
    edge = max(0.0, 1.0 - min(x - RX0, RX1 - x) / 3.0)        # 1 at the corners
    z += 0.85 * edge ** 2.2 * (1 - t) ** 2
    z += 0.12 * max(0.0, 1 - t * 10)                            # the lip of the eave turns up
    return z


roof = Batch()
nx_, ny_ = 70, 24
xs = np.linspace(RX0, RX1, nx_)
ys = np.linspace(EAVE_Y, RIDGE_Y, ny_)
verts = [(x, y, roof_z(x, y) - 0.06) for y in ys for x in xs]
faces = [(j * nx_ + i, j * nx_ + i + 1, (j + 1) * nx_ + i + 1, (j + 1) * nx_ + i) for j in range(ny_ - 1) for i in range(nx_ - 1)]
roof.mesh(verts, faces)
roof.box(RX0, RIDGE_Y, RIDGE_Z - 0.2, RX1, RIDGE_Y + 0.5, RIDGE_Z + 0.35)   # ridge
roof.mesh([(RX0, EAVE_Y, roof_z(RX0, EAVE_Y) - 0.06), (RX1, EAVE_Y, roof_z(RX1, EAVE_Y) - 0.06),
           (RX1, EAVE_Y, roof_z(RX1, EAVE_Y) - 0.3), (RX0, EAVE_Y, roof_z(RX0, EAVE_Y) - 0.3)], [(0, 1, 2, 3)])
roof.make("RoofBase", M["glaze"])
tiles = Batch()
ends = Batch()
x = RX0 + 0.12
while x < RX1 - 0.1:
    prof = np.linspace(EAVE_Y, RIDGE_Y, 26)
    ring = 6
    b = len(tiles.v)
    for y in prof:
        zc = roof_z(x, y)
        for i in range(ring + 1):
            a = math.pi * i / ring
            tiles.v.append((x + 0.09 * math.cos(a), y, zc + 0.08 * math.sin(a) - 0.02))
    for j in range(len(prof) - 1):
        for i in range(ring):
            p0 = b + j * (ring + 1) + i
            p1 = p0 + ring + 1
            tiles.f.append((p0, p1, p1 + 1, p0 + 1))
    ends.cyl(x, roof_z(x, EAVE_Y) - 0.01, EAVE_Y - 0.06, EAVE_Y + 0.02, 0.09, seg=10, axis="y")
    x += 0.23
tiles.make("RoofTiles", M["glaze"], smooth=True)
ends.make("TileEnds", M["gold"], smooth=True)
# rafter ends under the eave, painted
raf = Batch()
x = RX0 + 0.3
while x < RX1 - 0.3:
    zr = roof_z(x, EAVE_Y + 0.3) - 0.28
    raf.cyl(x, zr, EAVE_Y + 0.25, COLS_Y, 0.065, seg=8, axis="y")
    x += 0.32
raf.make("Rafters", M["blue"])
# ridge ornaments: curled finials at each end
for sx_ in (RX0 + 0.3, RX1 - 0.3):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.12, location=(sx_, RIDGE_Y + 0.25, RIDGE_Z + 0.75),
                                     rotation=(0, math.pi / 2, 0))
    fin = bpy.context.active_object
    fin.name = "RidgeFinial"
    fin.data.materials.append(M["glaze"])
    bpy.ops.object.shade_smooth()

# side walls of the courtyard: red with a small tiled cap
wall = Batch()
cap = Batch()
for x0 in (HX - 9.2, 6.5):
    wall.box(x0, -12, 0, x0 + 0.5, TER_Y + 6, 3.2)
    cap.box(x0 - 0.25, -12, 3.2, x0 + 0.75, TER_Y + 6, 3.32)
    for y in np.arange(-12, TER_Y + 6, 0.24):
        cap.cyl(x0 + 0.25, 3.32, y, y + 0.22, 0.12, seg=8, axis="y")
wall.make("CourtWalls", M["wall"])
cap.make("WallCaps", M["glaze"])

# ---------------------------------------------------------------- props
# hanging silk lanterns under the eave: pivot empties swing them
LANTERNS = []
for i, x in enumerate([(a + b) / 2 for a, b in zip(COL_X[:-1], COL_X[1:])]):
    piv = bpy.data.objects.new(f"LanternPivot.{i}", None)
    piv.location = (x, COLS_Y - 0.65, COL_TOP + 0.55)
    sc.collection.objects.link(piv)
    body = Batch()
    body.sphere(0, 0, -1.25, 0.34, rz=0.4, seg=20, rings=12)
    bo = body.make(f"Lantern.{i}", M["lantern"], smooth=True)
    trim = Batch()
    trim.cyl(0, 0, -0.9, -0.84, 0.17, seg=16)
    trim.cyl(0, 0, -1.66, -1.6, 0.17, seg=16)
    trim.cyl(0, 0, -0.84, 0.0, 0.008, seg=6)               # the cord
    to = trim.make(f"LanternTrim.{i}", M["gold"])
    tas = Batch()
    tas.cyl(0, 0, -2.1, -1.66, 0.07, 0.02, seg=12)
    ts = tas.make(f"LanternTassel.{i}", M["tassel"])
    for o in (bo, to, ts):
        o.parent = piv
    LANTERNS.append(piv)

# a stone lantern in the courtyard, a flame inside
sl = Batch()
SLX, SLY = 2.0, 1.3
sl.cbox(SLX, SLY, 0.08, 0.7, 0.7, 0.16)
sl.cyl(SLX, SLY, 0.16, 0.3, 0.3, 0.24, seg=8)
sl.cyl(SLX, SLY, 0.3, 1.15, 0.12, 0.11, seg=8)
sl.cbox(SLX, SLY, 1.2, 0.55, 0.55, 0.1)
for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
    sl.cbox(SLX + dx * 0.21, SLY + dy * 0.21, 1.45, 0.08, 0.08, 0.4)
sl.cbox(SLX, SLY, 1.67, 0.6, 0.6, 0.05)
sl.cyl(SLX, SLY, 1.7, 1.95, 0.45, 0.08, seg=8)
sl.sphere(SLX, SLY, 2.0, 0.07)
if A.lantern_glb and os.path.exists(A.lantern_glb):     # the prop modelled in Sculta (glTF), placed here; Blender does the material
    _before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=A.lantern_glb)
    for o in set(bpy.data.objects) - _before:
        if o.type == "MESH":
            o.location = (SLX, SLY, 0)
            o.data.materials.clear()
            o.data.materials.append(M["darkstone"])
            o.name = "StoneLantern"
else:
    sl.make("StoneLantern", M["darkstone"])
fl = Batch()
fl.sphere(SLX, SLY, 1.4, 0.06, rz=0.1)
fl.make("StoneLanternFlame", M["flame"])

# bronze incense burner (ding): body, three legs, two handles, lid with a knob
ib = Batch()
IBX, IBY = HX + 0.2, 1.2
ib.cyl(IBX, IBY, 0.45, 1.0, 0.42, 0.5, seg=24)
ib.cyl(IBX, IBY, 1.0, 1.06, 0.55, 0.55, seg=24)
for k in range(3):
    a = 2 * math.pi * k / 3 + 0.3
    ib.cyl(IBX + 0.33 * math.cos(a), IBY + 0.33 * math.sin(a), 0.0, 0.5, 0.06, 0.09, seg=10)
for s in (-1, 1):
    ib.box(IBX + s * 0.38 - 0.04, IBY - 0.03, 1.06, IBX + s * 0.38 + 0.04, IBY + 0.03, 1.35)
    ib.box(IBX + s * 0.38 - 0.04, IBY - 0.03, 1.31, IBX + s * 0.25 + 0.0, IBY + 0.03, 1.36)
ib.cyl(IBX, IBY, 1.06, 1.22, 0.44, 0.18, seg=24)
ib.sphere(IBX, IBY, 1.3, 0.09)
ib.cyl(IBX, IBY, 0.0, 0.06, 0.62, 0.62, seg=24)
ib.make("IncenseBurner", M["bronze"], smooth=True)

# stone planters along the terrace front
pl = Batch()
PLANTERS = [(HX - 4.6, 2.9, 3.4), (HX + 3.4, 2.9, 3.6)]     # (centre x, y, length)
for cx, cy, ln in PLANTERS:
    pl.box(cx - ln / 2, cy - 0.35, 0, cx + ln / 2, cy + 0.35, 0.5)
    pl.box(cx - ln / 2 - 0.05, cy - 0.4, 0.5, cx + ln / 2 + 0.05, cy + 0.4, 0.58)
pl.make("Planters", M["stone"])
soil = Batch()
for cx, cy, ln in PLANTERS:
    soil.box(cx - ln / 2 + 0.06, cy - 0.3, 0.5, cx + ln / 2 - 0.06, cy + 0.3, 0.57)
soil.make("Soil", flat("Soil", (0.06, 0.04, 0.025), 0.95))

# ================================================================ Life: Poly Haven plants (CC0)
PLANT_COLL = {}


def load_plants(root):
    """Each mesh in each glTF is one variant: a collection with its base at the origin."""
    hidden = bpy.data.collections.new("PlantSources")
    sc.collection.children.link(hidden)
    vl.layer_collection.children[hidden.name].exclude = True
    for g in sorted(glob.glob(os.path.join(root, "*", "*.gltf"))):
        name = os.path.basename(os.path.dirname(g))
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=g)
        new = [o for o in bpy.data.objects if o not in before]
        variants = []
        for o in new:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            if o.type != "MESH":
                continue
            o.parent = None
            mw = o.matrix_world.copy()
            pts = np.array([mw @ v.co for v in o.data.vertices])
            lo, hi = pts.min(0), pts.max(0)
            o.data.transform(mw)
            o.matrix_world = Matrix.Identity(4)
            o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
            c = bpy.data.collections.new(f"{name}.{len(variants)}")
            hidden.children.link(c)
            c.objects.link(o)
            variants.append((c, hi[2] - lo[2]))
        PLANT_COLL[name] = variants
        print("PLANTS", name, len(variants), "variants")


def place(name, x, y, z=0.0, height=None, rot=None, var=None):
    if name not in PLANT_COLL:
        return None
    vs = PLANT_COLL[name]
    c, h = vs[var % len(vs)] if var is not None else random.choice(vs)
    e = bpy.data.objects.new(f"{c.name}.inst", None)
    e.instance_type = "COLLECTION"
    e.instance_collection = c
    e.location = (x, y, z)
    e.rotation_euler = (0, 0, random.uniform(0, 2 * math.pi) if rot is None else rot)
    if height:
        e.scale = (height / max(h, 1e-3),) * 3
    sc.collection.objects.link(e)
    return e


if os.path.isdir(A.plants):
    load_plants(A.plants)
for cx, cy, ln in PLANTERS:
    n = int(ln / 0.6)
    for i in range(n):
        x = cx - ln / 2 + 0.3 + i * (ln - 0.6) / max(n - 1, 1)
        place("shrub_02" if i % 2 == 0 else "shrub_04", x + random.uniform(-0.1, 0.1), cy + random.uniform(-0.1, 0.1),
              0.55, height=random.uniform(0.75, 1.0))
        place("periwinkle_plant", x + 0.25, cy - 0.2, 0.55, height=0.25)
# ferns and moss where the paving meets the terrace and around the stairs
for x in np.arange(HX - 8.5, 6.2, 0.9):
    if abs(x - HX) < 1.9 or any(abs(x - cx) < ln / 2 + 0.2 for cx, _, ln in PLANTERS):
        continue
    place("fern_02", x + random.uniform(-0.2, 0.2), TER_Y - 0.25, 0.0, height=random.uniform(0.35, 0.55))
for i in range(60):
    x = random.uniform(HX - 8, 6)
    y = random.choice([TER_Y - 0.06, random.uniform(-6, TER_Y - 0.4)])
    place("moss_01", x, y, 0.0, height=random.uniform(0.02, 0.05))
for x, y in ((SLX - 0.45, SLY - 0.3), (SLX + 0.4, SLY + 0.35), (IBX - 0.7, IBY + 0.3)):
    place("fern_02", x, y, 0.0, height=0.4)
    place("periwinkle_plant", x + 0.3, y - 0.2, 0.0, height=0.22)

# fallen ginkgo leaves on the paving
leaf_me = bpy.data.meshes.new("Leaf")
lv = [(0, 0, 0)] + [(0.045 * math.cos(a) * 1.2, 0.045 * math.sin(a), 0) for a in np.linspace(-0.2, math.pi + 0.2, 9)]
leaf_me.from_pydata([(x, y - 0.02, 0) for x, y, _ in lv], [], [tuple(range(len(lv)))])
leaf_me.materials.append(M["leaf"])
LEAF = bpy.data.objects.new("Leaf", leaf_me)
sc.collection.objects.link(LEAF)
LEAF.hide_render = True
LEAF.hide_viewport = True
for i in range(260):
    e = bpy.data.objects.new(f"LeafDown.{i}", leaf_me)
    r_, a_ = 4.5 * math.sqrt(random.random()), random.uniform(0, 2 * math.pi)
    e.location = (0.6 + r_ * math.cos(a_) * 1.4, -0.8 + r_ * math.sin(a_), 0.004)
    e.rotation_euler = (random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1), random.uniform(0, 6.3))
    sc.collection.objects.link(e)

# ================================================================ Life: the lion
with bpy.data.libraries.load(os.path.abspath(A.model)) as (src, dst):
    dst.objects = ["Creature"] + (["Rig"] if "Rig" in src.objects else [])
lion = next(o for o in dst.objects if o.name.startswith("Creature"))
PRE_RIG = next((o for o in dst.objects if o is not lion), None)     # a kit.py rig <name> blend already holds the Rigify rig
sc.collection.objects.link(lion)
lion.name = "Lion"

# the paint: bump from the painted strokes, lift the painted black shadows to deep brown, matte
for slot in lion.material_slots:
    nt = slot.material.node_tree
    tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    lift = node(nt, "ShaderNodeMixRGB", blend_type="LIGHTEN")
    lift.inputs[0].default_value = 1.0
    link(nt, tex.outputs["Color"], lift.inputs[1])
    lift.inputs[2].default_value = (0.07, 0.03, 0.012, 1)
    sat = node(nt, "ShaderNodeHueSaturation")
    sat.inputs["Saturation"].default_value = 1.0
    link(nt, lift.outputs[0], sat.inputs["Color"])
    link(nt, sat.outputs[0], p.inputs["Base Color"])
    bw = node(nt, "ShaderNodeRGBToBW")
    link(nt, tex.outputs["Color"], bw.inputs[0])
    link(nt, bump(nt, bw.outputs[0], 0.35, 0.006), p.inputs["Normal"])
    p.inputs["Roughness"].default_value = 0.72
    p.inputs["Specular IOR Level"].default_value = 0.3

# ---------------------------------------------------------------- rig (model frame: head +X, left +Y, up +Z)
RIG_KIND = "hand"
if A.rig == "rigify":
    try:
        sys.path.insert(0, os.path.join(KIT, "tools"))
        import rigify_rig
        if PRE_RIG is not None:
            arm = PRE_RIG
            sc.collection.objects.link(arm)
            RIG_REPORT = ["rigify rig loaded from the model blend"]
        else:
            for o in sc.objects:
                o.select_set(False)
            arm, RIG_REPORT = rigify_rig.build(lion, "quadruped", "cat", A.landmarks if os.path.exists(A.landmarks) else None)
        for line in RIG_REPORT:
            print("RIG", line)
        if not any(g.name.startswith("DEF-") for g in lion.vertex_groups):
            raise RuntimeError("no deform weights on the lion")
        for o in bpy.data.objects:
            if o.name.startswith(("WGT", "metarig")):
                o.hide_render = True
                o.hide_viewport = True
        arm.data.display_type = "STICK"
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        RIG_KIND = "rigify"
        BONE = {"spine": "chest", "tail": ["tail.001", "tail.002", "tail.003", "tail.004"]}   # Rigify controls
    except Exception as e:
        print("RIG rigify failed, using the hand rig:", e)
        for o in list(bpy.data.objects):
            if o.name.startswith(("WGT", "metarig", "rig", "Rig")) and o is not lion:
                bpy.data.objects.remove(o)
        lion.parent = None
        lion.modifiers.clear() if hasattr(lion.modifiers, "clear") else None
        lion.vertex_groups.clear()
if RIG_KIND == "hand":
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


    def bone(name, head, tail, parent=None, deform=True, connect=False):
        b = eb.new(name)
        b.head, b.tail = Vector(head), Vector(tail)
        b.use_deform = deform
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b


    # landmarks read off orthographic views of the mesh (10 cm grid)
    bone("root", (0, 0, 0), (-0.5, 0, 0), deform=False)
    bone("hips", (-0.05, 0, 1.0), (-0.42, 0, 1.0), "root")
    bone("spine", (-0.05, 0, 1.0), (0.3, 0, 1.05), "root")
    bone("chest", (0.3, 0, 1.05), (0.5, 0, 1.15), "spine", connect=True)
    bone("neck", (0.5, 0, 1.15), (0.6, 0, 1.45), "chest", connect=True)
    bone("head", (0.6, 0, 1.45), (0.95, 0, 1.55), "neck", connect=True)
    bone("jaw", (0.62, 0, 1.42), (0.83, 0, 1.31), "head")
    for side, s in (("L", 1), ("R", -1)):
        bone(f"brow.{side}", (0.68, s * 0.1, 1.66), (0.78, s * 0.1, 1.66), "head")
    LEG = {   # thigh top, knee/elbow, ankle/wrist, toe
        "FL": [(0.38, 0.25, 1.0), (0.46, 0.25, 0.66), (0.66, 0.27, 0.3), (0.82, 0.28, 0.04)],
        "FR": [(0.38, -0.25, 1.0), (0.42, -0.25, 0.67), (0.5, -0.26, 0.31), (0.65, -0.28, 0.04)],
        "BL": [(-0.3, 0.22, 0.95), (-0.42, 0.22, 0.6), (-0.68, 0.22, 0.33), (-0.56, 0.25, 0.04)],
        "BR": [(-0.3, -0.22, 0.95), (-0.28, -0.22, 0.6), (-0.3, -0.22, 0.3), (-0.13, -0.24, 0.04)],
    }
    for tag, (a, k, an, toe) in LEG.items():
        parent = "chest" if tag[0] == "F" else "hips"
        bone(f"thigh.{tag}", a, k, parent)
        bone(f"shin.{tag}", k, an, f"thigh.{tag}", connect=True)
        bone(f"paw.{tag}", an, toe, f"shin.{tag}", connect=True)
    TAILP = [(-0.42, 0, 1.05), (-0.64, 0, 1.0), (-0.79, 0, 1.24), (-0.72, 0, 1.5), (-0.46, 0, 1.6)]
    TAIL = []
    for i in range(len(TAILP) - 1):
        bone(f"tail.{i}", TAILP[i], TAILP[i + 1], "hips" if i == 0 else f"tail.{i - 1}", connect=i > 0)
        TAIL.append(f"tail.{i}")
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"

    # skin by bone heat; any vertex heat leaves out goes to its nearest bone
    for o in sc.objects:
        o.select_set(False)
    lion.select_set(True)
    arm.select_set(True)
    vl.objects.active = arm
    with bpy.context.temp_override(active_object=arm, selected_objects=[lion, arm], selected_editable_objects=[lion, arm]):
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    groups = {g.index: g.name for g in lion.vertex_groups}
    deform = [b.name for b in arm.data.bones if b.use_deform]
    missing = [v.index for v in lion.data.vertices if sum(g.weight for g in v.groups if groups.get(g.group) in deform) < 1e-3]
    if missing:
        segs = [(n, arm.data.bones[n].head_local, arm.data.bones[n].tail_local) for n in deform]

        def seg_d(p, a, b):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
            return (p - (a + ab * t)).length
        for vi in missing:
            p = lion.data.vertices[vi].co
            n = min(segs, key=lambda s: seg_d(p, s[1], s[2]))[0]
            vg = lion.vertex_groups.get(n) or lion.vertex_groups.new(name=n)
            vg.add([vi], 1.0, "REPLACE")
    print("WEIGHTS", len(lion.data.vertices), "verts,", len(missing), "filled by nearest bone")
    BONE = {"spine": "spine", "tail": TAIL}
print("RIG used:", RIG_KIND)

# stand the lion in the courtyard facing -Y
arm.rotation_euler = (0, 0, math.radians(-118))   # flank to the camera: the sharpest side of the paint

# ================================================================ animation: blocking poses, then splines
def arm_q(bname, axis, deg):
    """A rotation about an axis given in the rig's own frame, as the bone's local rotation."""
    B = arm.data.bones[bname].matrix_local.to_quaternion()
    return B.inverted() @ Quaternion(Vector(axis), math.radians(deg)) @ B


def pose(bname, sec, *rots, scale=None):
    pb = arm.pose.bones[bname]
    q = Quaternion()
    for axis, deg in rots:
        q = arm_q(bname, axis, deg) @ q
    pb.rotation_quaternion = q
    pb.keyframe_insert("rotation_quaternion", frame=T(sec))
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert("scale", frame=T(sec))


Z, Y, X = (0, 0, 1), (0, 1, 0), (1, 0, 0)
# The paint is sharpest within about 30 degrees of a side view, so the face stays 55-65 degrees off the
# camera: the lion lifts its head to the lanterns and roars upward, in three-quarter profile.
LOOK = 7
KEYS = {
    "neck": [(0.0, []), (1.0, []), (2.0, [(Z, LOOK * 0.4), (Y, -7)]), (2.45, [(Z, LOOK * 0.4), (Y, -11)]),
             (2.8, [(Z, LOOK * 0.45), (Y, -4)]), (3.5, [(Z, LOOK * 0.45), (Y, -5)]), (4.3, [(Z, LOOK * 0.4), (Y, -3)]),
             (5.0, [(Z, LOOK * 0.4), (Y, -3)])],
    "head": [(0.0, [(Z, -4)]), (1.0, [(Z, -4)]), (2.0, [(Z, LOOK * 0.6), (Y, -9)]), (2.45, [(Z, LOOK * 0.6), (Y, -16)]),
             (2.8, [(Z, LOOK * 0.6), (Y, -10)]), (3.5, [(Z, LOOK * 0.62), (Y, -11), (X, 3)]),
             (4.3, [(Z, LOOK * 0.6), (Y, -4)]), (5.0, [(Z, LOOK * 0.6), (Y, -4)])],
    "jaw": [(0.0, []), (2.45, []), (2.8, [(Y, 18)]), (3.5, [(Y, 16)]), (4.0, [(Y, 2)]), (5.0, [])],
    "brow.L": [(0.0, []), (2.0, [(Y, 6)]), (2.8, [(Y, 14)]), (3.5, [(Y, 14)]), (4.3, [(Y, 6)]), (5.0, [(Y, 6)])],
    "brow.R": [(0.0, []), (2.0, [(Y, 6)]), (2.8, [(Y, 14)]), (3.5, [(Y, 14)]), (4.3, [(Y, 6)]), (5.0, [(Y, 6)])],
    "chest": [(0.0, []), (2.45, [(Y, -3)]), (2.8, [(Y, 2)]), (3.5, [(Y, 2)]), (4.3, []), (5.0, [])],
}
for bname, keys in KEYS.items():
    for sec, rots in keys:
        pose(bname, sec, *rots)
# breathing (spine) and the tail's slow sway: overlapping waves, so it reads as alive
for f in range(1, N + 1, 3):
    sec = (f - 1) / A.fps * (5.0 / A.seconds)
    br = 1.0 + 0.012 * math.sin(2 * math.pi * sec / 2.2) + (0.02 if 2.3 < sec < 2.8 else 0.0)
    arm.pose.bones[BONE["spine"]].scale = (br, 1.0, br)
    arm.pose.bones[BONE["spine"]].keyframe_insert("scale", frame=f)
    for i, tb in enumerate(BONE["tail"]):
        sway = 7 * math.sin(2 * math.pi * (sec / 2.6) - i * 0.7)
        lift = 3 * math.sin(2 * math.pi * (sec / 3.1) - i * 0.5)
        if 2.8 < sec < 3.6:
            sway *= 1.25
        q = arm_q(tb, Z, sway) @ arm_q(tb, Y, -lift)
        arm.pose.bones[tb].rotation_quaternion = q
        arm.pose.bones[tb].keyframe_insert("rotation_quaternion", frame=f)


def fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    if hasattr(ad.action, "fcurves") and ad.action.fcurves is not None:
        try:
            return list(ad.action.fcurves)
        except Exception:
            pass
    return [fc for layer in ad.action.layers for strip in layer.strips for cb in strip.channelbags for fc in cb.fcurves]


for fc in fcurves(arm):
    for kp in fc.keyframe_points:
        if A.blocking and "tail" not in fc.data_path and "spine" not in fc.data_path:
            kp.interpolation = "CONSTANT"
        else:
            kp.interpolation = "BEZIER"
            kp.easing = "AUTO"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

# lanterns: a slow sway, then the roar's gust pushes them away from the lion
for i, piv in enumerate(LANTERNS):
    ph = random.uniform(0, 6.3)
    for f in range(1, N + 1, 2):
        sec = (f - 1) / A.fps * (5.0 / A.seconds)
        base = 2.0 * math.sin(2 * math.pi * sec / 2.4 + ph)
        gust = 0.0
        if sec > 2.85:
            dt = sec - 2.85
            gust = 14.0 * math.exp(-dt * 1.4) * math.sin(2 * math.pi * dt / 1.6 + 0.6) + 6.0 * math.exp(-dt * 2)
        piv.rotation_euler = (math.radians(base + gust), math.radians(0.5 * base), 0)
        piv.keyframe_insert("rotation_euler", frame=f)

# ================================================================ Air: haze, incense smoke, dust, blown leaves
hm = bpy.data.materials.new("Haze")
hm.use_nodes = True
hn = hm.node_tree
hn.nodes.clear()
hout = node(hn, "ShaderNodeOutputMaterial")
vs = node(hn, "ShaderNodeVolumePrincipled")
vs.inputs["Color"].default_value = (1.0, 0.82, 0.62, 1)
vs.inputs["Anisotropy"].default_value = 0.55
tcz = node(hn, "ShaderNodeTexCoord")
sepz = node(hn, "ShaderNodeSeparateXYZ")
link(hn, tcz.outputs["Generated"], sepz.inputs[0])     # Eevee volumes read Generated (0..1 over the box)
fall = node(hn, "ShaderNodeMapRange")
link(hn, sepz.outputs["Z"], fall.inputs[0])
fall.inputs[1].default_value, fall.inputs[2].default_value = 0.0, 0.85
fall.inputs[3].default_value, fall.inputs[4].default_value = 0.0035, 0.0006    # light, thicker near the paving (rule 6)
link(hn, fall.outputs[0], vs.inputs["Density"])
link(hn, vs.outputs[0], hout.inputs["Volume"])
hb = Batch()
hb.box(-12, -9, 0, 9, 13, 7)
hob = hb.make("Haze", hm)
hob.visible_shadow = False

# incense smoke: a column of volume, noise rising through it
sm = bpy.data.materials.new("Smoke")
sm.use_nodes = True
snt = sm.node_tree
snt.nodes.clear()
sout = node(snt, "ShaderNodeOutputMaterial")
svs = node(snt, "ShaderNodeVolumePrincipled")
svs.inputs["Color"].default_value = (0.75, 0.72, 0.7, 1)
tcs = node(snt, "ShaderNodeTexCoord")
# Generated runs 0..1 over the 0.8 x 0.8 x 2.6 box: centre it and bring it back to metres
gen = node(snt, "ShaderNodeMapping")
link(snt, tcs.outputs["Generated"], gen.inputs["Vector"])
gen.inputs["Location"].default_value = (-0.4, -0.4, 0.0)
gen.inputs["Scale"].default_value = (0.8, 0.8, 2.6)
gen.vector_type = "POINT"
mp = node(snt, "ShaderNodeMapping")
link(snt, gen.outputs[0], mp.inputs["Vector"])
mp.inputs["Scale"].default_value = (3.0, 3.0, 1.2)
for f, zoff in ((1, 0.0), (N, -0.55 * A.seconds)):
    mp.inputs["Location"].default_value = (0, 0, zoff)
    mp.inputs["Location"].keyframe_insert("default_value", frame=f)
for fc in fcurves(snt):
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
sn = node(snt, "ShaderNodeTexNoise", Scale=2.5, Detail=6.0, Roughness=0.6)
sn.inputs["Distortion"].default_value = 1.5
link(snt, mp.outputs[0], sn.inputs["Vector"])
wisp = ramp(snt, sn.outputs["Fac"], [(0.5, (0, 0, 0)), (0.7, (1, 1, 1))])
sep2 = node(snt, "ShaderNodeSeparateXYZ")
link(snt, gen.outputs[0], sep2.inputs[0])
radial = node(snt, "ShaderNodeVectorMath", operation="LENGTH")
cxy = node(snt, "ShaderNodeCombineXYZ")
link(snt, sep2.outputs["X"], cxy.inputs[0])
link(snt, sep2.outputs["Y"], cxy.inputs[1])
link(snt, cxy.outputs[0], radial.inputs[0])
rad = node(snt, "ShaderNodeMapRange")
link(snt, radial.outputs["Value"], rad.inputs[0])
rad.inputs[1].default_value, rad.inputs[2].default_value = 0.05, 0.3
rad.inputs[3].default_value, rad.inputs[4].default_value = 1.0, 0.0
ht = node(snt, "ShaderNodeMapRange")
link(snt, sep2.outputs["Z"], ht.inputs[0])
ht.inputs[1].default_value, ht.inputs[2].default_value = 0.0, 2.6
ht.inputs[3].default_value, ht.inputs[4].default_value = 1.0, 0.0
d1 = node(snt, "ShaderNodeMath", operation="MULTIPLY")
link(snt, wisp, d1.inputs[0])
link(snt, rad.outputs[0], d1.inputs[1])
d2 = node(snt, "ShaderNodeMath", operation="MULTIPLY")
link(snt, d1.outputs[0], d2.inputs[0])
link(snt, ht.outputs[0], d2.inputs[1])
d3 = node(snt, "ShaderNodeMath", operation="MULTIPLY")
link(snt, d2.outputs[0], d3.inputs[0])
d3.inputs[1].default_value = 3.0
link(snt, d3.outputs[0], svs.inputs["Density"])
link(snt, svs.outputs[0], sout.inputs["Volume"])
smb = Batch()
smb.box(-0.4, -0.4, 0, 0.4, 0.4, 2.6)
smo = smb.make("IncenseSmoke", sm)
smo.location = (IBX, IBY, 1.3)
smo.visible_shadow = False

# leaves lifted by the roar: particles resting on the paving, a wind field switches on at the roar
em_me = bpy.data.meshes.new("LeafEmitter")
em_me.from_pydata([(-2.2, -1.6, 0.02), (2.2, -1.6, 0.02), (2.2, 1.6, 0.02), (-2.2, 1.6, 0.02)], [], [(0, 1, 2, 3)])
em = bpy.data.objects.new("LeafEmitter", em_me)
sc.collection.objects.link(em)
em.location = (0.4, -2.6, 0)
em.hide_render = True
mod = em.modifiers.new("Leaves", "PARTICLE_SYSTEM")
ps = mod.particle_system.settings
ps.count = 160
ps.frame_start, ps.frame_end = 1, 1
ps.lifetime = N + 10
ps.emit_from = "FACE"
ps.normal_factor = 0.0
ps.render_type = "OBJECT"
ps.instance_object = LEAF
ps.particle_size = 1.0
ps.size_random = 0.4
ps.use_rotations = True
ps.rotation_mode = "NOR"
ps.phase_factor_random = 2.0
ps.use_dynamic_rotation = True
ps.angular_velocity_mode = "RAND"
ps.angular_velocity_factor = 6.0
ps.effector_weights.gravity = 0.15
ps.drag_factor = 0.6
ps.damping = 0.0
setattr_safe(ps, "use_die_on_collision", False)
LEAF.hide_render = False
LEAF.location = (0, 0, -50)                    # the template stays out of sight
bpy.ops.object.effector_add(type="WIND", location=(0.2, 0.2, 0.3))
wind = bpy.context.active_object
wind.name = "RoarGust"
wind.rotation_euler = (math.radians(-95), 0, math.radians(30))   # blowing out from the lion, slightly up
wind.field.flow = 0.6
wind.field.noise = 2.0
for sec, s in ((0.0, 0.0), (2.78, 0.0), (2.9, 60.0), (3.5, 30.0), (4.2, 0.0), (5.0, 0.0)):
    wind.field.strength = s
    wind.field.keyframe_insert("strength", frame=T(sec))
# the floor holds the resting leaves up
floor_c = Batch()
floor_c.mesh([(-6, -9, 0), (6, -9, 0), (6, 4, 0), (-6, 4, 0)], [(0, 1, 2, 3)])
fco = floor_c.make("FloorCollider", M["granite"])
fco.hide_render = True
fco.modifiers.new("Collision", "COLLISION")
fco.collision.damping_factor = 0.9
fco.collision.friction_factor = 0.8

# dust motes drifting in the sun
dm_me = bpy.data.meshes.new("Mote")
bm_ = Batch()
bm_.sphere(0, 0, 0, 0.006, seg=6, rings=4)
dm_me.from_pydata(bm_.v, [], bm_.f)
dm_me.materials.append(flat("Mote", (1.0, 0.85, 0.6), 0.5, emit=(1.0, 0.75, 0.45), emit_strength=4.0))
MOTE = bpy.data.objects.new("Mote", dm_me)
sc.collection.objects.link(MOTE)
MOTE.location = (0, 0, -50)
de_me = bpy.data.meshes.new("MoteVolume")
dbx = Batch()
dbx.box(-2.5, -3.5, 0.2, 3.0, 2.0, 3.0)
de_me.from_pydata(dbx.v, [], dbx.f)
de = bpy.data.objects.new("MoteVolume", de_me)
sc.collection.objects.link(de)
de.hide_render = True
dmod = de.modifiers.new("Motes", "PARTICLE_SYSTEM")
dps = dmod.particle_system.settings
dps.count = 500
dps.frame_start = dps.frame_end = 1
dps.lifetime = N + 10
dps.emit_from = "VOLUME"
dps.normal_factor = 0.0
dps.render_type = "OBJECT"
dps.instance_object = MOTE
dps.particle_size = 1.0
dps.size_random = 0.6
dps.brownian_factor = 0.04
dps.effector_weights.gravity = 0.0
dps.drag_factor = 0.5

# ================================================================ Light (only here: rule 1) + sky
r = sc.render
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
EEVEE = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"

to_sun = Vector((0.78, 0.48, 0.30)).normalized()       # low sun from the lion's left and behind the camera's right
GOLD = (1.0, 0.66, 0.36)
sun_d = bpy.data.lights.new("LGT_Key_Sun", "SUN")
sun_d.energy, sun_d.color, sun_d.angle = 6.5, GOLD, math.radians(1.0)
sun = bpy.data.objects.new("LGT_Key_Sun", sun_d)
sc.collection.objects.link(sun)
sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()

# rule 10: a soft warm key on the lion's face from the camera side, a cool rim from behind
for name, loc, energy, color, size in (("LGT_Face_Key", (2.4, -3.2, 2.4), 70.0, (1.0, 0.78, 0.55), 1.6),
                                       ("LGT_Rim", (-2.2, 1.8, 3.2), 160.0, (0.6, 0.7, 1.0), 1.2)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = energy, color, size
    lo = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0.1, -0.5, 1.4)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
# lantern glow on the facade
for piv in LANTERNS:
    ld = bpy.data.lights.new("LGT_Lantern", "POINT")
    ld.energy, ld.color = 45.0, (1.0, 0.3, 0.08)
    setattr_safe(ld, "shadow_soft_size", 0.3)
    lo = bpy.data.objects.new("LGT_Lantern", ld)
    sc.collection.objects.link(lo)
    lo.parent = piv
    lo.location = (0, 0, -1.25)
ld = bpy.data.lights.new("LGT_StoneLantern", "POINT")
ld.energy, ld.color = 25.0, (1.0, 0.5, 0.15)
lo = bpy.data.objects.new("LGT_StoneLantern", ld)
sc.collection.objects.link(lo)
lo.location = (SLX, SLY, 1.4)

# world: a dusk sky for the camera and reflections, flat ambient for everything else (rule 4)
wd = bpy.data.worlds.new("Dusk")
sc.world = wd
wd.use_nodes = True
wn = wd.node_tree
wn.nodes.clear()
wout = node(wn, "ShaderNodeOutputWorld")
tcw = node(wn, "ShaderNodeTexCoord")
dirn = node(wn, "ShaderNodeVectorMath", operation="NORMALIZE")
link(wn, tcw.outputs["Generated"], dirn.inputs[0])
sepw = node(wn, "ShaderNodeSeparateXYZ")
link(wn, dirn.outputs[0], sepw.inputs[0])
sky = ramp(wn, sepw.outputs["Z"], [(0.0, (1.0, 0.55, 0.22)), (0.08, (0.95, 0.50, 0.30)), (0.25, (0.55, 0.38, 0.45)),
                                    (0.55, (0.18, 0.20, 0.42)), (1.0, (0.06, 0.08, 0.22))])
sund = node(wn, "ShaderNodeVectorMath", operation="DOT_PRODUCT")
link(wn, dirn.outputs[0], sund.inputs[0])
sund.inputs[1].default_value = to_sun
glow = node(wn, "ShaderNodeMath", operation="POWER")
link(wn, sund.outputs["Value"], glow.inputs[0])
glow.inputs[1].default_value = 18.0
gm = node(wn, "ShaderNodeMixRGB", blend_type="ADD")
link(wn, glow.outputs[0], gm.inputs[0])
link(wn, sky, gm.inputs[1])
gm.inputs[2].default_value = (1.0, 0.7, 0.35, 1)
cl = node(wn, "ShaderNodeTexNoise", Scale=2.2, Detail=8.0, Roughness=0.6)
mpw = node(wn, "ShaderNodeMapping")
mpw.inputs["Scale"].default_value = (1.0, 1.0, 4.0)
link(wn, dirn.outputs[0], mpw.inputs["Vector"])
link(wn, mpw.outputs[0], cl.inputs["Vector"])
cmask = node(wn, "ShaderNodeMapRange")
link(wn, cl.outputs["Fac"], cmask.inputs[0])
cmask.inputs[1].default_value, cmask.inputs[2].default_value = 0.5, 0.68
hz = node(wn, "ShaderNodeMapRange")
link(wn, sepw.outputs["Z"], hz.inputs[0])
hz.inputs[1].default_value, hz.inputs[2].default_value = 0.03, 0.25
cm2 = node(wn, "ShaderNodeMath", operation="MULTIPLY")
link(wn, cmask.outputs[0], cm2.inputs[0])
link(wn, hz.outputs[0], cm2.inputs[1])
cmix = node(wn, "ShaderNodeMixRGB", blend_type="MIX")
link(wn, cm2.outputs[0], cmix.inputs[0])
link(wn, gm.outputs[0], cmix.inputs[1])
cmix.inputs[2].default_value = (1.0, 0.55, 0.42, 1)              # clouds lit pink-gold from below
bg = node(wn, "ShaderNodeBackground")
link(wn, cmix.outputs[0], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
amb = node(wn, "ShaderNodeBackground")
amb.inputs["Color"].default_value = (0.16, 0.15, 0.17, 1)
amb.inputs["Strength"].default_value = 1.0
lp = node(wn, "ShaderNodeLightPath")
mx = node(wn, "ShaderNodeMath", operation="MAXIMUM")
link(wn, lp.outputs["Is Camera Ray"], mx.inputs[0])
link(wn, lp.outputs["Is Glossy Ray"], mx.inputs[1])
wmix = node(wn, "ShaderNodeMixShader")
link(wn, mx.outputs[0], wmix.inputs[0])
link(wn, amb.outputs[0], wmix.inputs[1])
link(wn, bg.outputs[0], wmix.inputs[2])
link(wn, wmix.outputs[0], wout.inputs["Surface"])

# ================================================================ camera: slow push in, a shake on the roar
cam_d = bpy.data.cameras.new("CAM_Guardian")
cam_d.lens = 30
cam_d.sensor_fit = "VERTICAL"
cam_d.sensor_height = 24
cam_d.clip_end = 300
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("CAM_Guardian", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
focus = bpy.data.objects.new("CAM_Focus", None)
sc.collection.objects.link(focus)
cam_d.dof.focus_object = focus
start_loc, end_loc = Vector((3.3, -4.9, 0.72)), Vector((2.7, -4.0, 0.86))
start_look, end_look = Vector((0.15, -0.3, 1.18)), Vector((0.2, -0.5, 1.3))
rng = random.Random(5)
for f in range(1, N + 1):
    sec = (f - 1) / A.fps * (5.0 / A.seconds)
    t = sec / 5.0
    e = t * t * (3 - 2 * t)
    loc = start_loc.lerp(end_loc, e)
    look = start_look.lerp(end_look, e)
    if 2.85 < sec < 3.7:
        amp = 0.018 * math.exp(-(sec - 2.85) * 3.0)
        loc += Vector((rng.uniform(-amp, amp), rng.uniform(-amp, amp), rng.uniform(-amp, amp)))
    cam.location = loc
    cam.rotation_euler = (look - loc).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    focus.location = Vector((-0.1, -0.45, 1.55)) if sec > 1.6 else Vector((0.1, -0.2, 1.3))
    focus.keyframe_insert("location", frame=f)

# ================================================================ render settings
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
if A.blocking:
    r.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (0.7, 0.7, 0.7)
    sc.display.shading.show_shadows = True
    for o in sc.objects:
        if o.name in ("Haze", "IncenseSmoke"):
            o.hide_render = True
else:
    r.engine = EEVEE
    ee = sc.eevee
    for k_, v_ in (("taa_render_samples", SAMPLES), ("use_shadows", True), ("shadow_ray_count", 1),
                   ("shadow_step_count", 6), ("use_raytracing", False), ("volumetric_tile_size", "8"),
                   ("volumetric_start", 0.3), ("volumetric_end", 40.0),
                   ("volumetric_samples", 48 if A.preset == "final" else 24), ("use_volumetric_shadows", True)):
        setattr_safe(ee, k_, v_)
sc.view_settings.view_transform = "AgX"
setattr_safe(sc.view_settings, "look", "AgX - Medium High Contrast")
setattr_safe(r, "use_motion_blur", False)
s = r.image_settings
setattr_safe(s, "media_type", "IMAGE")
s.file_format, s.color_mode, s.compression = "PNG", "RGB", 30

# particles need their simulation baked to the frames we render
sc.frame_set(1)
try:
    with bpy.context.temp_override(scene=sc):
        bpy.ops.ptcache.bake_all(bake=True)
except Exception as ex:
    print("BAKE skipped:", ex)

if A.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "guardian.blend"))

# ================================================================ render
frames_dir = os.path.join(OUT, "frames")
os.makedirs(frames_dir, exist_ok=True)
if A.frames:
    for f in [int(x) for x in A.frames.split(",")]:
        sc.frame_set(f)
        r.filepath = os.path.join(OUT, f"{'block' if A.blocking else 'still'}_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("WROTE", r.filepath)
    sys.exit(0)

r.filepath = os.path.join(frames_dir, "f_")
bpy.ops.render.render(animation=True)

# ================================================================ edit: end card + encode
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
if not A.no_overlay:
    a = T(4.3)
    try:
        t = strips.new_effect("title", "TEXT", channel=3, frame_start=a, length=N + 1 - a)
    except TypeError:
        t = strips.new_effect("title", "TEXT", channel=3, frame_start=a, frame_end=N + 1)
    t.text = A.title
    t.font_size = H * 0.034
    t.location = (0.5, 0.86)
    if os.path.exists(FONT_UI):
        setattr_safe(t, "font", bpy.data.fonts.load(FONT_UI))
    setattr_safe(t, "use_bold", True)
    setattr_safe(t, "anchor_x", "CENTER")
    setattr_safe(t, "align_x", "CENTER")
    setattr_safe(t, "anchor_y", "CENTER")
    setattr_safe(t, "use_box", True)
    setattr_safe(t, "box_color", (0.10, 0.10, 0.11, 0.78))
    setattr_safe(t, "box_margin", 0.03)
    setattr_safe(t, "box_roundness", 1.0)
    t.blend_type = "ALPHA_OVER"
er = ed.render
setattr_safe(er.image_settings, "media_type", "VIDEO")
er.image_settings.file_format = "FFMPEG"
er.ffmpeg.format = "MPEG4"
er.ffmpeg.codec = "H264"
er.ffmpeg.constant_rate_factor = "HIGH" if A.preset == "final" else "MEDIUM"
er.ffmpeg.ffmpeg_preset = "GOOD"
setattr_safe(er.ffmpeg, "audio_codec", "NONE")
er.filepath = os.path.join(OUT, "guardian.mp4")
bpy.ops.render.render(animation=True, scene=ed.name)
print("WROTE", er.filepath)
if not A.keep_frames and os.path.getsize(er.filepath) > 0:
    shutil.rmtree(frames_dir, ignore_errors=True)
