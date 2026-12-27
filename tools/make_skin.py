#!/usr/bin/env python3
"""Divide skin: writes the Plugin Skins folder (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

  PEDAL   the pedal (Rate, Depth, Level, two footswitches) and its deck: three Q-Link columns of four.
  BENT    the circuit-bent board (tools/bent_board.py + tools/bent_spec.py), two Q-Link columns.

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--scene <dir>]
MIT, (c) 2026 GreasyCratez.
"""
import argparse
import json
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, button_data, knob_overlay_data, overlay_component)  # noqa: E402
import bent_board  # noqa: E402
import bent_spec   # noqa: E402
import face3d as F  # noqa: E402
import stomp3d     # noqa: E402
import skin        # noqa: E402

CHASSIS = os.path.join(HERE, "chassis")
CH = None
FONT_SEMI = F.SEMI
VALUE_COL = (226, 238, 248)
SS = 4

PARAMS = ["Level", "Rate", "Depth", "Tone", "Symmetry", "Shape", "Mode", "Multiply", "Sense", "Envelope", "Clock", "Active",
          "Split", "Sag", "Chase", "Steps", "Bleed", "Bias", "Lamp", "Bend"]
P = {n: i for i, n in enumerate(PARAMS)}
CHOICES = {"Shape": ["Saw", "Rev Saw", "Square", "Triangle", "Sine", "Hyper", "Rev Hyper", "Random"],
           "Mode": ["Volume", "Harmonic", "Bass", "Treble"], "Multiply": ["x1", "x2", "x4"],
           "Envelope": ["Slower", "Off", "Faster"], "Clock": ["Free", "MPC"], "Lamp": ["Stock", "Mirror", "Offset"]}
BOOLS = ["Active", "Bend"]

# Q-Link columns of the PEDAL page, top to bottom (the same map as 0.1.0)
COLUMNS = [["Rate", "Multiply", "Clock", "Symmetry"], ["Mode", "Shape", "Depth", "Tone"], ["Sense", "Envelope", "Level", "Active"]]

DEMO = {"Level": .8, "Rate": .65, "Depth": .53, "Tone": .5, "Symmetry": .5, "Shape": 4 / 7, "Mode": 1 / 3, "Multiply": 0,
        "Sense": .36, "Envelope": .5, "Clock": 0, "Active": 1, "Bend": 0}
DEMO_TEXT = {"Level": "0 dB", "Rate": "2.00 Hz", "Depth": "53 %", "Tone": "50 %", "Symmetry": "50 %", "Shape": "Sine", "Sense": "36 %"}
DEMO2 = {"Shape": 0, "Mode": 1, "Multiply": 1, "Envelope": 1, "Clock": 1, "Active": 0, "Bend": 1, "Rate": .1, "Depth": .9, "Level": 1.0, "Symmetry": .2}
DEMO2_TEXT = {"Shape": "Saw", "Rate": "0.16 Hz", "Depth": "90 %", "Level": "12 dB", "Symmetry": "23 %"}


def H(name):
    return "Parameter %d" % P[name]


def font(size):
    return ImageFont.truetype(FONT_SEMI, size)


# ------------------------------------------------------------------------------------------------------------------
# The live picture: what the oscillator in src/Divide.cpp does to the two bands
# ------------------------------------------------------------------------------------------------------------------
def band_gains(shape, cycles=4, sr=44100, rate=2.0, skip=1):
    """(treble, bass) gain, 0..1, over `cycles` turns at the default Rate: the plugin's own oscillator, random generator
    and lamp smoothing, Mode Harmonic, Depth 100 %, Symmetry 50 %, no bends."""
    phase, rnd, rng, mod, out = 0.0, 0.0, 4711, 0.0, []
    n = int(sr / rate)
    for i in range(n * (skip + cycles)):
        phase += rate / sr
        if phase >= 1:
            phase -= 1
            rng = (1664525 * rng + 1013904223) & 0xffffffff
            rnd = (rng >> 8) / 8388608 - 1
        u = phase
        tri = 1 - abs(2 * u - 1)
        if shape == 0:
            v = u
        elif shape == 1:
            v = 1 - u
        elif shape == 2:
            v = 1.0 if u < .5 else 0.0
        elif shape == 3:
            v = tri
        elif shape == 4:
            y = 1 - 4 * abs(u - .5)
            v = .5 + .5 * y * (1.5 - .5 * y * y)
        elif shape == 5:
            v = tri ** 3
        elif shape == 6:
            v = 1 - (1 - tri) ** 3
        else:
            v = .5 + .5 * rnd
        mod += (v - mod) * (750 if v > mod else 285) / sr
        if i >= n * skip:
            out.append((1 - (1 - mod), 1 - mod))
    return out


