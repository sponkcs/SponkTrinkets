"""Mockup sheet for the five mythic lighters (docs/mythic_lighters.png)."""
import os
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render3d import render

RP, OUT = sys.argv[1], sys.argv[2]
F = "/usr/share/fonts/truetype/dejavu/"
serif_b = ImageFont.truetype(F + "DejaVuSerif-Bold.ttf", 44)
sans = lambda s: ImageFont.truetype(F + "DejaVuSans.ttf", s)
sans_b = lambda s: ImageFont.truetype(F + "DejaVuSans-Bold.ttf", s)
GREY = (150, 146, 150)

MYTHICS = [
    ("inferno", "Inferno Drake", (255, 90, 31), "crimson flame", "embers, lava drips"),
    ("frostbite", "Frostbite", (159, 227, 255), "icy white flame", "snowflakes, frost"),
    ("voidheart", "Voidheart", (199, 125, 255), "violet flame", "portal swirl"),
    ("soulfire", "Soulfire", (79, 227, 236), "soul-blue flame", "soul flames, rising souls"),
    ("stormcaller", "Stormcaller", (255, 216, 74), "white-gold flame", "electric sparks"),
]

W, H = 1900, 760
img = Image.new("RGBA", (W, H), (22, 20, 26, 255))
d = ImageDraw.Draw(img)
d.text((60, 36), "SponkTrinkets · Mythic Flip Lighters", font=serif_b, fill=(240, 236, 228))
d.text((62, 96), "Own case art, coloured flame and particles at the flame, on striking, and trailing every trick. "
                 "Enchanted glint in hand.", font=sans(19), fill=GREY)


PAD = 60


def glow(im, colour):
    """Soft coloured glow behind the lighter (padded so the blur isn't clipped)."""
    a = Image.new("L", (im.width + 2 * PAD, im.height + 2 * PAD), 0)
    a.paste(im.getchannel("A"), (PAD, PAD))
    a = a.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.55))
    g = Image.new("RGBA", a.size, colour + (0,))
    g.putalpha(a)
    return g


cw, ch = 352, 560
for i, (key, name, col, flame, parts) in enumerate(MYTHICS):
    x, y = 50 + i * (cw + 12), 150
    d.rounded_rectangle((x, y, x + cw, y + ch), 18, fill=(34, 32, 39))
    lit = render(RP, f"flip_lighter_{key}_lit", 440, rotation=[16, -35, 0], unit=31)
    img.alpha_composite(glow(lit, col), (x - 44 - PAD, y + 40 - PAD))
    img.alpha_composite(lit, (x - 44, y + 40))
    # inventory slot with the closed lighter
    sx, sy, sz = x + cw - 104, y + 14, 88
    d.rectangle((sx, sy, sx + sz, sy + sz), fill=(139, 139, 139))
    d.line((sx, sy, sx + sz, sy), fill=(55, 55, 55), width=4)
    d.line((sx, sy, sx, sy + sz), fill=(55, 55, 55), width=4)
    d.line((sx, sy + sz, sx + sz, sy + sz), fill=(255, 255, 255), width=4)
    d.line((sx + sz, sy, sx + sz, sy + sz), fill=(255, 255, 255), width=4)
    img.alpha_composite(render(RP, f"flip_lighter_{key}_closed", sz - 6), (sx + 3, sy + 3))
    d = ImageDraw.Draw(img)
    d.text((x + 20, y + ch - 132), "✦ MYTHIC ✦", font=sans_b(15), fill=col)
    d.text((x + 20, y + ch - 108), name, font=sans_b(24), fill=col)
    d.text((x + 20, y + ch - 70), flame, font=sans(16), fill=(220, 216, 210))
    d.text((x + 20, y + ch - 44), parts, font=sans(16), fill=GREY)

img.convert("RGB").save(OUT)
print("saved", OUT)
