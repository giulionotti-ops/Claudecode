"""Clean an image-to-3D mesh and paint it from turnaround views (run inside Blender).

blender -b --factory-startup -P tools/project_texture.py -- \
    --mesh shape.glb|creature.blend --front front.png --back back.png --left left.png --right right.png \
    --out creature.blend [--faces 120000] [--height 1.9] [--head -x]

- --mesh may be a .blend holding a 'Creature' (re-paint an existing creature; use --head +x for it)
- keeps the biggest connected piece and drops floating crumbs
- decimates to --faces (default 120k), stands it on z=0, head toward +X, scales to --height metres
- paints it: every face takes its colour from the view it faces most (front/back/left/right),
  projected straight through the creature's silhouette in that view, and only from a view that can see
  it (a ray toward the viewer must leave the creature). Side views win over front/back: they are sharper.
  No network, no GPU.
- --keep-texture: the mesh is already painted (Hunyuan3D's textured output): clean, scale and save only.
View images: the creature on a plain dark background, as cut from a character sheet.
'left' is the creature's left flank (head on the image's left), 'right' its right flank.
"""
import bpy, bmesh, sys, argparse, math
import numpy as np
from mathutils import Vector, Matrix

ap = argparse.ArgumentParser()
ap.add_argument("--mesh", required=True)
for v in ("front", "back", "left", "right"):
    ap.add_argument(f"--{v}")
ap.add_argument("--keep-texture", action="store_true", help="the mesh is already painted (Hunyuan): only clean, scale, save")
ap.add_argument("--out", required=True)
ap.add_argument("--faces", type=int, default=120000)
ap.add_argument("--height", type=float, default=1.9)
ap.add_argument("--head", default="-x", help="where the head points in the generated mesh: -x, +x, -y, +y")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
if A.mesh.lower().endswith(".blend"):
    # an already-cleaned creature (kit.py model's result): take its 'Creature' mesh and paint it afresh
    with bpy.data.libraries.load(A.mesh) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("Creature")][:1]
    bpy.context.scene.collection.objects.link(dst.objects[0])
    dst.objects[0].data.materials.clear()
    for l in list(dst.objects[0].data.uv_layers):
        dst.objects[0].data.uv_layers.remove(l)
else:
    bpy.ops.import_scene.gltf(filepath=A.mesh)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects:
    o.select_set(o in meshes)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.name = "Creature"
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# ---- keep the biggest piece (drops floating crumbs)
bm = bmesh.new(); bm.from_mesh(ob.data)
bm.verts.ensure_lookup_table()
seen, islands = set(), []
for v in bm.verts:
    if v.index in seen:
        continue
    stack, isl = [v], []
    seen.add(v.index)
    while stack:
        x = stack.pop(); isl.append(x)
        for e in x.link_edges:
            w = e.other_vert(x)
            if w.index not in seen:
                seen.add(w.index); stack.append(w)
    islands.append(isl)
islands.sort(key=len, reverse=True)
keep = len(islands[0])
drop = [v for isl in islands[1:] if len(isl) < keep * 0.02 for v in isl]   # small crumbs only
bmesh.ops.delete(bm, geom=drop, context="VERTS")
bm.to_mesh(ob.data); bm.free()
print("PIECES", len(islands), "dropped crumbs", len(islands) - 1 - sum(1 for i in islands[1:] if len(i) >= keep * 0.02))

# ---- decimate
n = len(ob.data.polygons)
if n > A.faces:
    d = ob.modifiers.new("Dec", "DECIMATE"); d.ratio = A.faces / n
    bpy.ops.object.modifier_apply(modifier=d.name)
print("FACES", n, "->", len(ob.data.polygons))

# ---- head toward +X, feet on z=0, scale to height
rot = {"+x": 0, "-x": math.pi, "+y": -math.pi / 2, "-y": math.pi / 2}[A.head]
ob.data.transform(Matrix.Rotation(rot, 4, "Z"))
co = np.array([v.co[:] for v in ob.data.vertices])
lo, hi = co.min(0), co.max(0)
s = A.height / (hi[2] - lo[2])
ob.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
co = np.array([v.co[:] for v in ob.data.vertices])
lo, hi = co.min(0), co.max(0)
print("BOX", lo.round(2), hi.round(2))

if A.keep_texture:
    for m in ob.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, 0.7)
                    n.inputs["Specular IOR Level"].default_value = 0.3
                    n.inputs["Metallic"].default_value = 0.0
                if n.type == "TEX_IMAGE" and n.image:
                    n.image.pack()
    for p in ob.data.polygons:
        p.use_smooth = True
    bpy.ops.wm.save_as_mainfile(filepath=A.out)
    print("WROTE", A.out, "(Hunyuan texture kept)")
    sys.exit(0)
