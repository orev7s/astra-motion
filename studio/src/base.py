"""Frame-independent 2D compositor. Coordinates and all lens calculations are in HD pixels."""

import json
import math
import re
from contextlib import contextmanager
from functools import lru_cache as cache
from math import pi
from pathlib import Path

import cairosvg
import cv2 as cv
import numpy as np
import skia as sk
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
WORK = ROOT / "work"
BOARD = json.loads((ROOT / "ledger.json").read_text())
W, H = BOARD["size"]
FPS = BOARD["fps"]
CUT = {r["id"]: r["frame"] for r in BOARD["seams"]}
TEXT = {r["id"]: r.get("copy", "") for r in BOARD["seams"]}
cv.setNumThreads(1)


def clamp(t, a=0, b=1):
    return min(b, max(a, t))


def unit(t, a, b):
    return clamp((t - a) / (b - a))


def smooth(t):
    return t * t * (3 - 2 * t)


def s(t, a, b):
    return smooth(unit(t, a, b))


def out(t):
    return 1 - (1 - t) ** 3


def mix(a, b, t):
    return a + (b - a) * t


def pix(a):
    return np.clip(a, 0, 255).astype("uint8")


def imwrite(name, img, quality=97):
    Path(name).parent.mkdir(exist_ok=True, parents=True)
    return cv.imwrite(
        str(name),
        cv.cvtColor(img, cv.COLOR_RGB2BGR),
        [cv.IMWRITE_JPEG_QUALITY, quality] if str(name).endswith("jpg") else [],
    )


def loadpic(name):
    return cv.cvtColor(cv.imread(str(name)), cv.COLOR_BGR2RGB)


def fit(im, w=W, h=H):
    return cv.resize(
        im, (int(w), int(h)), interpolation=cv.INTER_AREA if w < im.shape[1] else cv.INTER_CUBIC
    )


