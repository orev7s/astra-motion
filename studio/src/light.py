"""Gemini: one vertex catches the light, then crosses the horizon."""

from functools import lru_cache as cache
from math import cos, sin, tau

import cv2 as cv
import numpy as np

from base import (
    H,
    Plate,
    W,
    bloom,
    blur,
    finish,
    grid,
    mosaic,
    out,
    pix,
    s,
    skimage,
    unit,
)
from supernova import charge, launch
from worlds import dye, sat
from valley import paint as twilight
from alpine import ripples
from supernova import PATH
from scipy.interpolate import PchipInterpolator


@cache(2)
def gem_shape(colorful):
    p = Plate(None, 760, 760)
    p.icon("gemini-color" if colorful else "gemini", 380, 380, 744, None if colorful else 255)
    return skimage(p.px)


SHOOT = PchipInterpolator(
    [244, 246, 250, 253, 255, 257, 259, 260, 261.5, 263],
    [
        (973, 384, 215),
        (966, 331, 420),
        (960, 295, 486),
        (960, 293, 505),
        (956, 294, 502),
        (1131, 345, 369),
        (1404, 527, 234),
        (1400, 535, 202),
        (1321, 599, 180),
        (990, 760, 178),
    ],
)


def star_gem(f):
    v = unit(f, 244, 262)
    j = s(f, 256, 262)
    open_t = out(unit(f, 244, 257))
    theta = (1 - open_t) * 1.458 + unit(f, 255, 266) ** 2 * 0.38
    cx, cy, size = map(float, SHOOT(f))
    if f >= 259:
        cx, cy = PATH(f)
    half = size * 0.5
    rx = half * cos(theta)
    ry = half * (1 - 0.061 * sin(theta))
    persp = 0.27 * sin(theta)
    points = []
    for xx, yy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        z = 1 + xx * persp
        points.append((xx * rx / z, yy * ry / z))
    p = Plate(0)
    with p.scope(cx, cy, 1, ang=-9 + 9 * open_t - 22 * j):
        # The thin luminous edge is the visible side of the rotating mark.
        for n in range(6, -1, -1):
            with p.scope(-n * 4.82 * sin(theta), n * 1.52 * sin(theta)):
                p.quad(points, 760, 760)
                if n > 0:
                    p.blit(gem_shape(True), a=0.78)
                else:
                    p.blit(gem_shape(True))
                    p.blit(gem_shape(False), a=0.67 + 0.16 * (1 - v))
    m = p.img
    glowA = blur(m, 37)
    glowB = blur(m, 100)
    z = cv.addWeighted(m, 1.08, blur(m, 13), 0.71, 0)
    field = mosaic(z, c=16, kind="tile", gamma=0.93)
    crystallize = 0.63 * s(f, 253.0, 259.0)
    field = cv.addWeighted(field, 1.0 - 0.80 * crystallize, z, crystallize, 0)
    x, y = grid()
    X = (x * 0.5 + 0.5) * W - cx
    Y = (y * 0.5 + 0.5) * H - cy
    # Short-wavelength scatter around each edge, and a single anamorphic flare.
    light = np.exp(-np.abs(X) / 270 - np.abs(Y) / 6.7)
    field = field.astype("float32")
    intensity = sat(np.max(glowA, axis=-1).astype("float32") / 240)
    band1 = sat(np.cos(0.012 * X + 0.008 * Y - f * 0.21))
    field += dye(intensity * (1.0 - intensity) ** 2 * 3.25, "4b5fff")
    field += dye((0.39 + 0.72 * band1) * (np.max(glowB, axis=-1).astype("float32") / 280), "383296")
    field += dye(light * (0.42 + 0.44 * (1 - open_t)), "7f98ff")
    field += dye(np.exp(-np.sqrt((X / 515) ** 2 + (Y / 222) ** 2)), "11163d")
    rng = np.random.default_rng(16)
    dust = Plate(0)
    for i in range(333):
        t = rng.random()
        amt = (t - v * 0.31) % 1.0
        angle = rng.random() * tau
        x0 = cos(angle) * amt**1.25 * 586
        y0 = sin(angle) * amt**1.25 * 498
        alpha = 0.65 * (1.0 - amt) * rng.random()
        r = rng.uniform(1, 2.25)
        dust.disc(cx + x0, cy + y0, r, "adc4ff", alpha)
    im = pix(field + dust.img * 0.95)
    im = bloom(im, 14, 0.32, 84)

    if f > 250:
        im = cv.add(
            im, cv.warpAffine(charge(f), np.float32([[1, 0, cx - 1404], [0, 1, cy - 527]]), (W, H))
        )
    # The same plate is reflected through the moving water before the star
    # crosses its own reflection and hands over to the live comet.
    bg = twilight(f)
    h = 683
    v, u = np.mgrid[0 : H - h, 0:W].astype("f")
    a, b = ripples()
    wav = np.roll(a[: H - h], -f, axis=1) + 0.57 * np.roll(b[: H - h], f * 2, axis=1)
    reflect = cv.remap(im, u + 5 * wav, 673.0 - 1.48 * v + (4 + v * 0.061) * wav, cv.INTER_LINEAR)
    bg[h:] = cv.addWeighted(bg[h:], 1.0, reflect, 0.29, 0.0)
    im = cv.add(im, bg)
    if f >= 260:
        t = s(f, 259.6, 261.45)
        im = cv.addWeighted(im, 1.0 - t, launch(f), t, 0.0)
    from lettering import embedded

    im = embedded(im, f, (cx, cy, 1.0))
    if f == 262:
        im = cv.addWeighted(im, 0.70, mosaic(im, c=12, gamma=0.84), 0.41, 0)
    return finish(im, f, 0.043, 0.115, 0.70, 0.46, int(f >= 259))