def wave_strip(w, h):
    """Treble stands on the waterline, bass hangs below it; one frame per Shape."""
    frames = len(CHOICES["Shape"])
    strip = Image.new("RGBA", (w, h * frames), (0, 0, 0, 0))
    mid, amp = h / 2, h / 2 - 7
    for f in range(frames):
        g = band_gains(f)
        im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        n = w * SS
        up, dn = [], []
        for x in range(n):
            t, b = g[min(len(g) - 1, x * len(g) // n)]
            up.append((x, (mid - 2 - amp * t) * SS))
            dn.append((x, (mid + 2 + amp * b) * SS))
        for pts, y0, body, edge in ((up, mid - 2, (206, 224, 238, 92), (232, 241, 248, 255)), (dn, mid + 2, (74, 112, 160, 120), (132, 170, 212, 255))):
            lay = Image.new("RGBA", im.size, edge[:3] + (0,))
            d = ImageDraw.Draw(lay)
            d.polygon(pts + [(n, y0 * SS), (0, y0 * SS)], fill=body)
            d.line(pts, fill=edge, width=int(2.2 * SS), joint="curve")
            im.alpha_composite(lay)
        ImageDraw.Draw(im).line([(0, mid * SS), (n, mid * SS)], fill=F.CORAL + (255,), width=int(1.6 * SS))
        strip.paste(im.resize((w, h), Image.LANCZOS), (0, f * h))
    return strip


# ------------------------------------------------------------------------------------------------------------------
# Layout table (FLAT page positions; tools/face3d.py builds the 3D scene from it)
# ------------------------------------------------------------------------------------------------------------------
def word_pill(text, size, pill_h=32, track=.5, pill_w=0):
    """A printed choice; the chosen one sits in a slim coral pill (the touch area round it stays finger size)."""
    def draw(w, on):
        f = ImageFont.truetype(FONT_SEMI, int(size * SS))
        tw = stomp3d.text_width(FONT_SEMI, int(size * SS), text, track * SS)
        ink = F.INK if on else F.SNOW
        im = Image.new("RGBA", (w["w"] * SS, w["h"] * SS), (F.CORAL if on else ink) + (0,))
        d = ImageDraw.Draw(im)
        cx, cy = im.width / 2, im.height / 2
        if on:
            pw = pill_w * SS or max(tw + 14 * SS, 46 * SS)
            d.rounded_rectangle([cx - pw / 2, cy - pill_h * SS / 2, cx + pw / 2, cy + pill_h * SS / 2], radius=8 * SS, fill=F.CORAL + (255,))
        x = cx - tw / 2
        for c in text:
            d.text((x, cy + size * SS * .35), c, font=f, fill=ink + (255,), anchor="ls")
            x += f.getlength(c) + track * SS
        return im.resize((w["w"], w["h"]), Image.LANCZOS)
    return draw


def face_widgets():
    wg = []
    for p, x in zip(("Rate", "Depth", "Level"), F.KNOB_X):
        wg.append(dict(kind="knob", id="face " + p, param=p, cx=x, cy=F.KNOB_Y, wy=None, size=F.CASE_KNOB, style="case"))
    for p, x, lit, off in (("Active", F.FOOT_X[0], (158, 206, 255), (34, 56, 88)), ("Bend", F.FOOT_X[1], (255, 72, 40), (78, 24, 20))):
        wg.append(dict(kind="led", param=p, cx=x, cy=F.LAMP_Y, r=9.5, colors=[lit], off=off, strip="led_%s.png" % p.lower(), frames=2))
        wg.append(dict(kind="stomp", id="stomp " + p, param=p, cx=x, cy=F.FOOT_Y, size=F.FOOT_D))

    def knob(p, c, r, style="deck", size=F.DECK_KNOB):
        x, y = F.COLS[c], F.ROWS[r]
        wg.append(dict(kind="knob", param=p, cx=x + F.KX, cy=y, wx=x + F.VX, wy=y + 15, size=size, style=style, ww=F.WIN_W, wh=F.WIN_H,
                       label=p.upper(), label_at=(x + F.VX, y - 18)))

    def key(p, c, r, off, on, lit):
        x, y = F.COLS[c], F.ROWS[r]
        wg.append(dict(kind="button", param=p, cx=x, cy=y + 9, w=124, h=50, sizes=[21], text=off, text_on=on, lit=lit, ink=F.SNOW, ink_on=F.INK,
                       off="key_%s_off.png" % p.lower(), on="key_%s_on.png" % p.lower(), pad=10, pad_y=10, pure=1.0, glow=.42, label=p.upper(), label_at=(x, y - 33)))

    def word(p, i, x, y, w, h, img):
        opts = CHOICES[p]
        text, size, pill_w = (opts[i].upper(), 20, 102) if p == "Mode" else (opts[i], 22, 0)
        wg.append(dict(kind="legend", param=p, idx=i, n=len(opts), x=x - w / 2, y=y - h / 2, w=w, h=h, text=text, size=size, track=.5,
                       draw_img=word_pill(text, size, pill_w=pill_w), img=img))

    knob("Rate", 0, 0)
    x, y = F.COLS[0], F.ROWS[1]
    for i in range(3):
        word("Multiply", i, x + (i - 1) * 68, y + 9, 64, 48, "mult_%d" % i)
    wg[-1].update(label="MULTIPLY", label_at=(x, y - 33))
    key("Clock", 0, 2, "FREE", "MPC", (134, 168, 198))
    knob("Symmetry", 0, 3)

    x = F.COLS[1]                                       # a 2 x 2 block of the same legend keys
    for i in range(4):
        word("Mode", i, x + (-57, 57)[i % 2], (108, 156)[i // 2], 112, 48, "mode_%d" % i)
    wg[-1].update(label="MODE", label_at=(x, 75))
    knob("Shape", 1, 1, "select", F.SEL_KNOB)
    knob("Depth", 1, 2)
    knob("Tone", 1, 3)

    knob("Sense", 2, 0)
    wg.append(dict(kind="note", param="Envelope", label="ENVELOPE", label_at=(F.COLS[2], F.ROWS[1] - 35)))
    knob("Level", 2, 2)
    key("Active", 2, 3, "OFF", "ON", (134, 168, 198))
    return wg


def extra_widgets():
    """The parts that are ours to place: the Envelope lever with its touch areas, the picture."""
    film, frames, box = CH.patch("tog", "env sw")
    out = [dict(kind="film", name="envelope lever", param="Envelope", box=box, strip="tog_envelope.png", frames=frames, film=film)]
    x, y = F.COLS[2], F.ROWS[1] + 8
    for i in range(3):
        out.append(dict(kind="hot", param="Envelope", idx=i, n=3, box=CH.rect(x - 114 + i * 76, y - 28, 76, 60)))
    px, py, pw, ph = F.PICT
    b = CH.rect(px + 88, py + 3, pw - 100, ph - 6)
    out.append(dict(kind="film", name="shape picture", param="Shape", box=b, strip="shapes.png", frames=8, film=wave_strip(b[2], b[3])))
    return out


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
R = "%d %d %d %d"
BGC = "ff5e4330"                                       # the desk's brown, so a late picture never flashes grey


def film_image(image, frames):
    return obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", image), ("numFrames", frames), ("handleName", "Data"))


def is_deck(w):
    return w.get("cx", w.get("x", 0)) > F.DECK[0] and not str(w.get("id", "")).startswith(("face", "stomp"))


def frames_of(face, extra):
    parts = [w for w in face if is_deck(w)] + [w for w in extra if w["kind"] == "hot"]
    return [skin.qrect(parts, c, pad=5, ch=CH) for c in COLUMNS]


def build_tui(face, extra, cell_defs):
    defs = list(cell_defs.items())
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), BGC)))
    children = []
    for w in extra:
        if w["kind"] == "film":
            children.append(entry(w["name"], "Image", film_image(w["strip"], w["frames"]), R % tuple(w["box"]), "No", "Hide", "Always", remap=[("Data", H(w["param"]))]))
    order = {"led": 0, "knob": 1, "legend": 2, "button": 3, "stomp": 4}
    for w in sorted(face, key=lambda w_: order[w_["kind"]]):
        remap = [("Data", H(w["param"]))]
        if w["kind"] == "legend":
            children.append(entry("%s %d" % (w["param"], w["idx"]), "Button", button_data(w["img"] + "_on.png", w["img"] + "_off.png", w["idx"], w["n"]),
                                  R % (w["x"], w["y"], w["w"], w["h"]), "No", "Hide", "Always", remap=remap))
        else:
            children.append(skin.entry_for(w, H, remap))
    for w in extra:
        if w["kind"] == "hot":
            children.append(entry("%s hot %d" % (w["param"], w["idx"]), "Button", button_data("clear.png", "clear.png", w["idx"], w["n"]),
                                  R % tuple(w["box"]), "No", "Hide", "Always", remap=[("Data", H(w["param"]))]))
    rects = frames_of(face, extra)
    tabs = [obj(("version", 1), ("tabName", "PEDAL"), ("fnKeyIndex", 0), ("fnKeySubIndex", 0),
                ("componentDefinition", component_definition([], children, BGC, bg_image="bg_pedal.png")), ("qlinkBoundsData", rects))]
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    defs.extend(bdefs.items())
    tabs.append(obj(("version", 1), ("tabName", "BENT"), ("fnKeyIndex", 1), ("fnKeySubIndex", 0),
                    ("componentDefinition", component_definition([], bchildren, "ff13213e", bg_image="bg_bent.png")), ("qlinkBoundsData", brects)))
    replacements = [obj(("key", H(n)), ("value", list(c))) for n, c in CHOICES.items()]
    replacements += [obj(("key", H(n)), ("value", ["Off", "On"])) for n in BOOLS]
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", replacements), ("info", obj(("version", 1), ("type", "CompleteDescription"))), ("tabs", tabs))
    return obj(("pageData", page)), rects


