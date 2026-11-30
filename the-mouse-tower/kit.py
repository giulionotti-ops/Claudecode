"""Hand-inked cartoon cel kit. Every line is a filled variable-width polygon.
Coordinates are in output pixels at the scale given by LW (line scale)."""
import math, random, subprocess, io, hashlib
import numpy as np
from PIL import Image

INK = "#170b08"
FINE = "#4d140a"

# ---------------------------------------------------------------- palette (locked)
PAL = dict(
    cobalt="#2f4aa0", cobalt_d="#1f2f6e", cobalt_l="#5b74c4",
    skin="#e97d64", skin_d="#b8524a", skin_l="#f7ad90",
    cream="#f0e2c0", cream_d="#c9b48f",
    gold="#d8a22e", gold_d="#a8731c", gold_l="#f3cf6a",
    red="#b3302a", red_d="#7c1c1f",
    lilac="#d6c6e6",
)

LW = 1.0  # global line scale, set per render so lines stay ~3-5px at output


def seed(name):
    return random.Random(int(hashlib.md5(name.encode()).hexdigest()[:8], 16))


# ---------------------------------------------------------------- geometry
def catmull(pts, closed=False, n=10):
    P = [np.array(p, float) for p in pts]
    if len(P) < 2:
        return np.array(P)
    if closed:
        P = P[-1:] + P + P[:2]
    else:
        P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        seg = max(2, int(np.linalg.norm(p2 - p1) / 4) + 1)
        seg = min(seg, 40)
        for k in range(seg):
            t = k / seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-2])
    return np.array(out)


def densify(pts, step=3.0, closed=False):
    """Linear resample keeping corners sharp."""
    P = [np.array(p, float) for p in pts]
    if closed:
        P = P + [P[0]]
    out = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        for k in range(n):
            out.append(a + (b - a) * k / n)
    if not closed:
        out.append(P[-1])
    return np.array(out)


def noise1(rng, n=8):
    vals = [rng.uniform(-1, 1) for _ in range(n + 2)]

    def f(t):
        x = min(max(t, 0), 1) * n
        i = int(x)
        fr = x - i
        fr = fr * fr * (3 - 2 * fr)
        return vals[i] * (1 - fr) + vals[i + 1] * fr
    return f


def fmt(P):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in P)


def path_d(P, close=True):
    return "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in P) + (" Z" if close else "")


# ---------------------------------------------------------------- the ink line
def ink(pts, w=4.0, rng=None, col=INK, op=1.0, taper=(0.18, 0.22), wob=0.7,
        press=0.3, smooth=True, closed=False):
    """Variable-width dip-pen stroke as a filled polygon."""
    rng = rng or random.Random(1)
    w = w * LW
    P = catmull(pts, closed) if smooth else densify(pts, 3.0, closed)
    if len(P) < 2:
        return ""
    d = np.diff(P, axis=0)
    seg = np.hypot(d[:, 0], d[:, 1])
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    if L < 0.5:
        return ""
    t = s / L
    tang = np.gradient(P, axis=0)
    tl = np.hypot(tang[:, 0], tang[:, 1]) + 1e-9
    nrm = np.stack([-tang[:, 1] / tl, tang[:, 0] / tl], 1)
    pn = noise1(rng, max(3, int(L / 60)))
    wn = noise1(rng, max(3, int(L / 40)))
    width = np.empty(len(t))
    a, b = taper
    for i, ti in enumerate(t):
        sw = 1 + press * pn(ti)  # pressure swell
        e = 1.0
        if not closed:
            if ti < a:
                e = (ti / a) ** 0.7
            elif ti > 1 - b:
                e = ((1 - ti) / b) ** 0.8
        width[i] = max(0.0, w * 0.5 * sw * e)
    off = np.array([wn(ti) for ti in t]) * wob * LW
    C = P + nrm * off[:, None]
    left = C + nrm * width[:, None]
    right = C - nrm * width[:, None]
    poly = np.concatenate([left, right[::-1]])
    o = f' fill-opacity="{op}"' if op < 1 else ""
    return f'<path d="{path_d(poly)}" fill="{col}"{o}/>'


