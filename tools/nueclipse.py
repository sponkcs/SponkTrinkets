# NuEclipse Slims: tall flip-top 100s box (same shape as Darkvale), purple #522659 and gold #FEA801.
# Exec'd from make_pack.py (shares its namespace: pack_box, uv, interior_face, W/H/D, LID, PACK_DISPLAY, ...).
NU_PURPLE = (0x52, 0x26, 0x59)
NU_PURPLE_DK = (0x36, 0x16, 0x3B)
NU_GOLD = (0xFE, 0xA8, 0x01)
NU_GOLD_DK = (0xC4, 0x80, 0x00)        # the reference's silver trim, in the gold family
NU_GOLD_HI = (0xFF, 0xD0, 0x5A)
SERIF_B = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
NU_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
NU_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def nu_gold_card(w, h, seed=11):
    """Gold board with a soft vertical sheen."""
    rng = np.random.default_rng(seed)
    xx = np.linspace(-1, 1, w)[None, :]
    sheen = 1.0 + 0.07 * np.cos(xx * 1.6)
    arr = np.ones((h, w, 3)) * np.array(NU_GOLD, float) * sheen[..., None]
    arr += rng.normal(0, 2.0, (h, w, 1))
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def nu_fit(path, text, max_w, start):
    size = int(start)
    while size > 6:
        f = ImageFont.truetype(path, size)
        l, t, r, b = f.getbbox(text)
        if r - l <= max_w:
            return f
        size -= 2
    return ImageFont.truetype(path, 6)


def nu_center(d, text, f, cx, y, fill):
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text((cx - (r - l) / 2 - l, y - t), text, font=f, fill=fill)


def nu_panel(d, x0, y0, x1, y1, s):
    """The recessed panel: gold trim, light purple upper-left, dark purple lower-right, gold diagonal."""
    d.rectangle((x0, y0, x1, y1), fill=NU_GOLD_DK)
    t = s * 5
    ix0, iy0, ix1, iy1 = x0 + t, y0 + t, x1 - t, y1 - t
    d.rectangle((ix0, iy0, ix1, iy1), fill=NU_PURPLE)
    # diagonal from bottom-left to top-right; the lower-right half is darker
    bx, by = ix0 + (ix1 - ix0) * 0.02, iy1
    tx, ty = ix1, iy0 + (iy1 - iy0) * 0.03
    d.polygon([(bx, by), (tx, ty), (ix1, iy1)], fill=NU_PURPLE_DK)
    d.line((bx, by, tx, ty), fill=NU_GOLD, width=s * 4)
    # inner bevel lines
    d.line((ix0, iy0, ix1, iy0), fill=NU_GOLD_HI, width=s)
    d.line((ix0, iy0, ix0, iy1), fill=NU_GOLD_HI, width=s)
    return ix0, iy0, ix1, iy1


def nu_emblem(d, cx, cy, r, s):
    """Eclipse badge: gold ring and corona with a purple moon covering most of the sun."""
    d.line((cx - r * 2.6, cy, cx - r * 1.15, cy), fill=NU_GOLD, width=s * 3)
    d.line((cx + r * 1.15, cy, cx + r * 2.6, cy), fill=NU_GOLD, width=s * 3)
    d.ellipse((cx - r * 1.12, cy - r * 1.12, cx + r * 1.12, cy + r * 1.12), fill=NU_GOLD_HI)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=NU_GOLD)
    d.ellipse((cx - r * 0.86 + r * 0.22, cy - r * 0.86 - r * 0.06, cx + r * 0.86 + r * 0.22, cy + r * 0.86 - r * 0.06),
              fill=NU_PURPLE_DK)


def nu_front(w, h, emblem=True):
    s = 4
    W4, H4 = w * s, h * s
    im = nu_gold_card(W4, H4)
    d = ImageDraw.Draw(im)
    cx = W4 / 2
    ys = H4 * (Y1 - LID) / (Y1 - Y0)            # lid seam
    # wordmark + line on the lid
    nu_center(d, "NuEclipse", nu_fit(SERIF_B, "NuEclipse", W4 * 0.80, H4 * 0.12), cx, H4 * 0.075, NU_PURPLE)
    nu_center(d, "MENTHOL 100's", nu_fit(NU_SANS, "MENTHOL 100's", W4 * 0.46, H4 * 0.045), cx + W4 * 0.08,
              H4 * 0.205, NU_PURPLE)
    # lid seam
    d.line((0, ys, W4, ys), fill=NU_GOLD_DK, width=s * 3)
    d.line((0, ys - s * 3, W4, ys - s * 3), fill=NU_GOLD_HI, width=s * 2)
    # recessed panel
    ix0, iy0, ix1, iy1 = nu_panel(d, W4 * 0.10, H4 * 0.31, W4 * 0.90, H4 * 0.875, s)
    if emblem:
        nu_emblem(d, ix0 + (ix1 - ix0) * 0.42, iy0 + (iy1 - iy0) * 0.16, W4 * 0.07, s)
    # RECESSED FILTER strip
    d.rectangle((W4 * 0.10, H4 * 0.895, W4 * 0.90, H4 * 0.945), outline=NU_GOLD_DK, width=s * 2)
    f = nu_fit(NU_SANS_B, "R E C E S S E D   F I L T E R", W4 * 0.74, H4 * 0.03)
    nu_center(d, "R E C E S S E D   F I L T E R", f, cx, H4 * 0.906, NU_PURPLE)
    return im.resize((w, h), Image.LANCZOS)


