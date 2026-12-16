#!/usr/bin/env python3
"""Generates the SponkTrinkets resource pack: 3D models, textures and item definitions for every trinket,
then zips it, prints the zip's sha1 and renders preview.png / docs/paladin.png.
Usage: python3 tools/make_pack.py [output_dir]      (needs Pillow and numpy)

Models are built from boxes in model units (16 = one block). How each item sits in hand / inventory / item frames
is the *_DISPLAY tables below: tweak those numbers and re-run."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

HERE = Path(__file__).resolve().parent
RP = Path(sys.argv[1] if len(sys.argv) > 1 else "sponktrinkets-resourcepack")
shutil.rmtree(RP, ignore_errors=True)
NS = RP / "assets/sponktrinkets"
TEX = NS / "textures/item"
MOD = NS / "models/item"
ITEMS = NS / "items"
for p in (TEX, MOD, ITEMS):
    p.mkdir(parents=True, exist_ok=True)
for old in list(TEX.glob("*.png")) + list(TEX.glob("*.mcmeta")):
    old.unlink()

F = "/usr/share/fonts/truetype/dejavu/"
RED = (200, 30, 40)
GOLD = (214, 176, 92)
SILVER = (205, 205, 212)
BLACK = (21, 19, 22)

# =================================================================== cigarette atlas (64x64, 4px per uv unit)
CIG_COLS = ["filter", "band", "paper", "print", "ash", "ember", "tobacco", "char", "filter_end"]
COL = {name: i for i, name in enumerate(CIG_COLS)}


def cig_atlas(c):
    """c: colours for filter, filter_speck, band, band_hi, paper, filter_end, filter_end_hi."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    px = img.load()

    def column(k, fn):
        for x in range(4):
            for y in range(64):
                px[4 * k + x, y] = fn(x, y) + (255,)

    shade = lambda base, x: tuple(max(0, min(255, int(ch * (1.18, 1.05, 0.95, 0.8)[x]))) for ch in base)
    column(COL["filter"], lambda x, y: shade(c["filter"] if (x + y) % 5 else c["filter_speck"], x))
    column(COL["band"], lambda x, y: shade(c["band"] if y % 4 else c["band_hi"], x))
    column(COL["paper"], lambda x, y: shade(c["paper"], x))
    column(COL["print"], lambda x, y: shade(c["paper"], x))
    column(COL["ash"], lambda x, y: shade((196, 192, 186) if (x * 3 + y) % 4 else (224, 220, 214), x))
    column(COL["ember"], lambda x, y: ((255, 214, 96) if (x + y) % 3 == 0 else (255, 120, 24) if (x + y) % 3 == 1
                                       else (222, 60, 20)))
    column(COL["tobacco"], lambda x, y: (122, 82, 46) if (x + y) % 3 else (160, 116, 70))
    column(COL["char"], lambda x, y: shade((66, 60, 56) if (x + y) % 3 else (40, 36, 34), x))
    column(COL["filter_end"], lambda x, y: c["filter_end_hi"] if (x in (1, 2)) else c["filter_end"])
    return img


def seg(y0, y1, mat, side_mat=None, down=None, up=None, rotation=None, thick=1.0):
    k = COL[mat]
    ks = COL[side_mat] if side_mat else k
    v0, v1 = round(16 - y1, 4), round(16 - y0, 4)
    faces = {
        "north": {"uv": [k, v0, k + 1, v1], "texture": "#cig"},
        "south": {"uv": [ks, v0, ks + 1, v1], "texture": "#cig"},
        "east": {"uv": [k, v0, k + 1, v1], "texture": "#cig"},
        "west": {"uv": [k, v0, k + 1, v1], "texture": "#cig"},
    }
    if down:
        faces["down"] = {"uv": [COL[down], 0, COL[down] + 1, 1], "texture": "#cig"}
    if up:
        faces["up"] = {"uv": [COL[up], 0, COL[up] + 1, 1], "texture": "#cig"}
    lo, hi = round(8 - thick / 2, 4), round(8 + thick / 2, 4)
    e = {"from": [lo, round(y0, 4), lo], "to": [hi, round(y1, 4), hi], "faces": faces}
    if rotation:
        e["rotation"] = rotation
    return e


