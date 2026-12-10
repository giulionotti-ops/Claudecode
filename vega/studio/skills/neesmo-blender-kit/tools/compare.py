"""Still vs target: a side-by-side JPG and a short numbers report for the critic (run inside Blender).

blender -b --factory-startup -P tools/compare.py -- STILL TARGET OUT_JPG OUT_TXT

The target (the user's ChatGPT image of the shot) is fitted to the still's size (centre crop), then:
- OUT_JPG: target left, still right, same size, a thin gap between
- OUT_TXT: brightness, saturation and warmth of each, and a 3x3 grid of where the still is darker or
  lighter than the target, so the critic does not have to guess from a small picture.
"""
import bpy, sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
STILL, TARGET, OUT_JPG, OUT_TXT = argv[:4]


def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    return px, w, h


def fit(px, w, h, W, H):
    """centre-crop px to the aspect W:H, then resample to W x H (nearest, enough for judging)."""
    a, A = w / h, W / H
    if a > A:
        cw = int(h * A); x0 = (w - cw) // 2; px = px[:, x0:x0 + cw]
    else:
        ch = int(w / A); y0 = (h - ch) // 2; px = px[y0:y0 + ch, :]
    hh, ww = px.shape[:2]
    ys = (np.arange(H) * hh / H).astype(int)
    xs = (np.arange(W) * ww / W).astype(int)
    return px[ys][:, xs]


def stats(px):
    lum = px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    mx, mn = px.max(axis=2), px.min(axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    warm = float((px[:, :, 0] - px[:, :, 2]).mean())
    return lum, float(lum.mean()), float(sat.mean()), warm


s, W, H = load(STILL)
t, tw, th = load(TARGET)
t = fit(t, tw, th, W, H)

gap = max(4, W // 100)
side = np.ones((H, W * 2 + gap, 4), dtype=np.float32)
side[:, :W, :3] = t
side[:, W + gap:, :3] = s
out = bpy.data.images.new("compare", W * 2 + gap, H, alpha=False)
out.pixels[:] = side.ravel()
out.filepath_raw = OUT_JPG
out.file_format = "JPEG"
out.save()

ls, Ls, Ss, Ws = stats(s)
lt, Lt, St, Wt = stats(t)
rows = ["top", "middle", "bottom"]           # image rows are stored bottom-up
cols = ["left", "centre", "right"]
grid = []
for gy in range(3):
    for gx in range(3):
        y0, y1 = (2 - gy) * H // 3, (3 - gy) * H // 3
        x0, x1 = gx * W // 3, (gx + 1) * W // 3
        d = float(ls[y0:y1, x0:x1].mean() - lt[y0:y1, x0:x1].mean())
        if abs(d) > 0.04:
            grid.append(f"  {rows[gy]} {cols[gx]}: still is {'lighter' if d > 0 else 'darker'} by {abs(d):.2f}")


def word(d, more, less, tol):
    return "about the same" if abs(d) < tol else (more if d > 0 else less)


lines = [
    "LEFT = target, RIGHT = still",
    f"brightness  target {Lt:.2f}  still {Ls:.2f}  -> still {word(Ls - Lt, 'brighter', 'darker', 0.03)}",
    f"saturation  target {St:.2f}  still {Ss:.2f}  -> still {word(Ss - St, 'more saturated', 'less saturated', 0.04)}",
    f"warmth      target {Wt:+.2f}  still {Ws:+.2f}  -> still {word(Ws - Wt, 'warmer', 'cooler', 0.02)}",
    "where the brightness differs (3x3 grid):",
] + (grid or ["  nowhere by more than 0.04"])
open(OUT_TXT, "w").write("\n".join(lines) + "\n")
print("COMPARE", OUT_JPG)
