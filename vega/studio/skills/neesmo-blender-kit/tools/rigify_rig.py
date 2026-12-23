"""Rig a creature mesh with Blender's built-in Rigify (run inside Blender, or import build() from a scene).

blender -b --factory-startup -P tools/rigify_rig.py -- \
    --blend assets/creature.blend --out assets/creature_rigified.blend \
    [--object Creature] [--kind quadruped|human] [--metarig cat|wolf|horse] [--landmarks lm.json]

What it does
1. adds the Rigify metarig that fits the kind: quadruped (cat by default: wolf and horse also work; the cat
   has the right claws-and-hock legs for a lion, dog, fox...) or human;
2. turns it to the kit's frame (head +X, left +Y, up +Z) and fits it to the mesh: bounding boxes first, then the
   landmarks file, which moves named bones to exact joints read off the mesh (see assets/shishi_landmarks.json);
3. slims the metarig (fingers, toes' digits and the many face bones go; the jaw stays, extra controls such as
   brows or ears come from the landmarks file) so the weights stay clean;
4. generates the rig (bpy.ops.pose.rigify_generate): IK/FK limbs, spine, neck, tail, controls on bone layers;
5. skins the mesh with automatic weights. If that throws, envelope weights; any vertex still unweighted goes
   to its nearest deforming bone (the kit's older rule). Weights are reported.
Licence: Rigify ships with Blender (GPL-3.0-or-later, part of Blender; rigs you make are yours).

Landmarks file (JSON, all in the creature's frame, metres):
  {"fit": {"leg_spread": 0.28},                      # leg x-position as a fraction of the mesh width
   "bones": {"upper_arm.L": [[x,y,z],[x,y,z]], ...}, # head and tail of a metarig bone
   "delete": ["Breast.C"],                            # more bones to drop
                                                      # ("face*" drops that bone and all bones under it)
   "extra": [{"name": "brow.L", "head": [..], "tail": [..], "parent": "spine.006", "type": "basic.super_copy"}]}
"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

METARIGS = {
    "quadruped": "armature_{metarig}_metarig_add",
    "human": "armature_human_metarig_add",
}
# bones we drop on every slim: fingers/digits, face detail and the soft "copy" helper bones
SLIM_PREFIXES = ("lid", "lip", "brow", "nose", "chin", "ear", "tongue", "teeth", "eye", "cheek", "temple",
                 "forehead", "jaw.", "f_palm", "f_pinky", "f_index", "f_middle", "f_ring", "r_palm", "r_pinky",
                 "r_index", "r_middle", "r_ring", "palm", "thumb", "f_thumb", "breast", "belly", "pelvis.C",
                 "Breast", "teeth")


def enable_rigify():
    try:
        bpy.ops.preferences.addon_enable(module="rigify")
    except Exception:
        import addon_utils
        addon_utils.enable("rigify", default_set=False)
    import rigify  # noqa: F401  (raises if the add-on is missing)


def _mesh_bounds(mesh):
    co = np.array([mesh.matrix_world @ v.co for v in mesh.data.vertices])
    return np.percentile(co, 0.5, axis=0), np.percentile(co, 99.5, axis=0), co


def _set(eb, name, head, tail):
    b = eb.get(name)
    if b is not None:
        b.head, b.tail = Vector(head), Vector(tail)
    return b


def fit_metarig(arm, mesh, kind, lm):
    """Turn the metarig to the kit's frame and fit it to the mesh, then apply the landmarks."""
    # metarig faces -Y with its left on +X: turn +90 deg about Z so it faces +X with its left on +Y
    arm.rotation_euler = (0, 0, math.radians(90))
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    lo, hi, _ = _mesh_bounds(mesh)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    pts = np.array([p[:] for b in eb for p in (b.head, b.tail)])
    mlo, mhi = pts.min(0), pts.max(0)
    # x: metarig end to end -> mesh end to end; z: ground to head top -> ground to 97% of the mesh height
    fx = (hi[0] - lo[0]) / max(mhi[0] - mlo[0], 1e-6)
    fz = (hi[2] - max(lo[2], 0.0)) * 0.97 / max(mhi[2] - mlo[2], 1e-6)
    if kind == "human":
        fy = (hi[1] - lo[1]) / max(mhi[1] - mlo[1], 1e-6)               # arm span to mesh span
        cx = (lo[0] + hi[0]) / 2 - fz * (mlo[0] + mhi[0]) / 2
        ox, oy = cx, 0.0
    else:
        spread = lm.get("fit", {}).get("leg_spread", 0.3)
        legx = max(abs(b.head[1]) for b in eb if b.name.startswith(("thigh", "upper_arm")) and abs(b.head[1]) > 1e-4)
        fy = spread * (hi[1] - lo[1]) / legx
        ox, oy = lo[0] - fx * mlo[0], 0.0
    for b in eb:
        for attr in ("head", "tail"):
            p = getattr(b, attr)
            setattr(b, attr, Vector((ox + (fx if kind != "human" else fz) * p[0],
                                     oy + fy * p[1],
                                     max(lo[2], 0.0) + fz * (p[2] - mlo[2]))))
    bpy.ops.object.mode_set(mode="OBJECT")
    return eb


