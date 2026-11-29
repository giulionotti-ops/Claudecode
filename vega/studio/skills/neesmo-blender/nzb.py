"""Neesmo Blender toolkit: real-looking shots from real assets, rendered with Cycles on CPU.

Import it at the top of a shot script run by Blender (see SKILL.md):

    import sys; sys.path.insert(0, "<this skill dir>"); import nzb
    nzb.scene(fps=15)                                  # clean scene, Cycles, filmic grade, 540x960 drafts
    nzb.hdri("assets/env.hdr", strength=0.6)           # light from a real place (python3 -m studio.assets ... hdri)
    man = nzb.human(age=35, sex="male", skin="middleage_caucasian_male", hair="short02",
                    clothes=["male_worksuit01", "shoes03"])        # MPFB (MakeHuman) human, rigged, real skin
    rifle = nzb.model("assets/model/bolt_action_rifle_7_62", loc=(0, 0, 1))   # Poly Haven glTF
    nzb.scatter("assets/model/fir_tree_01", n=60, area=(-30, 30, 5, 80), seed=1, avoid=[(-4, 4)])
    cam = nzb.camera(lens=35, loc=(0, -3, 1.6), look=(0, 0, 1.5)); nzb.key(cam, 0, loc=(0, -3, 1.6)); ...
    nzb.fog(density=0.02)                               # volumetric fog (light shafts with a sun)
    nzb.render("shots/s01", start=0.0, end=4.0)         # frames for that time span -> shots/s01.mp4

Time is in seconds everywhere; nzb converts to frames.
"""
import math
import os
import random
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Vector

S = {"fps": 15, "w": 540, "h": 960}


def args() -> dict:
    """--key value pairs after '--' on the blender command line."""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return {a[i].lstrip("-"): a[i + 1] for i in range(0, len(a) - 1, 2)}


def F(t: float) -> int:
    return int(round(t * S["fps"])) + 1


def scene(fps: int = 15, w: int = 540, h: int = 960, samples: int = 24, look: str = "AgX - Medium High Contrast"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    A = args()
    S.update(fps=int(A.get("fps", fps)), w=int(A.get("w", w)), h=int(A.get("h", h)))
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = int(A.get("samples", samples))
    s.cycles.use_adaptive_sampling = True
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 6, 3, 3
    s.cycles.transmission_bounces, s.cycles.volume_bounces = 4, 1
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = S["w"], S["h"], 100
    s.render.fps = S["fps"]
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.render.film_transparent = False
    s.render.image_settings.file_format = "PNG"
    return s


def hdri(path: str, strength: float = 1.0, rot: float = 0.0, visible: bool = True):
    w = bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(Path(path).resolve()))
    mp = nt.nodes.new("ShaderNodeMapping")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value[2] = math.radians(rot)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    w.cycles_visibility.camera = visible
    return w


def sun(energy: float = 2.0, rot=(50, 0, 30), color=(1.0, 0.97, 0.92), angle: float = 2.0):
    bpy.ops.object.light_add(type="SUN", rotation=[math.radians(r) for r in rot])
    o = bpy.context.object
    o.data.energy, o.data.color, o.data.angle = energy, color, math.radians(angle)
    return o


def light(kind: str = "AREA", energy: float = 100, loc=(0, 0, 3), look=(0, 0, 0), size: float = 1.0,
          color=(1, 1, 1)):
    bpy.ops.object.light_add(type=kind, location=loc)
    o = bpy.context.object
    o.data.energy, o.data.color = energy, color
    if kind == "AREA":
        o.data.size = size
    aim(o, look)
    return o


def aim(o, target):
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(lens: float = 35, loc=(0, -5, 1.6), look=(0, 0, 1.5), dof: float | None = None, fstop: float = 2.8,
           sensor: float = 36):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.data.lens, c.data.sensor_width = lens, sensor
    aim(c, look)
    if dof:
        c.data.dof.use_dof = True
        c.data.dof.focus_distance = dof
        c.data.dof.aperture_fstop = fstop
    bpy.context.scene.camera = c
    return c


