# Pipes: a long-stemmed Shire pipe (one-piece orange wood, gentle rising stem, no rune) and a classic bent
# cherrywood pipe (deep red bowl and shank, black stem). Models <id> (unlit) and <id>_lit (glowing bowl).
# Exec'd from make_pack.py (shares Image, ImageDraw, np, TEX, MODELS).
# Both are built in profile in the X-Y plane: bowl on the left, stem running right to the mouthpiece (+X).
PIPE_PX = 8                       # 128 px atlas = 16 uv units


def pipe_grain(w, h, base, dark, light, seed, streaks=7.0):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    warp = np.sin(xx / 9 + rng.uniform(0, 6)) * 3 + np.sin(xx / 3.7) * 0.6
    t = (yy + warp) / streaks
    k = (0.5 + 0.5 * np.sin(t * 2.2 + np.sin(t) * 1.5))[..., None]
    arr = np.array(dark, float) * (1 - k) * 0.35 + np.array(base, float) * (0.65 + 0.35 * k)
    arr += rng.normal(0, 4, (h, w))[..., None]
    # polished highlight band
    hl = np.exp(-((yy / h - 0.28) ** 2) / 0.006)[..., None]
    arr = arr * (1 - hl * 0.35) + np.array(light, float) * hl * 0.35
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")


def pipe_top(rim, inside, ember=False, seed=3):
    """Looking down into the bowl: wood rim around dark tobacco (or a glowing ember)."""
    n = 32
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (n, n), rim + (255,))
    d = ImageDraw.Draw(im)
    d.ellipse((5, 5, n - 6, n - 6), fill=(30, 18, 12, 255))
    for _ in range(60):
        x, y = rng.integers(8, n - 8, 2)
        if ember:
            c = [(255, 200, 80), (255, 120, 24), (200, 50, 14), (90, 30, 14)][rng.integers(0, 4)]
        else:
            c = [(70, 44, 24), (96, 62, 32), (52, 32, 18)][rng.integers(0, 3)]
        d.rectangle((x, y, x + 1, y + 1), fill=c + (255,))
    if inside:
        d.ellipse((4, 4, n - 5, n - 5), outline=inside + (255,), width=1)
    return im


def pipe_atlas(name, wood, wood_dark, wood_light, stem, stem_dark, stem_light, ring, seed):
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    im.paste(pipe_grain(64, 64, wood, wood_dark, wood_light, seed), (0, 0))                  # wood   [0,0,8,8]
    im.paste(pipe_grain(32, 64, stem, stem_dark, stem_light, seed + 1, streaks=11), (64, 0))  # stem   [8,0,12,8]
    im.paste(Image.new("RGBA", (16, 64), ring + (255,)), (96, 0))                             # ring   [12,0,14,8]
    im.paste(pipe_top(wood_dark, wood_light, ember=False, seed=seed), (0, 64))                # top    [0,8,4,12]
    im.paste(pipe_top(wood_dark, wood_light, ember=True, seed=seed), (32, 64))                # ember  [4,8,8,12]
    im.paste(pipe_grain(32, 32, wood_dark, (20, 10, 6), wood, seed + 2), (64, 64))            # under  [8,8,12,12]
    im.save(TEX / f"{name}.png")


PIPE_UV = {"wood": [0, 0, 8, 8], "stem": [8, 0, 12, 8], "ring": [12, 0, 14, 8], "top": [0, 8, 4, 12],
           "ember": [4, 8, 8, 12], "under": [8, 8, 12, 12]}


def pbox(x0, y0, x1, y1, w, mat, top=None, bottom="under", z=8.0):
    faces = {f: {"uv": PIPE_UV[mat], "texture": "#p"} for f in ("north", "south", "east", "west")}
    if top:
        faces["up"] = {"uv": PIPE_UV[top], "texture": "#p"}
    if bottom:
        faces["down"] = {"uv": PIPE_UV[bottom], "texture": "#p"}
    return {"from": [round(x0, 4), round(y0, 4), round(z - w / 2, 4)], "to": [round(x1, 4), round(y1, 4), round(z + w / 2, 4)],
            "faces": faces}


def bowl(cx, layers, top_mat):
    """Round-ish bowl from stacked square layers: (y0, y1, width)."""
    # each layer is two crossed boxes (w x 0.7w and 0.7w x w), giving an eight-sided, rounder cross-section
    els = []
    for i, (y0, y1, w) in enumerate(layers):
        last = i == len(layers) - 1
        n = w * 0.7
        a = pbox(cx - w / 2, y0, cx + w / 2, y1, n, "wood", top=top_mat if last else "wood", bottom="under" if i == 0 else None)
        b = pbox(cx - n / 2, y0, cx + n / 2, y1 - (0.02 if last else 0), w, "wood", top=None if last else "wood",
                 bottom="under" if i == 0 else None)
        if last:   # the rim: the narrow box's top is hidden under the main one
            b["faces"]["up"] = {"uv": PIPE_UV["wood"], "texture": "#p"}
        els += [a, b]
    return els


