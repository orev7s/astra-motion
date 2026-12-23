"""Artwork in deck coordinates. One texture follows the boat all the way down."""

from itertools import pairwise

import cv2 as cv
import numpy as np

from base import Plate, pix

CX = 320


def ellipse(p, y, rx, ry, fill, width=0, opacity=1, soft=0):
    with p.scope(CX, y, 1.0, ry / rx):
        p.disc(0, 0, rx, fill, opacity, width, soft=soft)


def hatch(p, y, r):
    # Flush rubber hatch, compression rings, thumb recess, retaining clip.
    with p.scope(CX, y, r / 150):
        p.disc(7, 9, 159, "641607", 0.66, soft=7)
        for radius, ink in (
            (162, "ff8141"),
            (158, "5a1b10"),
            (151, "080c11"),
            (144, "303134"),
            (134, "151a22"),
            (127, "20262e"),
            (111, "0e131b"),
            (104, "202631"),
            (94, "11181f"),
            (90, "262d32"),
        ):
            p.disc(0, 0, radius, ink)
        for i in range(24):
            with p.scope(ang=i * 15):
                p.rect(-4, -150, 8, 24, "0e141b", 3)
                p.line(-4, -149, -4, -130, "666b6c", 2, 0.56)
        p.rect(-78, -24, 156, 52, "0e151d", 12)
        p.rect(-71, -20, 142, 40, "383e45", 8)
        p.rect(-60, -9, 120, 21, "1e2228", 4)
        p.rect(-21, -145, 42, 38, "424448", 7)
        p.rect(-16, -149, 32, 31, "18191d", 7)


def fittings(p, y, w):
    for side in (-1, 1):
        with p.scope(CX + side * w, y, ang=-side * 7):
            p.rect(-15, -29, 34, 63, "501808", 14, 0.74, soft=4)
            p.rect(-16, -29, 32, 58, "14171c", 13)
            p.rect(-8, -16, 16, 30, "6c7077", 6)
            for dy in (-20, 20):
                p.disc(0, dy, 5, "9d9990")


def rig(p, a, b, step):
    points = []
    for i, y in enumerate(range(a, b + 1, step)):
        t = abs((2048.0 - y) / 2032.0)
        w = 195 * max(0.001, 1 - t**1.29) ** 0.68
        fittings(p, y, w)
        points.append((w, y))
    for (w1, y1), (w2, y2) in pairwise(points):
        for k in (-1, 1):
            x1, x2 = CX + k * w1, CX - k * w2
            p.path([(x1 + 6, y1 + 4), (x2 + 5, y2 + 10)], "722304", 20, 0.73, soft=5)
            p.line(x1, y1, x2, y2, "10151d", 14)
            p.line(x1 - 2, y1, x2 - 2, y2, "46494a", 4)
            for i in range(1, 19):
                a = i / 20
                p.disc(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a, 2.2, "c0bdb4", 0.7)


def cockpit(p):
    for w, h, ink in [
        (227, 631, "ffa45e"),
        (220, 620, "962807"),
        (213, 611, "191c22"),
        (202, 598, "414046"),
        (196, 587, "0b0e11"),
        (179, 562, "18202b"),
        (159, 549, "0b1019"),
    ]:
        ellipse(p, 2149, w, h, ink)
    with p.scope(CX, 2187):
        # Foot rests, padded seat and the webbing beneath the back support.
        for k in (-1, 1):
            p.rect(k * 96 - 17, -412, 34, 281, "26292d", 14)
            for j in range(4):
                p.rect(k * 96 - 16, -393 + j * 38, 32, 18, "393d46", 6)
            p.rect(k * 154 - 18, -226, 36, 397, "2d333b", 21)
            p.rect(k * 154 - 14, -222, 28, 315, "171f27", 15)
            p.rect(k * 142 - 8, -101, 16, 93, "e96931", 8)
            p.line(k * 99, 197, k * 137, 326, "9f4725", 18)
        p.rect(-132, -115, 264, 321, "404249", 83)
        p.rect(-125, -104, 250, 316, "252c35", 77)
        for k in (-1, 1):
            for j in range(4):
                p.rect(k * 63 - 46, -66 + j * 56, 92, 44, "3d4349", 17)
                p.rect(k * 63 - 42, -63 + j * 56, 84, 38, "303740", 15)
        p.path([(-149, 144), (0, 277, 149, 144)], "070c13", 78, soft=7)
        p.path([(-148, 135), (0, 254, 148, 135)], "474952", 68)
        p.path([(-145, 141), (0, 260, 145, 141)], "1b2029", 54)
        p.path([(-131, 141), (0, 247, 131, 141)], "e76034", 6)
        for k in (-1, 1):
            p.rect(k * 76 - 14, 280, 28, 116, "232b36", 9)
            p.rect(k * 76 - 16, 321, 32, 42, "494c50", 8)
    ellipse(p, 2149, 205, 604, "a7a5a1", 2, 0.35)


def artwork():
    w, h = 640, 4096
    p = Plate("f1490e", w, h)
    # Long molded channels catch the raking sun.
    for sign in (-1, 1):
        for j in (-1, 1):
            a = [
                (CX + sign * x * 1.03, 2048 + j * y)
                for x, y in (
                    (221, 257),
                    (214, 706),
                    (196, 982),
                    (164, 1330),
                    (121, 1553),
                    (73, 1800),
                    (20, 1989),
                )
            ]
            p.path(a, "922206", 12, 0.51, soft=5)
            p.path([(x - sign * 9, y) for x, y in a], "ffbc75", 6, 0.61)
    cockpit(p)
    hatch(p, 1276, 137)
    hatch(p, 3039, 157)
    rig(p, 423, 853, 430)
    rig(p, 3301, 3661, 180)
    for sign in (-1, 1):
        with p.scope(CX, 2048, 1, sign):
            p.rect(-19, 1784, 38, 151, "a23318", 18, 0.74, soft=7)
            p.rect(-15, 1803, 30, 118, "11161b", 12)
            p.rect(-10, 1811, 13, 94, "393d41", 6)
            p.disc(0, 1802, 10, "717777")
            p.rect(-90, 1957, 180, 144, "171a20", 6)
            p.line(-61, 1957, 61, 1957, "b5aa9b", 7, 0.71)
    im = p.img.astype("f")
    variations = np.random.default_rng(4114).normal(0, 4.6, (h, w)).astype("f")
    gloss = cv.GaussianBlur(variations, (0, 0), 3.7)
    return pix(im + (variations + 4 * gloss)[:, :, None])
