"""One lattice carries the launch windows through 'ALL', the iris and 'day.'"""

from functools import lru_cache as cache
from math import cos, pi, sin

import cv2 as cv
import numpy as np
import skia as sk

from base import (
    ASSETS,
    TEXT,
    H,
    Plate,
    W,
    arrow,
    atlas,
    blur,
    clamp,
    finish,
    fit,
    font,
    grid,
    measure,
    mosaic,
    paper,
    pix,
    s,
    tracker,
    unit,
    zoom,
)
from interfaces import windows
from worlds import blend, sat, sm, warp


@cache(4)
def blockword(t, fs, weight, k, box_w, box_h):
    p = Plate(0)
    ft = font(fs, weight, k)
    b = sk.Rect()
    ft.measureText(t, bounds=b)
    u = measure(t, fs, weight, k=k)
    with p.scope(960, 534, box_w / u, box_h / b.height()):
        p.label(t, 0, -b.top() - b.height() / 2, fs, weight, k=k, baseline=True)
    return p.img


@cache(4)
def allmask():
    return blockword(TEXT["all"], 460, 574, "sans", 1797, 649)


def curved_letters(f, im):
    # Unfold a concave ribbon of tiles down through the optical axis.
    u = unit(f, 147, 156)
    cut = f - 147
    x, y = grid()
    curve = (1 - u) ** 0.69
    bent = x * (1 - 0.12 * y * curve) + (0.28 * np.sin(y * 2.7 + x * 3.1 + u * 5.2) - 0.08) * curve
    v = y + 0.92 * np.cos(x * 3 - u * 1.23) * curve - 0.68 * curve
    k = [2.92, 2.1, 1.63, 1.59, 1.48, 1.51, 1.45, 1.45, 1.4, 1.0][cut]
    px = W * 0.5 * (1 + (bent * 0.985 + curve * 0.06) / k)
    py = H * 0.5 * (1 + v / (k * 1.14) + 0.15)
    return warp(im, px, py, cv.BORDER_CONSTANT)


