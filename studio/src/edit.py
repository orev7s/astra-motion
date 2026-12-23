"""Route each frame to the renderer identified in the shot ledger."""

from bisect import bisect_right


from base import (
    BOARD,
    CUT,
    finish,
)
from chronicle import sequence
from genesis import genesis
from interfaces import prompt, windows
from light import star_gem
from matrix import allshot, day, eye
from portal import inside, xai
from supernova import ray
from titles import calendar, endcard, text_claim, tracking, twist


def news(f):
    return finish(text_claim(f), f, 0.057, 0.032, 0.76, 0.55)


SHOTS = [
    calendar,
    tracking,
    prompt,
    news,
    windows,
    allshot,
    eye,
    day,
    genesis,
    genesis,
    star_gem,
    ray,
    sequence,
    sequence,
    xai,
    inside,
    twist,
    endcard,
]
FRAMES = list(CUT.values()) + [BOARD["frames"]]
IDS = list(CUT)


def render(f):
    assert 0 <= f < BOARD["frames"]
    return SHOTS[bisect_right(FRAMES, f) - 1](f)
