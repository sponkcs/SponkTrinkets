# Five silly fantasy brands: Dragon Puff (fancy Chinese packaging: lacquer red, gold foil, lucky clouds) and four
# in the style of classic American packs: Pandamonium (desert animal), Kung Puff (menthol swoosh),
# Lucky Stroke (bullseye roundel), Holy Smokes (royal crest; rainbow smoke).
# All flip-top boxes (Darkvale shape). Exec'd from make_pack.py (shares its namespace: pack_box, W/H/D, LID, ...).
import math as _m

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


# ---------------------------------------------------------------- Pandamonium: tan desert pack (classic desert-animal style)
NAVY = (28, 46, 104)


def palm(d, x, base, h, col):
    """Palm tree: leaning trunk and drooping fronds."""
    tx, ty = x + h * 0.1, base - h
    d.line((x, base, x + h * 0.04, base - h * 0.5, tx, ty), fill=col, width=int(h * 0.06), joint="curve")
    for a, L in ((-170, 0.5), (-140, 0.42), (-40, 0.42), (-10, 0.5), (-95, 0.3)):
        r = _m.radians(a)
        pts = []
        for i in range(9):
            t = i / 8
            pts.append((tx + _m.cos(r) * h * L * t, ty + _m.sin(r) * h * L * t + (h * 0.35 * L) * t * t * 1.4))
        for i in range(len(pts) - 1):
            d.line((pts[i], pts[i + 1]), fill=col, width=max(2, int(h * 0.07 * (1 - i / 9))))


