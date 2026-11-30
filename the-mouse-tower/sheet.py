"""Design sheet: cast, expressions, sets, locked palette."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import *
from sets import SETS, W as SW, H as SH
from finish import finish, font
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
SWD, SHT = 2400, 4120


def hatto_full(expr="smug", lpose="open", rpose="fist", la=12, ra=-14):
    return (f'{hatto_body()}'
            f'<g transform="translate(-230,80) rotate({la})">{hatto_arm(-1, hand_pose=lpose)}</g>'
            f'<g transform="translate(230,80) rotate({ra})">{hatto_arm(1, hand_pose=rpose)}</g>'
            f'<g transform="translate(0,30)">{hatto_head(expr)}</g>')


def wendel_full(expr="fear"):
    return (wendel_body()
            + arm("wendel.armL", [(-96, 40), (-150, 160), (-190, 60)], [44, 34, 28], P_["cream"], P_["cream_d"], 0, "spread", 1.0, True, 1)
            + arm("wendel.armR", [(96, 40), (150, 170), (110, 250)], [44, 34, 28], P_["cream"], P_["cream_d"], 0, "open", 1.0, False, -1)
            + f'<g transform="translate(0,10)">{wendel_head(expr)}</g>')


def pip_full(expr="neutral"):
    return (pip_body()
            + arm("pip.armL", [(-120, 60), (-170, 160), (-150, 220)], [60, 52, 44], P_["cobalt"], P_["cobalt_d"], 0, "open", 1.0, True, 1)
            + lantern(seed("lant"), 190, 270, 1.1)
            + arm("pip.armR", [(120, 60), (170, 140), (185, 185)], [60, 52, 44], P_["cobalt"], P_["cobalt_d"], 0, "grip", 1.0, False, -1)
            + f'<g transform="translate(0,10)">{pip_head(expr)}</g>')


def G(x, y, s, body):
    return f'<g transform="translate({x},{y}) scale({s})">{body}</g>'


def build():
    labels = []
    b = []
    # --- row 1: Hatto
    b.append(G(330, 820, .62, hatto_full("smug")))
    labels.append((90, 160, "BISHOP HATTO  - the huge one: mitre, jowls, gold tooth", 46))
    heads = HATTO_EXPR
    for i, e in enumerate(heads):
        cx = 820 + (i % 4) * 400
        cy = 700 + (i // 4) * 560
        b.append(G(cx, cy, .62, hatto_head(e)))
        labels.append((cx - 80, cy + 70, e, 34))
    # hands study
    b.append(hand(seed("study.l"), 2060, 1080, 2.2, 0, True, "open", ring=True))
    b.append(hand(seed("study.r"), 2240, 1100, 2.2, 0.3, False, "fist", flip=-1))
    labels.append((1990, 1230, "hands: lit / shade", 30))
    # --- row 2: Wendel, Pip, mice
    y2 = 1480
    labels.append((90, y2, "WENDEL  - the thin one: knit cap, long nose", 42))
    b.append(G(250, y2 + 560, .78, wendel_full("fear")))
    for i, e in enumerate(["neutral", "fear", "shock", "grief"]):
        cx = 560 + i * 230
        b.append(G(cx, y2 + 520, .55, wendel_head(e)))
        labels.append((cx - 50, y2 + 560, e, 30))
    labels.append((1500, y2, "BROTHER PIP  - the short one: tonsure, lantern", 42))
    b.append(G(1660, y2 + 520, .9, pip_full("neutral")))
    for i, e in enumerate(["blink", "shock"]):
        cx = 1980 + i * 250
        b.append(G(cx, y2 + 400, .8, pip_head(e)))
        labels.append((cx - 40, y2 + 440, e, 30))
    labels.append((1500, y2 + 900, "MICE  - run cycle x4, swim", 36))
    for i in range(4):
        b.append(G(1560 + i * 190, y2 + 1010, 1.3, mouse("sheet", i)))
    b.append(G(1700, y2 + 1150, 1.3, mouse("sheetswim", 0, swim=True)))
    # --- row 3: sets
    y3 = 2760
    tw, th = 640, int(640 * SH / SW)
    names = [("barn", "the burning barn"), ("island", "the tower on the Rhine"), ("stair", "the tower stair")]
    return b, labels, y3, tw, th, names


def render():
    b, labels, y3, tw, th, names = build()
    svg = svg_doc("".join(b), SWD, SHT, bg=P_["cream"])
    im = rasterize(svg, SWD, SHT).convert("RGB")
    # set thumbnails (rendered at 2x then reduced)
    for i, (n, lab) in enumerate(names):
        L = SETS[n](0.0)
        s = svg_doc(L["sky"] + L["back"] + L["mid"] + L["fore"], tw * 2, th * 2, vb=f"0 0 {SW} {SH}")
        th_im = rasterize(s, tw * 2, th * 2).convert("RGB").resize((tw, th), Image.LANCZOS)
        im.paste(th_im, (120 + i * (tw + 100), y3 + 80))
        labels.append((120 + i * (tw + 100), y3 + 80 + th + 14, lab, 34))
    labels.append((90, y3 + 10, "SETS  - night: lit = salmon, shadow = cobalt, hard diagonal split", 42))
    im = finish(im, 0, 0)
    d = ImageDraw.Draw(im)
    d.text((90, 40), "THE MOUSE TOWER", font=font(84), fill=(23, 11, 8))
    for x, y, t, s in labels:
        d.text((x, y), t, font=font(s), fill=(77, 20, 10))
    # palette strip (locked) - drawn after finish so swatches are exact
    sw = [("cobalt", "blue"), ("skin", "skin"), ("skin_d", "skin shade"), ("skin_l", "skin light"), ("cream", "pale"),
          ("gold", "accent 1"), ("red", "accent 2"), ("lilac", "eye whites")]
    for i, (k, nm) in enumerate(sw):
        x = 1250 + i * 140
        d.rounded_rectangle((x, 40, x + 120, 120), 10, fill=P_[k], outline=(23, 11, 8), width=4)
        d.text((x, 126), nm, font=font(22), fill=(23, 11, 8))
        d.text((x, 150), P_[k], font=font(20), fill=(77, 20, 10))
    d.text((90, SHT - 70), "ink #170b08 . fine lines #4d140a . every line is a filled variable-width polygon", font=font(30), fill=(77, 20, 10))
    p = os.path.join(OUT, "design_sheet.jpg")
    im.save(p, quality=92)
    return p


if __name__ == "__main__":
    print(render())
