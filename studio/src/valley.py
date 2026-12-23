"""Fly down through the P. A travelling hinge turns each tab into the
material on its reverse side, unlocking the actual alpine mesh for Gemini."""

from functools import lru_cache as cache
from math import sin, pi
import cv2 as cv
import numpy as np
from base import W, H, fit, pix, grid, s, unit, bloom
from studio import context, faces, Target, upload
from panes import browser_atlas, shader
from worlds import blend, dye, fbm, sm
from alpine import terrain, ripples, setup as ridges, lake
from supernova import atmosphere


@cache(1)
def setup():
    ctx = context()
    crags = terrain()
    cols = crags.shape[1]
    # Continue the water mesh from the shore to just below the camera.
    sea = np.zeros((47, cols, 7), "f")
    z = np.geomspace(0.04, 1.09, 48)[:-1, None]
    sea[:, :, 2] = z
    sea[:, :, 0] = crags[0, :, 0] / crags[0, :, 2] * (z + 0.249 * sm(1.09, 0.24, z))
    sea[:, :, 1] = -0.11
    sea[:, :, 4] = 1
    data = np.vstack((sea, crags))
    # One shared edge vertex per adjacent row inside each island. The duplicated
    # edge between islands lets them pivot independently in three dimensions.
    groups = []
    ix = []
    first = 0
    stops = [0, 20, 29, 35, 40, 47, 63, 79, 98, 118, 141, 169, 203, 246, 298]
    rng = np.random.default_rng(744)
    for j, (r, c) in enumerate(zip(stops, stops[1:])):
        near = 1.0 - j / (len(stops) - 2)
        nc = int(np.interp(j, [0, 3, 7, 10, 13], [6, 7, 8, 11, 13]))
        breaks = np.round(np.linspace(0, 1000, nc + 1)).astype(int)
        for i, (l, h) in enumerate(zip(breaks, breaks[1:])):
            m = data[r : c + 1, l : h + 1]
            y, x = m.shape[:2]
            uv = np.stack(np.meshgrid(np.linspace(0, 1, x), np.linspace(1, 0, y)), axis=-1)
            lo, hi = m[0, 0, 2], m[-1, 0, 2]
            x0 = (m[0, 0, 0] + m[-1, 0, 0]) / 2
            x1 = (m[0, -1, 0] + m[-1, -1, 0]) / 2
            bounds = [(x0 + x1) / 2, (lo + hi) / 2, x1 - x0, hi - lo]
            edge = abs((x0 + x1) / (lo + hi))
            phase = (
                222.7
                + near * 13.4
                + edge * 1.9
                + 1.14 * sin(0.74 * i + j * 0.24)
                + rng.uniform(-0.31, 0.31)
            )
            spin = rng.uniform(-1, 1)
            variation = [phase, spin, rng.uniform(-0.86, 0.86), rng.integers(16)]
            other = np.broadcast_to([*bounds, *variation], (y, x, 8))
            groups.append(np.dstack((m, uv, other)).reshape(-1, 17).astype("f"))
            ix.append(first + faces(x, y))
            first += x * y
    material = ctx.program(vertex_shader=shader("fold.vert"), fragment_shader=shader("fold.frag"))
    buf = ctx.buffer(np.vstack(groups).tobytes())
    inds = ctx.buffer(np.concatenate(ix).astype("i").tobytes())
    vao = ctx.vertex_array(
        material,
        [(buf, "3f 3f 1f 2f 4f 4f", "position", "normal", "ridges", "tex", "tile", "variation")],
        inds,
    )
    waves = upload(pix(np.stack(ripples(), -1) * 52.0 + 128.0))
    sky = ctx.texture((W, H), 3)
    sky.repeat_x = sky.repeat_y = False
    for i, name in enumerate(["web", "field", "mirror", "swell"]):
        material[name].value = i
    return material, vao, Target(2134, 1200), waves, sky


@cache(1)
def cloudfield():
    x, y = grid(1200, 690)
    cloud = fbm(1200, 690, 13, 35, 826, 0.617, 7)
    line = fbm(1200, 690, 8, 9, 38, 0.68, 6)
    return cloud, line


