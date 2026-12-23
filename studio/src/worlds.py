"""Artwork used in the in-universe launch pages and the moving hero shots.
Everything uses the same deterministic noise seeds as the launch-site artwork."""

from functools import lru_cache as cache
from math import cos, pi, sin, tau

import cv2 as cv
import numpy as np

from base import (
    blur,
    grid,
    pix,
    rgb,
    skimage,
    smooth,
)


def sat(a):
    return np.clip(a, 0, 1)


def sm(a, b, x):
    return smooth(sat((x - a) / (b - a)))


def col(c):
    return c if isinstance(c, np.ndarray) else np.array(rgb(c), "float32")


def dye(a, c):
    return a[..., None] * col(c)


def blend(a, b, mask):
    if a.dtype == np.uint8:
        a = a.astype("float32")
    return a + (b - a) * mask[..., None]


def ncube(rng, w, h, sx, sy):
    return cv.resize(
        rng.standard_normal((sy, sx), dtype="float32"), (w, h), interpolation=cv.INTER_CUBIC
    )


def fbm(w, h, sx=6, sy=5, seed=3002, rough=0.52, octaves=9):
    rng = np.random.default_rng(seed)
    P = np.zeros((h, w), "float32")
    for i in range(octaves):
        nx = min(sx * 2**i, 2 * w)
        ny = min(sy * 2**i, 2 * h)
        P += ncube(rng, w, h, nx, ny) * rough**i
        if ny >= h or nx >= w:
            break
    P -= np.mean(P)
    P /= np.std(P)
    return P


def warp(t, x, y, border=cv.BORDER_REFLECT_101):
    return cv.remap(t, x.astype("float32"), y.astype("float32"), cv.INTER_LINEAR, borderMode=border)


def palette(v, colors):
    lut0 = np.array([rgb(c) for c in colors], np.float32)
    lut = cv.resize(lut0[None, :, :], (256, 1), interpolation=cv.INTER_LINEAR)[0]
    return lut[pix(v * 255)]


@cache(4)
def stars(w, h, seed=33):
    rng = np.random.default_rng(seed)
    q = int(w * h * 0.006)
    a = np.zeros((h, w), "float32")
    ys = rng.integers(0, h, q)
    xs = rng.integers(0, w, q)
    a[ys, xs] = (rng.random(q) ** 6 * 1.14 + 0.02) * (1 + (rng.random(q) > 0.93) * 6)
    b = a * 0.45 + blur(a, 0.65) * 1.25 + blur(a, 2.1) * 1.42 + blur(a, 4.7) * 1.3
    return b[..., None] * (
        np.array([0.88, 0.92, 1.0], np.float32) + rng.normal(0, 0.15, (h, w, 3)).astype(np.float32)
    )


