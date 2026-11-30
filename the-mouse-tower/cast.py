"""Cast for The Mouse Tower: Bishop Hatto (huge), the peasant Wendel (thin), Brother Pip (short), mice."""
import math
import numpy as np
from kit import *

P_ = PAL


def smooth01(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def jaw(pts, D, ym, soft=70):
    """Jaw-drop warp: everything below the mouth line drops by D, fading in over `soft` px."""
    out = []
    for x, y in pts:
        out.append((x, y + D * smooth01((y - ym) / soft)))
    return out


# ======================================================================= HATTO
HATTO_EXPR = ["neutral", "blink", "smug", "laugh", "anger", "shock", "fear"]


def hatto_head(expr="neutral", look=(0, 0)):
    """Origin = neck point. Head ~360 wide, mitre to y=-650."""
    out = []
    D = dict(laugh=46, shock=78, fear=22, anger=8).get(expr, 0)
    ym = -62
    # ---- head mass (pear, lumpy)
    rng = seed("hatto.head")
    base = [(-104, -330), (-128, -282), (-140, -228), (-150, -176), (-166, -120), (-176, -70), (-182, -30),
            (-174, 8), (-150, 34), (-112, 56), (-62, 70), (0, 76), (60, 70), (110, 56), (150, 36), (176, 8),
            (184, -30), (176, -76), (164, -124), (150, -178), (140, -230), (128, -284), (102, -330), (0, -346)]
    H = jaw(base, D, ym)
    # ears (behind)
    re = seed("hatto.ears")
    for sx in (-1, 1):
        E = [(sx * 140, -214), (sx * 166, -226), (sx * 176, -196), (sx * 168, -158), (sx * 148, -146)]
        out.append(shape(E, P_["skin"] if sx < 0 else P_["skin_d"], re, 3.6, jit=.6))
        out.append(fine([(sx * 150, -206), (sx * 164, -196), (sx * 156, -168)], 2, re))
    shade = [(P_["skin_d"], jaw([(60, -400), (260, -400), (260, 140), (-40, 140), (30, 40), (120, -60), (90, -180)], D, ym)),
             (P_["skin_d"], jaw([(-200, 20), (200, 20), (200, 140), (-200, 140)], D * .9, ym))]
    light = [(P_["skin_l"], [(-100, -320), (-40, -330), (-20, -296), (-90, -262), (-128, -250)]),
             (P_["skin_l"], [(-156, -112), (-130, -128), (-118, -104), (-146, -90)])]
    out.append(shape(H, P_["skin"], rng, 4.4, jit=1.2, shade=shade, light=light, breaks=4))
    # ---- skin texture: pores, ticks
    rt = seed("hatto.pores")
    out.append(dots(rt, (-150, -150, -90, -60), 18, 1.3))
    out.append(dots(rt, (90, -150, 150, -60), 14, 1.3))
    out.append(ticks(rt, (-140, -290, 120, -250), 9, 8, ang=0.1, w=1.8))
    # forehead wrinkles following the skull
    rw = seed("hatto.wrinkles")
    up = {"shock": -18, "fear": -14, "anger": 10}.get(expr, 0)
    for i, y in enumerate((-292, -276, -260)):
        k = 1 - i * .1
        yy = y + up * (1 - i * .3)
        out.append(fine([(-96 * k, yy + 8), (-40, yy - 3), (10, yy + 2), (60, yy - 4), (98 * k, yy + 7)], 2.4, rw))
    if expr == "anger":
        out.append(fine([(-10, -238), (-4, -212)], 2.6, rw))
        out.append(fine([(10, -238), (6, -214)], 2.6, rw))
    # ---- eyes
    eye_state = {"blink": "blink", "shock": "shock", "anger": "angry", "smug": "smug", "laugh": "blink",
                 "fear": "shock"}.get(expr, "open")
    ey = -176 + (-6 if expr in ("shock", "fear") else 0)
    for sx in (-1, 1):
        rr = seed(f"hatto.eye{sx}")
        if expr == "laugh":
            out.append(ink([(sx * 62, ey + 2), (sx * 42, ey - 10), (sx * 22, ey + 2)], 4.6, rr))
            out.append(fine([(sx * 64, ey + 8), (sx * 72, ey + 14)], 2, rr))
            out.append(fine([(sx * 64, ey - 2), (sx * 74, ey - 4)], 2, rr))
        else:
            out.append(eye(rr, sx * 42, ey, 18, 12, look, eye_state, side=sx,
                           pupil=5.5 if expr != "fear" else 3.5, w=3.8))
        # stacked bags
        out.append(bags(seed(f"hatto.bags{sx}"), sx * 42 - (8 if sx > 0 else -8) * 0, ey + 16, 22 if sx < 0 else -22, 3))
    # ---- brows: pale, barbed, bushy
    by = {"anger": 10, "shock": -26, "fear": -20, "smug": -6}.get(expr, 0)
    for sx in (-1, 1):
        rb = seed(f"hatto.brow{sx}")
        tilt = {"anger": 22, "fear": -16, "shock": -6, "smug": -8 if sx > 0 else 4}.get(expr, 0)
        inner = (sx * 18, ey - 26 + by + tilt)
        outer = (sx * 76, ey - 30 + by - tilt * .3)
        mid = (sx * 46, ey - 42 + by + tilt * .2)
        B = [inner, mid, outer, (outer[0] - sx * 4, outer[1] + 10), (sx * 46, ey - 26 + by), (inner[0], inner[1] + 9)]
        out.append(shape(B, P_["cream"], rb, 2.8, jit=1.4))
        out.append(fur_edge(rb, [inner, mid, outer], 9, 9, 2.2, out_dir=-sx))
    # ---- nose: big bulb
    rn = seed("hatto.nose")
    flare = 8 if expr == "anger" else 0
    out.append(fine([(-14, -190), (-18, -150)], 2.4, rn))
    N = [(-8, -176), (16, -170), (30, -140), (48, -114), (46, -92), (26, -80), (0, -84), (-20, -80), (-40, -92 + flare * 0),
         (-46, -108), (-30, -124), (-18, -150)]
    out.append(shape(N, P_["skin"], rn, 4.2, jit=.8,
                     shade=[(P_["skin_d"], [(14, -170), (60, -140), (60, -70), (0, -80), (22, -110)])],
                     light=[(P_["skin_l"], ellipse_pts(-8, -118, 13, 10, 10))]))
    # nostrils
    for sx in (-1, 1):
        nx = sx * (22 + flare)
        out.append(poly(ellipse_pts(nx + (4 if sx > 0 else 0), -88, 7 + flare * .4, 4 + flare * .3, 10), INK))
        out.append(ink([(sx * (38 + flare), -104), (sx * (46 + flare), -94), (sx * (38 + flare), -84)], 3.2, rn))
    out.append(dots(seed("hatto.nosepores"), (-30, -128, 36, -96), 10, 1.2))
    # ---- nose-to-jowl folds (deep)
    rf = seed("hatto.folds")
    for sx in (-1, 1):
        F = jaw([(sx * 48, -110), (sx * 70, -76), (sx * 80, -38), (sx * 74, -4)], D * .8, ym)
        out.append(ink(F, 4.0, rf, taper=(.1, .5)))
        F2 = jaw([(sx * 100, -70), (sx * 116, -28), (sx * 112, 12)], D * .9, ym)
        out.append(fine(F2, 2.6, rf))
    # ---- mouth
    rm = seed("hatto.mouth")
    out.append(hatto_mouth(expr, D, ym, rm))
    # ---- chins
    rc = seed("hatto.chins")
    for i, (y, wd) in enumerate(((24, 54), (44, 92), (60, 128))):
        C = jaw([(-wd * .7, y - 2), (-wd * .3, y + 5), (wd * .3, y + 5), (wd * .7, y - 2)], D, ym)
        out.append(fine(C, 2.4 - i * .3, rc, op=.6))
    out.append(ticks(rc, (-80, -10 + D, 80, 20 + D), 8, 6, ang=1.4, w=1.8))
    # ---- mitre
    out.append(mitre())
    return "".join(out)


def hatto_mouth(expr, D, ym, rng):
    out = []
    if expr in ("neutral", "blink"):
        L = [(-40, ym + 4), (-14, ym - 2), (12, ym - 1), (40, ym + 6)]
        out.append(shape([(-38, ym + 4), (0, ym - 4), (38, ym + 5), (0, ym + 14)], P_["skin_d"], rng, 0, line=False, jit=.4))
        out.append(ink(L, 4.4, rng))
        out.append(fine([(-20, ym + 18), (0, ym + 22), (22, ym + 18)], 2.2, rng))
        out.append(fine([(42, ym + 2), (50, ym + 10)], 2, rng))
    elif expr == "smug":
        L = [(-42, ym + 8), (-16, ym + 4), (16, ym - 4), (46, ym - 14)]
        out.append(ink(L, 4.6, rng))
        # gold tooth peeking at the high corner
        out.append(teeth_row(rng, 18, 38, ym - 6, 9, 1, gold_idx=(0,), up=True))
        out.append(fine([(46, ym - 14), (56, ym - 22)], 2.4, rng))
        out.append(fine([(-14, ym + 22), (12, ym + 20)], 2.2, rng))
    elif expr in ("laugh", "shock", "anger", "fear"):
        # fully drawn open mouth: lip rim, dark interior, tongue, both rows of teeth, gums
        if expr == "laugh":
            top = [(-70, ym - 6), (-30, ym - 14), (0, ym - 12), (30, ym - 14), (72, ym - 8)]
            bot = [(60, ym + D * .7), (24, ym + D + 10), (-24, ym + D + 10), (-60, ym + D * .7)]
        elif expr == "shock":
            top = [(-40, ym - 8), (-16, ym - 18), (16, ym - 18), (40, ym - 8)]
            bot = [(44, ym + D * .6), (20, ym + D + 8), (-20, ym + D + 8), (-44, ym + D * .6)]
        elif expr == "fear":
            top = [(-48, ym), (-20, ym - 8), (12, ym - 4), (46, ym - 10)]
            bot = [(42, ym + 10), (14, ym + D + 6), (-18, ym + D + 2), (-46, ym + 10)]
        else:  # anger: clenched grimace, teeth bared
            top = [(-60, ym - 2), (-24, ym - 12), (24, ym - 12), (60, ym - 2)]
            bot = [(56, ym + 18), (20, ym + 26), (-20, ym + 26), (-56, ym + 18)]
        M = top + bot
        lip = []
        for x, y in M:
            lip.append((x * 1.12, y + (-5 if (x, y) in top else 6)))
        out.append(shape(lip, P_["skin_d"], rng, 0, jit=.5, line=False))  # lip rim
        inner = ""
        if expr != "anger":
            # tongue
            tx = 0
            inner += shape([(-34, ym + D + 14), (-20, ym + D * .55), (20, ym + D * .5), (36, ym + D + 14)],
                           P_["red"], rng, 2.6, jit=.6)
            inner += fine([(0, ym + D * .62), (0, ym + D * .85)], 2, rng)
        # upper gums + teeth
        x0, x1 = min(p[0] for p in top) + 8, max(p[0] for p in top) - 8
        ty = ym - 10 if expr != "anger" else ym - 6
        if expr in ("laugh", "anger"):
            inner += poly([(x0 - 10, ty - 14), (x1 + 10, ty - 14), (x1 + 10, ty + 2), (x0 - 10, ty + 2)], "#d9556a")
        inner += teeth_row(rng, x0 + 4, x1 - 4, ty + 1, 13 if expr != "fear" else 9, 8 if expr != "shock" else 6,
                           gold_idx=(5,) if expr in ("laugh", "anger") else (4,), up=True)
        by = (ym + D + 6) if expr != "anger" else ym + 22
        inner += teeth_row(rng, x0 + 12, x1 - 12, by, 10 if expr != "fear" else 7, 7 if expr != "shock" else 5,
                           up=False)
        out.append(shape(M, "#2a0c0c", rng, 4.2, jit=.6, inner=inner, breaks=2))
        if expr == "laugh":
            for sx in (-1, 1):
                out.append(ink([(sx * 72, ym - 8), (sx * 84, ym - 20)], 3, rng))
        if expr == "fear":
            for i, (sx, yy) in enumerate(((-1, -250), (1, -236))):
                out.append(shape([(sx * 104, yy), (sx * 112, yy + 22), (sx * 104, yy + 30), (sx * 96, yy + 22)],
                                 P_["lilac"], seed(f"sweat{i}"), 2.2, jit=.3))
    return "".join(out)


def mitre():
    rng = seed("hatto.mitre")
    out = []
    M = [(-118, -300), (-126, -380), (-110, -470), (-74, -560), (-20, -640), (0, -652), (24, -630), (78, -548),
         (114, -462), (126, -376), (118, -300), (0, -290)]
    shade = [(P_["gold_d"], [(20, -700), (200, -700), (200, -280), (60, -280)])]
    inner = ""
    rs = seed("hatto.mitre.scroll")
    for i in range(7):
        for j in range(3):
            x = -80 + j * 70 + (i % 2) * 34
            y = -360 - i * 38
            inner += scroll(rs, x, y, 9, 2.0, col=FINE, flip=1 if (i + j) % 2 else -1)
    # central red orphrey band
    inner += shape([(-26, -300), (-22, -620), (22, -620), (26, -300)], P_["red"], rng, 3.0, jit=.6,
                   shade=[(P_["red_d"], [(8, -640), (40, -640), (40, -280), (8, -280)])])
    out.append(shape(M, P_["gold"], rng, 4.4, jit=1.0, shade=shade, inner=inner,
                     light=[(P_["gold_l"], [(-100, -380), (-80, -480), (-50, -540), (-76, -470), (-96, -376)])]))
    # split line of the two peaks
    out.append(ink([(0, -652), (-4, -600), (-2, -560)], 3.2, rng))
    # base band with medallions
    band = [(-124, -300), (-122, -350), (0, -360), (122, -350), (124, -300), (0, -290)]
    out.append(shape(band, P_["red"], rng, 4.2, jit=.6, shade=[(P_["red_d"], [(30, -380), (200, -380), (200, -280), (60, -280)])]))
    for k, x in enumerate((-84, -28, 28, 84)):
        out.append(medallion(seed(f"hatto.med{k}"), x, -324, 14, P_["gold"], 2.4))
    out.append(sparkle(-60, -500, 16))
    # jewel cross at top
    out.append(shape(ellipse_pts(0, -560, 16, 16, 10), P_["cobalt"], rng, 3, jit=.4))
    out.append(sparkle(-5, -566, 9))
    return "".join(out)


def hatto_body():
    """Huge pear body in red cope with gold brocade orphrey, cream alb. Origin = neck point."""
    rng = seed("hatto.body")
    out = []
    # alb skirt
    out.append(shape([(-210, 600), (-330, 895), (-170, 912), (0, 902), (170, 912), (330, 895), (210, 600)], P_["cream"],
                     seed("hatto.alb"), 4.2, jit=1.0, sharp=True,
                     shade=[(P_["cream_d"], [(40, 560), (360, 560), (360, 930), (140, 930)])]))
    ra = seed("hatto.albticks")
    for x in (-180, -90, 0, 90, 180):
        out.append(fine([(x * .9, 730), (x * 1.2, 820), (x * 1.5, 896)], 2.2, ra))
    # shoes
    for sx in (-1, 1):
        out.append(shape([(sx * 60, 890), (sx * 190, 880), (sx * 210, 910), (sx * 50, 918)], P_["red_d"], seed(f"shoe{sx}"), 4))
    # cope: big pear
    C = [(-120, 20), (-230, 90), (-320, 260), (-360, 440), (-340, 620), (-300, 700), (0, 720), (300, 700), (340, 620),
         (360, 440), (320, 260), (230, 90), (120, 20), (0, 40)]
    inner = ""
    rb = seed("hatto.brocade")
    for i in range(6):
        for j in range(7):
            x = -300 + j * 100 + (i % 2) * 50
            y = 140 + i * 100
            inner += medallion(seed(f"cope{i}.{j}"), x, y, 16, P_["red_d"], 2.0) if (i + j) % 2 == 0 else \
                scroll(rb, x, y, 12, 2.0, col=P_["red_d"], flip=1 if j % 2 else -1)
    out.append(shape(C, P_["red"], rng, 4.6, jit=1.6, inner=inner,
                     shade=[(P_["red_d"], [(80, 0), (420, 0), (420, 760), (170, 760), (120, 400)])], breaks=4))
    # gold orphrey bands down the front, with scroll pattern
    for sx in (-1, 1):
        O = [(sx * 40, 40), (sx * 120, 30), (sx * 150, 700), (sx * 70, 712)]
        ro = seed(f"orphrey{sx}")
        inn = "".join(scroll(ro, sx * (78 + k * 4), 90 + k * 64, 13, 2.2, col=FINE, flip=sx) for k in range(10))
        out.append(shape(O, P_["gold"], ro, 4.0, jit=.8, inner=inn,
                         shade=[(P_["gold_d"], [(0, 0), (sx * 60, 0), (sx * 90, 760), (0, 760)])] if sx > 0 else None))
    # morse (big clasp) with sparkle
    out.append(medallion(seed("morse"), 0, 120, 40, P_["gold"], 3.4, petals=10))
    out.append(sparkle(-14, 104, 22))
    # collar ruff where head sits
    out.append(shape([(-140, 10), (-70, -14), (0, -8), (70, -14), (140, 10), (90, 50), (0, 56), (-90, 50)], P_["cream"],
                     seed("collar"), 4, jit=1, shade=[(P_["cream_d"], [(30, -30), (180, -30), (180, 70), (60, 70)])]))
    return "".join(out)


def hatto_arm(side=-1, pose="down", hand_pose="open"):
    """Big sleeve arm. Origin = shoulder pivot. Returns svg; points down (+y)."""
    rng = seed(f"hatto.arm{side}")
    out = []
    s = side
    lit = side < 0
    col = P_["red"] if lit else P_["red_d"]
    # sleeve: wide bell
    S = [(-s * 30, -20), (s * 70, -10), (s * 120, 240), (s * 150, 360), (s * 40, 380), (-s * 50, 350), (-s * 60, 160)]
    out.append(shape(S, col, rng, 4.4, jit=1.2,
                     shade=[(P_["red_d"], [(s * 40, -40), (s * 200, -40), (s * 200, 400), (s * 90, 400)])] if lit else None,
                     inner=dash_rows(seed(f"cuff{s}"), (-80 if s > 0 else -170, 300, 170 if s > 0 else 80, 370), 3, 10, 9,
                                     col=P_["gold_l"], op=.9)))
    # cuff band gold
    out.append(shape([(-s * 56, 330), (s * 150, 344), (s * 152, 372), (-s * 52, 360)], P_["gold"], seed(f"cuffb{s}"), 3.4))
    # hand
    out.append(hand_at(f"hatto.hand{s}", (s * 50, 300), (s * 50, 362), 1.7, lit, hand_pose, -s, lit))
    return "".join(out)


def hand_at(name, a, b, s, lit=True, pose="open", flip=1, ring=False, twist=0.0):
    """Hand whose wrist sits at b, fingers continuing the a->b direction."""
    d = np.array(b, float) - np.array(a, float)
    d = d / (np.hypot(*d) + 1e-9)
    ang = math.atan2(d[0], -d[1]) + twist
    dd = np.array([math.sin(ang), -math.cos(ang)])
    c = np.array(b, float) + dd * 34 * s
    return hand(seed(name), c[0], c[1], s, ang=ang, lit=lit, pose=pose, flip=flip, ring=ring)


def tube(pts, widths):
    """Outline points for a limb tube along a polyline."""
    P = catmull(pts)
    n = len(P)
    L, R = [], []
    for i in range(n):
        d = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        d = d / (np.hypot(*d) + 1e-9)
        nn = np.array([-d[1], d[0]])
        w = np.interp(i / (n - 1), np.linspace(0, 1, len(widths)), widths)
        L.append(P[i] + nn * w / 2)
        R.append(P[i] - nn * w / 2)
    return L + R[::-1]


def arm(name, pts, widths, fill, shade_col, hand_ang, hand_pose="open", hand_scale=1.4, lit=True, flip=1,
        cuff=None, ring=False):
    """Sleeved arm along pts (shoulder..wrist) with a hand at the end. Origin = shoulder."""
    rng = seed(name)
    T = tube(pts, widths)
    out = [shape(T[::4], fill if lit else shade_col, rng, 4.0, jit=.8)]
    if cuff:
        out.append(ink([T[len(T) // 2 - 6], T[len(T) // 2 + 5]], 3.2, rng))
    out.append(hand_at(name + ".hand", pts[-2], pts[-1], hand_scale, lit, hand_pose, flip, ring, hand_ang))
    return "".join(out)


# ======================================================================= WENDEL (thin peasant)
def wendel_head(expr="fear"):
    """Long gaunt face, long hooked nose, knit cap, stubble. Origin = neck point. ~200 wide, 420 tall."""
    out = []
    D = dict(shock=46, fear=26, grief=8).get(expr, 0)
    ym = -110
    rng = seed("wendel.head")
    base = [(-70, -360), (-92, -300), (-96, -220), (-92, -150), (-78, -90), (-58, -40), (-30, -6), (0, 4), (34, -6),
            (60, -42), (80, -92), (92, -152), (96, -222), (90, -300), (68, -360), (0, -380)]
    H = jaw(base, D, ym)
    out.append(shape(H, P_["skin"], rng, 4.0, jit=1.0,
                     shade=[(P_["skin_d"], jaw([(20, -420), (140, -420), (140, 40), (10, 40), (40, -140)], D, ym)),
                            (P_["skin_d"], [(-96, -180), (-60, -170), (-56, -120), (-90, -110)])],  # hollow cheek
                     light=[(P_["skin_l"], [(-76, -218), (-56, -228), (-50, -196), (-72, -190)])]))
    # cheekbone + hollow lines
    rw = seed("wendel.lines")
    for sx in (-1, 1):
        out.append(fine([(sx * 84, -200), (sx * 66, -170), (sx * 62, -126)], 2.4, rw))
    # stubble bristles
    rs = seed("wendel.stubble")
    sb = jaw([(-60, -90), (60, -90), (40, -10), (-40, -10)], D, ym)
    out.append(ticks(rs, (-60, -86 + D * .6, 60, -10 + D), 46, 5, ang=1.6, w=1.6, col=INK, op=.85, spread=.3))
    # eyes: sunken, worried
    ey = -230
    st = {"shock": "shock", "fear": "shock", "grief": "open", "neutral": "open"}.get(expr, "open")
    for sx in (-1, 1):
        re = seed(f"wendel.eye{sx}")
        out.append(shape(ellipse_pts(sx * 32, ey, 24, 18, 12), P_["skin_d"], re, 0, line=False, jit=.5))
        out.append(eye(re, sx * 32, ey, 12, 9, (0, .4 if expr == "grief" else 0), st, side=sx,
                       lid=.6 if expr == "grief" else .45))
        out.append(bags(seed(f"wendel.bags{sx}"), sx * 32, ey + 14, 16 * -sx, 2))
        # brows solid black, barbed, raised in fear
        rb = seed(f"wendel.brow{sx}")
        lift = {"fear": 18, "shock": 26, "grief": 14}.get(expr, 0)
        B = [(sx * 10, ey - 24 - lift), (sx * 34, ey - 34 - lift * .6), (sx * 56, ey - 26 - lift * .2),
             (sx * 54, ey - 20 - lift * .2), (sx * 12, ey - 17 - lift)]
        out.append(shape(B, INK, rb, 2, jit=.8))
        out.append(fur_edge(rb, B[:3], 6, 6, 2, out_dir=-sx))
    # long hooked nose
    rn = seed("wendel.nose")
    N = [(-6, -236), (10, -232), (22, -180), (40, -132), (36, -112), (14, -110), (0, -118), (-12, -124), (-10, -170)]
    out.append(shape(N, P_["skin"], rn, 3.8, jit=.6, shade=[(P_["skin_d"], [(10, -240), (60, -150), (40, -100), (8, -112)])],
                     light=[(P_["skin_l"], [(2, -200), (10, -196), (14, -160), (4, -164)])]))
    out.append(poly(ellipse_pts(18, -114, 6, 3, 8), INK))
    # mouth
    rm = seed("wendel.mouth")
    if expr in ("shock", "fear"):
        top = [(-26, ym + 4), (0, ym - 2), (26, ym + 4)]
        bot = [(22, ym + D * .7), (0, ym + D + 6), (-22, ym + D * .7)]
        inner = teeth_row(rm, -18, 18, ym + 2, 8, 4, up=True) + \
            shape([(-16, ym + D + 4), (-8, ym + D * .6), (8, ym + D * .6), (16, ym + D + 4)], P_["red"], rm, 2, jit=.4)
        out.append(shape(top + bot, "#2a0c0c", rm, 3.6, jit=.4, inner=inner))
    elif expr == "grief":
        out.append(ink([(-24, ym + 10), (-8, ym + 2), (10, ym + 2), (26, ym + 12)], 3.8, rm))
    else:
        out.append(ink([(-22, ym + 4), (0, ym + 2), (22, ym + 6)], 3.8, rm))
    for sx in (-1, 1):
        out.append(fine(jaw([(sx * 30, ym - 20), (sx * 40, ym + 10), (sx * 40, ym + 40)], D * .7, ym), 2.4, rm))
    # knit cap with dash rows
    rc = seed("wendel.cap")
    cap = [(-100, -300), (-96, -380), (-70, -440), (-10, -470), (50, -456), (90, -410), (104, -330), (100, -296), (0, -310)]
    out.append(shape(cap, P_["cobalt"], rc, 4.0, jit=1.0,
                     shade=[(P_["cobalt_d"], [(30, -500), (160, -500), (160, -280), (50, -280)])],
                     inner=dash_rows(rc, (-100, -460, 104, -330), 8, 12, 9, col=P_["cobalt_l"], op=.9)))
    out.append(shape([(-106, -290), (-104, -336), (0, -344), (108, -330), (108, -288), (0, -296)], P_["cobalt_d"],
                     seed("wendel.capband"), 3.6, inner=dash_rows(rc, (-106, -340, 108, -290), 2, 18, 8, ang=1.57,
                                                                  col=P_["cobalt_l"], op=.8)))
    return "".join(out)


def wendel_body():
    """Thin, tall, patched cream tunic. Origin = neck point."""
    out = []
    rng = seed("wendel.body")
    T = [(-50, 0), (-96, 30), (-110, 200), (-104, 470), (-118, 560), (118, 560), (104, 470), (110, 200), (96, 30), (50, 0)]
    inner = poly([(-60, 220), (-10, 214), (-6, 290), (-62, 296)], P_["cobalt"]) + \
        dash_rows(seed("wendel.stitch"), (-62, 214, -6, 296), 4, 1, 6, ang=0) + \
        poly([(30, 380), (80, 372), (84, 440), (34, 446)], P_["gold"])
    out.append(shape(T, P_["cream"], rng, 4.0, jit=1.2, inner=inner,
                     shade=[(P_["cream_d"], [(20, -20), (160, -20), (160, 600), (60, 600)])]))
    # rope belt
    out.append(shape([(-108, 320), (108, 316), (108, 336), (-108, 342)], P_["gold_d"], seed("belt"), 3))
    out.append(ticks(seed("belt.t"), (-104, 320, 104, 338), 14, 9, ang=1.1, w=1.8, col=INK))
    # ragged hem
    hem = [(-118, 560)] + [(-118 + i * 26, 560 + (14 if i % 2 else 0)) for i in range(10)]
    out.append(ink(hem, 3, seed("hem")))
    # thin legs
    for sx in (-1, 1):
        out.append(shape([(sx * 30, 570), (sx * 60, 570), (sx * 58, 800), (sx * 28, 800)], P_["skin_d" if sx > 0 else "skin"],
                         seed(f"wleg{sx}"), 3.6))
        out.append(shape([(sx * 14, 796), (sx * 76, 794), (sx * 84, 820), (sx * 10, 824)], INK, seed(f"wfoot{sx}"), 2))
    return "".join(out)


# ======================================================================= BROTHER PIP (short monk)
def pip_head(expr="neutral"):
    """Round head, tonsure ring of hair, big buck teeth, button nose. Origin = neck point. ~240 wide."""
    out = []
    D = dict(shock=40).get(expr, 0)
    ym = -60
    rng = seed("pip.head")
    base = [(-112, -150), (-120, -96), (-108, -40), (-76, -6), (-30, 10), (30, 10), (76, -6), (108, -40), (120, -96),
            (112, -150), (80, -200), (0, -222), (-80, -200)]
    out.append(shape(jaw(base, D, ym), P_["skin"], rng, 4.0, jit=1.0,
                     shade=[(P_["skin_d"], jaw([(40, -260), (160, -260), (160, 40), (0, 40), (60, -60)], D, ym))],
                     light=[(P_["skin_l"], ellipse_pts(-40, -180, 34, 18, 10))]))
    # tonsure: solid black barbed ring around the head
    rh = seed("pip.hair")
    for sx in (-1, 1):
        Hr = [(sx * 118, -96), (sx * 122, -140), (sx * 100, -184), (sx * 70, -200), (sx * 92, -172), (sx * 106, -130), (sx * 104, -90)]
        out.append(shape(Hr, INK, rh, 2.4, jit=.8))
        out.append(fur_edge(rh, Hr[:4], 10, 8, 2.2, out_dir=sx))
    # big ears
    for sx in (-1, 1):
        out.append(shape([(sx * 112, -110), (sx * 150, -130), (sx * 156, -84), (sx * 120, -60)], P_["skin"], seed(f"pip.ear{sx}"), 3.4))
    ey = -112
    for sx in (-1, 1):
        re = seed(f"pip.eye{sx}")
        out.append(eye(re, sx * 30, ey, 12, 9, (0, 0), "shock" if expr == "shock" else ("blink" if expr == "blink" else "open"),
                       side=sx))
        lift = 18 if expr == "shock" else 0
        out.append(ink([(sx * 16, ey - 22 - lift), (sx * 32, ey - 28 - lift), (sx * 46, ey - 22 - lift)], 4, re))
    rn = seed("pip.nose")
    out.append(shape(ellipse_pts(2, -80, 16, 13, 10), P_["skin_l"], rn, 3.4, jit=.4))
    rm = seed("pip.mouth")
    if expr == "shock":
        M = [(-22, ym - 4), (22, ym - 4), (20, ym + D), (0, ym + D + 8), (-20, ym + D)]
        out.append(shape(M, "#2a0c0c", rm, 3.4, inner=teeth_row(rm, -14, 14, ym - 3, 16, 2, up=True)))
    else:
        out.append(ink([(-30, ym - 4), (0, ym + 4), (30, ym - 6)], 3.8, rm))
        out.append(teeth_row(rm, -14, 14, ym - 1, 14, 2, up=True))
    out.append(dots(seed("pip.freck"), (-70, -90, 70, -60), 12, 1.6))
    return "".join(out)


def pip_body():
    """Short, round, cobalt habit with rope belt. Origin = neck point."""
    out = []
    B = [(-60, 0), (-130, 50), (-170, 200), (-170, 330), (170, 330), (170, 200), (130, 50), (60, 0)]
    out.append(shape(B, P_["cobalt"], seed("pip.body"), 4.2, jit=1.4,
                     shade=[(P_["cobalt_d"], [(30, -20), (220, -20), (220, 360), (90, 360)])]))
    out.append(fine([(-60, 120), (-80, 320)], 2.4, seed("pip.fold")))
    out.append(fine([(50, 140), (70, 320)], 2.4, seed("pip.fold2")))
    out.append(shape([(-168, 200), (168, 196), (168, 216), (-168, 222)], P_["cream_d"], seed("pip.belt"), 3))
    out.append(ink([(40, 214), (50, 280), (44, 320)], 4, seed("pip.cord")))
    out.append(shape([(-100, -4), (0, 30), (100, -4), (80, 40), (0, 60), (-80, 40)], P_["cobalt_d"], seed("pip.hood"), 3.6))
    for sx in (-1, 1):
        out.append(shape([(sx * 30, 330), (sx * 110, 330), (sx * 116, 352), (sx * 24, 354)], INK, seed(f"pfoot{sx}"), 2))
    return "".join(out)


def lantern(rng, x, y, s=1.0, lit=True):
    """Iron hex lantern: ring handle, peaked cap, glowing glass panes, base. (x, y) = centre of glass."""
    out = []
    glow = "#fff2c0"
    if lit:  # soft warm halo
        for r, op in ((95, .10), (70, .14), (48, .2)):
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * s:.1f}" fill="{P_["gold_l"]}" fill-opacity="{op}"/>')
    out.append(shape(ellipse_pts(x, y - 82 * s, 13 * s, 11 * s, 12), "none", rng, 3.2, jit=.3))  # ring
    cap = [(x - 30 * s, y - 40 * s), (x - 8 * s, y - 70 * s), (x + 8 * s, y - 70 * s), (x + 30 * s, y - 40 * s)]
    out.append(shape(cap, INK, rng, 3, sharp=True, light=[(P_["gold_d"], [(x - 30 * s, y - 40 * s), (x - 8 * s, y - 70 * s), (x - 2 * s, y - 40 * s)])]))
    glass = [(x - 24 * s, y - 40 * s), (x + 24 * s, y - 40 * s), (x + 20 * s, y + 34 * s), (x - 20 * s, y + 34 * s)]
    out.append(shape(glass, P_["gold_l"] if lit else P_["cream_d"], rng, 3.4, jit=.4, sharp=True,
                     inner=(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{11 * s:.1f}" ry="{20 * s:.1f}" fill="{glow}"/>'
                            + disc(x, y + 8 * s, 5 * s, P_["red"]) if lit else "")))
    for k in (-1, 1):  # iron frame bars
        out.append(ink([(x + k * 9 * s, y - 40 * s), (x + k * 8 * s, y + 34 * s)], 3, rng, smooth=False))
    base = [(x - 26 * s, y + 34 * s), (x + 26 * s, y + 34 * s), (x + 20 * s, y + 48 * s), (x - 20 * s, y + 48 * s)]
    out.append(shape(base, INK, rng, 2.6, sharp=True))
    out.append(sparkle(x - 6 * s, y - 16 * s, 16 * s))
    return "".join(out)


# ======================================================================= MOUSE
def mouse(name="m", pose=0, s=1.0, swim=False):
    """Small cobalt-dark mouse, salmon ears/tail. Origin = body centre. ~90 long at s=1.
    pose: 0..3 run-cycle frames."""
    rng = seed(f"mouse.{name}.{pose}")
    out = []
    k = s
    bob = [0, -4, 0, 3][pose % 4]
    # tail
    ph = pose * .9
    tail = [(-40 * k, 4 * k), (-62 * k, (-6 + 8 * math.sin(ph)) * k), (-86 * k, (4 + 10 * math.sin(ph + 1)) * k),
            (-104 * k, (-6 + 8 * math.sin(ph + 2)) * k)]
    out.append(ink(tail, 4.0 * k, rng, col=P_["skin_d"], taper=(.05, .9)))
    if not swim:
        for i, (lx, la) in enumerate(((-20, .6), (24, -.5))):
            sw = [.5, -.4, -.5, .4][(pose + i * 2) % 4]
            fx = lx * k + sw * 16 * k
            out.append(ink([(lx * k, 10 * k), (fx, 26 * k)], 4 * k, rng, col=P_["skin_d"], taper=(.05, .3)))
    body = [(-48 * k, 8 * k), (-46 * k, -18 * k + bob), (-22 * k, -34 * k + bob), (10 * k, -30 * k + bob),
            (32 * k, -20 * k + bob), (50 * k, -8 * k + bob * .5), (68 * k, 2 * k), (50 * k, 10 * k), (20 * k, 16 * k),
            (-20 * k, 20 * k)]
    out.append(shape(body, P_["cobalt_d"], rng, 3.4 * max(k, .6), jit=.6,
                     light=[(P_["cobalt"], [(-30 * k, -16 * k + bob), (10 * k, -26 * k + bob), (0, -12 * k + bob), (-26 * k, -4 * k)])]))
    out.append(dash_rows(rng, (-30 * k, -18 * k + bob, 30 * k, 8 * k), 3, 5, 6 * k, col=P_["cobalt_l"], op=.8))
    # ear
    out.append(shape(ellipse_pts(26 * k, -28 * k + bob, 11 * k, 14 * k, 10, rot=-.3), P_["skin"], rng, 3 * max(k, .6), jit=.4,
                     inner=disc(26 * k, -26 * k + bob, 5.5 * k, P_["skin_d"])))
    # eye + glint, nose, whiskers
    out.append(disc(44 * k, -8 * k + bob * .5, 4 * k, INK))
    out.append(disc(43 * k, -9.5 * k + bob * .5, 1.3 * k, "#fff6d8"))
    out.append(disc(68 * k, 2 * k, 4.5 * k, P_["skin"]))
    for a in (-.3, 0, .3):
        out.append(fine([(62 * k, 2 * k), (86 * k, (2 + a * 30) * k)], 1.4, rng))
    if swim:  # waterline cuts the body (clip), bright V-wake
        cid = f"mw{abs(hash((name, pose, round(k, 3)))) % 10**8}"
        out = [f'<clipPath id="{cid}"><rect x="{-200 * k:.1f}" y="{-200 * k:.1f}" width="{400 * k:.1f}" height="{206 * k:.1f}"/></clipPath>'
               f'<g clip-path="url(#{cid})">' + "".join(out) + "</g>"]
        out.append(ink([(-60 * k, 6 * k), (0, 2 * k), (72 * k, 6 * k)], 4 * k, rng, col=P_["cream"], taper=(.2, .2)))
        out.append(ink([(74 * k, 4 * k), (20 * k, 22 * k), (-60 * k, 34 * k), (-130 * k, 40 * k)], 4.4 * k, rng, col=P_["cream"]))
        out.append(ink([(74 * k, 6 * k), (20 * k, 4 * k), (-60 * k, 0), (-130 * k, -4 * k)], 3.4 * k, rng, col=P_["cream"], op=.8))
        out.append(ink([(-80 * k, 14 * k), (-150 * k, 16 * k)], 3 * k, rng, col=P_["cream"], op=.6, smooth=False))
    return "".join(out)
