"""A second camera on the lake, from a survey altitude to the seat of a kayak."""

from functools import lru_cache as cache
from math import cos, sin, tan
from pathlib import Path

import cv2 as cv
import moderngl as gl
import numpy as np
from scipy.interpolate import PchipInterpolator

from alpine import terrain
from base import TEXT, H, Plate, W, blur, pix, s
from locator_deck import artwork
from studio import QUAD_VS, Target, context, faces, upload
from worlds import fbm, sm

SHADERS = Path(__file__).with_name("shaders")
X0, Z0, SPAN = -9.0, -8.0, 19.0


def curve(pairs):
    x, y = zip(*pairs)
    return PchipInterpolator(np.float32(x), np.float32(y))


# Yaw brings the long axis of the reservoir across the frame. The camera then
# turns into the boat's heading, decelerating just above the cockpit.
yaw = curve(
    [
        (336, 0),
        (338, 0.02),
        (340, 0.27),
        (342, 0.98),
        (345, 1.33),
        (352, 1.46),
        (359, 1.65),
        (363, 1.71),
        (366, 1.18),
        (368, 0.36),
        (370, 0.025),
        (372, 0),
        (375, -0.016),
        (380, 0.006),
    ]
)
pitch = curve(
    [
        (336, -0.096),
        (337, -0.023),
        (338, 0.131),
        (339, 0.36),
        (340, 0.73),
        (342, 1.146),
        (345, 1.259),
        (353, 1.311),
        (361, 1.239),
        (366, 1.295),
        (368, 1.171),
        (369, 1.065),
        (370, 0.873),
        (371, 0.455),
        (372, 0.037),
        (373, -0.078),
        (376, -0.044),
        (380, -0.075),
    ]
)
altitude = curve(
    [
        (336, 0.206),
        (337, 0.236),
        (338, 0.309),
        (339, 0.523),
        (340, 1.32),
        (341, 2.71),
        (342, 4.12),
        (343, 5.26),
        (345, 5.82),
        (348, 5.93),
        (354, 5.04),
        (357, 4.42),
        (361, 3.49),
        (363, 2.73),
        (364, 2.14),
        (365, 1.49),
        (366, 0.956),
        (367, 0.586),
        (368, 0.351),
        (369, 0.198),
        (370, 0.109),
        (371, 0.055),
        (372, 0.034),
        (374, 0.039),
        (377, 0.037),
        (380, 0.039),
    ]
)
roll = curve(
    [
        (336, 0),
        (338, -0.01),
        (341, -0.145),
        (344, -0.084),
        (349, -0.018),
        (354, 0.055),
        (359, 0.014),
        (364, -0.043),
        (368, 0.176),
        (370, 0.105),
        (372, -0.042),
        (375, 0.029),
        (380, -0.008),
    ]
)
focal = curve(
    [
        (336, 1170),
        (340, 1090),
        (344, 1300),
        (356, 1380),
        (361, 1290),
        (365, 1150),
        (371, 936),
        (374, 1070),
        (380, 1140),
    ]
)


class Camera:
    def __init__(self, f):
        self.f = f
        q, p, r = map(float, [yaw(f), pitch(f), roll(f)])
        top, lens = map(float, [altitude(f), focal(f)])
        heading = np.float32([sin(q), cos(q)])
        right = np.float32([cos(q), 0, -sin(q)])
        up = np.float32([sin(q) * sin(p), cos(p), cos(q) * sin(p)])
        forward = np.float32([sin(q) * cos(p), -sin(p), cos(q) * cos(p)])
        self.right = right * cos(r) + up * sin(r)
        self.up = up * cos(r) - right * sin(r)
        self.look = forward
        self.lens = lens
        self.boat = np.float32([0.019, 0, 0.786 + (f - 367) * 0.0073])
        aim = self.boat[[0, 2]].copy()
        aim += np.float32([-0.21, 0.46]) * (1 - s(f, 345, 357))
        eye_offset = top / tan(max(0.34, p))
        eye_offset += (0.009 - eye_offset) * s(f, 369.65, 372.3)
        orbit = aim - heading * eye_offset
        j = s(f, 338, 342.5)
        x, z = (1 - j) * np.float32([-0.06, 0.767]) + orbit * j
        self.eye = np.float32([x, top, z])
        self.maps = s(f, 337.9, 343.2) * (1 - s(f, 366.2, 370.0))

    def project(self, world):
        v = np.asarray(world, "f") - self.eye
        depth = np.maximum(0.00001, v @ self.look)
        return np.stack(
            (960 + self.lens * (v @ self.right) / depth, 540 - self.lens * (v @ self.up) / depth),
            -1,
        )

    def bind(self, program, mirror):
        for name, value in {
            "eye": tuple(self.eye),
            "right": tuple(self.right),
            "up": tuple(self.up),
            "look": tuple(self.look),
            "fl": self.lens,
            "mirror": -1.0 if mirror else 1.0,
            "boat": tuple(self.boat),
            "time": float(self.f - 337),
            "chart": self.maps,
        }.items():
            if name in program:
                program[name].value = value


