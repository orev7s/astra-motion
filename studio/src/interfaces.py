"""Bespoke layouts for the matching prompt cuts and the launch-window pile-up."""

from functools import lru_cache as cache

import cv2 as cv
import numpy as np

from base import (
    TEXT,
    H,
    Plate,
    W,
    finish,
    grid,
    measure,
    mosaic,
    skimage,
    smooth,
    unit,
    zoom,
)
from worlds import art


def icon(p, item, x, y, sz, co=230, a=1):
    with p.scope(x, y, sz / 24):
        if item == "plus":
            p.line(0, -8, 0, 8, co, 2, a)
            p.line(-8, 0, 8, 0, co, 2, a)
        if item == "wave":
            for n, l in enumerate([3, 5, 8, 4, 6]):
                p.line(-8 + n * 4, -l, -8 + n * 4, l, co, 2.1, a)
        if item == "orb":
            p.disc(0, 0, 9.7, co, a, 1.65)
            p.line(-9, 0, 9, 0, co, 1.4, a)
            p.path([(0, -9.6), (-6.3, -4, -6.3, 4, 0, 9.6), (6.3, 4, 6.3, -4, 0, -9.6)], co, 1.4, a)
        if item == "bulb":
            p.path(
                [(-3, 4), (-3, -1, -7, 0, -7, -4), (-7, -12, 7, -12, 7, -4), (7, 0, 3, -1, 3, 4)],
                co,
                1.65,
                a,
            )
            p.line(-3, 6, 3, 6, co, 1.6, a)
            p.line(-2, 9, 2, 9, co, 1.6, a)
        if item == "micro":
            p.rect(-3.6, -10, 7.2, 13, co, 4, a, 1.8)
            p.path([(-7, -1), (-7, 9, 7, 9, 7, -1)], co, 1.8, a)
            p.line(0, 6, 0, 10, co, 1.7, a)
        if item == "send":
            p.line(0, -8, 0, 8, co, 2, a)
            p.path([(-6.5, -1.7), (0, -8), (6.5, -1.7)], co, 2, a)
        if item == "down":
            p.path([(-6, -3), (0, 3), (6, -3)], co, 2, a)
        if item == "file":
            p.path([(-7, -9), (2, -9), (7, -4), (7, 9), (-7, 9), (-7, -9)], co, 1.6, a)
            p.path([(2, -9), (2, -4), (7, -4)], co, 1.6, a)
            for i in [0, 4]:
                p.line(-3, i, 3, i, co, 1.25, a)
        if item == "code":
            p.path([(-6, -5), (-11, 0), (-6, 5)], co, 1.7, a)
            p.path([(6, -5), (11, 0), (6, 5)], co, 1.7, a)
            p.line(-2.2, 7, 2.2, -7, co, 1.7, a)
        if item == "sliders":
            for yy, xx in [(-5, 3), (5, -4)]:
                p.path([(-9, yy), (xx - 2, yy)], co, 1.6, a)
                p.line(xx + 2, yy, 9, yy, co, 1.6, a)
                p.disc(xx, yy, 2.3, co, a, 1.6)
        if item == "pluscirc":
            p.disc(0, 0, 9, co, a, 1.5)
            icon(p, "plus", 0, 0, 12, co, a)
        if item == "clip":
            p.path(
                [
                    (-1, 4),
                    (5, -2),
                    (10, -7, 4, -12, 0, -8),
                    (-7, -1),
                    (-15, 8, -3, 15, 3, 9),
                    (10, 2),
                ],
                co,
                1.7,
                a,
            )
            p.path([(4, -4), (-2, 2), (-5, 5, -2, 7, 0, 5), (5, 0)], co, 1.6, a)


