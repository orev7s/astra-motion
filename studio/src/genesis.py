"""An editor's view of GPT-7. The 'day.' grid expands to browser windows.
Their placement follows the type outlines. We dolly through the P counter.
"""

from functools import lru_cache as cache
from math import sin, pi
import cv2 as cv
import numpy as np
from scipy.interpolate import PchipInterpolator
from base import Plate, TEXT, finish, pix, s, grid, W, H, tracker
from matrix import matrixword, blockword
from panes import browser_atlas, shader
from studio import context, Target, axes
from worlds import sm

NROW = 12
F = 2220.0
FOCUS = np.float32([-266.0, -80.0])
WINDOW = np.ones(2, dtype="f")
CORNERS = np.float32([[-1, -1], [1, -1], [-1, 1], [1, 1]]) * 0.5
# Easing the path in log magnification keeps the last step continuous at 24fps.
DIST = PchipInterpolator(
    [202, 205, 208, 211, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223],
    [2460, 2290, 2330, 2350, 2330, 2260, 2070, 1730, 1300, 875, 552, 302, 163, 76, 15],
)


@cache(1)
def layout():
    # Resample the actual outline. Long runs become two or more live tabs.
    mask = blockword(TEXT["openai"], 500, 819, "sans", 1850, 587)[:, :, 0]
    rng = np.random.default_rng(42)
    coords = []
    for j in range(NROW):
        y = 534 + 587 * ((j + 0.5) / NROW - 0.5)
        step = np.diff((mask[int(y)] > 128).astype("i"))
        for l, r in zip(np.flatnonzero(step == 1), np.flatnonzero(step == -1)):
            span = r - l
            nt = max(1, int(round(span / 79.0 + rng.uniform(-0.17, 0.23))))
            if nt == 1 and span > 103 and j % 4 == 1:
                nt = 2
            ratios = rng.uniform(0.8, 1.21, nt)
            breaks = np.r_[l, l + np.cumsum(ratios / ratios.sum()) * span]
            for a, b in zip(breaks, breaks[1:]):
                coords.append(
                    ((a + b) * 0.5 - 960, y - 540, max(1.0, b - a - 3.05), 587 / NROW - 3.1)
                )
    arr = np.array(coords, "f")
    count = len(arr)
    # Continuity at the edit: each browser is born at the location of a day dot.
    rows, cols, _ = matrixword()
    coords = np.stack(((cols - 31) * 30.5, (rows - 17) * 31), axis=1)
    pick = np.linspace(0, len(coords) - 1, count, dtype=int)
    start = coords[np.argsort(coords[:, 0] + 0.31 * coords[:, 1])[pick]]
    start[np.argsort(arr[:, 0] + arr[:, 1] * 0.31)] = start.copy()
    # The P counter lies between the edges of the second and third scan runs.
    kinds = rng.choice([0, 1, 2, 3, 4, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], count)
    drift = rng.uniform(-1, 1, (count, 7)).astype("f")
    return arr, start.astype("f"), kinds, drift


def shot(f):
    focus = s(f, 213, 219.87)
    distance = float(DIST(f))
    anchor = FOCUS * focus
    return distance, anchor


def matrices(rx, ry, rz):
    # Three columns of a local frame for each hinge.
    sx, sy, sz = np.sin([rx, ry, rz])
    cx, cy, cz = np.cos([rx, ry, rz])
    du = np.stack((cy * cz, cy * sz, -sy), axis=-1)
    dv = np.stack((cz * sy * sx - sz * cx, sz * sy * sx + cz * cx, cy * sx), axis=-1)
    return du, dv, np.cross(du, dv)


