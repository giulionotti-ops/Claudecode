"""The Mouse Tower - 10 s test scene. Shots, camera, whips, captions, finish, encode."""
import sys, os, math, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
from cast import *
from sets import SETS, W, H
from finish import finish, caption

FPS, FW, FH = 30, 1080, 1920
OUT = os.path.join(HERE, "out")
TOTAL = 315

# ---------------------------------------------------------------- captions (1.1 s = 33 f each)
CHUNKS = ["The mice", "climb the stairs.", "Bishop Hatto", "burned the hungry", "and laughed:",
          "“Hear them squeak.”", "He fled", "to his island.", "Mice can swim."]
CAP = [(i * 33, CHUNKS[i]) for i in range(9)]

# ---------------------------------------------------------------- shot table
# whip: transition INTO this shot ("zoom" / "blur" / None). y = caption height per shot.
SHOTS = [
    dict(id=1, set="stair", f0=0, f1=66, whip=None, cap_y=.74),
    dict(id=2, set="barn", f0=66, f1=132, whip="zoom", cap_y=.80),
    dict(id=3, set="barn", f0=132, f1=198, whip="blur", cap_y=.86),
    dict(id=4, set="island", f0=198, f1=264, whip="blur", cap_y=.74),
    dict(id=5, set="island", f0=264, f1=290, whip="zoom", cap_y=.70),
    dict(id=6, set="stair", f0=290, f1=TOTAL, whip="zoom", cap_y=.84),
]
WH = 3  # whip half-length (frames each side) -> 6-frame whips


def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def spring(dt, amp=1.0, k=9.0, w=17.0):
    """Overshoot after a snap: 0 at rest, decays."""
    if dt < 0:
        return 0.0
    return amp * math.exp(-k * dt) * math.cos(w * dt)


def sched(table, f):
    """table: [(frame, value)] -> (value, frames since it started)."""
    cur, st = table[0][1], table[0][0]
    for fr, v in table:
        if f >= fr:
            cur, st = v, fr
    return cur, (f - st) / FPS


def hand_t(t, f):  # handheld drift
    return 6 * math.sin(t * 1.3 + 0.7) + 3 * math.sin(t * 3.1), 5 * math.sin(t * 1.1) + 3 * math.cos(t * 2.7)


# ---------------------------------------------------------------- characters
def hatto_rig(expr, dt, t, la=12, ra=-14, lpose="open", rpose="fist", shake=0.0):
    pop = spring(dt, .07)
    tilt = spring(dt, 4.0, w=13)
    bob = math.sin(t * 2.2) * 4 + shake * math.sin(t * 60) * 6
    head = (f'<g transform="translate({shake * math.sin(t * 47) * 5:.1f},{30 + bob:.1f}) rotate({tilt:.2f}) '
            f'scale({1 + pop:.3f})">{hatto_head(expr)}</g>')
    return (f'<g transform="translate(0,{bob * .4:.1f})">{hatto_body()}'
            f'<g transform="translate(-230,80) rotate({la:.1f})">{hatto_arm(-1, hand_pose=lpose)}</g>'
            f'<g transform="translate(230,80) rotate({ra:.1f})">{hatto_arm(1, hand_pose=rpose)}</g></g>' + head)


def wendel_rig(expr, dt, t):
    pop = spring(dt, .08)
    trem = math.sin(t * 40) * 2.5
    up = expr in ("fear", "shock")
    if up:  # hands up to the face
        aL = arm("wendel.armL", [(-96, 40), (-170, -10), (-120, -110)], [44, 34, 28], P_["cream"], P_["cream_d"], 0, "spread", 1.0, True, 1)
        aR = arm("wendel.armR", [(96, 40), (170, -10), (120, -110)], [44, 34, 28], P_["cream"], P_["cream_d"], 0, "spread", 1.0, False, -1)
    else:
        aL = arm("wendel.armL2", [(-96, 40), (-130, 200), (-60, 300)], [44, 34, 28], P_["cream"], P_["cream_d"], 0, "grip", 1.0, True, 1)
        aR = arm("wendel.armR2", [(96, 40), (130, 200), (60, 300)], [44, 34, 28], P_["cream"], P_["cream_d"], 0, "grip", 1.0, False, -1)
    head = f'<g transform="translate({trem:.1f},10) scale({1 + pop:.3f})">{wendel_head(expr)}</g>'
    return wendel_body() + (head + aL + aR if up else aL + aR + head)