def fine(pts, w=2.2, rng=None, op=0.72, **k):
    return ink(pts, w, rng, col=FINE, op=op, **k)


# ---------------------------------------------------------------- shapes
def jitter(P, rng, amt=1.2):
    P = np.array(P, float)
    n = noise1(rng, max(4, len(P) // 6))
    out = []
    for i, p in enumerate(P):
        out.append(p + np.array([rng.uniform(-1, 1), rng.uniform(-1, 1)]) * amt * 0.35
                   + n(i / len(P)) * amt)
    return np.array(out)


def outline(pts, rng, w=4.0, breaks=3, col=INK, closed=True, sharp=False):
    """Closed contour inked in a few overlapping tapered strokes."""
    P = densify(pts, 3.0, closed) if sharp else catmull(pts, closed=closed)
    N = len(P)
    if N < 4:
        return ""
    if not closed:
        return ink(P, w, rng, col=col, smooth=False)
    out = []
    start = rng.randint(0, N - 1)
    cuts = sorted(rng.sample(range(N), min(breaks, N - 1)))
    cuts = [(c + start) % N for c in cuts]
    cuts = sorted(cuts)
    for i in range(len(cuts)):
        a = cuts[i]
        b = cuts[(i + 1) % len(cuts)]
        if b <= a:
            b += N
        ov = 3
        idx = [(j % N) for j in range(a - ov, b + ov)]
        out.append(ink(P[idx], w, rng, col=col, smooth=False, taper=(0.08, 0.1)))
    return "".join(out)


_clip_n = [0]


def clip_id():
    _clip_n[0] += 1
    return f"c{_clip_n[0]}"


def shape(pts, fill, rng, w=4.0, jit=1.0, shade=None, light=None, line=True,
          inner="", breaks=3, closed_pts=True, sharp=False):
    """Flat-filled hand-cut shape. shade/light: list of polygons clipped inside.
    sharp=True keeps corners (buildings, planks, steps)."""
    P = densify(pts, 3.0, True)[:-0 or None] if sharp else catmull(pts, closed=True)
    P = jitter(P, rng, jit * LW)
    d = path_d(P)
    out = [f'<path d="{d}" fill="{fill}"/>']
    if shade or light or inner:
        cid = clip_id()
        out.append(f'<clipPath id="{cid}"><path d="{d}"/></clipPath><g clip-path="url(#{cid})">')
        for col, poly in (shade or []):
            out.append(f'<path d="{path_d(catmull(poly, True) if len(poly) > 3 else poly)}" fill="{col}"/>')
        for col, poly in (light or []):
            out.append(f'<path d="{path_d(catmull(poly, True) if len(poly) > 3 else poly)}" fill="{col}"/>')
        out.append(inner)
        out.append("</g>")
    if line:
        out.append(outline(P[::3], rng, w, breaks, sharp=sharp))
    return "".join(out)


def poly(pts, fill, op=1.0):
    o = f' fill-opacity="{op}"' if op < 1 else ""
    return f'<path d="{path_d(np.array(pts, float))}" fill="{fill}"{o}/>'


def ellipse_pts(cx, cy, rx, ry, n=16, rot=0, wob=0.0, rng=None):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = 1 + (rng.uniform(-wob, wob) if rng else 0)
        x, y = math.cos(a) * rx * r, math.sin(a) * ry * r
        c, s = math.cos(rot), math.sin(rot)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def disc(cx, cy, r, fill):
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * LW if r < 0 else r:.1f}" fill="{fill}"/>'


# ---------------------------------------------------------------- texture kit
def ticks(rng, region, n, length=7, ang=0.6, w=2.0, col=FINE, op=0.7, spread=0.5):
    """Short tick marks scattered inside a bbox region (x0,y0,x1,y1)."""
    x0, y0, x1, y1 = region
    out = []
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        a = ang + rng.uniform(-spread, spread)
        l = length * rng.uniform(0.6, 1.2)
        out.append(ink([(x, y), (x + math.cos(a) * l * .5, y + math.sin(a) * l * .5),
                        (x + math.cos(a) * l, y + math.sin(a) * l)], w, rng, col=col, op=op,
                       taper=(0.35, 0.5), wob=0.2))
    return "".join(out)


def dots(rng, region, n, r=1.4, col=FINE, op=0.7):
    x0, y0, x1, y1 = region
    o = f' fill-opacity="{op}"'
    return "".join(f'<circle cx="{rng.uniform(x0, x1):.1f}" cy="{rng.uniform(y0, y1):.1f}" '
                   f'r="{r * LW * rng.uniform(.6, 1.2):.1f}" fill="{col}"{o}/>' for _ in range(n))


def dash_rows(rng, region, rows, per_row, length=8, ang=1.2, w=2.0, col=FINE, op=0.7, alt=True):
    """Rows of small dashes for knit / wool / fur."""
    x0, y0, x1, y1 = region
    out = []
    for r in range(rows):
        y = y0 + (y1 - y0) * (r + 0.5) / rows
        for k in range(per_row):
            x = x0 + (x1 - x0) * (k + 0.5 + (0.5 if alt and r % 2 else 0)) / per_row
            if x > x1:
                continue
            a = ang * (1 if (r % 2 == 0 or not alt) else -1) + rng.uniform(-.2, .2)
            l = length * rng.uniform(.7, 1.1)
            out.append(ink([(x - math.cos(a) * l / 2, y - math.sin(a) * l / 2),
                            (x + math.cos(a) * l / 2, y + math.sin(a) * l / 2)], w, rng,
                           col=col, op=op, taper=(.3, .4), wob=.1, smooth=False))
    return "".join(out)


def fur_edge(rng, pts, n=30, length=9, w=2.4, col=INK, out_dir=1):
    """Fur tufts along a contour: small barbed strokes pointing outward."""
    P = catmull(pts)
    out = []
    for i in np.linspace(1, len(P) - 2, n).astype(int):
        p = P[i]
        tng = P[i + 1] - P[i - 1]
        nn = np.array([-tng[1], tng[0]]) / (np.hypot(*tng) + 1e-9) * out_dir
        l = length * rng.uniform(.6, 1.2)
        q = p + nn * l + tng / (np.hypot(*tng) + 1e-9) * l * .4
        out.append(ink([p - nn * 2, (p + q) / 2, q], w, rng, col=col, taper=(.2, .7), wob=.2))
    return "".join(out)


def crack(rng, x, y, ang, length, w=2.4, depth=2, col=INK):
    out = []
    pts = [(x, y)]
    cx, cy, a = x, y, ang
    steps = max(3, int(length / 14))
    for i in range(steps):
        a += rng.uniform(-.5, .5)
        cx += math.cos(a) * length / steps
        cy += math.sin(a) * length / steps
        pts.append((cx, cy))
        if depth > 0 and rng.random() < .25:
            out.append(crack(rng, cx, cy, a + rng.choice([-1, 1]) * rng.uniform(.5, 1.1),
                             length * .4, w * .7, depth - 1, col))
    out.insert(0, ink(pts, w, rng, col=col, taper=(.1, .6), smooth=False, wob=.3))
    return "".join(out)


def masonry(rng, region, course_h=46, brick_w=(70, 120), w=2.6, col=INK, crack_n=3, gap=.25):
    """Broken course lines: horizontal joints with breaks, staggered verticals."""
    x0, y0, x1, y1 = region
    out = []
    y = y0
    row = 0
    while y < y1:
        # broken horizontal joint
        x = x0
        while x < x1:
            seg = rng.uniform(60, 180)
            if rng.random() > gap:
                yy = y + rng.uniform(-1.5, 1.5)
                out.append(ink([(x, yy), (x + seg * .5, yy + rng.uniform(-2, 2)), (min(x1, x + seg), yy)],
                               w * rng.uniform(.6, 1), rng, col=col, taper=(.2, .2), wob=.6))
            x += seg + rng.uniform(4, 20)
        # verticals
        x = x0 + (rng.uniform(0, brick_w[0]) if row % 2 else 0)
        while x < x1:
            if rng.random() > gap:
                out.append(ink([(x, y + 3), (x + rng.uniform(-2, 2), y + course_h - 3)],
                               w * .8, rng, col=col, taper=(.25, .3), wob=.3, smooth=False))
            x += rng.uniform(*brick_w)
        row += 1
        y += course_h * rng.uniform(.85, 1.15)
    for _ in range(crack_n):
        out.append(crack(rng, rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0, 6.28),
                         rng.uniform(40, 90), w * .8, 2, col))
    return "".join(out)