def allshot(f):
    m = allmask()
    if f < 156:
        if f in (147, 148, 149, 151):
            c = {147: 43, 148: 32, 149: 28, 151: 24}[f]
            small = fit(m[:, :, 0], W // c, H // c)
            # Point symbols become crosses, loops, strikes and squares.
            rng = np.random.default_rng(f + 100)
            k = (
                rng.choice([2, 3, 4, 8, 9], small.shape)
                if f >= 149
                else rng.choice([2, 3], small.shape)
            )
            mask = small > 100
            if f == 147:
                mask &= rng.random(small.shape) > 0.21
            tex = atlas(c, "tile")[k * mask].transpose(0, 2, 1, 3)
            tex = tex.reshape((H // c) * c, (W // c) * c)
            raw = cv.cvtColor(fit(tex), cv.COLOR_GRAY2RGB)
        else:
            c = 28
            raw = fit(cv.resize(m, (W // c, H // c), interpolation=cv.INTER_AREA), W, H)
            raw = cv.cvtColor(pix(sm(0.29, 0.75, raw[:, :, 0] / 255) * 255), cv.COLOR_GRAY2RGB)
            raw = cv.resize(
                cv.resize(raw, (W // c, H // c)), (W, H), interpolation=cv.INTER_NEAREST
            )
        im = curved_letters(f, raw)
        p = Plate(im)
        if f <= 154:
            arrow(p, (-45, 451), (993, 878), -0.65, 141, 0.87, 2.3)
            arrow(p, (75, 74), (1483, 889), 0.69, 145, 0.88, 2.2)
            with p.scope(195 + (f - 152) * 43, 500 + (f - 152) * 7, sx=1.6, ang=-25):
                tracker(
                    p,
                    -234,
                    -93,
                    420,
                    188,
                    f"x: {403 + 2 * f}  y: 529",
                    "86c6c1",
                    0.98,
                    "05f5cc",
                    fs=21,
                )
            for x, y in [(960, 538), (131, 253), (243, 670)]:
                p.disc(x, y, 5.4, "c82ab9")
        return finish(p.img, f, 0.047, 0.097, 1.0, 0.86)
    else:
        q = 0.998 - 0.017 * s(f, 156, 163)
        im = mosaic(zoom(m, q), 23, gamma=0.84)
        return finish(im, f, 0.056, 0.132, 1, 0.62)


@cache(1)
def eye_reflection():
    # An optical reflection of our own launch windows. Distort as a convex cornea.
    stack = windows(124, raw=True)
    x, y = grid()
    r = (x * 1.6) ** 2 + y * y
    a = 1 + r * 0.22
    im = warp(
        stack,
        (1 + x * a * 1.51 + 0.08) * W * 0.5,
        (1 + y * a * 1.53 + 0.071) * H * 0.5,
        cv.BORDER_CONSTANT,
    )
    return blur(im, 1.4), sat((0.75 - r) * 1.95)


# The public example has no unprocessed reference footage. By default this
# one shot reads the already composited frames in the included demo. Supply
# a still under --eye to project the user's pages onto a new shot instead.
EYE_PLATE = None


@cache(1)
def example_eye():
    film = ASSETS.parents[1] / "assets" / "build-me-a-world.mp4"
    source = cv.VideoCapture(str(film))
    try:
        if not source.isOpened():
            raise ValueError(f"Missing demo at {film}. Supply --eye for a custom plate.")
        source.set(cv.CAP_PROP_POS_FRAMES, 164)
        frames = []
        for n in range(23):
            ok, frame = source.read()
            if not ok:
                raise ValueError(f"Could not decode demo frame {164 + n}")
            frames.append(cv.cvtColor(frame, cv.COLOR_BGR2RGB))
        return frames
    finally:
        source.release()


def eye(f):
    t = f - 164
    if EYE_PLATE is None:
        return fit(example_eye()[t])
    refl, falloff = eye_reflection()
    a = EYE_PLATE
    if f >= 170:
        a = zoom(a, 1 + 0.07 * (1 - s(f, 172, 184)), tx=10 * s(f, 177, 185), ty=1)
    amount = 0.31 if f >= 174 else 0.105
    if f < 171:
        amount = 0.86 - 0.5 * (t / 7)
    if f <= 169 and f % 2:
        amount = 0.92
    comb = pix(blend(a, refl, amount * falloff))
    if f < 171:
        if f % 2 == 0:
            comb = pix(comb * (0.1 + 0.77 * falloff[:, :, None]))
        else:
            x, y = grid()
            ring = sm(0.51, 0.91, (x * 1.5) ** 2 + y * y)
            comb = pix(comb + ring[..., None] * np.float32([115, 96, 79]))
        im = mosaic(comb, 22, gamma=1.02)
    elif f in [171, 172, 174, 182, 184, 185, 186]:
        im = mosaic(comb, 21, gamma=1.46, gain=1.07)
        im = cv.addWeighted(im, 0.87, comb, 0.096, 0.0)
    else:
        im = cv.addWeighted(comb, 0.91, blur(comb, 17), 0.085, 0)
    if f < 185:
        phrase = TEXT["eye"]
        # The eye opens behind the arc already drawn on the launch montage.
        ct = round(np.interp(f, [164, 166, 171, 175, 177], [0, 2, 6, 9, len(phrase)]))
        size = 114
        w = measure(phrase, size, 586, -1)
        p = Plate(im)
        if ct:
            x0 = 960 - w / 2
            p.label(phrase[:ct], x0, 532, size, 586, 2, "l", -1, a=0.91, soft=21)
            p.label(phrase[:ct], x0, 532, size, 586, "f8f2f1", "l", -1)
            im = p.img
            if f in [166, 168, 169]:
                im = mosaic(im, c=17, gamma=0.97)
    return finish(im, f, 0.049, 0.18, 0.98, 0.67, 1 if f < 175 else 0)


@cache(2)
def matrixword():
    im = blockword(TEXT["day"], 475, 426, "mono", 1514, 638)
    node = cv.resize(im[:, :, 0], (63, 35), interpolation=cv.INTER_AREA)
    u, v = np.where(node > 93)
    return u, v, node[u, v]


def day(f):
    stage = f - 187
    n = 1 if f < 190 else 2 if f < 193 else 3 if f < 195 else 4
    invert = f in [196, 201]
    p = Plate(paper(True) if invert else 0)
    warpval = [1.0, 0.04, 0.5, 0.03, 0.87, 0.13, 0.48, 0.31, 0.05, 0, 0, 0.03, 0.015, 0.02, 0.02][
        stage
    ]
    fg = 17 if invert else 242
    if f in (187, 189, 193):
        p = Plate(cv.convertScaleAbs(eye(186), alpha=0.64))
    with p.scope(960, 540):
        coords = [
            (-647, -111),
            (-396, 151),
            (-216, 154),
            (-89, -64),
            (208, 190),
            (316, -112),
            (565, 131),
        ]
        for idx, (xp, yp) in enumerate(coords):
            if xp > (n - 2.0) * 350.0 - 50:
                continue
            u = xp + 13 * sin(idx + f * 0.42)
            v = yp + 14 * cos(idx - f * 0.36)
            if idx > 0:
                arrow(p, (u, v), (coords[idx - 1]), (-1) ** idx * 0.71, fg, 0.33, 1.34)
            if idx > 2:
                arrow(p, (u, v), coords[1], 1.12 * (-1) ** idx, fg, 0.29, 1.18)
            tracker(
                p,
                u - 76,
                v - 64,
                150,
                128,
                f"x: {int(u + 960)}  y: {int(v + 540)}",
                fg,
                0.52,
                None,
                True,
                21,
                1,
            )
            p.disc(u, v, 4, "40a87d")
        rows, cols, shade = matrixword()
        for row, column, st in zip(rows, cols, shade):
            if column > 5.8 + n * 12.75:
                continue
            x0 = (column - 31) * 30.5
            y0 = (row - 17) * 31
            x = x0 * (1.0 - 0.085 * (y0 / 339) ** 2) + warpval * (
                190 * sin(x0 / 636 * 0.93 + 1.12) - 126
            )
            y = y0 * (1.0 + warpval * 0.66 * cos(x0 / 300 + 1.3)) + warpval * (
                208 * sin(x0 * 0.003 - 1.11) + 93
            )
            if f == 187:
                x += 208
            size = 18.7 if f not in [188, 191, 194] else 11.8
            if f in [189, 191, 194]:
                size *= 0.72
            szx = size * (1 + 0.37 * warpval * sin(x0 * 0.002 + 1.5))
            sy = size * (1 + warpval * 0.77 * cos(x0 / 300 + 1.15))
            with p.scope(x, y, ang=-2.0 * x0 * y0 / 180000 + warpval * 17 * cos(x0 / 157.0)):
                p.rect(
                    -szx * 0.5,
                    -sy * 0.5,
                    szx,
                    sy,
                    fg,
                    1.25,
                    clamp(0.65 + st / 645) * (1.0 if f not in (189, 191, 194) else 0.58),
                    1.25 if f in (189, 191, 194) else 0,
                )
    im = p.img
    if invert:
        mask = (0.35 + 0.65 * np.cos(np.arange(H) * pi / 26.0) ** 4)[:, None, None]
        im = pix(mask * im + (1 - mask) * 243)
    return finish(im, f, 0.068, 0.11, 0.73, 0.60, 0, 7.92)
