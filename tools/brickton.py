# Brickton Family Cigarettes: flip-top pack (Darkvale shape) clad in Minecraft's own brick texture
# ("minecraft:block/bricks": supplied by each player's game, so it follows their texture pack; nothing of Mojang's
# is copied into this pack), with a cream label and the vanilla brick item above it as the logo.
# Exec'd from make_pack.py (shares its namespace).
BR_RED = (150, 44, 34)
BR_RED_DK = (104, 26, 20)
BR_CREAM = (243, 230, 200)
BR_CREAM_DK = (214, 196, 156)
BR_SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
BR_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def br_fit(path, text, max_w, start):
    size = int(start)
    while size > 6:
        f = ImageFont.truetype(path, size)
        l, t, r, b = f.getbbox(text)
        if r - l <= max_w:
            return f
        size -= 2
    return ImageFont.truetype(path, 6)


def br_center(d, text, f, cx, y, fill):
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    d.text((cx - (r - l) / 2 - l, y - t), text, font=f, fill=fill)


def br_house_unused(d, cx, base_y, w, colour):
    """Little brick house: the family home."""
    h = w * 0.55
    d.rectangle((cx - w / 2, base_y - h, cx + w / 2, base_y), fill=colour)
    d.polygon([(cx - w * 0.62, base_y - h), (cx, base_y - h - w * 0.45), (cx + w * 0.62, base_y - h)], fill=colour)
    d.rectangle((cx - w * 0.1, base_y - h * 0.55, cx + w * 0.1, base_y), fill=BR_CREAM)            # door
    d.rectangle((cx + w * 0.22, base_y - h * 0.75, cx + w * 0.38, base_y - h * 0.45), fill=BR_CREAM)  # window
    d.rectangle((cx + w * 0.25, base_y - h - w * 0.4, cx + w * 0.37, base_y - h - w * 0.15), fill=colour)  # chimney


# label: 7.5 x 6.5 units on the body, drawn at 32 px/unit, 4x supersampled
LBL_W, LBL_H = 240, 160          # cream label: 7.5 x 5 units at 32 px/unit, drawn 4x and shrunk
s4 = 4
LW, LHh = LBL_W * s4, LBL_H * s4
lab = Image.new("RGB", (LW, LHh), BR_CREAM)
ld = ImageDraw.Draw(lab)
ld.rectangle((0, 0, LW - 1, LHh - 1), outline=BR_RED_DK, width=s4 * 6)
ld.rectangle((s4 * 12, s4 * 12, LW - s4 * 12, LHh - s4 * 12), outline=BR_RED, width=s4 * 2)
br_center(ld, "BRICKTON", br_fit(BR_SERIF, "BRICKTON", LW * 0.80, LHh * 0.30), LW / 2, LHh * 0.14, BR_RED_DK)
ld.line((LW * 0.18, LHh * 0.50, LW * 0.82, LHh * 0.50), fill=BR_RED, width=s4 * 3)
br_center(ld, "FAMILY CIGARETTES", br_fit(BR_SANS_B, "FAMILY CIGARETTES", LW * 0.74, LHh * 0.12),
          LW / 2, LHh * 0.58, BR_RED)
br_center(ld, "20 · FAMILY RECIPE", br_fit(BR_SANS_B, "20 · FAMILY RECIPE", LW * 0.56, LHh * 0.085),
          LW / 2, LHh * 0.77, BR_RED_DK)
label = lab.resize((LBL_W, LBL_H), Image.LANCZOS)

br_atlas = Image.new("RGBA", (256, 512), (0, 0, 0, 0))
br_atlas.paste(label, (0, 0))
br_atlas.paste(Image.new("RGB", (16, 16), BR_CREAM_DK), (0, 320))          # label edges
# end cap for the brick logo: the vanilla brick item's back end runs into the edge of its 16x16 texture and
# looks cut off on the pack, so a 2x6 pixel cap (own pixels) closes it one pixel further out
_cap = [[None, (127, 62, 44), (127, 62, 44), (127, 62, 44), (127, 62, 44), (45, 22, 16)],      # texture column 15
        [None, None, (45, 22, 16), (45, 22, 16), (45, 22, 16), None]]                          # one past the edge
for cx, column in enumerate(_cap):
    for cy, colour in enumerate(column):
        if colour:
            br_atlas.putpixel((16 + cx, 320 + cy), colour + (255,))
br_atlas.save(TEX / "brickton_family_label.png")


def br_luv(x, y, w, h):
    """pixel rect on the 256x512 label atlas -> uv (16 units = full width/height)"""
    return [round(x / 16, 4), round(y / 32, 4), round((x + w) / 16, 4), round((y + h) / 32, 4)]


