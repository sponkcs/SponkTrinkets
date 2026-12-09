# Five silly fantasy brands in the style of fancy Chinese cigarette packaging (lacquer red and gold foil,
# lucky clouds, seal stamps, pagodas): Dragon Puff, Pandamonium, Kung Puff, Lucky Stroke, Holy Smokes.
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


# ---------------------------------------------------------------- Pandamonium: pearl white, jade and gold
JADE, JADE_DK = (24, 150, 110), (10, 100, 74)


def bamboo(d, x, y0, y1, w):
    d.rectangle((x - w / 2, y0, x + w / 2, y1), fill=(70, 160, 80, 255))
    d.rectangle((x - w / 2, y0, x - w / 6, y1), fill=(110, 196, 110, 255))
    seg = w * 3.2
    y = y0 + seg
    while y < y1:
        d.rectangle((x - w * 0.62, y - w * 0.1, x + w * 0.62, y + w * 0.1), fill=(40, 120, 56, 255))
        d.polygon([(x + w * 0.5, y), (x + w * 2.6, y - w * 0.9), (x + w * 1.0, y + w * 0.15)], fill=(70, 170, 80, 255))
        y += seg


def panda(d, cx, cy, r):
    black, white = (24, 22, 26, 255), (250, 250, 246, 255)
    for sx in (-1, 1):
        d.ellipse((cx + sx * r * 0.62 - r * 0.3, cy - r * 0.95, cx + sx * r * 0.62 + r * 0.3, cy - r * 0.35), fill=black)
    d.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.85), fill=white, outline=black, width=max(2, int(r * 0.04)))
    for sx in (-1, 1):
        d.ellipse((cx + sx * r * 0.38 - r * 0.22, cy - r * 0.32, cx + sx * r * 0.38 + r * 0.22, cy + r * 0.12),
                  fill=black)
        d.ellipse((cx + sx * r * 0.36 - r * 0.07, cy - r * 0.18, cx + sx * r * 0.36 + r * 0.07, cy - r * 0.04),
                  fill=white)
    d.ellipse((cx - r * 0.13, cy + r * 0.2, cx + r * 0.13, cy + r * 0.36), fill=black)
    d.arc((cx - r * 0.22, cy + r * 0.25, cx, cy + r * 0.5), 20, 160, fill=black, width=max(2, int(r * 0.04)))
    d.arc((cx, cy + r * 0.25, cx + r * 0.22, cy + r * 0.5), 20, 160, fill=black, width=max(2, int(r * 0.04)))


def panda_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (250, 248, 240), (232, 230, 220), seed=31).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W4, H4 * 0.27), fill=JADE + (255,))
    d.rectangle((0, H4 * 0.88, W4, H4), fill=JADE + (255,))
    ys = seam_line(d, W4, H4)
    draw_gold(im, lambda m: (m.line((0, H4 * 0.27, W4, H4 * 0.27), fill=255, width=s * 6),
                             m.line((0, H4 * 0.88, W4, H4 * 0.88), fill=255, width=s * 6)), seed=1)
    draw_gold(im, lambda m: fz_text(m, "PANDAMONIUM", fz_fit(F_SERIF_B, "PANDAMONIUM", W4 * 0.86, H4 * 0.08),
                                   W4 / 2, H4 * 0.06, 255), seed=2)
    d = ImageDraw.Draw(im)
    fz_text(d, "熊 猫 闹", fz_fit(F_CJK, "熊 猫 闹", W4 * 0.4, H4 * 0.05), W4 / 2, H4 * 0.165, (250, 248, 240))
    if not back:
        bamboo(d, W4 * 0.1, H4 * 0.3, H4 * 0.86, W4 * 0.05)
        bamboo(d, W4 * 0.86, H4 * 0.34, H4 * 0.86, W4 * 0.045)
        cx, cy, r = W4 / 2, H4 * 0.55, W4 * 0.27
        draw_gold(im, lambda m: m.ellipse((cx - r * 1.12, cy - r * 1.12, cx + r * 1.12, cy + r * 1.12), fill=255), seed=3)
        d = ImageDraw.Draw(im)
        d.ellipse((cx - r * 1.02, cy - r * 1.02, cx + r * 1.02, cy + r * 1.02), fill=JADE_DK + (255,))
        panda(d, cx, cy + r * 0.1, r * 0.72)
        fz_text(d, "RUCKUS-GRADE BAMBOO LEAF", fz_fit(F_COND_B, "RUCKUS-GRADE BAMBOO LEAF", W4 * 0.72, H4 * 0.03),
                W4 / 2, H4 * 0.905, (250, 248, 240))
    else:
        fz_text(d, "SLIM 100's", fz_fit(F_SANS_B, "SLIM 100's", W4 * 0.5, H4 * 0.05), W4 / 2, H4 * 0.55, JADE_DK)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Kung Puff: black, gold tiger stripes, red seal