def pip_rig(expr, dt, t):
    pop = spring(dt, .08)
    sw = math.sin(t * 3) * 6
    return (pip_body()
            + arm("pip.armL", [(-120, 60), (-170, 160), (-150, 220)], [60, 52, 44], P_["cobalt"], P_["cobalt_d"], 0, "open", 1.0, True, 1)
            + f'<g transform="rotate({sw:.1f},185,120)">{lantern(seed("lant"), 190, 230, 1.1)}</g>'
            + arm("pip.armR", [(120, 60), (170, 100), (190, 130)], [60, 52, 44], P_["cobalt"], P_["cobalt_d"], 0, "grip", 1.0, False, -1)
            + f'<g transform="translate(0,10) scale({1 + pop:.3f})">{pip_head(expr)}</g>')


def boat(t, name="boat"):
    """Rowing boat with a tiny Hatto (seen small, wide shot)."""
    rr = seed(name)
    row = math.sin(t * 7)
    hull = [(-150, 0), (150, 0), (120, 50), (-120, 50)]
    out = [hatto_rig_small(t)]
    out.append(shape(hull, P_["gold_d"], rr, 4, jit=.6, sharp=True,
                     shade=[(P_["red_d"], [(20, -20), (200, -20), (200, 80), (-10, 80)])],
                     inner=grain(rr, (-150, 0, 150, 50), 30, 20, 2)))
    for sx in (-1, 1):
        a = row * .5
        out.append(ink([(sx * 40, -20), (sx * (120 + 30 * math.cos(a)), 50 + 30 * math.sin(a))], 5, seed(f"oar{sx}"), smooth=False))
    out.append(ink([(-190, 40), (-100, 56), (100, 56), (190, 40)], 4, rr, col=P_["cream"]))  # bow wave
    return "".join(out)


def hatto_rig_small(t):
    return f'<g transform="translate(0,-170) scale(.26)">{hatto_rig("fear", 9, t, la=-30, ra=30, lpose="grip", rpose="grip")}</g>'


def window_hands(t):
    out = []
    for k, wx in enumerate((400, 1080)):
        for j in range(2):
            a = math.sin(t * 6 + k * 2 + j * 1.7) * .35
            out.append(hand(seed(f"bwh{k}{j}"), wx - 30 + j * 60, 1215 - 10 * math.sin(t * 5 + j), .9,
                            ang=a + (j - .5) * .5, lit=(k == 0), pose="spread"))
    return "".join(out)


def stair_mice(t, f, n=12, s=1.0, lo=0, hi=13.5, speed=2.2):
    out = []
    for i in range(n):
        rr = seed(f"sm{i}")
        off = rr.uniform(0, hi - lo)
        u = lo + (off + t * speed * rr.uniform(.85, 1.15)) % (hi - lo)
        k = int(u)
        fr = u - k
        h = ease(min(fr * 1.5, 1))
        x = -80 + (k + h + 1) * 115 + 55 + rr.uniform(-12, 12)
        y = 2300 - (k + h + 1) * 105 - 26 - math.sin(min(fr * 1.5, 1) * math.pi) * 45
        out.append(f'<g transform="translate({x:.1f},{y:.1f})">{mouse(f"s{i % 4}", (f // 3 + i) % 4, s)}</g>')
    return "".join(out)


def swim_mice(t, f, n=9):
    out = []
    for i in range(n):
        rr = seed(f"wm{i}")
        x = rr.uniform(150, 1050) + (t - 8.8) * 170
        y = rr.uniform(1750, 2350) + math.sin(t * 3 + i) * 6
        s = .9 + (y - 1750) / 600 * 1.0
        out.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate(-8)">{mouse(f"w{i % 3}", (f // 4 + i) % 4, s, swim=True)}</g>')
    return "".join(out)


# ---------------------------------------------------------------- per-shot staging: returns (actors_svg, cam(cx,cy,z))
def shot1(f, t, lt):
    u = ease(lt / 2.2)
    cam = (520 + 320 * u, 1880 - 400 * u, 1.4 + .15 * u)
    return stair_mice(t, f), cam