def cigarette_elements(paper_len, tip, filter_len, band_len, bottom, thick=1.0):
    """tip: 'unlit', 'lit' or 'butt'."""
    y = bottom
    els = [seg(y, y + filter_len, "filter", down="filter_end", thick=thick)]
    y += filter_len
    if band_len:
        els.append(seg(y, y + band_len, "band", thick=thick))
        y += band_len
    if tip == "unlit":
        els.append(seg(y, y + paper_len, "paper", side_mat="print", up="tobacco", thick=thick))
    elif tip == "lit":
        body = paper_len - 0.7
        els.append(seg(y, y + body, "paper", side_mat="print" if body > 4 else None, thick=thick))
        els.append(seg(y + body, y + body + 0.35, "ash", thick=thick))
        els.append(seg(y + body + 0.35, y + paper_len, "ember", up="ember", thick=thick))
    else:  # butt: short charred stub, bent over
        els.append(seg(y, y + 0.4, "paper", thick=thick))
        els.append(seg(y + 0.4, y + 0.9, "char", up="char",
                       rotation={"angle": -22.5, "axis": "z", "origin": [8, y + 0.4, 8]}, thick=thick))
    return els


CIG_DISPLAY = {
    "gui": {"rotation": [30, 45, -45], "translation": [0, 0, 0], "scale": [1.25, 1.25, 1.25]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
    "fixed": {"rotation": [0, 0, -45], "translation": [0, 0, 0], "scale": [1, 1, 1]},
    # held between the fingers / up to the mouth in the spyglass pose
    "thirdperson_righthand": {"rotation": [0, -90, 55], "translation": [0, 2.5, 0.5], "scale": [0.6, 0.6, 0.6]},
    "thirdperson_lefthand": {"rotation": [0, 90, -55], "translation": [0, 2.5, 0.5], "scale": [0.6, 0.6, 0.6]},
    "firstperson_righthand": {"rotation": [0, -90, 25], "translation": [1.13, 3.2, 1.13], "scale": [0.68, 0.68, 0.68]},
    "firstperson_lefthand": {"rotation": [0, 90, -25], "translation": [1.13, 3.2, 1.13], "scale": [0.68, 0.68, 0.68]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 12, 0], "scale": [1, 1, 1]},
}

MODELS = {}


def build_cigarette(brand, colours, filter_len, band_len, paper_full, thick=1.0):
    """All six cigarette models for one brand, centred on the model."""
    cig_atlas(colours).save(TEX / f"{brand}_cigarette.png")
    bottom = round(8 - (filter_len + band_len + paper_full) / 2, 4)
    stages = {
        f"{brand}_cigarette": (paper_full, "unlit"),
        f"{brand}_cigarette_lit": (paper_full, "lit"),
        f"{brand}_cigarette_75": (paper_full * 0.75, "lit"),
        f"{brand}_cigarette_50": (paper_full * 0.5, "lit"),
        f"{brand}_cigarette_25": (paper_full * 0.25 + 0.4, "lit"),
        f"{brand}_butt": (0, "butt"),
    }
    for name, (plen, tip) in stages.items():
        MODELS[name] = {
            "texture_size": [64, 64],
            "textures": {"cig": f"sponktrinkets:item/{brand}_cigarette",
                         "particle": f"sponktrinkets:item/{brand}_cigarette"},
            "elements": cigarette_elements(plen, tip, filter_len, band_len, bottom, thick),
            "display": CIG_DISPLAY,
            "gui_light": "front",
        }


# Darkvale Classic 100s: black filter, gold band, dark grey paper, 100mm
build_cigarette("darkvale_classic", {
    "filter": (34, 32, 36), "filter_speck": (40, 38, 42), "band": (214, 176, 92), "band_hi": (243, 214, 138),
    "paper": (84, 84, 90), "filter_end": (30, 29, 32), "filter_end_hi": (58, 56, 60)},
    filter_len=3.5, band_len=0.4, paper_full=8.6)

# Paladin Cigarette Ration: gold filter ("gold butt"), red paper, regular length
build_cigarette("paladin_ration", {
    "filter": (200, 156, 66), "filter_speck": (226, 186, 104), "band": (150, 108, 40), "band_hi": (176, 132, 56),
    "paper": (150, 26, 32), "filter_end": (176, 132, 56), "filter_end_hi": (214, 172, 92)},
    filter_len=2.6, band_len=0.2, paper_full=6.6)

