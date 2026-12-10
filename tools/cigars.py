# Cigars: Detective Reserve. A dark wooden cigar box (5 cigars) with a magnifying-glass outline carved into the lid,
# and brown leaf cigars with a gold band carrying the same magnifying glass.
# Exec'd from make_pack.py (shares its namespace: Image, ImageDraw, ImageFont, np, TEX, MODELS, CIG_DISPLAY, F).
CG_ID = "detective_reserve"
CG_PX = 32                                   # box atlases: 512 px = 16 uv units -> 32 px per unit
CG_SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
CG_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
WOOD, WOOD_DARK, WOOD_LIGHT = (92, 46, 26), (58, 26, 14), (128, 70, 40)
CEDAR, CEDAR_DARK = (178, 112, 66), (140, 82, 46)
BRASS, BRASS_HI, BRASS_LO = (196, 150, 64), (246, 210, 120), (120, 84, 30)
BAND_GOLD, BAND_HI, BAND_LO = (214, 170, 62), (250, 222, 130), (140, 98, 28)


def cg_grain(w, h, base, dark, light, seed, along_x=True, scale=1.0):
    """Wood grain: long wavy streaks, a few darker lines and light flecks."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    a, b = (yy, xx) if along_x else (xx, yy)               # a = across the grain, b = along it
    warp = np.sin(b / (40 * scale) + rng.uniform(0, 6)) * 6 * scale + np.sin(b / (13 * scale)) * 1.5 * scale
    t = (a + warp) / (5.5 * scale)
    streak = 0.5 + 0.5 * np.sin(t + np.sin(t * 0.37) * 2.0)
    fine = rng.normal(0, 1, (h, w))
    k = (streak * 0.75 + 0.25 * (fine * 0.15 + 0.5)).clip(0, 1)[..., None]
    arr = np.array(dark, float) * (1 - k) + np.array(base, float) * k
    lines = (np.abs(np.sin((a + warp) / (17 * scale))) < 0.05)[..., None]
    arr = np.where(lines, arr * 0.78, arr)
    fleck = (rng.random((h, w)) < 0.004)[..., None]
    arr = np.where(fleck, np.array(light, float), arr)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


def cg_glass_mask(size, cx, cy, r, width, handle=1.35):
    """Outline of a magnifying glass: the outline of (lens + handle) plus the inner rim of the lens and a glint."""
    from PIL import ImageFilter as _IF
    shape = Image.new("L", size, 0)
    d = ImageDraw.Draw(shape)
    ang = np.radians(45)
    ca, sa = np.cos(ang), np.sin(ang)
    # handle: a capsule from the edge of the lens out to the lower right
    hw = width * 1.6
    sx, sy = cx + ca * r * 0.9, cy + sa * r * 0.9
    ex, ey = cx + ca * r * (1 + handle), cy + sa * r * (1 + handle)
    d.line((sx, sy, ex, ey), fill=255, width=int(hw * 2))
    d.ellipse((ex - hw, ey - hw, ex + hw, ey + hw), fill=255)
    # neck (the collar between lens and handle), a bit narrower
    nx, ny = cx + ca * (r + width * 1.2), cy + sa * (r + width * 1.2)
    d.ellipse((cx - r - width, cy - r - width, cx + r + width, cy + r + width), fill=255)
    k = int(width) | 1
    outline = np.asarray(shape.filter(_IF.MaxFilter(k if k >= 3 else 3))).astype(int) - np.asarray(shape).astype(int)
    m = Image.fromarray(outline.clip(0, 255).astype(np.uint8))
    md = ImageDraw.Draw(m)
    ri = r - width * 0.9                                                 # inner rim of the lens
    md.ellipse((cx - ri, cy - ri, cx + ri, cy + ri), outline=255, width=max(1, int(width * 0.8)))
    gr = ri * 0.68                                                       # glint
    md.arc((cx - gr, cy - gr, cx + gr, cy + gr), 195, 255, fill=255, width=max(1, int(width * 0.7)))
    # line across the handle where the collar ends
    px_, py_ = cx + ca * (r + width * 2.6), cy + sa * (r + width * 2.6)
    md.line((px_ - sa * hw, py_ + ca * hw, px_ + sa * hw, py_ - ca * hw), fill=255, width=max(1, int(width * 0.8)))
    return m


def cg_carve(im, mask, depth=1.0):
    """Carve mask into the wood: dark groove floor, lit lower-right wall, shadowed upper-left wall."""
    o = max(2, int(im.width / 120 * depth))
    m = np.asarray(mask).astype(float) / 255
    up_left = np.roll(np.roll(m, -o, 0), -o, 1)          # mask moved up-left
    down_right = np.roll(np.roll(m, o, 0), o, 1)
    lit = (m * (1 - up_left)).clip(0, 1)                    # bottom-right wall of the groove catches the light
    shadow = (m * (1 - down_right)).clip(0, 1)              # top-left wall in shadow
    arr = np.asarray(im.convert("RGB")).astype(float)
    arr = arr * (1 - m[..., None] * 0.55)                    # groove floor
    arr = arr * (1 - shadow[..., None] * 0.35)
    arr = arr + lit[..., None] * np.array([92, 62, 40])
    # a faint polish highlight on the lid surface just outside the upper-left of the groove
    rim = (down_right * (1 - m)).clip(0, 1)
    arr = arr + rim[..., None] * np.array([26, 18, 12])
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


def cg_text(d, text, font, cx, y, fill):
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    d.text((cx - (r - l) / 2 - l, y - t), text, font=font, fill=fill)


def cg_bevel(im, k=3, hi=(255, 220, 180), lo=(0, 0, 0)):
    d = ImageDraw.Draw(im)
    w, h = im.size
    for i in range(k):
        a = int(70 * (1 - i / k))
        d.line((i, i, w - 1 - i, i), fill=hi + (a,))
        d.line((i, i, i, h - 1 - i), fill=hi + (a,))
        d.line((i, h - 1 - i, w - 1 - i, h - 1 - i), fill=lo + (a + 40,))
        d.line((w - 1 - i, i, w - 1 - i, h - 1 - i), fill=lo + (a + 40,))
    return im


# ------------------------------------------------------------------ box geometry (model units)
BX0, BX1 = 1.5, 14.5          # 13 wide
BZ0, BZ1 = 3.5, 12.5          # 9 deep
BY0, BLID, BY1 = 4.0, 6.8, 7.4  # floor, lid seam, top
BWALL = 0.45


def cg_px(units):
    return int(round(units * CG_PX))


def lid_top(w, h):
    s = 3
    im = cg_grain(w * s, h * s, WOOD, WOOD_DARK, WOOD_LIGHT, seed=7, scale=s)
    # thin inset border routed around the lid
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((int(w * s * .05), int(h * s * .07), int(w * s * .95), int(h * s * .93)),
                                        radius=int(18 * s), outline=255, width=int(2.2 * s))
    im = cg_carve(im, m, depth=0.6)
    # the carved magnifying glass, lens centre left of middle so the handle runs to the lower right
    r = h * s * 0.24
    im = cg_carve(im, cg_glass_mask(im.size, w * s * 0.44, h * s * 0.42, r, 4.2 * s, handle=1.25), depth=1.2)
    return cg_bevel(im.resize((w, h), Image.LANCZOS), 3)


def box_side(w, h, seam_px, label=None, seed=3):
    s = 3
    im = cg_grain(w * s, h * s, WOOD, WOOD_DARK, WOOD_LIGHT, seed=seed, scale=s)
    d = ImageDraw.Draw(im)
    ys = seam_px * s
    d.line((0, ys, w * s, ys), fill=(24, 10, 4), width=int(1.6 * s))
    d.line((0, ys + int(1.6 * s), w * s, ys + int(1.6 * s)), fill=(150, 96, 60), width=max(1, s))
    if label:
        f = ImageFont.truetype(CG_SERIF_B, int((h - seam_px) * s * 0.26))
        cy = ys + (h * s - ys) * 0.36
        for word, cx in zip(label.split(" ", 1), (w * s * 0.25, w * s * 0.75)):      # either side of the clasp
            cg_text(d, word, f, cx, cy, BRASS_LO)                                     # gold-stamped, pressed in
            cg_text(d, word, f, cx - s * 0.6, cy - s * 0.6, BRASS)
    return cg_bevel(im.resize((w, h), Image.LANCZOS), 2)


def lid_inside(w, h):
    """Underside of the lid: cedar lining with the paper label."""
    s = 3
    W3, H3 = w * s, h * s
    im = cg_grain(W3, H3, CEDAR, CEDAR_DARK, (210, 150, 100), seed=11, scale=s)
    d = ImageDraw.Draw(im)
    lx0, ly0, lx1, ly1 = W3 * .14, H3 * .14, W3 * .86, H3 * .86
    d.rounded_rectangle((lx0, ly0, lx1, ly1), radius=10 * s, fill=(236, 222, 186))
    d.rounded_rectangle((lx0 + 6 * s, ly0 + 6 * s, lx1 - 6 * s, ly1 - 6 * s), radius=7 * s, outline=BAND_LO, width=2 * s)
    d.rounded_rectangle((lx0 + 10 * s, ly0 + 10 * s, lx1 - 10 * s, ly1 - 10 * s), radius=5 * s, outline=BAND_GOLD, width=s)
    cx = W3 / 2
    f1 = ImageFont.truetype(CG_SERIF_B, int(H3 * 0.11))
    f2 = ImageFont.truetype(CG_SERIF, int(H3 * 0.055))
    cg_text(d, "DETECTIVE", f1, cx, H3 * 0.23, (66, 30, 16))
    cg_text(d, "RESERVE", f1, cx, H3 * 0.36, (66, 30, 16))
    glass = cg_glass_mask((W3, H3), cx - H3 * 0.035, H3 * 0.585, H3 * 0.075, 2.4 * s, handle=1.1)
    gold = Image.new("RGBA", (W3, H3), BAND_LO + (255,))
    im.paste(gold, (0, 0), glass)
    fq = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf", int(H3 * 0.085))
    cg_text(d, "\u201cDa bestest\u201d", fq, cx, H3 * 0.675, (110, 60, 30))
    cg_text(d, "\u2014 Bolumbo", f2, cx + W3 * 0.06, H3 * 0.76, (110, 60, 30))
    return im.resize((w, h), Image.LANCZOS)


def cedar_patch(n=128, seed=5):
    return cg_grain(n, n, CEDAR, CEDAR_DARK, (210, 150, 100), seed=seed, scale=1.0)


def brass_patch(n=64):
    im = Image.new("RGBA", (n, n), BRASS + (255,))
    d = ImageDraw.Draw(im)
    for i in range(n):
        k = 0.5 + 0.5 * np.sin(i / n * 6)
        c = tuple(int(BRASS_LO[j] + (BRASS_HI[j] - BRASS_LO[j]) * k) for j in range(3))
        d.line((0, i, n, i), fill=c + (255,))
    d.rectangle((0, 0, n - 1, n - 1), outline=BRASS_LO + (255,), width=3)
    d.ellipse((n * .4, n * .55, n * .6, n * .75), fill=(60, 40, 14, 255))          # keyhole-ish pin
    return im


# ------------------------------------------------------------------ atlases
WB, DB = cg_px(BX1 - BX0), cg_px(BZ1 - BZ0)              # 416 x 288 (lid top / bottom)
HB, SEAM = cg_px(BY1 - BY0), cg_px(BY1 - BLID)           # 109 tall, seam 19 px from the top

atlas_a = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
atlas_a.paste(lid_top(WB, DB), (0, 0))
atlas_a.paste(box_side(WB, HB, SEAM, label="DETECTIVE RESERVE", seed=3), (0, DB))
atlas_a.paste(box_side(WB, HB, SEAM, seed=4), (0, DB + HB))
atlas_a.save(TEX / f"{CG_ID}_box.png")

atlas_b = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
atlas_b.paste(cg_grain(WB, DB, WOOD_DARK, (40, 18, 8), WOOD, seed=9), (0, 0))           # bottom
atlas_b.paste(box_side(DB, HB, SEAM, seed=5), (0, DB))                                     # west
atlas_b.paste(box_side(DB, HB, SEAM, seed=6), (0, DB + HB))                                # east
atlas_b.paste(cedar_patch(), (DB + 8, DB))                                                 # interior cedar
atlas_b.paste(brass_patch(), (DB + 8 + 136, DB))                                           # clasp
atlas_b.paste(cg_grain(64, 64, WOOD, WOOD_DARK, WOOD_LIGHT, seed=12), (DB + 8 + 136, DB + 72))  # wall tops
atlas_b.save(TEX / f"{CG_ID}_box_b.png")
lid_inside(WB, DB).resize((512, 512), Image.LANCZOS).save(TEX / f"{CG_ID}_box_label.png")


def cuv(x, y, w, h):
    return [round(x / CG_PX, 4), round(y / CG_PX, 4), round((x + w) / CG_PX, 4), round((y + h) / CG_PX, 4)]


CEDAR_UV = cuv(DB + 8, DB, 128, 128)
BRASS_UV = cuv(DB + 8 + 136, DB, 64, 64)
WALLTOP_UV = cuv(DB + 8 + 136, DB + 72, 64, 64)


def side_uv(row_y, width_px, y_from, y_to):
    """part of a side strip between heights y_from..y_to (strip top = BY1)."""
    top = row_y + cg_px(BY1 - y_to)
    return cuv(0, top, width_px, cg_px(y_to - y_from))


def outer_faces(y_from, y_to):
    return {
        "south": {"uv": side_uv(DB, WB, y_from, y_to), "texture": "#a"},
        "north": {"uv": side_uv(DB + HB, WB, y_from, y_to), "texture": "#a"},
        "west": {"uv": side_uv(DB, DB, y_from, y_to), "texture": "#b"},
        "east": {"uv": side_uv(DB + HB, DB, y_from, y_to), "texture": "#b"},
    }


CG_BOX_TEX = {"a": f"sponktrinkets:item/{CG_ID}_box", "b": f"sponktrinkets:item/{CG_ID}_box_b",
              "label": f"sponktrinkets:item/{CG_ID}_box_label", "cigar": f"sponktrinkets:item/{CG_ID}_cigarette",
              "particle": f"sponktrinkets:item/{CG_ID}_box"}

clasp = {"from": [7.2, 5.9, BZ1], "to": [8.8, 7.0, BZ1 + 0.3],
         "faces": {f: {"uv": BRASS_UV, "texture": "#b"} for f in ("south", "east", "west", "up", "down")}}

closed = {"from": [BX0, BY0, BZ0], "to": [BX1, BY1, BZ1], "faces": outer_faces(BY0, BY1)}
closed["faces"]["up"] = {"uv": cuv(0, 0, WB, DB), "texture": "#a"}
closed["faces"]["down"] = {"uv": cuv(0, 0, WB, DB), "texture": "#b"}

# A cigar box lies flat; the item views look down onto the carved lid.
BOX_DISPLAY = {
    "gui": {"rotation": [48, -28, 0], "translation": [0, -1.5, 0], "scale": [0.92, 0.92, 0.92]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 1, 0], "scale": [0.4, 0.4, 0.4]},
    "fixed": {"rotation": [-90, 0, 0], "translation": [0, 0, -4.2], "scale": [0.9, 0.9, 0.9]},
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 1, 1.5], "scale": [0.42, 0.42, 0.42]},
    "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 1, 1.5], "scale": [0.42, 0.42, 0.42]},
    "firstperson_righthand": {"rotation": [10, -20, 0], "translation": [1.5, 3.5, -1], "scale": [0.5, 0.5, 0.5]},
    "firstperson_lefthand": {"rotation": [10, 20, 0], "translation": [1.5, 3.5, -1], "scale": [0.5, 0.5, 0.5]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 9, 0], "scale": [1, 1, 1]},
}

MODELS[f"{CG_ID}_pack"] = {"texture_size": [512, 512], "textures": CG_BOX_TEX, "elements": [closed, clasp],
                           "display": BOX_DISPLAY, "gui_light": "front"}

# ------------------------------------------------------------------ cigar atlas (256 px, 16 px per uv unit)
# columns 2 units (32 px) wide: wrapper, cap, band, ash, ember, foot, char, head-end
CG_COLS = ["wrapper", "cap", "band", "ash", "ember", "foot", "char", "end"]
CGC = {n: i * 2 for i, n in enumerate(CG_COLS)}
CIGAR_THICK, BAND_THICK, CAP_THICK = 1.6, 1.6, 1.35     # band flush with the wrapper
CAP, HEAD, BAND = 0.45, 1.3, 1.0
BODY = 11.9 - CAP - HEAD - BAND


def cigar_atlas():
    n = 256
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    rng = np.random.default_rng(21)

    def col(name, arr):
        x = CGC[name] * 16
        im.paste(Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA"), (x, 0))

    yy, xx = np.mgrid[0:n, 0:32].astype(float)
    # wrapper: brown leaf, diagonal spiral seam, fine veins and mottling
    base = np.array([118, 74, 42], float)
    mott = rng.normal(0, 1, (n // 8 + 1, 5))
    mott = np.kron(mott, np.ones((8, 8)))[:n, :32] * 4
    vein = (np.abs(np.sin(yy / 5.3 + np.sin(xx / 6.0) * 1.3)) < 0.05) * -12
    seam = (np.abs(((yy - xx * 1.2) % 44) - 22) < 0.8) * -26
    across = (0.62 + 0.42 * np.sin(np.clip(xx / 25.6, 0, 1) * np.pi) ** 0.6)[..., None]   # round: darker at the edges
    wrap = (base + (mott + vein + seam)[..., None]) * across
    col("wrapper", wrap)
    col("cap", wrap * 0.9)
    # band: gold with dark rims and the magnifying glass in the middle of every face (front face is 1.75 x 1.0)
    band = np.zeros((n, 32, 3))
    sheen = 0.5 + 0.5 * np.sin((yy + xx) / 9)
    band[:] = np.array(BAND_LO, float) + (np.array(BAND_HI, float) - np.array(BAND_LO, float)) * sheen[..., None]
    band[(yy % 16 < 1.5) | (yy % 16 > 14.5)] = np.array(BAND_LO, float) * 0.8
    col("band", band)
    s = 8
    emb = cg_glass_mask((28 * s, 16 * s), 12.2 * s, 7.0 * s, 3.6 * s, 1.15 * s, handle=1.05)
    emb = emb.resize((28, 16), Image.LANCZOS)
    dark = Image.new("RGBA", (28, 16), (70, 40, 10, 255))
    im.paste(dark, (CGC["band"] * 16, 0), emb)
    # ash: layered grey rings
    ash = np.full((n, 32, 3), 176.0) + rng.normal(0, 9, (n, 32))[..., None]
    ash -= ((yy % 4) < 1)[..., None] * 34
    col("ash", ash)
    em = np.zeros((n, 32, 3))
    pick = rng.integers(0, 3, (n, 32))
    em[pick == 0] = (255, 214, 96)
    em[pick == 1] = (255, 120, 24)
    em[pick == 2] = (214, 56, 18)
    col("ember", em)
    # foot: the open end, tobacco rings
    r = np.hypot(xx % 32 - 12.8, yy % 32 - 12.8)
    foot = np.array([96, 62, 34], float) + (np.sin(r * 1.6) * 16)[..., None] + rng.normal(0, 6, (n, 32))[..., None]
    col("foot", foot)
    char = np.array([46, 40, 36], float) + rng.normal(0, 8, (n, 32))[..., None]
    col("char", char)
    end = wrap * 0.82
    col("end", end)
    return im


cigar_atlas().save(TEX / f"{CG_ID}_cigarette.png")


def cseg(y0, y1, mat, thick, up=None, down=None, x=8.0, z=8.0, axis_y=True, band_uv=False):
    k = CGC[mat]
    if band_uv:
        v0, v1 = 0, round(y1 - y0, 4)
    else:
        v0, v1 = round(16 - y1, 4), round(16 - y0, 4)
    side = {"uv": [k, v0, round(k + thick, 4), v1], "texture": "#cigar"}
    faces = {f: dict(side) for f in ("north", "south", "east", "west")}
    if up:
        faces["up"] = {"uv": [CGC[up], 0, round(CGC[up] + thick, 4), round(thick, 4)], "texture": "#cigar"}
    if down:
        faces["down"] = {"uv": [CGC[down], 0, round(CGC[down] + thick, 4), round(thick, 4)], "texture": "#cigar"}
    h = thick / 2
    return {"from": [round(x - h, 4), round(y0, 4), round(z - h, 4)], "to": [round(x + h, 4), round(y1, 4), round(z + h, 4)],
            "faces": faces}


def cigar_elements(body, tip, bottom):
    y = bottom
    els = [cseg(y, y + CAP, "cap", CAP_THICK, down="end")]
    y += CAP
    els.append(cseg(y, y + HEAD, "wrapper", CIGAR_THICK, down="end"))
    y += HEAD
    els.append(cseg(y, y + BAND, "band", BAND_THICK, band_uv=True))
    y += BAND
    if tip == "unlit":
        els.append(cseg(y, y + body, "wrapper", CIGAR_THICK, up="foot"))
    elif tip == "lit":
        keep = max(0.3, body - 1.15)
        els.append(cseg(y, y + keep, "wrapper", CIGAR_THICK))
        els.append(cseg(y + keep, y + keep + 0.3, "ember", CIGAR_THICK - 0.02))
        els.append(cseg(y + keep + 0.3, y + body, "ash", CIGAR_THICK - 0.08, up="ash"))
    else:   # butt: the band stays on, the end charred and gone out
        els.append(cseg(y, y + 0.7, "wrapper", CIGAR_THICK))
        els.append(cseg(y + 0.7, y + 1.1, "char", CIGAR_THICK - 0.05, up="char"))
    return els


cg_bottom = round(8 - (CAP + HEAD + BAND + BODY) / 2, 4)
for name, (body, tip) in {
    f"{CG_ID}_cigarette": (BODY, "unlit"),
    f"{CG_ID}_cigarette_lit": (BODY, "lit"),
    f"{CG_ID}_cigarette_75": (BODY * 0.75, "lit"),
    f"{CG_ID}_cigarette_50": (BODY * 0.5, "lit"),
    f"{CG_ID}_cigarette_25": (BODY * 0.25 + 1.0, "lit"),
    f"{CG_ID}_butt": (0, "butt"),
}.items():
    MODELS[name] = {"texture_size": [256, 256],
                    "textures": {"cigar": f"sponktrinkets:item/{CG_ID}_cigarette",
                                 "particle": f"sponktrinkets:item/{CG_ID}_cigarette"},
                    "elements": cigar_elements(body, tip, cg_bottom), "display": CIG_DISPLAY, "gui_light": "front"}


# ------------------------------------------------------------------ open box: lid stands up at the back, 5 cigars inside
LT = 1.3     # cigars in the box are drawn a little slimmer so the gaps between them read


def lying_cigar(z):
    """One cigar lying along X inside the box (head to the left, foot to the right)."""
    yc = BY0 + 0.4 + LT / 2
    x = BX0 + 0.75
    out = []
    for length, mat, thick, band in ((CAP, "cap", LT - 0.2, False), (HEAD, "wrapper", LT, False),
                                     (BAND, "band", LT, True), (11.4 - CAP - HEAD - BAND, "wrapper", LT, False)):
        k = CGC[mat]
        h = thick / 2
        v = [0, length] if band else [2, 2 + length]
        side = {"uv": [k, v[0], round(k + thick, 4), round(v[1], 4)], "texture": "#cigar", "rotation": 90}
        e = {"from": [round(x, 4), round(yc - h, 4), round(z - h, 4)], "to": [round(x + length, 4), round(yc + h, 4), round(z + h, 4)],
             "faces": {f: dict(side) for f in ("north", "south", "up")}}
        out.append(e)
        x += length
    out[-1]["faces"]["east"] = {"uv": [CGC["foot"], 0, CGC["foot"] + LT, LT], "texture": "#cigar"}
    return out


inner = BZ1 - BZ0 - 2 * BWALL
gap = (inner - 5 * LT) / 6
cigars_in = []
for i in range(5):
    cigars_in += lying_cigar(BZ0 + BWALL + gap * (i + 1) + LT * (i + 0.5))


def wall(x0, z0, x1, z1, outside, inside):
    f = {"up": {"uv": WALLTOP_UV, "texture": "#b"}}
    f[outside] = outer_faces(BY0, BLID)[outside]
    f[inside] = {"uv": CEDAR_UV, "texture": "#b"}
    return {"from": [x0, BY0, z0], "to": [x1, BLID, z1], "faces": f}


body = [
    {"from": [BX0, BY0, BZ0], "to": [BX1, BY0 + 0.4, BZ1],
     "faces": {"down": {"uv": cuv(0, 0, WB, DB), "texture": "#b"}, "up": {"uv": CEDAR_UV, "texture": "#b"}}},
    wall(BX0, BZ1 - BWALL, BX1, BZ1, "south", "north"),
    wall(BX0, BZ0, BX1, BZ0 + BWALL, "north", "south"),
    wall(BX0, BZ0, BX0 + BWALL, BZ1, "west", "east"),
    wall(BX1 - BWALL, BZ0, BX1, BZ1, "east", "west"),
]
# south wall's outside shows only the part below the lid seam (it uses the strip from BY0..BLID)
LIDT = BY1 - BLID
lid_up = {"from": [BX0, BLID, BZ0 - LIDT], "to": [BX1, BLID + (BZ1 - BZ0), BZ0],
          "faces": {
              "north": {"uv": cuv(0, 0, WB, DB), "texture": "#a", "rotation": 180},          # carved outside faces the back
              "south": {"uv": [0, 0, 16, 16], "texture": "#label"},                          # label faces you
              "up": {"uv": WALLTOP_UV, "texture": "#b"},
              "west": {"uv": WALLTOP_UV, "texture": "#b"}, "east": {"uv": WALLTOP_UV, "texture": "#b"}}}
clasp_open = {"from": [7.2, 5.9, BZ1], "to": [8.8, BLID, BZ1 + 0.3],
              "faces": {f: {"uv": BRASS_UV, "texture": "#b"} for f in ("south", "east", "west", "up", "down")}}

MODELS[f"{CG_ID}_pack_open"] = {"texture_size": [512, 512], "textures": CG_BOX_TEX,
                                "elements": body + [lid_up, clasp_open] + cigars_in,
                                "display": BOX_DISPLAY, "gui_light": "front"}
