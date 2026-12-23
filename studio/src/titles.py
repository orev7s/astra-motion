from math import cos, sin

import cv2 as cv
import numpy as np
import skia as sk

from base import (
    TEXT,
    H,
    Plate,
    W,
    arrow,
    finish,
    font,
    fontsize,
    lens,
    measure,
    mix,
    mosaic,
    out,
    paper,
    pix,
    s,
    smooth,
    tracker,
    unit,
    zoom,
)


def calendar(f):
    # The first word is left-aligned while the year types on. A single column rolls.
    p = Plate(paper())
    phrase = TEXT["calendar"]
    fs = 294 * (0.958 + 0.061 * out(unit(f, 12, 26)))
    w = measure(phrase, fs, 501, tr=3)
    x = 960 - w / 2
    n = 0 if f < 13 else 1 if f < 15 else 2 if f < 18 else 4 if f < 19 else 5 if f < 20 else 6
    pre = phrase[:n]
    p.label(pre, x, 536, fs, 501, 2, "l", 3)
    if f >= 22:
        value = [4, 4.87, 5.48, 5.9, 6.32, 6.61][f - 22]
        x += measure(phrase[:-1], fs, 501, 3) + 7
        with p.scope():
            p.clip(x - 5, 86, 320, 906)
            for d in range(3, 9):
                dy = (d - value) * 351
                a = 1.0 - s(abs(dy), 76, 409)
                if a < 0.02:
                    continue
                p.label(str(d), x, 536 + dy, fs, 501, 2, "l", a=a)
    g = p.img
    if f >= 22:
        a = np.abs(np.arange(H) - 536)
        grad = 1.0 - smooth(np.minimum(1.0, np.maximum(0, (a - 215) / 202.0)))
        x0 = round(x - 4)
        g[:, x0:] = pix(
            g[:, x0:] * grad[:, None, None] + paper()[:, x0:] * (1.0 - grad[:, None, None])
        )
    if f >= 26:
        shift = (f - 26) * 6
        cv.line(
            g,
            (round(x) + 161, 656 - shift),
            (round(x) + 247, 652 - shift),
            (7, 7, 7),
            17,
            cv.LINE_AA,
        )
    g = lens(g, 0.016, 0.007, 0.004)
    return finish(g, f, 0.043, 0.012, 0.72, 0.44)


# The opening perspective is defined at native reference image scale.
QUADS = (
    np.array(
        [
            [[131, 201], [166, 210], [67, 340], [21, 318]],
            [[169, 244], [289, 267], [238, 396], [97, 353]],
            [[379, 232], [509, 238], [502, 432], [335, 417]],
            [[523, 238], [667, 234], [702, 425], [518, 435]],
            [[681, 234], [808, 222], [877, 386], [719, 419]],
            [[821, 220], [949, 199], [1064, 321], [895, 383]],
        ],
        np.float32,
    )
    * W
    / 1080
)
NUMS = [(383, 428), (471, 478), (737, 418), (935, 418), (1155, 419), (1356, 421)]
# Angular seven-segment fragments with separate motion trackers.
SEGS = {
    "I": ["f", "e"],
    "n": ["e", "g", "c"],
    "2": ["a", "b", "g", "e", "d"],
    "0": ["a", "b", "c", "d", "e", "f"],
    "7": ["a", "b", "c"],
}
BAR = {
    "a": (0.08, 0.02, 0.83, 0.174),
    "b": (0.78, 0.12, 0.19, 0.39),
    "c": (0.78, 0.53, 0.19, 0.455),
    "d": (0.08, 0.807, 0.83, 0.172),
    "e": (0.04, 0.5, 0.195, 0.4),
    "f": (0.04, 0.12, 0.195, 0.4),
    "g": (0.08, 0.417, 0.83, 0.172),
}