@cache(1)
def maps():
    w = 2304
    h = 1152
    x, y = grid(w, h)
    u = (x + 1) * w * 0.5
    v = (y + 1) * h * 0.5
    continental = fbm(w, h, 13, 7, 34, 0.56)
    sea = fbm(w, h, 28, 14, 92, 0.68)
    tx = fbm(w, h, 35, 18, 53, 0.54)
    ty = fbm(w, h, 33, 16, 54, 0.54)
    land = warp(continental, u + tx * 13, v + ty * 12) + sea * 0.29
    # Deep blue water, shoals, grasslands, ridges and highland snow.
    base = palette(land * 0.34 + 0.58, ["070e28", "092149", "0b3460", "096081", "23879c"])
    m = fbm(w, h, 50, 25, 11, 0.59)
    albedo = palette(
        land * 0.37 - 0.02 + sea * 0.08,
        ["c7b781", "75845a", "46614c", "766044", "a38461", "51483a", "e2d9c9"],
    )
    albedo += (np.gradient(land, axis=1) * 163 + 25 * sea)[..., None]
    base = blend(base, albedo, sm(0.22, 0.255, land))
    base = blend(base, col("deedfa"), sm(0.73, 0.92, abs(y) + sea * 0.05))
    # A separate, advected cloud layer grazes the surface.
    flow = fbm(w, h, 14, 8, 66, 0.66)
    a = fbm(w, h, 22, 18, 123, 0.63)
    b = fbm(w, h, 31, 16, 112, 0.65)
    shear = warp(a, u + tx * 17 + flow * 9, v + ty * 5)
    cl = sat((shear * 0.54 + flow * 0.71 + b * 0.31 - 0.24) * 0.67)
    ice = sat((abs(y) - 0.45) * 2)
    cloud = sm(0.02, 0.98, cl) * 0.76 + ice * 0.18
    base *= 1.0 - np.roll(cloud, 3, axis=0)[..., None] * 0.32
    base = blend(base, col("fcffff") + dye(ty, "181513"), cloud)
    settlement = sm(0.18, 0.28, land) * sm(1.1, 0.37, land) * sm(0.35, 2.0, m)
    rng = np.random.default_rng(349)
    cities = (rng.random((h, w), dtype="float32") ** 24) * settlement
    cities = cities * 1.6 + blur(cities, 1.2) * 6 + blur(cities, 7.5) * 4
    return np.ascontiguousarray(base), np.ascontiguousarray(cities), sm(0.21, 0.12, land)


def planet(w=1152, h=648, cx=0.5, cy=0.53, rad=0.36, phase=0, tilt=-0.42, sun=0.78, glow=1.0):
    # Sphere normals, inverse rotation into UV space, then a soft solar terminator.
    x, y = grid(w, h)
    x = (x * 0.5 + 0.5 - cx) / rad * w / h
    y = (y * 0.5 + 0.5 - cy) / rad
    rr = np.sqrt(x * x + y * y)
    z = np.sqrt(sat(1.0 - rr * rr))
    u = x * cos(tilt) - y * sin(tilt)
    v = x * sin(tilt) + y * cos(tilt)
    lon = np.arctan2(u, z) + phase + 0.38
    lat = np.arcsin(np.clip(v, -1, 1))
    u = (lon / tau + 0.5) * 2303
    v = (lat / pi + 0.5) * 1151
    base, cities, water = maps()
    a = warp(base, u, v, cv.BORDER_WRAP)
    light = np.array([-0.87, -0.57, sun], np.float32)
    light = light / np.linalg.norm(light)
    l = x * light[0] + y * light[1] + z * light[2]
    lum = np.power(sat(l + 0.021), 0.78)
    rim = sat(1 - z)
    dark = np.array([0.007, 0.012, 0.034], np.float32)
    surface = a * (lum[..., None] * 1.18 + dark)
    shine = sat(l * 1.44 + 0.25)
    surface += dye(warp(cities, u, v, cv.BORDER_WRAP) * sm(0.12, -0.33, l), "ffb060")
    surface += dye(
        np.exp(-((x + 0.48) ** 2 + (y + 0.39) ** 2) * 44) * warp(water, u, v) * lum, "abb6ca"
    )
    surface += dye((rim**2.05 * 1.17 + 0.065) * shine, "6dcbff") + dye(rim**4.6 * shine, "fbfdff")
    bg = stars(w, h) * 132 + np.float32([2, 4, 12])
    halo = sat((-x * 0.5 - y * 0.42) + 0.45)
    bg += dye(np.exp(-abs(rr - 1) * 11) * halo**2, "0d3897") * glow
    bg += dye(np.exp(-abs(rr - 1) * 65) * halo, "71bfff") * glow
    bg += dye(np.exp(-((x + 0.59) ** 2 + (y + 0.82) ** 2) * 5.2), "182d5c")
    resp = blend(bg, surface, sm(1.002, 0.996, rr))
    highlight = np.maximum(0.00001, (x + 0.589) ** 2 + (y + 0.807) ** 2)
    resp += dye(0.00072 / (highlight + 0.0002) + np.exp(-highlight * 11) * 0.26, "ffe0a2")
    return pix(resp)


