"""Mockup sheet for Detective Reserve cigars: the box closed and open, and a cigar at each stage."""
import sys
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import render

RP, OUT = sys.argv[1], sys.argv[2]
F = "/usr/share/fonts/truetype/dejavu/"
serif_b = ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", 44)
sans = lambda s: ImageFont.truetype(F + "DejaVuSans.ttf", s)
sans_b = lambda s: ImageFont.truetype(F + "DejaVuSans-Bold.ttf", s)
GOLD, WHITE, GREY = (226, 186, 100), (232, 228, 222), (150, 146, 150)

W, H = 1600, 1180
img = Image.new("RGBA", (W, H), (26, 24, 28, 255))
d = ImageDraw.Draw(img)
d.text((60, 36), "SponkTrinkets · Detective Reserve Cigars", font=serif_b, fill=(240, 236, 228))
d.text((62, 96), "Mockup render, not an in-game screenshot. 5 cigars per box; each lasts 5x a cigarette (configurable).",
       font=sans(20), fill=GREY)


def shadowed(im, x, y):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").point(lambda a: int(a * 0.5)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)), (x + 8, y + 12))
    img.alpha_composite(im, (x, y))


def slot(x, y, name, size=96):
    d.rectangle((x, y, x + size, y + size), fill=(139, 139, 139))
    d.line((x, y, x + size, y), fill=(55, 55, 55), width=4)
    d.line((x, y, x, y + size), fill=(55, 55, 55), width=4)
    d.line((x, y + size, x + size, y + size), fill=(255, 255, 255), width=4)
    d.line((x + size, y, x + size, y + size), fill=(255, 255, 255), width=4)
    img.alpha_composite(render(RP, name, size - 6), (x + 3, y + 3))


cards = [
    ("detective_reserve_pack", "Detective Reserve Cigar Box", "closed · carved magnifying glass · right-click to open", [52, -28, 0]),
    ("detective_reserve_pack_open", "Detective Reserve Cigar Box", "open · left-click takes a cigar (5 per box)", [40, -28, 0]),
]
cw, ch = 730, 560
for i, (name, title, sub, rot) in enumerate(cards):
    x, y = 50 + i * (cw + 40), 140
    d.rounded_rectangle((x, y, x + cw, y + ch), 18, fill=(36, 34, 39))
    shadowed(render(RP, name, 560, rotation=rot, unit=32), x + 60, y - (10 if "open" in name else 20))
    slot(x + cw - 116, y + 16, name)
    d.text((x + 24, y + ch - 74), title, font=sans_b(22), fill=GOLD)
    d.text((x + 24, y + ch - 40), sub, font=sans(16), fill=GREY)

cy = 140 + ch + 40
d.text((60, cy), "Brown leaf wrapper, gold band with the magnifying glass. Same controls as cigarettes.",
       font=sans_b(22), fill=WHITE)
stages = ["detective_reserve_cigarette", "detective_reserve_cigarette_lit", "detective_reserve_cigarette_75",
          "detective_reserve_cigarette_50", "detective_reserve_cigarette_25", "detective_reserve_butt"]
labels = ["unlit", "lit 100%", "75%", "50%", "25%", "butt"]
for i, (name, lab) in enumerate(zip(stages, labels)):
    im = render(RP, name, 280, rotation=[18, -30, -55], unit=21)
    x = 40 + i * 255
    img.alpha_composite(im, (x, cy + 40))
    d.text((x + 110, cy + 330), lab, font=sans(16), fill=GOLD if "%" in lab else GREY)
    slot(x + 170, cy + 50, name, 64)
img.convert("RGB").save(OUT)
print("saved", OUT)