def ctrl(p, x, y, text, shape, co, ink, outline=0, fs=33, flat=False):
    width = measure(text, fs, 475) + fs * 3.5
    if not flat:
        p.rect(
            x,
            y - fs,
            width,
            fs * 2.05,
            outline if outline else co,
            fs,
            a=0.84 if outline else 0.19,
            st=1.6 if outline else 0,
        )
    icon(p, shape, x + fs * 1.16, y, fs * 1.16, co)
    p.label(text, x + fs * 2.02, y, fs, 475, ink, "l")
    return x + width + 17


def row(p, items, x, y, ink=175, outline=38, fs=32, flat=False):
    for text, shape, inkicon in items:
        x = ctrl(p, x, y, text, shape, inkicon, ink, outline, fs, flat)


def chatplate(n):
    # Nine browser views share one insertion point across every cut.
    p = Plate(11)
    x, y = 414, 432
    b = 1540
    if n == 0:
        p.blit(art("aurora"), -90, -110, 2150, 1209)
        p.rect(0, 0, W, H, "193a50", a=0.22)
        p.label("What can I help with?", 1150, 268, 90, 536, "101533", a=0.78, soft=13)
        p.label("What can I help with?", 1150, 267, 90, 536, 255)
        p.icon("openai", 613, 268, 84, 255)
        p.rect(x, y, b, 318, 252, 42)
        row(
            p,
            [("Add files", "plus", 49), ("Search", "orb", 52), ("Think", "bulb", 56)],
            x + 25,
            y + 236,
            62,
            199,
        )
    if n == 1:
        p.blit(art("vacuum"), -160, -159, 2240, 1260, a=0.24)
        p.icon("xai", 966, 253, 118, 242)
        p.label("Grok", 1198, 246, 115, 600, 252)
        p.rect(x, y, b, 312, 21, 76)
        p.rect(x, y, b, 312, 69, 76, st=2.2)
        row(
            p,
            [("Attach", "clip", 208), ("DeepSearch", "orb", 194), ("Think", "bulb", 203)],
            x + 22,
            y + 231,
            220,
            63,
            34,
        )
        p.label("Expert", 1610, y + 221, 36, 514, 228)
        icon(p, "down", 1700, y + 221, 31)
    if n == 2:
        p = Plate("f6f5ee")
        p.icon("claude-color", 649, 249, 102)
        p.label("What’s on your mind?", 1186, 244, 99, 410, "20201c", k="serif")
        p.rect(x + 2, y + 12, b, 316, 10, 42, 0.054, soft=21)
        p.rect(x, y, b, 322, "fffffd", 41)
        p.rect(x, y, b, 322, 218, 41, st=2)
        icon(p, "plus", 498, 674, 48, 82)
        icon(p, "sliders", 593, 675, 44, "395ea7")
        p.label("Opus 6", 1659, 668, 36, 450, 69)
        icon(p, "down", 1756, 670, 28, 90)
        row(
            p,
            [
                ("Code", "code", 68),
                ("Write", "file", 68),
                ("Learn", "bulb", 63),
                ("Research", "orb", 63),
            ],
            484,
            864,
            63,
            199,
            33,
        )
    if n == 3:
        p = Plate("141413")
        p.icon("claude-color", 770, 248, 103)
        p.label("Hello again.", 1130, 245, 106, 450, "efeee6", k="serif")
        p.rect(x, y, b, 325, "292927", 40)
        p.rect(x, y, b, 325, "403f3c", 40, st=2)
        icon(p, "plus", 495, 678, 44, 194)
        icon(p, "sliders", 588, 678, 46, "7eb4f3")
        p.label("Opus 6", 1630, 675, 38, 454, 202)
        icon(p, "down", 1721, 675, 30, 190)
        row(
            p,
            [
                ("Code", "code", 190),
                ("Write", "file", 190),
                ("Learn", "bulb", 188),
                ("Research", "orb", 190),
            ],
            541,
            864,
            189,
            62,
            32,
        )
    if n == 4:
        p = Plate(9)
        p.icon("gemini-color", 803, 244, 88)
        p.label("Create with Gemini", 1250, 241, 85, 428, 228)
        p.rect(x, y, b, 343, "4842db", 52, a=0.33, st=7, soft=19)
        p.rect(x, y, b, 343, "121213", 52)
        p.gradient(
            x,
            y,
            b,
            343,
            ["5854cf", "3259b4", "4d9bd1", "cb4970"],
            (x, y),
            (x + b, y + 212),
            52,
            3,
            0.89,
        )
        icon(p, "micro", 492, 697, 48, 196)
        icon(p, "pluscirc", 590, 697, 47, 197)
        p.label("Ultra", 1670, 696, 39, 450, 211)
        icon(p, "down", 1751, 694, 31, 190)
        row(
            p,
            [
                ("Create image", "file", "776cfe"),
                ("Create video", "pluscirc", "8575ff"),
                ("Build an app", "code", "8b7bef"),
            ],
            423,
            889,
            177,
            38,
            33,
        )
    if n == 5:
        p = Plate("111112")
        p.icon("xai", 523, 321, 131, 242)
        p.label("Grok", 776, 314, 117, 612, 248, "c", -4)
        p.rect(x, y, b, 305, 35, 45)
        p.rect(x, y, b, 305, 61, 45, st=2)
        icon(p, "plus", 490, 661, 45, 207)
        icon(p, "orb", 581, 661, 44, 202)
        p.label("Auto", 675, 660, 38, 480, 214)
        icon(p, "down", 751, 661, 27, 206)
        p.label("Grok 6", 1631, 669, 40, 520, 196)
        row(
            p,
            [("DeepSearch", "orb", 175), ("Code", "code", 172), ("Imagine", "bulb", 176)],
            427,
            845,
            185,
            51,
            33,
        )
    if n == 6:
        p.blit(art("sky"), 0, 0, W, H)
        p.icon("gemini", 714, 211, 91, 251)
        p.label("Gemini Live", 1080, 208, 99, 536, 255, "c", -2)
        p.label("Describe a place. Step inside.", 1083, 322, 42, 401, 245)
        p.rect(x, y, b, 324, 9, 56, a=0.96)
        icon(p, "plus", 495, 674, 46, 194)
        icon(p, "micro", 600, 675, 44, 200)
        p.label("Tools", 748, 668, 37, 469, 209)
        icon(p, "sliders", 673, 668, 37, 204)
        p.label("Ultra", 1663, 663, 39, 475, 189)
    if n == 7:
        p = Plate("090909")
        p.label("What can I help with?", 1160, 301, 89, 565, 248)
        p.rect(x, y, b, 311, 32, 55)
        row(
            p,
            [("Attach", "plus", 222), ("Search", "orb", 223), ("Reason", "bulb", 224)],
            427,
            667,
            224,
            53,
            35,
        )
        row(
            p,
            [
                ("Summarize text", "file", "e98654"),
                ("Brainstorm", "bulb", "f3bf52"),
                ("Code", "code", "b48cff"),
                ("Explore", "orb", "7eb9ec"),
            ],
            531,
            893,
            188,
            41,
            32,
        )
    if n == 8:
        p = Plate("f1f3f5")
        p.blit(art("mist"), 0, 0, W, H)
        p.label("Ask anything", 1160, 243, 92, 476, 25)
        p.icon("openai", 787, 250, 81, 20)
        p.rect(x, y, b, 322, 254, 59, a=0.94)
        row(
            p,
            [("Attach", "plus", 62), ("Search", "orb", 62), ("Reason", "bulb", 62)],
            435,
            671,
            62,
            198,
            33,
        )
    return p.img