# =================================================================== pack atlas (256x256, 16px per uv unit)
# box: x 3.5..12.5 (9 wide), y 1..15 (14 tall), z 6.25..9.75 (3.5 deep); front = south (+z)
X0, X1, Y0, Y1, Z0, Z1 = 3.5, 12.5, 1, 15, 6.25, 9.75
LID = 11.0                  # lid hinge height
PX = 32                     # 512px atlas -> 32px per uv unit
W, H, D = int((X1 - X0) * PX), int((Y1 - Y0) * PX), int((Z1 - Z0) * PX)   # 288, 448, 112


def big_front(w, h, lid_line=True):
    """Front face art, drawn at 4x then reduced."""
    s = 4
    im = Image.new("RGB", (w * s, h * s), BLACK)
    d = ImageDraw.Draw(im)
    W4, H4 = w * s, h * s
    # left sheen + edge
    d.rectangle((0, 0, 10, H4), fill=(40, 38, 42))
    ys = int(H4 * (Y1 - LID) / (Y1 - Y0))          # lid seam, in px from the top
    # vertical red DARKVALE, sized to fit on the body (below the lid seam)
    target = int((H4 - ys) * 0.90)
    size = 200
    f = ImageFont.truetype(F + "DejaVuSansCondensed-Bold.ttf", size)
    l, tp, r, bt = f.getbbox("DARKVALE")
    size = int(size * target / (r - l))
    f = ImageFont.truetype(F + "DejaVuSansCondensed-Bold.ttf", size)
    l, tp, r, bt = f.getbbox("DARKVALE")
    t = Image.new("RGBA", (r - l + 8, bt - tp + 8), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((4 - l, 4 - tp), "DARKVALE", font=f, fill=RED)
    t = t.rotate(90, expand=True)
    im.paste(t, (int(W4 * 0.06), ys + ((H4 - ys) - t.height) // 2), t)
    d = ImageDraw.Draw(im)
    # top red rule + small print (on the lid)
    d.line((int(W4 * 0.30), int(H4 * 0.05), int(W4 * 0.93), int(H4 * 0.05)), fill=RED, width=max(4, s * 3))
    fs = ImageFont.truetype(F + "DejaVuSans.ttf", int(W4 * 0.045))
    d.text((int(W4 * 0.31), int(H4 * 0.075)), "20 BLACK FILTER CIGARETTES", font=fs, fill=SILVER)
    fc = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", int(W4 * 0.10))
    d.text((int(W4 * 0.45), int(H4 * 0.11)), "CLASSIC", font=fc, fill=RED)
    if lid_line:
        d.line((0, ys, W4, ys), fill=(6, 6, 8), width=s * 3)
        d.line((0, ys - s * 3, W4, ys - s * 3), fill=(48, 46, 50), width=s * 2)
    # emblem: silver ring, night-black disc, upside-down crescent blood moon (horns pointing down)
    ex, ey, er = int(W4 * 0.62), int(H4 * 0.50), int(W4 * 0.19)
    d.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(120, 120, 128))
    d.ellipse((ex - er * .92, ey - er * .92, ex + er * .92, ey + er * .92), fill=(214, 214, 220))
    d.ellipse((ex - er * .80, ey - er * .80, ex + er * .80, ey + er * .80), fill=(16, 8, 10))
    rc = er * 0.62
    cy = ey + er * 0.02
    moon = Image.new("L", im.size, 0)
    md = ImageDraw.Draw(moon)
    md.ellipse((ex - rc, cy - rc, ex + rc, cy + rc), fill=255)
    md.ellipse((ex - rc * 0.98, cy - rc * 0.30, ex + rc * 0.98, cy + rc * 1.66), fill=0)   # bite from below
    glow = moon.filter(ImageFilter.GaussianBlur(er * 0.22)).point(lambda v: min(255, int(v * 1.1)))
    disc = Image.new("L", im.size, 0)
    ImageDraw.Draw(disc).ellipse((ex - er * .80, ey - er * .80, ex + er * .80, ey + er * .80), fill=255)
    glow = Image.fromarray((np.asarray(glow).astype(int) * np.asarray(disc) // 255).astype("uint8"))
    im.paste((120, 8, 14), (0, 0), glow)
    # blood-red crescent, lighter along the top edge
    shade_img = Image.new("RGB", im.size, (150, 10, 18))
    sd = ImageDraw.Draw(shade_img)
    for i in range(20):
        k = i / 19
        col = (int(150 + 80 * (1 - k)), int(10 + 30 * (1 - k)), int(18 + 22 * (1 - k)))
        y0 = cy - rc + k * rc * 0.9
        sd.rectangle((ex - rc, y0, ex + rc, cy + rc), fill=col)
    im.paste(shade_img, (0, 0), moon)
    d = ImageDraw.Draw(im)
    # CLASSIC 100s under the logo
    fg = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", int(W4 * 0.085))
    tw = d.textlength("CLASSIC 100s", font=fg)
    d.text((ex - tw / 2, int(H4 * 0.70)), "CLASSIC 100s", font=fg, fill=GOLD)
    d.line((int(W4 * 0.34), int(H4 * 0.79), int(W4 * 0.90), int(H4 * 0.79)), fill=(150, 112, 44), width=s * 3)
    return im.resize((w, h), Image.LANCZOS)


def side_face(w, h):
    s = 4
    im = Image.new("RGB", (w * s, h * s), (16, 15, 17))
    d = ImageDraw.Draw(im)
    W4, H4 = w * s, h * s
    d.rectangle((int(W4 * 0.38), int(H4 * 0.06), int(W4 * 0.62), int(H4 * 0.94)), fill=(150, 22, 30))
    ys = int(H4 * (Y1 - LID) / (Y1 - Y0))
    d.line((0, ys, W4, ys), fill=(6, 6, 8), width=s * 3)
    return im.resize((w, h), Image.LANCZOS)


def back_face(w, h):
    s = 4
    im = Image.new("RGB", (w * s, h * s), (19, 17, 20))
    d = ImageDraw.Draw(im)
    W4, H4 = w * s, h * s
    ys = int(H4 * (Y1 - LID) / (Y1 - Y0))
    d.line((0, ys, W4, ys), fill=(6, 6, 8), width=s * 3)
    fw = ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", int(W4 * 0.13))
    d.text((int(W4 * 0.16), int(H4 * 0.45)), "DARKVALE", font=fw, fill=(150, 112, 44))
    d.line((int(W4 * 0.16), int(H4 * 0.55), int(W4 * 0.84), int(H4 * 0.55)), fill=RED, width=s * 3)
    return im.resize((w, h), Image.LANCZOS)


def top_face(w, h):
    im = Image.new("RGB", (w, h), (30, 28, 32))
    d = ImageDraw.Draw(im)
    d.line((0, h - 3, w, h - 3), fill=(50, 48, 52), width=3)
    d.line((int(w * .3), h // 2, int(w * .7), h // 2), fill=RED, width=3)
    return im


def interior_face(w, h):
    """Looking down into the empty pack: foil lip, dark card inside."""
    im = Image.new("RGB", (w, h), (192, 192, 198))
    d = ImageDraw.Draw(im)
    d.rectangle((6, 6, w - 7, h - 7), fill=(150, 150, 158))
    d.rectangle((12, 12, w - 13, h - 13), fill=(36, 30, 26))
    return im


# Pack atlas: 512x512. front 288x448 @ (0,0), west/east 112x448 @ (288,0)/(400,0),
# top/bottom 288x112... bottom row only has 64px left, so top/bottom/interior/back go on a 2nd atlas.
atlas1 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
atlas1.paste(big_front(W, H), (0, 0))
atlas1.paste(side_face(D, H), (288, 0))
atlas1.paste(side_face(D, H), (400, 0))
atlas1.save(TEX / "darkvale_classic_pack.png")

atlas2 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
atlas2.paste(back_face(W, H), (0, 0))
atlas2.paste(top_face(D, W), (288, 0))        # top (stored sideways, face uses rotation 90)
atlas2.paste(top_face(D, W), (400, 0))        # bottom
atlas2.save(TEX / "darkvale_classic_pack_back.png")
interior_face(D, W).save(TEX / "darkvale_classic_pack_inside.png")


def uv(x, y, w, h):
    """pixel rect on a 512 atlas -> model uv (32px per unit)"""
    return [round(x / 32, 4), round(y / 32, 4), round((x + w) / 32, 4), round((y + h) / 32, 4)]


def pack_box(y_from, y_to, part_top_px, interior_up=False, rotation=None, down_face=True, up_face=True):
    """A slice of the pack between y_from and y_to; part_top_px = px offset of this slice inside the face art."""
    hpx = int((y_to - y_from) * PX)
    faces = {
        "south": {"uv": uv(0, part_top_px, W, hpx), "texture": "#front"},
        "north": {"uv": uv(0, part_top_px, W, hpx), "texture": "#back"},
        "west": {"uv": uv(288, part_top_px, D, hpx), "texture": "#front"},
        "east": {"uv": uv(400, part_top_px, D, hpx), "texture": "#front"},
    }
    if up_face:
        faces["up"] = ({"uv": [0, 0, 16, 16], "texture": "#inside", "rotation": 90} if interior_up
                       else {"uv": uv(288, 0, D, W), "texture": "#back", "rotation": 90})
    if down_face:
        faces["down"] = {"uv": uv(400, 0, D, W), "texture": "#back", "rotation": 90}
    e = {"from": [X0, y_from, Z0], "to": [X1, y_to, Z1], "faces": faces}
    if rotation:
        e["rotation"] = rotation
    return e


PACK_DISPLAY = {
    "gui": {"rotation": [15, -25, 0], "translation": [0, 0, 0], "scale": [0.95, 0.95, 0.95]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.45, 0.45, 0.45]},
    "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [0.9, 0.9, 0.9]},
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2, 1.5], "scale": [0.45, 0.45, 0.45]},
    "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 2, 1.5], "scale": [0.45, 0.45, 0.45]},
    "firstperson_righthand": {"rotation": [0, -15, 0], "translation": [1.5, 2.5, 0], "scale": [0.55, 0.55, 0.55]},
    "firstperson_lefthand": {"rotation": [0, 15, 0], "translation": [1.5, 2.5, 0], "scale": [0.55, 0.55, 0.55]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 12, 0], "scale": [1, 1, 1]},
}
PACK_TEX = {"front": "sponktrinkets:item/darkvale_classic_pack",
            "back": "sponktrinkets:item/darkvale_classic_pack_back",
            "inside": "sponktrinkets:item/darkvale_classic_pack_inside",
            "particle": "sponktrinkets:item/darkvale_classic_pack"}

lid_px = int((Y1 - LID) * PX)
MODELS["darkvale_classic_pack"] = {
    "texture_size": [512, 512], "textures": PACK_TEX,
    "elements": [pack_box(Y0, Y1, 0)],
    "display": PACK_DISPLAY, "gui_light": "front",
}
# ---- open pack: lid flipped back, the tops of the cigarettes (filters) showing
PACK_TEX["cig"] = "sponktrinkets:item/darkvale_classic_cigarette"


def filter_tip(x, z, top):
    k, e = COL["filter"], COL["filter_end"]
    side = {"uv": [k, 0, k + 1, round(top - (LID - 0.1), 4)], "texture": "#cig"}
    return {"from": [x, LID - 0.1, z], "to": [x + 1, top, z + 1],
            "faces": {"north": side, "south": side, "east": side, "west": side,
                      "up": {"uv": [e, 0, e + 1, 1], "texture": "#cig"}}}


tips = []
for row, (z, count, top) in enumerate([(6.5, 7, 11.6), (7.5, 6, 11.8), (8.5, 7, 11.6)]):
    step = 8.0 / 7
    start = 4.0 + (step / 2 if count == 6 else 0)
    for i in range(count):
        tips.append(filter_tip(round(start + i * step, 4), z, top))

MODELS["darkvale_classic_pack_open"] = {
    "texture_size": [512, 512], "textures": PACK_TEX,
    "elements": [
        pack_box(Y0, LID, lid_px, interior_up=True),                          # body, open top shows foil
        pack_box(LID, Y1, 0, down_face=True,                                  # lid, flipped back on its hinge
                 rotation={"angle": -45, "axis": "x", "origin": [8, LID, Z0]}),
    ] + tips,
    "display": PACK_DISPLAY, "gui_light": "front",
}
MODELS["darkvale_classic_pack_open"]["elements"][1]["faces"]["down"] = {
    "uv": [0, 0, 16, 16], "texture": "#inside", "rotation": 90}

# =================================================================== flip lighter
# 128x128 atlas per finish, 8px per uv unit: brushed case, bright top edges, steel insert and chimney.
BW, BH, BD, LH = 29, 32, 11, 13            # px: body width/height, depth, lid height


def make_lighter_atlas(name, case, edge_hi, edge_lo, plate, lid_inside):
    import random
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    lp = img.load()

    def brushed(x0, y0, w, h, base):
        rnd = random.Random(x0 * 7 + y0)
        cols = [rnd.randint(-6, 8) for _ in range(w)]
        for x in range(w):
            for y in range(h):
                v = cols[x] + (4 if (x + y) % 7 == 0 else 0)
                c = tuple(max(0, min(255, ch + v)) for ch in base)
                if x in (0, w - 1) or y in (0, h - 1):
                    c = edge_hi if (x == 0 or y == 0) else edge_lo
                lp[x0 + x, y0 + y] = c + (255,)

    def fill(x0, y0, w, h, col):
        for x in range(w):
            for y in range(h):
                lp[x0 + x, y0 + y] = col + (255,)

    brushed(0, 0, BW, BH, case)             # body front
    brushed(32, 0, BD, BH, case)            # body side
    brushed(0, 40, BW, LH, case)            # lid front
    brushed(32, 40, BD, LH, case)           # lid side
    brushed(0, 56, BW, BD, plate)           # top/bottom plate
    fill(48, 0, 16, 16, lid_inside)         # inside of the lid
    # chimney (steel insert on every finish): silver with rows of holes
    fill(64, 0, 16, 16, (222, 222, 228))
    for cx in (66, 70, 74, 78):
        for cy in (3, 6, 9, 12):
            if cx < 79:
                fill(cx, cy, 2, 1, (24, 22, 24))
    fill(64, 15, 16, 1, (140, 140, 148))
    fill(80, 0, 8, 8, (60, 58, 62)); fill(83, 3, 2, 2, (30, 28, 30))     # chimney top
    for x in range(8):                                                      # flint wheel, knurled
        for y in range(8):
            lp[88 + x, y] = ((80, 80, 86) if (x + y) % 2 else (46, 46, 50)) + (255,)
    fill(96, 0, 8, 8, (226, 214, 190)); fill(96, 0, 8, 2, (40, 34, 30))    # wick, charred top
    img.save(TEX / f"{name}.png")


# finish name -> (case, bright edge, dark edge, top/bottom plate, inside of lid)
LIGHTER_FINISHES = {
    "flip_lighter": ((168, 170, 176), (214, 216, 222), (112, 114, 120), (150, 152, 158), (92, 94, 100)),   # steel
    "flip_lighter_purple": ((82, 38, 89), (150, 96, 160), (44, 18, 50), (70, 32, 78), (40, 18, 46)),       # #522659
}
for _name, _cols in LIGHTER_FINISHES.items():
    make_lighter_atlas(_name, *_cols)

# animated flame: 4 frames of 16x32, stacked
def make_flame(name, outer, mid, core, base):
    flame = Image.new("RGBA", (16, 128), (0, 0, 0, 0))
    for f, (sway, tall) in enumerate([(0, 0), (1, 2), (0, 1), (-1, 3)]):
        big = Image.new("RGBA", (64, 128), (0, 0, 0, 0))
        bd = ImageDraw.Draw(big)
        top = 10 + tall * 4
        bd.ellipse((14 + sway * 3, top, 50 + sway * 3, 124), fill=outer + (170,))
        bd.ellipse((20 + sway * 2, top + 22, 44 + sway * 2, 122), fill=mid + (230,))
        bd.ellipse((24 + sway, top + 46, 40 + sway, 120), fill=core + (255,))
        bd.ellipse((24, 96, 40, 126), fill=base + (200,))
        flame.paste(big.resize((16, 32), Image.LANCZOS), (0, f * 32))
    flame.save(TEX / f"{name}.png")
    (TEX / f"{name}.png.mcmeta").write_text(json.dumps(
        {"animation": {"frametime": 2, "width": 16, "height": 32, "interpolate": False}}, indent=2))


make_flame("flip_lighter_flame", (255, 120, 20), (255, 196, 64), (255, 244, 190), (70, 120, 255))
LIGHTER_FLAME = {name: "flip_lighter_flame" for name in LIGHTER_FINISHES}
exec((HERE / "mythic.py").read_text())     # the five mythic lighters: case art + coloured flames


def u(px):
    return round(px / 8, 4)


def reg(x, y, w, h, rot=0):
    d = {"uv": [u(x), u(y), u(x + w), u(y + h)], "texture": "#lighter"}
    if rot:
        d["rotation"] = rot
    return d


B = 5.2                                   # base height, so the lighter sits around the model centre
LX0, LX1 = 6.1875, 9.8125                 # 3.625 wide
LZ0, LZ1 = 7.3125, 8.6875                 # 1.375 deep
body = {"from": [LX0, B, LZ0], "to": [LX1, B + 4, LZ1], "faces": {
    "north": reg(0, 0, BW, BH), "south": reg(0, 0, BW, BH),
    "east": reg(32, 0, BD, BH), "west": reg(32, 0, BD, BH),
    "down": reg(0, 56, BW, BD), "up": reg(0, 56, BW, BD)}}
lid_closed = {"from": [LX0, B + 4, LZ0], "to": [LX1, B + 5.625, LZ1], "faces": {
    "north": reg(0, 40, BW, LH), "south": reg(0, 40, BW, LH),
    "east": reg(32, 40, BD, LH), "west": reg(32, 40, BD, LH),
    "up": reg(0, 56, BW, BD), "down": reg(48, 0, 16, 16)}}
# open: the lid swung 90 degrees over to the right on its hinge
lid_open = {"from": [LX1, B + 4, LZ0], "to": [LX1 + 1.625, B + 7.625, LZ1], "faces": {
    "north": reg(0, 40, BW, LH, 90), "south": reg(0, 40, BW, LH, 90),
    "east": reg(0, 56, BW, BD, 90), "west": reg(48, 0, 16, 16),
    "up": reg(32, 40, BD, LH, 90), "down": reg(32, 40, BD, LH, 90)}}
chimney = {"from": [6.5, B + 4, 7.5], "to": [8.5, B + 6, 8.5], "faces": {
    "north": reg(64, 0, 16, 16), "south": reg(64, 0, 16, 16),
    "east": reg(64, 0, 8, 16), "west": reg(64, 0, 8, 16), "up": reg(80, 0, 8, 8)}}
wheel = {"from": [8.75, B + 4.75, 7.625], "to": [9.5, B + 5.5, 8.375], "faces": {
    f: reg(88, 0, 8, 8) for f in ("north", "south", "east", "west", "up", "down")}}
wick = {"from": [7.3125, B + 5.9, 7.8125], "to": [7.6875, B + 6.3, 8.1875], "faces": {
    f: reg(96, 0, 8, 8) for f in ("north", "south", "east", "west", "up")}}
flame_faces = {"uv": [0, 0, 16, 16], "texture": "#flame"}
flame_a = {"from": [6.7, B + 6.1, 8], "to": [8.3, B + 9.3, 8], "light_emission": 15, "shade": False,
           "faces": {"north": flame_faces, "south": flame_faces}}
flame_b = {"from": [7.5, B + 6.1, 7.2], "to": [7.5, B + 9.3, 8.8], "light_emission": 15, "shade": False,
           "faces": {"east": flame_faces, "west": flame_faces}}

LIGHTER_DISPLAY = {
    "gui": {"rotation": [20, -30, 0], "translation": [0, 0, 0], "scale": [1.6, 1.6, 1.6]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.6, 0.6, 0.6]},
    "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [1.4, 1.4, 1.4]},
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2.5, 1.5], "scale": [0.6, 0.6, 0.6]},
    "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 2.5, 1.5], "scale": [0.6, 0.6, 0.6]},
    "firstperson_righthand": {"rotation": [0, -20, 0], "translation": [1.5, 3.5, -1], "scale": [0.8, 0.8, 0.8]},
    "firstperson_lefthand": {"rotation": [0, 20, 0], "translation": [1.5, 3.5, -1], "scale": [0.8, 0.8, 0.8]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 12, 0], "scale": [1, 1, 1]},
}
lighter_states = {
    "closed": [body, lid_closed],
    "open": [body, lid_open, chimney, wheel, wick],
    "lit": [body, lid_open, chimney, wheel, wick, flame_a, flame_b],
}
for finish in LIGHTER_FINISHES:
    tex = {"lighter": f"sponktrinkets:item/{finish}", "flame": f"sponktrinkets:item/{LIGHTER_FLAME[finish]}",
           "particle": f"sponktrinkets:item/{finish}"}
    for state, els in lighter_states.items():
        MODELS[f"{finish}_{state}"] = {"texture_size": [128, 128], "textures": tex, "elements": els,
                                       "display": LIGHTER_DISPLAY, "gui_light": "front"}

