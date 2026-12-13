#!/usr/bin/env python3
"""Free Vox collage asset prep: public-domain photo/engraving -> halftone sepia/B&W sticker PNG (RGBA).
Usage: python3 -I free_vox_prep.py in.jpg out.png [--mode cut|card] [--crop x0,y0,x1,y1 (fractions)]
         [--rect x,y,w,h (fractions, grabCut init for cut)] [--width 900] [--tone sepia|bw] [--border 22] [--dot 5]
cut  = subject on plain background, mask from grabCut, thick off-white paper border.
card = whole crop as a photo card with a ragged torn-paper edge and off-white border.
Needs numpy, opencv-python, Pillow. Pure code, no network."""
import sys, argparse, numpy as np, cv2
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--mode', default='cut'); ap.add_argument('--crop', default='0,0,1,1')
ap.add_argument('--rect', default='0.02,0.02,0.96,0.96'); ap.add_argument('--width', type=int, default=900)
ap.add_argument('--tone', default='sepia'); ap.add_argument('--border', type=int, default=22)
ap.add_argument('--dot', type=float, default=5.0); ap.add_argument('--mix', type=float, default=0.45)
ap.add_argument('--seed', type=int, default=3)
a = ap.parse_args()
rng = np.random.default_rng(a.seed)

im = cv2.imread(a.src)
H, W = im.shape[:2]
x0, y0, x1, y1 = [float(v) for v in a.crop.split(',')]
im = im[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)]
s = a.width / im.shape[1]
im = cv2.resize(im, (a.width, int(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
h, w = im.shape[:2]

def halftone(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.createCLAHE(2.2, (8, 8)).apply(g).astype(np.float32) / 255
    # rotated dot screen, 2x supersampled
    up = cv2.resize(g, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:h * 2, 0:w * 2].astype(np.float32)
    ang = np.deg2rad(45); k = 2 * np.pi / (a.dot * 2)
    u = xx * np.cos(ang) + yy * np.sin(ang); v = -xx * np.sin(ang) + yy * np.cos(ang)
    scr = (np.cos(u * k) + np.cos(v * k)) / 4 + 0.5
    ht = (up > scr * 0.98).astype(np.float32)
    ht = cv2.resize(ht, (w, h), interpolation=cv2.INTER_AREA)
    mixed = ht * (1 - a.mix) + g * a.mix
    mixed = np.clip((mixed - 0.08) * 1.12, 0, 1)
    if a.tone == 'bw':
        dark, light = np.array([22, 22, 24]), np.array([226, 236, 243])
    else:
        dark, light = np.array([24, 32, 46]), np.array([208, 228, 240])  # BGR sepia
    return (dark + (light - dark) * mixed[..., None]).astype(np.uint8)

tone = halftone(im)

def torn_edge_mask(w, h, amp, step=6):
    """mask with ragged, fibrous edge on all sides"""
    m = np.zeros((h, w), np.uint8)
    pts = []
    def jag(n): 
        r = np.cumsum(rng.normal(0, 1, n)); r = r - np.linspace(r[0], r[-1], n)
        return r / (np.abs(r).max() + 1e-6) * amp + rng.normal(0, amp * .25, n)
    nx, ny = w // step, h // step
    top = jag(nx); bot = jag(nx); lef = jag(ny); rig = jag(ny)
    for i in range(nx): pts.append((i * step, amp + top[i]))
    for j in range(ny): pts.append((w - amp + rig[j], j * step))
    for i in range(nx): pts.append((w - i * step, h - amp + bot[i]))
    for j in range(ny): pts.append((amp + lef[j], h - j * step))
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    return m

if a.mode == 'cut':
    mask = np.full((h, w), cv2.GC_BGD, np.uint8)
    rx, ry, rw, rh = [float(v) for v in a.rect.split(',')]
    r = (int(rx * w), int(ry * h), int(rw * w), int(rh * h))
    gc = np.full((h, w), cv2.GC_BGD, np.uint8)
    gc[r[1]:r[1] + r[3], r[0]:r[0] + r[2]] = cv2.GC_PR_FGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(im, gc, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    m = np.where((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1: m = np.where(lab == 1 + np.argmax(st[1:, 4]), 255, 0).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.GaussianBlur(m, (0, 0), 1.6); m = (m > 127).astype(np.uint8) * 255
    pad = a.border + 20
    m = cv2.copyMakeBorder(m, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    tone = cv2.copyMakeBorder(tone, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (a.border * 2 + 1,) * 2)
    outer = cv2.dilate(m, k)
    # wobble the sticker outline a bit like scissor cuts
    nz = cv2.GaussianBlur(rng.normal(0, 1, outer.shape).astype(np.float32), (0, 0), 9)
    outer = ((cv2.GaussianBlur(outer, (0, 0), 3).astype(np.float32) + nz * 90) > 127).astype(np.uint8) * 255
    subj = m
else:
    pad = a.border + 26
    tone = cv2.copyMakeBorder(tone, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(240, 245, 248))
    H2, W2 = tone.shape[:2]
    outer = torn_edge_mask(W2, H2, 10)
    subj = np.zeros((H2, W2), np.uint8); subj[pad:pad + h, pad:pad + w] = 255
    # slightly ragged inner photo edge
    subj = cv2.erode(subj, np.ones((3, 3), np.uint8))

H2, W2 = outer.shape
paper = np.zeros((H2, W2, 3), np.float32); paper[:] = (226, 238, 244)
paper += cv2.GaussianBlur(rng.normal(0, 1, (H2, W2)).astype(np.float32), (0, 0), 1.2)[..., None] * 9
paper += rng.normal(0, 3, (H2, W2, 1))
sub = (subj.astype(np.float32) / 255)[..., None]
col = paper * (1 - sub) + tone.astype(np.float32) * sub
# subtle inner shadow rim where subject meets border
rim = cv2.GaussianBlur(subj, (0, 0), 2.2).astype(np.float32) / 255
col *= (1 - 0.10 * (rim * (1 - rim) * 4))[..., None]
alpha = cv2.GaussianBlur(outer, (0, 0), 0.8)
out = np.dstack([np.clip(col, 0, 255).astype(np.uint8), alpha])
Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGRA2RGBA)).save(a.dst)
print(a.dst, out.shape)