def positions(f):
    rect, start, kinds, drift = layout()
    x, y, width, height = rect.T
    r0, r1, r2, r3, r4, r5, r6 = drift.T
    delay = 0.51 * r1 + 0.78 * x / 960 + 0.29 * y / 340
    move = sm(201 + delay * 0.35, 206.14 + delay, f)
    open_ = sm(201.25 + delay, 205.63 + delay, f)
    u = 1.0 - s(f, 211, 219.55)
    helix = np.sin(pi * move)
    X = start[:, 0] * (1 - move) + x * move + helix * (r6 * 169.0 - y * 0.46)
    Y = start[:, 1] * (1 - move) + y * move + helix * (r3 * 160.0 + x * 0.25)
    S = np.sin(1.71 * r4 + 0.49 * f)
    Z = -130 * (1.0 - move) + helix * (r2 * 369 + 170)
    # A wave of face-on browsers snaps into the lettering.
    wave = np.exp(-((x / 381.0 - (f - 206.9) * 0.95) ** 2))
    ripple = (
        (9.0 + 27.0 * (1.0 - s(f, 204, 212))) * np.sin(x / 192 + y / 257 - 0.51 * f)
        + r5 * 9
        - 60 * wave
    ) * u
    Z += ripple
    X += u * move * (0.024 * y + 0.2 * S)
    Y += u * move * (4 * np.sin(0.028 * x + f * 0.23) + 1.2 * S)
    rx = 1.38 * r6 * helix + (0.11 * r6 + 0.25 * wave + 0.066 * np.sin(0.37 * f + y * 0.01)) * u
    ry = 2.25 * helix * r4 + (0.10 * r4 - 0.2 * wave + 0.084 * np.cos(0.21 * f + x * 0.004)) * u
    rz = 0.36 * r3 * helix + (0.017 * r3 + 0.005 * S) * u
    # Feed the exact same camera to the P as the surrounding letters.
    pitch = (-12.0 + 1.47 * (f - 202)) * u
    yaw = (-13.5 + 1.70 * (f - 202)) * u
    roll = (-5.0 + 0.613 * (f - 202)) * u - 4.1 * sin(pi * s(f, 213, 222))
    cam = axes(pitch, yaw, roll)
    o = np.column_stack((X, Y, Z))
    o = (o - (*FOCUS, 0)) @ cam.T + (*FOCUS, 0)
    du, dv, dn = matrices(rx, ry, rz)
    du, dv, dn = [a @ cam.T for a in (du, dv, dn)]
    size = np.stack((19.5 + (width - 19.5) * open_, 19.5 + (height - 19.5) * open_), axis=1)
    size += 0.9 * np.sin(move[:, None] * pi) * size * 0.36
    return o, du, dv, dn, size, kinds, open_, r1


@cache(1)
def stage():
    ctx = context()
    program = ctx.program(
        vertex_shader=shader("browser.vert"), fragment_shader=shader("browser.frag")
    )
    count = len(layout()[0])
    layers = 11
    vbo = ctx.buffer(reserve=count * 4 * layers * 14 * 4)
    indices = 4 * np.arange(count * layers, dtype="i")[:, None] + np.int32([0, 1, 2, 2, 1, 3])
    ibo = ctx.buffer(indices.tobytes())
    vao = ctx.vertex_array(
        program, [(vbo, "3f 3f 3f 3f 2f", "position", "uvw", "normal", "shade", "extent")], ibo
    )
    return program, vbo, vao, Target(2304, 1296)


def title(f):
    prog, vbo, vao, tar = stage()
    distance, anchor = shot(f)
    prog["lens"].value = F
    prog["distanceZ"].value = distance
    prog["anchor"].value = tuple(anchor)
    prog["time"].value = f - 201
    o, du, dv, dn, wh, kinds, lock, seed = positions(f)
    quad = CORNERS * wh[:, None]
    front = o[:, None] + quad[:, :, 0, None] * du[:, None] + quad[:, :, 1, None] * dv[:, None]
    layers = []
    # Fine stacked edges, visible in profile and during the push.
    depth = s(f, 202, 206.9)
    for k in range(11 if depth else 1):
        a = k / 10
        q = a * depth
        pos = front - q * dn[:, None] * (26.0 + 7.0 * seed[:, None, None])
        pos[:, :, 0] -= q * (5.1 + 15.0 * (1.0 - s(f, 207, 218.8)))
        pos[:, :, 1] += q * (9.6 + 21.0 * (1.0 - s(f, 209, 220)))
        pos[:, :, 2] -= q * (78 + 24 * sin(0.47 * f))
        fields = np.empty((len(o), 4, 14), "f")
        fields[:, :, :3] = pos
        fields[:, :, 3:5] = CORNERS + 0.5
        fields[:, :, 5] = kinds[:, None]
        fields[:, :, 6:9] = dn[:, None]
        fields[:, :, 9:12] = np.column_stack((seed * 10.0, np.full(len(o), k), lock))[:, None]
        fields[:, :, 12:14] = wh[:, None]
        layers.append(fields)
    vbo.write(np.array(layers, "f").tobytes())
    tar.start(0, 0, 0, 0)
    browser_atlas().use(0)
    vao.render(vertices=6 * len(o) * len(layers))
    return tar.read()


