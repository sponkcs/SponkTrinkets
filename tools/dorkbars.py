# Dork Bars: disposable vapes in the shape of a big-screen disposable (tall rounded body, glossy two-tone shell,
# a black glass screen across the top of the front that wraps onto the sides, a dark mouthpiece) with "DORK" running
# down the side. 7 flavours. Each gets <id>_cigarette / _lit / _75 / _50 / _25 (the screen's battery and juice bars
# go down) and <id>_butt (dead: screen off).
# Exec'd from make_pack.py (shares Image, ImageDraw, ImageFont, np, TEX, MODELS).
DB_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
DB_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# flavour: (id, top colour, bottom colour, side-text colour, motif)
DORK_FLAVOURS = [
    ("dork_arcane_dragon", "ARCANE DRAGON", (196, 102, 255), (74, 26, 150), (255, 255, 255), "sparkles"),
    ("dork_vineyard_grape", "VINEYARD GRAPE", (118, 52, 160), (36, 10, 58), (236, 214, 255), "grapes"),
    ("dork_cherry_surprise", "CHERRY SURPRISE", (255, 78, 96), (138, 0, 28), (255, 255, 255), "cherries"),
    ("dork_lacka_lingonberry", "LACKA LINGONBERRY", (255, 128, 156), (176, 24, 70), (255, 255, 255), "berries"),
    ("dork_melon_mash", "MELON MASH", (120, 226, 120), (255, 96, 128), (255, 255, 255), "melon"),
    ("dork_hastey_mint", "HASTEY MINT", (170, 255, 236), (32, 170, 160), (255, 255, 255), "mint"),
    ("dork_lung_wrecker_5000", "LUNG WRECKER 5000", (40, 44, 40), (12, 12, 12), (124, 255, 46), "hazard"),
]

# geometry (model units)
DX0, DX1 = 5.25, 10.75        # 5.5 wide
DZ0, DZ1 = 6.6, 9.4           # 2.8 deep
DY0, DY1 = 0.5, 12.5          # 12 tall body
DSCR = 8.0                    # screen from here up to the top of the body
DPX = 16                      # px per model unit in the atlas
DW, DD, DH = 88, 45, 192      # front width, side width, height in px
DSH = int((DY1 - DSCR) * DPX)  # screen height 72 px


def d_font(size, bold=True):
    return ImageFont.truetype(DB_BOLD if bold else DB_SANS, int(size))


def d_gradient(w, h, top, bottom, s=4):
    yy = np.linspace(0, 1, h * s)[:, None, None]
    arr = np.array(top, float) * (1 - yy) + np.array(bottom, float) * yy
    arr = np.repeat(arr, w * s, axis=1)
    # glossy sheen: a soft diagonal highlight band
    xx = np.linspace(0, 1, w * s)[None, :, None]
    band = np.exp(-(((xx * 0.8 + yy * 0.35) - 0.42) ** 2) / 0.004)
    arr = arr + (255 - arr) * band * 0.28
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


def d_text(d, xy, text, font, fill, anchor="mm"):
    d.text(xy, text, font=font, fill=fill, anchor=anchor)


