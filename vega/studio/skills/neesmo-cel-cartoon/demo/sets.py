"""Sets for The Mouse Tower. Each set returns depth layers as SVG fragments in world coords.
World is W x H; camera crops a 1080x1920 window (scaled)."""
import math
import numpy as np
from kit import *

P_ = PAL
W, H = 1500, 2600
NIGHT = P_["cobalt_d"]


def moon(cx, cy, r):
    out = []
    for k, op in ((3.2, .06), (2.4, .08), (1.8, .12), (1.35, .18)):
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r * k:.0f}" fill="{P_["cream"]}" fill-opacity="{op}"/>')
    rng = seed("moon")
    out.append(shape(ellipse_pts(cx, cy, r, r, 18), P_["cream"], rng, 3.6, jit=.6,
                     shade=[(P_["cream_d"], [(cx + r * .2, cy - r * 2), (cx + r * 2, cy - r * 2), (cx + r * 2, cy + r * 2),
                                             (cx + r * .6, cy + r * 2)])]))
    out.append(dots(rng, (cx - r * .6, cy - r * .5, cx + r * .5, cy + r * .5), 10, 3, col=P_["cream_d"], op=.9))
    return "".join(out)


def stars(rng, region, n):
    x0, y0, x1, y1 = region
    return "".join(sparkle(rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(5, 11), P_["cream"]) for _ in range(n))


def sky_night(t=0, mx=1050, my=520, mr=110):
    out = [f'<rect x="-2000" y="-2000" width="{W + 4000}" height="{H + 4000}" fill="{NIGHT}"/>']
    # two-tone sky split by a hard diagonal
    out.append(poly([(-400, -400), (W + 400, -400), (W + 400, 300), (-400, 1100)], "#1a2862"))
    out.append(stars(seed("stars"), (0, 0, W, 900), 22))
    out.append(moon(mx, my, mr))
    # drifting clouds (cream_d, flat)
    for i in range(3):
        rng = seed(f"cloud{i}")
        cx = (200 + i * 520 + t * 14 * (1 + i * .3)) % (W + 600) - 300
        cy = 300 + i * 260
        pts = [(cx - 160, cy + 20), (cx - 120, cy - 20), (cx - 50, cy - 40), (cx + 40, cy - 36), (cx + 140, cy - 10),
               (cx + 180, cy + 22)]
        out.append(shape(pts, P_["cobalt"], rng, 3, jit=2, shade=[(P_["cobalt_l"], [(cx - 200, cy - 80), (cx + 200, cy - 80), (cx + 200, cy - 20), (cx - 200, cy + 0)])]))
    return "".join(out)


def hills(rng, y, amp, col, col2=None, n=7, seed_name="h"):
    pts = [(-300, H + 200)]
    for i in range(n + 1):
        x = -300 + (W + 600) * i / n
        pts.append((x, y - amp * (.5 + .5 * math.sin(i * 1.7 + rng.uniform(0, 1)))))
    pts.append((W + 300, H + 200))
    shade = [(col2, [(-300, y - amp - 50), (W * .5, y - amp - 50), (W * .2, H + 300), (-300, H + 300)])] if col2 else None
    return shape(pts, col, rng, 4, jit=2, shade=shade, breaks=5)


# ============================================================== SET A: the burning barn
def flame(rng_name, cx, by, wd, ht, t, col_out=None, col_in=None):
    """Animated flame tongue cluster."""
    out = []
    col_out = col_out or P_["red"]
    col_in = col_in or P_["gold"]
    rng = seed(rng_name)
    for layer, (c, k) in enumerate(((col_out, 1.0), (col_in, .62), (P_["gold_l"], .32))):
        pts = [(cx - wd / 2 * k, by)]
        n = 5
        for i in range(n):
            ph = t * 7 + i * 1.9 + rng.uniform(0, 6)
            x = cx - wd / 2 * k + wd * k * (i + .5) / n + math.sin(ph) * 10 * k
            y = by - ht * k * (0.55 + .45 * abs(math.sin(i * 1.3 + 1))) - math.sin(ph * 1.3) * 26 * k
            pts.append((x, y))
            pts.append((cx - wd / 2 * k + wd * k * (i + 1) / n, by - ht * k * .3 + math.sin(ph) * 8))
        pts.append((cx + wd / 2 * k, by))
        out.append(f'<path d="{path_d(catmull(pts, True))}" fill="{c}"/>')
        if layer == 0:
            out.append(outline(pts, rng, 3.2, 3))
    return "".join(out)


