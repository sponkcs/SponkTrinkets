# Paladin Cigarette Ration: flat tuck-top ration box. Exec'd from models3d.py (shares its namespace).
# Box: x 2.5..13.5 (11 wide), y 5..11 (6 tall), z 6..10 (4 deep). Front = south (+z).
PX0, PX1, PY0, PY1, PZ0, PZ1 = 2.5, 13.5, 5.0, 11.0, 6.0, 10.0
PP = 32                                       # px per uv unit on the 512 atlas
PW, PH, PD = 352, 192, 128                    # front width/height, depth, in px
P_RED = (112, 20, 26)
P_RED_DK = (84, 12, 18)
P_GOLD = (214, 172, 84)
P_GOLD_HI = (238, 204, 124)
P_KRAFT = (156, 116, 72)


def card(w, h, base=P_RED, seed=1):
    """Cardboard: base colour with fibre noise and slightly worn, darker edges (drawn 4x)."""
    rng = np.random.default_rng(seed)
    arr = np.ones((h, w, 3)) * np.array(base, float)
    arr += rng.normal(0, 4.0, (h, w, 1))
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / max(8, min(w, h) * 0.06)
    arr *= (0.82 + 0.18 * np.clip(edge, 0, 1))[..., None]
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def font(name, size):
    return ImageFont.truetype(name, max(6, int(size)))


SERIF_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerifCondensed-Italic.ttf"
COND_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def centered(d, text, f, cx, y, fill):
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text((cx - (r - l) / 2 - l, y), text, font=f, fill=fill)


def fit_font(path, text, max_w, start):
    size = start
    while size > 6:
        f = font(path, size)
        l, t, r, b = f.getbbox(text)
        if r - l <= max_w:
            return f
        size -= 2
    return font(path, 6)


def paladin_front(w, h):
    s = 4
    W4, H4 = w * s, h * s
    im = card(W4, H4, seed=3)
    d = ImageDraw.Draw(im)
    cx = W4 / 2
    d.line((W4 * 0.06, H4 * 0.10, W4 * 0.94, H4 * 0.10), fill=P_GOLD, width=s * 2)
    # big title
    f = fit_font(COND_B, "CIGARETTE RATION", W4 * 0.86, H4 * 0.26)
    centered(d, "CIGARETTE RATION", f, cx, H4 * 0.27, P_GOLD_HI)
    # banner with the slogan
    d.rectangle((0, H4 * 0.70, W4, H4 * 0.88), fill=P_GOLD)
    d.line((0, H4 * 0.70, W4, H4 * 0.70), fill=P_GOLD_HI, width=s * 2)
    f = fit_font(SANS_B, "GPO STANDARD ISSUE", W4 * 0.84, H4 * 0.12)
    centered(d, "GPO STANDARD ISSUE", f, cx, H4 * 0.725, P_RED_DK)
    return im.resize((w, h), Image.LANCZOS)


def paladin_back(w, h):
    s = 4
    W4, H4 = w * s, h * s
    im = card(W4, H4, seed=4)
    d = ImageDraw.Draw(im)
    # shield crest with a cross
    cx, cy, sw, sh = W4 * 0.5, H4 * 0.42, W4 * 0.11, H4 * 0.5
    shield = [(cx - sw, cy - sh / 2), (cx + sw, cy - sh / 2), (cx + sw, cy + sh * 0.05),
              (cx, cy + sh / 2), (cx - sw, cy + sh * 0.05)]
    d.polygon(shield, fill=P_GOLD)
    inner = [(x + (cx - x) * 0.14, y + (cy - y) * 0.14) for x, y in shield]
    d.polygon(inner, fill=P_RED)
    d.rectangle((cx - sw * 0.12, cy - sh * 0.36, cx + sw * 0.12, cy + sh * 0.34), fill=P_GOLD)
    d.rectangle((cx - sw * 0.62, cy - sh * 0.14, cx + sw * 0.62, cy - sh * 0.02), fill=P_GOLD)
    centered(d, "PALADIN", font(SANS_B, H4 * 0.09), cx, H4 * 0.76, P_GOLD)
    return im.resize((w, h), Image.LANCZOS)


def paladin_side(w, h, text):
    s = 4
    W4, H4 = w * s, h * s
    im = card(W4, H4, seed=5)
    d = ImageDraw.Draw(im)
    d.rectangle((0, H4 * 0.70, W4, H4 * 0.88), fill=P_GOLD)
    t = Image.new("RGBA", (int(H4 * 0.62), int(W4 * 0.5)), (0, 0, 0, 0))
    td = ImageDraw.Draw(t)
    f = fit_font(SANS_B, text, t.width * 0.95, W4 * 0.4)
    centered(td, text, f, t.width / 2, t.height * 0.1, P_GOLD)
    t = t.rotate(90, expand=True)
    im.paste(t, (int(W4 * 0.25), int(H4 * 0.04)), t)
    return im.resize((w, h), Image.LANCZOS)