def grain(rng, region, n, length=26, w=1.8, col=FINE, op=.7, ang=0.0):
    """Wood grain ticks."""
    x0, y0, x1, y1 = region
    out = []
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        l = length * rng.uniform(.5, 1.3)
        a = ang + rng.uniform(-.05, .05)
        out.append(ink([(x, y), (x + math.cos(a) * l * .5, y + math.sin(a) * l * .5 + rng.uniform(-1.5, 1.5)),
                        (x + math.cos(a) * l, y + math.sin(a) * l)], w, rng, col=col, op=op,
                       taper=(.3, .4), wob=.4))
    return "".join(out)


def scroll(rng, cx, cy, r, w=2.2, col=INK, turns=1.6, flip=1):
    """Brocade scroll: a spiral with a leaf tail."""
    pts = []
    n = 18
    for i in range(n + 1):
        t = i / n
        a = flip * (turns * 2 * math.pi * t)
        rr = r * (1 - t * .85)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    tail = [(cx + r, cy), (cx + r * 1.6, cy + flip * r * .5), (cx + r * 2.3, cy + flip * r * .2)]
    return ink(pts[::-1], w, rng, col=col, taper=(.4, .1)) + ink(tail, w, rng, col=col, taper=(.1, .6))


def medallion(rng, cx, cy, r, fill, w=2.4, col=INK, petals=8):
    out = [shape(ellipse_pts(cx, cy, r, r, 14), fill, rng, w, jit=.6)]
    out.append(shape(ellipse_pts(cx, cy, r * .4, r * .4, 10), PAL["red"], rng, w * .8, jit=.4))
    for i in range(petals):
        a = 2 * math.pi * i / petals
        out.append(ink([(cx + math.cos(a) * r * .5, cy + math.sin(a) * r * .5),
                        (cx + math.cos(a) * r * .85, cy + math.sin(a) * r * .85)], w * .8, rng, col=col,
                       taper=(.2, .6)))
    return "".join(out)