def embers(t, region, n=26, name="emb"):
    rng = seed(name)
    x0, y0, x1, y1 = region
    out = []
    for i in range(n):
        sp = rng.uniform(60, 140)
        ph = rng.uniform(0, 1)
        life = (t * sp / (y1 - y0) + ph) % 1
        x = rng.uniform(x0, x1) + math.sin(t * 2 + i) * 20
        y = y1 - life * (y1 - y0)
        r = rng.uniform(2.5, 5) * (1 - life * .6)
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{P_["gold_l"] if i % 3 else P_["skin_l"]}"/>')
    return "".join(out)


def smoke(t, cx, by, name="smk", n=6):
    rng = seed(name)
    out = []
    for i in range(n):
        life = (t * .18 + i / n) % 1
        y = by - life * 1000
        x = cx + math.sin(life * 4 + i) * 60 + life * 260
        r = 60 + life * 160
        pts = ellipse_pts(x, y, r, r * .7, 12, wob=.12, rng=seed(f"{name}{i}"))
        col = P_["cobalt"] if i % 2 else P_["cobalt_l"]
        op = .75 * (1 - life)
        out.append(f'<path d="{path_d(catmull(pts, True))}" fill="{col}" fill-opacity="{op:.2f}"/>')
    return "".join(out)


def barn_layers(t=0):
    L = {}
    L["sky"] = sky_night(t, mx=260, my=420, mr=90)
    L["back"] = (hills(seed("barn.hill1"), 1300, 160, "#22336f", seed_name="a")
                 + hills(seed("barn.hill2"), 1450, 120, P_["cobalt"], P_["cobalt_d"]))
    # barn: mid layer
    out = []
    bx0, bx1, by0, by1 = 260, 1240, 1060, 1900
    rng = seed("barn.walls")
    # fire glow on the ground (flat salmon patch)
    gnd = [(-100, 1880), (300, 1870), (700, 1890), (1100, 1872), (1600, 1885), (1600, 2200), (-100, 2200)]
    out.append(shape(gnd, P_["skin_d"], seed("barn.yard"), 0, line=False,
                     shade=[(P_["cobalt_d"], [(900, 1800), (1700, 1800), (1700, 2300), (600, 2300)])],
                     inner=ticks(seed("barn.yardt"), (0, 1900, W, 2120), 60, 12, ang=.2, w=2.4, col=INK, op=.5)))
    # smoke behind
    out.append(smoke(t, 760, 1000, "barn.smoke", 7))
    # roof
    roof = [(200, 1090), (750, 700), (1300, 1090)]
    out.append(shape(roof, P_["red_d"], seed("barn.roof"), 4.6, jit=1.6, sharp=True,
                     shade=[(NIGHT, [(750, 650), (1400, 650), (1400, 1120), (1000, 1120)])],
                     inner=dash_rows(seed("barn.thatch"), (200, 720, 1300, 1090), 9, 26, 22, ang=1.3, col=INK, op=.55)))
    # walls: planks, lit salmon left, cobalt right (hard diagonal)
    wall = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
    inner = ""
    for i, x in enumerate(range(bx0, bx1, 70)):
        inner += ink([(x, by0), (x + 2, (by0 + by1) / 2), (x - 1, by1)], 3, seed(f"plank{i}"), taper=(.05, .05))
    inner += grain(seed("barn.grain"), (bx0, by0, bx1, by1), 90, 30, 2)
    # door
    inner += poly([(640, 1420), (880, 1420), (880, 1900), (640, 1900)], "#2a0c0c")
    out.append(shape(wall, P_["skin"], rng, 4.6, jit=1.0, inner=inner, sharp=True,
                     shade=[(P_["cobalt"], [(820, 1000), (1300, 1000), (1300, 1950), (560, 1950)])], breaks=4))
    # door planks & cross brace
    rd = seed("barn.door")
    out.append(ink([(640, 1420), (880, 1900)], 5, rd))
    out.append(ink([(880, 1420), (640, 1900)], 5, rd))
    out.append(ink([(636, 1418), (884, 1418)], 5, rd))
    # beam + lock bar across the door (they're locked in)
    out.append(shape([(600, 1600), (920, 1590), (924, 1630), (600, 1640)], P_["gold_d"], seed("barn.bar"), 4, sharp=True))
    out.append(shape(ellipse_pts(760, 1660, 22, 28, 10), INK, seed("barn.lock"), 3))
    out.append(sparkle(752, 1650, 12))
    # windows with fire inside + hands reaching
    for k, wx in enumerate((400, 1080)):
        out.append(shape([(wx - 70, 1200), (wx + 70, 1200), (wx + 70, 1320), (wx - 70, 1320)], "#2a0c0c", seed(f"bw{k}"), 4, sharp=True))
        out.append(flame(f"bwf{k}", wx, 1320, 130, 120, t + k))
        out.append(ink([(wx, 1196), (wx, 1324)], 5, seed(f"bwb{k}")))
    # roof fire
    for k, (fx, fy, fw, fh) in enumerate(((460, 930, 260, 320), (760, 760, 300, 380), (1060, 940, 240, 300))):
        out.append(flame(f"rf{k}", fx, fy, fw, fh, t + k * .7))
    out.append(embers(t, (300, 300, 1300, 1100), 34, "barn.emb"))
    L["mid"] = "".join(out)
    # foreground: grass tufts + fence
    out = []
    rf = seed("barn.fence")
    for i, x in enumerate(range(-40, W + 80, 150)):
        out.append(shape([(x, 2080), (x + 26, 2076), (x + 30, 2330), (x + 2, 2334)], P_["cobalt_d"], seed(f"fp{i}"), 4, sharp=True))
    out.append(shape([(-60, 2150), (W + 60, 2130), (W + 60, 2160), (-60, 2182)], P_["cobalt"], rf, 4, sharp=True,
                     inner=grain(rf, (-60, 2130, W + 60, 2182), 30, 40)))
    out.append(shape([(-100, 2300), (W + 100, 2280), (W + 100, H + 200), (-100, H + 200)], P_["cobalt_d"], seed("barn.gnd"), 4, sharp=True))
    rg = seed("barn.grass")
    for i in range(40):
        x = rg.uniform(-50, W + 50)
        y = rg.uniform(2290, 2600)
        sw = math.sin(t * 2 + i) * 6
        out.append(ink([(x, y), (x + 4 + sw, y - 30), (x + 10 + sw * 1.5, y - 52)], 4, rg, col=INK, taper=(.05, .9)))
    L["fore"] = "".join(out)
    return L


