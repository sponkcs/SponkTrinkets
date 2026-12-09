# Five silly fantasy brands: Dragon Puff (fancy Chinese packaging: lacquer red, gold foil, lucky clouds) and four
# in the style of classic American packs: Pandamonium (desert animal), Kung Puff (menthol swoosh),
# Lucky Stroke (bullseye roundel), Clouds (id holy_smokes; off-white, cream top, gold cloud outline; rainbow smoke).
# All flip-top boxes (Darkvale shape). Exec'd from make_pack.py (shares its namespace: pack_box, W/H/D, LID, ...).
import math as _m
from PIL import ImageChops

F_DIR = "/usr/share/fonts/truetype/"
F_SERIF_B = F_DIR + "liberation/LiberationSerif-Bold.ttf"
F_SANS_B = F_DIR + "dejavu/DejaVuSans-Bold.ttf"
F_COND_B = F_DIR + "dejavu/DejaVuSansCondensed-Bold.ttf"
F_CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"      # index 2 = Simplified Chinese (in Ubuntu fonts-noto-cjk)
GOLD_LO, GOLD, GOLD_HI = (150, 104, 30), (214, 168, 70), (255, 228, 140)


def fz_font(path, size):
    return ImageFont.truetype(path, max(6, int(size)), index=2) if path.endswith(".ttc") \
        else ImageFont.truetype(path, max(6, int(size)))


def fz_fit(path, text, max_w, start):
    size = int(start)
    while size > 6:
        f = fz_font(path, size)
        l, t, r, b = f.getbbox(text)
        if r - l <= max_w:
            return f
        size -= 2
    return fz_font(path, 6)