if not all(getattr(A, v) for v in ("front", "back", "left", "right")):
    sys.exit("--front --back --left --right are needed unless --keep-texture")

# ---- silhouettes of the views
def silhouette(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[..., :3]
    body = px.max(2) > 0.16                       # the creature is much brighter than the dark background
    mask = px.max(2) > 0.26                       # painted deep shadows count as gaps: Blender lights add their own
    ys, xs = np.nonzero(body)
    box = (xs.min() / w, xs.max() / w, ys.min() / h, ys.max() / h)   # rows start at the bottom: v=0 is the bottom
    # grow the creature's colours out into the background, so a face that just misses the silhouette
    # gets fur colour instead of black
    col, filled = px.copy(), mask.copy()
    for _ in range(60):
        acc = np.zeros_like(col); cnt = np.zeros(mask.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh_f = np.roll(filled, (dy, dx), (0, 1)); sh_c = np.roll(col, (dy, dx), (0, 1))
            acc += sh_c * sh_f[..., None]; cnt += sh_f
        grow = (~filled) & (cnt > 0)
        col[grow] = acc[grow] / cnt[grow][:, None]
        filled |= grow
    col[~filled] = col[filled].mean(0)
    rgba = np.concatenate([col, np.ones(mask.shape + (1,), np.float32)], 2)
    img.pixels[:] = rgba.ravel()
    img.update()
    return img, box

VIEWS = {k: silhouette(getattr(A, k)) for k in ("front", "back", "left", "right")}

# for each view: which mesh axis runs left-to-right in the image, and in which direction
#   (head toward +X, up +Z, the creature's left side is +Y)
AXES = {"left": (0, -1), "right": (0, +1), "front": (1, +1), "back": (1, -1)}
NORMAL = {"left": Vector((0, 1, 0)), "right": Vector((0, -1, 0)), "front": Vector((1, 0, 0)), "back": Vector((-1, 0, 0))}

def uv_for(view, p):
    (u0, u1, v0, v1) = VIEWS[view][1]
    ax, sgn = AXES[view]
    t = (p[ax] - lo[ax]) / (hi[ax] - lo[ax])
    if sgn < 0:
        t = 1 - t
    z = (p[2] - lo[2]) / (hi[2] - lo[2])
    return (u0 + t * (u1 - u0), v0 + z * (v1 - v0))

# ---- materials, one per view, all reading the same UV map
order = ["front", "back", "left", "right"]
for k in order:
    m = bpy.data.materials.new(f"Paint_{k}")
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = VIEWS[k][0]; tex.extension = "EXTEND"
    bsdf = nt.nodes["Principled BSDF"]
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.7
    ob.data.materials.append(m)

from mathutils.bvhtree import BVHTree

bm = bmesh.new(); bm.from_mesh(ob.data)
bm.faces.ensure_lookup_table()
bvh = BVHTree.FromBMesh(bm)
uv = bm.loops.layers.uv.new("Paint")
hidden_all = 0
for f in bm.faces:
    nrm = f.normal
    c = f.calc_center_median()
    # the side views are the sharpest: they win unless a face points clearly forward or back
    cands = sorted(order, key=lambda k: -nrm.dot(NORMAL[k]) * (1.0 if k in ("left", "right") else 0.35))
    if abs(nrm.z) > 0.75:                    # faces pointing up or down: use the side they lean to
        side = ["left", "right"] if c.y >= 0 else ["right", "left"]
        cands = side + [k for k in cands if k not in side]
    # a view only paints what it can see: a ray toward the viewer must leave the creature.
    # (otherwise a mane curl in front of the face paints the face behind it)
    best = None
    for k in cands:
        d = NORMAL[k]
        if nrm.dot(d) < -0.05:
            continue
        hit = bvh.ray_cast(c + d * 0.004 + nrm * 0.002, d, 10.0)
        if hit[0] is None:
            best = k
            break
    if best is None:
        best = cands[0]
        hidden_all += 1
    f.material_index = order.index(best)
    for l in f.loops:
        l[uv].uv = uv_for(best, l.vert.co)
print("HIDDEN from every view:", hidden_all, "of", len(bm.faces))
bm.to_mesh(ob.data); bm.free()
for p in ob.data.polygons:
    p.use_smooth = True

for img, _ in VIEWS.values():
    img.pack()
bpy.ops.wm.save_as_mainfile(filepath=A.out)
print("WROTE", A.out)