# ============================================================== SET B: the tower on the island
def water(t, y0, y1, name="river"):
    rng = seed(name)
    out = [poly([(-300, y0), (W + 300, y0), (W + 300, H + 300), (-300, H + 300)], P_["cobalt"])]
    out.append(poly([(-300, y0 + 260), (W + 300, y0 + 60), (W + 300, H + 300), (-300, H + 300)], P_["cobalt_d"]))
    # moon path: salmon/cream dashes that shimmer
    for i in range(70):
        y = y0 + 20 + (i / 70) ** 1.4 * (y1 - y0)
        wdt = 40 + (y - y0) * .22
        x = 1050 + rng.uniform(-wdt, wdt) + math.sin(t * 3 + i) * 10
        l = rng.uniform(20, 60) * (1 + (y - y0) / 800)
        col = P_["cream"] if i % 3 else P_["skin_l"]
        out.append(ink([(x - l / 2, y), (x + l / 2, y + 1)], 4 + (y - y0) / 300, seed(f"{name}.m{i}"), col=col, taper=(.4, .4),
                       smooth=False))
    # ripple dashes
    for i in range(80):
        y = rng.uniform(y0 + 30, y1)
        x = (rng.uniform(-100, W + 100) + t * 18) % (W + 200) - 100
        l = rng.uniform(16, 44) * (1 + (y - y0) / 900)
        out.append(ink([(x, y), (x + l, y)], 2.6 + (y - y0) / 500, seed(f"{name}.r{i}"), col=P_["cobalt_l"], taper=(.4, .4),
                       smooth=False))
    return "".join(out)