def fz_text(d, text, f, cx, y, fill, stroke=0, stroke_fill=None):
    l, t, r, b = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    d.text((cx - (r - l) / 2 - l, y - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)


def gradient(w, h, top, bottom, noise=3.0, seed=1):
    t = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(top, float) * (1 - t) + np.array(bottom, float) * t
    arr = np.repeat(arr, w, axis=1)
    arr += np.random.default_rng(seed).normal(0, noise, (h, w, 1))
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def gold_layer(size, mask, seed=0):
    """Gold foil: diagonal sheen bands, applied through a mask (L image)."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    sheen = 0.5 + 0.5 * np.sin((xx + yy) / max(w, h) * 9 + seed)
    arr = np.array(GOLD_LO, float) + (np.array(GOLD_HI, float) - np.array(GOLD_LO, float)) * sheen[..., None]
    g = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    g.putalpha(mask)
    return g


def draw_gold(im, draw_fn, seed=0):
    """Draw shapes with draw_fn(ImageDraw on an L mask), then fill them with gold foil."""
    mask = Image.new("L", im.size, 0)
    draw_fn(ImageDraw.Draw(mask))
    im.alpha_composite(gold_layer(im.size, mask, seed))


def cloud(d, cx, cy, r, fill=255, width=None):
    """Lucky cloud (xiangyun): three bumps with curled ends."""
    width = width or max(2, int(r * 0.18))
    for dx, dy, rr in ((-1.0, 0.15, 0.7), (0, -0.25, 0.9), (1.0, 0.15, 0.7)):
        x, y, q = cx + dx * r, cy + dy * r, rr * r
        d.arc((x - q, y - q, x + q, y + q), 180, 360, fill=fill, width=width)
    d.line((cx - r * 1.7, cy + r * 0.15, cx + r * 1.7, cy + r * 0.15), fill=fill, width=width)
    for sx in (-1, 1):
        x = cx + sx * r * 1.7
        q = r * 0.3
        d.arc((x - q, cy + r * 0.15 - 2 * q, x + q, cy + r * 0.15), 0 if sx > 0 else 90, 270 if sx > 0 else 360,
              fill=fill, width=width)


def border(d, W, H, inset, width, fill=255):
    d.rectangle((inset, inset, W - inset, H - inset), outline=fill, width=width)
    d.rectangle((inset + width * 3, inset + width * 3, W - inset - width * 3, H - inset - width * 3),
                outline=fill, width=max(1, width // 2))
    for cx, cy in ((inset, inset), (W - inset, inset), (inset, H - inset), (W - inset, H - inset)):
        d.rectangle((cx - width * 2.5, cy - width * 2.5, cx + width * 2.5, cy + width * 2.5), fill=fill)


def seal(im, cx, cy, size, chars, colour=(196, 30, 36)):
    """Red seal stamp with white characters, slightly worn."""
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2), radius=size * 0.08, fill=colour)
    inner = size * 0.82
    d.rectangle((cx - inner / 2, cy - inner / 2, cx + inner / 2, cy + inner / 2), outline=(255, 236, 226),
                width=max(2, int(size * 0.035)))
    if len(chars) == 1:
        fz_text(d, chars, fz_fit(F_CJK, chars, inner * 0.8, inner * 0.8), cx, cy - inner * 0.42, (255, 236, 226))
    else:
        f = fz_fit(F_CJK, chars[0], inner * 0.45, inner * 0.45)
        fz_text(d, chars[0], f, cx, cy - inner * 0.44, (255, 236, 226))
        fz_text(d, chars[1], f, cx, cy + inner * 0.02, (255, 236, 226))
    rng = np.random.default_rng(len(chars) + int(size))
    for _ in range(int(size * 0.6)):                                    # worn specks
        x, y = cx + (rng.random() - 0.5) * size, cy + (rng.random() - 0.5) * size
        d.point((x, y), fill=colour)


def seam_line(d, W, H):
    ys = H * (Y1 - LID) / (Y1 - Y0)
    d.line((0, ys, W, ys), fill=(0, 0, 0, 120), width=10)
    return ys


# ---------------------------------------------------------------- Dragon Puff: lacquer red and gold
def dragon(d, cx, cy, s):
    """Coiled dragon chasing a pearl (mask drawing)."""
    pts = []
    for i in range(80):
        t = i / 79
        a = t * 3.6 * _m.pi
        pts.append((cx + _m.sin(a) * s * 0.55 * (1 - t * 0.35), cy + (t - 0.5) * s * 1.6))
    for i in range(len(pts) - 1):
        w = int(s * 0.16 * (1 - i / len(pts)) + s * 0.03)
        d.line((pts[i], pts[i + 1]), fill=255, width=w)
        d.ellipse((pts[i][0] - w / 2, pts[i][1] - w / 2, pts[i][0] + w / 2, pts[i][1] + w / 2), fill=255)
    hx, hy = pts[0]
    d.ellipse((hx - s * 0.17, hy - s * 0.13, hx + s * 0.17, hy + s * 0.13), fill=255)                   # head
    d.polygon([(hx - s * 0.1, hy - s * 0.08), (hx - s * 0.26, hy - s * 0.32), (hx - s * 0.02, hy - s * 0.1)], fill=255)
    d.polygon([(hx + s * 0.1, hy - s * 0.08), (hx + s * 0.26, hy - s * 0.32), (hx + s * 0.02, hy - s * 0.1)], fill=255)
    d.line((hx + s * 0.14, hy + s * 0.04, hx + s * 0.5, hy - s * 0.05), fill=255, width=int(s * 0.025))  # whiskers
    d.line((hx - s * 0.14, hy + s * 0.04, hx - s * 0.5, hy - s * 0.05), fill=255, width=int(s * 0.025))
    for i in range(8, len(pts) - 4, 5):                                                                  # spines
        x, y = pts[i]
        d.polygon([(x - s * 0.05, y), (x + s * 0.12, y - s * 0.06), (x + s * 0.05, y + s * 0.04)], fill=255)


def dragon_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (186, 22, 28), (120, 8, 14), seed=21).convert("RGBA")
    d = ImageDraw.Draw(im)
    for cx, cy, r in ((0.2, 0.45, 0.08), (0.8, 0.62, 0.07), (0.25, 0.86, 0.06), (0.78, 0.38, 0.05)):   # embossed clouds
        cloud(d, W4 * cx, H4 * cy, W4 * r, fill=(150, 10, 18, 255), width=s * 4)
    ys = seam_line(d, W4, H4)
    draw_gold(im, lambda m: border(m, W4, H4, W4 * 0.04, s * 5), seed=1)
    draw_gold(im, lambda m: fz_text(m, "DRAGON PUFF", fz_fit(F_SERIF_B, "DRAGON PUFF", W4 * 0.78, H4 * 0.09),
                                   W4 / 2, H4 * 0.07, 255), seed=2)
    draw_gold(im, lambda m: fz_text(m, "龙 烟", fz_fit(F_CJK, "龙 烟", W4 * 0.4, H4 * 0.07), W4 / 2, H4 * 0.17, 255), seed=3)
    if not back:
        cx, cy, r = W4 / 2, H4 * 0.56, W4 * 0.33
        draw_gold(im, lambda m: m.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=s * 6), seed=4)
        draw_gold(im, lambda m: dragon(m, cx - r * 0.05, cy, r * 1.05), seed=5)
        d = ImageDraw.Draw(im)
        d.ellipse((cx + r * 0.45, cy - r * 0.75, cx + r * 0.75, cy - r * 0.45), fill=(255, 130, 40, 255))     # pearl
        d.ellipse((cx + r * 0.52, cy - r * 0.68, cx + r * 0.62, cy - r * 0.58), fill=(255, 230, 160, 255))
        draw_gold(im, lambda m: m.rectangle((W4 * 0.08, H4 * 0.83, W4 * 0.92, H4 * 0.92), fill=255), seed=6)
        d = ImageDraw.Draw(im)
        fz_text(d, "BREATHES FIRE SO YOU DON'T HAVE TO",
                fz_fit(F_COND_B, "BREATHES FIRE SO YOU DON'T HAVE TO", W4 * 0.78, H4 * 0.03), W4 / 2, H4 * 0.855,
                (120, 8, 14))
    else:
        draw_gold(im, lambda m: fz_text(m, "GOLDEN SCALE BLEND", fz_fit(F_SANS_B, "GOLDEN SCALE BLEND", W4 * 0.7, H4 * 0.04),
                                       W4 / 2, H4 * 0.55, 255), seed=7)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Pandamonium: tan pack (classic desert-animal style), panda face logo
NAVY = (28, 46, 104)


def circle_text(im, text, cx, cy, R, f, colour, top=True, spread=1.0):
    """Text set around a circle: along the top (reading clockwise) or the bottom (reading left to right)."""
    widths = [f.getlength(c) for c in text]
    total = sum(widths) * spread
    a = -total / 2
    for c, w in zip(text, widths):
        mid = (a + w * spread / 2) / R                      # radians from the top/bottom centre
        if top:
            px, py, rot = cx + R * _m.sin(mid), cy - R * _m.cos(mid), -_m.degrees(mid)
        else:
            px, py, rot = cx - R * _m.sin(-mid), cy + R * _m.cos(mid), _m.degrees(mid)
        g = Image.new("RGBA", (int(w * 3 + 20), int(f.size * 2.2)), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((g.width / 2, g.height / 2), c, font=f, fill=colour, anchor="mm")
        g = g.rotate(rot, resample=Image.BICUBIC)
        im.alpha_composite(g, (int(px - g.width / 2), int(py - g.height / 2)))
        a += w * spread


def panda_badge(im, cx, cy, R):
    """Pandamonium logo: round badge, bold flat panda in a little tiara, smoking a bamboo stalk."""
    black, white, cream = (26, 24, 30, 255), (252, 250, 244, 255), (250, 238, 206, 255)
    jade, jade_dk = (34, 132, 98, 255), (22, 100, 74, 255)
    d = ImageDraw.Draw(im)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=NAVY + (255,))                       # outer rim
    d.ellipse((cx - R * 0.95, cy - R * 0.95, cx + R * 0.95, cy + R * 0.95), fill=cream)   # text ring
    d.ellipse((cx - R * 0.66, cy - R * 0.66, cx + R * 0.66, cy + R * 0.66), fill=jade)    # inner disc
    f = fz_fit(F_SERIF_B, "PANDAMONIUM", R * 3.0, R * 0.19)
    circle_text(im, "PANDAMONIUM", cx, cy, R * 0.8, f, NAVY + (255,), top=True, spread=1.08)
    f2 = fz_fit(F_SANS_B, "BAMBOO BLEND", R * 2.0, R * 0.12)
    circle_text(im, "BAMBOO BLEND", cx, cy, R * 0.81, f2, NAVY + (255,), top=False, spread=1.25)
    for sx in (-1, 1):                                                                    # side dots
        d.ellipse((cx + sx * R * 0.8 - R * 0.035, cy - R * 0.035, cx + sx * R * 0.8 + R * 0.035, cy + R * 0.035),
                  fill=jade_dk)

    # the panda, clipped to the inner disc
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    u = R / 10
    hx, hy = cx - 0.4 * u, cy - 0.6 * u
    ld.ellipse((cx - 6.2 * u, cy + 2.6 * u, cx + 6.2 * u, cy + 12 * u), fill=black)                    # shoulders
    for ex in (-1, 1):                                                                                  # ears
        ld.ellipse((hx + ex * 3.0 * u - 1.6 * u, hy - 4.6 * u, hx + ex * 3.0 * u + 1.6 * u, hy - 1.4 * u), fill=black)
    ld.ellipse((hx - 4.2 * u, hy - 3.8 * u, hx + 4.2 * u, hy + 3.6 * u), fill=white)                   # head
    for ex in (-1, 1):                                                                                  # eye patches
        pw, ph = int(1.9 * u), int(2.6 * u)
        p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        ImageDraw.Draw(p).ellipse((0, 0, pw - 1, ph - 1), fill=black)
        p = p.rotate(ex * 38, resample=Image.BICUBIC, expand=True)
        px, py = hx + ex * 1.55 * u, hy + 0.1 * u
        layer.alpha_composite(p, (int(px - p.width / 2), int(py - p.height / 2)))
        ld = ImageDraw.Draw(layer)
        # half-lidded, relaxed eyes
        ld.chord((px - 0.45 * u, py - 0.5 * u, px + 0.45 * u, py + 0.4 * u), 0, 180, fill=white)
    ld.ellipse((hx - 0.55 * u, hy + 1.35 * u, hx + 0.55 * u, hy + 1.95 * u), fill=black)               # nose
    # bamboo "cigarette" from the corner of its mouth, glowing tip and a curl of smoke
    bx0, by0, bx1, by1 = hx + 0.6 * u, hy + 2.6 * u, hx + 5.4 * u, hy + 1.2 * u
    ld.line((bx0, by0, bx1, by1), fill=(110, 176, 74, 255), width=int(0.75 * u))
    for t in (0.35, 0.7):
        x, y = bx0 + (bx1 - bx0) * t, by0 + (by1 - by0) * t
        ld.line((x - 0.1 * u, y - 0.4 * u, x + 0.1 * u, y + 0.4 * u), fill=(60, 112, 44, 255), width=int(0.22 * u))
    ld.ellipse((bx1 - 0.4 * u, by1 - 0.4 * u, bx1 + 0.4 * u, by1 + 0.4 * u), fill=(255, 128, 36, 255))
    for k in range(3):
        sx, sy = bx1 + 0.4 * u + k * 0.25 * u, by1 - 1.2 * u - k * 1.5 * u
        ld.arc((sx - 0.9 * u, sy - 0.75 * u, sx + 0.9 * u, sy + 0.75 * u), 90 if k % 2 else 270, 270 if k % 2 else 90,
               fill=cream, width=int(0.32 * u))
    # paw holding it, coming up from the shoulders
    ld.ellipse((hx + 2.6 * u, hy + 1.9 * u, hx + 4.6 * u, hy + 3.9 * u), fill=black)
    ld.rectangle((hx + 2.8 * u, hy + 3.0 * u, hx + 4.4 * u, hy + 7.0 * u), fill=black)
    # little tiara
    tl = Image.new("RGBA", im.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(tl)
    ty = hy - 3.3 * u
    td.chord((hx - 2.0 * u, ty - 0.6 * u, hx + 2.0 * u, ty + 1.2 * u), 190, 350, fill=(255, 255, 255, 255))
    for dx, h in ((-1.3, 1.0), (-0.65, 1.35), (0.0, 1.8), (0.65, 1.35), (1.3, 1.0)):
        x = hx + dx * u
        td.polygon([(x - 0.36 * u, ty + 0.1 * u), (x, ty - h * u), (x + 0.36 * u, ty + 0.1 * u)], fill=(255, 255, 255, 255))
        td.ellipse((x - 0.17 * u, ty - h * u - 0.17 * u, x + 0.17 * u, ty - h * u + 0.17 * u), fill=(255, 255, 255, 255))
    layer.alpha_composite(gold_layer(im.size, tl.getchannel("A"), seed=3))
    ld = ImageDraw.Draw(layer)
    for dx, col in ((-0.65, (120, 200, 255, 255)), (0.0, (255, 90, 150, 255)), (0.65, (120, 200, 255, 255))):
        x, y, r = hx + dx * u, ty - 0.2 * u, (0.26 if dx == 0 else 0.2) * u
        ld.ellipse((x - r, y - r, x + r, y + r), fill=col)
    clip = Image.new("L", im.size, 0)
    ImageDraw.Draw(clip).ellipse((cx - R * 0.66, cy - R * 0.66, cx + R * 0.66, cy + R * 0.66), fill=255)
    # let the ears and tiara pop out over the ring, like a sticker; the body stays inside
    pop = Image.new("L", im.size, 0)
    ImageDraw.Draw(pop).rectangle((cx - R, cy - R, cx + R, hy - 1.0 * u), fill=255)
    from PIL import ImageChops
    keep = ImageChops.lighter(clip, ImageChops.multiply(pop, layer.getchannel("A")))
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), keep))
    im.alpha_composite(layer)


def arched_wordmark(im, text, cx, cy, width, height, colour, outline):
    """Letters set on a gentle arch with an outline and drop shadow, like a classic tobacco wordmark."""
    f = fz_fit(F_SERIF_B, text, width * 0.92, height)
    total = sum(f.getlength(c) for c in text)
    R = width * 1.6                                   # arch radius
    x = -total / 2
    for c in text:
        cw = f.getlength(c)
        mid = x + cw / 2
        a = mid / R                                   # radians along the arch
        px, py = cx + R * _m.sin(a), cy + R - R * _m.cos(a)
        glyph = Image.new("RGBA", (int(cw * 2 + 40), int(height * 2)), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        gx, gy = glyph.width / 2, glyph.height / 2
        gd.text((gx + height * 0.05, gy + height * 0.06), c, font=f, fill=(90, 60, 20, 150), anchor="mm")       # shadow
        gd.text((gx, gy), c, font=f, fill=colour, anchor="mm", stroke_width=max(2, int(height * 0.06)),
                stroke_fill=outline)
        glyph = glyph.rotate(-_m.degrees(a), resample=Image.BICUBIC)
        im.alpha_composite(glyph, (int(px - glyph.width / 2), int(py - glyph.height / 2)))
        x += cw


def panda_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (232, 202, 126), (204, 166, 92), seed=31).convert("RGBA")
    d = ImageDraw.Draw(im)
    seam_line(d, W4, H4)
    arched_wordmark(im, "PANDAMONIUM", W4 / 2, H4 * 0.135, W4 * 0.9, H4 * 0.085, NAVY + (255,), (250, 236, 190, 255))
    d = ImageDraw.Draw(im)
    if not back:
        panda_badge(im, W4 / 2, H4 * 0.585, W4 * 0.42)
        d = ImageDraw.Draw(im)
        d.rectangle((0, H4 * 0.88, W4, H4), fill=NAVY)
        fz_text(d, "BAMBOO FILTERS", fz_fit(F_SERIF_B, "BAMBOO FILTERS", W4 * 0.6, H4 * 0.045), W4 / 2, H4 * 0.905,
                (240, 220, 160))
    else:
        panda_badge(im, W4 / 2, H4 * 0.56, W4 * 0.32)
        d = ImageDraw.Draw(im)
        fz_text(d, "Choosy pandas choose Pandamonium", fz_fit(F_SERIF_B, "Choosy pandas choose Pandamonium", W4 * 0.84,
                H4 * 0.035), W4 / 2, H4 * 0.78, NAVY)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Kung Puff: white menthol pack with a teal swoosh
TEAL, TEAL_LT, ORANGE = (0, 146, 146), (90, 200, 196), (238, 116, 34)


def swoosh(d, W4, H4, fill):
    """A big boomerang swoosh, like a flying kick, low-left to high-right."""
    top, bot = [], []
    for i in range(41):
        t = i / 40
        x = W4 * (-0.05 + 1.12 * t)
        y = H4 * (0.86 - 0.5 * t ** 1.4)
        th = H4 * (0.03 + 0.16 * _m.sin(_m.pi * min(1, t * 1.15)))
        top.append((x, y - th))
        bot.append((x, y + th * 0.35))
    d.polygon(top + bot[::-1], fill=fill)


def kung_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (252, 252, 250), (236, 238, 236), seed=41).convert("RGBA")
    d = ImageDraw.Draw(im)
    seam_line(d, W4, H4)
    f = fz_fit("/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf", "Kung Puff", W4 * 0.82, H4 * 0.1)
    fz_text(d, "Kung Puff", f, W4 / 2, H4 * 0.07, ORANGE)
    fz_text(d, "M E N T H O L   K I C K", fz_fit(F_SANS_B, "M E N T H O L   K I C K", W4 * 0.6, H4 * 0.03), W4 / 2,
            H4 * 0.19, TEAL)
    if not back:
        swoosh(d, W4, H4, TEAL + (255,))
        d2 = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(d2)
        swoosh(sd, W4, H4 * 0.96, TEAL_LT + (255,))
        mask = Image.new("L", im.size, 0)
        swoosh(ImageDraw.Draw(mask), W4, H4, 255)
        im.alpha_composite(Image.composite(d2, Image.new("RGBA", im.size, (0, 0, 0, 0)), mask))
        d = ImageDraw.Draw(im)
        fz_text(d, "HI-YAH!", fz_fit(F_SANS_B, "HI-YAH!", W4 * 0.3, H4 * 0.04), W4 * 0.72, H4 * 0.9, ORANGE)
        fz_text(d, "100's", fz_fit(F_SANS_B, "100's", W4 * 0.2, H4 * 0.04), W4 * 0.22, H4 * 0.36, TEAL)
    else:
        swoosh(d, W4, H4 * 0.9, TEAL + (255,))
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Lucky Stroke: white pack, bullseye roundel
LS_RED, LS_NAVY = (206, 30, 38), (26, 32, 52)


def lucky_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (252, 251, 247), (240, 238, 232), seed=51).convert("RGBA")
    d = ImageDraw.Draw(im)
    seam_line(d, W4, H4)
    fz_text(d, "SINCE WHENEVER", fz_fit(F_SANS_B, "SINCE WHENEVER", W4 * 0.4, H4 * 0.025), W4 / 2, H4 * 0.12, LS_NAVY)
    cx, cy, r = W4 / 2, H4 * 0.56, W4 * 0.4 if not back else W4 * 0.3
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=LS_NAVY)
    d.ellipse((cx - r * 0.97, cy - r * 0.97, cx + r * 0.97, cy + r * 0.97), outline=(214, 168, 70), width=s * 2)
    d.ellipse((cx - r * 0.8, cy - r * 0.8, cx + r * 0.8, cy + r * 0.8), fill=(252, 251, 247))
    d.ellipse((cx - r * 0.66, cy - r * 0.66, cx + r * 0.66, cy + r * 0.66), fill=LS_RED)
    d.ellipse((cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62), outline=(252, 251, 247), width=s * 2)
    fz_text(d, "LUCKY", fz_fit(F_SERIF_B, "LUCKY", r * 1.0, r * 0.36), cx, cy - r * 0.38, (252, 251, 247))
    fz_text(d, "STROKE", fz_fit(F_SERIF_B, "STROKE", r * 1.05, r * 0.36), cx, cy + r * 0.02, (252, 251, 247))
    fz_text(d, "★ IT'S TOASTY ★", fz_fit(F_SANS_B, "★ IT'S TOASTY ★", r * 0.9, r * 0.11), cx, cy - r * 0.92,
            (252, 251, 247))
    fz_text(d, "FILTERS", fz_fit(F_SANS_B, "FILTERS", r * 0.6, r * 0.11), cx, cy + r * 0.83, (252, 251, 247))
    if not back:
        fz_text(d, "Lucky every time (mostly)", fz_fit(F_SERIF_B, "Lucky every time (mostly)", W4 * 0.7, H4 * 0.03),
                W4 / 2, H4 * 0.9, LS_NAVY)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Clouds (id holy_smokes): off-white pack, cream top, gold cloud outline
HS_WHITE, HS_CREAM, HS_INK = (246, 243, 236), (238, 224, 194), (128, 96, 40)


def cloud_outline(size, cx, cy, w, stroke):
    """Mask (L) of a puffy cloud drawn as an outline only."""
    shape = Image.new("L", size, 0)
    d = ImageDraw.Draw(shape)
    for dx, dy, r in ((-0.30, 0.06, 0.22), (-0.06, -0.12, 0.30), (0.24, -0.02, 0.25), (0.40, 0.12, 0.17),
                      (-0.44, 0.16, 0.14)):
        d.ellipse((cx + (dx - r) * w, cy + (dy - r) * w, cx + (dx + r) * w, cy + (dy + r) * w), fill=255)
    d.rounded_rectangle((cx - 0.56 * w, cy + 0.02 * w, cx + 0.56 * w, cy + 0.30 * w), radius=0.14 * w, fill=255)
    inner = shape.filter(ImageFilter.MinFilter(int(stroke) | 1))
    return ImageChops.subtract(shape, inner)


def holy_front(w, h, back=False):
    """Clouds: off-white pack, cream top, gold outline of a cloud."""
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, HS_WHITE, (236, 232, 222), noise=2.0, seed=61).convert("RGBA")
    d = ImageDraw.Draw(im)
    ys = H4 * (Y1 - LID) / (Y1 - Y0)
    d.rectangle((0, 0, W4, ys), fill=HS_CREAM + (255,))                                    # cream top
    seam_line(d, W4, H4)
    draw_gold(im, lambda m: m.line((W4 * 0.06, ys - H4 * 0.03, W4 * 0.94, ys - H4 * 0.03), fill=255, width=s * 3), seed=1)
    draw_gold(im, lambda m: fz_text(m, "CLOUDS", fz_fit(F_SERIF_B, "CLOUDS", W4 * 0.7, H4 * 0.1),
                                   W4 / 2, H4 * 0.09, 255), seed=2)
    cw = W4 * (0.78 if not back else 0.58)
    outline = cloud_outline(im.size, W4 / 2 + W4 * 0.01, H4 * 0.6, cw, s * 9)
    im.alpha_composite(gold_layer(im.size, outline, seed=3))
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Chaos: pink-to-blue gradient, purple ouroboros, glitter ball
CH_PINK, CH_BLUE, CH_PURPLE, CH_PURPLE_DK, CH_PURPLE_LT = (255, 150, 200), (150, 210, 255), (122, 52, 176), (78, 26, 120), (176, 120, 226)


def diag_gradient(W, H, a, b, seed=71):
    yy, xx = np.mgrid[0:H, 0:W]
    t = np.clip((xx / W * 0.35 + yy / H * 0.65), 0, 1)[..., None]
    arr = np.array(a, float) * (1 - t) + np.array(b, float) * t
    arr += np.random.default_rng(seed).normal(0, 1.5, (H, W, 1))
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def glitter_ball(im, cx, cy, r, seed=5):
    """Pink sphere with a soft highlight and glitter sparkles."""
    W, H = im.size
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = (xx - cx) / r, (yy - cy) / r
    dist = np.sqrt(dx * dx + dy * dy)
    inside = dist <= 1
    shade = np.clip(1.0 - 0.55 * np.sqrt(np.clip((dx + 0.35) ** 2 + (dy + 0.4) ** 2, 0, 4)) / 1.4, 0, 1)
    base = np.array([226, 70, 150], float) + (np.array([255, 210, 236], float) - np.array([226, 70, 150], float)) * shade[..., None]
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = base.clip(0, 255).astype(np.uint8)
    rgba[..., 3] = np.where(inside, 255, 0)
    rng = np.random.default_rng(seed)
    glitter = (rng.random((H, W)) > 0.985) & inside
    rgba[glitter, :3] = [255, 255, 255]
    pinkg = (rng.random((H, W)) > 0.988) & inside
    rgba[pinkg, :3] = [255, 120, 200]
    im.alpha_composite(Image.fromarray(rgba))
    d = ImageDraw.Draw(im)
    for _ in range(9):                                                   # little four-point sparkles
        a, rr = rng.random() * _m.tau, (0.3 + rng.random() * 0.9) * r
        x, y, q = cx + _m.cos(a) * rr, cy + _m.sin(a) * rr, r * (0.06 + rng.random() * 0.06)
        d.polygon([(x, y - q * 2), (x + q * 0.4, y - q * 0.4), (x + q * 2, y), (x + q * 0.4, y + q * 0.4),
                   (x, y + q * 2), (x - q * 0.4, y + q * 0.4), (x - q * 2, y), (x - q * 0.4, y - q * 0.4)],
                  fill=(255, 255, 255, 235))


def ouroboros(im, cx, cy, R):
    """Purple dragon in a ring, biting its own tail. Head at the top, body runs clockwise and tapers to the tail."""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    start, end = -76, 270                                                # degrees, 0 = right, clockwise (screen); tail ends in the jaws
    n = 260
    pts = []
    for i in range(n + 1):
        t = i / n
        a = _m.radians(start + (end - start) * t)
        w = R * (0.2 * (1 - t) ** 0.8 + 0.035)                           # thick neck, thin tail
        pts.append((cx + _m.cos(a) * R, cy + _m.sin(a) * R, w, a))
    for x, y, w, a in pts:                                               # outline pass
        d.ellipse((x - w - R * 0.025, y - w - R * 0.025, x + w + R * 0.025, y + w + R * 0.025), fill=CH_PURPLE_DK + (255,))
    for i, (x, y, w, a) in enumerate(pts):                               # dorsal spikes on the outside
        if i % 14 == 6 and i < n - 20:
            ox, oy = _m.cos(a), _m.sin(a)
            tx, ty = -oy, ox
            d.polygon([(x + ox * w * 0.6 - tx * w * 0.5, y + oy * w * 0.6 - ty * w * 0.5),
                       (x + ox * (w + R * 0.13), y + oy * (w + R * 0.13)),
                       (x + ox * w * 0.6 + tx * w * 0.5, y + oy * w * 0.6 + ty * w * 0.5)], fill=CH_PURPLE_DK + (255,))
    for x, y, w, a in pts:                                               # body
        d.ellipse((x - w, y - w, x + w, y + w), fill=CH_PURPLE + (255,))
    for x, y, w, a in pts:                                               # pale belly on the inner side
        ix, iy = x - _m.cos(a) * w * 0.45, y - _m.sin(a) * w * 0.45
        q = w * 0.45
        d.ellipse((ix - q, iy - q, ix + q, iy + q), fill=CH_PURPLE_LT + (255,))
    for i, (x, y, w, a) in enumerate(pts):                               # scale marks along the back
        if i % 9 == 0 and i < n - 12:
            ox, oy = _m.cos(a), _m.sin(a)
            sx, sy, q = x + ox * w * 0.35, y + oy * w * 0.35, w * 0.4
            d.arc((sx - q, sy - q, sx + q, sy + q), _m.degrees(a) - 60, _m.degrees(a) + 60, fill=CH_PURPLE_DK + (255,),
                  width=max(2, int(R * 0.012)))
    # head at the start of the body, facing back along the ring toward the tail tip (counter-clockwise)
    hx, hy, hw, ha = pts[0]
    fwd = (_m.sin(ha), -_m.cos(ha))                                      # counter-clockwise tangent
    side = (_m.cos(ha), _m.sin(ha))                                      # outward
    HS = 1.45                                                            # head size
    def P(f, s):
        f, s = f * HS, s * HS + 0.04
        return (hx + fwd[0] * f * R + side[0] * s * R, hy + fwd[1] * f * R + side[1] * s * R)
    lw = max(2, int(R * 0.018))
    dk, body_c, belly = CH_PURPLE_DK + (255,), CH_PURPLE + (255,), CH_PURPLE_LT + (255,)
    # neck frill: a fan of spines behind the head
    for f0, s0, f1, s1 in ((-0.12, 0.2, -0.3, 0.36), (-0.14, 0.08, -0.36, 0.14), (-0.13, -0.04, -0.34, -0.12)):
        d.polygon([P(f0, s0 - 0.07), P(f1, s1), P(f0 + 0.04, s0 + 0.05)], fill=dk)
    # two long horns sweeping back
    d.polygon([P(0.02, 0.22), P(-0.4, 0.46), P(-0.34, 0.4), P(0.1, 0.19)], fill=dk)
    d.polygon([P(-0.02, 0.15), P(-0.36, 0.27), P(-0.31, 0.22), P(0.05, 0.12)], fill=dk)
    # lower jaw, open around the tail
    d.polygon([P(-0.08, -0.04), P(0.18, -0.06), P(0.44, -0.1), P(0.42, -0.16), P(0.16, -0.2), P(-0.1, -0.2)],
              fill=belly, outline=dk, width=lw)
    for k in range(4):                                                        # lower teeth
        f = 0.2 + k * 0.06
        d.polygon([P(f, -0.08), P(f + 0.02, -0.03), P(f + 0.04, -0.08)], fill=(255, 250, 240, 255))
    # skull and long snout with a brow ridge
    d.polygon([P(-0.14, 0.2), P(0.02, 0.25), P(0.14, 0.24), P(0.24, 0.17), P(0.44, 0.1), P(0.5, 0.05),
               P(0.48, -0.01), P(0.2, 0.0), P(-0.06, -0.02), P(-0.14, 0.06)], fill=body_c, outline=dk, width=lw)
    for k in range(4):                                                        # upper fangs
        f = 0.22 + k * 0.06
        d.polygon([P(f, 0.0), P(f + 0.02, -0.06), P(f + 0.04, 0.0)], fill=(255, 250, 240, 255))
    d.line((*P(0.02, 0.2), *P(0.22, 0.15)), fill=dk, width=lw)               # brow ridge
    ex, ey = P(0.12, 0.12)                                                    # eye under the brow
    q = R * 0.055
    d.ellipse((ex - q * 1.3, ey - q, ex + q * 1.3, ey + q), fill=(255, 220, 90, 255))
    d.ellipse((ex - q * 0.3, ey - q * 0.95, ex + q * 0.3, ey + q * 0.95), fill=(30, 10, 40, 255))
    nx, ny = P(0.44, 0.07)                                                    # nostril
    d.ellipse((nx - R * 0.016, ny - R * 0.012, nx + R * 0.016, ny + R * 0.012), fill=dk)
    d.line((*P(0.46, 0.02), *P(0.56, -0.08), *P(0.52, -0.2)), fill=dk, width=max(2, int(R * 0.012)))   # whisker
    im.alpha_composite(layer)


def chaos_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = diag_gradient(W4, H4, CH_PINK, CH_BLUE).convert("RGBA")
    d = ImageDraw.Draw(im)
    seam_line(d, W4, H4)
    f = fz_fit(F_SERIF_B, "CHAOS", W4 * 0.7, H4 * 0.11)
    fz_text(d, "CHAOS", f, W4 / 2, H4 * 0.085, CH_PURPLE + (255,), stroke=s * 3, stroke_fill=(255, 255, 255, 255))
    cx, cy = W4 / 2, H4 * (0.6 if not back else 0.58)
    R = W4 * (0.3 if not back else 0.22)
    glitter_ball(im, cx, cy, R * 0.5)
    ouroboros(im, cx, cy, R)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- shared: sides, top, models
def side_art(w, h, bg, trim, text, font=None, lid_bg=None):
    s = 4
    W4, H4 = w * s, h * s
    im = Image.new("RGBA", (W4, H4), bg + (255,))
    d = ImageDraw.Draw(im)
    if lid_bg:
        d.rectangle((0, 0, W4, H4 * (Y1 - LID) / (Y1 - Y0)), fill=lid_bg + (255,))
    seam_line(d, W4, H4)
    draw_gold(im, lambda m: (m.line((W4 * 0.15, H4 * 0.32, W4 * 0.15, H4 * 0.95), fill=255, width=s * 2),
                             m.line((W4 * 0.85, H4 * 0.32, W4 * 0.85, H4 * 0.95), fill=255, width=s * 2)), seed=9)
    t = Image.new("RGBA", (int(H4 * 0.55), int(W4 * 0.55)), (0, 0, 0, 0))
    td = ImageDraw.Draw(t)
    fz_text(td, text, fz_fit(font or F_SERIF_B, text, t.width * 0.95, t.height * 0.8), t.width / 2, t.height * 0.1,
            trim + (255,))
    t = t.rotate(90, expand=True)
    im.alpha_composite(t, (int((W4 - t.width) / 2), int(H4 * 0.36)))
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


def top_art(w, h, bg):
    im = Image.new("RGBA", (w, h), bg + (255,))
    draw_gold(im, lambda m: m.rectangle((w * 0.42, h * 0.12, w * 0.58, h * 0.88), fill=255), seed=11)
    return im.convert("RGB")


FANCY = {
    #  id              front fn      bg (sides/top)    side text      side font  cigarette colours / lengths
    "dragon_puff": (dragon_front, (150, 14, 20), GOLD, "DRAGON PUFF", None,
                    {"filter": (196, 140, 76), "filter_speck": (170, 112, 56), "band": GOLD, "band_hi": GOLD_HI,
                     "paper": (246, 244, 238), "filter_end": (206, 150, 96), "filter_end_hi": (186, 128, 76)},
                    dict(filter_len=2.8, band_len=0.35, paper_full=6.8)),
    "pandamonium": (panda_front, (214, 178, 106), (28, 46, 104), "PANDAMONIUM", None,
                    {"filter": (150, 222, 140), "filter_speck": (128, 204, 118), "band": (176, 132, 60), "band_hi": (214, 170, 90),
                     "paper": (250, 250, 246), "filter_end": (160, 228, 150), "filter_end_hi": (120, 196, 110)},   # light green filter
                    dict(filter_len=2.8, band_len=0.25, paper_full=6.8)),
    "kung_puff": (kung_front, (0, 146, 146), (252, 252, 250), "Kung Puff", "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf",
                  {"filter": (214, 160, 96), "filter_speck": (186, 128, 70), "band": (0, 146, 146), "band_hi": (90, 200, 196),
                   "paper": (252, 252, 250), "filter_end": (220, 170, 110), "filter_end_hi": (196, 144, 86)},
                  dict(filter_len=3.4, band_len=0.25, paper_full=8.6)),
    "lucky_stroke": (lucky_front, (252, 251, 247), (206, 30, 38), "LUCKY STROKE", None,
                     {"filter": (246, 246, 242), "filter_speck": (230, 230, 226), "band": (206, 30, 38), "band_hi": (236, 70, 70),
                      "paper": (252, 252, 250), "filter_end": (240, 240, 236), "filter_end_hi": (214, 214, 210)},
                     dict(filter_len=2.8, band_len=0.3, paper_full=6.8)),
    "holy_smokes": (holy_front, HS_WHITE, GOLD, "CLOUDS", None,
                    {"filter": (246, 244, 238), "filter_speck": (232, 228, 220), "band": GOLD, "band_hi": GOLD_HI,
                     "paper": (252, 250, 246), "filter_end": (236, 232, 224), "filter_end_hi": (210, 204, 194)},
                    dict(filter_len=2.8, band_len=0.3, paper_full=6.8)),
    "chaos": (chaos_front, CH_PINK, CH_PURPLE, "CHAOS", None,
              {"filter": (232, 84, 156), "filter_speck": (214, 66, 138), "band": CH_BLUE, "band_hi": (206, 236, 255),
               "paper": (255, 200, 226), "filter_end": (236, 100, 166), "filter_end_hi": (200, 60, 130)},
              dict(filter_len=2.8, band_len=0.35, paper_full=6.8)),
}
TOP_BG = {"holy_smokes": HS_CREAM, "chaos": CH_BLUE}          # packs whose lid/top is a different colour from the body

for fid, (front_fn, bg, trim, side_text, side_font, cig_cols, cig_len) in FANCY.items():
    a1 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    a1.paste(front_fn(W, H), (0, 0))
    a1.paste(side_art(D, H, bg, trim, side_text, side_font, TOP_BG.get(fid)), (288, 0))
    a1.paste(side_art(D, H, bg, trim, side_text, side_font, TOP_BG.get(fid)), (400, 0))
    a1.save(TEX / f"{fid}_pack.png")
    a2 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    a2.paste(front_fn(W, H, back=True), (0, 0))
    a2.paste(top_art(D, W, TOP_BG.get(fid, bg)), (288, 0))
    a2.paste(top_art(D, W, TOP_BG.get(fid, bg)), (400, 0))
    a2.save(TEX / f"{fid}_pack_back.png")
    build_cigarette(fid, cig_cols, **cig_len)

    tex = {"front": f"sponktrinkets:item/{fid}_pack", "back": f"sponktrinkets:item/{fid}_pack_back",
           "inside": "sponktrinkets:item/darkvale_classic_pack_inside", "cig": f"sponktrinkets:item/{fid}_cigarette",
           "particle": f"sponktrinkets:item/{fid}_pack"}
    MODELS[f"{fid}_pack"] = {"texture_size": [512, 512], "textures": tex, "elements": [pack_box(Y0, Y1, 0)],
                             "display": PACK_DISPLAY, "gui_light": "front"}
    lid = pack_box(LID, Y1, 0, down_face=True, rotation={"angle": -45, "axis": "x", "origin": [8, LID, Z0]})
    lid["faces"]["down"] = {"uv": [0, 0, 16, 16], "texture": "#inside", "rotation": 90}
    filters = nu_tips if cig_len.get("thick") else tips             # slim or regular filter tops
    MODELS[f"{fid}_pack_open"] = {
        "texture_size": [512, 512], "textures": tex,
        "elements": [pack_box(Y0, LID, int((Y1 - LID) * PX), interior_up=True), lid] + filters,
        "display": PACK_DISPLAY, "gui_light": "front"}