def shot2(f, t, lt):
    ex, dt = sched([(66, "neutral"), (79, "smug"), (94, "blink"), (98, "smug"), (114, "laugh"), (122, "smug")], f)
    ra = -14 + spring(dt, -10) + (-40 if f >= 114 else 0)
    act = window_hands(t) + f'<g transform="translate(560,1700) scale(.62)">{hatto_rig(ex, dt, t, ra=ra, rpose="point" if f >= 114 else "fist")}</g>'
    u = ease(lt / 2.2)
    return act, (600 + 30 * u, 1610 - 20 * u, 1.75 + .3 * u)


def shot3(f, t, lt):
    ex, dt = sched([(132, "laugh"), (143, "smug"), (150, "laugh"), (161, "smug"), (167, "laugh"), (180, "smug"), (186, "laugh")], f)
    we, wdt = sched([(132, "fear"), (156, "shock"), (176, "grief"), (190, "fear")], f)
    laugh = ex == "laugh"
    act = (window_hands(t)
           + f'<g transform="translate(1150,1870) scale(.55)">{wendel_rig(we, wdt, t)}</g>'
           + f'<g transform="translate(470,1730) scale(.66)">{hatto_rig(ex, dt, t, la=30 if laugh else 12, ra=-30 if laugh else -14, lpose="spread", rpose="open", shake=1 if laugh else 0)}</g>')
    u = ease(lt / 2.2)
    return act, (720 + 120 * u, 1720, 1.22 + .06 * u)


def shot4(f, t, lt):
    u = ease(lt / 2.2)
    pe, pdt = sched([(198, "neutral"), (228, "blink"), (232, "neutral"), (246, "shock")], f)
    bx = 260 + 300 * u
    by = 1930 - 200 * u
    act = (f'<g transform="translate(930,1415) scale(.28)">{pip_rig(pe, pdt, t)}</g>'
           + f'<g transform="translate({bx:.0f},{by:.0f}) scale(.9)">{boat(t)}</g>')
    return act, (760, 1560 - 120 * u, .86 + .12 * u)


def shot5(f, t, lt):
    u = ease(lt / .9)
    return swim_mice(t, f), (620 + 160 * u, 2030 - 40 * u, 1.55 + .1 * u)


def shot6(f, t, lt):
    ex, dt = sched([(290, "shock"), (300, "fear"), (310, "shock")], f)
    act = (f'<g transform="translate(1000,900) scale(.72)">{hatto_rig(ex, dt, t, la=40, ra=-40, lpose="spread", rpose="spread", shake=.6)}</g>'
           + stair_mice(t, f, n=6, s=1.1, lo=4.5, hi=7.5, speed=2.4))
    z = 1.65 + .25 * ease(lt / .5) + spring(lt - .1, .08)
    return act, (930, 1000 + 20 * ease(lt), z)


STAGE = {1: shot1, 2: shot2, 3: shot3, 4: shot4, 5: shot5, 6: shot6}
PARA = dict(sky=.35, back=.65, mid=1.0, act=1.0, fore=1.3)


def shot_of(f):
    for i, s in enumerate(SHOTS):
        if s["f0"] <= f < s["f1"]:
            return i, s
    return len(SHOTS) - 1, SHOTS[-1]


def clamp_cam(cx, cy, z):
    hw, hh = FW / 2 / z, FH / 2 / z
    return min(max(cx, hw), W - hw), min(max(cy, hh), H - hh)