def build_qlinks():
    def qmap(cols):
        m = {}
        for c, params in enumerate(cols):
            for r, p in enumerate(params):
                m[13 + c - 4 * r] = P[p]
        return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))

    entries = [obj(("Tab", 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(COLUMNS))),
               obj(("Tab", 2), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(bent_spec.qlink_columns(bent_spec.SPEC))))]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))), ("Program Mode Q-Links", qmap(COLUMNS)))


# ------------------------------------------------------------------------------------------------------------------
def render_preview(bg, face, extra, assets, rects=(), demo=None, texts=None):
    norm = lambda p: float((demo or {}).get(p, DEMO.get(p, 0)))  # noqa: E731
    text = {**DEMO_TEXT, **(texts or {})}
    im = bg.convert("RGBA")
    for w in extra:
        if w["kind"] == "film":
            im.alpha_composite(stomp3d.frame(assets[w["strip"]], int(round(norm(w["param"]) * (w["frames"] - 1))), w["frames"]), tuple(w["box"][:2]))
    for w in face:
        if w["kind"] == "legend":
            on = int(round(norm(w["param"]) * (w["n"] - 1))) == w["idx"]
            im.alpha_composite(assets[w["img"] + ("_on.png" if on else "_off.png")], (w["x"], w["y"]))
        else:
            skin.preview(im, w, assets, norm, text.get(w["param"], ""), font(21), VALUE_COL)
    for q in rects:
        x, y, w_, h = map(int, q.split())
        ImageDraw.Draw(im).rounded_rectangle([x, y, x + w_, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def check_params(params_json):
    with open(params_json, encoding="utf-8") as f:
        params = json.load(f)["params"]
    names = [p["name"] for p in params]
    if names != PARAMS:
        sys.exit("make_skin: the plugin's parameters are %s, the skin expects %s" % (names, PARAMS))
    for p in params:
        if p["name"] in CHOICES and p.get("choices") and p["choices"] != CHOICES[p["name"]]:
            sys.exit("make_skin: choices of %s differ: %s" % (p["name"], p["choices"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    ap.add_argument("--scene", help="only write the 3D scene for tools/stomp3d/bake.py into this folder")
    a = ap.parse_args()
    check_params(a.params)
    if a.scene:
        # the bake's legibility gate reads the choices as words (width, size, neighbours), not as pictures
        F.build([{k: v for k, v in w.items() if k != "draw_img"} for w in face_widgets()]).export(a.scene)
        return
    global CH
    CH = stomp3d.Chassis(CHASSIS)
    face = skin.place(CH, [w for w in face_widgets() if w["kind"] != "note"])
    extra = extra_widgets()
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    line = dict(color=(232, 241, 248), edge=(6, 10, 20, 170))
    pointers = {"case": dict(line, width=5.4, r0=.20, r1=.86), "deck": dict(line, width=4.4, r0=.18, r1=.86),
                "select": dict(color=(255, 112, 80), width=5.0, edge=(4, 6, 12, 190), r1=.66)}
    skin.save_parts(CH, face, save, pointers, FONT_SEMI)
    for w in extra:
        if w["kind"] == "film":
            save(w["strip"], w["film"])
    bg = CH.background()
    bg.convert("RGB").save(os.path.join(a.out, "bg_pedal.png"), optimize=True)
    bg_bent = bent_board.render_page(bent_spec.SPEC)
    bg_bent.save(os.path.join(a.out, "bg_bent.png"), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)

    tui, rects = build_tui(face, extra, dict(skin.defs(face, VALUE_COL, height=25.0)))
    for name, data in (("TUI.json", tui), ("Q-Links.json", build_qlinks())):
        with open(os.path.join(a.out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(dump_json(data) + "\n")

    if a.preview:
        if os.path.isdir(a.preview):
            shutil.rmtree(a.preview)
        os.makedirs(a.preview)
        bent = lambda: bent_board.page_with_widgets(bg_bent, bent_spec.SPEC, assets, bent_spec.DEMO)  # noqa: E731
        for name, im in (("PEDAL (clean)", render_preview(bg, face, extra, assets)), ("PEDAL (Q-Links)", render_preview(bg, face, extra, assets, rects)),
                         ("PEDAL (bent, bypassed)", render_preview(bg, face, extra, assets, (), DEMO2, DEMO2_TEXT)), ("BENT", bent())):
            im.convert("RGB").save(os.path.join(a.preview, "Divide - %s.png" % name))
    total = sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), total / 1024))


if __name__ == "__main__":
    main()