def tower(cx, base, t=0, lit_window=True):
    out = []
    rng = seed("tower")
    wd, ht = 340, 960
    x0, x1, y1 = cx - wd / 2, cx + wd / 2, base
    y0 = base - ht
    body = [(x0, y1), (x0 + 6, y0), (x1 - 6, y0), (x1, y1)]
    # moonlight from upper left: lit = salmon, shadow = cobalt, hard diagonal
    inner = masonry(seed("tower.mas"), (x0, y0, x1, y1), 44, (60, 110), 2.6, col=INK, crack_n=4)
    out.append(shape(body, P_["skin"], rng, 4.8, jit=1.0, inner=inner, sharp=True,
                     shade=[(P_["cobalt"], [(cx + 30, y0 - 50), (x1 + 80, y0 - 50), (x1 + 80, y1 + 50), (cx - 90, y1 + 50)])],
                     breaks=4))
    # crenellations
    for i in range(5):
        cx0 = x0 - 14 + i * (wd + 28) / 5
        out.append(shape([(cx0, y0), (cx0 + 50, y0), (cx0 + 50, y0 - 54), (cx0, y0 - 54)],
                         P_["skin"] if i < 3 else P_["cobalt"], seed(f"cren{i}"), 4, sharp=True))
    out.append(shape([(x0 - 24, y0 + 10), (x1 + 24, y0 + 10), (x1 + 24, y0 - 8), (x0 - 24, y0 - 8)], P_["skin_d"], seed("ledge"), 4, sharp=True))
    # pointed roof turret
    out.append(shape([(cx - 80, y0 - 50), (cx, y0 - 330), (cx + 80, y0 - 50)], P_["red_d"], seed("troof"), 4.4, sharp=True,
                     shade=[(NIGHT, [(cx, y0 - 400), (cx + 200, y0 - 400), (cx + 200, y0), (cx + 20, y0)])]))
    # flag
    ph = t * 5
    fl = [(cx, y0 - 330), (cx, y0 - 410), (cx + 40, y0 - 400 + math.sin(ph) * 8), (cx + 90, y0 - 392 + math.sin(ph + 1) * 10),
          (cx + 50, y0 - 372 + math.sin(ph + 2) * 6), (cx, y0 - 368)]
    out.append(shape(fl[1:], P_["gold"], seed("flag"), 3))
    out.append(ink([(cx, y0 - 320), (cx, y0 - 420)], 4, seed("pole")))
    # windows: slit + lit top window
    for k, (wx, wy) in enumerate(((cx - 60, y0 + 200), (cx + 70, y0 + 520), (cx - 40, y0 + 700))):
        out.append(shape([(wx - 18, wy), (wx - 18, wy - 60), (wx, wy - 80), (wx + 18, wy - 60), (wx + 18, wy)],
                         P_["gold_l"] if (k == 0 and lit_window) else "#120a1c", seed(f"tw{k}"), 4, sharp=True))
        if k == 0 and lit_window:
            out.append(sparkle(wx - 2, wy - 40, 16))
    # door at base
    out.append(shape([(cx - 50, y1), (cx - 50, y1 - 120), (cx, y1 - 160), (cx + 50, y1 - 120), (cx + 50, y1)], "#120a1c", seed("tdoor"), 4, sharp=True))
    return "".join(out)


def island_layers(t=0):
    L = {}
    L["sky"] = sky_night(t, mx=1050, my=470, mr=120)
    L["back"] = (hills(seed("isl.h1"), 1240, 260, "#22336f")
                 + hills(seed("isl.h2"), 1340, 170, P_["cobalt"], P_["cobalt_d"])
                 # vineyard ticks on the hills
                 + ticks(seed("vines"), (0, 1200, W, 1330), 70, 10, ang=1.4, w=2.2, col=NIGHT, op=.8))
    out = [water(t, 1360, H, "river")]
    # island rock
    rk = [(380, 1580), (460, 1500), (620, 1470), (900, 1480), (1080, 1520), (1150, 1590), (1000, 1630), (500, 1640)]
    out.append(shape(rk, P_["skin_d"], seed("rock"), 4.6, jit=2,
                     shade=[(P_["cobalt_d"], [(760, 1400), (1300, 1400), (1300, 1700), (640, 1700)])],
                     inner=crack(seed("rc1"), 520, 1560, .2, 120) + crack(seed("rc2"), 900, 1540, 2.6, 100)))
    out.append(tower(760, 1500, t))
    # water lapping at the rock (animated dashes)
    rw = seed("lap")
    for i in range(10):
        x = 420 + i * 72
        y = 1640 + math.sin(t * 4 + i) * 4
        out.append(ink([(x, y), (x + 40, y - 2)], 4, seed(f"lap{i}"), col=P_["cream"], taper=(.3, .3), smooth=False))
    L["mid"] = "".join(out)
    # fore: reeds on the bank, bottom corners
    out = []
    for i in range(26):
        rr = seed(f"reed{i}")
        x = (i * 41 + rr.uniform(-12, 12)) if i < 13 else (W - (i - 13) * 41 + rr.uniform(-12, 12))
        y = H - 40 + rr.uniform(-40, 40)
        hgt = rr.uniform(260, 460)
        sw = math.sin(t * 1.6 + i * .6) * 18
        out.append(ink([(x, y), (x + sw * .4, y - hgt * .5), (x + sw, y - hgt)], 7, rr, col=INK, taper=(.02, .9)))
        if i % 3 == 0:
            out.append(shape(ellipse_pts(x + sw, y - hgt - 30, 10, 34, 10), P_["red_d"], rr, 3))
    L["fore"] = "".join(out)
    return L


