"""Divide's PEDAL page as a stomp3d scene, in flat page positions: the pedal (frost above the waterline, navy below) and
its control deck on the butcher-block desk. make_skin.py --scene exports it, tools/stomp3d/bake.py bakes tools/chassis/.
The picture explains the sound: treble is the mountain, bass is its reflection, they move against each other.
MIT, (c) 2026 GreasyCratez.
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "stomp3d"))
import stomp3d  # noqa: E402
import gc_mark  # noqa: E402
import skin  # noqa: E402
import wordmark  # noqa: E402

SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
K = stomp3d.K

# ---- paint -------------------------------------------------------------------------------------------------------
FROST = (168, 190, 206)             # silver-blue enamel
NAVY = (14, 31, 61)                 # midnight enamel
INK = (15, 27, 52)                  # navy ink on the frost
SNOW = (230, 239, 246)              # frost ink on the navy
STEEL = (74, 108, 150)              # the reflection
CORAL = (212, 84, 60)               # the one accent: the sun, the selected words
SUN = (184, 64, 46)                 # the same coral as paint: the lamps over the desk lift it
GLASS = (7, 13, 27)

# ---- the pedal ---------------------------------------------------------------------------------------------------
PEDAL = (30, 20, 428, 593)
WATER = 357                         # the waterline
KNOB_X, KNOB_Y, CASE_KNOB = (114, 244, 374), 106, 88
NAME_Y = 166
FOOT_X, FOOT_Y, FOOT_D = (110, 378), 529, 74
LAMP_Y = 465
WORD = (244, 372, 98)               # centre x, width, height
SHIFT = 9                           # how far the water moves the lower half of the word

# ---- the deck ----------------------------------------------------------------------------------------------------
DECK = (484, 14, 770, 600)
HEAD_Y = 56                         # its own waterline
COLS = (616, 869, 1122)
ROWS = (118, 220, 319, 418)
DECK_KNOB, SEL_KNOB = 60, 54
KX, VX = -66, 42                    # knob and value, from the column's centre
WIN_W, WIN_H = 122, 28
PICT = (508, 474, 722, 92)          # the picture window: x, y, w, h


def styles():
    return {"case": dict(shape="spun", height=.40, skirt=(52, 58, 68), cap_color=(112, 122, 136), metal=.88, rough=.34, flutes=64, cuts=1, spin=.55),
            "deck": dict(shape="spun", height=.27, skirt=(58, 65, 76), cap_color=(112, 122, 136), metal=.88, rough=.36, flutes=56, cuts=1, spin=.55),
            "select": dict(shape="fluted", height=.29, skirt=(14, 18, 26), cap_color=(28, 35, 48), cap=.80, flutes=8, rough=.42, coat=.15)}


def _canvas():
    return Image.new("L", (stomp3d.W * K, stomp3d.HT * K), 0)


def _poly(pts):
    m = _canvas()
    ImageDraw.Draw(m).polygon([(x * K, y * K) for x, y in pts], fill=255)
    return m


# ---- the mountain ------------------------------------------------------------------------------------------------
LEFT = [(48, WATER), (74, 329), (96, 317), (124, 279), (143, 267), (170, 231), (187, 221), (214, 189)]
RIGHT = [(214, 189), (232, 211), (247, 219), (272, 251), (292, 263), (318, 297), (344, 310), (374, 337), (400, 345), (424, WATER)]
RIDGE = [(214, 189), (221, 211), (210, 231), (226, 261), (217, 289), (234, 319), (228, WATER)]
SIDE = [(170, 231), (176, 249), (164, 271), (174, 299), (164, 323), (170, WATER)]       # the lower ridge on the lit side
RIB = [(272, 251), (270, 273), (284, 299), (278, 327), (290, WATER)]                    # and one on the dark side


def _mountain(pr):
    body = _poly(LEFT + RIGHT[1:])
    haze = Image.new("L", (1, stomp3d.HT * K), 0)                # it stands in mist: every tone fades towards the water
    for y in range(haze.height):
        t = min(1, max(0, (y / K - 216) / (WATER - 216)))
        haze.putpixel((0, y), int(255 * (1 - .72 * t)))
    haze = haze.resize(body.size)
    lit, dark, mid = (200, 213, 224), (80, 107, 139), (134, 160, 184)
    for tone, pts in ((lit, LEFT + RIDGE[1:]), (dark, RIDGE[::-1] + RIGHT[1:]),
                      (mid, SIDE + [(206, WATER), (200, 311), (206, 287), (196, 261), (190, 237)]),
                      (mid, RIB + [(424, WATER)] + RIGHT[:3:-1])):
        with pr.layer(mask=ImageChops.multiply(ImageChops.multiply(_poly(pts), body), haze)) as d:
            d.rectangle([40, 150, 440, WATER], fill=tone + (255,))
    # engraving: fine even strokes down the dark side, and the edges
    shade = ImageChops.multiply(ImageChops.multiply(_poly(RIDGE[::-1] + RIGHT[1:]), body), haze)
    with pr.layer(opacity=.60, mask=shade) as d:
        for i in range(-10, 60):
            x = 150 + i * 7
            d.line([(x, 171), (x + 150, 371)], fill=INK + (255,), width=1.0, caps=False)
    with pr.layer(opacity=.95, mask=haze) as d:
        d.line(LEFT + RIGHT[1:], fill=INK + (255,), width=1.8)
        d.line(RIDGE, fill=INK + (255,), width=1.3)
        d.line(SIDE, fill=INK + (255,), width=1.0)
    pr.raise_mask(body, 120, 2.4)


def _half_width(depth):
    """Left and right end of the reflection `depth` px under the line (the mountain's own outline, mirrored)."""
    y = WATER - depth
    out = []
    for side in (LEFT, RIGHT):
        for (x0, y0), (x1, y1) in zip(side, side[1:]):
            if min(y0, y1) <= y <= max(y0, y1) and y0 != y1:
                out.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
                break
    return out if len(out) == 2 else None


def _reflection(pr):
    depth, n = 8.0, 0
    while depth < 150:
        ends = _half_width(depth * 1.32)
        if ends:
            a, b = ends
            sway = (0, 7, -4, 5, -7, 3)[n % 6]
            thick = 5.4 - depth * .022
            y = WATER + depth
            with pr.layer(opacity=.95 - depth * .0042) as d:
                d.rounded_rectangle([a + sway, y - thick / 2, b + sway, y + thick / 2], radius=thick / 2, fill=STEEL + (255,))
        depth += 10.5
        n += 1


def _sun(pr):
    x, y, r = 326, 223, 22
    pr.d.ellipse([x - r, y - r, x + r, y + r], fill=SUN + (255,))
    for k, (w, sway) in enumerate(((36, 3), (28, -4), (18, 3), (9, -1))):
        yy = WATER + 66.5 + 10.5 * k
        with pr.layer(opacity=.95 - .12 * k) as d:
            d.rounded_rectangle([x - w / 2 + sway, yy - 2.4, x + w / 2 + sway, yy + 2.4], radius=2.4, fill=SUN + (255,))


def _word(pr):
    cx, w, h = WORD
    m = wordmark.mask(w * K, h * K)
    x0, y0 = cx - w / 2, WATER - h / 2
    half = m.height // 2
    page = _canvas()
    for top, ink, dx in ((True, INK, 0), (False, (184, 199, 214), SHIFT)):
        part = m.crop((0, 0, m.width, half) if top else (0, half, m.width, m.height))
        art = Image.new("RGBA", part.size, ink + (255,))
        art.putalpha(part)
        x, y = x0 - SHIFT / 2 + dx, y0 if top else WATER
        pr.paste(art, x, y)
        page.paste(part, (int(round(x * K)), int(round(y * K))))
        pr.note("DIVIDE " + ("upper" if top else "lower"), (x, y + (0 if top else 4), x + w, y + h / 2 - (4 if top else 0)), None, ink, wide=True)
    pr.raise_mask(page, 127, 1.0)


def _pedal(pr):
    for x, t in zip(KNOB_X, ("RATE", "DEPTH", "LEVEL")):
        pr.text((x, NAME_Y), t, SEMI, 22, INK, track=1.6)
    _sun(pr)
    _mountain(pr)
    _reflection(pr)
    _word(pr)
    for x, t in zip(FOOT_X, ("ACTIVE", "BEND")):
        pr.text((x, 589), t, SEMI, 20, SNOW, track=1.8)
    pr.text((244, 514), "HARMONIC", SEMI, 19, SNOW, track=2.4)
    pr.text((244, 535), "TREMOLO", SEMI, 19, SNOW, track=2.4)
    pr.mark(gc_mark, 244, 579, 104, SNOW)


def _deck(pr, widgets):
    d = pr.d
    x0, y0, w, h = DECK
    line = (62, 88, 126)
    for x, t in zip(COLS, ("TIME", "WAVE", "FEEL")):
        pr.text((x, 37), t, SEMI, 22, INK, track=5)
    for a, b in zip(COLS, COLS[1:]):
        d.line([((a + b) / 2, HEAD_Y + 16), ((a + b) / 2, 456)], fill=line, width=1.3)
    for c in widgets:
        if c.get("label"):
            pr.text(c["label_at"], c["label"], SEMI, 19, SNOW, track=1.1)
    # the Envelope switch: its three words
    x, y = COLS[2], ROWS[1]
    pr.text((x - 80, y + 8), "SLOWER", SEMI, 18.5, SNOW, track=.6)
    pr.text((x + 80, y + 8), "FASTER", SEMI, 18.5, SNOW, track=.6)
    pr.text((x, y + 44), "OFF", SEMI, 18.5, SNOW, track=.6)
    # the picture window: treble stands on the line, bass hangs under it
    x, y, w, h = PICT
    d.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=GLASS + (255,))
    pr.text((x + 14, y + h * .27), "TREBLE", SEMI, 18.5, SNOW, track=1.0, anchor="lm")
    pr.text((x + 14, y + h * .73), "BASS", SEMI, 18.5, (142, 176, 214), track=1.0, anchor="lm")
    pr.text((x + w / 2, y + h + 23), "YOUR SHAPE, SHOWN IN HARMONIC MODE", SEMI, 18.5, (184, 204, 224), track=1.6)


def build(widgets):
    sc = stomp3d.Scene(
        slabs=[dict(id="pedal", rect=list(PEDAL), height=.92, radius=30, color=FROST, color2=NAVY, fade=[WATER - .4, WATER + .4], finish="satin", bevel=.13,
                    jacks=[[-1, 250], [1, 250]]),
               dict(id="deck", rect=list(DECK), height=.40, radius=22, color=FROST, color2=NAVY, fade=[HEAD_Y - .4, HEAD_Y + .4], finish="satin", bevel=.07)],
        styles=styles(), camera=dict(zoom=.985, sy=-.010))
    _pedal(sc.print)
    _deck(sc.print, widgets)
    x, y, w, h = PICT
    sc.screen(x + w / 2, y + h / 2, w, h, (120, 142, 166), bezel=5, height=.05, metal=.7, rough=.35, radius=8)
    skin.scene(sc, widgets, SEMI, window=GLASS, rim=(98, 122, 152), key=(40, 58, 90))
    sc.toggle("env sw", COLS[2], ROWS[1] + 8, (-1, 0, 1), .95)
    return sc