def singularity(w=1200, h=675, cx=0.5, cy=0.5, radius=0.23, tilt=-0.21, phase=0, warm=0):
    # Thin inclined accretion disc including the strongly lensed far side.
    xx, yy = grid(w, h)
    xx = (xx * 0.5 + 0.5 - cx) * w / h / radius
    yy = (yy * 0.5 + 0.5 - cy) / radius
    x = xx * cos(tilt) + yy * sin(tilt)
    y = -xx * sin(tilt) + yy * cos(tilt)
    r = (x * x + y * y) ** 0.5 + 0.0001
    rho = 1 / r
    bend = 0.88 * rho**2
    q = 1.0 - bend
    u0 = (x * q * 0.13 + 0.5) * w
    v0 = (y * q * 0.23 + 0.5) * h
    bg = warp(stars(w, h, 821), u0, v0) * 139 + np.float32([1, 1, 3])
    noise = fbm(w, h, 12, 80, 330, 0.66)

    def streak(x, y, sharp, seed):
        rad = np.sqrt(x * x + y * y * sharp * sharp) + 1e-4
        phi = np.arctan2(y * sharp, x)
        amp = warp(
            noise,
            (rad * 0.07 + phi * 0.157 + phase * 0.47) * w,
            (rad * 0.51 + phi * 0.03 + phase * 0.013) * h,
        )
        return rad, amp

    rad, amp = streak(x, y, 0.99, 5)
    front = np.exp(-np.abs(y) * 14 / (0.15 + abs(x) * 0.24))
    ring = np.exp(-np.abs(r - 1.11) * 11) * (0.6 + 0.35 * sm(0.35, -1, y))
    ring += np.exp(-np.abs(r - 1.013) * 87) * 1.7
    ring += np.exp(-np.abs(r - 1.3) * 5.8) * 0.21
    ring *= 1 + 0.19 * amp
    arcs = np.sqrt((x * q) ** 2 + (y * q * 5.3) ** 2)
    t = warp(noise, (np.arctan2(x, y) / tau + phase) * w, (arcs + 0.08 * x) * h * 0.35)
    ring += np.exp(-np.abs(arcs - 1.5) * 2.8) * (0.65 + 0.26 * t) * sm(0.92, 1.16, r)
    disk, temp = streak(x, y, 8.5, 50)
    # The front plane crosses the silhouette. The back is hidden.
    disklight = (
        sat((disk - 0.95) * 3.0) * np.exp(-np.maximum(0, (disk - 1.6)) * 0.88) * (1 + temp * 0.23)
    )
    disklight *= 0.15 + sm(-0.025, 0.22, y) * 0.85 + 0.22 * sm(1.1, 1.7, r)
    disklight += front * 0.52 * sm(0.91, 1.12, r)
    illum = ring * sm(0.92, 0.99, r) + disklight * 0.95
    illum += np.exp(-np.abs(r - 1.13) * 2.6) * sm(0.9, 1.02, r) * 0.24
    illum *= 0.84 + 0.5 * sat(-x)
    cold = col("6961c5") * (1 - warm) + col("be4d21") * warm
    mist = col("d7e8ff") * (1 - warm) + col("ffce98") * warm
    light = dye(sat(illum * 1.25), cold) + dye(np.maximum(0, illum - 0.21), mist)
    light += dye(np.exp(-abs(y) * 8) * np.exp(-abs(x) * 0.6) * sm(0.98, 1.2, r), "5e4d67")
    frame = bg * sm(0.94, 1.02, r)[..., None] + light
    frame += blur(frame, 5.0) * 0.17 + blur(frame, 24.0) * 0.21
    return pix(frame)


def ridges(w, seed, n=9, rough=0.54, octaves=9):
    y = fbm(w, 4, n, 2, seed, rough, octaves=2)[1]
    rng = np.random.default_rng(seed)
    for i in range(1, octaves):
        y += ncube(rng, w, 1, n * 2**i, 1)[0] * rough**i
    return y


