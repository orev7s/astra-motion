"""The pointer takes hold of the last light in Gemini's sky.

The amber rays of Claude are the sun itself. Both views of the terrain use
the same geometry as the preceding shot, so sunrise, snowfall, lake ice,
the melt and the setting sun can pass by in one continuous dolly.
"""

from functools import lru_cache as cache
from math import tau
from pathlib import Path

import cv2 as cv
import moderngl as gl
import numpy as np
from scipy.interpolate import PchipInterpolator

import alpine
from base import TEXT, H, Plate, W, bloom, blur, finish, grid, layout, pix, s, unit
from studio import QUAD_VS, Target, context, faces, streaks, upload
from supernova import atmosphere, launch
from supernova import setup as night_sky
from worlds import fbm


def chroma_stutter(im, t, amt, seed=89):
    """Offset small blocks and fill gaps from the next colour channel."""
    rng = np.random.default_rng(seed + t)
    x, y = grid()
    a = cv.resize(
        rng.standard_normal((13, 32), dtype=np.float32), (W, H), interpolation=cv.INTER_NEAREST
    )
    b = cv.resize(rng.random((8, 42), dtype=np.float32), (W, H), interpolation=cv.INTER_NEAREST)
    u = (x + 1.0) * 960 + amt * (a * 6 + 19 * (b > 0.86))
    v = (y + 1.0) * 540 + amt * (np.sin(x * 8 + t) * 19 + 24 * a)
    shifted = cv.remap(im, u.astype("float32"), v.astype("float32"), cv.INTER_LINEAR)
    r, g, b = cv.split(shifted)
    r = np.roll(r, -round(amt * 9), axis=1)
    b = np.roll(b, round(amt * 9), axis=1)
    return cv.merge([r, g, b])


# The short tug backwards is the hand's wind-up. The pointer releases
# at the crest and the sun falls naturally behind the last ridge.
ARC = PchipInterpolator(
    [294, 297, 298, 299, 300, 302, 303, 306, 311, 315, 320, 324, 326, 330, 333, 336],
    [
        (772, 274, 85),
        (772, 274, 83),
        (772, 274, 66),
        (754, 280, 62),
        (663, 308, 123),
        (412, 325, 215),
        (386, 312, 243),
        (495, 252, 251),
        (786, 179, 243),
        (958, 176, 236),
        (1149, 208, 253),
        (1213, 277, 281),
        (1217, 339, 297),
        (1154, 455, 315),
        (1083, 584, 331),
        (989, 837, 355),
    ],
)


def lift(f):
    return 98.0 * unit(f, 333, 336) ** 2


def pose(f):
    x, y, d = ARC(f)
    return float(x), float(y - lift(f)), float(d)


def camera(f):
    t = s(f, 294, 336)
    v = s(f, 314, 336)
    return (
        0.13 - 0.19 * t,
        0.183 - 0.048 * s(f, 297, 315) + 0.033 * v + 0.038 * unit(f, 333, 336) ** 2,
        0.49 + 0.277 * t,
    )


def horizon(f):
    return 754.0 - 86.0 * s(f, 298, 314) + 71.0 * s(f, 315, 332) - lift(f)


@cache(1)
def contours():
    # Sample both brand outlines in polar coordinates. The two central
    # paths are convex along rays, so no triangle ever crosses another.
    a = np.arange(4096, dtype="f") * tau / 4096
    r = np.arange(530, dtype="f")[:, None]
    channels = []
    for name in ("gemini", "claude"):
        p = Plate(0, 1080, 1080)
        p.icon(name, 540, 540, 1024, 255)
        outline = cv.remap(
            p.img[:, :, 0], 540 + r * np.cos(a), 540 + r * np.sin(a), cv.INTER_LINEAR
        )
        extent = (529 - np.argmax(outline[::-1] > 115, axis=0)) / 512
        channels.append(pix(extent * 255))
    return upload(np.stack(channels, -1)[None, :, :])