chatplate = cache(9)(chatplate)


@cache(1)
def chatcam():
    x, y = grid()
    a = x * x + 0.27 * y * y
    f = 1.0 + a * 0.087 + 0.041 * x
    v = y * f - 0.018 * x * x + 0.016 * x
    u = x * f - 0.007 * x * y
    blurfield = smooth(np.clip((a - 0.079 + 0.102 * x) / 0.68, 0, 1))
    return cv.convertMaps((1 + u) * W * 0.5, (1 + v) * H * 0.5, cv.CV_16SC2), cv.cvtColor(
        blurfield, cv.COLOR_GRAY2RGB
    )


STARTS = [43, 46, 48, 51, 53, 56, 59, 61, 64, 66, 68, 71, 73, 76, 78, 80, 83, 85, 88]
MODES = [0, 1, 8, 3, 4, 5, 6, 7, 2, 1, 8, 3, 4, 5, 6, 7, 0, 1]


def prompt(f):
    n = MODES[int(np.searchsorted(STARTS, f, side="right") - 1)]
    p = Plate(chatplate(n))
    count = round(np.interp(f, [43, 48, 56, 61, 67, 72, 87], [1, 4, 8, 10, 14, 17, 17]))
    phrase = TEXT["prompt"][:round(count * len(TEXT["prompt"]) / 17)]
    co = 15 if n in [0, 2, 8] else 231
    fs = 76
    w = p.label(phrase, 471, 527, fs, 471, co, "l", tr=0.1)
    if f < 72 and f % 6 < 4:
        p.rect(478 + w, 492, 3, 79, co, a=0.87)
    m, blurmask = chatcam()
    im = cv.remap(p.img, *m, cv.INTER_CUBIC, borderMode=cv.BORDER_REFLECT_101)
    wide = cv.GaussianBlur(im, (0, 0), 8.1, sigmaY=2.4)
    im = cv.blendLinear(im, wide, 1 - blurmask[:, :, 0].copy(), blurmask[:, :, 0].copy())
    k = 1 + unit(f, 43, 87) * 0.23
    im = zoom(im, k, cx=811, cy=539)
    if f in (44, 45, 46, 47, 88):
        im = mosaic(im, c=32, gamma=0.84)
    return finish(im, f, 0.066, 0.247, 1.0, 0.75, 1, 7.1)