def peaks(w=1280, h=720, seed=47, amber=False):
    x, y = grid(w, h)
    y = 0.5 * y + 0.5
    t = fbm(w, h, 6, 5, seed, 0.56)
    haze = fbm(w, h, 11, 45, seed + 7, 0.67)
    if amber:
        sky = palette(y * 0.98 + 0.027 * t, ["ffc359", "ffab37", "ffcf83", "fee9c6"])
        sky += dye(sm(0.125, 0.12, np.hypot((x - 0.27) * 0.888, y - 0.49)), "567276")
        sky += dye(sm(0.72, 2.0, haze) * sm(0.7, 0.47, y), "141315")
    else:
        sky = palette(
            y * 1.18 + 0.017 * t,
            ["030719", "071739", "283378", "744fa4", "ef88ab", "ffcb9c", "ffdcbc"],
        )
        sky += (
            dye(np.maximum(0, t + 0.65) * sm(0.79, 0.22, y), "080a14")
            + stars(w, h) * 158 * sm(0.61, 0.32, y)[..., None]
        )
        # Spectral light curtains advected along a single spline in the sky.
        ax = x + 0.24 * y
        for i in range(3):
            arc = (
                0.168 * i
                + 0.35
                + 0.117 * np.sin(ax * 3.1 - i * 1.22)
                - ax * 0.22
                + 0.045 * np.sin(ax * 7 + 0.25 * i)
            )
            delta = y - arc
            ct = np.exp(-np.maximum(0, -delta) * 9.0 - np.maximum(0, delta) * 135.0) * (
                0.44 + sm(-1.1, 1.3, t) * 0.43
            )
            rays = warp(fbm(w, h, 358, 5, seed + 83 + i, 0.52, 3), (ax + 1) * w * 0.5, y * h)
            ct *= sm(0.745, 0.42, y) * (0.96 + rays * 0.18)
            sky += dye(ct, ["197cc5", "09ecdb", "ed6af4"][i])
        sky += dye(np.exp(-((x * 0.88 + 0.277) ** 2 + (y - 0.59) ** 2) * 53), "ffc883")
    for i in range(8):
        ridge = ridges(w, seed + i * 3, 6 + i, 0.54, 8) * (0.053 - i * 0.002)
        lv = 0.49 + i * 0.066 - 0.105 * x[0] ** 2 + ridge
        # Follow the terrain normal down the slope. The tiny flow field breaks up parallel lines.
        shift = (x + 1.0) * w * 0.5 + (y - 0.53) * (-35 + i * 6) + haze * 2.7 + t * 6
        shaped = warp(lv[None, :], shift, np.zeros_like(x))
        d = y - shaped
        sl = cv.GaussianBlur(lv[None, :], (0, 0), 3.1)
        slope = warp(np.gradient(sl, axis=1), shift, np.zeros_like(x))
        if amber:
            tint = palette(
                np.array([i / 7.0]), ["eea354", "d97939", "af5234", "77382c", "472327", "271821"]
            )[0]
            slope = sm(-0.004, 0.003, slope) * 15.0
        else:
            tint = palette(
                np.array([i / 7.0]), ["a7779b", "594482", "24315e", "171f47", "0b1229", "050810"]
            )[0]
            slope = sm(-0.003, 0.003, slope) * 23.0
        mountain = tint + ((slope + haze * 5 + 5) * sm(0.149, 0.003, d))[..., None]
        if not amber:
            mountain += dye(
                sm(
                    0.025,
                    0.105,
                    0.512
                    + i * 0.066
                    - shaped
                    - d * 0.9
                    + 0.017 * haze
                    + 0.0012 * slope
                    - 0.082 * x**2,
                )
                * sm(0.08, 0.02, d)
                * float(sm(4.0, 1.0, i)),
                "b1b8c2",
            )
        else:
            mountain += dye(sm(0.16, 0.02, d) * sm(1.0, -1.0, t), "1c0c07")
        sky = blend(sky, mountain, sm(-0.001, 0.001, d))
    if not amber:
        water = warp(sky, (x + 1) * w * 0.5, (1.59 - y + 0.012 * haze + 0.004 * t) * h)
        water = water * 0.8 + np.float32([7, 9, 16]) + dye(haze * sm(0.8, 1.0, y), "060609")
        sky = blend(sky, water, sm(0.802, 0.804, y) * sm(1.08, 0.83, abs(x) + sat(y - 0.8) * 0.55))
    else:
        sky += dye(np.sin(y * 1790) * 0.62 + np.cos(x * 2220 - y * 190) * 0.36, "0b0908")
    return pix(sky)


