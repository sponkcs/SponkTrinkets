# The five mythic flip lighters: unique case art and coloured flames. Particles live in the plugin
# (TrinketItems.LighterVariant). Exec'd from make_pack.py (shares its namespace: make_lighter_atlas,
# make_flame, LIGHTER_FINISHES, LIGHTER_FLAME, TEX, BW/BH/BD/LH).
import math
import random as _random
import zlib as _zlib
from PIL import ImageFilter

# atlas regions on the 128x128 lighter texture (x, y, w, h)
R_BODY, R_BODY_SIDE = (0, 0, BW, BH), (32, 0, BD, BH)
R_LID, R_LID_SIDE = (0, 40, BW, LH), (32, 40, BD, LH)
CASE_REGIONS = [R_BODY, R_BODY_SIDE, R_LID, R_LID_SIDE]


def _noise(w, h, seed, blur=2.0):
    """Smooth 0..1 cloud noise."""
    rng = np.random.default_rng(seed)
    im = Image.fromarray((rng.random((h, w)) * 255).astype(np.uint8)).resize((w * 4, h * 4), Image.BICUBIC)
    im = im.filter(ImageFilter.GaussianBlur(blur * 4)).resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    return (a - a.min()) / max(1e-6, a.max() - a.min())


def _keep_edges(region_img, original):
    """Put the 1px bevel edge from the plain atlas back on top of the painted region."""
    r, o = np.asarray(region_img).copy(), np.asarray(original)
    r[0, :], r[-1, :], r[:, 0], r[:, -1] = o[0, :], o[-1, :], o[:, 0], o[:, -1]
    return Image.fromarray(r)


def _emblem(draw_fn, w, h):
    """Draw an emblem at 4x on transparent and shrink it to the region size."""
    big = Image.new("RGBA", (w * 4, h * 4), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(big), w * 4, h * 4)
    return big.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- painters: (w, h, seed) -> RGB array