# ============================================================== SET C: the tower stair
def stair_layers(t=0):
    L = {}
    out = [f'<rect x="-2000" y="-2000" width="{W + 4000}" height="{H + 4000}" fill="{P_["cobalt_d"]}"/>']
    # curved back wall: cobalt with masonry
    wall = [(-200, -200), (W + 200, -200), (W + 200, H + 200), (-200, H + 200)]
    out.append(shape(wall, P_["cobalt"], seed("st.wall"), 0, line=False,
                     inner=masonry(seed("st.mas"), (-100, -100, W + 100, H + 100), 64, (90, 170), 3.4, col=INK, crack_n=6)
                     + poly([(-200, 1400), (W + 200, 900), (W + 200, H + 200), (-200, H + 200)], P_["cobalt_d"], .55)))
    # slit window top right with moon
    sw = [(1110, 380), (1110, 230), (1150, 180), (1190, 230), (1190, 380)]
    out.append(shape(sw, P_["cream"], seed("st.slit"), 4.4, sharp=True))
    L["sky"] = "".join(out)
    # light shaft: flat diagonal band from the slit, landing as warm patch
    out = []
    out.append(poly([(1110, 300), (1190, 300), (620, 1900), (180, 1960)], P_["cobalt_l"], .55))
    out.append(poly([(150, 1960), (640, 1890), (760, 2010), (240, 2080)], P_["skin_l"], .0))
    # dust motes in the shaft
    rd = seed("motes")
    for i in range(24):
        f = ((t * .05 + rd.uniform(0, 1)) % 1)
        x = 1150 - f * 760 + rd.uniform(-90, 90)
        y = 300 + f * 1620
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rd.uniform(2, 4):.1f}" fill="{P_["cream"]}" fill-opacity=".8"/>')
    L["back"] = "".join(out)
    # straight flight climbing from lower-left to upper-right along the wall
    for i in range(14):
        rs = seed(f"step{i}")
        sx = -80 + i * 115
        sy = 2300 - i * 105
        d = 210  # tread depth (drawn as a slanted top face)
        tread = [(sx, sy), (sx + 118, sy), (sx + 118 + 90, sy - 50), (sx + 90, sy - 50)]
        riser = [(sx, sy), (sx + 118, sy), (sx + 118, sy + 105), (sx, sy + 105)]
        out.append(shape(riser + [(sx, sy + 900), (sx + 118, sy + 900)][:0], P_["cobalt"], seed(f"riser{i}"), 4, jit=.8,
                         sharp=True, inner=masonry(seed(f"rm{i}"), (sx, sy, sx + 118, sy + 105), 52, (50, 90), 2.2, crack_n=0)))
        out.append(shape(tread, P_["skin"] if i % 2 else P_["skin_d"], rs, 4, jit=.8, sharp=True,
                         inner=crack(rs, sx + 30, sy - 20, 0, 50, 2, 1)))
        # side face of the flight (solid wall under the steps)
        out.append(shape([(sx, sy + 105), (sx + 118, sy + 105), (sx + 118, H + 300), (sx, H + 300)], P_["cobalt_d"],
                         seed(f"under{i}"), 0, line=False, sharp=True))
    out.append(ink([(-80 + 0, 2405), (-80 + 14 * 115, 2405 - 14 * 105)], 5, seed("stair.edge")))
    # torch on the wall with sparkle
    out.append(shape([(200, 760), (240, 760), (230, 900), (210, 900)], P_["gold_d"], seed("torch"), 4, sharp=True))
    out.append(flame("torchf", 220, 770, 90, 150, t))
    out.append(sparkle(214, 700, 22))
    out.append(embers(t, (150, 300, 300, 760), 10, "torch.emb"))
    L["mid"] = "".join(out)
    # fore: dark arch framing
    out = [poly([(-200, -200), (300, -200), (180, 400), (90, 1200), (60, H + 200), (-200, H + 200)], "#120a1c"),
           poly([(W + 200, -200), (W - 260, -200), (W - 160, 500), (W - 90, 1300), (W - 60, H + 200), (W + 200, H + 200)], "#120a1c")]
    out.append(ink([(300, -200), (180, 400), (90, 1200), (60, H + 200)], 5, seed("arch1")))
    out.append(ink([(W - 260, -200), (W - 160, 500), (W - 90, 1300), (W - 60, H + 200)], 5, seed("arch2")))
    L["fore"] = "".join(out)
    return L


SETS = dict(barn=barn_layers, island=island_layers, stair=stair_layers)
