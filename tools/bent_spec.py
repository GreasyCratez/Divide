"""bent_spec.py - Divide's BENT page: what goes on the waterline board (drawn by tools/bent_board.py, the family's shared
board; this file only says what is on this plugin's board).

The board is the tremolo's workings, laid out like the pedal: a waterline cuts it in two. Above it the treble half, below
it the bass half, each a filter capacitor and an opto cell (a lamp shining on a photocell in a dark tube). The oscillator
sits on the line and drives both lamps. The bends:
  SPLIT   the crossover trimmer wound up          -> more of the sound counts as bass
  SAG     a fat capacitor across the lamps        -> they light and dim lazily
  CHASE   a delay line to the second channel      -> left and right swing apart
  STEPS   a resistor ladder in the oscillator     -> the swing moves in stairs
  BLEED   a clip lead from one cell to the other  -> the two bands stop working against each other
  BIAS    the lamps' idle trimmer                 -> the lamps never go quite dark
  LAMP    STOCK / MIRROR (upside down) / OFFSET (one channel a quarter turn late)
  BEND    the toggle that switches all of it in (down = the stock pedal)
Waterline solder mask (steel blue above, deep navy below), a mountain goat in the copper, REV GC-144.

Q-Links in COLUMNS (the house direction): the shared bent_board.py draws two rows of four panels, so this file
registers a two-column layout at run time (as other plugins of the family do); bent_board.py stays byte-identical.
"""
from PIL import Image, ImageDraw

import bent_board as bb

WATER = 314

# ---- the two-tone mask: the board is drawn once in each colour and joined at the waterline --------------------------
bb.MASKS["waterline"] = dict(sub=(30, 52, 78), pour=(60, 92, 126), hi=(76, 110, 146), hi2=(112, 146, 180), hatch=(98, 132, 166),
                             panel=(10, 18, 36), line=(196, 214, 230), dim=(196, 212, 230), edge=(16, 28, 46), bevel=(130, 160, 190))
bb.MASKS["undertow"] = dict(sub=(8, 14, 30), pour=(20, 34, 66), hi=(32, 52, 94), hi2=(56, 84, 134), hatch=(46, 74, 122),
                            panel=(10, 18, 36), line=(196, 214, 230), dim=(176, 196, 224), edge=(6, 10, 24), bevel=(60, 88, 132))
_board = bb.render_board


def _render_board(mask, bd, mascot, seed=5):
    img = _board(mask, bd, mascot, seed)
    if mask == "waterline":
        low = _board("undertow", bd, mascot, seed)
        y = bb.P(WATER)
        img.paste(low.crop((0, y, low.width, low.height)), (0, y))
        d = ImageDraw.Draw(img)
        for x0, x1 in ((bb.P(16), bb.P(384)), (bb.P(896), bb.P(bb.W - 16))):     # a printed line where nothing stands on it
            d.line([(x0, y), (x1, y)], fill=(150, 178, 206), width=bb.PW(1.4))
    return img


bb.render_board = _render_board

# ---- the goat ------------------------------------------------------------------------------------------------------
_mascot = bb.mascot_mask


def _mascot_mask(kind, x, y, s=1.0):
    if kind != "goat":
        return _mascot(kind, x, y, s)
    m = Image.new("L", (bb.W * bb.K, bb.H * bb.K), 0)
    d = ImageDraw.Draw(m)
    at = lambda px, py: (bb.P(x + px * s), bb.P(y + py * s))  # noqa: E731
    poly = lambda pts, fill=255: d.polygon([at(*p) for p in pts], fill=fill)  # noqa: E731
    cur = lambda a, b, c, e: [tuple(q) for q in bb.bezier(a, b, c, e, 24)]  # noqa: E731
    # body with the shaggy chest and belly, standing side-on, head to the right
    poly(cur((24, 74), (34, 58), (64, 62), (84, 60)) + cur((84, 60), (98, 58), (104, 46), (110, 34)) + [(128, 40), (132, 52)]
         + cur((132, 52), (134, 74), (130, 90), (120, 106)) + [(112, 98), (106, 108), (98, 99), (90, 108), (82, 99), (74, 107), (66, 98), (56, 106), (48, 98)]
         + cur((48, 98), (34, 106), (20, 96), (24, 74)))
    poly([(26, 72), (14, 66), (16, 78), (24, 84)])                                                                     # tail
    # head, ear, beard
    poly([(108, 38), (116, 26), (130, 24), (150, 38), (154, 46), (148, 52), (134, 52), (120, 54)])
    poly([(116, 32), (100, 30), (98, 36), (112, 40)])
    poly([(134, 50), (146, 51), (141, 72), (137, 62), (132, 66)])
    # two horns sweeping back
    poly(cur((128, 27), (126, 4), (108, -10), (84, -8)) + cur((84, -8), (102, -2), (112, 10), (116, 29)))
    # legs, planted on the crag
    for a, b, c, e in (((30, 90), (46, 94), (38, 120), (27, 120)), ((52, 96), (64, 98), (58, 126), (49, 126)),
                       ((94, 98), (106, 98), (103, 124), (93, 124)), ((110, 98), (122, 94), (124, 118), (114, 118))):
        poly([a, b, c, (c[0] + 1, 146), (e[0] - 1, 146), e])
    poly([(4, 152), (30, 147), (62, 150), (92, 146), (128, 148), (150, 154), (132, 166), (112, 184), (92, 176), (66, 194), (44, 174), (20, 168)])
    d.ellipse([at(131, 33), at(136, 38)], fill=0)                                                                       # eye
    return m, [], []