def basin(size):
    # The original mesh spans the forward viewing frustum. Extend it around
    # the camera for the pull-out using the same shoreline at the join.
    z = np.linspace(Z0, Z0 + SPAN, size, dtype="f")[:, None]
    x = np.linspace(X0, X0 + SPAN, size, dtype="f")[None, :]
    a = fbm(size, size, 12, 14, 315, 0.55)
    b = fbm(size, size, 16, 18, 507, 0.59)
    ribs = fbm(size, size, 29, 22, 126, 0.57)
    side = x - 0.24 * np.cos(z * 1.6) + 0.21 * np.sin(0.68 * z) + 0.25 * a + 0.13 * b
    outer = np.hypot(side, 0.331 * (z - 0.85)) - 1.07
    d = outer + 0.154 * b + 0.06 * ribs
    mountains = np.clip(d * 0.48 + 0.11 * a, -0.12, 0.87)
    mountains *= 0.79 + 0.51 * (1.0 - abs(0.79 * b + 0.22 * ribs))
    mountains += 0.092 * a + 0.08 * b + 0.042 * ribs
    # A deep trough with a luminous littoral shelf, small inlets and tarns.
    h = np.maximum(mountains, outer * 0.089 + 0.059 * b)
    h = np.minimum(h, 0.37 * d)
    h += (0.031 * ribs + 0.047 * a + 0.079 * d) * sm(-0.01, 0.85, d)
    h = np.maximum(h, -0.36)
    river = np.abs(x - 0.21 * a + 0.36 * b + 0.11 * ribs - 1.13)
    h = np.minimum(h, 0.39 * river + 0.18 * abs(ribs) + 0.04 * b + 0.07)
    h = h + 0.05 * ribs * sm(0.1, 0.41, h)
    # Match the exact frustum coordinates, including its non-linear depth axis.
    data = terrain()
    height = data[:, :, 1].copy()
    ny, nx = height.shape
    px = 0.5 * (1 + x / np.maximum(z, 1.09) / 0.99) * (nx - 1)
    py = ((np.maximum(z - 1.09, 0) / 9.54) ** (1 / 1.37)) * (ny - 1)
    old = cv.remap(
        height, px, np.broadcast_to(py, px.shape), cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT_101
    )
    native = sm(1.035, 0.842, abs(x / np.maximum(z, 1.09))) * sm(1.08, 1.43, z)
    h += native * (old - h)
    return h, ribs


def height_texture(raw):
    size = len(raw)
    t = context().texture((size, size), 1, raw.astype("f2").tobytes(), dtype="f2")
    t.repeat_x = t.repeat_y = False
    t.build_mipmaps()
    return t


def survey():
    size = 1729
    h, ribs = basin(size)
    # Relief, long cast shadows and ambient occlusion baked in map space.
    dr = SPAN / (size - 1)
    d, x = np.gradient(h, dr)
    ny = 1 / np.sqrt(1 + d * d + x * x)
    slope = np.clip((0.46 + 0.74 * d + 0.58 * x) * ny, 0, 1)
    dusk = np.maximum(0, (0.19 - 0.85 * d + 0.45 * x) * ny)
    shadow = np.zeros_like(h)
    occlusion = np.zeros_like(h)
    for k in (3, 9, 25, 55):
        rounded = blur(h, k)
        shade = np.roll(rounded, (k * 2, k * 2), axis=(0, 1))
        shadow = np.maximum(shadow, (shade - h) / (dr * k * 2.82))
        occlusion = np.maximum(occlusion, (rounded - h) / (dr * k))
    relief = np.stack(
        (
            slope * (0.32 + 0.68 * np.exp(-shadow * 1.8)),
            np.exp(-occlusion * 1.67),
            dusk,
            0.46 + 0.24 * ribs,
        ),
        -1,
    )
    atlas = upload(pix(255 * relief), wrap=False)
    high = height_texture(h)
    # The denser height field also supplies the contour chart in the shader.
    positions = h[::2, ::2].copy()
    n = len(positions)
    u, v = np.meshgrid(*[np.linspace(0, 1, n, dtype="f")] * 2)
    vertices = np.stack((X0 + SPAN * u, positions, Z0 + SPAN * v, u, v), -1)
    return atlas, high, vertices, faces(n, n), positions