def through(f):
    # The counter is a physical opening. The target previews only inside it.
    d, anchor = shot(f)
    center = FOCUS - anchor
    k = F / d
    x, y = center * k + np.float32([960, 540])
    return x, y, k


def field(f):
    from valley import construct

    return construct(f)


@cache(1)
def glimpse():
    return field(220)


def plates(f):
    front = title(f)
    fg = front[:, :, :3]
    alpha = front[:, :, 3]
    x, y, k = through(f)
    if f < 211:
        return fg.copy()
    # Layered vignettes are the aperture matte, not a cut between shots.
    # A portion of the moving valley is visible *through* the type in advance.
    if f < 222:
        X, Y = grid()
        dx = ((X + 1) * 960 - x) / k
        dy = ((Y + 1) * 540 - y) / k
        q = s(f, 218.3, 222)
        mask = (
            sm(92.0, 53.0, abs(dx) / WINDOW[0])
            * sm(96.0, 57.0, abs(dy) / WINDOW[1])
            * s(f, 211.45, 216)
        )
        mask = np.maximum(mask, sm(125.0, 83.0, np.hypot(dx, dy)) * q)
        under = glimpse() if f < 220 else field(f)
        scale = min(1.0, 0.045 + 0.167 * k * max(1.0, WINDOW[1], WINDOW[0] * 0.59))
        if f < 220:
            under = cv.warpAffine(
                under,
                np.float32([[scale, 0, x - scale * 960], [0, scale, y - scale * 540]]),
                (W, H),
                flags=cv.INTER_CUBIC,
                borderMode=cv.BORDER_REFLECT_101,
            )
        m = cv.multiply(mask, 1.0 - alpha.astype("f") / 255)
        im = cv.add(fg, cv.multiply(under, cv.cvtColor(m, cv.COLOR_GRAY2RGB), dtype=cv.CV_8U))
    else:
        under = field(f)
        im = cv.add(
            fg, cv.multiply(under, cv.cvtColor(255 - alpha, cv.COLOR_GRAY2RGB), scale=1 / 255.0)
        )
    return im


def genesis(f):
    if f < 223:
        im = plates(f)
        if 202 <= f <= 205 or 216 <= f <= 222:
            # Add the moving glass without smearing the view down the centre.
            # Sample visibility as well as color, or moving tabs leave
            # replicas hanging in midair in the middle of the camera push.
            span = 0.164 if f <= 205 else 0.132
            color = np.zeros((H, W, 3), "f")
            opacity = np.zeros((H, W), "f")
            for d in np.linspace(-span, span, 9):
                a = title(f + d)
                color += a[:, :, :3]
                opacity += a[:, :, 3]
            alpha = 0.73 / 9
            im = pix(im * (1.0 - opacity[:, :, None] * (alpha / 255.0)) + color * alpha)
        p = Plate(im)
        if f < 213:
            # A tracker migrates from the matrix of dots to the P.
            x, y, k = through(f)
            alpha = s(f, 203, 205) * (1.0 - s(f, 210.7, 213.33))
            w = 48 + (1 - s(f, 203, 211)) * 89
            tracker(
                p,
                x - w,
                y - w,
                2 * w,
                2 * w,
                f"x: {int(x)}  y: {int(y)}",
                "9cb5b8",
                0.73 * alpha,
                "37ffc4",
                True,
                18,
                1.55,
            )
            p.disc(x, y, 4.2, "33ecb0", alpha)
        im = p.img
    else:
        im = field(f)
    return finish(im, f, 0.043, 0.088, 0.78, 0.46, 1 if 216 <= f <= 223 else 0)