def portal(w=1360, h=765, frame=0):
    # A circular gate above the lake. Reflections follow the water, not the lens.
    base = peaks(w, h, 63).astype("float32")
    x, y = grid(w, h)
    x = x * (w / h) * 0.5
    y = y * 0.5 + 0.5
    ref = y >= 0.801
    y = np.where(ref, 1.602 - y + 0.009 * fbm(w, h, 17, 200, 132, 0.45, 4), y)
    x = x + ref * 0.011 * fbm(w, h, 18, 192, 442, 0.45, 4)
    r = np.sqrt(x * x + (y - 0.496) ** 2)
    d = np.abs(r - 0.29)
    rim = 0.004 / (0.0009 + d)
    cut = 1 - sm(0.285, 0.292, r)
    opening = planet(w, h, 0.535, 0.57, 0.324, phase=0.05 * frame, sun=0.12).astype("float32")
    inside = opening + np.array([1.5, 4.5, 12], np.float32)
    inside = warp(inside, (x * h + 0.5 * w), y * h)
    base = blend(base, inside, cut * 0.97)
    base += dye(rim, "ffd38f") + dye(np.exp(-d * 20) * 0.77, "ad4132")
    base = base * (1.0 - ref[:, :, None] * 0.37)
    return pix(base)


def ribbons(w=1280, h=720, mode=0):
    x, y = grid(w, h)
    f = fbm(w, h, 5, 4, 442, 0.66)
    a = x * 0.42 - y * 0.54 + 0.52 + 0.1 * np.sin(x * 3 + y * 2.7) + f * 0.015
    if mode == 0:
        bg = palette(a, ["fe584d", "eb4b9e", "b482ef", "728cf9", "4159cc", "1a2038"])
        base = "ffdae2"
    elif mode == 1:
        bg = palette(a, ["ebf4ff", "e4cdea", "a4cdfe", "9ae9fc", "ccf9ec", "e8fafa"])
        base = "ffffff"
    else:
        bg = palette(a, ["0f0b22", "1c1370", "092e87", "066ab2", "53eacf", "dcf5dd"])
        base = "aafffb"
    for i in range(7):
        line = y + 0.32 + 0.41 * np.cos(x * 2.72 + i * 0.32) + 0.34 * x + 0.13 * i
        bg = blend(bg, col(base), np.exp(-abs(line) * 12) * 0.17)
    return pix(bg)


@cache(16)
def art(name):
    """Produce just the artwork this frame needs, in memory."""
    make = {
        "earth": lambda: planet(cx=0.51, cy=0.61, rad=0.42, sun=0.44),
        "horizon": lambda: planet(cx=0.53, cy=2.78, rad=2.32, phase=-0.17, sun=0.03),
        "aurora": lambda: peaks(seed=47),
        "dune": lambda: peaks(seed=21, amber=True),
        "vista": lambda: peaks(seed=123, amber=True),
        "gate": lambda: portal(),
        "vacuum": lambda: singularity(warm=0.09, tilt=-0.19),
        "fire": lambda: singularity(warm=1, tilt=0.12, cx=0.45, cy=0.53, radius=0.267, phase=2.3),
        "sky": lambda: ribbons(mode=0),
        "mist": lambda: ribbons(mode=1),
        "foil": lambda: ribbons(mode=2),
        "night": lambda: peaks(seed=66),
    }
    return skimage(make[name]())
