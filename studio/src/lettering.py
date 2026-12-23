"""Freestanding type with an anchored baseline, per-character hinges,
the scene's depth mask, a moving key light and a second view in the water.
"""

from functools import lru_cache as cache
from math import sin, cos
import cv2 as cv
import numpy as np
from base import Plate, TEXT, W, H, s, unit, blur, layout, pix, measure
import alpine
from studio import context, faces, Target, upload, QUAD_VS
from panes import shader

DISTANCE = 3.52


@cache(1)
def setup():
    ctx = context()
    surface = ctx.program(vertex_shader=QUAD_VS, fragment_shader=shader("letters.frag"))
    fs = """#version 330
    in vec3 local;
    out vec4 m;
    uniform vec3 camera;
    void main(){
        if(local.y<0.) discard;
        m=vec4((local.z-camera.z)/12.,0.,0.,1.);
    }"""
    depth = ctx.program(vertex_shader=alpine.VS, fragment_shader=fs)
    xyz = alpine.terrain()[:, :, :3].copy()
    ny, nx = xyz.shape[:2]
    buf = ctx.buffer(xyz.tobytes())
    inds = ctx.buffer(faces(nx, ny).astype("i").tobytes())
    geo = ctx.vertex_array(depth, [(buf, "3f", "position")], inds)
    vao = ctx.vertex_array(surface, [])
    waves = upload(pix(np.stack(alpine.ripples(), -1) * 52.0 + 128.0))
    orig = ctx.texture((W, H), 3)
    mat = ctx.texture((W, H), 2)
    soft = ctx.texture((W, H), 1)
    terr = Target()
    for i, name in enumerate(["original", "heightmap", "surface", "depths", "waves"]):
        surface[name].value = i
    return depth, geo, terr, surface, vao, orig, mat, soft, waves, Target(W, H, 3)


def pose(f):
    if f < 258:
        from valley import lens

        h, cam, angle = lens(f)
    else:
        t = unit(f, 258, 295)
        cam = (-0.09 + 0.22 * t, 0.129 + 0.054 * t, 0.49 * t)
        h, angle = alpine.lens(f), 0.0
    # Push out from behind the nearer ridge, then stay in front for the read.
    target = 2.04 + 1.6 * (1.0 - s(f, 222.36, 228.1)) + 1.33 * s(f, 259.0, 265.0)
    z = target - cam[2]
    base = h + 1170.0 * cam[1] / z
    scale = (DISTANCE / (DISTANCE - cam[2])) * (0.972 + 0.029 * s(f, 225, 233))
    lift = s(f, 224, 234)
    y = h + 1170.0 * cam[1] / (DISTANCE - cam[2]) - (95.0 + 78.0 * (1.0 - lift)) * scale
    y += 27.0 * s(f, 237.0, 246.0) * (1.0 - s(f, 259, 264))
    x = 960 - (cam[0] + 0.09) * 1170.0 / z - 45.0 * s(f, 260, 271)
    return h, cam, angle, z, base, x, y, scale


