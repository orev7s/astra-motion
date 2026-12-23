"""Gemini's ignition, launch and atmospheric blast."""

from functools import lru_cache as cache
from math import cos, sin, tau
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.interpolate import CubicSpline

from alpine import lake, lens
from base import (
    Plate,
    bloom,
    blur,
    finish,
    fit,
    grid,
    pix,
    s,
    unit,
    zoom,
)
from orbit import glyphs
from studio import QUAD_VS, Target, context, streaks, upload
from worlds import blend, dye, fbm, sm, stars


@cache(1)
def setup():
    ctx = context()
    gs = ctx.program(
        vertex_shader=QUAD_VS,
        fragment_shader=(Path(__file__).parent / "shaders" / "sky.frag").read_text(),
    )
    gs["night"].value = 1
    w, h = 1536, 1024
    a = np.stack(
        [fbm(w, h, 12, 10, 841, 0.691), fbm(w, h, 19, 14, 997, 0.62), fbm(w, h, 57, 51, 13, 0.673)],
        -1,
    )
    # Mirror the edges so high-frequency polar lookups stay continuous.
    a = pix(128.0 + a * 49.0)
    a = np.concatenate((a, a[:, ::-1]), axis=1)
    a = np.concatenate((a, a[::-1]), axis=0)
    weather = upload(a)
    dark = upload(pix(stars(1536, 1024, 716) * 181))
    va = ctx.vertex_array(gs, [])
    return gs, weather, dark, va, Target(1600, 900, 3)


def atmosphere(f):
    gs, weather, night, va, tar = setup()
    weather.use(0)
    night.use(1)
    gs["time"].value = f - 276.0
    gs["horizon"].value = lens(f)
    tar.start(0, 0, 0, 0)
    va.render(vertices=3)
    return tar.read()


# The comet skims the lake before climbing. The same spline drives the star,
# its wake, the reflected spill and the highlights on the moving camera.
PATH = CubicSpline(
    [257, 259, 260, 261.5, 263, 264.5, 266, 267, 268.5, 270.5, 272.3, 273.8, 275, 277],
    [
        [1404, 527],
        [1404, 527],
        [1400, 535],
        [1321, 599],
        [990, 760],
        [602, 861],
        [299, 845],
        [243, 758],
        [321, 592],
        [543, 405],
        [710, 307],
        [772, 266],
        [772, 274],
        [772, 274],
    ],
    bc_type="clamped",
)


@cache(1)
def motes():
    rng = np.random.default_rng(815)
    a, b, c, d, e, g, h = rng.random((7, 28614), dtype="f")
    j, k, m = rng.normal(size=(3, len(a))).astype("f")
    return a, b, c, d, e, g, h, j, k, m


def filament(f):
    a, b, c, d, e, g, h, j, k, m = motes()

    # Thick, woven core with a thin fringe of cooling embers. Differentiating
    # the path gives a stable moving coordinate frame for the spiral trail.
    def pos(t):
        past = t - 7.16 * a**1.31
        age = t - past
        t0 = np.clip(past, 259.0, 275.0)
        xy = PATH(t0).astype("f")
        v = PATH(t0, 1).astype("f")
        v = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 0.001)
        perp = np.stack([-v[:, 1], v[:, 0]], -1)
        spiral = np.floor(b * 6) * 1.047 + 1.91 * past - 1.09 * t
        spin = np.cos(spiral) * (0.26 + 0.78 * g) + 0.25 * np.sin(0.57 * spiral)
        width = (9.0 + 7.8 * age) * (1.0 - 0.58 * sm(267, 273, t0))
        drift = width * (spin + 0.21 * j + 0.28 * k * a + 1.6 * m * e**6)
        rise = sm(0.0, 0.78, age)
        xy += perp * (drift * rise)[:, None]
        xy += v * (0.34 * k * width * rise)[:, None]
        xy[:, 1] -= age * 3.2 * m
        return xy

    start, stop = pos(f - 0.15), pos(f)
    age = f - 7.16 * a**1.31
    young = sm(260.25, 261.91, age) * (1 - sm(275.0, 276.0, age))
    mag = ((0.78 + 0.6 * h) * (0.17 + 1.3 * e**7)) * (1 - a) ** 1.56 * young
    color = blend(np.float32([0.094, 0.33, 1.0]), np.float32([1.0, 0.16, 0.47]), b**2)
    color = blend(color, np.float32([0.46, 0.92, 1.0]), sm(0.32, 0.08, b))
    color = blend(color, np.float32([1.0, 1.0, 0.95]), sm(0.24, 0.0, a) * 0.88)
    radius = 0.32 + 1.41 * d**6 + 0.36 * c
    hold = 1.0 - s(f, 273.4, 276.6)
    body = streaks(start, stop, color * (0.30 * mag * hold)[:, None], radius)
    im = bloom(bloom(body, 6, 1.4, 0), 31, 1.76, 0)
    # A few long, genuinely continuous ribbons live inside the particle flow.
    p = Plate(0)
    ts = np.linspace(max(f - 5.8, 260.4), min(275, f), 145)
    xy = PATH(ts)
    tan = PATH(ts, 1)
    tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 0.001)
    normal = np.stack([-tan[:, 1], tan[:, 0]], -1)
    for i in range(10):
        strength = 0.87 * hold * unit(f, 259.4, 262.7)
        w = (9.0 + (f - ts) * 6.8) * (1.0 - 0.58 * sm(267, 273, ts))
        amp = 1 if i < 8 else 1.86
        curve = xy + normal * (amp * w * np.sin(ts * 1.94 - f * 0.84 + i * 0.61))[:, None]
        for n in range(18):
            tail = s(n, 0.0, 10.5)
            p.path(
                curve[n * 8 : n * 8 + 9],
                ["61f7ff", "c8f2ff", "a5baff", "ff93e3", "ffcb77"][i % 5],
                (0.32 + 1.73 * tail) if i <= 7 else 0.96,
                strength * tail,
            )
    return cv.add(im, bloom(p.img, 5, 0.88, 0))