def sparkle(cx, cy, r, col="#fff6d8"):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * .18
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return poly(pts, col)


# ---------------------------------------------------------------- faces
def eye(rng, cx, cy, rx=16, ry=11, look=(0, 0), state="open", lid=0.45, pupil=4.5, w=3.2,
        brow=None, side=1):
    """Small eye, hooded lid, lilac white, thick lash line.
    state: open / blink / shock / angry / smug"""
    out = []
    if state == "blink":
        out.append(ink([(cx - rx, cy), (cx, cy + ry * .45), (cx + rx, cy)], w * 1.3, rng))
        out.append(fine([(cx - rx * .8, cy - ry * .6), (cx, cy - ry * .9), (cx + rx * .9, cy - ry * .5)], 2, rng))
        return "".join(out)
    if state == "shock":
        rx2, ry2 = rx * 1.55, ry * 1.9
        out.append(shape(ellipse_pts(cx, cy, rx2, ry2, 14), PAL["lilac"], rng, w * .9, jit=.5))
        out.append(disc(cx + look[0] * rx * .3, cy + look[1] * ry * .3, max(1.6, pupil * .38), INK))
        return "".join(out)
    E = ellipse_pts(cx, cy, rx, ry, 14)
    lidy = cy - ry + ry * 2 * (lid if state != "angry" else lid + .15)
    if state == "smug":
        lidy = cy - ry + ry * 2 * .6
    pp = pupil * (.7 if state == "angry" else 1)
    lidpoly = [(cx - rx * 1.4, cy - ry * 2.4), (cx + rx * 1.4, cy - ry * 2.4),
               (cx + rx * 1.4, lidy + side * ry * .25 * (1 if state == "angry" else -.3)),
               (cx - rx * 1.4, lidy - side * ry * .25 * (1 if state == "angry" else -.3))]
    out.append(shape(E, PAL["lilac"], rng, 0, jit=.3, line=False,
                     inner=disc(cx + look[0] * rx * .45, cy + ry * .15 + look[1] * ry * .3, pp, INK)
                     + poly(lidpoly, PAL["skin"])))
    # lash line (thick) along lid
    out.append(ink([(cx - rx * 1.1, lidy - side * ry * .1 + 2), (cx, lidy - 2), (cx + rx * 1.15, lidy + side * ry * .1 + 2)],
                   w * 1.6, rng, taper=(.15, .3)))
    # lower lid
    out.append(ink([(cx - rx * .8, cy + ry * .85), (cx, cy + ry * 1.05), (cx + rx * .9, cy + ry * .8)], w * .55, rng,
                   taper=(.3, .3)))
    # hooded fold over lid
    out.append(fine([(cx - rx * 1.2, lidy - ry * .9), (cx, lidy - ry * 1.35), (cx + rx * 1.25, lidy - ry * .8)], 2.4, rng))
    return "".join(out)