def air(f, horizon):
    night = atmosphere(f)
    if f >= 249:
        return night
    day = 1.0 - s(f, 234, 249)
    x, y = grid(1200, 690)
    dx = x * 960
    dy = (y + 1) * 540 - horizon
    around = (dx**2 + (dy + 117) ** 2) ** 0.5
    glow = np.exp(-around / 380.0)
    height = sm(-595, 53, dy)
    w = sm(-246, -12, dy)
    sky = dye(1.0 - height, "051930") + dye(height, "137ea0")
    sky = blend(sky, np.float32([255, 213, 147]), w * 0.92)
    c, swirl = cloudfield()
    h = cv.remap(
        c,
        ((x + 1) * 600 + (f - 220) * 2.7 + swirl * 6.3).astype("f"),
        ((y + 1) * 345 - (horizon - 600) * 0.65 + swirl * 2.7).astype("f"),
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_REFLECT_101,
    )
    cloud = sm(0.02, 2.4, h) * sm(3.0, -221, dy)
    sky += dye(cloud * (0.61 + height * 0.66), "8ac1cd")
    sky += dye(glow**3 * 1.14, "ffdca3") + dye(glow * 0.14, "78fbff")
    sky += dye((glow**3) * np.exp(-abs(dy + 100) * 0.036), "ffd082")
    # Darkness follows the last row of panels into place.
    return cv.addWeighted(fit(pix(sky)), day, night, 1.0 - day * 0.69, 0)


def lens(f):
    fall = unit(f, 216, 240)
    h = 303 + 347 * s(f, 219, 235)
    camera = (
        0.17 * (1.0 - s(f, 219, 237)) - 0.09,
        0.129 + 1.04 * (1.0 - fall) ** 1.65,
        -0.81 * (1.0 - fall) ** 1.4,
    )
    angle = 0.07 * sin(fall * pi * 2.0) * (1.0 - fall)
    return h, camera, angle


def paint(f):
    h, cam, angle = lens(f)
    env = air(f, h)
    day = 1.0 - s(f, 234, 249)
    sun = day * 0.97
    if f >= 249:
        return lake(f, env)
    # A true mirrored camera lets the near tiles turn into water as they land.
    model, vao, target, waves, sky = setup()
    m, geo, reflect = ridges()
    m["camera"].value = cam
    m["water"].value = -1.0
    m["horizon"].value = h
    m["sun"].value = sun * 0.76
    reflect.start(0, 0, 0, 0)
    geo.render()
    sky.write(env.tobytes())
    for i, t in enumerate((browser_atlas(), sky, reflect.image, waves)):
        t.use(i)
    for k, v in dict(f=float(f), camera=cam, horizon=h, roll=angle, sun=sun).items():
        model[k].value = v
    target.start(0, 0, 0, 0)
    vao.render()
    land = target.read()

    # Subsurface gaps are a night-blue mirror until each tab lands.
    floor = below(f, env, h)
    plate = env.copy()
    plate[int(h) :] = floor[int(h) :]
    im = cv.add(
        land[:, :, :3],
        cv.multiply(plate, cv.cvtColor(255 - land[:, :, 3], cv.COLOR_GRAY2RGB), scale=1.0 / 255),
    )
    if f >= 240:
        u = s(f, 240, 249)
        im = cv.addWeighted(im, 1 - u, lake(f, env), u, 0)
    return bloom(im, 11, 0.17 * day, 161)


def below(f, env, h):
    # Exposed underneath the unfolding landscape. The surface will meet
    # these depth cues in order from the head of the valley to our feet.
    x, y = grid(960, 540)
    v = (y + 1.0) * 540 - h
    dist = np.maximum(16.0, v)
    z = (1170 * 0.62) / dist
    xx = x * z * 0.73 + 0.19
    dx = abs((xx + 0.09) % 0.18 - 0.09)
    dz = abs((z - 0.017 * f + 0.075) % 0.15 - 0.075)
    line = (np.exp(-dx * 310) + np.exp(-dz * 320)) * sm(48.0, 320.0, v)
    u = 960 + x * 960
    v = h - 0.82 * dist
    sky = cv.remap(env, u, v, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT_101)
    surface = pix(
        sky * sm(2.0, -1.0, y)[:, :, None] * 0.32
        + dye(line * 0.22, "76f4f4")
        + np.float32([1, 10, 19])
    )
    return fit(surface)


def construct(f):
    from lettering import embedded

    return embedded(paint(f), f)