EDGE = {"uv": br_luv(0, 320, 16, 16), "texture": "#label"}


def brick_box(y_from, y_to, open_top=False, rotation=None):
    """Brick-clad slice of the pack. uv = model units, so bricks stay full size and line up across the lid seam."""
    v0, v1 = round(Y1 - y_to, 4), round(Y1 - y_from, 4)
    faces = {
        "south": {"uv": [0, v0, X1 - X0, v1], "texture": "#brick"},
        "north": {"uv": [0, v0, X1 - X0, v1], "texture": "#brick"},
        "east": {"uv": [0, v0, Z1 - Z0, v1], "texture": "#brick"},
        "west": {"uv": [0, v0, Z1 - Z0, v1], "texture": "#brick"},
        "down": {"uv": [0, 0, X1 - X0, Z1 - Z0], "texture": "#brick"},
        "up": ({"uv": [0, 0, 16, 16], "texture": "#inside", "rotation": 90} if open_top
               else {"uv": [0, 0, X1 - X0, Z1 - Z0], "texture": "#brick"}),
    }
    e = {"from": [X0, y_from, Z0], "to": [X1, y_to, Z1], "faces": faces}
    if rotation:
        e["rotation"] = rotation
    return e


def plate(x0, y0, x1, y1, uv, rotation=None):
    """Thin label stuck on the front (+z)."""
    e = {"from": [x0, y0, Z1], "to": [x1, y1, Z1 + 0.06], "faces": {
        "south": {"uv": uv, "texture": "#label"},
        "east": EDGE, "west": EDGE, "up": EDGE, "down": EDGE}}
    if rotation:
        e["rotation"] = rotation
    return e


body_label = plate(4.25, 2.0, 11.75, 7.0, br_luv(0, 0, LBL_W, LBL_H))
# logo: Minecraft's own brick item texture ("minecraft:item/brick", from the player's game) on the bricks,
# above the label. Only its south face is drawn and the texture's transparent pixels stay see-through.
LOGO_X0, LOGO_Y1, LOGO_W, LOGO_H = 5.75, 11.0, 4.5, 4.1      # 16x16 texture over 4.5 x 4.1 units
brick_logo = {"from": [LOGO_X0, LOGO_Y1 - LOGO_H, Z1], "to": [LOGO_X0 + LOGO_W, LOGO_Y1, Z1 + 0.05], "faces": {
    "south": {"uv": [0, 0, 16, 16], "texture": "#brick_item"}}}
_px, _py = LOGO_W / 16, LOGO_H / 16
logo_cap = {"from": [round(LOGO_X0 + 15 * _px, 4), round(LOGO_Y1 - 11 * _py, 4), Z1 + 0.05],
            "to": [round(LOGO_X0 + 17 * _px, 4), round(LOGO_Y1 - 5 * _py, 4), Z1 + 0.06], "faces": {
    "south": {"uv": br_luv(16, 320, 2, 6), "texture": "#label"}}}

# cork tip, light red paper, regular length
build_cigarette("brickton_family", {
    "filter": (198, 132, 72), "filter_speck": (168, 104, 52), "band": (150, 96, 48), "band_hi": (176, 120, 66),
    "paper": (232, 128, 120), "filter_end": (206, 150, 96), "filter_end_hi": (186, 128, 76)},
    filter_len=2.6, band_len=0.2, paper_full=6.6)

BR_TEX = {"brick": "minecraft:block/bricks",
          "brick_item": "minecraft:item/brick",
          "label": "sponktrinkets:item/brickton_family_label",
          "inside": "sponktrinkets:item/darkvale_classic_pack_inside",
          "cig": "sponktrinkets:item/brickton_family_cigarette",
          "particle": "minecraft:block/bricks"}

MODELS["brickton_family_pack"] = {
    "textures": BR_TEX,
    "elements": [brick_box(Y0, Y1), brick_logo, logo_cap, body_label],
    "display": PACK_DISPLAY, "gui_light": "front",
}
_hinge = {"angle": -45, "axis": "x", "origin": [8, LID, Z0]}
_br_lid = brick_box(LID, Y1, rotation=_hinge)
_br_lid["faces"]["down"] = {"uv": [0, 0, 16, 16], "texture": "#inside", "rotation": 90}
MODELS["brickton_family_pack_open"] = {
    "textures": BR_TEX,
    "elements": [brick_box(Y0, LID, open_top=True), brick_logo, logo_cap, body_label, _br_lid] + tips,     # the 7-6-7 filter tops from the Darkvale open pack, re-textured via "#cig"
    "display": PACK_DISPLAY, "gui_light": "front",
}