def bags(rng, cx, cy, rx, n=3, w=2.2):
    out = []
    for i in range(n):
        yy = cy + i * 7 * LW
        k = 1 - i * .12
        out.append(fine([(cx - rx * k, yy), (cx - rx * .2 * k, yy + 6 + i * 2), (cx + rx * .7 * k, yy + 2)], w, rng,
                        taper=(.3, .4)))
    return "".join(out)


def teeth_row(rng, x0, x1, y, h, n, gold_idx=(), up=True, w=2.0):
    """Teeth drawn one by one."""
    out = []
    tw = (x1 - x0) / n
    for i in range(n):
        xa = x0 + i * tw + 1
        xb = xa + tw - 2
        hh = h * (0.85 + .3 * math.sin(math.pi * (i + .5) / n))
        sgn = 1 if up else -1
        pts = [(xa, y), (xb, y), (xb - 1, y + sgn * hh * .85), ((xa + xb) / 2, y + sgn * hh), (xa + 1, y + sgn * hh * .85)]
        col = PAL["gold"] if i in gold_idx else PAL["cream"]
        out.append(poly(pts, col))
        out.append(ink([(xa, y), (xa + 1, y + sgn * hh * .85), ((xa + xb) / 2, y + sgn * hh), (xb - 1, y + sgn * hh * .85), (xb, y)],
                       w, rng, taper=(.2, .2), wob=.2))
        if i in gold_idx:
            out.append(sparkle((xa + xb) / 2 - 1, y + sgn * hh * .45, hh * .45))
    return "".join(out)