def crack_field(w=2048, h=1344):
    # Draw a network of fissures with a dark side and a glint of internal
    # reflection. Warp each scale independently to keep it brittle.
    rng = np.random.default_rng(535)
    x, y = grid(w, h)
    xx = (x + 1) * (w / 2)
    yy = (y + 1) * (h / 2)
    noise = fbm(w, h, 19, 24, 727, 0.62)
    stress = fbm(w, h, 12, 16, 842, 0.68)
    layers = []
    for count, thickness in [(137, 2), (577, 1), (1820, 1)]:
        seeds = np.full((h, w), 255, dtype="uint8")
        seeds[rng.integers(0, h, count), rng.integers(0, w, count)] = 0
        _, ids = cv.distanceTransformWithLabels(seeds, cv.DIST_L2, 5, labelType=cv.DIST_LABEL_PIXEL)
        fissures = (
            (np.diff(ids, axis=0, append=ids[-1:]) != 0)
            | (np.diff(ids, axis=1, append=ids[:, -1:]) != 0)
        ).astype("f")
        mask = cv.remap(
            fissures,
            xx + noise * 5,
            yy + stress * 4.4,
            cv.INTER_LINEAR,
            borderMode=cv.BORDER_REFLECT_101,
        )
        if thickness > 1:
            mask = cv.dilate(mask, np.ones((thickness, thickness), "uint8"))
        layers.append(mask)
    wide, narrow, hair = layers
    edge = np.maximum(0, wide + 0.58 * narrow + 0.43 * hair) * (0.88 + 0.32 * noise)
    frost = 1.65 * blur(wide, 3.0) + 0.88 * blur(narrow, 2.0) + 0.63 * blur(hair, 1.1)
    frost += 0.09 * stress + 0.046 * noise
    cloud = 0.35 + 0.12 * noise + 0.072 * stress - 0.35 * np.roll(wide, 3, axis=1)
    return upload(pix(np.stack([frost, edge, cloud], -1) * 255))


def pines():
    """Distribute small conifers in irregular stands below the snow line."""
    roots = alpine.terrain().reshape(-1, 7)
    rng = np.random.default_rng(676)
    x, y, z, _, ny, _, detail = roots.T
    growth = 0.52 + 0.19 * np.sin(x * 9.0 + z * 17.0) + 0.23 * detail
    eligible = (y > 0.003) & (y < 0.184) & (ny > 0.05) & (z < 6.5)
    keep = eligible & (rng.random(len(x)) < growth * (1.0 - y / 0.22))
    count = keep.sum()
    shape = rng.random((count, 3), dtype="f")
    shape[:, 0] = (0.025 + 0.071 * shape[:, 0] ** 3) * (1.0 - y[keep] * 2.7)
    shape[:, 1] = 0.158 + 0.115 * shape[:, 1]
    ctx = context()
    source = (Path(__file__).parent / "shaders" / "season_pines.vert").read_text()
    program = shader("pines", source, ())
    vertices = ctx.buffer(np.float32([(-1, 0), (1, 0), (-1, 1), (1, 1)]).tobytes())
    p = ctx.buffer(np.column_stack((roots[keep, :3], shape)).astype("f").tobytes())
    va = ctx.vertex_array(
        program, [(vertices, "2f", "corner"), (p, "3f 3f /i", "position", "habit")]
    )
    return program, va, count


def shader(name, vs, textures):
    source = (Path(__file__).parent / "shaders" / ("season_" + name + ".frag")).read_text()
    program = context().program(vertex_shader=vs, fragment_shader=source)
    for i, key in enumerate(textures):
        program[key].value = i
    return program


@cache(1)
def scene():
    ctx = context()
    sky = shader("sky", QUAD_VS, ["contours", "weather", "aurora", "stars"])
    sky_vao = ctx.vertex_array(sky, [])
    model = shader("ridge", alpine.VS, ["weather"])
    mesh = alpine.terrain()
    ny, nx = mesh.shape[:2]
    buf = ctx.buffer(mesh.tobytes())
    inds = ctx.buffer(faces(nx, ny).astype("i").tobytes())
    land_vao = ctx.vertex_array(model, [(buf, "3f 3f 1f", "position", "normal", "ridges")], inds)
    water = shader(
        "water", QUAD_VS, ["sky", "reflected", "foreground", "currents", "ice", "typeMask"]
    )
    lake_vao = ctx.vertex_array(water, [])
    weather, stars = night_sky()[1:3]
    aurora = upload(atmosphere(297), False)
    tide = pix(np.stack(alpine.ripples(), -1) * 52.0 + 128.0)
    tide = np.concatenate((tide, tide[:, ::-1]), axis=1)
    waves = upload(np.concatenate((tide, tide[::-1]), axis=0))
    labels = ctx.texture((W, H), 3, dtype="f1")
    upper, mirror, hills, result = Target(), Target(), Target(), Target(W, H, 3)
    ice = crack_field()
    return (
        (sky, sky_vao, upper, contours(), weather, aurora, stars),
        (model, land_vao, mirror, hills),
        pines(),
        (water, lake_vao, result, waves, ice, labels),
    )