def pointlight(f):
    cx, cy = PATH(min(275.0, f))
    x, y = grid(960, 540)
    dx = (x + 1) * 960 - cx
    dy = (y + 1) * 540 - cy
    dist = np.hypot(dx, dy)
    t = unit(f, 260, 275)
    k = (1 - s(f, 273.0, 275.0)) * (0.87 + 0.28 * sin(1.63 * f))
    sz = (1.0 - 0.56 * t) * (1.31 + 0.8 * max(0.0, sin((f - 263.0) * 0.68)))
    core = (0.14 + 0.72 * k) * np.exp(-dist / (44.0 * sz))
    field = dye(1.7 * core, "378bff") + dye(2.8 * core**2, "932aff")
    field += dye((k + 0.1) * np.exp(-abs(dx) / (312 * sz) - abs(dy) / 3.7), "c2dbff")
    charge = s(f, 269, 274) * (1.0 - s(f, 274.0, 275.0))
    if charge:
        radius = 285 * (1.0 - s(f, 269.0, 275.0)) + 28
        lens = abs(np.hypot(dx, 0.94 * dy) - radius)
        field += dye(
            np.exp(-lens * 1.12) * charge * (0.48 + 0.38 * np.cos(dx * 0.2 + dy * 0.14)) * 1.36,
            "a3ffff",
        )
        field += dye(np.exp(-lens / 9) * charge * 0.43, "6353f9")
    return fit(pix(field))


def starlight(im, f):
    cx, cy = PATH(min(275.0, f))
    if f < 261:
        return im
    if f < 276:
        size = float(
            np.interp(f, [261, 263, 266, 269, 271, 274, 275], [211, 178, 174, 161, 143, 224, 70])
        )
        opacity = 1.0
    else:
        size = float(
            np.interp(
                f, [276, 279, 282, 285, 289, 292, 294, 297], [502, 480, 328, 242, 164, 103, 85, 83]
            )
        )
        opacity = s(f, 278, 283)
    if opacity < 0.02:
        return im
    plate = Plate(im)
    with plate.scope(cx, cy, ang=13 * sin(0.92 * f) * (1.0 - s(f, 262, 274))):
        plate.disc(0, 0, size * 0.37, "07204a", 0.46 * opacity, soft=size * 0.14)
        plate.icon("gemini", 0, 0, size * 1.108, "74b0ff", 0.65 * opacity)
        plate.icon("gemini", 0, 0, size, "ffffff", opacity)
    ink = Plate(0)
    ink.icon("gemini", cx, cy, size, "a8dcff", opacity * 0.61)
    body = ink.img
    star = cv.addWeighted(plate.img, 1.0, blur(body, 21), 0.50, 0)
    star = cv.addWeighted(star, 1.0, blur(body, 53), 0.53, 0)
    return star


def spray(f):
    # The crossing briefly disturbs the lake below the comet.
    a, b, c, d, e, g, h, j, k, m = motes()

    def positions(t):
        u = (t - 264.0 - a * 2.7).clip(0, 20)
        launch = PATH(264.0 + a * 2.7).astype("f")
        vx = -14 + 6 * j + 25 * m
        vy = -4 - 76 * h**4 - 8 * c
        xy = launch + np.stack([vx * u, vy * u + u * u * 5.4], 1)
        return xy

    mag = (
        (0.51 + 1.51 * e**8)
        * sm(0.0, 0.44, f - 264.0 - a * 2.7)
        * (1 - sm(1.0, 5.0, f - 264.0 - a * 2.7))
    )
    return streaks(
        positions(f - 0.13),
        positions(f),
        np.float32([0.40, 0.64, 1.0]) * (mag * (0.61 + 0.56 * k).clip(0.0, 1.4))[:, None],
        0.32 + 1.4 * g**7,
    )