def panda_side(im, cx, base, s):
    """Pandamonium mascot: a chubby panda sitting up, munching a bamboo stalk, wearing a little tiara.
    s = overall height. Drawn on its own layer, then given a navy outline and a soft ground shadow."""
    black, white, shade = (26, 24, 30, 255), (252, 250, 244, 255), (222, 218, 210, 255)
    pad = (120, 110, 116, 255)
    green, green_dk, green_lt = (104, 168, 72, 255), (60, 112, 44, 255), (150, 204, 104, 255)
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    u = s / 10.0                                                    # drawing unit

    # body: a big round pear, belly shading
    d.ellipse((cx - 3.3 * u, base - 6.0 * u, cx + 3.3 * u, base - 0.2 * u), fill=white)
    d.ellipse((cx - 2.3 * u, base - 4.2 * u, cx + 2.3 * u, base - 0.4 * u), fill=shade)
    d.ellipse((cx - 2.0 * u, base - 4.4 * u, cx + 2.0 * u, base - 0.9 * u), fill=white)
    # back legs: chunky black, sticking out front, with paw pads
    for sx in (-1, 1):
        d.ellipse((cx + sx * 1.4 * u - 1.6 * u, base - 2.4 * u, cx + sx * 1.4 * u + 1.6 * u, base + 0.1 * u), fill=black)
        px = cx + sx * 2.0 * u
        d.ellipse((px - 0.8 * u, base - 1.5 * u, px + 0.8 * u, base - 0.1 * u), fill=black)
        d.ellipse((px - 0.45 * u, base - 1.15 * u, px + 0.45 * u, base - 0.35 * u), fill=pad)
        for k in (-0.4, 0.0, 0.4):
            d.ellipse((px + k * u - 0.14 * u, base - 1.45 * u, px + k * u + 0.14 * u, base - 1.17 * u), fill=pad)
    # shoulder band across the top of the chest
    d.chord((cx - 3.4 * u, base - 6.6 * u, cx + 3.4 * u, base - 2.6 * u), 180, 360, fill=black)
    # bamboo stalk held in both paws, leaning a little
    def seg(x0, y0, x1, y1, w):
        d.line((x0, y0, x1, y1), fill=green, width=int(w))
        d.line((x0 - w * 0.25, y0, x1 - w * 0.25, y1), fill=green_lt, width=int(w * 0.25))
    sx0, sy0, sx1, sy1 = cx + 0.3 * u, base - 0.6 * u, cx + 1.9 * u, base - 7.0 * u      # up to its mouth
    seg(sx0, sy0, sx1, sy1, 0.7 * u)
    for t in (0.22, 0.48, 0.74):                                                     # nodes
        x, y = sx0 + (sx1 - sx0) * t, sy0 + (sy1 - sy0) * t
        d.line((x - 0.45 * u, y + 0.05 * u, x + 0.45 * u, y - 0.05 * u), fill=green_dk, width=int(0.18 * u))
    for (t, dx, dy) in ((0.92, 1.8, -0.6), (1.0, 1.2, -1.4), (0.82, 1.7, 0.3)):     # leaves, sticking out sideways
        x, y = sx0 + (sx1 - sx0) * t, sy0 + (sy1 - sy0) * t
        d.polygon([(x, y), (x + dx * 0.5 * u, y + dy * u - 0.35 * u), (x + dx * u, y + dy * u),
                   (x + dx * 0.5 * u, y + dy * u + 0.25 * u)], fill=green)
    # arms: black, wrapped round the stalk
    d.ellipse((cx - 2.9 * u, base - 5.6 * u, cx + 0.2 * u, base - 3.4 * u), fill=black)
    d.ellipse((cx - 0.4 * u, base - 4.6 * u, cx + 1.6 * u, base - 3.0 * u), fill=black)            # left paw on stalk
    d.ellipse((cx + 1.2 * u, base - 6.4 * u, cx + 3.3 * u, base - 4.4 * u), fill=black)
    d.ellipse((cx + 0.6 * u, base - 6.9 * u, cx + 2.4 * u, base - 5.4 * u), fill=black)            # right paw higher up
    # head
    hx, hy, hr = cx - 0.3 * u, base - 7.6 * u, 2.5 * u
    for ex in (-1, 1):                                                                              # ears
        d.ellipse((hx + ex * 1.75 * u - 0.95 * u, hy - 2.55 * u, hx + ex * 1.75 * u + 0.95 * u, hy - 0.75 * u), fill=black)
    d.ellipse((hx - hr * 1.08, hy - hr, hx + hr * 1.08, hy + hr * 0.88), fill=white)
    for ex in (-1, 1):                                                                              # eye patches
        pw, ph = int(1.15 * u), int(1.6 * u)
        p = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        ImageDraw.Draw(p).ellipse((0, 0, pw - 1, ph - 1), fill=black)
        p = p.rotate(ex * 32, resample=Image.BICUBIC, expand=True)
        px, py = hx + ex * 0.95 * u, hy - 0.05 * u
        layer.alpha_composite(p, (int(px - p.width / 2), int(py - p.height / 2)))
    d = ImageDraw.Draw(layer)
    for ex in (-1, 1):
        px, py = hx + ex * 0.92 * u, hy - 0.2 * u
        d.ellipse((px - 0.28 * u, py - 0.28 * u, px + 0.28 * u, py + 0.28 * u), fill=white)
        d.ellipse((px - 0.18 * u, py - 0.16 * u, px + 0.14 * u, py + 0.16 * u), fill=black)
        d.ellipse((px - 0.13 * u, py - 0.13 * u, px - 0.02 * u, py - 0.02 * u), fill=white)        # shine
    d.ellipse((hx - 0.38 * u, hy + 0.55 * u, hx + 0.38 * u, hy + 0.95 * u), fill=black)            # nose
    d.ellipse((hx - 0.36 * u, hy + 1.1 * u, hx + 0.36 * u, hy + 1.5 * u), fill=(150, 56, 66, 255))  # munching mouth
    # a bamboo leaf sticking out of its mouth
    d.polygon([(hx + 0.2 * u, hy + 1.3 * u), (hx + 1.3 * u, hy + 1.0 * u), (hx + 2.3 * u, hy + 1.5 * u),
               (hx + 1.2 * u, hy + 1.6 * u)], fill=green)
    # little tiara between the ears
    tiara = Image.new("RGBA", im.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(tiara)
    ty = hy - hr * 0.82
    td.chord((hx - 1.5 * u, ty - 0.5 * u, hx + 1.5 * u, ty + 0.9 * u), 190, 350, fill=(255, 255, 255, 255))   # band
    for k, (dx, h) in enumerate(((-1.0, 0.75), (-0.5, 1.05), (0.0, 1.45), (0.5, 1.05), (1.0, 0.75))):         # points
        x = hx + dx * u
        td.polygon([(x - 0.28 * u, ty + 0.05 * u), (x, ty - h * u), (x + 0.28 * u, ty + 0.05 * u)], fill=(255, 255, 255, 255))
        td.ellipse((x - 0.13 * u, ty - h * u - 0.13 * u, x + 0.13 * u, ty - h * u + 0.13 * u), fill=(255, 255, 255, 255))
    tmask = tiara.getchannel("A")
    layer.alpha_composite(gold_layer(im.size, tmask, seed=3))
    d = ImageDraw.Draw(layer)
    for dx, col in ((-0.5, (120, 200, 255, 255)), (0.0, (255, 90, 150, 255)), (0.5, (120, 200, 255, 255))):  # gems
        x, y = hx + dx * u, ty - 0.15 * u
        r = 0.2 * u if dx == 0 else 0.15 * u
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    # navy outline around the whole panda, and a soft shadow on the sand
    alpha = layer.getchannel("A").point(lambda v: 255 if v > 40 else 0)
    outline = alpha.filter(ImageFilter.MaxFilter(int(u * 0.35) | 1))
    shadow = Image.new("L", im.size, 0)
    ImageDraw.Draw(shadow).ellipse((cx - 3.8 * u, base - 0.5 * u, cx + 3.8 * u, base + 0.6 * u), fill=110)
    empty = Image.new("RGBA", im.size, (0, 0, 0, 0))
    im.alpha_composite(Image.composite(Image.new("RGBA", im.size, (90, 60, 30, 255)), empty,
                                       shadow.filter(ImageFilter.GaussianBlur(u * 0.4))))
    im.alpha_composite(Image.composite(Image.new("RGBA", im.size, NAVY + (255,)), empty, outline))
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
    arched_wordmark(im, "PANDAMONIUM", W4 / 2, H4 * 0.105, W4 * 0.9, H4 * 0.085, NAVY + (255,), (250, 236, 190, 255))
    d = ImageDraw.Draw(im)
    fz_text(d, "TURKISH & DOMESTIC BAMBOO BLEND", fz_fit(F_COND_B, "TURKISH & DOMESTIC BAMBOO BLEND", W4 * 0.74, H4 * 0.03),
            W4 / 2, H4 * 0.18, NAVY)
    if not back:
        horizon = H4 * 0.72
        sand = (176, 132, 70)
        d.polygon([(W4 * 0.08, horizon), (W4 * 0.3, H4 * 0.5), (W4 * 0.52, horizon)], fill=sand)            # pyramids
        d.polygon([(W4 * 0.3, H4 * 0.5), (W4 * 0.52, horizon), (W4 * 0.38, horizon)], fill=(150, 108, 54))
        d.polygon([(W4 * 0.5, horizon), (W4 * 0.66, H4 * 0.56), (W4 * 0.82, horizon)], fill=sand)
        d.polygon([(W4 * 0.66, H4 * 0.56), (W4 * 0.82, horizon), (W4 * 0.72, horizon)], fill=(150, 108, 54))
        palm(d, W4 * 0.86, horizon, H4 * 0.24, (60, 80, 40))
        palm(d, W4 * 0.12, horizon, H4 * 0.17, (60, 80, 40))
        d.rectangle((0, horizon, W4, H4 * 0.86), fill=(214, 178, 106))
        panda_side(im, W4 * 0.5, H4 * 0.84, H4 * 0.5)
        d = ImageDraw.Draw(im)
        d.rectangle((0, H4 * 0.88, W4, H4), fill=NAVY)
        fz_text(d, "BAMBOO FILTERS", fz_fit(F_SERIF_B, "BAMBOO FILTERS", W4 * 0.6, H4 * 0.045), W4 / 2, H4 * 0.905,
                (240, 220, 160))
    else:
        panda_side(im, W4 * 0.5, H4 * 0.72, H4 * 0.36)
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


# ---------------------------------------------------------------- Holy Smokes: red pack with a winged, haloed crest
HS_RED = (176, 24, 36)


def wing(d, x, y, s, side, col):
    for i in range(5):
        L = s * (1.0 - i * 0.14)
        d.ellipse((x + side * (s * 0.05 + i * s * 0.02) - (L if side < 0 else 0), y + i * s * 0.16 - s * 0.1,
                   x + side * (s * 0.05 + i * s * 0.02) + (0 if side < 0 else L), y + i * s * 0.16 + s * 0.12), fill=col)


def holy_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (196, 30, 42), (150, 14, 26), seed=61).convert("RGBA")
    d = ImageDraw.Draw(im)
    seam_line(d, W4, H4)
    draw_gold(im, lambda m: border(m, W4, H4, W4 * 0.04, s * 3), seed=1)
    draw_gold(im, lambda m: fz_text(m, "HOLY SMOKES", fz_fit(F_SERIF_B, "HOLY SMOKES", W4 * 0.8, H4 * 0.08),
                                   W4 / 2, H4 * 0.08, 255), seed=2)
    d = ImageDraw.Draw(im)
    fz_text(d, "FAMOUS CLOUDY CIGARETTES", fz_fit(F_COND_B, "FAMOUS CLOUDY CIGARETTES", W4 * 0.66, H4 * 0.028),
            W4 / 2, H4 * 0.185, (250, 240, 220))
    if not back:
        cx, cy, sw = W4 / 2, H4 * 0.55, W4 * 0.2
        # rainbow arc (it's the colourful one)
        for i, col in enumerate([(255, 120, 170), (255, 214, 102), (110, 230, 170), (120, 200, 255), (196, 150, 255)]):
            rr = W4 * (0.36 - i * 0.025)
            d.arc((cx - rr, cy - rr * 0.9, cx + rr, cy + rr * 0.9), 200, 340, fill=col, width=s * 5)
        wing(d, cx - sw * 0.75, cy - sw * 0.3, sw * 1.2, -1, (250, 246, 236))
        wing(d, cx + sw * 0.75, cy - sw * 0.3, sw * 1.2, 1, (250, 246, 236))
        shield = [(cx - sw * 0.8, cy - sw * 0.9), (cx + sw * 0.8, cy - sw * 0.9), (cx + sw * 0.8, cy + sw * 0.2),
                  (cx, cy + sw * 1.05), (cx - sw * 0.8, cy + sw * 0.2)]
        draw_gold(im, lambda m: m.polygon(shield, fill=255), seed=3)
        d = ImageDraw.Draw(im)
        inner = [(x + (cx - x) * 0.12, y + (cy - y) * 0.12) for x, y in shield]
        d.polygon(inner, fill=HS_RED)
        d.rectangle((cx - sw * 0.08, cy - sw * 0.7, cx + sw * 0.08, cy + sw * 0.6), fill=(250, 246, 236))   # cigarette
        d.rectangle((cx - sw * 0.08, cy + sw * 0.25, cx + sw * 0.08, cy + sw * 0.6), fill=(214, 168, 70))
        for k in range(3):                                                                                  # smoke curl
            d.arc((cx - sw * 0.2, cy - sw * (1.0 + k * 0.22), cx + sw * 0.2, cy - sw * (0.7 + k * 0.22)), 90 if k % 2 else 270,
                  270 if k % 2 else 90, fill=(250, 246, 236), width=s * 4)
        draw_gold(im, lambda m: m.ellipse((cx - sw * 0.5, cy - sw * 1.95, cx + sw * 0.5, cy - sw * 1.6), outline=255,
                                          width=s * 5), seed=4)                                             # halo
        draw_gold(im, lambda m: m.rectangle((W4 * 0.12, cy + sw * 1.2, W4 * 0.88, cy + sw * 1.55), fill=255), seed=5)
        d = ImageDraw.Draw(im)
        fz_text(d, "IN FUMO CONFIDIMUS", fz_fit(F_SERIF_B, "IN FUMO CONFIDIMUS", W4 * 0.68, sw * 0.28), cx,
                cy + sw * 1.26, HS_RED)
        f = fz_fit("/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",
                   "Wherever particular angels congregate", W4 * 0.8, H4 * 0.028)
        fz_text(d, "Wherever particular angels congregate", f, W4 / 2, H4 * 0.89, (250, 240, 220))
    else:
        draw_gold(im, lambda m: fz_text(m, "SMOKE IN EVERY COLOUR", fz_fit(F_COND_B, "SMOKE IN EVERY COLOUR", W4 * 0.7,
                                       H4 * 0.04), W4 / 2, H4 * 0.55, 255), seed=6)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- shared: sides, top, models
