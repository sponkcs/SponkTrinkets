"""Tiny software renderer for Minecraft Java item models (cuboid elements), for mockups."""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SHADE = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6}
NORMAL = {"up": (0, 1, 0), "down": (0, -1, 0), "north": (0, 0, -1), "south": (0, 0, 1),
          "east": (1, 0, 0), "west": (-1, 0, 0)}


def corners(face, f, t):
    fx, fy, fz = f
    tx, ty, tz = t
    return {
        "north": [(tx, ty, fz), (fx, ty, fz), (fx, fy, fz), (tx, fy, fz)],
        "south": [(fx, ty, tz), (tx, ty, tz), (tx, fy, tz), (fx, fy, tz)],
        "west": [(fx, ty, fz), (fx, ty, tz), (fx, fy, tz), (fx, fy, fz)],
        "east": [(tx, ty, tz), (tx, ty, fz), (tx, fy, fz), (tx, fy, tz)],
        "up": [(fx, ty, fz), (tx, ty, fz), (tx, ty, tz), (fx, ty, tz)],
        "down": [(fx, fy, tz), (tx, fy, tz), (tx, fy, fz), (fx, fy, fz)],
    }[face]


def rot_matrix(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def euler(rx, ry, rz):
    # Minecraft display rotation: quaternion X * Y * Z (applied Z first to the vertex)
    return rot_matrix("x", rx) @ rot_matrix("y", ry) @ rot_matrix("z", rz)


def perspective_coeffs(dst, src):
    """Coefficients for PIL PERSPECTIVE mapping output (dst) points -> input (src) points."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); B.append(v)
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def load_tex(rp, ref):
    ns, path = ref.split(":") if ":" in ref else ("minecraft", ref)
    f = Path(rp) / "assets" / ns / "textures" / f"{path}.png"
    if not f.exists() and ns == "minecraft":
        # vanilla textures come from the player's game, not this pack: previews use a stand-in drawn in tools/standins
        f = Path(__file__).resolve().parent / "standins" / f"{path}.png"
    img = Image.open(f).convert("RGBA")
    meta = f.with_name(f.name + ".mcmeta")
    if meta.exists():
        a = json.loads(meta.read_text()).get("animation", {})
        img = img.crop((0, 0, a.get("width", img.width), a.get("height", img.width)))
    return img


def render(rp, model_name, size=256, rotation=None, display="gui", unit=None, extra=(0, 0, 0)):
    """Render model to an RGBA image of `size` px, viewed from +Z (like the GUI)."""
    model = json.loads((Path(rp) / f"assets/sponktrinkets/models/item/{model_name}.json").read_text())
    while "parent" in model and model["parent"].startswith("sponktrinkets:"):
        parent = json.loads((Path(rp) / f"assets/sponktrinkets/models/item/{model['parent'].split('/')[-1]}.json").read_text())
        disp = {**parent.get("display", {}), **model.get("display", {})}
        model = {**parent, **{k: v for k, v in model.items() if k != "parent"}, "display": disp}
    tex_refs = model["textures"]
    texs = {k: load_tex(rp, v) for k, v in tex_refs.items()}
    disp = model.get("display", {}).get(display, {})
    rx, ry, rz = rotation if rotation is not None else disp.get("rotation", [0, 0, 0])
    sc = np.array(disp.get("scale", [1, 1, 1])) if rotation is None else np.ones(3)
    tr = np.array(disp.get("translation", [0, 0, 0])) if rotation is None else np.zeros(3)
    R = euler(rx, ry, rz) @ euler(*extra)
    unit = unit or size / 16.0
    ss = 3  # supersample
    W = size * ss
    canvas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    polys = []
    for el in model["elements"]:
        f, t = el["from"], el["to"]
        erot = el.get("rotation")
        for face, fd in el["faces"].items():
            pts = np.array(corners(face, f, t), float)
            n = np.array(NORMAL[face], float)
            if erot:
                M = rot_matrix(erot["axis"], erot["angle"])
                o = np.array(erot["origin"], float)
                pts = (pts - o) @ M.T + o
                n = M @ n
            pts = ((pts - 8) * sc) @ R.T + tr
            n = R @ n
            if n[2] <= 1e-6:
                continue
            scr = [((p[0] * unit + size / 2) * ss, (-p[1] * unit + size / 2) * ss) for p in pts]
            depth = pts[:, 2].mean()
            polys.append((depth, scr, face, fd, n, pts))
    polys.sort(key=lambda p: p[0])
    zbuf = np.full((W, W), -1e9)
    gy, gx = np.mgrid[0:W, 0:W].astype(float)
    for depth, scr, face, fd, n, pts in polys:
        tex = texs[fd["texture"].lstrip("#")]
        tw, th = tex.size
        u0, v0, u1, v1 = fd.get("uv", [0, 0, 16, 16])
        src = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        r = fd.get("rotation", 0) // 90
        src = src[r:] + src[:r]
        src = [(u / 16 * tw, v / 16 * th) for u, v in src]
        # light: brighter when facing the viewer, plus Minecraft's per-face shading
        light = 0.55 + 0.45 * float(n[2]) if face not in ("up",) else 0.75 + 0.25 * float(n[2])
        light = max(0.45, min(1.0, 0.5 * light + 0.5 * SHADE[face] + 0.15))
        coeffs = perspective_coeffs(scr, src)
        warped = tex.transform((W, W), Image.PERSPECTIVE, coeffs, Image.NEAREST)
        if light < 1:
            rgb = np.asarray(warped).astype(float)
            rgb[..., :3] *= light
            warped = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
        mask = Image.new("L", (W, W), 0)
        ImageDraw.Draw(mask).polygon(scr, fill=255)
        alpha = np.minimum(np.asarray(mask), np.asarray(warped)[..., 3])
        # per-pixel depth from the face plane (z as a linear function of screen x, y)
        A = np.array([[scr[i][0], scr[i][1], 1.0] for i in range(3)])
        try:
            a, b, c = np.linalg.solve(A, pts[:3, 2])
            z = a * gx + b * gy + c
        except np.linalg.LinAlgError:
            z = np.full((W, W), depth)
        vis = (alpha > 0) & (z >= zbuf - 1e-3)
        zbuf = np.where(vis & (alpha > 128), z, zbuf)
        alpha = np.where(vis, alpha, 0)
        canvas.paste(warped, (0, 0), Image.fromarray(alpha.astype(np.uint8)))
    return canvas.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    import sys
    rp, name, out = sys.argv[1:4]
    render(rp, name, 512).save(out)