def key(o, t: float, loc=None, rot=None, look=None, lens=None, focus=None, scale=None):
    """Keyframe an object at time t (seconds). rot in degrees; look = aim at a point."""
    f = F(t)
    if loc is not None:
        o.location = loc
        o.keyframe_insert("location", frame=f)
    if look is not None:
        aim(o, look)
        o.keyframe_insert("rotation_euler", frame=f)
    if rot is not None:
        o.rotation_euler = [math.radians(r) for r in rot]
        o.keyframe_insert("rotation_euler", frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        o.keyframe_insert("scale", frame=f)
    if lens is not None:
        o.data.lens = lens
        o.data.keyframe_insert("lens", frame=f)
    if focus is not None:
        o.data.dof.focus_distance = focus
        o.data.dof.keyframe_insert("focus_distance", frame=f)


def handheld(cam, start: float, end: float, amount: float = 0.01, rot_amount: float = 0.4, seed: int = 0):
    """Handheld shake: noise on location and rotation (amount in metres, rot in degrees)."""
    if not cam.animation_data or not cam.animation_data.action:
        cam.keyframe_insert("location", frame=F(start))
        cam.keyframe_insert("rotation_euler", frame=F(start))
    for fc in cam.animation_data.action.fcurves:
        if fc.data_path in ("location", "rotation_euler"):
            m = fc.modifiers.new("NOISE")
            m.scale = 6 + fc.array_index * 2
            m.strength = amount if fc.data_path == "location" else math.radians(rot_amount)
            m.phase = seed * 13 + fc.array_index * 7
            m.use_restricted_range = True
            m.frame_start, m.frame_end = F(start), F(end)
            m.blend_in = m.blend_out = 2


def model(folder: str, loc=(0, 0, 0), rot=(0, 0, 0), scale: float = 1.0, name: str | None = None):
    """Import a Poly Haven glTF folder (python3 -m studio.assets <video> model "...") as one parent empty."""
    f = Path(folder)
    g = next(iter(sorted(f.rglob("*.gltf"))) or [], None) if f.is_dir() else f
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(g))
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name or f.name, None)
    bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.location, root.scale = loc, (scale,) * 3
    root.rotation_euler = [math.radians(r) for r in rot]
    return root


def _instance_source(folder: str):
    """Load a model once into a hidden collection; return the collection for instancing."""
    name = "SRC_" + Path(folder).name
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    before = set(bpy.data.objects)
    f = Path(folder)
    g = next(iter(sorted(f.rglob("*.gltf"))), None) if f.is_dir() else f
    bpy.ops.import_scene.gltf(filepath=str(g))
    for o in [o for o in bpy.data.objects if o not in before]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return col


def scatter(folder: str, n: int, area=(-20, 20, 5, 60), seed: int = 0, scale=(0.8, 1.3), avoid=(),
            z: float = 0.0, tilt: float = 3.0):
    """n instances of a model over area (x0, x1, y0, y1). avoid = list of (x0, x1) bands kept clear (a road)."""
    col = _instance_source(folder)
    r = random.Random(seed)
    out = []
    while len(out) < n:
        x, y = r.uniform(area[0], area[1]), r.uniform(area[2], area[3])
        if any(a <= x <= b for a, b in avoid):
            continue
        e = bpy.data.objects.new(f"{col.name}_{len(out)}", None)
        e.instance_type, e.instance_collection = "COLLECTION", col
        e.location = (x, y, z)
        e.rotation_euler = (math.radians(r.uniform(-tilt, tilt)), math.radians(r.uniform(-tilt, tilt)),
                            r.uniform(0, 6.283))
        e.scale = (r.uniform(*scale),) * 3
        bpy.context.scene.collection.objects.link(e)
        out.append(e)
    return out