def stripes(m, W4, H4):
    for i, y in enumerate(np.linspace(H4 * 0.32, H4 * 0.9, 7)):
        for side in (-1, 1):
            x0 = 0 if side < 0 else W4
            pts = [(x0, y - H4 * 0.02), (x0 - side * W4 * (0.26 - 0.02 * (i % 3)), y + H4 * 0.015),
                   (x0, y + H4 * 0.035)]
            m.polygon(pts, fill=255)


def kung_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (30, 28, 32), (14, 12, 16), seed=41).convert("RGBA")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W4, H4 * 0.2), fill=(232, 110, 24, 255))
    ys = seam_line(d, W4, H4)
    draw_gold(im, lambda m: fz_text(m, "KUNG PUFF", fz_fit(F_COND_B, "KUNG PUFF", W4 * 0.84, H4 * 0.12),
                                   W4 / 2, H4 * 0.04, 255, stroke=s * 3, stroke_fill=255), seed=1)
    d = ImageDraw.Draw(im)
    fz_text(d, "KUNG PUFF", fz_fit(F_COND_B, "KUNG PUFF", W4 * 0.84, H4 * 0.12), W4 / 2, H4 * 0.04, (20, 18, 22))
    draw_gold(im, lambda m: stripes(m, W4, H4), seed=2)
    if not back:
        d = ImageDraw.Draw(im)
        cx, cy, r = W4 / 2, H4 * 0.55, W4 * 0.3
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(232, 110, 24, 255))                             # sunset disc
        seal(im, cx, cy, r * 1.15, "功夫")
        d = ImageDraw.Draw(im)
        fz_text(d, "HI-YAH!  EXTRA STRONG", fz_fit(F_COND_B, "HI-YAH!  EXTRA STRONG", W4 * 0.7, H4 * 0.04),
                W4 / 2, H4 * 0.85, (232, 110, 24))
    else:
        seal(im, W4 / 2, H4 * 0.55, W4 * 0.3, "功")
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Lucky Stroke: rice paper, ink ensō, red seal
def paper(w, h, seed):
    rng = np.random.default_rng(seed)
    base = np.ones((h, w, 3)) * np.array([240, 232, 212], float)
    fib = Image.fromarray((rng.random((h // 4, w // 4)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    base -= (np.asarray(fib)[..., None] / 255.0) * 14
    return Image.fromarray(base.clip(0, 255).astype(np.uint8))


def enso(d, cx, cy, r, s):
    """Brush circle with dry-brush gaps, thick to thin."""
    rng = _random_local = np.random.default_rng(7)
    for i in range(330):
        a = _m.radians(-60 + i)
        t = i / 330
        width = r * (0.22 * (1 - t) + 0.05)
        x, y = cx + _m.cos(a) * r, cy + _m.sin(a) * r
        for k in range(6):                                     # bristles
            off = (k / 5 - 0.5) * width
            if rng.random() < 0.08 + t * 0.25:
                continue
            bx, by = x + _m.cos(a) * off, y + _m.sin(a) * off
            q = s * 2.2
            d.ellipse((bx - q, by - q, bx + q, by + q), fill=(18, 16, 18, 255))


def lucky_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = paper(W4, H4, 51).convert("RGBA")
    d = ImageDraw.Draw(im)
    ys = seam_line(d, W4, H4)
    draw_gold(im, lambda m: border(m, W4, H4, W4 * 0.035, s * 3), seed=1)
    d = ImageDraw.Draw(im)
    fz_text(d, "LUCKY", fz_fit(F_SERIF_B, "LUCKY", W4 * 0.6, H4 * 0.075), W4 / 2, H4 * 0.055, (20, 18, 20))
    fz_text(d, "STROKE", fz_fit(F_SERIF_B, "STROKE", W4 * 0.7, H4 * 0.075), W4 / 2, H4 * 0.15, (20, 18, 20))
    if not back:
        cx, cy, r = W4 / 2, H4 * 0.56, W4 * 0.3
        enso(d, cx, cy, r, s)
        seal(im, cx + r * 0.05, cy + r * 0.05, r * 0.6, "福")
        d = ImageDraw.Draw(im)
        fz_text(d, "INK-CURED TOBACCO", fz_fit(F_SANS_B, "INK-CURED TOBACCO", W4 * 0.62, H4 * 0.03), W4 / 2,
                H4 * 0.84, (150, 24, 30))
        fz_text(d, "one stroke, one smoke", fz_fit(F_SERIF_B, "one stroke, one smoke", W4 * 0.55, H4 * 0.03),
                W4 / 2, H4 * 0.885, (60, 56, 56))
    else:
        seal(im, W4 / 2, H4 * 0.55, W4 * 0.3, "福")
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- Holy Smokes: royal purple, gold pagoda, lanterns
def pagoda(m, cx, base, w):
    tiers = 5
    for i in range(tiers):
        tw = w * (1 - i * 0.15)
        y = base - i * w * 0.33
        m.rectangle((cx - tw * 0.32, y - w * 0.2, cx + tw * 0.32, y), fill=255)                     # wall
        m.polygon([(cx - tw * 0.62, y - w * 0.18), (cx + tw * 0.62, y - w * 0.18),                 # roof, upturned ends
                   (cx + tw * 0.48, y - w * 0.3), (cx - tw * 0.48, y - w * 0.3)], fill=255)
        m.polygon([(cx - tw * 0.62, y - w * 0.18), (cx - tw * 0.7, y - w * 0.28), (cx - tw * 0.55, y - w * 0.22)], fill=255)
        m.polygon([(cx + tw * 0.62, y - w * 0.18), (cx + tw * 0.7, y - w * 0.28), (cx + tw * 0.55, y - w * 0.22)], fill=255)
    top = base - tiers * w * 0.33
    m.rectangle((cx - w * 0.02, top - w * 0.35, cx + w * 0.02, top), fill=255)                       # spire
    m.ellipse((cx - w * 0.06, top - w * 0.42, cx + w * 0.06, top - w * 0.3), fill=255)


def holy_front(w, h, back=False):
    s = 4
    W4, H4 = w * s, h * s
    im = gradient(W4, H4, (74, 26, 110), (30, 10, 52), seed=61).convert("RGBA")
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(6)
    for _ in range(60):                                            # sparkles
        x, y, q = rng.random() * W4, rng.random() * H4, rng.random() * s * 2 + s
        d.ellipse((x - q, y - q, x + q, y + q), fill=(255, 240, 200, 160))
    ys = seam_line(d, W4, H4)
    draw_gold(im, lambda m: border(m, W4, H4, W4 * 0.04, s * 4), seed=1)
    draw_gold(im, lambda m: fz_text(m, "HOLY SMOKES", fz_fit(F_SERIF_B, "HOLY SMOKES", W4 * 0.8, H4 * 0.085),
                                   W4 / 2, H4 * 0.07, 255), seed=2)
    draw_gold(im, lambda m: fz_text(m, "仙 烟", fz_fit(F_CJK, "仙 烟", W4 * 0.35, H4 * 0.06), W4 / 2, H4 * 0.17, 255), seed=3)
    if not back:
        for cx, cy, r in ((0.22, 0.4, 0.07), (0.8, 0.47, 0.06)):
            draw_gold(im, lambda m, cx=cx, cy=cy, r=r: cloud(m, W4 * cx, H4 * cy, W4 * r, width=s * 4), seed=4)
        draw_gold(im, lambda m: pagoda(m, W4 / 2, H4 * 0.8, W4 * 0.42), seed=5)
        d = ImageDraw.Draw(im)
        # little glowing lanterns hanging under the eaves
        base, pw = H4 * 0.8, W4 * 0.42
        cols = [(255, 120, 170), (110, 230, 170), (255, 214, 102), (196, 150, 255), (120, 200, 255)]
        k = 0
        for i in range(4):
            tw = pw * (1 - i * 0.15)
            y = base - i * pw * 0.33 - pw * 0.18
            for sx in (-1, 1):
                x, q = W4 / 2 + sx * tw * 0.6, W4 * 0.016
                col = cols[k % len(cols)]; k += 1
                d.line((x, y, x, y + q * 1.2), fill=GOLD + (255,), width=s)
                d.ellipse((x - q * 2.2, y + q * 0.2, x + q * 2.2, y + q * 4.6), fill=col + (70,))
                d.rounded_rectangle((x - q, y + q * 1.2, x + q, y + q * 3.6), radius=q * 0.6, fill=col + (255,))
        draw_gold(im, lambda m: m.rectangle((W4 * 0.08, H4 * 0.85, W4 * 0.92, H4 * 0.92), fill=255), seed=6)
        d = ImageDraw.Draw(im)
        fz_text(d, "SMOKE IN EVERY COLOUR", fz_fit(F_COND_B, "SMOKE IN EVERY COLOUR", W4 * 0.74, H4 * 0.035),
                W4 / 2, H4 * 0.87, (54, 18, 84))
    else:
        draw_gold(im, lambda m: pagoda(m, W4 / 2, H4 * 0.75, W4 * 0.3), seed=7)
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
    "pandamonium": (panda_front, JADE, (250, 248, 240), "PANDAMONIUM", None,
                    {"filter": (246, 246, 242), "filter_speck": (226, 226, 220), "band": JADE, "band_hi": (60, 190, 140),
                     "paper": (250, 250, 246), "filter_end": (236, 236, 230), "filter_end_hi": (200, 200, 194)},
                    dict(filter_len=3.4, band_len=0.25, paper_full=8.6, thick=0.75)),
    "kung_puff": (kung_front, (22, 20, 24), (232, 110, 24), "KUNG PUFF", F_COND_B,
                  {"filter": (232, 110, 24), "filter_speck": (200, 86, 16), "band": GOLD, "band_hi": GOLD_HI,
                   "paper": (34, 32, 36), "filter_end": (220, 100, 20), "filter_end_hi": (180, 76, 12)},
                  dict(filter_len=2.8, band_len=0.3, paper_full=6.8)),
    "lucky_stroke": (lucky_front, (240, 232, 212), (20, 18, 20), "LUCKY STROKE", None,
                     {"filter": (26, 24, 26), "filter_speck": (44, 42, 44), "band": (196, 30, 36), "band_hi": (230, 60, 60),
                      "paper": (240, 232, 212), "filter_end": (30, 28, 30), "filter_end_hi": (60, 58, 60)},
                     dict(filter_len=2.8, band_len=0.3, paper_full=6.8)),
    "holy_smokes": (holy_front, (54, 18, 84), GOLD, "HOLY SMOKES", None,
                    {"filter": GOLD, "filter_speck": GOLD_HI, "band": (110, 230, 170), "band_hi": (170, 255, 210),
                     "paper": (214, 196, 244), "filter_end": (200, 156, 64), "filter_end_hi": (160, 116, 40)},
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