def glyphs(p, f, name, x0, y0, scale, ang):
    text = TEXT[name]
    fs = {"planet": 138.0, "gemini": 142.0, "sky": 132.0}[name]
    wt = {"planet": 605, "gemini": 590, "sky": 607}[name]
    tr = -0.026 * fs
    w, places = layout(text, fs, wt, tr)
    turn = 1.0 - s(f, 222.0, 233.0)
    yaw = 0.14 * turn - 0.086 * s(f, 244.0, 259.0)
    if name == "sky":
        yaw = 0.099 - 0.114 * s(f, 269.0, 287.0)
    for j, (c, start) in enumerate(zip(text, places)):
        if c == " ":
            continue
        advance = measure(c, fs, wt)
        relative = (start + advance * 0.5) / w
        u = relative - 0.5
        raw = start + advance * 0.5 - 0.5 * w
        layer = 1.0 / (1.0 + raw / 1630.0 * sin(yaw))
        size = scale * layer
        X = x0 + raw * size * cos(yaw)
        Y = y0 - (X - 960.0) * ang + (layer - 1.0) * 76.0
        tilt = 0.0
        amount = 1.0
        roll = 0.0
        if name == "planet":
            # Hinges tip toward camera from the aluminium tabs then settle
            # upright in order from the centre of the waterline outwards.
            drag = abs(u) * 2.65 + relative * 0.86
            t = s(f, 222.92 + drag, 226.98 + drag)
            leave = s(f, 240.55 + 1.81 * relative, 243.14 + 1.81 * relative)
            tilt = 1.42 * (1.0 - t) + 1.55 * leave
            Y += (1.0 - t) * 137.0 - 35.0 * leave
            amount = t**0.69 * (1.0 - leave**1.35)
            roll = (1.0 - t) * u * 24.0
        elif name == "gemini":
            intro = s(f, 242.29 + 1.68 * relative, 245.12 + 1.68 * relative)
            release = s(f, 255.06 + 1.47 * relative, 258.45 + 1.47 * relative)
            tilt = -1.42 * (1.0 - intro) - release * 1.14
            Y += (1.0 - intro) * 58.0 - 149.0 * release
            X += (1404.0 - X) * release**1.79
            size *= 1.0 - 0.68 * release
            amount = intro * (1.0 - release) ** 1.17
            roll = -release * 39.0
        else:
            intro = s(f, 264.15 + 1.95 * relative, 267.30 + 2.25 * relative)
            leave = s(f, 289.83 + 1.73 * relative, 293.03 + 1.38 * relative)
            Y += (1.0 - intro) * 86.0 + 127.0 * leave
            tilt = 1.04 * (1.0 - intro) - 1.31 * leave
            amount = intro * (1.0 - leave)
            # The shock physically moves the text for a couple of frames.
            if f >= 276:
                shock = f - 276.0 - 2.0 * abs(relative - 0.36)
                if shock >= 0.0:
                    kick = np.exp(-shock * 0.51) * sin(0.28 + 1.19 * shock)
                    size *= 1.0 + 0.079 * kick
                    Y += 13.0 * kick
                    X += (X - 772) * kick * 0.04
        if amount < 0.001:
            continue
        with p.scope(X, Y, size * cos(yaw), size * max(0.022, cos(tilt)), ang=roll - 57.296 * ang):
            p.label(c, 0, 0, fs, wt, 255, "c", a=amount)


def embedded(im, f, light=None):
    if not (223 <= f < 260 or 265 <= f < 295):
        return im
    if light is None:
        light = (960, 300, 1.0)
    h, cam, angle, z, level, x, y, scale = pose(f)
    p = Plate(None)
    if f <= 245:
        glyphs(p, f, "planet", x, y, scale, angle)
    if 242 <= f < 260:
        glyphs(p, f, "gemini", x, y, scale, angle)
    if f >= 265:
        glyphs(p, f, "sky", x, y, scale, angle)
    mask = p.mask
    if f in (224, 225, 226, 242, 243, 244, 245, 257, 258, 259, 266, 267, 292, 293):
        mask = cv.GaussianBlur(mask, (3, 19), 0.5, sigmaY=2.1)
    depth, geo, terr, prog, vao, orig, mat, soft, waves, dest = setup()
    # Actual depth of the banks between the camera and our letters.
    depth["water"].value = 1.0
    depth["horizon"].value = h
    depth["camera"].value = cam
    terr.start(0, 0, 0, 0)
    geo.render()
    orig.write(im.tobytes())
    shade = cv.addWeighted(blur(mask, 32), 1.01, blur(mask, 14), 0.74, 0.0)
    mat.write(np.stack((mask, shade), -1).tobytes())
    soft.write(blur(mask, 44).tobytes())
    for i, t in enumerate((orig, mat, soft, terr.image, waves)):
        t.use(i)
    for k, v in dict(
        time=float(f),
        level=level,
        light=light,
        upper=y,
        distanceZ=z,
        horizon=h,
        amber=1.0 - s(f, 236, 245),
        birth=s(f, 224, 230),
        wetness=s(f, 228, 235),
        exposure=alpine.exposure(f),
    ).items():
        if k in prog:
            prog[k].value = v
    dest.start(0, 0, 0, 0)
    vao.render(vertices=3)
    return dest.read()