def ground(size: float = 200, tex: str | None = None, uv: float = 40, wet: float = 0.0, loc=(0, 0, 0)):
    """A ground plane; tex = a Poly Haven texture folder (studio.assets texture). wet lowers roughness."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    g = bpy.context.object
    g.data.materials.append(pbr(tex, uv=uv, wet=wet) if tex else _plain((0.05, 0.06, 0.04), 0.9))
    return g


def _plain(color, rough=0.6):
    m = bpy.data.materials.new("plain")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def pbr(folder: str, uv: float = 1.0, wet: float = 0.0, disp: float = 0.0):
    """Material from a Poly Haven texture folder: diff/rough/nor_gl(/disp) maps."""
    f = Path(folder)
    m = bpy.data.materials.new(f.name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv, uv, uv)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def tex(part, non_color=True):
        p = next((x for x in sorted(f.rglob("*")) if part in x.name.lower() and x.suffix.lower() in (".jpg", ".png", ".exr")), None)
        if not p:
            return None
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(p))
        if non_color:
            n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n
    d = tex("diff", False)
    if d:
        nt.links.new(d.outputs["Color"], b.inputs["Base Color"])
    r = tex("rough")
    if r:
        if wet:
            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            mul.inputs[1].default_value = 1 - wet
            nt.links.new(r.outputs["Color"], mul.inputs[0])
            nt.links.new(mul.outputs[0], b.inputs["Roughness"])
        else:
            nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    n = tex("nor_gl")
    if n:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def fog(density: float = 0.015, color=(0.75, 0.8, 0.82), anisotropy: float = 0.3, size: float = 120, height: float = 25):
    """Volumetric fog box over the set (needs light to show shafts)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, size / 2 - 10, height / 2))
    c = bpy.context.object
    c.scale = (size, size, height)
    c.name = "fog"
    m = bpy.data.materials.new("fog")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Density"].default_value = density
    v.inputs["Color"].default_value = (*color, 1)
    v.inputs["Anisotropy"].default_value = anisotropy
    nt.links.new(v.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    c.data.materials.append(m)
    c.visible_shadow = False
    return c


# ---------- humans (MPFB / MakeHuman, CC0 assets) ----------

def _mpfb():
    import addon_utils
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    return HumanService


def human(age: float = 35, sex: str = "male", skin: str = "middleage_caucasian_male", hair: str | None = "short02",
          clothes=("male_worksuit01", "shoes03"), eyebrows: str = "eyebrow001", eyes: str = "brown",
          muscle: float = 0.55, weight: float = 0.5, height: float = 0.55, proportions: float = 0.6,
          race=(0.0, 0.0, 1.0), loc=(0, 0, 0), rot_z: float = 0.0, rig: str = "default", name: str = "human"):
    """A rigged MakeHuman human with real skin textures. Returns (basemesh, armature).
    Asset names are folder names in the MPFB data dir (skins/, hair/, clothes/, eyebrows/; see list_assets()).
    race = (asian, african, caucasian)."""
    HS = _mpfb()
    a = 0.1875 + (age - 1) / 24 * (0.5 - 0.1875) if age < 25 else 0.5 + (age - 25) / 65 * 0.5
    info = HS._create_default_human_info_dict()
    info["phenotype"].update(gender=1.0 if sex == "male" else 0.0, age=min(1.0, a), muscle=muscle, weight=weight,
                             height=height, proportions=proportions,
                             race={"asian": race[0], "african": race[1], "caucasian": race[2]})
    fr = lambda n: f"{n}/{n}.mhclo"
    info.update(name=name, rig=rig, eyes=fr("high-poly"), eyebrows=fr(eyebrows), eyelashes=fr("eyelashes01"),
                teeth=fr("teeth_base"), tongue=fr("tongue01"), hair=fr(hair) if hair else "",
                clothes=[fr(c) for c in clothes], skin_mhmat=f"{skin}/{skin}.mhmat", skin_material_type="ENHANCED_SSS",
                eyes_material_type="MAKESKIN")
    st = HS.get_default_deserialization_settings()
    st.update(load_clothes=True)
    bm = HS.deserialize_from_dict(info, st)
    arm = bm.parent if bm.parent and bm.parent.type == "ARMATURE" else None
    top = arm or bm
    top.location = loc
    top.rotation_euler[2] = math.radians(rot_z)
    return bm, arm


def list_assets() -> dict:
    """Folder names of the MPFB assets installed: {kind: [names]}."""
    root = Path(bpy.utils.extension_path_user("bl_ext.user_default.mpfb", create=False)) / "data"
    return {k.name: sorted(p.name for p in k.iterdir() if p.is_dir()) for k in root.iterdir() if k.is_dir()}


def bone(arm, name: str, t: float, rot=(0, 0, 0), mode: str = "XYZ"):
    """Pose one bone at time t (degrees, local)."""
    b = arm.pose.bones[name]
    b.rotation_mode = mode
    b.rotation_euler = [math.radians(r) for r in rot]
    b.keyframe_insert("rotation_euler", frame=F(t))


def bones(arm) -> list[str]:
    return [b.name for b in arm.pose.bones]


# ---------- render ----------

def render(out: str, start: float, end: float, still: float | None = None):
    """Render [start, end) seconds to <out>/%04d.png then <out>.mp4. still=t renders one PNG (<out>.png) to look."""
    s = bpy.context.scene
    A = args()
    if "still" in A:
        still = float(A["still"])
    if still is not None:
        s.frame_set(F(still))
        s.render.filepath = str(Path(out).resolve()) + ".png"
        bpy.ops.render.render(write_still=True)
        print("NZB_STILL", s.render.filepath)
        return
    s.frame_start, s.frame_end = F(start), max(F(start), F(end) - 1)
    d = Path(out).resolve()
    d.mkdir(parents=True, exist_ok=True)
    s.render.filepath = str(d) + "/"
    s.render.use_overwrite = False     # resume a killed render
    bpy.ops.render.render(animation=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(S["fps"]), "-start_number", str(s.frame_start),
                    "-i", str(d / "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
                    str(d) + ".mp4"], check=True)
    print("NZB_DONE", str(d) + ".mp4")