def paint_inferno(w, h, seed):
    y, x = np.mgrid[0:h, 0:w]
    arr = np.zeros((h, w, 3)) + np.array([26, 16, 20], float)
    # dragon scales: offset rows of arcs
    sx = (x + (y // 3 % 2) * 2) % 4
    edge = (y % 3 == 0) & (sx != 0) | (sx == 0) & (y % 3 == 1)
    arr[edge] = [12, 6, 8]
    arr[(y % 3 == 1) & (sx == 2)] = [44, 26, 28]                     # scale highlights
    # glowing cracks: random walks
    rnd = _random.Random(seed)
    for _ in range(max(2, w * h // 160)):
        cx, cy = rnd.randrange(w), rnd.randrange(h)
        for _s in range(rnd.randint(6, 14)):
            if 0 <= cx < w and 0 <= cy < h:
                arr[cy, cx] = [255, 96, 24]
                for nx, ny in ((cx + 1, cy), (cx - 1, cy)):
                    if 0 <= nx < w and arr[cy, nx][0] < 100:
                        arr[cy, nx] = [150, 30, 10]
            cx += rnd.choice((-1, 0, 1)); cy += rnd.choice((0, 1, 1))
    return arr


def paint_frost(w, h, seed):
    y, x = np.mgrid[0:h, 0:w]
    t = (x / max(1, w - 1) * 0.4 + y / max(1, h - 1) * 0.6)
    arr = np.array([150, 205, 236], float) * (1 - t[..., None]) + np.array([226, 246, 255], float) * t[..., None]
    n = _noise(w, h, seed, 1.2)
    arr += (n[..., None] - 0.5) * 30
    rng = np.random.default_rng(seed)
    sparkle = rng.random((h, w)) > 0.96
    arr[sparkle] = [255, 255, 255]
    streak = ((x + y) % 9 == 0)
    arr[streak] = arr[streak] * 0.6 + np.array([255, 255, 255]) * 0.4
    return arr


def paint_void(w, h, seed):
    n1, n2 = _noise(w, h, seed, 1.5), _noise(w, h, seed + 7, 2.5)
    arr = np.array([12, 6, 22], float) + n1[..., None] * np.array([110, 30, 150]) * 0.9 \
        + (n2[..., None] ** 2) * np.array([60, 20, 120])
    rng = np.random.default_rng(seed)
    stars = rng.random((h, w))
    arr[stars > 0.965] = [255, 255, 255]
    arr[(stars > 0.94) & (stars <= 0.965)] = [255, 150, 230]
    return arr


def paint_soul(w, h, seed):
    y, x = np.mgrid[0:h, 0:w]
    n = _noise(w, h, seed, 1.8)
    arr = np.array([16, 34, 38], float) + n[..., None] * np.array([10, 40, 46])
    wisps = (np.sin(x * 0.9 + y * 0.35 + n * 6) > 0.975)
    arr[wisps] = [60, 200, 210]
    return arr


def paint_storm(w, h, seed):
    rng = _random.Random(seed)
    cols = [rng.randint(-8, 8) for _ in range(w)]
    arr = np.zeros((h, w, 3))
    for xi in range(w):
        arr[:, xi] = np.array([62, 66, 76]) + cols[xi]
    y, x = np.mgrid[0:h, 0:w]
    arr[(y % 8 == 0)] += 10                                                    # panel lines
    return arr


# ---------------------------------------------------------------- emblems for the body front
def em_eye(d, W, H):          # dragon eye
    cx, cy = W / 2, H / 2
    d.ellipse((cx - W * 0.24, cy - H * 0.16, cx + W * 0.24, cy + H * 0.16), fill=(255, 160, 40, 255))
    d.ellipse((cx - W * 0.18, cy - H * 0.12, cx + W * 0.18, cy + H * 0.12), fill=(255, 90, 20, 255))
    d.ellipse((cx - W * 0.04, cy - H * 0.13, cx + W * 0.04, cy + H * 0.13), fill=(10, 0, 0, 255))


def em_snowflake(d, W, H):
    cx, cy, r = W / 2, H / 2, W * 0.3
    for k in range(6):
        a = math.pi / 3 * k + math.pi / 2
        ex, ey = cx + r * math.cos(a), cy - r * math.sin(a)
        d.line((cx, cy, ex, ey), fill=(255, 255, 255, 255), width=int(W * 0.05))
        for off in (0.55, 0.8):
            bx, by = cx + r * off * math.cos(a), cy - r * off * math.sin(a)
            for da in (0.6, -0.6):
                d.line((bx, by, bx + r * 0.22 * math.cos(a + da), by - r * 0.22 * math.sin(a + da)),
                       fill=(255, 255, 255, 255), width=int(W * 0.035))


def em_void(d, W, H):         # glowing ring around a black hole
    cx, cy, r = W / 2, H / 2, W * 0.26
    d.ellipse((cx - r * 1.25, cy - r * 1.25, cx + r * 1.25, cy + r * 1.25), fill=(170, 70, 255, 110))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(220, 140, 255, 255))
    d.ellipse((cx - r * 0.74, cy - r * 0.74, cx + r * 0.74, cy + r * 0.74), fill=(0, 0, 0, 255))


def em_soul(d, W, H):         # soul flame
    cx = W / 2
    d.polygon([(cx, H * 0.18), (cx + W * 0.2, H * 0.52), (cx + W * 0.16, H * 0.72), (cx, H * 0.8),
               (cx - W * 0.16, H * 0.72), (cx - W * 0.2, H * 0.52)], fill=(70, 220, 230, 255))
    d.polygon([(cx, H * 0.38), (cx + W * 0.1, H * 0.58), (cx, H * 0.74), (cx - W * 0.1, H * 0.58)],
              fill=(210, 255, 255, 255))


def em_bolt(d, W, H):         # lightning bolt
    d.polygon([(W * 0.58, H * 0.12), (W * 0.30, H * 0.54), (W * 0.48, H * 0.54), (W * 0.40, H * 0.88),
               (W * 0.72, H * 0.42), (W * 0.53, H * 0.42), (W * 0.66, H * 0.12)], fill=(250, 196, 40, 255))


# name -> base atlas colours (case, edge hi, edge lo, plate, lid inside), painter, emblem, flame colours
MYTHICS = {
    "flip_lighter_inferno": (((26, 16, 20), (214, 150, 60), (90, 30, 10), (40, 22, 22), (30, 10, 8)),
                             paint_inferno, em_eye, ((190, 18, 8), (255, 70, 20), (255, 176, 96), (110, 0, 0))),
    "flip_lighter_frostbite": (((190, 228, 246), (255, 255, 255), (110, 160, 200), (200, 232, 248), (120, 170, 210)),
                               paint_frost, em_snowflake, ((110, 196, 255), (186, 236, 255), (255, 255, 255), (50, 110, 255))),
    "flip_lighter_voidheart": (((20, 8, 34), (190, 120, 255), (40, 10, 70), (34, 14, 56), (14, 4, 24)),
                               paint_void, em_void, ((130, 30, 220), (200, 90, 255), (250, 214, 255), (50, 0, 110))),
    "flip_lighter_soulfire": (((18, 36, 40), (90, 220, 230), (10, 60, 70), (28, 52, 56), (10, 24, 28)),
                              paint_soul, em_soul, ((20, 170, 196), (86, 228, 240), (214, 255, 255), (16, 70, 120))),
    "flip_lighter_stormcaller": (((62, 66, 76), (250, 200, 60), (30, 32, 38), (80, 84, 94), (34, 36, 42)),
                                 paint_storm, em_bolt, ((255, 236, 110), (255, 252, 196), (255, 255, 255), (130, 170, 255))),
}

for name, (base, painter, emblem, flame_cols) in MYTHICS.items():
    make_lighter_atlas(name, *base)
    atlas = Image.open(TEX / f"{name}.png").convert("RGBA")
    for i, (rx, ry, rw, rh) in enumerate(CASE_REGIONS):
        original = atlas.crop((rx, ry, rx + rw, ry + rh)).convert("RGB")
        painted = Image.fromarray(np.clip(painter(rw, rh, _zlib.crc32(name.encode()) % 1000 + i * 31), 0, 255).astype(np.uint8))
        if (rx, ry) == R_BODY[:2]:
            em = _emblem(emblem, rw, rh)
            painted = painted.convert("RGBA")
            painted.alpha_composite(em)
            painted = painted.convert("RGB")
        atlas.paste(_keep_edges(painted, original), (rx, ry))
    atlas.save(TEX / f"{name}.png")
    flame_name = name.replace("flip_lighter_", "flip_lighter_flame_")
    make_flame(flame_name, *flame_cols)
    LIGHTER_FINISHES[name] = base
    LIGHTER_FLAME[name] = flame_name
