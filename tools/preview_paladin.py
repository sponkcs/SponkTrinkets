"""Mockup sheet for the Paladin Cigarette Ration."""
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
GOLD, WHITE, GREY = (214, 172, 84), (232, 228, 222), (150, 146, 150)

W, H = 1600, 1130
img = Image.new("RGBA", (W, H), (26, 24, 28, 255))
d = ImageDraw.Draw(img)
d.text((60, 36), "SponkTrinkets · Paladin Cigarette Ration", font=serif_b, fill=(240, 236, 228))
d.text((62, 96), "3D models rendered from the resource pack. Inventory icon in the corner of each card.",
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
    ("paladin_ration_pack", "Paladin Cigarette Ration", "closed · right-click to open", [24, -30, 0]),
    ("paladin_ration_pack_open", "Paladin Cigarette Ration", "open · left-click takes one (20 per box)", [30, -25, 0]),
]
cw, ch = 730, 560
for i, (name, title, sub, rot) in enumerate(cards):
    x, y = 50 + i * (cw + 40), 140
    d.rounded_rectangle((x, y, x + cw, y + ch), 18, fill=(36, 34, 39))
    shadowed(render(RP, name, 520, rotation=rot, unit=33), x + 70, y + (60 if "open" in name else 10))
    slot(x + cw - 116, y + 16, name)
    d.text((x + 24, y + ch - 74), title, font=sans_b(22), fill=GOLD)
    d.text((x + 24, y + ch - 40), sub, font=sans(16), fill=GREY)

cy = 140 + ch + 40
d.text((60, cy), "Cigarette — gold tip, red paper. Light it, smoke it down to the butt.", font=sans_b(22), fill=WHITE)
stages = ["paladin_ration_cigarette", "paladin_ration_cigarette_lit", "paladin_ration_cigarette_75",
          "paladin_ration_cigarette_50", "paladin_ration_cigarette_25", "paladin_ration_butt"]
labels = ["unlit", "lit 100%", "75%", "50%", "25%", "butt"]
for i, (name, lab) in enumerate(zip(stages, labels)):
    im = render(RP, name, 250, rotation=[18, -30, -55], unit=20)
    x = 50 + i * 255
    img.alpha_composite(im, (x, cy + 40))
    d.text((x + 100, cy + 300), lab, font=sans(16), fill=GOLD if "%" in lab else GREY)
    slot(x + 160, cy + 50, name, 64)

img.convert("RGB").save(OUT)
print("saved", OUT)