def d_motif(im, kind, box, top, bottom, accent):
    """A small flavour picture on the lower front."""
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, min(x1 - x0, y1 - y0) / 2
    rng = np.random.default_rng(len(kind))
    if kind == "sparkles":
        for _ in range(9):
            sx, sy = rng.uniform(x0, x1), rng.uniform(y0, y1)
            k = rng.uniform(0.15, 0.32) * r
            d.polygon([(sx, sy - k), (sx + k * .25, sy - k * .25), (sx + k, sy), (sx + k * .25, sy + k * .25), (sx, sy + k),
                       (sx - k * .25, sy + k * .25), (sx - k, sy), (sx - k * .25, sy - k * .25)], fill=(255, 240, 255, 235))
        d.arc((cx - r * .8, cy - r * .55, cx + r * .8, cy + r * .55), 200, 520, fill=(255, 210, 255, 200), width=int(r * .08))
    elif kind == "grapes":
        for row, n in enumerate([4, 3, 2, 1]):
            for i in range(n):
                gx = cx + (i - (n - 1) / 2) * r * .42
                gy = cy - r * .45 + row * r * .36
                d.ellipse((gx - r * .22, gy - r * .22, gx + r * .22, gy + r * .22), fill=(150, 80, 200, 255), outline=(60, 20, 90, 255),
                          width=int(r * .04))
                d.ellipse((gx - r * .1, gy - r * .14, gx - r * .02, gy - r * .06), fill=(230, 200, 255, 220))
        d.line((cx, cy - r * .62, cx + r * .1, cy - r * .9), fill=(90, 160, 60, 255), width=int(r * .08))
        d.ellipse((cx + r * .05, cy - r * 1.0, cx + r * .5, cy - r * .7), fill=(110, 190, 70, 255))
    elif kind == "cherries":
        for dx in (-.42, .38):
            ex, ey = cx + dx * r, cy + r * .35
            d.line((ex, ey, cx + r * .05, cy - r * .75), fill=(80, 140, 50, 255), width=int(r * .07))
            d.ellipse((ex - r * .36, ey - r * .36, ex + r * .36, ey + r * .36), fill=(200, 0, 30, 255), outline=(110, 0, 18, 255),
                      width=int(r * .05))
            d.ellipse((ex - r * .2, ey - r * .22, ex - r * .05, ey - r * .08), fill=(255, 170, 180, 230))
        d.ellipse((cx + r * .05, cy - r * .95, cx + r * .6, cy - r * .62), fill=(100, 180, 60, 255))
    elif kind == "berries":
        d.line((cx - r * .7, cy - r * .7, cx + r * .6, cy + r * .5), fill=(70, 120, 50, 255), width=int(r * .06))
        for t in (.2, .45, .7):
            bx, by = cx - r * .7 + t * r * 1.3, cy - r * .7 + t * r * 1.2
            for ox, oy in ((-.22, .18), (.15, .25)):
                ex, ey = bx + ox * r, by + oy * r
                d.ellipse((ex - r * .17, ey - r * .17, ex + r * .17, ey + r * .17), fill=(220, 20, 50, 255), outline=(120, 0, 26, 255),
                          width=max(1, int(r * .03)))
            d.ellipse((bx - r * .1, by - r * .38, bx + r * .32, by - r * .2), fill=(60, 150, 70, 255))
    elif kind == "melon":
        d.pieslice((cx - r, cy - r * .9, cx + r, cy + r * 1.1), 180, 360, fill=(40, 150, 60, 255))
        d.pieslice((cx - r * .86, cy - r * .76, cx + r * .86, cy + r * .96), 180, 360, fill=(240, 250, 220, 255))
        d.pieslice((cx - r * .78, cy - r * .68, cx + r * .78, cy + r * .88), 180, 360, fill=(255, 70, 100, 255))
        for i in range(5):
            a = np.radians(200 + i * 35)
            sx, sy = cx + np.cos(a) * r * .45, cy + .1 * r + np.sin(a) * r * .45
            d.ellipse((sx - r * .05, sy - r * .08, sx + r * .05, sy + r * .08), fill=(30, 20, 20, 255))
    elif kind == "mint":
        for k, (ox, ang) in enumerate(((-.2, -25), (.25, 20))):
            leaf = Image.new("RGBA", (int(r * 1.2), int(r * 2)), (0, 0, 0, 0))
            ld = ImageDraw.Draw(leaf)
            ld.ellipse((0, 0, leaf.width - 1, leaf.height - 1), fill=(40, 190, 120, 255))
            ld.line((leaf.width / 2, 0, leaf.width / 2, leaf.height), fill=(20, 120, 80, 255), width=max(1, int(r * .05)))
            leaf = leaf.rotate(ang, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(leaf, (int(cx + ox * r - leaf.width / 2), int(cy - leaf.height / 2)))
        for i in range(3):                                                   # speed lines: in a hurry
            yy = cy - r * .4 + i * r * .4
            d.line((x0 - r * .1, yy, x0 + r * .45, yy), fill=(255, 255, 255, 200), width=max(1, int(r * .06)))
    elif kind == "hazard":
        stripe = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(stripe)
        sy0, sy1 = y1 - r * .45, y1
        for i in range(-4, 12):
            px = x0 + i * r * .5
            sd.polygon([(px, sy1), (px + r * .25, sy1), (px + r * .7, sy0), (px + r * .45, sy0)], fill=(124, 255, 46, 255))
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rectangle((x0 - 20, sy0, x1 + 20, sy1), fill=255)
        im.paste(stripe, (0, 0), Image.composite(stripe.getchannel("A"), Image.new("L", im.size, 0), mask))
        # skull
        sx, sy, k = cx, cy - r * .2, r * .55
        d.ellipse((sx - k, sy - k, sx + k, sy + k * .8), fill=(124, 255, 46, 255))
        d.rectangle((sx - k * .5, sy + k * .5, sx + k * .5, sy + k * 1.05), fill=(124, 255, 46, 255))
        for ox in (-.38, .38):
            d.ellipse((sx + ox * k - k * .25, sy - k * .1, sx + ox * k + k * .25, sy + k * .38), fill=(12, 12, 12, 255))
        for ox in (-.25, 0, .25):
            d.line((sx + ox * k, sy + k * .7, sx + ox * k, sy + k * 1.05), fill=(12, 12, 12, 255), width=max(1, int(k * .1)))


def d_front(name, top, bottom, accent, motif, s=4):
    im = d_gradient(DW, DH, top, bottom, s)
    d = ImageDraw.Draw(im)
    d_motif(im, motif, (DW * s * .18, DSH * s + DH * s * .06, DW * s * .82, DH * s * .78), top, bottom, accent)
    txt = (255, 255, 255, 255) if motif != "hazard" else accent + (255,)
    words = name.split(" ")
    lines = [name] if len(name) <= 12 else [" ".join(words[:-1]), words[-1]]
    fs = DW * s * (0.15 if len(lines) == 1 else 0.13)
    for i, ln in enumerate(lines):
        f = d_font(fs)
        while d.textlength(ln, font=f) > DW * s * .86:
            fs *= 0.92
            f = d_font(fs)
        d_text(d, (DW * s / 2, DH * s * (.86 if len(lines) == 1 else .83 + i * .085)), ln, f, txt)
    return im.resize((DW, DH), Image.LANCZOS)


def d_side(top, bottom, accent, s=4):
    im = d_gradient(DD, DH, top, bottom, s)
    d = ImageDraw.Draw(im)
    # the screen wraps round onto the side
    d.rounded_rectangle((-20, 0, DD * s + 20, DSH * s), radius=10 * s, fill=(10, 10, 14, 255))
    # DORK running down the side (read bottom to top, like the real thing)
    W, H = int((DH - DSH) * s * 0.94), int(DD * s * 0.86)
    lab = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lab)
    fs = H * 0.92
    f = d_font(fs)
    while ld.textlength("DORK", font=f) > W * 0.96:
        fs *= 0.95
        f = d_font(fs)
    ld.text((W / 2, H / 2), "DORK", font=f, fill=accent + (255,), anchor="mm")
    lab = lab.rotate(90, expand=True)
    im.alpha_composite(lab, (int((DD * s - lab.width) / 2), int(DSH * s + ((DH - DSH) * s - lab.height) / 2)))
    return im.resize((DD, DH), Image.LANCZOS)