bb.mascot_mask = _mascot_mask

# ---- the two-column layout -----------------------------------------------------------------------------------------
COL_X = (40, 962)                 # left / right column of panels
ROW_Y = (44, 186, 328, 470)       # the four panels of a column, top to bottom


def _slot_box(row, col):
    """row 0 = the left column (spec "top"), row 1 = the right column (spec "bottom"); col = place, top to bottom."""
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


_layout = bb.control_layout


def _control_layout(ctl, row, col):
    out = _layout(ctl, row, col)
    for wd in out:
        if wd["kind"] == "bseg":                                  # the shared board's 40 px segments: finger size
            wd.update(y=wd["y"] - 4, h=48)
    return out


bb.control_layout = _control_layout
bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)


def qlink_columns(spec):
    """The two Q-Link banks as columns, top to bottom (parameter names)."""
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


LPAD = bb.SLOT_W + 14
RPAD = -14


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


# ---- the parts -----------------------------------------------------------------------------------------------------
IN, LFO, OUT = (440, WATER), (646, WATER), (846, WATER)          # three chips on the line
HI, LO = (690, 186), (690, 442)                                  # the opto cells, treble and bass
XO = (440, 186)                                                  # the crossover trimmer


def opto(d, cx, cy, name, light):
    """A cut-open tube: a lamp on the left shining on a photocell on the right."""
    x0, x1, h = cx - 62, cx + 62, 25
    d.rounded_rectangle([bb.P(x0), bb.P(cy - h), bb.P(x1), bb.P(cy + h)], radius=bb.P(10), fill=(18, 19, 23), outline=(92, 98, 108), width=bb.PW(1.6))
    d.rounded_rectangle([bb.P(x0 + 6), bb.P(cy - h + 6), bb.P(x1 - 6), bb.P(cy + h - 6)], radius=bb.P(7), fill=(34, 36, 42))
    d.polygon([(bb.P(cx - 32), bb.P(cy - 6)), (bb.P(cx + 28), bb.P(cy - 16)), (bb.P(cx + 28), bb.P(cy + 16)), (bb.P(cx - 32), bb.P(cy + 6))], fill=tuple(int(v * .42 + 20) for v in light))
    r = 9
    d.ellipse([bb.P(cx - 36 - r), bb.P(cy - r), bb.P(cx - 36 + r), bb.P(cy + r)], fill=light, outline=tuple(int(v * .5) for v in light), width=bb.PW(1.2))
    d.ellipse([bb.P(cx - 41), bb.P(cy - 5), bb.P(cx - 36), bb.P(cy)], fill=(255, 250, 240))
    bb.ldr(d, cx + 36, cy, 13)
    for sx in (-1, 1):
        for sy in (-7, 7):
            bb.leads(d, (cx + sx * 62, cy + sy), (cx + sx * 74, cy + sy), 2.2)
    bb.silk_text(d, (cx, cy + h + 13 if cy > WATER else cy - h - 13), name, 14, anchor="mm")


def parts(d, lyr):
    _ = lyr
    bb.dip(d, IN[0], IN[1], 8, 88, 40, ("INPUT", "SPLIT"), print_size=13)
    bb.dip(d, LFO[0], LFO[1], 14, 150, 46, ("OSCILLATOR", "8 SHAPES"), print_size=14)
    bb.dip(d, OUT[0], OUT[1], 8, 80, 40, ("MIX", "L + R"), print_size=13)
    opto(d, HI[0], HI[1], "TREBLE CELL", (232, 240, 248))
    opto(d, LO[0], LO[1], "BASS CELL", (255, 120, 76))
    bb.trimpot(d, XO[0], XO[1], 28, 50)
    bb.silk_text(d, (XO[0] + 22, XO[1] - 7), "358 Hz", 13)
    bb.film_box(d, 552, 186, 50, 24, "HIGH", (72, 118, 160))
    bb.film_box(d, 552, 442, 50, 24, "LOW", (26, 62, 118))
    bb.electrolytic(d, 406, 396, 16, "", (24, 26, 34))
    bb.resistor(d, 424, 512, 520)
    bb.silk_text(d, (446, 534), "LADDER", 13)
    bb.trimpot(d, 846, 442, 28, 120)
    bb.silk_text(d, (846, 468), "IDLE", 13, anchor="mm")


