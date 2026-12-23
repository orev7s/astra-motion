"""An atlas of little live OpenAI browser windows, shown at two scales.

The material is the same when the windows form letters, when one brushes
past the lens, and just before each one becomes a tile of the lake.
"""

from functools import lru_cache as cache
from pathlib import Path

import numpy as np
from base import Plate, TEXT
from worlds import art
from studio import context

PW, PH = 640, 396
KINDS = 16


def tab(i):
    p = Plate("fafafa", PW, PH)
    # The window chrome is deliberately overscale. Even at 60 px the row
    # of lights, long address bar and left tab should still read as a browser.
    p.rect(0, 0, 640, 59, "e3e5e9")
    for n, col in enumerate(["fc5853", "ffbc2d", "30c843"]):
        p.disc(27 + 26 * n, 28, 8.5, col)
        p.disc(27 + 26 * n, 28, 8.5, "273241", 0.3, 1)
    for x, v in [(121, -1), (156, 1)]:
        p.path([(x - 5 * v, 20), (x + 4 * v, 28), (x - 5 * v, 36)], "52606a", 3.2)
    p.rect(192, 9, 349, 37, "f4f6f7", 9)
    p.label("openai.com" if i % 3 else "chatgpt.com", 366, 27, 16, 563, "27313e")
    p.line(571, 28, 589, 28, "56616c", 3)
    p.line(580, 19, 580, 37, "56616c", 3)
    p.rect(607, 20, 17, 15, "56616c", 2, st=2)
    p.line(0, 58, 640, 58, "c5c7c9", 1.3)
    if i in (0, 1, 2, 3):
        p.rect(0, 59, 640, 336, ["f9f9f8", "f1fffa", "f7f7ff", "ffffff"][i])
        p.icon(
            "openai", 320, 222, [206, 221, 157, 187][i], ["161a1c", "0c9d81", "35353d", "080908"][i]
        )
    elif i in (4, 5, 6, 7):
        a = ["mist", "horizon", "vista", "aurora"][i - 4]
        p.blit(art(a), 0, 59, 640, 338)
        col = "0d161c" if i in (4, 6) else "ffffff"
        p.icon("openai", 43, 94, 34, col)
        p.label("OpenAI", 72, 94, 22, 644, col, "l")
        p.label("Research     Products     News", 592, 94, 15, 514, col, "r")
        p.label(TEXT["openai"], 320, 200, 76, 635, col, tr=-2)
        p.rect(237, 262, 166, 43, col, 22)
        p.label("Meet the model", 320, 282, 17, 574, 248 if col != "ffffff" else 23)
    elif i in (8, 9, 10):
        p.rect(0, 59, 640, 340, "eaeef0" if i != 8 else "f7f7f7")
        p.rect(109, 59, 531, 339, "fefefd")
        p.icon("openai", 35, 91, 32, "1f2122")
        for j in range(7):
            p.rect(18, 143 + j * 29, 75 - (j * 19) % 26, 6, "9ba2a1", 3)
        p.label("ChatGPT", 133, 89, 22, 651, 22, "l")
        p.icon("openai", 360, 151, 47, "171a1f")
        prompt = [TEXT["prompt"], "Make the mountains.", "Add water."][i - 8]
        p.label("What can I help with?", 370, 207, 32, 545, "18191d")
        p.rect(147, 260, 438, 87, "b4b8bc", 35, st=2.2)
        p.label(prompt, 181, 300, 22, 474, 37, "l")
        p.disc(542, 302, 24, 16)
        p.line(542, 292, 542, 312, 249, 3)
        p.path([(533, 301), (542, 291), (551, 301)], 249, 3)
    elif i in (11, 12, 13):
        p.icon("openai", 46, 98, 36, 22)
        p.label("OpenAI", 78, 98, 27, 644, 16, "l", -0.5)
        p.label("A world from words", 33, 189, 49, 644, 21, "l", -1.38)
        p.label("Introducing " + TEXT["openai"], 36, 245, 21, 491, 75, "l")
        p.blit(art(["horizon", "mist", "vista"][i - 11]), 0, 281, 640, 215)
    else:
        p.blit(art(["aurora", "mist"][i - 14]), 0, 59, 640, 337)
        p.rect(78, 182, 484, 101, 255, 41)
        p.label(TEXT["prompt"], 112, 230, 31, 535, 24, "l", -0.35)
        p.disc(506, 232, 26, 16)
        p.path([(495, 232), (506, 221), (517, 232)], 249, 3)
        p.line(506, 221, 506, 245, 249, 3)
    return p.img


@cache(1)
def browser_atlas():
    c = context()
    tex = c.texture_array(
        (PW, PH, KINDS), 3, np.stack([tab(i) for i in range(KINDS)]).tobytes(), alignment=1
    )
    tex.repeat_x = tex.repeat_y = False
    tex.build_mipmaps()
    tex.anisotropy = min(8.0, c.max_anisotropy)
    return tex


def shader(name):
    return (Path(__file__).parent / "shaders" / name).read_text()
