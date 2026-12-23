"""The map takes over the valley, locks one coordinate and drops us into its point of view."""

from functools import lru_cache as cache
from math import atan2, degrees

import cv2 as cv
import numpy as np

from base import (
    TEXT,
    H,
    Plate,
    W,
    bloom,
    finish,
    measure,
    mosaic,
    pix,
    s,
    tracker,
)
from locator import SPAN, X0, Z0, Camera, picture, setup
from studio import streaks
from worlds import sm

EMBER = "ff572e"


@cache(1)
def summits():
    # Anchor the spot elevations to actual local maxima on the relief field.
    h = setup()[2]
    n = len(h)
    y, x = np.nonzero((cv.dilate(h, np.ones((25, 25), "uint8")) == h) & (h > 0.17))
    world = np.column_stack((x * SPAN / (n - 1) + X0, h[y, x], y * SPAN / (n - 1) + Z0)).astype("f")
    uv = Camera(349).project(world)
    pins = []
    for pos in [
        (252, 180),
        (661, 118),
        (1379, 176),
        (1687, 816),
        (1256, 952),
        (531, 901),
        (104, 583),
    ]:
        k = np.argmin(np.sum((uv - np.array(pos)) ** 2, 1))
        pins.append(world[k])
    return np.array(pins)


def chart_marks(p, cam):
    f = cam.f
    a = s(f, 341, 344) * (1.0 - s(f, 363, 366))
    if a < 0.02:
        return
    points = summits()
    for (x, y), (_, height, _) in zip(cam.project(points), points):
        alpha = a * s(min(x - 46, W - 46 - x, y, H - y), 21, 89)
        alpha *= s(max(abs(x - 960) / 2.0, abs(y - 539)), 130, 215)
        alpha *= s(np.hypot(x - 1737, y - 151), 118.0, 204.0)
        if alpha < 0.01:
            continue
        label = f"{int(1220 + height * 674)} m"
        with p.scope(x, y):
            vertices = [[0, -9], [-10, 9], [10, 9]]
            p.path(vertices, "010b16", 6, 0.61 * alpha, True, soft=4)
            p.path(vertices, 252, 2.4, 0.95 * alpha, True)
            p.label(label, 0, -34, 23, 560, 5, k="mono", a=alpha, soft=5, st=4)
            p.label(label, 0, -34, 23, 574, 248, k="mono", a=alpha)
    # A rotating compass and metric scale belong to the same map projection.
    x, y = 1737, 151
    origin = cam.project(cam.boat)
    u, v = cam.project(cam.boat + np.float32([0, 0, 0.2])) - origin
    angle = degrees(atan2(u, -v))
    with p.scope(x, y):
        p.disc(0, 0, 66, "07121e", 0.82 * a, soft=27)
        with p.scope(ang=angle):
            p.path([(0, -44), (-17, 41), (0, 26), (17, 41)], 255, 0, a, True)
            p.path([(0, -44), (0, 26), (17, 41)], "f85732", 0, a, True)
            with p.scope(0, -64, ang=-angle):
                p.label("N", 0, 0, 24, 671, 255, a=a)
    meters = 100 if f > 359 else 200
    width = np.hypot(u, v) * meters / (674 * 0.2)
    with p.scope(116, 959):
        p.rect(-15, -58, width + 30, 80, "001020", a=0.74 * a, soft=24)
        p.label(f"{meters} m", 1, -30, 24, 560, 255, k="mono", align="l", a=a)
        p.line(0, 0, width, 0, 255, 3, a)
        for t in (0, 0.5, 1.0):
            p.line(width * t, 0, width * t, -10, 255, 2.4, a)


def marker(p, cam):
    f = cam.f
    alpha = s(f, 352.1, 354.3) * (1.0 - s(f, 368.2, 370.3))
    if alpha < 0.01:
        return
    center = cam.project(cam.boat)
    if f < 355:
        anchor = np.float32([-0.085, 0.0, 1.103])
        pull = s(f, 352.23, 355.14)
        center = cam.project(anchor + (cam.boat - anchor) * pull)
    a = 1 - s(f, 352.72, 355.16)
    d = cam.lens / max(0.001, cam.eye[1])
    halfw = 528 * a + 113 + 0.069 * max(0, d - 501.0) + 571 * s(f, 367, 370)
    halfh = 69 * a + 82 + 0.094 * max(0, d - 501.0) + 192 * s(f, 367, 370)
    heading = cam.project(cam.boat + np.float32([0, 0, -0.17])) - cam.project(cam.boat)
    turn = degrees(atan2(heading[1], heading[0])) * (
        1.0 - 0.71 * s(f, 354.0, 366.0) + 0.20 * s(f, 366.0, 367.0) * (1.0 - s(f, 367.0, 368.0))
    ) - 2.4 * (1.0 - s(f, 353.0, 355.0))
    with p.scope(*center, ang=turn):
        p.rect(-halfw, -halfh, 2 * halfw, 2 * halfh, EMBER, a=0.82 * alpha, st=2.2)
        tracker(
            p,
            -halfw,
            -halfh,
            2 * halfw,
            2 * halfh,
            co=EMBER,
            point=False,
            a=alpha,
            corner=True,
            st=7.1,
        )
        lock = s(f, 354.03, 355.12) * (1.0 - s(f, 367.5, 369.0))
        pulse = 1.0 - s(f, 355.0, 361.0)
        if lock > 0.01:
            k = 1.0 + 0.13 * pulse + 0.22 * s(f, 363, 368)
            p.rect(
                -113 * k, -halfh - 101 * k, 226 * k, 98 * k, EMBER, a=0.39 * alpha * lock, soft=32
            )
            p.rect(-halfw, -halfh, 2 * halfw, 2 * halfh, EMBER, a=0.29 * alpha, st=11.2, soft=15)
            with p.scope(0, -halfh - 52 * k, k):
                p.rect(-111, -42, 222, 84, "0b1014", a=0.61 * alpha * lock, soft=9)
                p.rect(-111, -42, 222, 84, EMBER, a=alpha * lock)
                p.label("YOU", 0, 0, 66, 761, "070f1c", a=alpha * lock, tr=-1)
            p.disc(0, 0, 67 * (1.0 - pulse) + 29, EMBER, pulse * 0.68 * lock * alpha, 4)
            p.disc(0, 0, 25, EMBER, pulse * 0.87 * lock * alpha, soft=11)
            p.disc(0, 0, 10, 255, pulse * lock * alpha)