def path(x, y, segs, z=8.0):
    """A stem as a chain of straight pieces. segs: (length, angle, thickness, material). Angles in 22.5 steps."""
    import math
    els = []
    for length, ang, t, mat in segs:
        e = {"from": [round(x - t / 2, 4), round(y - t / 2, 4), round(z - t / 2, 4)],
             "to": [round(x + length, 4), round(y + t / 2, 4), round(z + t / 2, 4)],
             "faces": {f: {"uv": PIPE_UV[mat], "texture": "#p"} for f in ("north", "south", "up", "down", "east")}}
        if ang:
            e["rotation"] = {"angle": ang, "axis": "z", "origin": [round(x, 4), round(y, 4), z]}
        els.append(e)
        x += length * math.cos(math.radians(ang))
        y += length * math.sin(math.radians(ang))
    return els


# ---- textures
pipe_atlas("shire_pipe", (214, 112, 42), (150, 66, 20), (255, 196, 130), (222, 120, 48), (160, 74, 24), (255, 200, 140),
           (190, 92, 30), seed=31)
pipe_atlas("cherry_pipe", (132, 26, 30), (70, 10, 14), (220, 110, 110), (22, 20, 22), (8, 8, 10), (120, 120, 126),
           (60, 14, 16), seed=41)

# ---- Shire pipe: small apple bowl, a short ringed shank and a long stem that rises gently to the mouthpiece
SHIRE_BOWL = [(3.9, 4.3, 1.5), (4.3, 4.9, 2.4), (4.9, 6.9, 3.0), (6.9, 7.6, 2.9), (7.6, 8.0, 2.7)]
SHIRE_STEM = [(1.3, 0, 1.05, "wood"), (0.35, 0, 1.25, "ring"), (1.6, 0, 0.8, "stem"), (5.5, 22.5, 0.75, "stem"),
              (6.0, 22.5, 0.7, "stem"), (2.6, 45, 0.65, "stem"), (0.6, 45, 0.78, "stem")]

# ---- Cherrywood pipe: fuller bowl, red bent shank, black stem curving up to a flattened lip
CHERRY_BOWL = [(2.8, 3.3, 2.2), (3.3, 4.0, 3.4), (4.0, 7.4, 4.2), (7.4, 8.2, 4.1), (8.2, 8.6, 3.9)]
CHERRY_STEM = [(2.4, 22.5, 1.7, "wood"), (2.2, 22.5, 1.15, "stem"), (2.6, 0, 1.0, "stem"), (1.6, 0, 0.9, "stem"),
               (0.6, 22.5, 1.15, "stem")]

PIPE_DISPLAY = {
    "gui": {"rotation": [12, -20, 0], "translation": [0.5, -0.5, 0], "scale": [0.72, 0.72, 0.72]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": [0.45, 0.45, 0.45]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [0.8, 0.8, 0.8]},
    # held by the bowl, stem back toward the face (the spyglass pose raises it to the mouth while puffing)
    "thirdperson_righthand": {"rotation": [0, -90, 20], "translation": [0, 1.5, 1], "scale": [0.55, 0.55, 0.55]},
    "thirdperson_lefthand": {"rotation": [0, 90, -20], "translation": [0, 1.5, 1], "scale": [0.55, 0.55, 0.55]},
    "firstperson_righthand": {"rotation": [0, -90, 15], "translation": [1.13, 2.6, 1.13], "scale": [0.6, 0.6, 0.6]},
    "firstperson_lefthand": {"rotation": [0, 90, -15], "translation": [1.13, 2.6, 1.13], "scale": [0.6, 0.6, 0.6]},
    "head": {"rotation": [0, 0, 0], "translation": [0, 10, 0], "scale": [1, 1, 1]},
}

for pid, bowl_layers, cx, stem_start, stem, gui in (
        ("shire_pipe", SHIRE_BOWL, 2.6, (4.0, 5.0), SHIRE_STEM, {"rotation": [12, -20, 0], "translation": [0.5, -0.5, 0], "scale": [0.72] * 3}),
        ("cherry_pipe", CHERRY_BOWL, 3.0, (4.6, 4.5), CHERRY_STEM, {"rotation": [12, -20, 0], "translation": [-0.5, -0.5, 0], "scale": [1.0] * 3})):
    for lit in (False, True):
        els = bowl(cx, bowl_layers, "ember" if lit else "top") + path(stem_start[0], stem_start[1], stem)
        MODELS[pid + ("_lit" if lit else "")] = {
            "texture_size": [128, 128],
            "textures": {"p": f"sponktrinkets:item/{pid}", "particle": f"sponktrinkets:item/{pid}"},
            "elements": els, "display": {**PIPE_DISPLAY, "gui": gui}, "gui_light": "front"}
