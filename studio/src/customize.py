"""Adapt the film using only local images and explicit replacement copy."""

import re
import cv2 as cv
import numpy as np
from base import TEXT, fit, H, W


def cover(path, width, height):
    if not path.is_file() or path.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        raise ValueError(f"Expected a local PNG or JPEG at {path}")
    pic = cv.imread(str(path.resolve()), cv.IMREAD_COLOR)
    if pic is None:
        raise ValueError(f"Image did not decode at {path}")
    h, w = pic.shape[:2]
    z = min(w / width, h / height)
    a, b = round(width * z), round(height * z)
    u, v = (w - a) // 2, (h - b) // 2
    return fit(cv.cvtColor(pic[v : v + b, u : u + a], cv.COLOR_BGR2RGB), width, height)


def focus(word):
    # Find the safest point inside the largest enclosed hole. Use the actual
    # type outline rather than character widths so asymmetric letters work.
    import genesis
    from matrix import blockword

    if not re.fullmatch(r"[A-Z0-9-]{3,7}", word):
        raise ValueError("--word takes 3 to 7 uppercase letters, digits or hyphens")
    mask = blockword(word, 500, 819, "sans", 1850, 587)[:, :, 0]
    negative = np.uint8(mask < 128)
    cv.floodFill(negative, None, (0, 0), 0)
    distance = cv.distanceTransform(negative, cv.DIST_L2, 5)
    _, r, _, point = cv.minMaxLoc(distance)
    if r < 31:
        raise ValueError("Choose a word with an open counter, such as DROP or LOOP")
    TEXT["openai"] = word
    genesis.FOCUS = np.float32([point[0] - 960, point[1] - 540])
    genesis.WINDOW = np.float32([1.0, 1.0])
    _, labels, stats, _ = cv.connectedComponentsWithStats(negative)
    x, y = point
    l, t, w, h, _ = stats[labels[y, x]]
    genesis.WINDOW = np.maximum(
        0.68, np.float32([max(x - l, l + w - x) / 58.0, max(y - t, t + h - y) / 73.0])
    )


def apply(args):
    import matrix, panes, weave

    TEXT.update(args.labels)
    if args.word and args.word != TEXT["openai"]:
        focus(args.word)
    if args.pages:
        pages = [cover(path, 1120, 648) for path in args.pages]
        tabs = [fit(page, panes.PW, panes.PH) for page in pages]
        weave.launch_page = lambda k: pages[weave.TILES.index(k) % len(pages)]
        panes.tab = lambda i: tabs[i % len(tabs)]
    if args.eye:
        matrix.EYE_PLATE = cover(args.eye, W, H)