@cache(1)
def droplets():
    return np.random.default_rng(8159).random((7, 2224), dtype="f")


def spray(cam, im):
    f = cam.f
    if f < 370:
        return im
    a, b, c, d, e, g, k = droplets()
    born = 370.5 + 7.61 * a
    side = np.where(g < 0.5, -1.0, 1.0)

    def project(t):
        age = np.maximum(0.0, t - born)
        burst = 0.0043 + 0.0129 * c**2.5
        x = side * (0.011 + 0.013 * e + age * (0.004 + 0.005 * b))
        y = 0.0005 + burst * age - 0.00245 * age**2
        z = 0.081 + 0.049 * b - 0.009 * age
        xyz = np.column_stack((x, y, z)) + cam.boat
        return cam.project(xyz), y

    start, _ = project(f - 0.133)
    stop, y = project(f)
    weight = (
        (0.13 + 0.92 * k**3)
        * sm(0.0, 0.0036, y)
        * sm(0, 0.3, f - born)
        * (1.0 - s(f, 376.0, 380.0))
    )
    body = streaks(start, stop, weight[:, None] * np.float32([0.73, 0.86, 1.0]), 0.32 + 1.58 * d**5)
    return cv.add(im, bloom(body, 3, 0.84, 0))


@cache(1)
def dusk():
    from chronicle import landscape

    return landscape(336)


def shutter(cam, im):
    f = cam.f
    if f <= 338:
        dy = 79 if f == 337 else 258
        rows = np.arange(H - dy, dtype="f")[:, None, None]
        mask = (0.87 if f == 337 else 0.27) * (1.0 - sm(H - dy - 257, H - dy, rows))
        im[:-dy] = pix(im[:-dy] * (1.0 - mask) + dusk()[dy:] * mask)
    # Integrate the fast camera motion but leave the map annotations in focus.
    if f in (338, 339, 340, 341, 342, 343, 364, 365, 366, 367, 368, 369, 370, 371, 372):

        def projection(c):
            axis = np.array([c.lens * c.right + 960 * c.look, 540 * c.look - c.lens * c.up, c.look])
            if f < 340 or f > 370:
                return axis
            return np.column_stack((axis[:, 0], axis[:, 2], -axis @ c.eye))

        inverse = np.linalg.inv(projection(cam))
        haze = im.astype("float32")
        speed = 0.39 if 364 <= f <= 368 else (0.65 if 369 <= f <= 372 else 1.0)
        for t in speed * np.float32((-0.127, -0.065, 0.065, 0.127)):
            M = projection(Camera(f + t)) @ inverse
            haze += cv.warpPerspective(im, M, (W, H), borderMode=cv.BORDER_REFLECT_101)
        im = cv.addWeighted(im, 0.48, pix(0.2 * haze), 0.52, 0)
    return im


def handoff(im, f):
    # The lock lands exactly on the first letter of the next shot.
    if f < 377:
        return im
    if f == 379:
        im = cv.addWeighted(mosaic(im, 16, "tile", 1.17), 0.64, im, 0.17, 0)
    p = Plate(im)
    left = 950 - measure(TEXT["twist"], 105, 555, -1.7) * 0.5
    width = measure("I", 105, 555, -1.7) + 19
    radius = {377: 86, 378: 23, 379: 0}[f]
    caption = f"x: {int(left)}  y: 478" if f >= 378 else ""
    tracker(
        p,
        left - radius,
        478 - radius,
        width + 2 * radius,
        106 + 2 * radius,
        caption,
        EMBER if f == 377 else "dd3b30",
        0.87,
        "1fca30",
        corner=f == 377,
        fs=21,
        st=2.43,
    )
    return p.img


def track(f):
    cam = Camera(f)
    im = shutter(cam, picture(cam))
    im = spray(cam, im)
    im = bloom(im, 14, 0.32 if f < 341 or f >= 369 else 0.12, 148)
    p = Plate(im)
    chart_marks(p, cam)
    marker(p, cam)
    im = handoff(p.img, f)
    return finish(im, f, 0.044, 0.16, 0.72, 0.48, 1 if f in (339, 340, 354, 368, 371, 379) else 0)


def xai(f):
    return track(f)


def inside(f):
    return track(f)