# ---------------------------------------------------------------- hands
def finger(rng, base, ang, length, width, fill, curl=0.0, w=3.0, nail=True, shade_col=None):
    """A padded finger: 3 segments, knuckle bumps, crease ticks, short dark nail stopping at tip."""
    out = []
    segs = [.42, .33, .25]
    pts = [np.array(base, float)]
    a = ang
    for s in segs:
        p = pts[-1] + np.array([math.cos(a), math.sin(a)]) * length * s
        pts.append(p)
        a += curl
    # contour around the centreline with padded joints
    left, right = [], []
    for i, p in enumerate(pts):
        if i < len(pts) - 1:
            d = pts[i + 1] - p
        else:
            d = p - pts[i - 1]
        d = d / (np.hypot(*d) + 1e-9)
        nn = np.array([-d[1], d[0]])
        ww = width * (1.0 - .12 * i) * (1.08 if 0 < i < 3 else 1)
        left.append(p + nn * ww * .5)
        right.append(p - nn * ww * .5)
        if i < len(pts) - 1:  # pad between joints
            mid = (p + pts[i + 1]) / 2
            ww2 = width * (1.0 - .12 * i) * .96
            left.append(mid + nn * ww2 * .52)
            right.append(mid - nn * ww2 * .52)
    tip_d = (pts[-1] - pts[-2])
    tip_d = tip_d / (np.hypot(*tip_d) + 1e-9)
    tip = pts[-1] + tip_d * width * .38
    contour = left + [tip] + right[::-1]
    out.append(shape(contour, fill, rng, w, jit=.3, breaks=2,
                     shade=[(shade_col, right[1:] + [tip] + [p - (p - q) * .0 for p, q in zip(pts[::-1], pts[::-1])])] if shade_col else None))
    # crease ticks at knuckles
    for i in (1, 2):
        p = pts[i]
        d = pts[i + 1] - pts[i - 1]
        d = d / (np.hypot(*d) + 1e-9)
        nn = np.array([-d[1], d[0]])
        ww = width * .32
        out.append(fine([p + nn * ww - d * 1, p - nn * ww * .2 + d * 1.5], 1.8, rng, taper=(.3, .4)))
        out.append(fine([p + nn * ww * .7 + d * 3, p + d * 4.5], 1.5, rng, taper=(.3, .4)))
    if nail:
        nb = pts[-1] - tip_d * width * .15
        nn = np.array([-tip_d[1], tip_d[0]])
        nl = [nb + nn * width * .22, nb - nn * width * .22,
              pts[-1] + tip_d * width * .2 - nn * width * .18, pts[-1] + tip_d * width * .22 + nn * width * .18]
        out.append(poly(nl, PAL["skin_d"]))
        out.append(ink([nl[0], nl[3], nl[2], nl[1]], 1.6, rng, taper=(.2, .2), wob=.1))
    return "".join(out), pts


def hand(rng, cx, cy, scale=1.0, ang=0.0, lit=True, pose="open", ring=False, flip=1, w=3.2):
    """A whole hand. pose: open / fist / grip / point / spread"""
    fill = PAL["skin"] if lit else PAL["skin_d"]
    shade = PAL["skin_d"] if lit else "#9a4040"
    out = []
    s = scale

    def R(x, y):
        x *= flip
        c, sn = math.cos(ang), math.sin(ang)
        return (cx + (x * c - y * sn) * s, cy + (x * sn + y * c) * s)
    palm = [R(-26, -10), R(-6, -20), R(18, -18), R(30, -4), R(30, 22), R(16, 38), R(-12, 38), R(-28, 22)]
    curls = dict(open=(.12, .18), fist=(1.25, 1.35), grip=(.75, .9), point=(1.2, 1.3), spread=(.0, .05))[pose]
    fingers = []
    order = [(-20, -14, -1.80, 34, 13), (-5, -19, -1.62, 40, 13.5), (10, -18, -1.48, 38, 13), (24, -12, -1.30, 30, 11.5)]
    spread = .18 if pose == "spread" else .0
    for i, (fx, fy, fa, fl, fw) in enumerate(order):
        c = curls[0] if not (pose == "point" and i == 1) else .05
        a = fa + (i - 1.5) * spread
        if flip < 0:
            a = math.pi - a
        fingers.append((R(fx, fy), a + ang, fl * s, fw * s, c * flip))
    th_base = R(-24, 16)
    th_a = (-2.6 if pose in ("open", "spread", "point") else -2.0) * 1
    if flip < 0:
        th_a = math.pi - th_a
    out.append(shape(palm, fill, rng, w, jit=.5, shade=[(shade, [R(30, -4), R(30, 22), R(16, 38), R(4, 38), R(8, 6)])]))
    # palm crease + knuckle bumps
    out.append(fine([R(-14, 14), R(2, 22), R(20, 18)], 1.8, rng))
    for fp, fa, fl, fw, c in fingers:
        f, pts = finger(rng, fp, fa, fl, fw, fill, curl=c, w=w * .85, shade_col=shade)
        out.append(f)
    if ring:
        fp, fa, fl, fw, c = fingers[2]
        bx, by = fp
        rp = (bx + math.cos(fa) * fl * .3, by + math.sin(fa) * fl * .3)
        out.append(shape(ellipse_pts(rp[0], rp[1], fw * .62, fw * .3, 10, rot=fa + math.pi / 2), PAL["gold"], rng, 2.2, jit=.2))
        out.append(shape(ellipse_pts(rp[0] + math.cos(fa - math.pi / 2) * 2, rp[1] + math.sin(fa - math.pi / 2) * 2, fw * .3, fw * .3, 10),
                         PAL["red"], rng, 2, jit=.2))
        out.append(sparkle(rp[0] + 3, rp[1] - 3, fw * .5))
    th, _ = finger(rng, th_base, th_a + ang, 30 * s, 14 * s, fill, curl=.25 * flip, w=w * .85, shade_col=shade)
    out.append(th)
    # knuckle bumps
    for fp, fa, fl, fw, c in fingers[:3]:
        out.append(fine([(fp[0] - 3, fp[1] + 4), (fp[0], fp[1] + 2), (fp[0] + 3, fp[1] + 4)], 1.6, rng))
    return "".join(out)


