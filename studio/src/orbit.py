"""Reusable verification badge and typeset mosaic masks."""

import math
from functools import lru_cache as cache
from math import cos, sin, tau

import cv2 as cv
import numpy as np

from base import (
    H,
    Plate,
    W,
    fit,
    pix,
)
from worlds import sat, sm


def check_mark(p, x, y, r=12, co="e3b341", fg=6):
    pts = [
        (
            x + cos(tau * i / 24) * r * (0.858 if i % 2 else 1),
            y + sin(tau * i / 24) * r * (0.858 if i % 2 else 1),
        )
        for i in range(24)
    ]
    p.path(pts, co, 0, 1, True)
    p.path(
        [(x - r * 0.44, y), (x - r * 0.12, y + r * 0.31), (x + r * 0.41, y - r * 0.27)],
        fg,
        r * 0.17,
    )


@cache(18)
def glyphbank(cw, ch, alphabet):
    # Rasterize once at double resolution for point-sampled, subpixel microtype.
    chars = []
    for t in alphabet:
        p = Plate(0, cw * 3, ch * 3)
        p.label(t, cw * 1.5, ch * 1.49, min(ch * 3.1, cw * 4.45), k="mono", co=254, st=0)
        img = fit(p.img[:, :, 0], cw, ch)
        chars.append(cv.addWeighted(img, 1.26, cv.dilate(img, np.ones((2, 2), "uint8")), 0.17, 0))
    return np.array(chars)


def glyphs(
    img, cw=16, ch=19, alphabet="01357KXVA.M/:+-*F7G", seed=40, contrast=0.79, power=1.0, offset=0
):
    nx = math.ceil(W / cw)
    ny = math.ceil(H / ch)
    small = fit(img, nx, ny).astype("float32")
    l = np.max(small, axis=2) / 255.0
    g = np.random.default_rng(seed)
    ids = g.integers(len(alphabet), size=(ny, nx), dtype="int32")
    ids = (ids + offset) % len(alphabet)
    tile = glyphbank(cw, ch, alphabet)[ids].transpose(0, 2, 1, 3).reshape(ny * ch, nx * cw)
    value = sat(l) ** contrast
    tinted = np.minimum(
        255, small * ((power * (value + 0.07) / (l + 0.008)) * sm(0.011, 0.09, l))[:, :, None]
    )
    colorpix = cv.resize(pix(tinted), (nx * cw, ny * ch), interpolation=cv.INTER_NEAREST)
    return cv.multiply(colorpix, cv.cvtColor(tile, cv.COLOR_GRAY2RGB), scale=1 / 255.0)[
        :H, :W
    ].copy()