def tracking(f):
    p = Plate(0)
    t = f - 28
    segmented = f in (38, 39, 40, 42)
    corners = QUADS.copy()
    # Rock the virtual camera into registration, then hold during the glitch.
    for i, c in enumerate(corners):
        c[:, 0] += ((i - 2.7) * 1.5 + 3) * max(0, 7 - t) * 0.63
        c[:, 1] += (-0.5 + cos(i * 0.9) * 1.5) * max(0, 7 - t)
    k = 1 - out(unit(t, 0, 6))
    corners[5] += np.float32([[65, 183], [35, 123], [0, 62], [0, 76]]) * k
    chars = TEXT["tracking"].replace(" ", "")
    dots = []
    for i, (q, ch) in enumerate(zip(corners, chars)):
        dx = np.linalg.norm(q[1] - q[0])
        dy = np.linalg.norm(q[3] - q[0])
        ww = dx * 1.12
        hh = dy * 0.98
        dots.append(np.mean(q, axis=0))
        with p.scope():
            p.quad(q, ww, hh)
            u, v = NUMS[i]
            cap = f"x: {u + max(0, 6 - t)}  y: {v + max(0, 6 - t)}"
            p.label(cap, 1, -29, 26 if i != 0 else 24, 400, 202, "l", k="mono")
            if not segmented or i == 0:
                p.rect(0, 0, ww, hh, "a9233a", st=1.86)
                size = 300
                ft = font(size, 549, "sans", 29)
                r = sk.Rect()
                ft.measureText(ch, bounds=r)
                # The clipped first few frames of the final drum come from the bottom.
                with p.scope():
                    p.clip(0, 0, ww, hh)
                    offset = hh * [0.58, 0.33, 0.13, 0.04, 0][min(t, 4)] if i == 5 else 0
                    with p.scope(
                        ww * 0.052,
                        hh * 0.045 + offset,
                        ww * 0.892 / r.width(),
                        hh * 0.91 / r.height(),
                    ):
                        p.label(
                            ch, -r.left(), -r.top(), size, 549, 253, "l", opsz=29, baseline=True
                        )
            else:
                for j, part in enumerate(SEGS[ch]):
                    x, y, w, h = BAR[part]
                    if ch == "n" and part in ["e", "c"]:
                        y = 0.12
                        h = 0.85
                    if ch == "n" and part == "g":
                        y = 0.07
                        x = 0.41
                        w = 0.5
                    sx = x * ww + sin(i + 5 * j) * 7
                    sy = y * hh + cos(i + 7 * j) * 5
                    p.rect(sx - 5, sy - 5, w * ww + 10, h * hh + 10, "c53647", st=1.55)
                    if j % 2 == 0 and i > 1:
                        p.label(
                            f"x: {u + j * 23}  y: {v + 70 * j}",
                            sx,
                            sy - 18,
                            23,
                            400,
                            209,
                            "l",
                            k="mono",
                        )
                    p.rect(sx, sy, w * ww, h * hh, 253)
                    p.disc(sx + w * ww * 0.5, sy + h * hh * 0.5, 6.6, "13d529")
            if not segmented or i == 0:
                p.disc(ww * 0.5, hh * 0.5, 8.7, "02c524")
    for i in range(len(dots) - 1):
        arrow(
            p,
            dots[i],
            dots[i + 1],
            [0.55, 0.61, 0.49, 0.43, 0.48][i],
            230,
            0.65,
            1.52,
            along=0.54 - (min(t, 7) - 7) * 0.035,
        )
    arrow(p, dots[0], dots[-1], mix(1, -0.28, out(unit(t, 0, 7))), 220, 0.68, 1.46, True, 0.49)
    if segmented:
        arrow(p, dots[2], dots[-1], 1.22, 213, 0.62, 1.3, True)
        arrow(p, dots[3], dots[4], -0.72, 225, 0.7, 1.35)
        arrow(p, dots[4], (821, -54), -0.85, 224, 0.48, 1.31)
    return finish(p.img, f, 0.021, 0.029, 0.55, 0.53)


def text_claim(f):
    p = Plate(paper())
    t = TEXT["news"]
    w = 1835 - 202 * (1 - ((131 - min(131, f)) / 43) ** 1.17)
    fs = fontsize(t, w, 539, -0.007)
    count = int(np.interp(f, [87, 90, 93, 97, 100, 104], [0, 3, 7, 15, 21, len(t)]))
    p.label(t[:count], 960 - w / 2, 529, fs, 539, 10, "l", -fs * 0.007)
    im = p.img
    if f in (88, 89, 90, 92, 94, 95, 96, 97):
        im = mosaic(im, c=32, kind="tile", gamma=1.12, gain=1.035)
        if f == 89:
            im = zoom(im, 1.4)
    if f in [114, 116, 118, 119]:
        im = mosaic(im, c=18, gamma=1.2, gain=0.99)
    return im


def twist(f):
    p = Plate(0)
    line = TEXT["twist"]
    fs = 105 + s(f, 380, 407) * 5.5
    w = measure(line, fs, 555, -1.7)
    n = min(len(line), int(np.interp(f, [380, 382, 385, 388, 392], [1, 3, 7, 11, len(line)])))
    active = line[:n]
    x = 960 - w / 2
    p.label(active, x, 532, fs, 555, 249, "l", -1.7)
    if f not in (381,):
        start = active.rstrip().rfind(" ") + 1
        left = x + measure(active[:start], fs, 555, -1.7) - 10
        right = x + measure(active, fs, 555, -1.7) + 9
        tracker(
            p,
            left,
            478 - (fs - 105) * 0.56,
            right - left,
            106 + (fs - 105),
            f"x: {int(left)}  y: {int(478 - (fs - 105) * 0.56)}",
            "a52137",
            1,
            "1fca30",
            fs=21,
            st=1.8,
        )
    return finish(p.img, f, 0.023, 0.02, 0.52, 0.45)


def endcard(f):
    p = Plate(paper(True))
    t = unit(f, 408, 437)
    with p.scope(960, 533, 1 + t * 0.055):
        for i, k in enumerate(["openai", "gemini", "claude", "xai"]):
            p.icon(k, (i - 1.5) * 137, -81, 102, 19)
        p.label(TEXT["credit"], 0, 72, 93, 547, 16, "c", -1.8)
    return finish(p.img, f, 0.016, 0.008, 0.60, 0.37)
