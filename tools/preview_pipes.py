"""Mockup sheet for the pipes: each pipe in profile, unlit and lit, plus inventory slots."""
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
GOLD, GREY = (226, 186, 100), (150, 146, 150)

W, H = 1600, 980
img = Image.new("RGBA", (W, H), (26, 24, 28, 255))
d = ImageDraw.Draw(img)
d.text((60, 36), "SponkTrinkets · Pipes", font=serif_b, fill=(240, 236, 228))
d.text((62, 96), "Mockup render, not an in-game screenshot. Light once with a lighter in your inventory; stays lit 5 minutes.",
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


rows = [("shire_pipe", "Shire Pipe", "long stem, one-piece orange wood"),
        ("cherry_pipe", "Cherrywood Pipe", "classic bent cherrywood, black stem")]
for i, (pid, title, sub) in enumerate(rows):
    y = 150 + i * 400
    d.rounded_rectangle((50, y, W - 50, y + 370), 18, fill=(36, 34, 39))
    shadowed(render(RP, pid, 640, rotation=[8, -18, 0], unit=30), 70, y - 120)
    shadowed(render(RP, pid + "_lit", 640, rotation=[60, -18, 0], unit=30), 760, y - 140)
    d.text((80, y + 300), title, font=sans_b(24), fill=GOLD)
    d.text((80, y + 334), sub, font=sans(16), fill=GREY)
    d.text((800, y + 334), "lit: the bowl glows (seen from above)", font=sans(16), fill=GREY)
    slot(W - 280, y + 20, pid)
    slot(W - 160, y + 20, pid + "_lit")
img.convert("RGB").save(OUT)
print("saved", OUT)