def paladin_top(w, h):
    s = 4
    W4, H4 = w * s, h * s
    im = card(W4, H4, seed=6)
    d = ImageDraw.Draw(im)
    d.line((0, H4 * 0.12, W4, H4 * 0.12), fill=P_GOLD, width=s * 2)
    centered(d, "20 CIGARETTES", font(SANS_B, H4 * 0.2), W4 / 2, H4 * 0.38, P_GOLD)
    return im.resize((w, h), Image.LANCZOS)


atlas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
atlas.paste(paladin_front(PW, PH), (0, 0))
atlas.paste(paladin_back(PW, PH), (0, 192))
atlas.paste(paladin_side(PD, PH, "RATION"), (352, 0))
atlas.paste(paladin_side(PD, PH, "GPO"), (352, 192))
atlas.paste(paladin_top(PW, PD), (0, 384))
atlas.paste(card(PD, PD, base=P_KRAFT, seed=7), (352, 384))          # kraft board inside
atlas.save(TEX / "paladin_ration_pack.png")


def puv(x, y, w, h, rot=0):
    d = {"uv": [round(x / PP, 4), round(y / PP, 4), round((x + w) / PP, 4), round((y + h) / PP, 4)],
         "texture": "#pack"}
    if rot:
        d["rotation"] = rot
    return d


INSIDE = puv(352, 384, PD, PD)


def paladin_body(top_y, open_top):
    h_px = int((top_y - PY0) * PP)
    off = PH - h_px                       # crop from the top of the art
    return {"from": [PX0, PY0, PZ0], "to": [PX1, top_y, PZ1], "faces": {
        "south": puv(0, off, PW, h_px), "north": puv(0, 192 + off, PW, h_px),
        "west": puv(352, off, PD, h_px), "east": puv(352, 192 + off, PD, h_px),
        "up": INSIDE if open_top else puv(0, 384, PW, PD),
        "down": puv(352, 384, PD, PD)}}


def cig_lying(z, x0, filter_len, band_len, paper_len, y0, t=0.94):
    """A cigarette lying along X: filter at x0, tobacco end showing."""
    els = []
    x = x0
    for mat, length, end in (("filter", filter_len, "filter_end"), ("band", band_len, None), ("paper", paper_len, "tobacco")):
        if length <= 0:
            continue
        k = COL[mat]
        side = {"uv": [k, 0, k + 1, round(length, 4)], "texture": "#cig", "rotation": 90}
        faces = {"up": side, "down": side, "north": side, "south": side}
        if mat == "filter":
            faces["west"] = {"uv": [COL[end], 0, COL[end] + 1, 1], "texture": "#cig"}
        if mat == "paper":
            faces["east"] = {"uv": [COL[end], 0, COL[end] + 1, 1], "texture": "#cig"}
        els.append({"from": [round(x, 4), y0, z], "to": [round(x + length, 4), round(y0 + t, 4), round(z + t, 4)], "faces": faces})
        x += length
    return els


P_DISPLAY = {
    "gui": {"rotation": [22, -30, 0], "translation": [0, -1, 0], "scale": [1.05, 1.05, 1.05]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.45, 0.45, 0.45]},
    "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [0.9, 0.9, 0.9]},
    "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2, 2], "scale": [0.4, 0.4, 0.4]},
    "thirdperson_lefthand": {"rotation": [0, 0, 0], "translation": [0, 2, 2], "scale": [0.4, 0.4, 0.4]},
    "firstperson_righthand": {"rotation": [0, -15, 0], "translation": [1.5, 2.5, 0], "scale": [0.5, 0.5, 0.5]},
    "firstperson_lefthand": {"rotation": [0, 15, 0], "translation": [1.5, 2.5, 0], "scale": [0.5, 0.5, 0.5]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 12, 0], "scale": [1, 1, 1]},
}
P_TEX = {"pack": "sponktrinkets:item/paladin_ration_pack", "cig": "sponktrinkets:item/paladin_ration_cigarette",
         "particle": "sponktrinkets:item/paladin_ration_pack"}

MODELS["paladin_ration_pack"] = {
    "texture_size": [512, 512], "textures": P_TEX,
    "elements": [paladin_body(PY1, open_top=False)],
    "display": P_DISPLAY, "gui_light": "front",
}

OPEN_TOP = PY1
lid_up = {"from": [PX0, PY1, PZ0 - 0.25], "to": [PX1, PY1 + (PZ1 - PZ0), PZ0], "faces": {
    "north": puv(0, 384, PW, PD), "south": INSIDE,
    "up": puv(0, 384, PW, 8), "west": puv(352, 384, 8, PD), "east": puv(352, 384, 8, PD)}}
cigs = []
for i in range(4):
    cigs += cig_lying(round(PZ0 + 0.06 + i * 0.97, 4), 3.3, 2.6, 0.2, 6.6, OPEN_TOP - 0.5)
MODELS["paladin_ration_pack_open"] = {
    "texture_size": [512, 512], "textures": P_TEX,
    "elements": [paladin_body(OPEN_TOP, open_top=True), lid_up] + cigs,
    "display": P_DISPLAY, "gui_light": "front",
}
