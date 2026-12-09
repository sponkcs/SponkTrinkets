"""Mockup sheet for the five fancy fantasy brands (docs/fancy_packs.png)."""
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import render

RP, OUT = sys.argv[1], sys.argv[2]
F = "/usr/share/fonts/truetype/dejavu/"
serif_b = ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", 42)
sans = lambda s: ImageFont.truetype(F + "DejaVuSans.ttf", s)
sans_b = lambda s: ImageFont.truetype(F + "DejaVuSans-Bold.ttf", s)
GREY = (150, 146, 150)

BRANDS = [
    ("dragon_puff", "Dragon Puff", (224, 176, 80), "Breathes fire so you don't have to"),
    ("pandamonium", "Pandamonium", (63, 191, 143), "Ruckus-grade bamboo leaf · slim 100's"),
    ("kung_puff", "Kung Puff", (255, 138, 31), "Hi-yah! Extra strong"),
    ("lucky_stroke", "Lucky Stroke", (224, 64, 64), "One stroke, one smoke"),
    ("holy_smokes", "Holy Smokes", (200, 155, 255), "Smoke in every colour ✦ rainbow smoke"),
]

W, H = 1900, 1080
img = Image.new("RGBA", (W, H), (24, 22, 28, 255))
d = ImageDraw.Draw(img)
d.text((60, 36), "SponkTrinkets · Fancy Packs", font=serif_b, fill=(240, 236, 228))
d.text((62, 94), "Five silly brands in the style of fancy Chinese cigarette packaging. 20 per pack, same controls.",
       font=sans(19), fill=GREY)


def shadowed(im, x, y):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel("A").point(lambda a: int(a * 0.5)))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)), (x + 8, y + 12))
    img.alpha_composite(im, (x, y))


cw, ch = 352, 900
for i, (key, name, col, line) in enumerate(BRANDS):
    x, y = 50 + i * (cw + 12), 140
    d.rounded_rectangle((x, y, x + cw, y + ch), 18, fill=(36, 34, 41))
    shadowed(render(RP, f"{key}_pack", 340, rotation=[16, -32, 0], unit=21), x + 6, y + 10)
    shadowed(render(RP, f"{key}_pack_open", 240, rotation=[24, -38, 0], unit=13), x + 56, y + 340)
    cig = render(RP, f"{key}_cigarette_lit", 300, rotation=[18, -30, -55], unit=20)
    img.alpha_composite(cig, (x + 26, y + 560))
    if key == "holy_smokes":                                        # rainbow smoke, illustrated
        rnd = random.Random(3)
        cols = [(255, 214, 102), (110, 230, 170), (255, 140, 190), (196, 150, 255), (120, 200, 255)]
        dd = ImageDraw.Draw(img)
        for k in range(40):
            px, py = x + 262 + rnd.gauss(0, 5 + k * 0.6) + k * 0.8, y + 690 - k * 3.4 + rnd.gauss(0, 5)
            r = rnd.uniform(3, 6 + k * 0.15)
            dd.ellipse((px - r, py - r, px + r, py + r), fill=rnd.choice(cols) + (200,))
    d = ImageDraw.Draw(img)
    d.text((x + 20, y + ch - 92), name, font=sans_b(26), fill=col)
    d.text((x + 20, y + ch - 52), line, font=sans(14), fill=GREY)

img.convert("RGB").save(OUT)
print("saved", OUT)