def hull():
    angle, length = np.meshgrid(
        np.linspace(0, np.pi * 2, 51, dtype="f"), np.linspace(-1, 1, 171, dtype="f")
    )
    taper = np.maximum(0.00004, 1 - abs(length) ** 1.29) ** 0.68
    x = np.sin(angle) * 0.0167 * taper
    y = -0.0009 + 0.0085 * np.cos(angle) * (0.59 + 0.41 * taper) + 0.0045 * length**4
    z = 0.127 * length
    vertices = np.stack((x, y, z, np.sin(angle), length), -1)
    return vertices, faces(vertices.shape[1], vertices.shape[0])


def weather():
    n = 640
    noise = np.stack(
        [
            fbm(n, n, k, k, i, r)
            for k, i, r in ((6, 625, 0.55), (12, 157, 0.59), (39, 219, 0.54), (4, 850, 0.63))
        ],
        -1,
    )
    a = pix(123 + noise * 50)
    a = np.concatenate((a, a[:, ::-1]), axis=1)
    return upload(np.concatenate((a, a[::-1]), axis=0))


def material():
    # Keep a sharp silhouette, soft edge and wide, refracted spill in the
    # channels of one atlas. Type enters the same depth pass as the coast.
    tiles = []
    for j in ("mark", "xai", "inside"):
        plate = Plate(None, 2048, 512)
        if j == "mark":
            plate.icon("xai", 1024, 256, 443, 255)
        else:
            plate.fitlabel(
                TEXT[j],
                1024,
                236,
                1900,
                624 if j == "xai" else 590,
                255,
                -0.017 if j == "xai" else -0.026,
            )
        m = plate.mask
        tiles.append(np.dstack((m, blur(m, 5), blur(m, 29))))
    return upload(np.vstack(tiles), wrap=False)


@cache(1)
def setup():
    ctx = context()
    common = (SHADERS / "locator.glsl").read_text()
    vs = (
        common.replace("#version 330", "#version 330\n#define VERTEX")
        + (SHADERS / "locator.vert").read_text()
    )
    atlas, high, vertices, indices, height = survey()
    noise = weather()
    programs = {}
    for kind in ("land", "water", "boat"):
        shader = ctx.program(
            vertex_shader=QUAD_VS if kind == "water" else vs,
            fragment_shader=common
            + (SHADERS / "locator_ink.glsl").read_text()
            + (SHADERS / f"locator_{kind}.frag").read_text(),
        )
        for unit, name in enumerate(
            ("relief", "elevation", "weather", "deck", "letters", "reflection")
        ):
            if name in shader:
                shader[name].value = unit
        if kind == "water":
            vao = ctx.vertex_array(shader, [])
        else:
            p, ix = hull() if kind == "boat" else (vertices, indices)
            vb = ctx.buffer(p.tobytes())
            ib = ctx.buffer(ix.astype("i").tobytes())
            vao = ctx.vertex_array(shader, [(vb, "3f 2f", "position", "param")], ib)
            shader["isBoat"].value = kind == "boat"
        programs[kind] = shader, vao
    return (
        (atlas, high, noise, upload(artwork(), wrap=False), material()),
        programs,
        height,
        Target(1440, 810, 3),
        Target(W, H, 3),
    )


def picture(cam):
    textures, programs, _, mirror, final = setup()
    ctx = context()
    for unit, texture in enumerate(textures):
        texture.use(unit)
    # Reproject the sky and mountains across the water. From high above the
    # reservoir only the bathymetric chart is visible, so skip that pass.
    passes = (False,) if cam.maps >= 0.999 else (True, False)
    for flip in passes:
        tar = mirror if flip else final
        (textures[0] if flip else mirror.image).use(5)
        tar.start(0, 0, 0, 0)
        ctx.disable(gl.DEPTH_TEST)
        sky, disk = programs["water"]
        cam.bind(sky, flip)
        disk.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        # The sonar return picks out the hull at the moment of lock.
        for obj in ["land"] if flip or cam.f < 355 else ["land", "boat"]:
            if obj == "land" and 367 <= cam.f < 370:
                continue
            prog, vao = programs[obj]
            cam.bind(prog, flip)
            vao.render()
    return final.read()