LABS = ["OpenAI", "Gemini", "Claude", "xAI"]
MARKS = ["openai", "gemini-color", "claude-color", "xai"]
MODELS = ["GPT-7", "Gemini 5 Ultra", "Claude Opus 6", "Grok 6"]
ARTS = [
    "horizon",
    "foil",
    "vacuum",
    "dune",
    "mist",
    "earth",
    "fire",
    "vista",
    "night",
    "sky",
    "gate",
    "aurora",
    "vacuum",
    "horizon",
]
KINDS = [0, 1, 3, 2, 1, 0, 3, 2, 1, 1, 3, 1, 3, 0]


def navbar(p, i, invert=False):
    co = 22 if invert else 242
    p.icon(MARKS[i], 52, 63, 33, co)
    p.label(LABS[i], 79, 62, 24, 600, co, "l")
    nav = [
        ["Research", "Products", "Developers", "News"],
        ["Overview", "Models", "Gemini app", "Developers"],
        ["Claude", "Solutions", "Research", "Company"],
        ["Grok", "API", "Colossus", "Company"],
    ][i]
    x = 263
    for word in nav:
        x += p.label(word, x, 62, 15, 486, co, "l", a=0.92) + 40
    p.rect(933, 45, 144, 36, co, 18)
    p.label(
        ["Try ChatGPT", "Try Gemini", "Try Claude", "Try Grok"][i] + "  ↗",
        1005,
        62,
        15,
        556,
        249 if invert else 20,
    )


def button(p, x, y, text, fg=17, bg=253, r=24):
    fs = 17
    w = measure(text, fs, 562) + 54
    p.rect(x - w / 2, y - 22, w, 44, bg, r)
    p.label(text, x, y - 1, fs, 562, fg)