# empty model: the held lighter "leaves" the hand while a trick flies a copy of it around the player
MODELS["empty"] = {"textures": {"particle": "sponktrinkets:item/flip_lighter"}, "elements": []}
FRAME_MODELS = {}

exec((HERE / "paladin.py").read_text())
exec((HERE / "nueclipse.py").read_text())
exec((HERE / "brickton.py").read_text())
exec((HERE / "fancy.py").read_text())
exec((HERE / "cigars.py").read_text())
exec((HERE / "pipes.py").read_text())
exec((HERE / "dorkbars.py").read_text())

for old in list(MOD.glob("*.json")) + list(ITEMS.glob("*.json")):
    old.unlink()
for name, model in {**MODELS, **FRAME_MODELS}.items():
    (MOD / f"{name}.json").write_text(json.dumps(model, indent=2))
    # hand_animation_on_swap false: no "lower and raise" bob when the server changes the item
    # (stage changes while smoking, lid open/close, and every frame of a lighter trick)
    (ITEMS / f"{name}.json").write_text(json.dumps(
        {"model": {"type": "minecraft:model", "model": f"sponktrinkets:item/{name}"},
         "hand_animation_on_swap": False}, indent=2))
# ---- pack metadata, icon, zip
(RP / "pack.mcmeta").write_text(json.dumps(
    {"pack": {"description": "SponkTrinkets", "min_format": [88, 0], "max_format": [99, 0]}}, indent=2))