def compose(f):
    """Returns raw RGB frame (before finish) and caption y."""
    i, s = shot_of(f)
    t = f / FPS
    lt = (f - s["f0"]) / FPS
    act, (cx, cy, z) = STAGE[s["id"]](f, t, lt)
    hx, hy = hand_t(t, f)
    cx, cy = cx + hx / z, cy + hy / z
    # whips: zoom punch / lateral smear, 3 frames each side of the cut
    whip, amt, side = None, 0.0, 0
    if i + 1 < len(SHOTS) and SHOTS[i + 1]["whip"] and f >= s["f1"] - WH:
        whip, amt, side = SHOTS[i + 1]["whip"], (f - (s["f1"] - WH) + 1) / (WH + 1), 1
    elif s["whip"] and f < s["f0"] + WH:
        whip, amt, side = s["whip"], 1 - (f - s["f0"] + 1) / (WH + 1), -1
    if whip == "zoom":
        z *= 1 + 1.1 * amt ** 1.5
    elif whip == "blur":
        cx += side * 520 * amt ** 1.5
    z = max(z, FW / W + .001)
    L = SETS[s["set"]](t)
    L["act"] = act
    body = []
    for name in ("sky", "back", "mid", "act", "fore"):
        p = PARA[name]
        lx = W / 2 + (cx - W / 2) * p
        ly = H / 2 + (cy - H / 2) * p
        lx, ly = clamp_cam(lx, ly, z)
        body.append(f'<g transform="translate({FW / 2},{FH / 2}) scale({z:.4f}) translate({-lx:.2f},{-ly:.2f})">{L[name]}</g>')
    im = rasterize(svg_doc("".join(body), FW, FH, bg=P_["cobalt_d"]), FW, FH).convert("RGB")
    if whip and amt > 0:
        im = whip_blur(im, whip, amt)
    return im, s["cap_y"]


def whip_blur(im, kind, amt):
    a = np.asarray(im, np.float32)
    n = 7
    acc = np.zeros_like(a)
    if kind == "blur":
        L = int(260 * amt)
        for k in range(n):
            acc += np.roll(a, int(-L / 2 + L * k / (n - 1)), axis=1)
    else:
        for k in range(n):
            sc = 1 + .22 * amt * k / (n - 1)
            w2, h2 = int(FW * sc), int(FH * sc)
            big = im.resize((w2, h2), Image.BILINEAR)
            x0, y0 = (w2 - FW) // 2, (h2 - FH) // 2
            acc += np.asarray(big.crop((x0, y0, x0 + FW, y0 + FH)), np.float32)
    return Image.fromarray(np.clip(acc / n, 0, 255).astype(np.uint8))


def cap_at(f):
    txt, st = None, 0
    for fr, c in CAP:
        if f >= fr:
            txt, st = c, fr
    return txt, (f - st)


def frame(f):
    im, cy = compose(f)
    im = finish(im, f / FPS, f)
    txt, age = cap_at(f)
    if txt:
        im = caption(im, txt, .5 if age < 3 else 1.0, y_frac=cy, size=100)
    return im


def render_frame_to(args):
    f, d = args
    p = os.path.join(d, f"{f:04d}.png")
    if not os.path.exists(p):
        frame(f).save(p, compress_level=1)
    return p


def contact():
    """One finished still per shot."""
    picks = [40, 104, 170, 232, 280, 306]
    ims = [frame(f).resize((360, 640), Image.LANCZOS) for f in picks]
    sheet = Image.new("RGB", (360 * 3 + 40, 640 * 2 + 30), (23, 11, 8))
    for k, im in enumerate(ims):
        sheet.paste(im, (10 + (k % 3) * 370, 10 + (k // 3) * 650))
    p = os.path.join(OUT, "contact_sheet.jpg")
    sheet.save(p, quality=92)
    return p


def render_all(procs=6):
    from multiprocessing import Pool
    d = os.path.join(OUT, "frames")
    os.makedirs(d, exist_ok=True)
    with Pool(procs) as pool:
        for k, _ in enumerate(pool.imap_unordered(render_frame_to, [(f, d) for f in range(TOTAL)])):
            if k % 30 == 0:
                print("frames", k, flush=True)
    # one mp4 per shot (whips live inside the shot frames), then concat
    parts = []
    for s in SHOTS:
        p = os.path.join(OUT, f"shot{s['id']}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", str(s["f0"]),
                        "-i", os.path.join(d, "%04d.png"), "-frames:v", str(s["f1"] - s["f0"]),
                        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS), p], check=True)
        parts.append(p)
    lst = os.path.join(OUT, "concat.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    v = os.path.join(OUT, "mouse_tower_silent.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", v], check=True)
    return v


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "contact"
    if cmd == "contact":
        print(contact())
    elif cmd == "frame":
        f = int(sys.argv[2]); p = f"/tmp/f{f}.png"; frame(f).save(p); print(p)
    else:
        print(render_all())