def landscape(f=336, titles=False):
    if f < 298:
        return launch(f)
    (
        (sky, sky_vao, upper, outline, weather, aurora, stars),
        (model, land_vao, mirror, hills),
        (fir, fir_vao, count),
        (water, lake_vao, result, waves, ice, labels),
    ) = scene()
    for stage in (sky, model, water):
        stage["sun"].value = pose(f)
        stage["horizon"].value = horizon(f)
        stage["f"].value = f
        stage["cold"].value = s(f, 305.0, 312.0)
        stage["spring"].value = s(f, 316.6, 321.6)
        stage["dusk"].value = s(f, 324.0, 331.0)
    for key in ("horizon", "cold", "spring", "dusk", "f"):
        fir[key].value = model[key].value
    sky["angle"].value = -49.0 * s(f, 298, 303) + 61.0 * s(f, 302, 316) - 12.0 * s(f, 316, 325)
    for i, texture in enumerate([outline, weather, aurora, stars]):
        texture.use(i)
    upper.start(0, 0, 0, 0)
    sky_vao.render(vertices=3)
    model["camera"].value = water["camera"].value = fir["camera"].value = camera(f)
    weather.use(0)
    for target, value in ((mirror, -1.0), (hills, 1.0)):
        model["water"].value = value
        target.start(0, 0, 0, 0)
        land_vao.render()
        if f >= 301:
            fir["water"].value = value
            fir_vao.render(mode=gl.TRIANGLE_STRIP, vertices=4, instances=count)
    labels.write(captions(f, titles).tobytes())
    result.start(0, 0, 0, 0)
    for i, texture in enumerate([upper.image, mirror.image, hills.image, waves, ice, labels]):
        texture.use(i)
    lake_vao.render(vertices=3)
    return bloom(result.read(), 11, 0.28, 140)


def captions(f, visible=True):
    """Opacity, light falloff and bevel depth on the type's own surface.

    This is the flat material for a tilted plane out over the water. Actual
    projection and the reflected ray are evaluated together in season_water.
    """
    if not visible or f < 298 or f >= 335:
        return np.zeros((H, W, 3), dtype="uint8")
    p = Plate(None)
    for name, fs in [("claude", 148.0), ("history", 128.0)]:
        if (name == "claude" and f >= 313) or (name == "history" and f <= 310):
            continue
        text = TEXT[name]
        wt = 580
        track = -0.024 * fs
        width, offsets = layout(text, fs, wt, track)
        for i, (letter, dx) in enumerate(zip(text, offsets)):
            if letter == " ":
                continue
            t = i / max(1, len(text) - 1)
            roll = s(f - 0.69 * t, 309.86, 312.27)
            press = s(f - 0.41 * t, 297.46, 300.12)
            release = s(f + 0.57 * t, 331.12, 334.68)
            # Come up through the reflected plane. The breeze turns the
            # second line over in place at the instant the ice sets.
            face = 1.0 - roll if name == "claude" else roll
            if face < 0.04:
                continue
            flip = 1.0 - face
            yy = (
                540.0
                + (1.0 - press + release) * 247.0
                + flip * (57.0 if name == "history" else -57.0)
            )
            alpha = s(face, 0.25, 0.81) * s(press, 0.02, 0.72) * (1.0 - s(release, 0.5, 0.87))
            xx = 960.0 - 0.5 * width + dx
            with p.scope(xx, yy, 1.0, 1.0 - 0.6 * flip):
                p.label(letter, 0.0, 0.0, fs, wt, 255, "l", a=alpha)
    mask = p.mask
    if f in (298, 299, 311, 312, 332, 333):
        mask = cv.GaussianBlur(mask, (1, 13), 0, sigmaY=2.2)
    halo = cv.addWeighted(blur(mask, 21), 0.89, blur(mask, 54), 1.08, 0)
    bevel = cv.distanceTransform(np.uint8(mask > 102), cv.DIST_L2, 3)
    return np.dstack((mask, halo, pix(blur(bevel, 1.08) * 35.4)))