def build_window(j):
    k = KINDS[j]
    material = art(ARTS[j])
    m = MODELS[k]
    p = Plate(3, 1120, 648)
    if j in (0, 1, 2, 6, 8, 11, 12):
        if j in (0, 1, 2, 6, 11):
            p.blit(material, 0, 25, 1120, 624)
            p.rect(0, 20, 1120, 630, "06061b", a=0.17)
        if j == 0:
            p.label("Introducing GPT-7", 560, 210, 61, 539, 251, tr=-1)
            p.label("A world inside a conversation.", 560, 275, 24, 400, 226)
            button(p, 560, 347, "Explore GPT-7  ↗")
        elif j == 1:
            p.rect(0, 0, 1120, 648, "110345", a=0.52)
            p.label("Gemini 5 Ultra", 560, 266, 77, 527, 255, tr=-2)
            p.label("Imagine a place you can walk into.", 560, 354, 25, 419, 244)
            button(p, 560, 441, "Try the model  ↗")
        elif j in (2, 6, 12):
            if j == 12:
                p.blit(material, 0, 0, 1120, 648, a=0.52)
            if j == 2:
                p.blit(art("vacuum"), 0, 236, 1120, 585)
                p.rect(0, 12, 1120, 300, 0)
                p.label("Meet Grok 6", 560, 196, 68, 528, 248)
                p.label("Your worlds, in real time.", 560, 260, 25, 430, 210)
            if j == 6:
                p.rect(0, 0, 1120, 648, 0, a=0.32)
                p.label("Grok 6", 560, 323, 84, 493, 255)
                p.label("Explore  ↗", 560, 538, 20, 500, 240)
            if j == 12:
                p.label("Grok 6 is here.", 560, 175, 65, 521, 253)
                p.label("Step inside the simulation.", 560, 248, 23, 421, 203)
                button(p, 560, 332, "Start now  ↗")
        else:
            if j == 8:
                p.blit(art("night"), 0, 0, 1120, 648, a=0.52)
                p.label("A new sky for every world.", 560, 230, 58, 516, 255)
                button(p, 560, 327, "See what’s new")
            else:
                p.label("What do you see?", 560, 270, 61, 510, 255)
                p.rect(251, 344, 618, 104, 27, 34)
                p.label("Build me a world.", 277, 381, 21, 427, 235, "l")
                icon(p, "plus", 286, 420, 21)
                icon(p, "send", 834, 417, 21)
        navbar(p, k)
    if j in [3, 7]:
        p.rect(0, 0, 1120, 648, "f9f8f2")
        p.blit(material, 0, 0, 1120, 440)
        p.rect(0, 0, 1120, 441, "ae4519", a=0.11)
        navbar(p, k, True)
        p.label(
            ["Claude Opus 6", "A living history."][int(j == 7)],
            87,
            206,
            70,
            481,
            "fff5e3",
            "l",
            -2,
            "serif",
        )
        p.label("A new chapter in storytelling.", 89, 275, 22, 474, "fff5e5", "l")
        button(p, 161, 339, "Meet Claude  ↗", bg="fffbef")
        p.label("Announcements", 84, 488, 16, 518, "8f4e36", "l")
        p.label("Stories that remember.", 83, 560, 38, 477, "271e1d", "l", k="serif")
        p.label(
            "Opus 6 can follow a world’s history across generations,", 580, 533, 18, 441, 47, "l"
        )
        p.label("from its first sunrise to its thousandth year.", 580, 563, 18, 441, 47, "l")
    if j == 4:
        p.blit(material, 0, 0, 1120, 648)
        navbar(p, k, True)
        p.label("Gemini 5", 560, 241, 74, 530, "101926")
        p.label("Create a scene in real time.", 560, 324, 26, 470, "262a35")
        button(p, 560, 416, "Open Gemini", fg=249, bg="245ae9")
    if j in [5, 10]:
        p.rect(0, 0, 1120, 648, "060709")
        navbar(p, k)
        with p.scope():
            p.clip(515, 138, 594, 433, 8)
            p.blit(material, 428, 138, 770, 433)
        p.gradient(492, 137, 156, 435, ["060709", "11141f"], (492, 0), (648, 0), a=0.13)
        p.label(["OpenAI Research", "Grok Imagine"][j == 10], 53, 212, 17, 483, 172, "l")
        p.label(m, 51, 287, 73, 513, 251, "l")
        p.label(
            ["Build your own planet.", "Walk through the portal."][j == 10],
            53,
            373,
            27,
            424,
            232,
            "l",
        )
        button(p, 144, 463, ["Read the paper  ↗", "Open Grok  ↗"][j == 10])
    if j == 9:
        p.blit(material, 0, 0, 1120, 648)
        navbar(p, k)
        p.label("Create with Gemini", 560, 280, 64, 537, 255, tr=-1.4)
        p.rect(241, 366, 638, 118, 17, 26)
        p.label("Build me a world.", 271, 400, 18, 446, 215, "l")
        icon(p, "plus", 278, 454, 20)
        icon(p, "send", 840, 451, 21)
    if j == 13:
        navbar(p, k)
        p.label("Introducing GPT-7", 560, 164, 58, 551, 254, tr=-2)
        p.label("Build a planet, down to the last detail.", 560, 228, 22, 419, 199)
        button(p, 560, 291, "Try in ChatGPT  ↗")
        with p.scope():
            p.clip(122, 337, 876, 235, 8)
            p.blit(material, 122, 269, 876, 454)
        p.label("A first look at world generation with GPT-7", 122, 607, 17, 445, 199, "l")
    # Browser chrome, named tab, page address and traffic lights.
    p.rect(0, 0, 1120, 27, 25)
    for i, co in enumerate(["fe6059", "ffbd42", "28c944"]):
        p.disc(13 + i * 14, 13, 4.6, co)
    for i in range(2):
        p.path([(72 + i * 20, 8), (67 + i * 30, 13), (72 + i * 20, 18)], 194, 1.2)
    p.rect(337, 4, 451, 19, 49, 6)
    p.label(["openai.com", "gemini.google.com", "claude.ai", "x.ai"][k], 562, 13, 11, 451, 198)
    p.label(" +      ··· ", 1084, 13, 15, 468, 216)
    return skimage(p.px)