# ---------------------------------------------------------------- render
def svg_doc(body, w, h, vb=None, bg=None):
    vb = vb or f"0 0 {w} {h}"
    b = f'<rect x="-10000" y="-10000" width="30000" height="30000" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb}">'
            f'{b}{body}</svg>')


_rs = None


def _rsvg():
    global _rs
    if _rs is None:
        import ctypes as C
        r = C.CDLL("librsvg-2.so.2"); c = C.CDLL("libcairo.so.2")
        r.rsvg_handle_new_from_data.restype = C.c_void_p
        r.rsvg_handle_new_from_data.argtypes = [C.c_char_p, C.c_size_t, C.c_void_p]
        r.rsvg_handle_render_document.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p]
        c.cairo_image_surface_create.restype = C.c_void_p
        c.cairo_create.restype = C.c_void_p
        c.cairo_create.argtypes = [C.c_void_p]
        c.cairo_image_surface_get_data.restype = C.POINTER(C.c_ubyte)
        c.cairo_image_surface_get_data.argtypes = [C.c_void_p]
        c.cairo_image_surface_get_stride.argtypes = [C.c_void_p]
        c.cairo_surface_flush.argtypes = [C.c_void_p]
        c.cairo_destroy.argtypes = [C.c_void_p]
        c.cairo_surface_destroy.argtypes = [C.c_void_p]
        g = C.CDLL("libgobject-2.0.so.0"); g.g_object_unref.argtypes = [C.c_void_p]
        _rs = (C, r, c, g)
    return _rs


def rasterize(svg, w, h):
    """SVG string -> RGBA PIL image through librsvg (same renderer as rsvg-convert), via ctypes."""
    C, r, c, g = _rsvg()
    data = svg.encode()
    err = C.c_void_p()
    hd = r.rsvg_handle_new_from_data(data, len(data), C.byref(err))
    if not hd:
        raise RuntimeError("rsvg parse failed")
    surf = c.cairo_image_surface_create(0, int(w), int(h))
    cr = c.cairo_create(surf)
    vp = (C.c_double * 4)(0, 0, w, h)
    r.rsvg_handle_render_document(hd, cr, vp, C.byref(err))
    c.cairo_surface_flush(surf)
    st = c.cairo_image_surface_get_stride(surf)
    buf = c.cairo_image_surface_get_data(surf)
    a = np.ctypeslib.as_array(buf, shape=(int(h), st))[:, :int(w) * 4].reshape(int(h), int(w), 4).copy()
    c.cairo_destroy(cr); c.cairo_surface_destroy(surf); g.g_object_unref(hd)
    b, gg, rr, al = [a[..., i].astype(np.float32) for i in range(4)]
    m = np.maximum(al, 1) / 255.0
    rgba = np.stack([np.clip(rr / m, 0, 255), np.clip(gg / m, 0, 255), np.clip(b / m, 0, 255), al], -1)
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")