Image.open(TEX / "darkvale_classic_pack.png").crop((0, 0, 288, 448)).resize((128, 128), Image.LANCZOS).save(RP / "pack.png")
zpath = Path(str(RP) + ".zip")
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(RP.rglob("*")):
        if f.is_file():
            info = zipfile.ZipInfo(str(f.relative_to(RP)), date_time=(2026, 1, 1, 0, 0, 0))   # fixed time: same input, same sha1
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())
sha1 = hashlib.sha1(zpath.read_bytes()).hexdigest()
print(f"models: {len(MODELS)}")
print(f"wrote {zpath}")
print(f"sha1  {sha1}")

# ---- previews (skipped with --no-preview)
if "--no-preview" not in sys.argv:
    root = HERE.parent
    (root / "docs").mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(HERE / "preview_main.py"), str(RP), str(root / "preview.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_paladin.py"), str(RP), str(root / "docs" / "paladin.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_nueclipse.py"), str(RP), str(root / "docs" / "nueclipse.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_brickton.py"), str(RP), str(root / "docs" / "brickton.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_mythic.py"), str(RP), str(root / "docs" / "mythic_lighters.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_fancy.py"), str(RP), str(root / "docs" / "fancy_packs.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_cigars.py"), str(RP), str(root / "docs" / "detective_reserve.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_pipes.py"), str(RP), str(root / "docs" / "pipes.png")], check=True)
    subprocess.run([sys.executable, str(HERE / "preview_dorkbars.py"), str(RP), str(root / "docs" / "dork_bars.png")], check=True)
    # the tricks GIF takes a couple of minutes: python3 tools/preview_tricks.py <pack dir> docs/lighter_tricks.gif
