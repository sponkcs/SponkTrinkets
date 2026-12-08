"""3D mockup sheet: packs, lighter states, lighter tricks, cigarette stages."""
import math
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import render

RP, OUT = sys.argv[1], sys.argv[2]
F = "/usr/share/fonts/truetype/dejavu/"
serif_b = ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", 44)
sans = lambda s: ImageFont.truetype(F + "DejaVuSans.ttf", s)
sans_b = lambda s: ImageFont.truetype(F + "DejaVuSans-Bold.ttf", s)
RED, GOLD, WHITE, GREY = (220, 50, 58), (214, 176, 92), (232, 228, 222), (150, 146, 150)

W, H = 1900, 1440
img = Image.new("RGBA", (W, H), (26, 24, 28, 255))
d = ImageDraw.Draw(img)
d.text((60, 36), "SponkTrinkets · Darkvale Classic 100s + Flip Lighters", font=serif_b, fill=(240, 236, 228))
d.text((62, 96), "3D models rendered from the resource pack. Inventory icon in the corner of each card.",
       font=sans(20), fill=GREY)


def shadowed(im, x, y):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").point(lambda a: int(a * 0.5)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)), (x + 8, y + 12))
    img.alpha_composite(im, (x, y))


def slot(x, y, name, size=86):
    d.rectangle((x, y, x + size, y + size), fill=(139, 139, 139))
    d.line((x, y, x + size, y), fill=(55, 55, 55), width=4)
    d.line((x, y, x, y + size), fill=(55, 55, 55), width=4)
    d.line((x, y + size, x + size, y + size), fill=(255, 255, 255), width=4)
    d.line((x + size, y, x + size, y + size), fill=(255, 255, 255), width=4)
    img.alpha_composite(render(RP, name, size - 6), (x + 3, y + 3))


# ---------------------------------------------------------------- row 1: items
cards = [
    ("darkvale_classic_pack", "Darkvale Classic 100s", "closed · right-click to open", RED, [22, -38, 0], 19),
    ("darkvale_classic_pack_open", "Darkvale Classic 100s", "open · left-click takes one", RED, [22, -38, 0], 19),
    ("flip_lighter_closed", "Steel Flip Lighter", "closed · right-click to open", WHITE, [18, -35, 0], 30),
    ("flip_lighter_open", "Steel Flip Lighter", "open · left-click to strike", WHITE, [18, -35, 0], 30),
    ("flip_lighter_lit", "Steel Flip Lighter", "lit · moving light source", GOLD, [18, -35, 0], 30),
]
cw, ch = 352, 470
for i, (name, title, sub, col, rot, unit) in enumerate(cards):
    x, y = 50 + i * (cw + 12), 140
    d.rounded_rectangle((x, y, x + cw, y + ch), 18, fill=(36, 34, 39))
    big = render(RP, name, 340, rotation=rot, unit=unit)
    shadowed(big, x + 6, y + 50)
    slot(x + cw - 100, y + 14, name)
    d.text((x + 20, y + ch - 70), title, font=sans_b(19), fill=col)
    d.text((x + 20, y + ch - 40), sub, font=sans(15), fill=GREY)

# ---------------------------------------------------------------- row 2: purple lighter
ty = 140 + ch + 40
d.text((60, ty), "Purple Flip Lighter (#522659) — same controls. Tricks: docs/lighter_tricks.gif",
       font=sans_b(24), fill=WHITE)
for i, (name, lab) in enumerate([("flip_lighter_purple_closed", "closed"), ("flip_lighter_purple_open", "open"),
                                 ("flip_lighter_purple_lit", "lit")]):
    x = 60 + i * 420
    shadowed(render(RP, name, 320, rotation=[18, -35, 0], unit=28), x, ty + 40)
    slot(x + 300, ty + 60, name)
    d.text((x + 120, ty + 380), lab, font=sans(17), fill=(176, 115, 192))

# ---------------------------------------------------------------- row 3: cigarettes
cy = ty + 430
d.text((60, cy), "Cigarettes — right-click to light (needs a lighter in your inventory), hold right-click to smoke",
       font=sans_b(22), fill=WHITE)
stages = ["darkvale_classic_cigarette", "darkvale_classic_cigarette_lit", "darkvale_classic_cigarette_75",
          "darkvale_classic_cigarette_50", "darkvale_classic_cigarette_25", "darkvale_classic_butt"]
labels = ["unlit", "lit 100%", "75%", "50%", "25%", "butt"]
for i, (name, lab) in enumerate(zip(stages, labels)):
    im = render(RP, name, 260, rotation=[18, -30, -55], unit=19)
    x = 60 + i * 300
    img.alpha_composite(im, (x, cy + 30))
    d.text((x + 100, cy + 280), lab, font=sans(16), fill=GOLD if "%" in lab else GREY)

img.convert("RGB").save(OUT)
print("saved", OUT)