def d_back(top, bottom, s=4):
    im = d_gradient(DW, DH, top, bottom, s)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((-20, 0, DW * s + 20, DSH * s), radius=10 * s, fill=(10, 10, 14, 255))
    d_text(d, (DW * s / 2, DH * s * .62), "DORK BAR", d_font(DW * s * .13), (255, 255, 255, 170))
    d_text(d, (DW * s / 2, DH * s * .70), "puffs: yes", d_font(DW * s * .07, bold=False), (255, 255, 255, 150))
    d_text(d, (DW * s / 2, DH * s * .93), "WARNING: makes you a dork", d_font(DW * s * .055, bold=False), (255, 255, 255, 140))
    return im.resize((DW, DH), Image.LANCZOS)


def d_screen(level, juice, s=4):
    """The black glass screen: battery on the left, juice drop on the right, a little constellation between.
    level None = dead (screen off)."""
    W, H = DW * s, DSH * s
    im = Image.new("RGBA", (W, H), (8, 8, 12, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=10 * s, outline=(40, 40, 50, 255), width=s)
    # glass reflection
    glare = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glare).polygon([(W * .58, 0), (W * .68, 0), (W * .38, H), (W * .28, H)], fill=(255, 255, 255, 14))
    im.alpha_composite(glare)
    if level is None:
        d_text(d, (W / 2, H / 2), "0%", d_font(H * .22), (60, 60, 70, 255))
        return im.resize((DW, DSH), Image.LANCZOS)
    on = (120, 255, 140, 255)
    # battery
    bx0, by0, bx1, by1 = W * .08, H * .28, W * .24, H * .80
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=2 * s, outline=on, width=int(1.2 * s))
    d.rectangle(((bx0 + bx1) / 2 - W * .03, by0 - H * .06, (bx0 + bx1) / 2 + W * .03, by0), fill=on)
    segs = 4
    lit = max(1, int(round(level * segs)))
    for i in range(segs):
        if i < lit:
            sy1 = by1 - 3 * s - i * (by1 - by0 - 6 * s) / segs
            d.rectangle((bx0 + 3 * s, sy1 - (by1 - by0 - 6 * s) / segs + 2 * s, bx1 - 3 * s, sy1), fill=on)
    # juice drop with fill level
    jx, jy, jr = W * .84, H * .58, H * .2
    drop = Image.new("L", (W, H), 0)
    dd = ImageDraw.Draw(drop)
    dd.ellipse((jx - jr, jy - jr, jx + jr, jy + jr), fill=255)
    dd.polygon([(jx - jr * .8, jy - jr * .55), (jx, jy - jr * 2.0), (jx + jr * .8, jy - jr * .55)], fill=255)
    fill = Image.new("L", (W, H), 0)
    top_y = (jy + jr) - (jr * 3.0) * level
    ImageDraw.Draw(fill).rectangle((0, top_y, W, H), fill=255)
    im.paste(Image.new("RGBA", (W, H), juice + (255,)), (0, 0), Image.fromarray(
        (np.asarray(drop).astype(int) * np.asarray(fill).astype(int) // 255).astype(np.uint8)))
    outline = Image.fromarray(((np.asarray(drop.filter(__import__("PIL.ImageFilter", fromlist=["x"]).MaxFilter(5))).astype(int)
                                 - np.asarray(drop).astype(int)).clip(0, 255)).astype(np.uint8))
    im.paste(Image.new("RGBA", (W, H), (230, 230, 240, 255)), (0, 0), outline)
    # constellation (lights up as you puff on the real thing)
    rng = np.random.default_rng(7)
    pts = [(W * x, H * y) for x, y in ((.36, .62), (.44, .34), (.52, .55), (.6, .3), (.66, .66))]
    d.line(pts, fill=juice + (170,), width=max(1, s))
    for x, y in pts:
        k = s * rng.uniform(1.2, 2.0)
        d.ellipse((x - k, y - k, x + k, y + k), fill=(255, 255, 255, 255))
    d_text(d, (W * .5, H * .86), f"{int(round(level * 100))}%", d_font(H * .14), (220, 220, 230, 255))
    return im.resize((DW, DSH), Image.LANCZOS)


def d_uv(x, y, w, h):
    return [round(x / 32, 4), round(y / 32, 4), round((x + w) / 32, 4), round((y + h) / 32, 4)]


DORK_STAGES = [("_cigarette", 1.0), ("_cigarette_lit", 1.0), ("_cigarette_75", 0.75), ("_cigarette_50", 0.5),
               ("_cigarette_25", 0.25), ("_butt", None)]

DORK_DISPLAY = {
    "gui": {"rotation": [15, -30, 0], "translation": [0, 0, 0], "scale": [1.05, 1.05, 1.05]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.45, 0.45, 0.45]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.9, 0.9, 0.9]},
    # held upright in the hand, screen facing out; raised to the mouth while hitting it
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2, 0.5], "scale": [0.45, 0.45, 0.45]},
    "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 2, 0.5], "scale": [0.45, 0.45, 0.45]},
    "firstperson_righthand": {"rotation": [0, -15, 0], "translation": [1.13, 3.2, 1.13], "scale": [0.55, 0.55, 0.55]},
    "firstperson_lefthand": {"rotation": [0, 15, 0], "translation": [1.13, 3.2, 1.13], "scale": [0.55, 0.55, 0.55]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 10, 0], "scale": [1, 1, 1]},
}

