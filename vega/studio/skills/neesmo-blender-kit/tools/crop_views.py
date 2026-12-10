"""Cut turnaround views out of a character sheet (run inside Blender: no extra packages).

blender -b --factory-startup -P tools/crop_views.py -- SHEET OUTDIR front=x0,y0,x1,y1 left=... back=... [right=...]
Boxes are pixels from the top-left of the sheet. A missing 'right' is the 'left' view mirrored.
Each view is padded to a square on the sheet's dark background and saved as OUTDIR/<view>.png (768 px).
"""
import bpy, sys, os
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
sheet, outdir, boxes = a[0], a[1], dict(x.split("=") for x in a[2:])
os.makedirs(outdir, exist_ok=True)
img = bpy.data.images.load(sheet)
W, H = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1]   # top row first
bg = np.median(np.concatenate([px[:8, :, :].reshape(-1, 4), px[-8:, :, :].reshape(-1, 4)]), 0)


def save(name, arr):
    h, w = arr.shape[:2]
    s = max(h, w) + 40
    sq = np.tile(bg, (s, s, 1))
    sq[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = arr
    out = bpy.data.images.new(name, s, s)
    out.pixels[:] = sq[::-1].ravel()
    out.scale(768, 768)
    out.filepath_raw = os.path.join(outdir, name + ".png")
    out.file_format = "PNG"
    out.save()
    print("VIEW", out.filepath_raw)


crops = {}
for k, v in boxes.items():
    x0, y0, x1, y1 = map(int, v.split(","))
    crops[k] = px[y0:y1, x0:x1]
if "right" not in crops:
    crops["right"] = crops["left"][:, ::-1]
for k, arr in crops.items():
    save(k, arr)