# A physical mouse gesture has a short squeeze and a little spring on release.
PRE = PchipInterpolator(
    [294, 295, 296, 297, 298], [[2120, 512], [1536, 453], [1033, 377], [828, 313], [786, 288]]
)
POST = PchipInterpolator(
    [325, 326, 327, 328, 329, 330],
    [[1241, 332], [1315, 349], [1455, 397], [1714, 472], [2076, 599], [2545, 683]],
)


def point(f):
    if f < 298:
        return PRE(f)
    if f > 325:
        return POST(f)
    x, y, d = pose(f)
    return np.float32((x + 0.10 * d, y + 0.116 * d))


def pointer(f, im):
    if f >= 330:
        return im
    p = Plate(im)
    # The head stays on the grip point. The tip compresses on contact.
    shape = [
        (0.0, 0.0),
        (0.085, 1.05),
        (0.351, 0.792),
        (0.633, 1.323),
        (0.878, 1.196),
        (0.59, 0.672),
        (0.968, 0.613),
    ]
    grip = min(s(f, 296.5, 298.0), 1.0 - s(f, 324.5, 326.0))
    size = 87.0 - 14.0 * grip - 13.0 * np.exp(-abs(f - 298) * 1.76)
    x0 = point(f)[0]
    x1 = point(f - 0.52)[0]
    turn = np.clip((x0 - x1) * 0.067, -12.0, 12.0)
    # Flash two tight pressure rings at mouse-down and mouse-up.
    for beat in (298.0, 325.0):
        if beat <= f < beat + 4.0:
            x, y = point(beat)
            frac = (f - beat + 1.0) / 5.0
            p.disc(x, y, 27.0 + 146.0 * frac, 255, (1.0 - frac) * 0.83, 5.0 - 3.0 * frac)
    for delay, alpha in ((0.42, 0.09), (0.22, 0.15), (0.0, 1.0)):
        x, y = point(f - delay)
        if delay and abs(x - x0) < 8.0:
            continue
        coords = np.float32(shape) * size
        with p.scope(x, y, ang=-6.0 - turn):
            p.path(coords + [0.0, 4.0], 0, 18, 0.4 * alpha, True, soft=8)
            p.path(coords, 8, 10, alpha, True)
            p.path(coords, 252, 0, alpha, True)
    return p.img


@cache(1)
def snowfield():
    rng = np.random.default_rng(9541)
    return rng.random((6, 14809), dtype="f")


def weather(f, im):
    snow = s(f, 305.6, 311.2) * (1.0 - s(f, 316.3, 321.3))
    if snow < 0.001:
        return im
    a, b, c, d, e, g = snowfield()
    z = 1.0 / (1.05 - 0.96 * c**2.5)

    def flakes(t):
        dt = t - 311.0
        sway = 2.7 * np.sin(a * 143.0 - dt * 0.36) + 1.4 * np.sin(g * 36.0 + dt * 0.57)
        x = 2380.0 * a - 273.0 + (sway + dt * (6.1 + 3.0 * e)) * z
        y = 1570.0 * b - 204.0 + dt * (3.3 + 6.6 * d) * z
        return np.column_stack((x, y))

    power = (0.114 + 0.805 * g**4) * snow
    dye = np.float32([0.827, 0.972, 1.0]) * power[:, None]
    radius = 0.16 + (d * 0.27 + 0.42) * z
    frost = streaks(flakes(f - 0.24), flakes(f), dye, radius)
    # A darker penumbra makes near flakes visible even over the white type.
    shade = cv.warpAffine(frost, np.float32([[1, 0, 3.6], [0, 1, 5.4]]), (W, H))
    field = cv.addWeighted(im, 1.0, blur(shade, 2.45), -0.235, 0.0)
    return cv.add(field, bloom(frost, 3, 0.34, 12))


def sequence(f):
    scene = landscape(f, titles=True)
    im = pointer(f, weather(f, scene))
    return finish(im, f, 0.047, 0.155, 0.77, 0.49)