window = cache(16)(build_window)


@cache(4)
def headline(i):
    idx = [0, 1, 3, 2][i]
    p = Plate(0, 1120, 648)
    p.blit(window(idx))
    if i == 0:
        p.rect(0, 26, 1120, 622, "01051a")
        p.blit(art("horizon"), 0, 57, 1120, 650)
        p.rect(0, 26, 1120, 622, 0, a=0.19)
        navbar(p, 0)
        p.label("Introducing GPT-7", 560, 211, 79, 557, 255, tr=-2)
        p.label("A world inside a conversation.", 560, 289, 29, 456, 249)
        button(p, 560, 358, "Explore GPT-7  ↗")
    if i == 1:
        p.blit(art("aurora"), 0, 27, 1120, 624)
        p.rect(0, 27, 1120, 622, "100b2f", a=0.43)
        navbar(p, 1)
        p.label("Gemini 5 Ultra", 560, 222, 89, 548, 255, tr=-2)
        p.label("Imagine a place you can walk into.", 560, 310, 28, 450, 255)
        button(p, 560, 387, "Try the model  ↗")
    if i == 2:
        p.blit(art("vista"), 0, 27, 1120, 620)
        p.rect(0, 27, 1120, 622, "420e02", a=0.48)
        navbar(p, 2)
        p.label("Claude Opus 6", 560, 249, 102, 502, "fff3d8", k="serif")
        p.label("A thousand years in an instant.", 560, 337, 29, 453, "fff9ed")
        button(p, 560, 410, "Meet Claude  ↗")
    if i == 3:
        p.blit(art("vacuum"), 0, 191, 1120, 510)
        p.rect(0, 27, 1120, 225, 0)
        navbar(p, 3)
        p.label("Meet Grok 6", 560, 213, 83, 561, 255, tr=-2)
        p.label("Your worlds, in real time.", 560, 291, 28, 448, 244)
    return skimage(p.px)


def windows(f, raw=False):
    from weave import pages

    return pages(f, raw)