def slim_and_landmarks(arm, lm, kind):
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    # landmarks first (exact joints), so deleted bones' children can still be placed
    for name, (h, t) in lm.get("bones", {}).items():
        _set(eb, name, h, t)
    if kind == "quadruped":
        drop = [b.name for b in eb if b.name.startswith(SLIM_PREFIXES) or b.name in ("face", "forehead.L", "forehead.R")]
        drop += [n for n in ("shoulder.L", "shoulder.R") if n in eb]
        keep_jaw = "jaw" in eb
        drop = [n for n in drop if n != "jaw"]
    else:
        drop = []                                     # the human metarig is left whole: it is already a body rig
        keep_jaw = True
    for n in lm.get("delete", []):
        if n.endswith("*"):                           # "face*" = that bone and everything under it
            top = eb.get(n[:-1])
            drop += [top.name] + [c.name for c in top.children_recursive] if top else []
        else:
            drop.append(n)
    # reparent the children of what goes (to the nearest kept ancestor) before deleting
    drop_set = set(drop)
    for b in eb:
        if b.name in drop_set:
            continue
        p = b.parent
        while p is not None and p.name in drop_set:
            p = p.parent
        if (p.name if p else None) != (b.parent.name if b.parent else None):
            b.use_connect = False
            b.parent = p
    for n in drop:
        if n in eb:
            eb.remove(eb[n])
    # a jaw that lost its 'face' parent hangs from the head; and it needs a rig type to survive generation
    if "jaw" in eb and keep_jaw and kind == "quadruped":
        eb["jaw"].parent = eb["spine.006"] if "spine.006" in eb else eb["jaw"].parent
        eb["jaw"].use_connect = False
        arm.pose.bones["jaw"].rigify_type = "basic.super_copy"
    for ex in lm.get("extra", []):
        b = eb.new(ex["name"])
        b.head, b.tail = Vector(ex["head"]), Vector(ex["tail"])
        if ex.get("parent") in eb:
            b.parent = eb[ex["parent"]]
        b.use_connect = False
    bpy.ops.object.mode_set(mode="POSE")
    for ex in lm.get("extra", []):
        arm.pose.bones[ex["name"]].rigify_type = ex.get("type", "basic.super_copy")
    for n, b in arm.pose.bones.items():
        if b.rigify_type == "faces.super_face":
            b.rigify_type = ""
    bpy.ops.object.mode_set(mode="OBJECT")


