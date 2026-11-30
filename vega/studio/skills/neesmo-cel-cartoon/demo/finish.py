"""Old-cartoon finish pass + captions."""
import numpy as np
from PIL import Image, ImageFilter, ImageFont, ImageDraw
from scipy.ndimage import gaussian_filter, shift as nd_shift
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_vig = {}
_mott = {}


def _vignette(h, w):
    if (h, w) not in _vig:
        y, x = np.mgrid[0:h, 0:w]
        r = np.sqrt(((x - w / 2) / (w * .62)) ** 2 + ((y - h / 2) / (h * .62)) ** 2)
        _vig[(h, w)] = (1 - .26 * np.clip(r - .45, 0, 1) ** 1.6).astype(np.float32)[..., None]
    return _vig[(h, w)]


def _mottle_field(h, w, k):
    key = (h, w, k)
    if key not in _mott:
        rng = np.random.default_rng(100 + k)
        n = rng.standard_normal((h // 24 + 2, w // 24 + 2)).astype(np.float32)
        n = gaussian_filter(n, 1.4)
        im = Image.fromarray(((n - n.min()) / (np.ptp(n) + 1e-6) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        _mott[key] = (np.asarray(im, np.float32) / 255 - .5)
    return _mott[key]


def finish(img, t=0.0, frame=0):
    """img: PIL RGB. Returns PIL RGB with the old-cartoon pass."""
    w, h = img.size
    # 1. soften ink ~1px, then unsharp r5 60% -> faint pale rim on strokes
    img = img.filter(ImageFilter.GaussianBlur(0.8)).filter(ImageFilter.UnsharpMask(radius=5, percent=60, threshold=0))
    a = np.asarray(img, np.float32) / 255
    # 2. slow slight mottling on fills (two fields cross-faded over time)
    k = int(t * .5)
    f = (t * .5) % 1
    m = _mottle_field(h, w, k) * (1 - f) + _mottle_field(h, w, k + 1) * f
    a = a * (1 + m[..., None] * .045)
    # 3. chroma blurred more than luma and shifted 2px off-register
    Y = .299 * a[..., 0] + .587 * a[..., 1] + .114 * a[..., 2]
    Cb = a[..., 2] - Y
    Cr = a[..., 0] - Y
    Cb = nd_shift(gaussian_filter(Cb, 1.6), (0, 2), order=1, mode="nearest")
    Cr = nd_shift(gaussian_filter(Cr, 1.6), (1, -2), order=1, mode="nearest")
    R = Y + Cr
    B = Y + Cb
    G = (Y - .299 * R - .114 * B) / .587
    a = np.stack([R, G, B], -1)
    # 4. gentle bloom
    br = np.clip(a - .62, 0, 1)
    br = np.stack([gaussian_filter(br[..., c], 9) for c in range(3)], -1)
    a = a + br * .55
    # 5. warm tone
    a = a * np.array([1.035, 1.0, .93], np.float32)
    # 6. blacks lifted to deep brown
    floor = np.array([38, 22, 16], np.float32) / 255
    a = floor + a * (1 - floor)
    # 7. vignette
    a = a * _vignette(h, w)
    # 8. fine grain in brightness only
    rng = np.random.default_rng(frame * 7919 + 13)
    g = rng.standard_normal((h, w)).astype(np.float32) * .018
    a = a + g[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


# ------------------------------------------------------------------ captions
_font = {}


def font(size):
    if size not in _font:
        f = ImageFont.truetype(os.path.join(HERE, "fonts", "Fredoka.ttf"), size)
        try:
            f.set_variation_by_name("Bold")
        except Exception:
            pass
        _font[size] = f
    return _font[size]


def caption(img, text, alpha=1.0, y_frac=.72, size=104):
    """Bold rounded yellow, dark outline, lower middle. alpha<1 = dim arrival."""
    w, h = img.size
    f = font(size)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bb = d.textbbox((0, 0), text, font=f, stroke_width=10)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (w - tw) / 2 - bb[0]
    y = h * y_frac - th / 2 - bb[1]
    # soft drop shadow
    d.text((x + 5, y + 8), text, font=f, fill=(23, 11, 8, int(150 * alpha)), stroke_width=10, stroke_fill=(23, 11, 8, int(150 * alpha)))
    col = (255, 226, 26) if alpha >= 1 else (int(255 * .55), int(226 * .55), int(26 * .55))
    d.text((x, y), text, font=f, fill=col + (255,), stroke_width=10, stroke_fill=(23, 11, 8, 255))
    out = img.convert("RGBA")
    out.alpha_composite(lay)
    return out.convert("RGB")
