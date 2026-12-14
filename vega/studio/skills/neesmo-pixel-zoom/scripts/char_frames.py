#!/usr/bin/env python3
"""Merge a base character image and its klein-edited variants into clean pixel frames.

usage: python3 char_frames.py OUTDIR BASE.png VARIANT1.png [VARIANT2.png ...] [--w 270 --h 480 --colors 64 --tol 40]

Per variant:
 1. align to BASE: search scale (0.92-1.08) and x/y offset (+-24 px) minimising difference (edits drift a little in scale/offset)
 2. BOX-downscale base and aligned variants to w x h (default 270x480, the engine's native scene size)
 3. quantize ALL frames to ONE shared palette (default 64 colours, no dither) so colours never shift between frames
 4. wherever a variant pixel is close to the base pixel (distance < tol in the pre-quantize image) take the BASE pixel,
    so the background and untouched parts never jitter; only the edited area (face, hand) changes.
Writes OUTDIR/char_<name>.png for the base and every variant (name = input file stem, so pass names like annoyed.png).
"""
import sys, os, argparse
import numpy as np
from PIL import Image

def affine(im, s, dx, dy, size):
    W, H = size
    # output (x,y) samples input at ((x-W/2-dx)/s+W/2, (y-H/2-dy)/s+H/2)
    return im.transform(size, Image.AFFINE, (1/s, 0, W/2-(W/2+dx)/s, 0, 1/s, H/2-(H/2+dy)/s), resample=Image.BICUBIC)

def score(a, b):
    return float(np.mean(np.abs(a.astype(np.int32) - b.astype(np.int32))))

def align(base, var):
    """returns the variant transformed to best match base (coarse search at 1/4 res, refine at 1/2 res)."""
    W, H = base.size
    def small(im, f): return im.resize((W//f, H//f), Image.BOX)
    b4 = np.asarray(small(base, 4).convert('L'))
    v4 = small(var, 4); best = (1e9, 1, 0, 0)
    for s in np.linspace(0.92, 1.08, 17):
        for dx in range(-6, 7):
            for dy in range(-6, 7):
                sc = score(b4[8:-8, 8:-8], np.asarray(affine(v4, s, dx, dy, v4.size).convert('L'))[8:-8, 8:-8])
                if sc < best[0]: best = (sc, s, dx*4, dy*4)
    _, s0, dx0, dy0 = best
    b2 = np.asarray(small(base, 2).convert('L')); v2 = small(var, 2); best = (1e9, s0, dx0, dy0)
    for s in np.linspace(s0-0.01, s0+0.01, 5):
        for dx in range(dx0-3, dx0+4):
            for dy in range(dy0-3, dy0+4):
                sc = score(b2[16:-16, 16:-16], np.asarray(affine(v2, s, dx/2, dy/2, v2.size).convert('L'))[16:-16, 16:-16])
                if sc < best[0]: best = (sc, s, dx, dy)
    _, s, dx, dy = best
    print(f'  align scale={s:.3f} dx={dx} dy={dy} err={best[0]:.1f}')
    return affine(var, s, dx, dy, var.size)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('base'); ap.add_argument('variants', nargs='*')
    ap.add_argument('--w', type=int, default=270); ap.add_argument('--h', type=int, default=480)
    ap.add_argument('--colors', type=int, default=64); ap.add_argument('--tol', type=float, default=40,
                    help='keep base pixel where RGB distance to variant < tol')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    base = Image.open(a.base).convert('RGB')
    stem = lambda f: os.path.splitext(os.path.basename(f))[0].removeprefix('char_')
    names = [stem(a.base)]
    full = [base]
    for v in a.variants:
        print(os.path.basename(v))
        im = Image.open(v).convert('RGB')
        if im.size != base.size: im = im.resize(base.size, Image.LANCZOS)
        full.append(align(base, im)); names.append(stem(v))
    small = [f.resize((a.w, a.h), Image.BOX) for f in full]
    # shared palette from a mosaic of all frames
    mosaic = Image.new('RGB', (a.w * len(small), a.h))
    for i, s in enumerate(small): mosaic.paste(s, (i * a.w, 0))
    pal = mosaic.quantize(a.colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [np.asarray(s.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB')) for s in small]
    bs = np.asarray(small[0]).astype(np.int32)
    for i in range(len(small)):
        arr = q[i].copy()
        if i > 0:
            close = np.sqrt(((np.asarray(small[i]).astype(np.int32) - bs) ** 2).sum(-1)) < a.tol
            arr[close] = q[0][close]
            print(f'  {names[i]}: {100*(~close).mean():.1f}% pixels changed vs base')
        Image.fromarray(arr).save(os.path.join(a.out, f'char_{names[i]}.png'))
    print('wrote', len(small), 'frames to', a.out)

if __name__ == '__main__':
    main()