def skin(mesh, rig, report):
    """Automatic weights; envelope if that throws; nearest bone for anything left bare."""
    mesh.parent = None
    for m in list(mesh.modifiers):
        if m.type == "ARMATURE":
            mesh.modifiers.remove(m)
    mesh.vertex_groups.clear()
    how = "auto"
    for kind in ("ARMATURE_AUTO", "ARMATURE_ENVELOPE"):
        bpy.ops.object.select_all(action="DESELECT")
        mesh.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        try:
            with bpy.context.temp_override(active_object=rig, selected_objects=[mesh, rig],
                                           selected_editable_objects=[mesh, rig]):
                bpy.ops.object.parent_set(type=kind)
        except Exception as e:
            report.append(f"{kind} failed: {e}")
            how = "envelope"
            continue
        if kind == "ARMATURE_AUTO":
            how = "auto"
        if mesh.vertex_groups:
            break
        how = "envelope"
    groups = {g.index: g.name for g in mesh.vertex_groups}
    deform = [b.name for b in rig.data.bones if b.use_deform]
    missing = [v.index for v in mesh.data.vertices
               if sum(g.weight for g in v.groups if groups.get(g.group) in deform) < 1e-3]
    if missing:
        segs = [(n, rig.data.bones[n].head_local, rig.data.bones[n].tail_local) for n in deform]

        def seg_d(p, a, b):
            ab = b - a
            t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
            return (p - (a + ab * t)).length
        for vi in missing:
            p = mesh.data.vertices[vi].co
            n = min(segs, key=lambda s: seg_d(p, s[1], s[2]))[0]
            vg = mesh.vertex_groups.get(n) or mesh.vertex_groups.new(name=n)
            vg.add([vi], 1.0, "REPLACE")
        how += "+nearest"
    report.append(f"weights: {how}; {len(mesh.data.vertices)} verts, {len(missing)} filled by nearest bone, "
                  f"{len(deform)} deform bones")
    return how


def build(mesh, kind="quadruped", metarig="cat", landmarks=None, name="Rig", skin_mesh=True):
    """Rig `mesh` (an object in the current scene, creature frame) and return (rig object, report list)."""
    report = []
    lm = landmarks if isinstance(landmarks, dict) else (json.load(open(landmarks)) if landmarks else {})
    enable_rigify()
    op = METARIGS[kind].format(metarig=metarig)
    bpy.ops.object.select_all(action="DESELECT")
    getattr(bpy.ops.object, op)()
    meta = bpy.context.view_layer.objects.active
    meta.name = "metarig"
    fit_metarig(meta, mesh, kind, lm)
    slim_and_landmarks(meta, lm, kind)
    bpy.ops.object.select_all(action="DESELECT")
    meta.select_set(True)
    bpy.context.view_layer.objects.active = meta
    bpy.ops.pose.rigify_generate()
    rig = bpy.context.view_layer.objects.active
    if rig is meta or rig is None:
        rig = bpy.data.objects.get("rig")
    rig.name = name
    rig.data.name = name
    n_ctrl = sum(1 for b in rig.pose.bones if not b.name.startswith(("DEF-", "ORG-", "MCH-")))
    report.append(f"rigify {kind}/{metarig if kind == 'quadruped' else 'human'}: {len(rig.pose.bones)} bones, "
                  f"{n_ctrl} controls, {sum(1 for b in rig.data.bones if b.use_deform)} deforming")
    # the metarig is only a blueprint: keep it hidden for later regenerations, out of renders
    meta.hide_set(True)
    meta.hide_render = True
    if skin_mesh:
        skin(mesh, rig, report)
    return rig, report


if __name__ == "__main__":
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True, help="a .blend holding the creature mesh")
    ap.add_argument("--object", default="Creature")
    ap.add_argument("--out", required=True)
    ap.add_argument("--kind", choices=["quadruped", "human"], default="quadruped")
    ap.add_argument("--metarig", choices=["cat", "wolf", "horse"], default="cat")
    ap.add_argument("--landmarks")
    A = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(os.path.abspath(A.blend)) as (src, dst):
        dst.objects = [A.object]
    mesh = dst.objects[0]
    bpy.context.scene.collection.objects.link(mesh)
    mesh.name = "Creature"
    rig, rep = build(mesh, A.kind, A.metarig, A.landmarks)
    for line in rep:
        print("RIGIFY", line)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name != "Creature":
            bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.out))
    print("WROTE", A.out)
