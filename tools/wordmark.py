"""wordmark.py - DIVIDE in our own heavy letters: straight walls, cut corners, narrow slots, like blocks of slate. The V
is the mountain upside down. No font file. mask(width) = the whole word; the face cuts it at the waterline.
MIT, (c) 2026 GreasyCratez."""
from PIL import Image, ImageDraw

S = 8
H = 100                             # letter height in design units
GAP = 11
ADV = (("D", 74), ("I", 28), ("V", 86), ("I", 28), ("D", 74), ("E", 62))
KERN = {("I", "V"): -4, ("V", "I"): -4}


def _shapes(c):
    """(outer polygons, cut-outs) of one letter, top left at 0, 0."""
    if c == "D":
        return ([[(0, 0), (50, 0), (74, 24), (74, 76), (50, 100), (0, 100)]],
                [[(28, 24), (39, 24), (46, 31), (46, 69), (39, 76), (28, 76)]])
    if c == "I":
        return [[(0, 0), (28, 0), (28, 100), (0, 100)]], []
    if c == "V":
        return [[(0, 0), (29, 0), (43, 57), (57, 0), (86, 0), (60, 100), (26, 100)]], []
    return ([[(0, 0), (62, 0), (62, 24), (28, 24), (28, 38), (56, 38), (56, 62), (28, 62), (28, 76), (62, 76), (62, 100), (0, 100)]], [])


def width_units():
    w = sum(a for _, a in ADV) + GAP * (len(ADV) - 1)
    return w + sum(KERN.get((a[0], b[0]), 0) for a, b in zip(ADV, ADV[1:]))


def mask(width, height=None):
    """The word as an "L" mask, width px wide (height: free, the letters may be made taller or lower)."""
    w = width_units()
    m = Image.new("L", (w * S, H * S), 0)
    d = ImageDraw.Draw(m)
    x, last = 0, None
    for c, adv in ADV:
        x += KERN.get((last, c), 0)
        outer, holes = _shapes(c)
        for fill, polys in ((255, outer), (0, holes)):
            for p in polys:
                d.polygon([((x + u) * S, v * S) for u, v in p], fill=fill)
        x += adv + GAP
        last = c
    return m.resize((int(round(width)), int(round(height or width * H / w))), Image.LANCZOS)
