"""Mockup sheet for Dork Bars: all 7 flavours, front and side, and one bar through its juice stages."""
import sys
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import render

RP, OUT = sys.argv[1], sys.argv[2]
F = "/usr/share/fonts/truetype/dejavu/"
sans = lambda s: ImageFont.truetype(F + "DejaVuSans.ttf", s)
bold = lambda s: ImageFont.truetype(F + "DejaVuSans-Bold.ttf", s)
FL = [("dork_arcane_dragon", "Arcane Dragon"), ("dork_vineyard_grape", "Vineyard Grape"),
      ("dork_cherry_surprise", "Cherry Surprise"), ("dork_lacka_lingonberry", "Lacka Lingonberry"),
      ("dork_melon_mash", "Melon Mash"), ("dork_hastey_mint", "Hastey Mint"), ("dork_lung_wrecker_5000", "Lung Wrecker 5000")]
CW = 250
W, H = 40 + len(FL) * CW, 1110
img = Image.new("RGBA", (W, H), (26, 24, 28, 255))
d = ImageDraw.Draw(img)
d.text((40, 30), "SponkTrinkets · Dork Bars", font=ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", 44), fill=(240, 236, 228))
d.text((42, 92), "Mockup renders, not in-game screenshots. Front (screen) and side (DORK). No lighter needed: hold right-click to hit it.",
       font=sans(19), fill=(150, 146, 150))


def sh(im, x, y):
    s = Image.new("RGBA", im.size, (0, 0, 0, 0))
    s.putalpha(im.getchannel("A").point(lambda a: int(a * .5)))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(8)), (x + 6, y + 10))
    img.alpha_composite(im, (x, y))


for i, (fid, name) in enumerate(FL):
    x = 40 + i * CW
    sh(render(RP, fid + "_cigarette_lit", 300, rotation=[8, -22, 0], unit=21), x - 40, 120)
    sh(render(RP, fid + "_cigarette_lit", 300, rotation=[8, -112, 0], unit=21), x - 40, 440)
    d.text((x + CW / 2 - 20, 780), name, font=bold(19), fill=(226, 186, 100), anchor="mm")
y = 830
d.text((40, y), "Juice and battery run down as you use it (Arcane Dragon shown):", font=bold(20), fill=(232, 228, 222))
for j, (suf, lab) in enumerate([("_cigarette_lit", "100%"), ("_cigarette_75", "75%"), ("_cigarette_50", "50%"),
                                ("_cigarette_25", "25%"), ("_butt", "dead")]):
    sh(render(RP, "dork_arcane_dragon" + suf, 220, rotation=[0, -10, 0], unit=15), 40 + j * 200, y + 20)
    d.text((40 + j * 200 + 110, y + 250), lab, font=sans(17), fill=(150, 146, 150), anchor="mm")
img.convert("RGB").save(OUT)
print("saved", OUT)
