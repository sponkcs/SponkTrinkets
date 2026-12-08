"""Animated preview of the lighter tricks (docs/lighter_tricks.gif).
Usage: python3 tools/preview_tricks.py <built pack dir> <out.gif>

Uses the same paths as LighterTricks.java (player frame: x right, y up from feet, z forward) on a plain
stand-in figure. Each trick only shows its main spin axis."""
import copy
import json
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import render

RP, OUT = Path(sys.argv[1]), sys.argv[2]
MOD = RP / "assets/sponktrinkets/models/item"
TEX = RP / "assets/sponktrinkets/textures/item"

# ---- stand-in figure: flat colours on a small texture
fig = Image.new("RGBA", (16, 16))
fp = fig.load()
COLS = {0: (198, 150, 112), 1: (70, 72, 80), 2: (52, 66, 110), 3: (40, 30, 26), 4: (60, 62, 70)}
for x in range(16):
    for y in range(16):
        fp[x, y] = COLS[min(4, x // 3)] + (255,)
fig.save(TEX / "_preview_figure.png")


def solid(k):
    return {"uv": [k * 3 + 1, 1, k * 3 + 2, 2], "texture": "#fig"}


U = 0.9                                     # model units per "pixel" of a 32px-tall player (1.8 blocks)
FEET = -14.0                                # model y of the feet (leaves room above the head for the toss)


def box(x0, y0, z0, x1, y1, z1, k, rot=None, face_k=None):
    faces = {f: solid(k) for f in ("north", "south", "east", "west", "up", "down")}
    if face_k is not None:
        faces["south"] = solid(face_k)
    e = {"from": [8 + x0 * U, FEET + y0 * U, 8 + z0 * U], "to": [8 + x1 * U, FEET + y1 * U, 8 + z1 * U], "faces": faces}
    if rot:
        e["rotation"] = rot
    return e


SHOULDER_Y = FEET + 24 * U
figure = [
    box(-4, 0, -2, 0, 12, 2, 2), box(0, 0, -2, 4, 12, 2, 2),                 # legs
    box(-4, 12, -2, 4, 24, 2, 1),                                              # body
    box(4, 12, -2, 8, 24, 2, 1),                                               # left arm (at +x: facing +z)
    box(-8, 12, -2, -4, 24, 2, 1, rot={"axis": "x", "angle": -40, "origin": [8 - 6 * U, SHOULDER_Y, 8]}),   # right arm, held out
    box(-4, 24, -4, 4, 32, 4, 0),                                              # head
    box(-3, 28, 4, -1, 29, 4.05, 3), box(1, 28, 4, 3, 29, 4.05, 3),           # eyes
]

HAND = (0.36, 0.95, 0.30)


def v(x, y, z):
    return (x, y, z)


def spline(p, *pts):
    segs = len(pts) - 1
    u = min(segs - 1e-9, max(0.0, p * segs))
    i = int(math.floor(u))
    t = u - i
    p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(segs, i + 2)]
    return tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


TRICKS = [
    ("High toss", 26, "flip_lighter_closed", "x", -720,
     lambda p: (HAND[0], HAND[1] + 4 * p * (1 - p) * 2.1, HAND[2])),
    ("Orbit", 32, "flip_lighter_purple_lit", "y", 1080,
     lambda p: spline(p, HAND, v(0.75, 1.15, 0.05), v(0.05, 1.22, -0.75), v(-0.75, 1.15, 0.0),
                      v(-0.05, 1.12, 0.75), v(0.5, 1.02, 0.55), HAND)),
    ("Around the back", 30, "flip_lighter_open", "z", 720,
     lambda p: spline(p, HAND, v(0.48, 0.9, -0.15), v(0.0, 0.88, -0.5), v(-0.48, 0.92, -0.15),
                      v(-0.4, 1.4, 0.25), v(-0.05, 2.25, 0.2), v(0.3, 1.55, 0.35), HAND)),
    ("Roll", 34, "flip_lighter_purple_closed", "z", -1080,
     lambda p: spline(p, HAND, v(0.42, 1.2, 0.15), v(0.38, 1.47, 0.0), v(0.16, 1.5, -0.3), v(-0.16, 1.5, -0.3),
                      v(-0.38, 1.47, 0.0), v(-0.42, 1.2, 0.15), v(-0.36, 0.95, 0.3), v(0.0, 1.4, 0.45), HAND)),
]


def lighter_elements(model_name, pos, axis, angle):
    m = json.loads((MOD / f"{model_name}.json").read_text())
    # player faces +z, so their right hand is at -x
    cx, cy, cz = 8 - pos[0] * 16, FEET + pos[1] * 16, 8 + pos[2] * 16
    s = 0.6
    out = []
    for e in m["elements"]:
        e = copy.deepcopy(e)
        e["from"] = [(e["from"][0] - 8) * s + cx, (e["from"][1] - 8) * s + cy, (e["from"][2] - 8) * s + cz]
        e["to"] = [(e["to"][0] - 8) * s + cx, (e["to"][1] - 8) * s + cy, (e["to"][2] - 8) * s + cz]
        e["rotation"] = {"axis": axis, "angle": angle, "origin": [cx, cy, cz]}
        for f in e["faces"].values():
            f["texture"] = "#" + f["texture"].lstrip("#")
        out.append(e)
    return out, m["textures"]


FONT = "/usr/share/fonts/truetype/dejavu/"
tf = ImageFont.truetype(FONT + "DejaVuSans-Bold.ttf", 22)
sf = ImageFont.truetype(FONT + "DejaVuSans.ttf", 15)
PANEL = 360
FRAMES = int(os.environ.get("FRAMES", 36))
frames = []
for f in range(FRAMES):
    canvas = Image.new("RGB", (PANEL * 4, PANEL + 70), (30, 28, 34))
    d = ImageDraw.Draw(canvas)
    d.text((16, PANEL + 22), "Swap-hand key (F) plays a random trick. Everyone nearby sees the lighter fly.",
           font=sf, fill=(150, 146, 150))
    for i, (label, ticks, model, axis, total, path) in enumerate(TRICKS):
        p = min(1.0, (f + 1) / ticks)
        pos = path(p)
        els, tex = lighter_elements(model, pos, axis, (total * p) % 360)
        temp = {"textures": {**tex, "fig": "sponktrinkets:item/_preview_figure"}, "elements": figure + els}
        (MOD / "_preview_scene.json").write_text(json.dumps(temp))
        im = render(str(RP), "_preview_scene", PANEL, rotation=[12, -35, 0], unit=PANEL / 62)
        canvas.paste(im, (i * PANEL, 30), im)
        d = ImageDraw.Draw(canvas)
        d.text((i * PANEL + 16, 10), label, font=tf, fill=(214, 176, 92))
    frames.append(canvas)
    print("frame", f + 1, "/", FRAMES, flush=True)
(MOD / "_preview_scene.json").unlink()
(TEX / "_preview_figure.png").unlink()
frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=50, loop=0)
print("saved", OUT)