SPEC = dict(
    mask="waterline",
    title="DIVIDE",
    rev="REV GC-144",
    mascot=("goat", 800, 66, 0.80),
    seed=144,
    top=[
        dict(kind="knob", param="Split", name="Split", pad_dx=LPAD, to=(426, 186),
             path=[lpad(0), (392, lpad(0)[1]), (408, 186), (426, 186)]),
        dict(kind="knob", param="Sag", name="Sag", pad_dx=LPAD, to=(390, 396),
             path=[lpad(1), (346, lpad(1)[1]), (362, lpad(1)[1] + 16), (362, 380), (378, 396), (390, 396)]),
        dict(kind="knob", param="Chase", name="Chase", pad_dx=LPAD, to=(604, 348),
             path=[lpad(2), (484, lpad(2)[1]), (500, lpad(2)[1] - 16), (500, 394), (516, 378), (588, 378), (604, 362), (604, 348)]),
        dict(kind="knob", param="Steps", name="Steps", pad_dx=LPAD, to=(424, 520),
             path=[lpad(3), (366, lpad(3)[1]), (382, lpad(3)[1] - 16), (382, 536), (398, 520), (424, 520)]),
    ],
    bottom=[
        dict(kind="knob", param="Bleed", name="Bleed", pad_dx=RPAD, to=(764, 179),
             path=[rpad(0), (796, rpad(0)[1]), (780, 46), (780, 163), (764, 179)]),
        dict(kind="knob", param="Bias", name="Bias", pad_dx=RPAD, to=(860, 442),
             path=[rpad(1), (948, 236), (932, 252), (932, 426), (916, 442), (860, 442)]),
        dict(kind="seg", param="Lamp", name="Lamp", options=["Stock", "Mirror", "Offset"]),
        dict(kind="toggle", param="Bend", name="BEND"),
    ],
    traces=[
        [(440, 200), (440, 282)],                                             # trimmer to the input chip
        [(473, 282), (473, 236), (490, 219), (510, 219), (526, 203), (526, 186)],    # up to the treble half
        [(473, 346), (473, 410), (489, 426), (510, 426), (526, 442)],         # and the same path mirrored: the bass half
        [(577, 186), (616, 186)],
        [(577, 442), (616, 442)],
        [(646, 280), (646, 211)],                                             # the oscillator drives both lamps
        [(646, 348), (646, 417)],
        [(764, 193), (800, 229), (816, 245), (816, 282)],                     # both cells into the mixer
        [(764, 435), (800, 399), (816, 383), (816, 346)],
        [(512, 520), (612, 520), (628, 504), (628, 449)],
    ],
    parts=parts,
    tape=[],
    wires=[
        ((422, 396), (440, 404), (450, 380), (429, 346), (236, 236, 236)),
        ((603, 282), (580, 236), (500, 236), (456, 282), (240, 200, 40)),
    ],
    leads=[((740, 214), (740, 414), 75, -75, (220, 62, 44), 40)],
    glue=[(406, 384, 17, 9)],
    kapton=[(552, 442, 26, 15, 8, 21)],
    sticker=(846, 516),
    notes=[
        (392, 128, "more goes under", 19, -3),
        (352, 420, "lazy lamps", 18, -3),
        (520, 468, "swing apart", 19, -3),
        (404, 556, "stairs", 19, -3),
        (590, 96, "let them talk", 19, 3),
        (842, 394, "never dark", 18, -4),
    ],
    arrows=[],
    skulls=[(356, 60, 10)],
    stars=[(560, 60), (930, 560)],
    tag=(690, 512),
    legend=(560, 566),
)

PRODUCT = "Divide"
TABS = ["PEDAL", "BENT"]
ACTIVE = 1
DEMO = {"Split": (0.4, "40 %"), "Sag": (0.55, "55 %"), "Chase": (0.7, "70 %"), "Steps": (0.0, "0 %"),
        "Bleed": (0.25, "25 %"), "Bias": (0.3, "30 %"), "Lamp": (1, ""), "Bend": (1, "")}