def nu_side(w, h, purple):
    s = 4
    W4, H4 = w * s, h * s
    im = Image.new("RGB", (W4, H4), NU_PURPLE if purple else NU_GOLD)
    d = ImageDraw.Draw(im)
    ys = H4 * (Y1 - LID) / (Y1 - Y0)
    d.line((0, ys, W4, ys), fill=NU_GOLD_DK, width=s * 3)
    trim = NU_GOLD if purple else NU_PURPLE
    d.line((W4 * 0.12, H4 * 0.33, W4 * 0.12, H4 * 0.95), fill=trim, width=s * 2)
    d.line((W4 * 0.88, H4 * 0.33, W4 * 0.88, H4 * 0.95), fill=trim, width=s * 2)
    t = Image.new("RGBA", (int(H4 * 0.55), int(W4 * 0.6)), (0, 0, 0, 0))
    td = ImageDraw.Draw(t)
    nu_center(td, "NuEclipse", nu_fit(SERIF_B, "NuEclipse", t.width * 0.95, t.height * 0.8),
              t.width / 2, t.height * 0.08, trim)
    t = t.rotate(90, expand=True)
    im.paste(t, (int((W4 - t.width) / 2), int(H4 * 0.38)), t)
    return im.resize((w, h), Image.LANCZOS)


def nu_top(w, h):
    im = nu_gold_card(w, h, seed=12)
    d = ImageDraw.Draw(im)
    d.line((w // 2, int(h * 0.15), w // 2, int(h * 0.85)), fill=NU_PURPLE, width=3)
    return im


nu1 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
nu1.paste(nu_front(W, H), (0, 0))
nu1.paste(nu_side(D, H, purple=True), (288, 0))
nu1.paste(nu_side(D, H, purple=False), (400, 0))
nu1.save(TEX / "nueclipse_slims_pack.png")
nu2 = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
nu2.paste(nu_front(W, H, emblem=False), (0, 0))      # back: same panel, no badge
nu2.paste(nu_top(D, W), (288, 0))
nu2.paste(nu_top(D, W), (400, 0))
nu2.save(TEX / "nueclipse_slims_pack_back.png")

# slim 100s: purple recessed filter (hollow end), thin gold-trim band, gold paper
build_cigarette("nueclipse_slims", {
    "filter": NU_PURPLE, "filter_speck": (96, 48, 104), "band": NU_GOLD_DK, "band_hi": NU_GOLD_HI,
    "paper": NU_GOLD, "filter_end": NU_PURPLE, "filter_end_hi": (22, 8, 26)},
    filter_len=3.6, band_len=0.2, paper_full=8.4, thick=0.75)

NU_TEX = {"front": "sponktrinkets:item/nueclipse_slims_pack",
          "back": "sponktrinkets:item/nueclipse_slims_pack_back",
          "inside": "sponktrinkets:item/darkvale_classic_pack_inside",    # same foil lining
          "cig": "sponktrinkets:item/nueclipse_slims_cigarette",
          "particle": "sponktrinkets:item/nueclipse_slims_pack"}


def slim_tip(x, z, top, t=0.75):
    k, e = COL["filter"], COL["filter_end"]
    side = {"uv": [k, 0, k + 1, round(top - (LID - 0.1), 4)], "texture": "#cig"}
    return {"from": [round(x, 4), LID - 0.1, round(z, 4)], "to": [round(x + t, 4), top, round(z + t, 4)],
            "faces": {"north": side, "south": side, "east": side, "west": side,
                      "up": {"uv": [e, 0, e + 1, 1], "texture": "#cig"}}}


nu_tips = []
for z, count, top in [(6.55, 7, 11.6), (7.6, 6, 11.75), (8.65, 7, 11.6)]:
    step = 8.0 / 7
    start = 4.1 + (step / 2 if count == 6 else 0)
    for i in range(count):
        nu_tips.append(slim_tip(start + i * step, z, top))

MODELS["nueclipse_slims_pack"] = {
    "texture_size": [512, 512], "textures": NU_TEX,
    "elements": [pack_box(Y0, Y1, 0)],
    "display": PACK_DISPLAY, "gui_light": "front",
}
_lid = pack_box(LID, Y1, 0, down_face=True, rotation={"angle": -45, "axis": "x", "origin": [8, LID, Z0]})
_lid["faces"]["down"] = {"uv": [0, 0, 16, 16], "texture": "#inside", "rotation": 90}
MODELS["nueclipse_slims_pack_open"] = {
    "texture_size": [512, 512], "textures": NU_TEX,
    "elements": [pack_box(Y0, LID, int((Y1 - LID) * PX), interior_up=True), _lid] + nu_tips,
    "display": PACK_DISPLAY, "gui_light": "front",
}