def blur(im, r):
    if r < 0.05:
        return im
    if r < 4:
        return cv.GaussianBlur(im, (0, 0), r)
    k = max(2, int(r / 2.5))
    h, w = im.shape[:2]
    return cv.resize(
        cv.GaussianBlur(
            cv.resize(im, (max(1, w // k), max(1, h // k)), interpolation=cv.INTER_AREA),
            (0, 0),
            r / k,
        ),
        (w, h),
        interpolation=cv.INTER_LINEAR,
    )


def bloom(img, r, a, t=70):
    src = cv.subtract(img, (t, t, t, 0)) if t else img
    return cv.addWeighted(img, 1.0, blur(src, r), a, 0)


def zoom(img, k=1, tx=0, ty=0, cx=None, cy=None, alpha=0):
    h, w = img.shape[:2]
    M = cv.getRotationMatrix2D(
        (cx if cx is not None else w / 2, cy if cy is not None else h / 2), alpha, k
    )
    M[:, 2] += [tx, ty]
    return cv.warpAffine(img, M, (w, h), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REFLECT_101)


@cache(64)
def rgb(code):
    if isinstance(code, str):
        code = code.lstrip("#")
        if len(code) == 3:
            code = "".join(c * 2 for c in code)
        return tuple(bytes.fromhex(code))
    if type(code) == int:
        return code, code, code
    return tuple(code)


def color(co=255, alpha=1.0):
    return sk.Color(*[int(clamp(x, 0, 255)) for x in rgb(co)[:3]], int(clamp(alpha) * 255 + 0.5))


def paint(co=255, alpha=1.0, stroke=0, effect=None, soft=0):
    p = sk.Paint(AntiAlias=True, Color=color(co, alpha))
    if stroke:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    if effect is not None:
        p.setPathEffect(effect)
    if soft > 0:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.BlurStyle.kNormal_BlurStyle, soft))
    return p


@cache(12)
def dash(length=8, off=7):
    return sk.DashPathEffect.Make([length, off], 0.0)


ftpath = {
    "sans": "InterVariable.ttf",
    "mono": "LiberationMono-Regular.ttf",
    "serif": "LiberationSerif-Regular.ttf",
    "italic": "LiberationSerif-Italic.ttf",
}


@cache(8)
def fonts(k):
    path = ASSETS / "fonts" / ftpath[k]
    return sk.Typeface.MakeFromFile(str(path)), hb.Face(path.read_bytes())


@cache(60)
def face(k, weight, opsz):
    skf, hbf = fonts(k)
    h = hb.Font(hbf)
    if k == "sans":
        v = sk.FontArguments.VariationPosition
        coords = v.Coordinates([v.Coordinate(0x77676874, weight), v.Coordinate(0x6F70737A, opsz)])
        skf = skf.makeClone(sk.FontArguments().setVariationDesignPosition(v(coords)))
        h.set_variations({"opsz": opsz, "wght": weight})
    return skf, h


@cache(1024)
def font(fs, wt=500, k="sans", opsz=24):
    f = sk.Font(face(k, wt, opsz)[0], fs)
    f.setSubpixel(True)
    f.setLinearMetrics(True)
    f.setHinting(sk.FontHinting.kNone)
    f.setBaselineSnap(False)
    return f


@cache(2048)
def layout(t, fs, wt=500, tr=0, k="sans", opsz=24):
    if not t:
        return 0.0, []
    f = face(k, wt, opsz)[1]
    buf = hb.Buffer()
    buf.add_str(t)
    buf.guess_segment_properties()
    hb.shape(f, buf, {"liga": False, "calt": False, "kern": True})
    z = fs / f.face.upem
    x = 0.0
    pos = []
    for g in buf.glyph_positions:
        pos.append(x + g.x_offset * z)
        x += g.x_advance * z + tr
    return x - tr if pos else 0, pos


def measure(t, fs, wt=500, tr=0, k="sans", opsz=24):
    return layout(t, fs, wt, tr, k, opsz)[0]


def fontsize(t, w, wt=500, tracking=0, k="sans", opsz=24):
    return 100 * w / measure(t, 100, wt, 100 * tracking, k, opsz)


def skimage(src):
    if isinstance(src, sk.Image):
        return src
    if src.shape[2] == 3:
        src = cv.cvtColor(src, cv.COLOR_RGB2RGBA)
    return sk.Image.fromarray(np.ascontiguousarray(src), colorType=sk.kRGBA_8888_ColorType)


@cache(64)
def mark(name, co=None, size=850):
    svg = (ASSETS / "marks" / f"{name}.svg").read_text()
    if co is not None:
        svg = svg.replace("currentColor", "#%02x%02x%02x" % rgb(co))
    w, h = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    data = cairosvg.svg2png(
        bytestring=svg.encode(), output_width=size, output_height=round(size * h / w)
    )
    a = cv.imdecode(np.frombuffer(data, "uint8"), cv.IMREAD_UNCHANGED)
    return skimage(cv.cvtColor(a, cv.COLOR_BGRA2RGBA))


class Plate:
    def __init__(self, bg=0, w=W, h=H):
        if isinstance(bg, np.ndarray):
            self.px = cv.cvtColor(bg, cv.COLOR_RGB2RGBA) if bg.shape[-1] == 3 else bg.copy()
            h, w = self.px.shape[:2]
        else:
            self.px = np.empty((h, w, 4), "uint8")
        self.canvas = c = sk.Canvas(self.px, colorType=sk.kRGBA_8888_ColorType)
        self.w = w
        self.h = h
        if not isinstance(bg, np.ndarray):
            c.clear(color(bg) if bg is not None else 0)

    @property
    def img(self):
        return cv.cvtColor(self.px, cv.COLOR_RGBA2RGB)

    @property
    def mask(self):
        return self.px[:, :, 3].copy()

    @contextmanager
    def scope(self, x=0, y=0, sx=1, sy=None, ang=0):
        c = self.canvas
        c.save()
        if x or y:
            c.translate(x, y)
        if ang:
            c.rotate(ang)
        if sx != 1 or sy != None:
            c.scale(sx, sx if sy == None else sy)
        try:
            yield c
        finally:
            c.restore()

    def clip(self, x, y, w, h, r=0):
        rect = sk.Rect.MakeXYWH(x, y, w, h)
        if r:
            self.canvas.clipRRect(sk.RRect.MakeRectXY(rect, r, r), doAntiAlias=True)
        else:
            self.canvas.clipRect(rect)

    def rect(self, x, y, w, h, co=255, r=0, a=1, st=0, soft=0):
        p = paint(co, a, st, soft=soft)
        b = sk.Rect.MakeXYWH(x, y, w, h)
        if r:
            self.canvas.drawRoundRect(b, r, r, p)
        else:
            self.canvas.drawRect(b, p)

    def disc(self, x, y, r, co=255, a=1, st=0, soft=0):
        self.canvas.drawCircle(x, y, r, paint(co, a, st, soft=soft))

    def path(self, pts, co=255, st=1.5, a=1, close=False, pattern=None, soft=0):
        path = sk.Path()
        path.moveTo(*pts[0])
        for pt in pts[1:]:
            if len(pt) == 6:
                path.cubicTo(*pt)
            elif len(pt) == 4:
                path.quadTo(*pt)
            else:
                path.lineTo(*pt)
        if close:
            path.close()
        self.canvas.drawPath(path, paint(co, a, st, pattern, soft))

    def line(self, x, y, x2, y2, co=255, st=1.5, a=1, dashed=None):
        self.canvas.drawLine(x, y, x2, y2, paint(co, a, st, dashed))

    def gradient(self, x, y, w, h, cols, p0=None, p1=None, r=0, st=0, a=1):
        p = paint(255, a, st)
        p.setShader(
            sk.GradientShader.MakeLinear([p0 or (x, y), p1 or (x, y + h)], [color(q) for q in cols])
        )
        self.canvas.drawRoundRect(sk.Rect.MakeXYWH(x, y, w, h), r, r, p)

    def blit(self, img, x=0, y=0, w=None, h=None, a=1):
        sim = skimage(img)
        w = w or sim.width()
        h = h or w * sim.height() / sim.width()
        self.canvas.drawImageRect(
            sim,
            sk.Rect.MakeXYWH(x, y, w, h),
            sk.SamplingOptions(sk.FilterMode.kLinear),
            paint(255, a),
        )

    def icon(self, name, x, y, w, co=None, a=1):
        im = mark(name, co)
        self.blit(im, x - w / 2, y - w * im.height() / im.width() / 2, w, a=a)

    def label(
        self,
        t,
        x,
        y,
        fs,
        wt=500,
        co=255,
        align="c",
        tr=0,
        k="sans",
        a=1,
        opsz=24,
        baseline=False,
        st=0,
        soft=0,
    ):
        if not t:
            return 0
        w, pos = layout(t, fs, wt, tr, k, opsz)
        xx = x - {"c": 0.5, "l": 0, "r": 1}[align] * w
        ft = font(fs, wt, k, opsz)
        y = y if baseline else y + fs * (0.35 if k == "sans" else 0.3)
        text = sk.TextBlob.MakeFromPosTextH(t, pos, 0, ft)
        if text:
            self.canvas.drawTextBlob(text, xx, y, paint(co, a, st, soft=soft))
        return w

    def fitlabel(self, t, x, y, w, wt=500, co=255, tracking=0, k="sans", **kwargs):
        fs = fontsize(t, w, wt, tracking, k, kwargs.get("opsz", 24))
        return self.label(t, x, y, fs, wt, co, tr=fs * tracking, k=k, **kwargs)

    def quad(self, points, w, h):
        M = cv.getPerspectiveTransform(
            np.float32([(0, 0), (w, 0), (w, h), (0, h)]), np.float32(points)
        )
        self.canvas.concat(sk.Matrix(M.astype("float32")))


@cache(8)
def paper(light=False):
    yy, xx = np.mgrid[-1 : 1 : complex(H), -1 : 1 : complex(W)].astype("float32")
    y0 = np.maximum(0, (yy - 0.11) / 0.89)
    d = xx * xx + yy * yy
    base = (
        (255 if light else 237)
        - y0 * (50 if light else 46)
        - np.maximum(0, d - 0.58) ** 2 * (5 if light else 13)
    )
    # Cyan-black dot-screen on the sides of the end plate.
    if light:
        m = xx * 0.77 + yy * 0.31
        shade = (
            np.exp(-(((abs(m) - 0.79) * 4.7) ** 2)) * 0.74
            + np.exp(-(((abs(m) - 0.62) * 13) ** 2)) * 0.45
        )
        base -= shade * (7 + 5 * np.sin(xx * 870 + yy * 425) * np.cos(yy * 430 - xx * 794))
    return cv.cvtColor(pix(base), cv.COLOR_GRAY2RGB)


@cache(3)
def grid(w=W, h=H):
    return np.meshgrid(
        np.linspace(-1, 1, w, dtype=np.float32), np.linspace(-1, 1, h, dtype=np.float32)
    )


@cache(12)
def optics(a=0.08, b=0.02, curve=0):
    x, y = grid()
    r = x * x + 0.325 * y * y
    xx = x * (1 + a * r) / (1 + b) + curve * x * y
    yy = y * (1 + a * r) / (1 + b) + curve * 0.46 * x * x
    return cv.convertMaps((xx + 1) * ((W - 1) / 2), (yy + 1) * ((H - 1) / 2), cv.CV_16SC2)


def lens(img, a=0.08, b=0.02, curve=0, reflect=True):
    return cv.remap(
        img,
        *optics(a, b, curve),
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_REFLECT_101 if reflect else cv.BORDER_CONSTANT,
    )


@cache(6)
def static_grain(i):
    return (np.random.default_rng(i + 773).standard_normal((H, W), dtype="float32") * 1.35).astype(
        "int16"
    )


@cache(3)
def scan(amount, corner, rate):
    x, y = grid()
    # Coarse and fine CRT lines, slightly bent by the lens.
    v = np.cos((y + 0.017 * y * x * x) * H * pi / rate)
    v += np.cos((y + 0.017 * y * x * x) * H * pi / (rate * 2.15)) * 0.18
    weights = (1 - amount * (1 + v) * 0.5) * (1 - corner * (0.62 * x * x + 0.38 * y * y) ** 1.5)
    return cv.cvtColor(weights.astype("float32"), cv.COLOR_GRAY2RGB)


def finish(img, f, amount=0.042, corner=0.085, grain=1.0, soft=0.45, fringe=0, rate=6.9):
    if soft > 0.22:
        img = blur(img, soft)
    if fringe:
        img[:, :, 0] = np.roll(img[:, :, 0], -fringe, axis=1)
        img[:, :, 2] = np.roll(img[:, :, 2], fringe, axis=1)
    img = cv.multiply(img, scan(amount, corner, rate), dtype=cv.CV_16S)
    if grain:
        n = static_grain(f % 5)
        if grain != 1:
            n = np.rint(n * grain).astype(np.int16)
        for k in range(3):
            img[:, :, k] += n
    return pix(img)


def arrow(p, p0, p1, bend=0.3, co=235, a=0.65, width=1.5, reverse=False, along=0.54):
    p0, p1 = np.array(p0), np.array(p1)
    d = p1 - p0
    perp = np.array([-d[1], d[0]])
    mid = (p1 + p0) * 0.5 + perp * bend
    p.path([tuple(p0), (*mid, *p1)], co, width, a, pattern=dash(12, 11))
    t = along
    at = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * mid + t * t * p1
    v = 2 * (1 - t) * (mid - p0) + 2 * t * (p1 - mid)
    v = v / max(1e-5, np.linalg.norm(v))
    if reverse:
        v = -v
    n = np.array([-v[1], v[0]])
    p.path([at - 15 * v - 11 * n, at, at - 15 * v + 11 * n], co, width * 1.4, a)


def tracker(
    p, x, y, w, h, caption="", co="ad233d", a=0.95, point="14cc37", corner=False, fs=23, st=1.6
):
    if corner:
        v = min(w * 0.24, 44)
        u = min(h * 0.3, 30)
        for i, j in [(0, 0), (0, 1), (1, 0), (1, 1)]:
            p.path(
                [
                    (x + i * w + v * (1 - i * 2), y + j * h),
                    (x + i * w, y + j * h),
                    (x + i * w, y + j * h + u * (1 - j * 2)),
                ],
                co,
                st,
                a,
            )
    else:
        p.rect(x, y, w, h, co, a=a, st=st)
    if caption:
        p.label(caption, x, y - fs * 0.86, fs, 400, 226, "l", k="mono", a=a)
    if point:
        p.disc(x + w, y + h, 4, point, a)


@cache(28)
def atlas(c, kind):
    # Each tile corresponds to the darkness at one point in a very low-res render.
    atlas = []
    for i in range(10):
        p = Plate(0, c * 4, c * 4)
        with p.scope(sx=c * 4 / 24):
            if kind == "dot":
                if i:
                    p.rect(12 - i * 1.08, 12 - i * 1.08, i * 2.16, i * 2.16, 255, 0.9)
            elif kind == "char":
                if i:
                    p.label(" .:irx#0WR"[i], 12, 12, 24, 500, 255, k="mono")
            elif i == 1:
                p.disc(12, 12, 1.8)
            elif i == 2:
                p.disc(12, 12, 8.5, 255, 1, 1.4)
            elif i == 3:
                p.path([(3, 3), (21, 21)], 255, 1.7)
                p.path([(3, 21), (21, 3)], 255, 1.7)
            elif i in [4, 5, 6]:
                p.rect(2, 2, 20, 20, 255, 1, 1, 1.5 if i == 4 else 2.4)
                p.line(2, 2, 22, 22, 255, 1.8 if i < 6 else 3.0)
                if i > 4:
                    p.line(2, 22, 22, 2, 255, 1.8 if i < 6 else 3.0)
            elif i >= 7:
                p.rect(1.2, 1.2, 21.6, 21.6, 255, 1)
                if i == 7:
                    p.line(2, 2, 22, 22, 0, 2.4)
                if i == 8:
                    p.line(2, 22, 22, 2, 0, 2.2)
                if i == 9:
                    p.disc(12, 12, 2.55, 0)
        atlas.append(fit(p.img[:, :, 0], c, c))
    return np.stack(atlas)


def mosaic(img, c=18, kind="tile", gamma=0.8, gain=1.0, mono=False):
    h, w = img.shape[:2]
    nx = math.ceil(w / c)
    ny = math.ceil(h / c)
    lo = cv.resize(img, (nx, ny), interpolation=cv.INTER_AREA).astype(np.float32)
    l = lo.max(2)
    if mono:
        lo = cv.cvtColor(l, cv.COLOR_GRAY2RGB)
    v = np.power(l / 255.0, gamma)
    idx = np.minimum(9, np.maximum(0, (v * 9.68).astype("int32")))
    tinted = np.minimum(255, lo * ((77 + v * 201) / (l + 3) * gain)[:, :, None])
    tex = atlas(c, kind)[idx].transpose(0, 2, 1, 3).reshape(ny * c, nx * c)
    lp = cv.resize(pix(tinted), (nx * c, ny * c), interpolation=cv.INTER_NEAREST)
    return cv.multiply(lp, cv.cvtColor(tex, cv.COLOR_GRAY2RGB), scale=1 / 255.0)[:h, :w].copy()