def fragments(f):
    # An anisotropic shell of particles, with a few bright pieces that pass
    # in front of the mountains. Integrate their velocity over a short shutter.
    a, b, c, d, e, g, h, j, k, m = motes()
    th = a * tau
    spread = np.sqrt(1.0 - (c * 2 - 1) ** 2)
    ux = np.cos(th) * spread
    uy = np.sin(th) * spread
    uz = c * 2 - 1
    time = f - 275.73

    def track(t):
        age = np.maximum(0, t - 1.9 * b)
        r = (1.0 - np.exp(-age * 0.082)) * (404 + 811 * d + 1287 * h**7)
        r *= 0.73 + 0.42 * np.cos(th * 2) ** 8 + 0.16 * e
        z = 1.0 / np.maximum(0.36, 1.0 - uz * r / 2677)
        xx = 772.0 + ux * r * z + 6 * m
        yy = 274.0 + uy * r * z + 0.45 * age * age + 1.9 * k
        return np.stack((xx, yy), 1)

    alpha = sm(0.01, 0.37, time - 1.91 * b) * (1.0 - sm(6.0, 19.0, time - 6.0 * h))
    mag = (0.057 + 1.24 * e**7 + 0.29 * g**11) * alpha
    color = blend(np.float32([0.26, 0.71, 1.0]), np.float32([1.0, 0.22, 0.47]), sm(0.31, 0.89, g))
    color = blend(color, np.float32([1.0, 0.91, 0.73]), h**4)
    start, stop = track(time - 0.29), track(time)
    size = 0.24 + 0.91 * d**7 + 0.24 * e
    front = (uz > 0.64) & (h > 0.29)

    def draw(keep):
        return streaks(start[keep], stop[keep], (color * mag[:, None])[keep], size[keep])

    return draw(~front), draw(front)


def launch(f):
    field = atmosphere(f)
    front = None
    if f < 276:
        front = cv.add(filament(f), pointlight(f))
        if 264 <= f < 272:
            front = cv.add(front, bloom(spray(f), 5, 0.79, 0))
    else:
        rear, front = fragments(f)
        field = cv.add(field, bloom(rear, 4, 0.72, 0))
        front = bloom(front, 11, 0.33, 0)
    im = lake(f, field, front)
    im = starlight(im, f)
    im = bloom(im, 18, 0.24, 127)
    if f >= 276:
        shock = f - 276
        k = 0.084 * np.exp(-shock * 0.43)
        im = zoom(
            im,
            1 + k,
            cx=772,
            cy=274,
            tx=153 * k * cos(shock * 1.52),
            ty=201 * k * sin(shock * 2.7),
            alpha=14 * k * sin(shock * 1.42),
        )
    return im


def ray(f):
    im = launch(f)
    if f in (263, 264, 275):
        amount = {263: 0.61, 264: 0.24, 275: 0.32}[f]
        signal = glyphs(im, 11, 15, "*.+7GXo/520", 62, contrast=0.79, power=1.48, offset=f)
        im = cv.addWeighted(im, 1.0 - amount * 0.93, signal, amount, 0)
    from lettering import embedded

    cx, cy = PATH(min(275.0, f))
    im = embedded(
        im, f, (float(cx), float(cy), 0.28 + 1.6 * s(f, 275, 278) * (1.0 - s(f, 279, 292)))
    )
    return finish(im, f, 0.047, 0.155, 0.77, 0.49, 1 if f in (263, 277, 278) else 0)


def charge(f):
    a, b, c, d, e, g, h, j, k, m = motes()

    # Two sheets of ionized material orbit the edge of the mark. Their
    # crossing speed grows as the source collapses into the comet.
    def track(t):
        theta = a * tau + t * 0.09 + 0.011 * (t - 253.0) ** 2
        w = s(t, 251.0, 261.2)
        r = (225 + 292 * w + 159 * b**2 + 17 * k) * (1.0 - 0.94 * s(t, 256.0, 261.9))
        x = r * np.cos(theta)
        y = r * np.sin(theta) * (0.31 + 0.21 * w) + j * 12
        z = r * np.sin(theta)
        side = 1 - 2 * (g > 0.51)
        rot = side * (0.81 - 0.049 * (t - 251)) + 0.36 * sin(t * 0.4)
        return np.stack(
            (
                1404 + (x * np.cos(rot) - y * np.sin(rot)) * (1 + z * 0.0005),
                527 + (x * np.sin(rot) + y * np.cos(rot)) * (1 + z * 0.0005),
            ),
            1,
        )

    alpha = s(f, 250.0, 257.0) * (1.0 - s(f, 259.2, 262.0))
    tint = blend(np.float32([0.16, 0.45, 1.0]), np.float32([0.99, 0.25, 0.49]), sm(0.22, 0.85, g))
    tint = blend(tint, np.float32([0.95, 1.0, 1.0]), e**3)
    force = alpha * (0.049 + 0.69 * h**8) * (0.39 + 0.61 * sm(0.8, 0.3, b))
    return bloom(
        streaks(track(f - 0.21), track(f), tint * force[:, None], 0.32 + 1.6 * d**8), 11, 1.34, 0
    )