for fid, fname, top, bottom, accent, motif in DORK_FLAVOURS:
    atlas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    atlas.paste(d_front(fname, top, bottom, accent, motif), (0, 0))
    atlas.paste(d_back(top, bottom), (96, 0))
    atlas.paste(d_side(top, bottom, accent), (192, 0))
    atlas.paste(d_side(top, bottom, accent), (248, 0))
    atlas.paste(Image.new("RGBA", (DW, DD), top + (255,)), (304, 0))                         # top of the body
    atlas.paste(Image.new("RGBA", (DW, DD), bottom + (255,)), (304, 56))                     # bottom
    ImageDraw.Draw(atlas).rounded_rectangle((304 + 30, 56 + 12, 304 + 58, 56 + 32), radius=6, fill=(20, 20, 24, 255))  # USB-C
    mouth = Image.new("RGBA", (64, 64), (28, 28, 34, 255))
    md = ImageDraw.Draw(mouth)
    for i in range(64):
        md.line((0, i, 64, i), fill=(int(28 + 26 * (1 - i / 64)), int(28 + 26 * (1 - i / 64)), int(34 + 26 * (1 - i / 64)), 255))
    atlas.paste(mouth, (400, 0))
    hole = Image.new("RGBA", (64, 64), (34, 34, 40, 255))
    ImageDraw.Draw(hole).rounded_rectangle((16, 26, 48, 38), radius=6, fill=(6, 6, 8, 255))
    atlas.paste(hole, (400, 72))
    for i, (_, lvl) in enumerate(DORK_STAGES[1:]):
        atlas.paste(d_screen(lvl, top if motif != "hazard" else accent), ((i % 5) * 96, 200 + (i // 5) * 80))
    atlas.save(TEX / f"{fid}.png")

    T = "#d"
    FRONT, BACK = d_uv(0, 0, DW, DH), d_uv(96, 0, DW, DH)
    SIDE_L, SIDE_R = d_uv(192, 0, DD, DH), d_uv(248, 0, DD, DH)
    TOP, BOT = d_uv(304, 0, DW, DD), d_uv(304, 56, DW, DD)
    MOUTH, HOLE = d_uv(400, 0, 64, 64), d_uv(400, 72, 64, 64)
    c = 0.32                                                      # corner bevel
    body_a = {"from": [DX0, DY0, DZ0 + c], "to": [DX1, DY1, DZ1 - c],
              "faces": {"west": {"uv": SIDE_L, "texture": T}, "east": {"uv": SIDE_R, "texture": T},
                        "up": {"uv": TOP, "texture": T}, "down": {"uv": BOT, "texture": T}}}
    body_b = {"from": [DX0 + c, DY0, DZ0], "to": [DX1 - c, DY1 - 0.01, DZ1],
              "faces": {"south": {"uv": FRONT, "texture": T}, "north": {"uv": BACK, "texture": T},
                        "up": {"uv": TOP, "texture": T}, "down": {"uv": BOT, "texture": T}}}
    mouth_1 = {"from": [6.0, DY1, 7.0], "to": [10.0, 13.9, 9.0],
               "faces": {f: {"uv": MOUTH, "texture": T} for f in ("north", "south", "east", "west")}}
    mouth_2 = {"from": [6.5, 13.9, 7.3], "to": [9.5, 14.9, 8.7],
               "faces": {**{f: {"uv": MOUTH, "texture": T} for f in ("north", "south", "east", "west")},
                         "up": {"uv": HOLE, "texture": T}}}
    for i, (suffix, lvl) in enumerate(DORK_STAGES):
        k = max(0, i - 1)
        scr = d_uv((k % 5) * 96, 200 + (k // 5) * 80, DW, DSH)
        screen = {"from": [DX0 + c, DSCR, DZ1], "to": [DX1 - c, DY1 - 0.15, DZ1 + 0.04],
                  "faces": {"south": {"uv": scr, "texture": T}}}
        MODELS[fid + suffix] = {"texture_size": [512, 512],
                                "textures": {"d": f"sponktrinkets:item/{fid}", "particle": f"sponktrinkets:item/{fid}"},
                                "elements": [body_a, body_b, screen, mouth_1, mouth_2],
                                "display": DORK_DISPLAY, "gui_light": "front"}