def side_art(w, h, bg, trim, text, font=None):
    s = 4
    W4, H4 = w * s, h * s
    im = Image.new("RGBA", (W4, H4), bg + (255,))
    d = ImageDraw.Draw(im)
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
                    {"filter": (204, 150, 80), "filter_speck": (178, 120, 56), "band": (176, 132, 60), "band_hi": (214, 170, 90),
                     "paper": (250, 250, 246), "filter_end": (214, 160, 96), "filter_end_hi": (190, 136, 76)},
                    dict(filter_len=2.8, band_len=0.25, paper_full=6.8)),
    "kung_puff": (kung_front, (0, 146, 146), (252, 252, 250), "Kung Puff", "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf",
                  {"filter": (214, 160, 96), "filter_speck": (186, 128, 70), "band": (0, 146, 146), "band_hi": (90, 200, 196),
                   "paper": (252, 252, 250), "filter_end": (220, 170, 110), "filter_end_hi": (196, 144, 86)},
                  dict(filter_len=3.4, band_len=0.25, paper_full=8.6)),
    "lucky_stroke": (lucky_front, (252, 251, 247), (206, 30, 38), "LUCKY STROKE", None,
                     {"filter": (246, 246, 242), "filter_speck": (230, 230, 226), "band": (206, 30, 38), "band_hi": (236, 70, 70),
                      "paper": (252, 252, 250), "filter_end": (240, 240, 236), "filter_end_hi": (214, 214, 210)},
                     dict(filter_len=2.8, band_len=0.3, paper_full=6.8)),
    "holy_smokes": (holy_front, (176, 24, 36), GOLD, "HOLY SMOKES", None,
                    {"filter": (246, 244, 238), "filter_speck": (232, 228, 220), "band": GOLD, "band_hi": GOLD_HI,
                     "paper": (252, 250, 246), "filter_end": (236, 232, 224), "filter_end_hi": (210, 204, 194)},
                    dict(filter_len=2.8, band_len=0.3, paper_full=6.8)),
}

for fid, (front_fn, bg, trim, side_text, side_font, cig_cols, cig_len) in FANCY.items():
    a1 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    a1.paste(front_fn(W, H), (0, 0))
    a1.paste(side_art(D, H, bg, trim, side_text, side_font), (288, 0))
    a1.paste(side_art(D, H, bg, trim, side_text, side_font), (400, 0))
    a1.save(TEX / f"{fid}_pack.png")
    a2 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    a2.paste(front_fn(W, H, back=True), (0, 0))
    a2.paste(top_art(D, W, bg), (288, 0))
    a2.paste(top_art(D, W, bg), (400, 0))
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
