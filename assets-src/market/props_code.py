"""Gleora market kit — CODE shop props (vintage electronics & parts).

Run headless (see CONTRACT.md):

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_code.py [-- only=crt_monitor,keyboard noprev]

Output: src/assets/market/props_code.glb + .json, assets-src/market/blend/props_code.blend,
previews in assets-src/market/previews/props_code*.png.

Everything here is CODE-only (helpers, texture presets, builders). market_core.py is imported unchanged;
two extra texture presets are registered at runtime into market_core.PRESETS (no file change).
All objects are generic and unbranded; any text in textures is generic words / numbers only.
"""
import sys, math, random, json
from pathlib import Path
from contextlib import contextmanager
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

KIT = "props_code"
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OPT = dict((a.split("=", 1) + ["1"])[:2] for a in ARGV)
ONLY = set(OPT["only"].split(",")) if "only" in OPT else None
PI = math.pi

# ============================================================== tiny bitmap font (5x7, generic glyphs)
FONT = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": ".###.|#....|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|....#|.###.",
    ">": ".#...|..#..|...#.|....#|...#.|..#..|.#...", "<": "...#.|..#..|.#...|#....|.#...|..#..|...#.",
    "_": ".....|.....|.....|.....|.....|.....|#####", ".": ".....|.....|.....|.....|.....|.##..|.##..",
    ":": ".....|.##..|.##..|.....|.##..|.##..|.....", "/": "....#|...#.|...#.|..#..|.#...|.#...|#....",
    "\\": "#....|.#...|.#...|..#..|...#.|...#.|....#", "-": ".....|.....|.....|#####|.....|.....|.....",
    "=": ".....|.....|#####|.....|#####|.....|.....", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "*": ".....|#.#.#|.###.|#####|.###.|#.#.#|.....", "?": ".###.|#...#|....#|...#.|..#..|.....|..#..",
    "[": ".###.|.#...|.#...|.#...|.#...|.#...|.###.", "]": ".###.|...#.|...#.|...#.|...#.|...#.|.###.",
    ",": ".....|.....|.....|.....|.##..|..#..|.#...", ";": ".....|.##..|.##..|.....|.##..|..#..|.#...",
    "'": "..#..|..#..|.....|.....|.....|.....|.....", "`": ".#...|..#..|.....|.....|.....|.....|.....",
    "↑": "..#..|.###.|#.#.#|..#..|..#..|..#..|..#..", "↓": "..#..|..#..|..#..|..#..|#.#.#|.###.|..#..",
    "←": ".....|..#..|.#...|#####|.#...|..#..|.....", "→": ".....|..#..|...#.|#####|...#.|..#..|.....",
    "#": "#####|#####|#####|#####|#####|#####|#####", " ": ".....|.....|.....|.....|.....|.....|.....",
    "%": "##..#|##..#|...#.|..#..|.#...|#..##|#..##",
}


def text_mask(h, w, text, x, y, s, slant=0., rng=None, jit=0, gap=1):
    msk = np.zeros((h, w))
    cx = x
    for ch in text:
        g = FONT.get(ch, FONT.get(ch.upper()))
        if g is None:
            cx += (5 + gap) * s
            continue
        ox = oy = 0
        if rng is not None and jit:
            ox, oy = int(rng.integers(-jit, jit + 1)), int(rng.integers(-jit, jit + 1))
        for r, row in enumerate(g.split("|")):
            sh = int(round((6 - r) * slant * s))
            for c, b in enumerate(row):
                if b == "#":
                    y0 = int(y + oy + r * s); x0 = int(cx + ox + c * s + sh)
                    if y0 + s <= 0 or x0 + s <= 0:
                        continue
                    msk[max(y0, 0):y0 + s, max(x0, 0):x0 + s] = 1
        cx += (5 + gap) * s
    return msk


def text_w(text, s, gap=1):
    return len(text) * (5 + gap) * s - gap * s


def blur(a, k=1):
    out = a.astype(np.float64).copy()
    for _ in range(k):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5
    return out


def paint(img, msk, col, a=1.):
    t = np.clip(msk * a, 0, 1)[..., None]
    img[:] = img * (1 - t) + np.array(col)[None, None, :] * t


# ============================================================== extra texture presets (registered at runtime)
@m.preset
def aged_beige(n, rng, color=(.80, .74, .60)):
    """Yellowed office-beige ABS: UV yellowing, grime blotches, dark specks, scuffs."""
    yellow = m.fbm(n, 2, rng, 4)
    blot = m._smooth(m.fbm(n, 5, rng, 5), .56, .80)
    fine = m.fbm(n, 48, rng, 2)
    speck = np.clip(blur((rng.random((n, n)) > .9991).astype(float), 1) * 2.2, 0, 1)
    sc = np.clip(blur(m._scratches(n, rng, 18), 1) * 1.5, 0, 1)
    drip = m._smooth(m.fbm(n, 3, rng, 4, sx=4, sy=.25), .55, .8)
    alb = m._col(color) * (.93 + .1 * fine[..., None])
    alb = alb * (1 - .10 * yellow[..., None])
    alb[..., 2] *= (1 - .16 * yellow)
    alb = m._mix(alb, m._col((.40, .33, .22)), .45 * blot)
    alb = m._mix(alb, m._col((.30, .26, .20)), .55 * speck)
    alb = m._mix(alb, alb * .82, sc * .45)
    alb = m._mix(alb, m._col((.45, .38, .27)), .18 * drip)
    rough = .52 + .16 * blot + .08 * fine - .10 * sc
    h = fine * .15 - sc * .3 - speck * .1
    return alb, rough, h


@m.preset
def worn_enamel(n, rng, color=(.82, .78, .63)):
    """Baked enamel on sheet steel: small chips with rust, rust freckles, grime streaks."""
    chip = m._smooth(m.fbm(n, 11, rng, 5), .705, .722)
    spots = m._smooth(m.fbm(n, 30, rng, 3), .70, .76) * m._smooth(m.fbm(n, 3, rng, 3), .5, .65)
    rustm = np.clip(chip + .8 * spots, 0, 1)
    rust = m._mix(m._col((.28, .12, .05)), m._col((.50, .25, .09)), m.fbm(n, 20, rng, 3))
    grime = m.fbm(n, 3, rng, 4)
    streak = m._smooth(m.fbm(n, 4, rng, 4, sx=4, sy=.2), .5, .8)
    fine = m.fbm(n, 60, rng, 2)
    alb = m._col(color) * (.95 + .08 * fine[..., None]) * (1 - .22 * grime[..., None])
    alb = m._mix(alb, alb * m._col((.78, .70, .58)), .45 * streak)
    alb = m._mix(alb, rust, .92 * rustm)
    return alb, .42 + .35 * rustm + .1 * grime, fine * .08 - chip * .5 + spots * .15


@m.preset
def clean_plastic(n, rng, color=(.5, .5, .5)):
    """Moulded plastic with light handling grime and fine scuffs."""
    grime = m._smooth(m.fbm(n, 6, rng, 5), .58, .85)
    fine = m.fbm(n, 60, rng, 2)
    sc = np.clip(blur(m._scratches(n, rng, 20), 1) * 1.5, 0, 1)
    alb = m._col(color) * (.95 + .08 * fine[..., None]) * (1 - .14 * grime[..., None])
    alb = m._mix(alb, alb * 1.25 + .03, sc * .35)
    return alb, .45 + .12 * grime + .1 * sc, fine * .1 - sc * .12


@m.preset
def brushed_alu(n, rng, color=(.62, .62, .60)):
    streak = m.fbm(n, 6, rng, 4, sx=.05, sy=12)
    grime = m._smooth(m.fbm(n, 4, rng, 4), .55, .8)
    sc = m._scratches(n, rng, 50)
    alb = m._col(color) * (.85 + .25 * streak[..., None]) * (1 - .35 * grime[..., None])
    return alb, .3 + .15 * streak + .3 * grime + .15 * sc, streak * .2 - sc * .2


# ============================================================== materials
_MATS = {}


def img_mat(name, alb, rough=.5, height=None, nstr=.5, metallic=0., emission=0., alpha=None):
    if name in _MATS:
        return _MATS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bs = nt.nodes.get("Principled BSDF")
    tag = name.replace(" ", "_")
    ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = m._save(f"{tag}_albedo", np.clip(alb, 0, 1))
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    if isinstance(rough, np.ndarray):
        ir = nt.nodes.new("ShaderNodeTexImage"); ir.image = m._save(f"{tag}_rough", np.clip(rough, .04, 1), True)
        nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    else:
        bs.inputs["Roughness"].default_value = rough
    if height is not None and nstr:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = m._save(f"{tag}_normal", m._normal_from_height(height, nstr), True, "JPEG")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    if emission:
        nt.links.new(ia.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emission
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        try:
            mat.surface_render_method = "BLENDED"
        except Exception:
            mat.blend_method = "BLEND"
    mat["tex"] = 1
    mat.diffuse_color = (*np.clip(np.asarray(alb).reshape(-1, 3).mean(0), 0, 1), 1)
    _MATS[name] = mat
    return mat


def P(name, kind, color=None, seed=1, size=256, normal=.5, metallic=0., alpha=None, rough_scale=1.):
    """Preset-driven PBR material. Normal maps saved as JPEG to keep the GLB small."""
    rng = np.random.default_rng(seed)
    fn = m.PRESETS[kind]
    alb, rough, h = fn(size, rng, color) if color is not None else fn(size, rng)
    return img_mat(name, alb, np.clip(rough * rough_scale, .04, 1), h if normal else None, normal, metallic, alpha=alpha)


def F(name, color, rough=.5, metallic=0., alpha=None, emission=None):
    if name not in _MATS:
        _MATS[name] = m.flat(name, color, metallic, rough, alpha, emission)
    return _MATS[name]


class _M(dict):
    __getattr__ = dict.__getitem__


M = _M()


# ---------------------------------------------------------------- generated images
def crt_screen_img(W=512, H=384):
    rng = np.random.default_rng(5)
    yy = np.linspace(-1, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None, :]
    vig = np.clip(1 - .5 * (xx ** 2 + yy ** 2), 0, 1)
    img = np.ones((H, W, 3)) * np.array((.010, .026, .016))[None, None, :] * (.5 + .7 * vig[..., None])
    msk = np.zeros((H, W))
    lines = [("READY.", 136), ("> _", 168)]
    for t, y in lines:
        msk = np.maximum(msk, text_mask(H, W, t, 38, y, 3))
    msk[168:189, 38 + text_w("> ", 3) + 3: 38 + text_w("> ", 3) + 18] = 1  # block cursor
    msk *= .8
    ghost = text_mask(H, W, "PRESS ANY KEY", 120, 300, 4)
    glow = blur(msk, 3) * .45 + msk
    phos = np.array((.30, .95, .42))
    img = img + glow[..., None] * phos[None, None, :] * (.55 + .45 * vig[..., None]) + blur(ghost, 2)[..., None] * phos * .05
    img *= (1 - .22 * ((np.arange(H) % 3) == 0))[:, None, None]
    haze = m.fbm(max(H, W), 4, rng, 4)[:H, :W]
    img += .025 * m._smooth(haze, .5, .8)[..., None]
    rough = .07 + .3 * m._smooth(m.fbm(max(H, W), 5, rng, 4)[:H, :W], .5, .85)
    return np.clip(img, 0, 1), rough


def lcd_img():
    c = [np.array(x) for x in ((.60, .66, .46), (.44, .52, .35), (.27, .35, .24), (.12, .17, .12))]
    H, W = 144, 160
    idx = np.zeros((H, W), int)
    xs = np.arange(W)
    hill = (100 - 14 * np.sin(xs / 19.) - 6 * np.sin(xs / 7.)).astype(int)
    for x in range(W):
        idx[hill[x]:, x] = 1
    idx[120:, :] = 2
    for x in range(0, W, 8):
        idx[120:, x] = 3
    for y in range(120, H, 8):
        idx[y, :] = 3
    for bx in (56, 64, 72, 104):  # floating blocks
        idx[80:88, bx:bx + 8] = 2; idx[80, bx:bx + 8] = 3; idx[80:88, bx] = 3
    for cx, cy in ((20, 26), (98, 18)):  # clouds
        for dx in range(-10, 11):
            for dy in range(-4, 5):
                if (dx / 10.) ** 2 + (dy / 4.) ** 2 < 1:
                    idx[cy + dy, cx + dx] = 1
    sprite = ["..3333..", ".333333.", ".3.33.3.", ".333333.", "..3333..", ".223322.", "2222222.", "2.2222.2",
              "..3..3..", ".33..33."]
    for r, row in enumerate(sprite):
        for k, ch in enumerate(row):
            if ch != ".":
                idx[106 + r + 4, 34 + k] = int(ch)
    for cx in (60, 68, 108):  # coins
        for dy in range(-3, 4):
            for dx in range(-2, 3):
                if (dx / 2.5) ** 2 + (dy / 3.5) ** 2 < 1:
                    idx[72 + dy, cx + dx] = 2
    tm = text_mask(H, W, "0350", 6, 4, 1) + text_mask(H, W, "X02", 130, 4, 1)
    idx[tm > 0] = 3
    img = np.zeros((H, W, 3))
    for i in range(4):
        img[idx == i] = c[i]
    img = np.repeat(np.repeat(img, 2, 0), 2, 1)
    img[::2, :, :] *= .93
    img[:, ::2, :] *= .95
    return img


def vu_img(W=256, H=128):
    img = np.ones((H, W, 3)) * np.array((.95, .76, .42))[None, None, :]
    yy, xx = np.mgrid[0:H, 0:W]
    img *= (1 - .25 * ((yy / H) ** 2))[..., None]
    cx, cy, R = W / 2, H * 1.25, H * 1.05
    d = np.hypot(xx - cx, yy - cy); a = np.degrees(np.arctan2(xx - cx, cy - yy))
    arc = (np.abs(d - R) < 1.3) & (np.abs(a) < 42)
    red = (np.abs(d - R) < 4) & (a > 18) & (a < 42)
    msk = arc.astype(float)
    for t in range(-40, 42, 8):
        msk += ((np.abs(a - t) < .7) & (d > R - 2) & (d < R + 9)).astype(float)
    img[red] = (.72, .08, .05)
    paint(img, np.clip(msk, 0, 1), (.08, .06, .04))
    paint(img, text_mask(H, W, "VU", W // 2 - 11, H - 40, 2), (.1, .07, .05))
    na = math.radians(-14)
    t = np.clip(((xx - cx) * math.sin(na) + (cy - yy) * math.cos(na)), 0, R + 6)
    nd = np.abs((xx - cx) * math.cos(na) - (cy - yy) * math.sin(na))
    paint(img, ((nd < 1.2) & (t > R * .55) & (t < R + 6)).astype(float), (.05, .04, .03))
    return img


def counter_img():
    H, W = 32, 96
    img = np.ones((H, W, 3)) * .04
    for i, ch in enumerate("0274"):
        img[3:29, 4 + i * 23: 4 + i * 23 + 20] = .12
        paint(img, text_mask(H, W, ch, 7 + i * 23, 6, 3), (.92, .9, .84))
    return img


def perf_img(n=128, holes=8, metal=(.55, .55, .53), hole=(.015, .015, .015), r=.32, stagger=True):
    yy, xx = np.mgrid[0:n, 0:n] / (n / holes)
    if stagger:
        xx = xx + .5 * (np.floor(yy) % 2)
    fx = xx % 1 - .5; fy = yy % 1 - .5
    hm = m._smooth(r - np.hypot(fx, fy), -.03, .03)
    img = np.ones((n, n, 3)) * np.array(metal)[None, None, :]
    paint(img, hm, hole)
    return img, .45 + .5 * hm, -hm


def sticker_atlas(n=512):
    rng = np.random.default_rng(9)
    img = np.ones((n, n, 3))
    h = n // 2
    papers = [(.93, .91, .84), (.95, .82, .30), (.92, .91, .87), (.78, .79, .78)]
    for k, pc in enumerate(papers):
        r0, c0 = (k // 2) * h, (k % 2) * h
        cell = np.ones((h, h, 3)) * np.array(pc)[None, None, :]
        cell *= (.9 + .12 * m.fbm(h, 6, rng, 4))[..., None]
        if k == 0:
            b = np.zeros((h, h)); b[14:24, 14:-14] = 1; b[-24:-14, 14:-14] = 1; b[14:-14, 14:24] = 1; b[14:-14, -24:-14] = 1
            paint(cell, b, (.70, .10, .08))
            paint(cell, text_mask(h, h, "TESTED", 38, 60, 5), (.70, .10, .08))
            paint(cell, text_mask(h, h, "OK  12", 38, 130, 5, rng=rng, jit=1), (.10, .10, .22))
        elif k == 1:
            paint(cell, text_mask(h, h, "3500", 28, 70, 9, slant=.18, rng=rng, jit=2), (.08, .07, .06))
        elif k == 2:
            bars = np.zeros((h, h)); x = 30
            while x < h - 30:
                w = int(rng.integers(2, 7)); bars[40:150, x:x + w] = 1; x += w + int(rng.integers(2, 6))
            paint(cell, bars, (.06, .06, .06))
            paint(cell, text_mask(h, h, "NO. 0417", 40, 170, 4), (.06, .06, .06))
        else:
            paint(cell, text_mask(h, h, "AC 220V", 24, 40, 4), (.10, .10, .10))
            paint(cell, text_mask(h, h, "60HZ  45W", 24, 90, 4), (.10, .10, .10))
            paint(cell, text_mask(h, h, "NO 88-1204", 24, 140, 3), (.10, .10, .10))
            ln = np.zeros((h, h)); ln[200:203, 20:-20] = 1
            paint(cell, ln, (.1, .1, .1))
        stain = m._smooth(m.fbm(h, 3, rng, 4), .55, .8)
        cell = m._mix(cell, cell * np.array((.75, .62, .45)), stain * .6)
        img[r0:r0 + h, c0:c0 + h] = cell
    return img


def cassette_label_img(W=512, H=256):
    rng = np.random.default_rng(21)
    img = np.ones((H, W, 3)) * np.array((.93, .90, .82))[None, None, :]
    img *= (.92 + .1 * m.fbm(W, 8, rng, 3)[:H, :W])[..., None]
    img[0:26, :] = (.78, .22, .16)
    img[26:30, :] = (.95, .93, .88)
    for y in (100, 132):
        img[y:y + 2, 40:-20] = (.55, .62, .78)
    paint(img, text_mask(H, W, "DEMO_002", 92, 46, 6, slant=.22, rng=rng, jit=2), (.08, .10, .26))
    box = np.zeros((H, W)); box[40:96, 18:22] = 1; box[40:96, 66:70] = 1; box[40:44, 18:70] = 1; box[92:96, 18:70] = 1
    paint(img, box, (.15, .12, .12))
    paint(img, text_mask(H, W, "A", 31, 51, 5), (.15, .12, .12))
    paint(img, text_mask(H, W, "90", 440, 210, 4), (.15, .12, .12))
    stain = m._smooth(m.fbm(W, 3, rng, 4)[:H, :W], .6, .8)
    img = m._mix(img, img * np.array((.8, .7, .5)), stain * .5)
    return img


def cart_label_img():
    rng = np.random.default_rng(33)
    H, W = 104, 128
    img = np.zeros((H, W, 3))
    for y in range(H):
        t = y / H
        img[y] = np.array((.05, .04, .16)) * (1 - t) + np.array((.30, .10, .35)) * t
    st = rng.random((H, W)) > .985
    img[st] = (.9, .9, .8)
    yy, xx = np.mgrid[0:H, 0:W]
    pl = np.hypot(xx - 96, yy - 70) < 22
    img[pl] = (.85, .45, .15)
    img[pl & (np.abs(yy - 64) < 2)] = (.65, .30, .10)
    img[pl & (np.abs(yy - 76) < 3)] = (.95, .60, .25)
    ring = (np.abs(np.hypot((xx - 96) * .45, (yy - 70) * 1.6) - 13) < 1.2) & ~(pl & (yy < 70))
    img[ring] = (.95, .85, .55)
    ship = ["....C....", "...CCC...", "...CWC...", "..CCCCC..", ".CCRCRCC.", "CCCCCCCCC", "C.YY.YY.C", "...Y.Y..."]
    cols = {"C": (.75, .78, .85), "W": (.3, .8, .95), "R": (.85, .15, .12), "Y": (.98, .75, .15)}
    for r_, row in enumerate(ship):
        for k, ch in enumerate(row):
            if ch in cols:
                img[60 + r_, 30 + k] = cols[ch]
    for k in range(5):
        img[44 - k * 7: 47 - k * 7, 34] = (.98, .9, .3)
    img[0:22, :] = (.92, .88, .80)
    blocks = np.zeros((H, W))
    x = 10
    while x < W - 12:
        w = int(rng.integers(5, 10)); blocks[6:16, x:x + w] = 1; x += w + 3
    paint(img, blocks, (.75, .12, .10))
    img = np.repeat(np.repeat(img, 2, 0), 2, 1)
    fade = m.fbm(256, 4, rng, 4)[:H * 2, :W * 2]
    img = img * (.85 + .15 * fade[..., None]) + .04
    return np.clip(img, 0, 1)


def bin_label_img(W=256, H=96):
    rng = np.random.default_rng(41)
    img = np.ones((H, W, 3)) * np.array((.90, .87, .78))[None, None, :]
    paint(img, text_mask(H, W, "R 10K", 26, 22, 7, slant=.2, rng=rng, jit=2), (.10, .10, .12))
    return img


# ---------------------------------------------------------------- keyboard layout + keycap atlas
KB_U = .019
ROWOFF = [0, 1.5, 2.5, 3.5, 4.5, 5.5]
ROWH = [.0098, .0106, .0099, .0095, .0098, .0103]
DARK_KEYS = {"ESC", "BKSP", "TAB", "CAPS", "ENTER", "SHIFT", "CTRL", "ALT", "ENT", "NUM", "INS", "HOME", "PGUP",
             "DEL", "END", "PGDN", "PRT", "SCR", "PSE", "↑", "↓", "←", "→", "\\"}


def kb_layout():
    keys = []

    def row(r, items):
        for it in items:
            keys.append((it[0], it[1], r, it[2] if len(it) > 2 else 1, it[3] if len(it) > 3 else 1))
    row(0, [("ESC", 0)] + [(f"F{i + 1}", 2 + i) for i in range(4)] + [(f"F{i + 5}", 6.5 + i) for i in range(4)] +
        [(f"F{i + 9}", 11 + i) for i in range(4)] + [("PRT", 15.5), ("SCR", 16.5), ("PSE", 17.5)])
    row(1, [("`", 0)] + [(c, 1 + i) for i, c in enumerate("1234567890")] +
        [("-", 11), ("=", 12), ("BKSP", 13, 2), ("INS", 15.5), ("HOME", 16.5), ("PGUP", 17.5),
         ("NUM", 19), ("/", 20), ("*", 21), ("-", 22)])
    row(2, [("TAB", 0, 1.5)] + [(c, 1.5 + i) for i, c in enumerate("QWERTYUIOP")] +
        [("[", 11.5), ("]", 12.5), ("\\", 13.5, 1.5), ("DEL", 15.5), ("END", 16.5), ("PGDN", 17.5),
         ("7", 19), ("8", 20), ("9", 21), ("+", 22, 1, 2)])
    row(3, [("CAPS", 0, 1.75)] + [(c, 1.75 + i) for i, c in enumerate("ASDFGHJKL")] +
        [(";", 10.75), ("'", 11.75), ("ENTER", 12.75, 2.25), ("4", 19), ("5", 20), ("6", 21)])
    row(4, [("SHIFT", 0, 2.25)] + [(c, 2.25 + i) for i, c in enumerate("ZXCVBNM")] +
        [(",", 9.25), (".", 10.25), ("/", 11.25), ("SHIFT", 12.25, 2.75), ("↑", 16.5),
         ("1", 19), ("2", 20), ("3", 21), ("ENT", 22, 1, 2)])
    row(5, [("CTRL", 0, 1.5), ("ALT", 2.5, 1.5), (" ", 4, 7), ("ALT", 11, 1.5), ("CTRL", 13.5, 1.5),
            ("←", 15.5), ("↓", 16.5), ("→", 17.5), ("0", 19, 2), (".", 21)])
    return keys


def keycap_atlas(keys, n=1024, cell=64):
    rng = np.random.default_rng(13)
    img = np.ones((n, n, 3))
    rough = np.ones((n, n)) * .55
    height = np.zeros((n, n))
    light, dark = np.array((.80, .76, .63)), np.array((.60, .57, .49))
    grime = m.fbm(n, 6, rng, 4)
    regions = []
    cx = cy = 0
    for (lab, xu, row, w, h) in keys:
        wc = max(1, int(round(w)))
        if cx + wc > n // cell:
            cx = 0; cy += 1
        x0, y0 = cx * cell, cy * cell
        x1, y1 = x0 + wc * cell, y0 + cell
        base = dark if lab in DARK_KEYS else light
        yy, xx = np.mgrid[y0:y1, x0:x1]
        ex = np.minimum(xx - x0, x1 - 1 - xx) / cell; ey = np.minimum(yy - y0, y1 - 1 - yy) / cell
        edge = np.clip(1 - np.minimum(ex, ey) * 6, 0, 1)
        tile = base[None, None, :] * (1 - .18 * edge[..., None]) * (1 - .25 * m._smooth(grime[y0:y1, x0:x1], .5, .8)[..., None])
        if lab not in DARK_KEYS:
            tile[..., 2] *= .97
        img[y0:y1, x0:x1] = tile
        used = lab.isalpha() and len(lab) == 1 or lab == " "
        rough[y0:y1, x0:x1] = (.30 if used else .52) + .2 * edge
        dx = (xx - (x0 + x1) / 2) / (x1 - x0); dy = (yy - (y0 + y1) / 2) / (y1 - y0)
        height[y0:y1, x0:x1] = -(dx ** 2 + dy ** 2) * .6
        if lab.strip():
            s = 3 if len(lab) <= 2 else 2
            msk = text_mask(cell, wc * cell, lab, 8, 8, s)
            sub = img[y0:y1, x0:x1]
            paint(sub, msk, (.18, .16, .14), .92)
        regions.append((x0, y0, x1, y1))
        cx += wc
    # plain side cells (last row)
    img[n - cell:, n - cell:] = light * .9
    img[n - cell:, n - 2 * cell:n - cell] = dark * .9
    return img, rough, height, regions


def uvr(px, n=1024, inset=2):
    x0, y0, x1, y1 = px
    return ((x0 + inset) / n, 1 - (y1 - inset) / n, (x1 - inset) / n, 1 - (y0 + inset) / n)


def build_materials():
    M.beige = P("code beige plastic", "aged_beige", (.80, .74, .60), seed=11, size=512, normal=.45)
    M.beige_light = P("code beige bezel", "aged_beige", (.85, .80, .67), seed=12, size=512, normal=.4)
    M.beige_grime = P("code beige grimy", "aged_beige", (.58, .53, .42), seed=13, size=256, normal=.35)
    M.white = P("code aged white", "aged_beige", (.88, .86, .80), seed=14, size=256, normal=.4)
    M.cream = P("code cream enamel", "worn_enamel", (.82, .78, .64), seed=15, size=512, normal=.6)
    M.black = P("code black plastic", "black_plastic", (.045, .044, .043), seed=16, size=256, normal=.4)
    M.black_metal = P("code black enamel", "worn_enamel", (.055, .055, .055), seed=26, size=256, normal=.5)
    M.purple = P("code smoke purple", "clean_plastic", (.46, .40, .58), seed=17, size=256, normal=.3, alpha=.70)
    M.clear = P("code clear plastic", "glass_dirty", (.82, .84, .86), seed=18, size=256, normal=0, alpha=.22)
    M.case_clear = P("code case plastic", "glass_dirty", (.85, .87, .88), seed=36, size=256, normal=0, alpha=.12)
    M.tape = F("code masking tape", (.74, .63, .38), .55)
    M.grey = P("code grey plastic", "clean_plastic", (.50, .50, .49), seed=19, size=256, normal=.4)
    M.speaker_grey = P("code speaker grey", "clean_plastic", (.33, .33, .32), seed=29, size=256, normal=.4)
    M.charcoal = P("code charcoal plastic", "clean_plastic", (.12, .12, .125), seed=20, size=256, normal=.3)
    M.alu = P("code brushed alu", "brushed_alu", (.66, .66, .64), metallic=1, seed=21, size=256, normal=.3)
    M.steel = P("code steel", "chrome", metallic=1, seed=22, size=256, normal=.3)
    M.rust = P("code rusty iron", "rust_iron", (.12, .11, .10), metallic=.5, seed=23, size=256, normal=.6)
    M.gold = P("code gold contact", "brass", (.82, .64, .26), metallic=1, seed=24, size=256, normal=.2)
    M.pcb = P("code pcb green", "pcb", (.05, .24, .10), seed=25, size=512, normal=.4)
    M.pcb_dark = P("code pcb dark", "pcb", (.03, .15, .07), seed=27, size=256, normal=.3)
    M.leather = P("code strap", "leatherette", (.05, .045, .04), seed=28, size=256, normal=.5)
    M.wood = P("code walnut", "wood", (.30, .18, .10), seed=30, size=256, normal=.4)
    M.grey_metal = P("code grey enamel", "worn_enamel", (.50, .52, .51), seed=31, size=256, normal=.5)
    M.blue = P("code bin blue", "clean_plastic", (.20, .33, .50), seed=32, size=256, normal=.3)
    M.rubber = P("code rubber", "rubber", seed=34, size=256, normal=.4)
    M.sponge = P("code sponge", "fabric", (.62, .47, .18), seed=35, size=256, normal=.6)
    # flats
    M.slot = F("code slot black", (.012, .011, .010), .85)
    M.chip = F("code chip epoxy", (.03, .03, .032), .45)
    M.cable = F("code cable black", (.022, .022, .022), .45)
    M.cable_grey = F("code cable grey", (.30, .30, .29), .5)
    M.red = F("code red plastic", (.55, .05, .04), .4)
    M.red_switch = F("code rocker red", (.75, .06, .04), .3)
    M.white_flat = F("code white part", (.82, .80, .74), .5)
    M.yellow = F("code plug yellow", (.85, .62, .05), .4)
    M.orange = F("code slider orange", (.85, .35, .08), .45)
    M.blue_cap = F("code capacitor sleeve", (.05, .08, .25), .4)
    M.tan = F("code resistor tan", (.72, .60, .42), .5)
    M.ceramic = F("code ceramic cap", (.70, .45, .15), .45)
    M.tape_brown = F("code tape brown", (.17, .09, .05), .35)
    M.felt = F("code felt pad", (.70, .65, .55), .95)
    M.copper = F("code iron tip", (.28, .17, .11), .4, 1.)
    M.disc = F("code disc silver", (.80, .80, .82), .12, 1.)
    M.paper_flat = F("code paper label", (.88, .86, .78), .85)
    M.residue = F("code sticker residue", (.42, .33, .20), .32)
    M.burn = F("code burn mark", (.10, .07, .05), .9)
    M.mica = F("code mica cover", (.45, .35, .22), .6)
    M.lens_glass = F("code lens glass", (.015, .02, .03), .05, .4)
    M.lens_cover = F("code screen cover", (.07, .07, .08), .18)
    M.purple_dark = F("code plum seam", (.18, .14, .22), .5)
    M.plum = F("code plum button", (.22, .10, .26), .35)
    M.rubber_grey = F("code rubber grey", (.33, .33, .35), .7)
    M.smoke = F("code smoked window", (.03, .03, .035), .08, alpha=.5)
    M.glass_clear = F("code glass tray", (.80, .85, .85), .05, alpha=.25)
    M.battery = F("code battery wrap", (.18, .25, .42), .4)
    M.jc = [F(f"code jcard {i}", c, .85) for i, c in enumerate(((.42, .10, .08), (.10, .16, .34), (.14, .28, .18), (.80, .74, .58)))]
    M.led_green = F("code led green", (.1, .9, .2), .3, emission=((.1, 1, .2), 4))
    M.led_red = F("code led red", (.9, .1, .05), .3, emission=((1, .1, .05), 4))
    M.led_off = F("code led off", (.06, .14, .07), .25)
    M.led_amber_off = F("code led amber off", (.20, .12, .03), .25)
    M.lamp_amber = F("code lamp amber", (.9, .55, .1), .3, emission=((1, .55, .1), 2))
    M.lamp_red = F("code lamp red", (.6, .05, .03), .2, emission=((1, .1, .05), 1.5))
    # images
    scr, scr_r = crt_screen_img()
    M.crt_screen = img_mat("code crt screen", scr, scr_r, None, 0, emission=2.0)
    M.lcd = img_mat("code lcd screen", lcd_img(), .32)
    M.vu = img_mat("code vu meter", vu_img(), .3, emission=1.2)
    M.counter = img_mat("code tape counter", counter_img(), .4)
    a, r_, h = perf_img(128, 8, (.50, .50, .48), (.012, .012, .012), .30)
    M.perf = img_mat("code perforated grille", a, r_, h, .4, metallic=.6)
    a, r_, h = perf_img(128, 16, (.30, .30, .29), (.02, .018, .016), .36)
    M.mw_window = img_mat("code oven window mesh", a, r_, h, .3, metallic=.5)
    a, r_, h = perf_img(64, 6, (.08, .08, .08), (.005, .005, .005), .28, stagger=False)
    M.perf_dark = img_mat("code mic grille", a, r_, h, .3)
    M.stickers = img_mat("code stickers", sticker_atlas(), .75)
    M.cass_label = img_mat("code cassette label", cassette_label_img(), .8)
    M.cart_label = img_mat("code cartridge label", cart_label_img(), .55)
    M.bin_label = img_mat("code bin label", bin_label_img(), .85)


# ============================================================== geometry helpers (CODE-only)
CUR = []
LATER = []
AX = {"Z": (0, 0, 0), "X": (0, PI / 2, 0), "Y": (PI / 2, 0, 0)}
FACES = {"-Y": ((1, 0, 0), (0, 0, 1), (0, -1, 0)), "+Y": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)),
         "+Z": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "+X": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
         "-X": ((0, -1, 0), (0, 0, 1), (-1, 0, 0))}


def adopt(o, p=None):
    p = p if p is not None else CUR[-1]
    o.parent = p
    o.matrix_parent_inverse = p.matrix_world.inverted()
    return o


@contextmanager
def under(p):
    CUR.append(p)
    try:
        yield p
    finally:
        CUR.pop()


def root(variant):
    e = bpy.data.objects.new(f"CODE.{variant}", None)
    bpy.context.collection.objects.link(e)
    e.empty_display_size = .05
    bpy.context.view_layer.update()
    return e


def pivot(name, loc):
    par = CUR[-1]
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.empty_display_size = .02
    e.parent = par
    e.location = par.matrix_world.inverted() @ Vector(loc)
    bpy.context.view_layer.update()
    return e


def _uv(mat, uv):
    return uv if (mat is not None and mat.get("tex")) else None


def _sharp(o, ang=40):
    if o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(ang))


def B(name, loc, size, mat, bev=.0015, rot=(0, 0, 0), uv=.15):
    return adopt(m.box(name, loc, size, mat, None, bev, rot, _uv(mat, uv)))


def C(name, loc, r, d, mat, axis="Z", verts=16, bev=0., uv=.15, rot=None):
    o = m.cyl(name, loc, r, d, mat, None, axis, verts, bev, _uv(mat, uv), rot)
    _sharp(o)
    return adopt(o)


def S(name, loc, r, mat, scale=(1, 1, 1), seg=16, uv=.15):
    return adopt(m.sphere(name, loc, r, mat, None, scale, seg, _uv(mat, uv)))


def TOR(name, loc, R, r, mat, axis="Z", seg=32):
    return adopt(m.torus(name, loc, R, r, mat, None, axis, seg, None))


def T(name, pts, r, mat, res=3, bres=1):
    o = m.tube(name, pts, r, mat, None, res)
    o.data.bevel_resolution = bres
    o.data.use_fill_caps = True
    return adopt(o)


def mesh_obj(name, verts, faces, mat, uvs=None, smooth=None, uv=.15, recalc=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if uvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            for k, li in enumerate(p.loop_indices):
                lay.data[li].uv = uvs[p.index][k]
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mat is not None:
        me.materials.append(mat)
    if recalc:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
    if smooth:
        _sharp(o, smooth)
    if uvs is None and mat is not None and mat.get("tex"):
        m.uv_box(o, uv)
    return adopt(o)


def rrect(w, h, r, seg=3):
    if not isinstance(r, (tuple, list)):
        r = (r, r, r, r)  # (+x+z, -x+z, -x-z, +x-z)
    pts = []
    for (sx, sz, a0), rr in zip(((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)), r):
        rr = max(min(rr, w / 2 * .999, h / 2 * .999), 1e-4)
        cx, cz = sx * (w / 2 - rr), sz * (h / 2 - rr)
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    return pts


def loft(name, loops, mat, axis="Y", seg=3, cap0=True, cap1=True, smooth=35, uv=.2):
    """Bridge rounded-rectangle loops (t, w, h, r, du, dv) along an axis — housings, bezels, shells."""
    verts, faces = [], []
    n = 0
    for L in loops:
        t, w, h, r = L[:4]
        du = L[4] if len(L) > 4 else 0
        dv = L[5] if len(L) > 5 else 0
        pts = rrect(w, h, r, seg)
        n = len(pts)
        for (a, b) in pts:
            a += du; b += dv
            verts.append({"Y": (a, t, b), "Z": (a, b, t), "X": (t, a, b)}[axis])
    k = len(loops)
    for i in range(k - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    if cap0:
        faces.append(tuple(range(n))[::-1])
    if cap1:
        faces.append(tuple(range((k - 1) * n, k * n)))
    return mesh_obj(name, verts, faces, mat, smooth=smooth, uv=uv, recalc=True)


def sweep(name, path, w, h, mat, uv=.1, smooth=None):
    Pp = [Vector(p) for p in path]; n = len(Pp)
    verts = []
    for i, p in enumerate(Pp):
        t = (Pp[min(i + 1, n - 1)] - Pp[max(i - 1, 0)]).normalized()
        s = t.cross(Vector((0, 0, 1))).normalized()
        u = s.cross(t).normalized()
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(p + s * a * w / 2 + u * b * h / 2)
    faces = []
    for i in range(n - 1):
        for j in range(4):
            a = i * 4 + j; b = i * 4 + (j + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((3, 2, 1, 0)); faces.append(tuple((n - 1) * 4 + k for k in range(4)))
    return mesh_obj(name, verts, faces, mat, smooth=smooth, uv=uv, recalc=True)


def frame(face, rot=0.):
    u, v, n = [Vector(x) for x in FACES[face]]
    if rot:
        q = Quaternion(n, rot); u = q @ u; v = q @ v
    return u, v, n


def decal(name, c, face, size, mat, uvrect=(0, 0, 1, 1), rot=0., off=.0003):
    u, v, n = frame(face, rot)
    c = Vector(c) + n * off
    hw, hh = size[0] / 2, size[1] / 2
    vs = [c - u * hw - v * hh, c + u * hw - v * hh, c + u * hw + v * hh, c - u * hw + v * hh]
    u0, v0, u1, v1 = uvrect
    return mesh_obj(name, vs, [(0, 1, 2, 3)], mat, uvs=[[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])


CELLS = [(0, .5, .5, 1), (.5, .5, 1, 1), (0, 0, .5, .5), (.5, 0, 1, .5)]


def sticker(name, c, face, size, cell, rot=0., fold=0., off=.0004):
    """Paper sticker with an optional folded-over (peeling) corner and adhesive residue under it."""
    u, v, n = frame(face, rot)
    c = Vector(c) + n * off
    hw, hh = size[0] / 2, size[1] / 2
    A, Bv, Cv, D = c - u * hw - v * hh, c + u * hw - v * hh, c + u * hw + v * hh, c - u * hw + v * hh
    u0, v0, u1, v1 = CELLS[cell]
    if fold <= 0:
        return mesh_obj(name, [A, Bv, Cv, D], [(0, 1, 2, 3)], M.stickers, uvs=[[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])
    f = fold * min(size)
    C1 = Cv - v * f; C2 = Cv - u * f
    uc1 = (u1, v1 - (v1 - v0) * f / size[1]); uc2 = (u1 - (u1 - u0) * f / size[0], v1)
    mid = (C1 + C2) / 2
    tip = mid + (mid - Cv) * .9 + n * .0012
    mesh_obj(name, [A, Bv, C1, C2, D], [(0, 1, 2, 3, 4)], M.stickers,
             uvs=[[(u0, v0), (u1, v0), uc1, uc2, (u0, v1)]])
    mesh_obj(name + " curl", [C1, tip, C2], [(0, 1, 2)], M.stickers, uvs=[[uc1, (u0 + .02, v0 + .02), uc2]])
    return mesh_obj(name + " glue", [C1 - n * .0002, Cv - n * .0002, C2 - n * .0002], [(0, 1, 2)], M.residue)


def residue(name, c, face, size, seed=1, mat=None, off=.0003, aspect=1.):
    rng = random.Random(seed)
    u, v, n = frame(face, rng.uniform(-.25, .25))
    c = Vector(c) + n * off
    k = 9
    pts = [c + (u * math.cos(2 * PI * i / k) * aspect + v * math.sin(2 * PI * i / k)) * size / 2 * rng.uniform(.6, 1.1)
           for i in range(k)]
    return mesh_obj(name, pts, [tuple(range(k))], mat or M.residue)


def label_quads(name, full, rects, z, mat):
    x0, y0, x1, y1 = full
    verts, faces, uvs = [], [], []
    for (a, b, c_, d) in rects:
        i = len(verts)
        verts += [(a, b, z), (c_, b, z), (c_, d, z), (a, d, z)]
        faces.append((i, i + 1, i + 2, i + 3))
        uvs.append([((px - x0) / (x1 - x0), (py - y0) / (y1 - y0)) for px, py in ((a, b), (c_, b), (c_, d), (a, d))])
    return mesh_obj(name, verts, faces, mat, uvs=uvs)


class Batch:
    """Many small primitives merged into one mesh (slats, pins, fingers, ticks...)."""

    def __init__(self):
        self.bm = bmesh.new()

    def box(self, c, s, rot=(0, 0, 0)):
        Mx = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=Mx)
        return self

    def cyl(self, c, r, d, axis="Z", seg=12, r2=None, rot=None):
        Mx = Matrix.Translation(Vector(c)) @ Euler(rot if rot else AX[axis]).to_matrix().to_4x4()
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                              radius2=r if r2 is None else r2, depth=d, matrix=Mx)
        return self

    def between(self, p0, p1, r0, r1=None, seg=12):
        p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        Mx = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
        bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r0,
                              radius2=r0 if r1 is None else r1, depth=d.length, matrix=Mx)
        return self

    def torus(self, c, R, rr, direction=(0, 0, 1), seg=24, mseg=6):
        q = Vector((0, 0, 1)).rotation_difference(Vector(direction).normalized())
        Mx = Matrix.Translation(Vector(c)) @ q.to_matrix().to_4x4()
        vs = []
        for i in range(seg):
            a = 2 * PI * i / seg
            for j in range(mseg):
                b = 2 * PI * j / mseg
                vs.append(self.bm.verts.new(Mx @ Vector(((R + rr * math.cos(b)) * math.cos(a),
                                                         (R + rr * math.cos(b)) * math.sin(a), rr * math.sin(b)))))
        for i in range(seg):
            for j in range(mseg):
                i2, j2 = (i + 1) % seg, (j + 1) % mseg
                self.bm.faces.new((vs[i * mseg + j], vs[i2 * mseg + j], vs[i2 * mseg + j2], vs[i * mseg + j2]))
        return self

    def done(self, name, mat, uv=.15, smooth=40):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me); self.bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        me.materials.append(mat)
        if smooth:
            _sharp(o, smooth)
        if mat.get("tex"):
            m.uv_box(o, uv)
        return adopt(o)


def later(fn):
    LATER.append(fn)
    return fn


def keyed(o, channel, keys, name):
    m.anim(o, channel, [(f, tuple(v) if hasattr(v, "__len__") else v) for f, v in keys], name)


def press(o, delta, name, f0=1, down=3, up=6):
    rest = Vector(o.location); dn = rest + Vector(delta)
    keys = [(1, rest)] + ([(f0, rest)] if f0 > 1 else []) + [(f0 + down, dn), (f0 + up, rest)]
    keyed(o, "location", keys, name)


def consolidate(r):
    """Join static meshes per (parent node, material); applies modifiers (bevels) and converts curves."""
    groups = {}
    for o in list(r.children_recursive):
        if o.type not in {"MESH", "CURVE"}:
            continue
        mat = o.active_material.name if o.active_material else "none"
        groups.setdefault((o.parent.name, mat), []).append(o)
    vname = r.name.split(".", 1)[1]
    for (pname, mname), objs in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.convert(target="MESH")
        if len(objs) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        part = pname.split(".")[-1] if pname != r.name else "body"
        o.name = f"{vname}.{part}~{mname.replace('code ', '')}"
        o.data.name = o.name


def settle(r):
    bpy.context.view_layer.update()
    lo, hi = m.bounds(r)
    off = Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    if off.length > 1e-6:
        for c in r.children:
            c.location += off
    bpy.context.view_layer.update()


def tri_count(r):
    t = 0
    for o in r.children_recursive:
        if o.type == "MESH":
            o.data.calc_loop_triangles()
            t += len(o.data.loop_triangles)
    return t


# ============================================================== HERO: CRT monitor
def build_crt():
    r = root("crt_monitor")
    with under(r):
        C("swivel disc", (0, .02, .0095), .118, .013, M.beige, verts=48, bev=.002, uv=.3)
        ft = Batch()
        for k in range(4):
            a = k * PI / 2 + PI / 4
            ft.cyl((math.cos(a) * .095, .02 + math.sin(a) * .095, .0016), .008, .0032, seg=10)
        ft.done("swivel feet", M.rubber)
        loft("tilt saddle", [(.016, .205, .185, .03, 0, .02), (.036, .198, .178, .03, 0, .02), (.044, .17, .15, .03, 0, .02)],
             M.beige, axis="Z", uv=.3)
        head = pivot("CODE.crt_monitor.head", (0, .02, .044))
    with under(head):
        cz = .211; oz = cz + .018
        loft("bezel", [(-.124, .360, .330, .022, 0, cz), (-.184, .360, .330, .022, 0, cz), (-.190, .351, .321, .018, 0, cz),
                       (-.190, .300, .236, .020, 0, oz), (-.183, .288, .222, .016, 0, oz), (-.170, .276, .208, .012, 0, oz)],
             M.beige_light, uv=.3)
        grid_screen("screen glass", (0, -.1705, oz), .280, .212, .0095, M.crt_screen)
        loft("rear housing", [(-.126, .346, .318, .02, 0, cz), (-.035, .344, .316, .02, 0, cz), (-.004, .330, .300, .03, 0, cz),
                              (.150, .250, .232, .035, 0, cz + .014), (.188, .232, .206, .03, 0, cz + .014)], M.beige, uv=.3)
        lv, sh = Batch(), Batch()
        sh.box((0, -.081, .3698), (.24, .074, .001))
        for i in range(10):
            lv.box((0, -.1135 + i * .0072, .3708), (.236, .0032, .0022))
        for sx in (-1, 1):
            sh.box((sx * .1735, -.08, .25), (.0008, .07, .15))
            for k in range(12):
                lv.box((sx * .1745, -.08, .181 + k * .0125), (.002, .068, .0045))
        sh.box((0, .1886, .25), (.17, .001, .07))
        for k in range(6):
            lv.box((0, .1897, .221 + k * .0115), (.166, .0022, .0042))
        lv.done("vent louvres", M.beige, uv=.3)
        # rear connectors, plugged cables
        B("signal port", (-.05, .1895, .165), (.034, .004, .014), M.steel, bev=.001)
        B("signal plug", (-.05, .1985, .165), (.04, .014, .02), M.black, bev=.003)
        B("mains inlet", (.06, .1905, .165), (.028, .006, .02), M.black, bev=.0015)
        B("mains plug", (.06, .1995, .165), (.024, .014, .018), M.black, bev=.003)
        sc = Batch()
        for x, z in ((-.1, .14), (.1, .14), (-.1, .31), (.1, .31)):
            sc.cyl((x, .1885, z), .0045, .003, "Y", 10)
        sc.done("rear screws", M.rust)
        T("mains cord", [(.06, .206, .165), (.065, .222, .15), (.07, .238, .10), (.078, .246, .03), (.07, .258, .0065),
                         (.02, .285, .0055), (-.03, .278, .0055)], .0032, M.cable, res=4, bres=2)
        T("signal cable", [(-.05, .205, .165), (-.052, .218, .14), (-.06, .23, .08), (-.07, .236, .013), (-.10, .25, .0055),
                           (-.15, .262, .0055)], .0029, M.cable, res=4, bres=2)
        # front controls
        fz = .078
        sh.box((.128, -.1902, fz), (.027, .0012, .019))
        pw = pivot("CODE.crt_monitor.power_button", (.128, -.19, fz))
        with under(pw):
            B("power button", (.128, -.1925, fz), (.023, .006, .015), M.beige_grime, bev=.0018)
        C("power led", (.104, -.1905, fz), .0022, .003, M.led_green, axis="Y", verts=10)
        for x in (-.145, -.12):
            sh.cyl((x, -.1902, fz), .0085, .0012, "Y", 20)
            C("adjust knob", (x, -.1925, fz), .0072, .006, M.beige_grime, axis="Y", verts=20, bev=.0012)
        sh.box((0, -.1903, .058), (.30, .0008, .0012))
        sh.done("slot shadows", M.slot)
        B("blank badge", (0, -.1906, fz), (.05, .0012, .009), M.beige, bev=.0004)
        sticker("tested sticker", (-.14, -.19, .359), "-Y", (.04, .016), 0, rot=.06, fold=.3)
        sticker("price tag", (-.145, -.085, .3695), "+Z", (.024, .017), 1, rot=-.3)
        sticker("barcode label", (.1732, -.08, .12), "+X", (.05, .025), 2, rot=.03, fold=.25)
        residue("residue a", (.15, -.19, .358), "-Y", .018, seed=3)
        residue("residue b", (.155, -.19, .336), "-Y", .010, seed=4)
        decal("tape stub a", (-.172, -.19, .27), "-Y", (.012, .03), M.tape, rot=.08, off=.0005)
        decal("tape stub b", (.17, -.19, .12), "-Y", (.011, .024), M.tape, rot=-.12, off=.0005)
        decal("tape stub top", (.14, -.10, .3695), "+Z", (.012, .03), M.tape, rot=.3, off=.0006)

    @later
    def _():
        press(pw, (0, .004, 0), "CODE.crt_monitor:power", 1, 3, 9)
        keyed(head, "rotation_euler", [(1, (0, 0, 0)), (24, (-.14, 0, 0))], "CODE.crt_monitor:tilt")
    return r


def grid_screen(name, c, w, h, bulge, mat, nx=12, ny=10):
    verts, uvv = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            b = bulge * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2)
            verts.append((c[0] + (u - .5) * w, c[1] - b, c[2] + (v - .5) * h)); uvv.append((u, v))
    faces, uvs = [], []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            f = (a, a + 1, a + nx + 2, a + nx + 1)
            faces.append(f); uvs.append([uvv[k] for k in f])
    return mesh_obj(name, verts, faces, mat, uvs=uvs, smooth=80)


# ============================================================== HERO: desktop case
def build_desktop():
    r = root("desktop_case")
    with under(r):
        cz = .0845; f = -.205; b = .200
        ft = Batch()
        for sx in (-1, 1):
            for sy in (-1, 1):
                ft.cyl((sx * .18, sy * .16, .006), .012, .012, seg=12)
        ft.done("feet", M.rubber)
        loft("steel cover", [(-.176, .414, .142, .004, 0, cz), (b, .414, .142, .004, 0, cz)], M.beige, uv=.4, seg=2)
        loft("front bezel", [(-.177, .420, .147, .007, 0, cz), (-.199, .420, .147, .007, 0, cz), (f, .414, .141, .005, 0, cz)],
             M.beige_light, uv=.4)
        sh, sl = Batch(), Batch()
        sh.box((-.122, f - .0003, .106), (.1505, .0008, .0905))
        sh.box((.032, f - .0003, .1155), (.1025, .0008, .0575))
        # 5.25" optical drive with tray + blank cover
        B("optical drive face", (-.122, f - .0012, .129), (.148, .002, .041), M.beige, bev=.0006, uv=.3)
        B("blank bay cover", (-.122, f - .0012, .083), (.148, .002, .041), M.beige_light, bev=.0006, uv=.3)
        sl.box((-.122, f - .0024, .1365), (.132, .0006, .0009))
        for k in range(5):
            sl.box((-.122, f - .0024, .072 + k * .0055), (.11, .0006, .0018))
        B("optical eject", (-.07, f - .0028, .12), (.013, .0024, .0055), M.beige_grime, bev=.0008)
        C("optical led", (-.088, f - .0024, .12), .0015, .0015, M.led_off, axis="Y", verts=8)
        sl.cyl((-.185, f - .0024, .12), .0026, .0012, "Y", 12)
        tr = pivot("CODE.desktop_case.tray", (-.122, f - .0012, .1365))
        with under(tr):
            B("tray lip", (-.122, f - .0026, .1365), (.13, .0012, .0062), M.beige, bev=.0004, uv=.3)
            B("tray", (-.122, f + .07, .1365), (.128, .140, .0038), M.charcoal, bev=.0006, uv=.2)
            C("disc well", (-.122, f + .064, .1385), .061, .0006, M.slot, verts=40)
            C("disc", (-.122, f + .064, .1392), .059, .0012, M.disc, verts=48)
            C("disc hub", (-.122, f + .064, .14), .0075, .0014, M.slot, verts=16)
        # 3.5" floppy drive
        B("floppy face", (.032, f - .0012, .132), (.1, .002, .025), M.beige, bev=.0006, uv=.3)
        B("blank 3.5 cover", (.032, f - .0012, .099), (.1, .002, .025), M.beige_light, bev=.0006, uv=.3)
        sl.box((.024, f - .0024, .1345), (.082, .0006, .0026))
        C("floppy led", (-.008, f - .0024, .1245), .0013, .0015, M.led_off, axis="Y", verts=8)
        fbt = pivot("CODE.desktop_case.floppy_button", (.07, f - .0022, .1245))
        with under(fbt):
            B("floppy eject button", (.07, f - .0034, .1245), (.011, .0028, .0055), M.beige_grime, bev=.0008)
        fd = pivot("CODE.desktop_case.floppy", (.024, f, .1345))
        with under(fd):
            B("floppy disk", (.024, f + .0475, .1345), (.09, .093, .0033), M.charcoal, bev=.0006, uv=.1)
            B("floppy shutter", (.024, f + .083, .1345), (.03, .02, .0036), M.steel, bev=.0003)
            B("floppy label", (.024, f + .012, .1363), (.07, .02, .0003), M.paper_flat, bev=0)
        # power / reset / leds / lock
        sh.box((.155, f - .0003, .06), (.03, .0008, .024))
        B("power switch", (.155, f - .0025, .06), (.026, .004, .02), M.beige_grime, bev=.0015)
        B("reset button", (.155, f - .0018, .093), (.01, .0028, .006), M.beige_grime, bev=.0008)
        C("power led", (.13, f - .0012, .122), .0018, .002, M.led_green, axis="Y", verts=10)
        C("disk led", (.145, f - .0012, .122), .0018, .002, M.led_amber_off, axis="Y", verts=10)
        C("key lock", (.185, f - .0018, .122), .0055, .0032, M.steel, axis="Y", verts=16, bev=.0006)
        sl.box((.185, f - .0036, .122), (.0012, .0006, .006))
        B("blank badge", (.16, f - .0006, .143), (.06, .0012, .009), M.beige, bev=.0003)
        for z in (.022, .029, .036):
            sl.box((0, f - .0004, z), (.40, .0008, .0011))
        lv = Batch()
        for sx in (-1, 1):
            sh.box((sx * .2075, -.15, .08), (.0008, .052, .075))
            for k in range(6):
                lv.box((sx * .2088, -.15, .05 + k * .012), (.002, .05, .0045))
            sl.box((sx * .2074, .01, .03), (.0008, .37, .0015))
        lv.done("side louvres", M.beige, uv=.3)
        # back panel
        sh.box((.14, b + .0004, .095), (.085, .0008, .085))
        g = Batch()
        for R in (.038, .028, .018, .009):
            g.torus((.14, b + .0012, .095), R, .0012, (0, 1, 0), seg=28, mseg=5)
        g.box((.14, b + .0012, .095), (.078, .0016, .0025)); g.box((.14, b + .0012, .095), (.0025, .0016, .078))
        for i in range(6):
            g.box((-.18 + i * .021, b + .0008, .07), (.016, .0016, .10))
            g.cyl((-.18 + i * .021, b + .002, .125), .0025, .002, "Y", 8)
        g.box((-.02, b + .003, .135), (.032, .006, .012)); g.box((-.02, b + .003, .112), (.024, .006, .011))
        for x in (-.19, 0, .19):
            g.cyl((x, b + .0015, .147), .003, .003, "Y", 10)
        g.done("back panel metal", M.steel)
        sh.box((-.02, b + .0062, .135), (.026, .0006, .007)); sh.box((-.02, b + .0062, .112), (.018, .0006, .006))
        B("mains inlet", (.14, b + .003, .03), (.028, .006, .018), M.black, bev=.0012)
        sh.box((.14, b + .0062, .03), (.018, .0006, .01))
        C("keyboard port", (.04, b + .002, .12), .006, .004, M.black, axis="Y", verts=16)
        sh.cyl((.04, b + .0042, .12), .0035, .0006, "Y", 12)
        sh.done("bay shadows", M.slot)
        sl.done("slot details", M.slot)
        sticker("price tag", (-.12, -.05, .1555), "+Z", (.035, .024), 1, rot=.25, fold=.25)
        sticker("barcode", (.12, .09, .1555), "+Z", (.05, .025), 2, rot=-.05)
        sticker("tested", (.105, f, .049), "-Y", (.03, .012), 0, rot=-.04, fold=.3)
        residue("residue", (-.17, f, .045), "-Y", .016, seed=6)

    @later
    def _():
        press(fbt, (0, .0025, 0), "CODE.desktop_case:eject", 1, 3, 7)
        rest = Vector(fd.location)
        keyed(fd, "location", [(1, rest), (5, rest), (10, rest + Vector((0, -.03, 0))), (22, rest + Vector((0, -.03, 0))),
                               (30, rest)], "CODE.desktop_case:eject")
        rest = Vector(tr.location)
        keyed(tr, "location", [(1, rest), (30, rest + Vector((0, -.13, 0)))], "CODE.desktop_case:tray")
    return r


# ============================================================== HERO: keyboard
def _keycap(verts, faces, uvs, cx, cy, w, h, hgt, top_uv, side_uv):
    bw, bd = w * KB_U - .0013, h * KB_U - .0013
    tw, td = bw - .0056, bd - .0052
    zb, zt = .0265, .0265 + hgt
    i = len(verts)
    verts += [(cx - bw / 2, cy - bd / 2, zb), (cx + bw / 2, cy - bd / 2, zb), (cx + bw / 2, cy + bd / 2, zb), (cx - bw / 2, cy + bd / 2, zb),
              (cx - tw / 2, cy - td / 2 + .0008, zt), (cx + tw / 2, cy - td / 2 + .0008, zt),
              (cx + tw / 2, cy + td / 2 + .0008, zt), (cx - tw / 2, cy + td / 2 + .0008, zt)]
    bfl, bfr, bbr, bbl, tfl, tfr, tbr, tbl = range(i, i + 8)
    u0, v0, u1, v1 = top_uv
    s0, t0, s1, t1 = side_uv
    faces += [(tfl, tfr, tbr, tbl), (bfl, bfr, tfr, tfl), (bfr, bbr, tbr, tfr), (bbr, bbl, tbl, tbr), (bbl, bfl, tfl, tbl)]
    side = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
    uvs += [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)], side, side, side, side]


def build_keyboard():
    r = root("keyboard")
    u = KB_U
    keys = kb_layout()
    atlas, rough, height, regions = keycap_atlas(keys)
    kmat = img_mat("code keycaps", atlas, rough, height, .35)
    side_light, side_dark = uvr((960, 960, 1024, 1024)), uvr((896, 960, 960, 1024))
    with under(r):
        loft("case", [(0, .456, .186, .008), (.004, .460, .190, .009), (.020, .460, .190, .009), (.026, .452, .182, .006)],
             M.beige, axis="Z", uv=.3)
        rim = Batch()
        rim.box((0, -.0855, .0285), (.452, .011, .005))
        for sx in (-1, 1):
            rim.box((sx * .22275, -.01825, .0285), (.0065, .1235, .005))
        rim.box((0, .06725, .0285), (.452, .0475, .005))
        rim.done("upper frame", M.beige, uv=.3)
        B("key well", (0, -.01825, .0263), (.439, .1235, .0006), M.beige_grime, bev=0, uv=.2)
        x0, y0 = -.2185, .034
        pressed = {"F": "key_f", "J": "key_j", " ": "key_space", "ENTER": "key_enter"}
        pv = {}
        V, Fc, U = [], [], []
        for (lab, xu, row, w, h), px in zip(keys, regions):
            cx = x0 + (xu + w / 2) * u
            cy = y0 - (ROWOFF[row] + (h - 1) / 2) * u
            side = side_dark if lab in DARK_KEYS else side_light
            if lab in pressed and pressed[lab] not in pv:
                nm = pressed[lab]
                p = pivot(f"CODE.keyboard.{nm}", (cx, cy, .0265))
                pv[nm] = p
                with under(p):
                    v_, f_, u_ = [], [], []
                    _keycap(v_, f_, u_, cx, cy, w, h, ROWH[row], uvr(px), side)
                    mesh_obj(f"{nm} cap", v_, f_, kmat, uvs=u_)
                continue
            _keycap(V, Fc, U, cx, cy, w, h, ROWH[row], uvr(px), side)
        mesh_obj("keycaps", V, Fc, kmat, uvs=U)
        sl = Batch(); sl.box((.178, .062, .0311), (.075, .016, .0004)); sl.done("led window", M.slot)
        led = Batch()
        for x in (.155, .201):
            led.box((x, .062, .0315), (.006, .003, .0006))
        led.done("leds off", M.led_off)
        B("led on", (.178, .062, .0315), (.006, .003, .0006), M.led_green, bev=0)
        B("blank badge", (-.175, .064, .0313), (.07, .012, .0006), M.beige_light, bev=0, uv=.2)
        sticker("price tag", (-.10, .07, .0312), "+Z", (.03, .02), 1, rot=.15, fold=.3)
        residue("residue", (.06, .075, .0312), "+Z", .02, seed=8)
    # tilt the deck 3.5 deg about the front bottom edge, then add parts that rest on the table
    ang = math.radians(3.5)
    bpy.context.view_layer.update()
    Tm = Matrix.Translation((0, -.093, 0)) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Translation((0, .093, 0))
    for c in list(r.children):
        c.matrix_world = Tm @ c.matrix_world
    bpy.context.view_layer.update()
    with under(r):
        ft = Batch()
        for sx in (-1, 1):
            ft.box((sx * .19, .078, .0057), (.03, .014, .0114))
        ft.done("flip feet", M.charcoal)
        pts = []
        for k in range(73):
            t = k / 72; a = t * 2 * PI * 9
            pts.append((.0075 * math.cos(a), .108 + .085 * t, .0105 + .0075 * math.sin(a)))
        T("coiled cord", [(0, .093, .015), (0, .1, .012)] + pts + [(.0, .205, .006), (.03, .218, .0058)], .0022, M.cable, res=2, bres=1)
        pl = Batch()
        pl.between((.03, .218, .0066), (.055, .224, .0066), .0066, seg=16)
        pl.done("cord plug", M.black)
        st = Batch(); st.between((.055, .224, .0066), (.06, .2252, .0066), .005, seg=16); st.done("plug shell", M.steel)
    rot = Matrix.Rotation(ang, 3, "X")

    @later
    def _():
        dn = rot @ Vector((0, 0, -.0035))
        for nm, f0, d_, u_ in (("key_f", 1, 2, 5), ("key_j", 4, 2, 5), ("key_space", 7, 3, 7), ("key_enter", 12, 3, 8)):
            press(pv[nm], dn, "CODE.keyboard:type", f0, d_, u_)
    return r


# ============================================================== HERO: handheld console (upright, screen -Y)
def build_handheld():
    r = root("handheld_console")
    cz, fy = .0665, -.0138
    with under(r):
        rf, rb = (.007, .007, .007, .024), (.008, .008, .008, .026)
        loft("shell", [(fy, .0745, .1295, rf, 0, cz), (-.0118, .078, .133, rb, 0, cz), (.0112, .078, .133, rb, 0, cz),
                       (.0138, .0748, .1298, (.0065, .0065, .0065, .0245), 0, cz)], M.purple, uv=.08, seg=4)
        B("inner board", (0, -.002, .07), (.062, .0016, .10), M.pcb_dark, bev=0, uv=.08)
        B("lcd module", (0, -.0072, .096), (.052, .005, .046), M.chip, bev=0)
        bt = Batch()
        for x in (-.0125, .0125):
            bt.cyl((x, .0058, .032), .0068, .05, "Z", 14)
        bt.done("batteries", M.battery)
        ch = Batch()
        for x, z, sx, sz in ((-.02, .03, .012, .012), (.018, .028, .016, .01), (.0, .015, .02, .006)):
            ch.box((x, -.0034, z), (sx, .0018, sz))
        ch.done("inner chips", M.chip)
        sz = .0955
        loft("screen lens", [(fy + .0001, .066, .058, (.003, .003, .003, .012), 0, sz), (fy - .0009, .066, .058, (.003, .003, .003, .012), 0, sz)],
             M.lens_cover, uv=.05)
        decal("lcd", (0, fy - .0009, .097), "-Y", (.046, .0415), M.lcd, off=.0002)
        C("power led", (-.0275, fy - .001, .106), .0012, .0008, M.led_red, axis="Y", verts=8)
        wl = Batch()
        wl.cyl((-.022, fy - .0001, .044), .0135, .0006, "Y", 24)
        for x, z in ((.0265, .049), (.0125, .0415)):
            wl.cyl((x, fy - .0001, z), .0063, .0006, "Y", 20)
        wl.done("button wells", M.purple_dark)
        dp = pivot("CODE.handheld_console.dpad", (-.022, fy, .044))
        with under(dp):
            B("dpad h", (-.022, fy - .0022, .044), (.0225, .0034, .0074), M.charcoal, bev=.0012, uv=.05)
            B("dpad v", (-.022, fy - .0022, .044), (.0074, .0034, .0225), M.charcoal, bev=.0012, uv=.05)
            C("dpad dimple", (-.022, fy - .0040, .044), .0028, .0004, M.slot, axis="Y", verts=12)
        btns = {}
        for nm, x, z in (("button_a", .0265, .049), ("button_b", .0125, .0415)):
            btns[nm] = p = pivot(f"CODE.handheld_console.{nm}", (x, fy, z))
            with under(p):
                C(nm, (x, fy - .0018, z), .0052, .0036, M.plum, axis="Y", verts=20, bev=.0012)
        for x in (-.0085, .0055):
            B("menu pill", (x, fy - .0012, .022), (.011, .0024, .0034), M.rubber_grey, bev=.0011, rot=(0, .45, 0))
        sp = Batch()
        for k in range(6):
            o = (k - 2.5) * .0032
            sp.box((.019 + o * .88, fy - .0001, .02 + o * .48), (.0013, .0008, .011), rot=(0, -.5, 0))
        sp.done("speaker slots", M.slot)
        bk = Batch()
        bk.box((0, .0139, .012), (.056, .0006, .0008)); bk.box((0, .0139, .058), (.056, .0006, .0008))
        for sx in (-1, 1):
            bk.box((sx * .028, .0139, .035), (.0008, .0006, .046))
        for k in range(4):
            bk.box((0, .0139, .016 + k * .003), (.02, .0008, .0008))
        bk.box((-.0392, .0, .095), (.0012, .007, .0045))
        bk.done("back seams", M.purple_dark)
        scw = Batch()
        for x, z in ((-.03, .075), (.03, .075), (-.03, .124), (.03, .124)):
            scw.cyl((x, .0139, z), .0022, .0008, "Y", 10)
        scw.done("screws", M.steel)
        B("cartridge top", (0, .0055, .1338), (.056, .0072, .006), M.grey, bev=.0008, uv=.06)
        B("power slider", (-.026, -.004, .1335), (.009, .004, .0035), M.charcoal, bev=.0006, uv=.05)
        C("volume wheel", (.0388, .002, .072), .0065, .0028, M.charcoal, axis="X", verts=20, uv=.05)
        sticker("back label", (0, .0138, .088), "+Y", (.04, .022), 3, rot=.02, fold=.3)

    @later
    def _():
        nm = "CODE.handheld_console:press"
        press(btns["button_a"], (0, .0016, 0), nm, 1, 3, 7)
        press(btns["button_b"], (0, .0016, 0), nm, 6, 3, 7)
        keyed(dp, "rotation_euler", [(1, (0, 0, 0)), (11, (0, 0, 0)), (14, (0, 0, .12)), (18, (0, 0, 0))], nm)
    return r


# ============================================================== HERO: camcorder (lens -Y)
def build_camcorder():
    r = root("camcorder")
    with under(r):
        loft("body", [(-.072, .078, .088, .015, 0, .047), (-.067, .084, .094, .018, 0, .047), (.088, .084, .094, .018, 0, .047),
                      (.094, .078, .088, .015, 0, .047)], M.black, uv=.12)
        # sculpted front shoulder around the lens mount + seams, vents and trim
        loft("lens shroud", [(-.064, .074, .074, .02, 0, .056), (-.073, .07, .07, .018, 0, .056), (-.076, .066, .066, .016, 0, .056)],
             M.charcoal, uv=.1)
        C("lens barrel", (0, -.091, .056), .031, .03, M.black, axis="Y", verts=36, bev=.001, uv=.1)
        TOR("lens trim", (0, -.0765, .056), .0312, .0012, M.steel, axis="Y")
        TOR("hood trim", (0, -.1162, .056), .0362, .0009, M.steel, axis="Y")
        tk = Batch()
        for k in range(9):
            a = PI * (.25 + .5 * k / 8)
            tk.box((.0366 * math.cos(a), -.1205, .056 + .0366 * math.sin(a)), (.0006, .003, .0012), rot=(0, -a, 0))
        tk.done("hood scale", M.white_flat)
        B("side plate", (.0424, -.04, .025), (.0008, .03, .012), M.alu, bev=0, uv=.05)
        sm = Batch()
        for sx in (-1, 1):  # side seam grooves
            sm.box((sx * .04235, .01, .009), (.0006, .15, .0012))
            sm.box((sx * .04235, .01, .089), (.0006, .15, .0012))
            sm.box((sx * .04235, -.062, .049), (.0006, .0012, .08))
        for k in range(7):  # top vent slots
            sm.box((.022, -.03 + k * .006, .0941), (.014, .0024, .0006))
        sm.box((0, .0942, .06), (.06, .0006, .0012))
        sm.done("body seams", M.slot)
        rbt = Batch()
        for k in range(4):  # rear transport buttons
            rbt.box((-.022 + k * .009, .0948, .066), (.007, .0024, .0045))
        rbt.done("rear buttons", M.charcoal, uv=.05)
        bt = Batch()
        for k in range(5):
            bt.box((0, .1093, .016 + k * .009), (.064, .0012, .0015))
        bt.done("battery ribs", M.charcoal, uv=.05)
        C("focus ring", (0, -.1085, .056), .0335, .014, M.rubber, axis="Y", verts=36, bev=.0008, uv=.06)
        rb = Batch()
        for k in range(28):
            a = 2 * PI * k / 28
            rb.box((.0338 * math.cos(a), -.1085, .056 + .0338 * math.sin(a)), (.0016, .012, .0018), rot=(0, -a, 0))
        rb.done("focus ribs", M.rubber, uv=.06)
        C("lens hood", (0, -.127, .056), .0365, .022, M.black, axis="Y", verts=36, bev=.0012, uv=.1)
        C("hood mouth", (0, -.1383, .056), .0325, .0008, M.slot, axis="Y", verts=36)
        S("front element", (0, -.1386, .056), .027, M.lens_glass, scale=(1, .16, 1), seg=24)
        TOR("element ring", (0, -.1389, .056), .0292, .0011, M.steel, axis="Y")
        B("handle front post", (0, -.048, .103), (.026, .02, .022), M.black, bev=.005, uv=.1)
        B("handle bar", (0, -.002, .121), (.028, .13, .017), M.black, bev=.006, uv=.1)
        B("handle rear post", (0, .05, .103), (.026, .02, .022), M.black, bev=.005, uv=.1)
        C("mic", (0, -.078, .121), .0105, .028, M.black, axis="Y", verts=24, bev=.001, uv=.1)
        C("mic grille", (0, -.0925, .121), .0098, .0012, M.perf_dark, axis="Y", verts=24, uv=.012)
        B("accessory shoe", (0, -.01, .1305), (.019, .024, .0025), M.steel, bev=.0005)
        B("zoom rocker", (0, .042, .131), (.012, .018, .004), M.charcoal, bev=.0012, uv=.05)
        C("viewfinder tube", (-.026, .083, .098), .0125, .05, M.black, axis="Y", verts=24, bev=.001, uv=.1)
        C("eyecup", (-.026, .116, .098), .0155, .017, M.rubber, axis="Y", verts=24, bev=.002, uv=.06)
        C("eyepiece", (-.026, .1248, .098), .0095, .0008, M.lens_glass, axis="Y", verts=20)
        B("battery", (0, .101, .036), (.07, .016, .06), M.charcoal, bev=.003, uv=.1)
        C("record button", (.026, .0945, .078), .0055, .004, M.red, axis="Y", verts=16, bev=.0008)
        C("mode dial", (.026, .07, .0955), .011, .006, M.charcoal, axis="Z", verts=24, bev=.001, uv=.05)
        B("ir window", (.026, -.0725, .022), (.014, .001, .007), M.lens_glass, bev=0)
        C("tally lamp", (-.028, -.0725, .022), .0018, .0015, M.lamp_red, axis="Y", verts=10)
        C("tripod socket", (0, .01, .0004), .0045, .0008, M.steel, verts=12)
        sweep("hand strap", [(.043, -.055, .03), (.054, -.04, .045), (.058, -.005, .052), (.056, .04, .05), (.044, .07, .035)],
              .005, .034, M.leather, uv=.06, smooth=40)
        bu = Batch()
        bu.box((.0445, -.056, .03), (.004, .006, .036)); bu.box((.0445, .071, .035), (.004, .006, .036))
        bu.done("strap anchors", M.steel)
        sl = Batch()
        sl.box((-.0421, -.033, .06), (.0006, .06, .046))
        sl.box((-.0423, .047, .049), (.0006, .086, .07))
        for k in range(5):
            sl.box((.0425, .075 + 0, .07 + k * .004), (.0006, .012, .0012))
        sl.done("recesses", M.slot)
        sb = Batch()
        for k, z in enumerate((.075, .062, .049)):
            sb.box((-.0426, -.012, z), (.0012, .006, .004))
        sb.done("side buttons", M.charcoal)
        lc = pivot("CODE.camcorder.lcd", (-.0425, -.066, .06))
        with under(lc):
            B("lcd panel", (-.0475, -.033, .06), (.0095, .064, .05), M.black, bev=.003, uv=.1)
            B("lcd screen", (-.04255, -.033, .06), (.0004, .054, .04), M.lens_glass, bev=0)
            C("lcd hinge", (-.0447, -.066, .06), .0032, .05, M.charcoal, verts=12)
            g = Batch()
            for i in range(4):
                for j in range(3):
                    g.cyl((-.0524, -.014 + i * .003, .072 + j * .003), .0008, .0008, "X", 8)
            g.done("lcd speaker", M.slot)
        td = pivot("CODE.camcorder.tape_door", (-.0425, .047, .012))
        with under(td):
            B("tape door skin", (-.0544, .047, .049), (.0022, .09, .074), M.black, bev=.0009, uv=.1)
            dw = Batch()
            dw.box((-.0479, .047, .0129), (.0108, .09, .0018)); dw.box((-.0479, .047, .0851), (.0108, .09, .0018))
            dw.box((-.0479, .0029, .049), (.0108, .0018, .074)); dw.box((-.0479, .0911, .049), (.0108, .0018, .074))
            dw.done("tape door rim", M.black, uv=.1)
            B("tape cassette", (-.0485, .047, .048), (.0095, .084, .056), M.charcoal, bev=.001, uv=.06)
            B("tape label", (-.0533, .047, .056), (.0004, .06, .018), M.paper_flat, bev=0)
            B("tape window", (-.0533, .047, .038), (.0004, .04, .008), M.lens_glass, bev=0)
            B("door latch", (-.0558, .08, .075), (.0012, .012, .006), M.charcoal, bev=.0004)

    @later
    def _():
        keyed(td, "rotation_euler", [(1, (0, 0, 0)), (24, (0, -.85, 0))], "CODE.camcorder:tape_door")
        keyed(lc, "rotation_euler", [(1, (0, 0, 0)), (24, (0, 0, 1.57))], "CODE.camcorder:lcd")
    return r


# ============================================================== HERO: microwave
def build_microwave():
    r = root("microwave")
    with under(r):
        B("top shell", (0, .01, .2505), (.45, .32, .019), M.cream, bev=.004, uv=.6)
        B("bottom shell", (0, .01, .0195), (.45, .32, .019), M.cream, bev=.004, uv=.6)
        B("left wall", (-.2155, .01, .135), (.019, .32, .212), M.cream, bev=.003, uv=.6)
        B("control block", (.165, .01, .135), (.12, .32, .212), M.cream, bev=.003, uv=.6)
        B("back wall", (-.0505, .16, .135), (.311, .02, .212), M.cream, bev=.002, uv=.6)
        C("turntable", (-.0505, 0, .0345), .12, .004, M.glass_clear, verts=48)
        C("turntable hub", (-.0505, 0, .0305), .02, .004, M.charcoal, verts=16, uv=.1)
        TOR("roller ring", (-.0505, 0, .031), .07, .002, M.charcoal)
        B("waveguide cover", (.1047, -.02, .17), (.0008, .06, .05), M.mica, bev=0)
        ft = Batch()
        for sx in (-1, 1):
            for sy in (-1, 1):
                ft.cyl((sx * .2, .01 + sy * .13, .005), .012, .01, seg=12)
        ft.done("feet", M.rubber)
        dr = pivot("CODE.microwave.door", (-.224, -.161, .135))
        with under(dr):
            B("door panel", (-.06, -.1665, .135), (.328, .011, .246), M.cream, bev=.004, uv=.6)
            B("door choke", (-.0505, -.1555, .135), (.30, .011, .206), M.beige_grime, bev=.002, uv=.3)
            B("window frame", (-.075, -.1723, .142), (.232, .0008, .158), M.slot, bev=0)
            B("window mesh", (-.075, -.1729, .142), (.222, .0006, .148), M.mw_window, bev=0, uv=.04)
            B("door handle", (.084, -.177, .135), (.016, .01, .19), M.beige_grime, bev=.004, uv=.2)
            sticker("tested", (-.19, -.172, .235), "-Y", (.03, .012), 0, rot=.05, fold=.3)
        B("control panel", (.165, -.161, .135), (.118, .022, .246), M.beige, bev=.003, uv=.3)
        tk = Batch()
        dials = {}
        for nm, z in (("dial_timer", .185), ("dial_power", .095)):
            for k in range(12):
                a = k * PI / 6
                tk.box((.165 + .031 * math.cos(a), -.1724, z + .031 * math.sin(a)), (.0012, .0006, .004), rot=(0, PI / 2 - a, 0))
            C(f"{nm} skirt", (.165, -.1725, z), .0265, .001, M.alu, axis="Y", verts=32, uv=.05)
            p = pivot(f"CODE.microwave.{nm}", (.165, -.172, z))
            dials[nm] = p
            with under(p):
                C(f"{nm} knob", (.165, -.1805, z), .0205, .016, M.white, axis="Y", verts=32, bev=.002, uv=.08)
                B(f"{nm} grip", (.165, -.191, z), (.0065, .006, .036), M.white, bev=.002, uv=.08)
                B(f"{nm} pointer", (.165, -.1942, z + .012), (.0016, .0006, .009), M.red, bev=0)
        tk.done("dial ticks", M.slot)
        C("cook lamp", (.13, -.1724, .235), .0028, .002, M.lamp_amber, axis="Y", verts=12)
        B("door release", (.165, -.1745, .05), (.07, .006, .028), M.beige_light, bev=.003, uv=.2)
        sl, lv = Batch(), Batch()
        sl.box((.2254, .06, .15), (.0006, .13, .12))
        for k in range(9):
            lv.box((.2262, .06, .097 + k * .0132), (.0016, .13, .0045))
        for k in range(8):
            sl.box((-.12 + k * .022, .12, .2601), (.012, .05, .0006))
        sl.done("vent shadows", M.slot)
        lv.done("vent louvres", M.cream, uv=.4)
        T("power cord", [(.15, .17, .06), (.16, .2, .04), (.17, .215, .006), (.12, .23, .0045), (.05, .225, .0045)],
          .0035, M.cable, res=4, bres=2)
        sticker("price tag", (-.1, -.05, .26), "+Z", (.035, .025), 1, rot=.2, fold=.25)
        sticker("rating plate", (-.05, .1701, .14), "+Y", (.05, .05), 3)
        residue("side rust", (-.225, -.12, .035), "-X", .02, seed=14, mat=M.rust, aspect=1.5)

    @later
    def _():
        keyed(dr, "rotation_euler", [(1, (0, 0, 0)), (30, (0, 0, -1.75))], "CODE.microwave:door")
        keyed(dials["dial_timer"], "rotation_euler", [(1, (0, 0, 0)), (8, (0, -1.4, 0)), (36, (0, 0, 0))], "CODE.microwave:dial")
    return r


# ============================================================== HERO: cassette deck
def build_deck():
    r = root("cassette_deck")
    with under(r):
        B("cabinet", (0, .012, .056), (.398, .248, .092), M.black_metal, bev=.002, uv=.4)
        for sx in (-1, 1):
            B("side cheek", (sx * .2075, .012, .056), (.016, .252, .096), M.wood, bev=.003, uv=.3)
        fy = -.1185
        B("front left", (-.19575, fy, .056), (.0075, .011, .096), M.alu, bev=.001, uv=.3)
        B("front right", (.08575, fy, .056), (.2275, .011, .096), M.alu, bev=.0015, uv=.3)
        B("front bottom", (-.11, fy, .0195), (.164, .011, .023), M.alu, bev=.001, uv=.3)
        B("front top", (-.11, fy, .1025), (.164, .011, .003), M.alu, bev=0, uv=.3)
        B("well back", (-.11, -.1125, .066), (.164, .001, .07), M.slot, bev=0)
        B("cassette shell", (-.11, -.1185, .066), (.10, .009, .063), M.charcoal, bev=.001, uv=.08)
        decal("cassette label", (-.11, -.123, .07), "-Y", (.088, .04), M.cass_label, off=.0001)
        hb = Batch()
        for x in (-.131, -.089):
            hb.cyl((x, -.1232, .072), .0045, .0006, "Y", 16)
        hb.done("cassette hubs", M.slot)
        dd = pivot("CODE.cassette_deck.door", (-.11, -.1245, .032))
        with under(dd):
            fr = Batch()
            fr.box((-.11, -.1265, .0985), (.162, .004, .006)); fr.box((-.11, -.1265, .0365), (.162, .004, .009))
            fr.box((-.1885, -.1265, .0675), (.005, .004, .053)); fr.box((-.0315, -.1265, .0675), (.005, .004, .053))
            fr.done("door frame", M.black, uv=.1)
            B("door window", (-.11, -.1262, .0683), (.153, .0015, .0545), M.smoke, bev=0)
        keys = {}
        for i, nm in enumerate(("rec", "rew", "ff", "stop", "play", "pause")):
            x = -.1783 + i * .0273
            mat_top = M.red if nm == "rec" else M.alu
            if nm in ("stop", "play"):
                p = pivot(f"CODE.cassette_deck.key_{nm}", (x, -.124, .0205))
                keys[nm] = p
                CUR.append(p)
            B(f"key {nm}", (x, -.133, .0205), (.026, .018, .012), M.charcoal, bev=.0015, uv=.06)
            B(f"key {nm} cap", (x, -.1375, .0272), (.0245, .009, .0014), mat_top, bev=.0004, uv=.06)
            if nm in ("stop", "play"):
                CUR.pop()
        mb = Batch()
        for x in (.022, .087):
            mb.box((x, -.1243, .08), (.058, .0006, .033))
        mb.box((.148, -.1243, .088), (.034, .0006, .015))
        mb.cyl((.135, -.1247, .034), .0025, .0012, "Y", 12)
        for k in range(14):
            mb.box((-.13 + k * .02, .095, .1023), (.003, .05, .0008))
        mb.done("panel shadows", M.slot)
        for x in (.022, .087):
            decal("vu meter", (x, -.1249, .08), "-Y", (.054, .029), M.vu, off=0)
        decal("tape counter", (.148, -.1249, .088), "-Y", (.03, .011), M.counter, off=0)
        C("counter reset", (.172, -.1255, .088), .003, .003, M.charcoal, axis="Y", verts=12)
        for x in (.022, .06, .098):
            C("level knob", (x, -.1305, .034), .0105, .013, M.alu, axis="Y", verts=32, bev=.001, uv=.05)
            C("knob cap", (x, -.1372, .034), .0085, .0006, M.charcoal, axis="Y", verts=24)
            B("knob mark", (x, -.1376, .04), (.0012, .0004, .004), M.white_flat, bev=0)
        C("phones jack", (.135, -.1245, .034), .0045, .002, M.steel, axis="Y", verts=16)
        B("power switch", (.178, -.127, .034), (.022, .006, .014), M.charcoal, bev=.0015, uv=.06)
        C("power lamp", (.178, -.1245, .052), .002, .002, M.led_red, axis="Y", verts=10)
        ft = Batch()
        for sx in (-1, 1):
            for sy in (-1, 1):
                ft.cyl((sx * .17, .012 + sy * .1, .004), .012, .008, seg=12)
        ft.done("feet", M.rubber)
        for x, mt in ((.10, M.red), (.12, M.white_flat), (.15, M.red), (.17, M.white_flat)):
            C("rca jack", (x, .1375, .07), .0045, .006, mt, axis="Y", verts=12)
        T("mains cord", [(-.15, .136, .03), (-.155, .16, .02), (-.16, .175, .005), (-.12, .19, .0045)], .003, M.cable, res=3)
        sticker("price tag", (.12, -.05, .102), "+Z", (.035, .022), 1, rot=-.2, fold=.3)

    @later
    def _():
        keyed(keys["stop"], "rotation_euler", [(1, (0, 0, 0)), (4, (.12, 0, 0)), (9, (0, 0, 0))], "CODE.cassette_deck:eject")
        keyed(dd, "rotation_euler", [(1, (0, 0, 0)), (4, (0, 0, 0)), (12, (.38, 0, 0)), (22, (.38, 0, 0)), (30, (0, 0, 0))],
              "CODE.cassette_deck:eject")
        keyed(keys["play"], "rotation_euler", [(1, (0, 0, 0)), (4, (.12, 0, 0)), (12, (0, 0, 0))], "CODE.cassette_deck:play")
    return r


# ============================================================== ITEMS
def build_circuit_board():
    r = root("circuit_board")
    with under(r):
        B("board", (0, 0, .0008), (.20, .12, .0016), M.pcb, bev=.0003, uv=.12)
        g = Batch()
        for i in range(36):
            x = -.085 + (i + (2 if i >= 20 else 0)) * .0026
            g.box((x, -.0558, .00165), (.0018, .0075, .0001))
        for x, y in ((-.094, -.054), (.094, -.054), (-.094, .054), (.094, .054)):
            g.torus((x, y, .0016), .003, .0008, seg=16, mseg=4)
        for i in range(10):
            for j in range(2):
                g.box((-.087 + i * .00254, .043 + j * .00254, .006), (.0006, .0006, .008))
        g.done("gold", M.gold, uv=.05)
        st = Batch()
        for k in range(14):  # QFP leads
            o = -.0124 + k * .0019
            st.box((.035 + o, .012 + .0148, .0018), (.0005, .0026, .0004)); st.box((.035 + o, .012 - .0148, .0018), (.0005, .0026, .0004))
            st.box((.035 + .0148, .012 + o, .0018), (.0026, .0005, .0004)); st.box((.035 - .0148, .012 + o, .0018), (.0026, .0005, .0004))
        for c in range(4):  # DIP legs
            cx = -.055 + c * .03
            for k in range(8):
                for sy in (-1, 1):
                    st.box((cx - .0089 + k * .00254, -.025 + sy * .0042, .0028), (.0012, .0012, .003))
        st.box((.075, -.03, .0034), (.011, .0045, .0036))
        st.cyl((-.08, -.015, .0029), .01, .0026, seg=24)
        for x, y, rr, h in ((.075, .035, .004, .009), (.085, .018, .0035, .008), (.065, .02, .005, .011), (-.01, .045, .004, .009),
                            (.0, -.045, .0035, .008), (.09, -.01, .004, .009)):
            st.cyl((x, y, .0016 + h + .0002), rr * .92, .0004, seg=16)
        st.done("steel parts", M.steel, uv=.05)
        ch = Batch()
        ch.box((.035, .012, .0026), (.028, .028, .002))
        for c in range(4):
            ch.box((-.055 + c * .03, -.025, .0041), (.021, .0072, .0034))
        ch.box((-.035, .015, .0042), (.02, .02, .0024))
        ch.box((-.0745, .0443, .0028), (.0265, .0055, .0025))
        ch.box((-.08, -.015, .0021), (.024, .022, .001))
        ch.done("chips", M.chip)
        B("plcc socket", (-.035, .015, .0025), (.024, .024, .0018), M.white_flat, bev=.0003)
        B("slot connector", (.0, .052, .0038), (.09, .007, .0045), M.white_flat, bev=.0005)
        sl = Batch()
        sl.box((0, .052, .00605), (.084, .0016, .0003))
        for x, y in ((-.094, -.054), (.094, -.054), (-.094, .054), (.094, .054)):
            sl.cyl((x, y, .0013), .0022, .0008, seg=12)
        for c in range(4):
            sl.cyl((-.055 + c * .03 - .0095, -.025, .0059), .0012, .0002, seg=8)
        sl.done("holes", M.slot)
        cp = Batch()
        for x, y, rr, h in ((.075, .035, .004, .009), (.085, .018, .0035, .008), (.065, .02, .005, .011), (-.01, .045, .004, .009),
                            (.0, -.045, .0035, .008), (.09, -.01, .004, .009)):
            cp.cyl((x, y, .0016 + h / 2), rr, h, seg=16)
        cp.done("electrolytics", M.blue_cap)
        rs, cc = Batch(), Batch()
        for k in range(10):
            rs.cyl((-.03 + (k % 5) * .009, -.045 + (k // 5) * .008, .0029), .0011, .0062, "X", 8)
        for k in range(8):
            cc.cyl((.06 + (k % 4) * .006, -.045 + (k // 4) * .007, .0026), .0018, .0012, seg=8)
        rs.done("resistors", M.tan); cc.done("ceramic caps", M.ceramic)
        sk = Batch()
        for x, y, w, d in ((.035, .012, .034, .034), (-.035, .015, .028, .028)):
            for (cx_, cy_, sx, sy) in ((x, y + d / 2, w, .0006), (x, y - d / 2, w, .0006), (x + w / 2, y, .0006, d), (x - w / 2, y, .0006, d)):
                sk.box((cx_, cy_, .00162), (sx, sy, .00005))
        sk.done("silkscreen", M.white_flat)

    return r


def build_ram():
    r = root("ram_stick")
    with under(r):
        B("module board", (0, 0, .0006), (.133, .030, .0012), M.pcb_dark, bev=.0002, uv=.08)
        g = Batch()
        x = -.0625
        while x < .0625:
            if not (-.012 < x < -.008):
                g.box((x, -.0122, .00121), (.0009, .0052, .00005))
            x += .0016
        g.done("contacts", M.gold, uv=.04)
        ch, st, sm = Batch(), Batch(), Batch()
        for i in range(8):
            cx = -.056 + i * .016
            ch.box((cx, .003, .00175), (.011, .0125, .0011))
            for k in range(9):
                for sx in (-1, 1):
                    st.box((cx - .0048 + k * .0012, .003 + sx * .0067, .0013), (.0005, .0012, .0003))
            sm.box((cx - .003, -.0072, .0014), (.002, .0012, .0006)); sm.box((cx + .003, -.0072, .0014), (.002, .0012, .0006))
        ch.done("memory chips", M.chip); st.done("chip leads", M.steel, uv=.04); sm.done("smd parts", M.tan)
        sticker("module label", (.048, .003, .0023), "+Z", (.011, .009), 2)

    return r


def build_adapter():
    r = root("power_adapter")
    with under(r):
        loft("adapter body", [(0, .052, .048, .008), (.004, .054, .050, .009), (.058, .054, .050, .009), (.062, .050, .046, .007)],
             M.white, axis="Z", uv=.1)
        B("socket face", (0, -.0251, .031), (.044, .0008, .044), M.beige_grime, bev=0, uv=.08)
        sl = Batch()
        for sx in (-1, 1):
            sl.cyl((sx * .0105, -.0257, .031), .0019, .0012, "Y", 12)
            sl.box((sx * .0055, -.0257, .031), (.0013, .0012, .0062))
            sl.box((sx * .0065, -.0257, .022), (.0013, .0012, .005), rot=(0, sx * .6, 0))
            sl.box((sx * .0272, 0, .03), (.0008, .011, .03))
            sl.box((sx * .0063, .0252, .035), (.0032, .0008, .0085))
        sl.cyl((0, -.0257, .043), .0018, .0012, "Y", 10)
        sl.done("socket holes", M.slot)
        B("safety slider", (0, -.0258, .0115), (.012, .0012, .004), M.orange, bev=0)
        for sx in (-1, 1):
            B("side slider", (sx * .0278, 0, .03), (.0035, .009, .017), M.orange, bev=.0012)
        pn = pivot("CODE.power_adapter.pins", (0, .025, .035))
        with under(pn):
            for sx in (-1, 1):
                B("plug pin", (sx * .0063, .016, .035), (.0016, .016, .0065), M.steel, bev=.0003)
        sticker("rating label", (0, .0, .062), "+Z", (.03, .02), 3, rot=PI / 2)

    @later
    def _():
        rest = Vector(pn.location)
        keyed(pn, "location", [(1, rest), (15, rest + Vector((0, .017, 0)))], "CODE.power_adapter:pins")
    return r


def _rca_end(base, direction, cols, rng):
    """Molded splitter + three short leads ending in RCA plugs, lying on the table."""
    d = Vector(direction).normalized()
    side = Vector((-d.y, d.x, 0))
    b0 = Vector(base)
    bt = Batch(); bt.between(b0, b0 + d * .02, .0045, .0055, seg=12); bt.done("splitter boot", M.black)
    mats = {"y": M.yellow, "w": M.white_flat, "r": M.red}
    for i, c in enumerate(cols):
        off = (i - 1) * .011
        p0 = b0 + d * .02
        end = b0 + d * .06 + side * off * 1.6
        end.z = .0042
        T("lead", [p0, p0 + d * .012 + side * off * .5, end], .0016, M.cable, res=3)
        pb = Batch()
        pb.between(end, end + d * .022, .0042, .0038, seg=12)
        pb.done("plug body", mats[c])
        ms = Batch()
        ms.between(end + d * .022, end + d * .029, .0034, seg=12)
        ms.between(end + d * .029, end + d * .035, .0009, seg=8)
        ms.done("plug metal", M.steel)


def build_av_cable():
    r = root("cable_coil_av")
    rng = random.Random(7)
    with under(r):
        loops = 3.6; n = int(loops * 10)
        pts = []
        for k in range(n + 1):
            t = k / n; a = 2 * PI * loops * t + .3
            R = .082 - .014 * t + rng.uniform(-.003, .003)
            pts.append((R * math.cos(a), R * math.sin(a), .0032 + .0042 * t * loops + rng.uniform(0, .0015)))
        start = [(.15, -.04, .0035), (.12, -.01, .0034)]
        end = [(-.02, .05, .02), (-.06, .10, .006), (-.10, .12, .0035)]
        T("av cable", start + pts + end, .0029, M.cable, res=3, bres=1)
        _rca_end((.15, -.04, .0045), (.6, -.8, 0), "ywr", rng)
        _rca_end((-.10, .12, .0045), (-.8, .4, 0), "ywr", rng)
    return r


def build_cartridge():
    r = root("game_cartridge")
    cz = .0325
    with under(r):
        rr0, rr1 = (.0055, .003, .0015, .0015), (.006, .0035, .002, .002)
        loft("cart shell", [(-.00425, .0555, .0635, rr0, 0, cz), (-.0036, .057, .065, rr1, 0, cz), (.0036, .057, .065, rr1, 0, cz),
                            (.00425, .0555, .0635, rr0, 0, cz)], M.grey, uv=.08)
        dk = F("code grey shadow", (.22, .22, .22), .6)
        B("label recess", (0, -.00435, .027), (.0478, .0004, .0398), dk, bev=0)
        decal("label", (0, -.0047, .027), "-Y", (.046, .038), M.cart_label, off=0)
        gr = Batch()
        for k in range(5):
            gr.box((0, -.0043, .0505 + k * .0022), (.040, .0006, .0008))
        gr.box((0, -.0044, .0042), (.004, .0004, .004), rot=(0, .785, 0))
        gr.box((0, .00435, .022), (.04, .0004, .024))
        gr.done("molded grooves", dk)
        C("back screw", (0, .0044, .045), .0021, .0008, M.steel, axis="Y", verts=12)
        B("connector opening", (0, 0, .0006), (.05, .0055, .0012), M.slot, bev=0)
    return r


def build_cassette():
    r = root("audio_cassette")
    with under(r):
        loft("cassette shell", [(0, .0995, .0625, .0025), (.0006, .1002, .0632, .003), (.0116, .1002, .0632, .003),
                                (.0122, .0995, .0625, .0025)], M.clear, axis="Z", uv=.08)
        hubs = {}
        for side, rr in ((-1, .019), (1, .0135)):
            x = side * .021
            nm = "hub_l" if side < 0 else "hub_r"
            hubs[nm] = p = pivot(f"CODE.audio_cassette.{nm}", (x, .004, .0061))
            with under(p):
                C("tape pack", (x, .004, .0061), rr, .0060, M.tape_brown, verts=32)
                C("hub", (x, .004, .0061), .0068, .0064, M.white_flat, verts=20)
                C("hub hole", (x, .004, .0094), .0042, .0004, M.slot, verts=16)
                th = Batch()
                for k in range(6):
                    a = k * PI / 3
                    th.box((x + .0036 * math.cos(a), .004 + .0036 * math.sin(a), .0065), (.0012, .0012, .0062), rot=(0, 0, a))
                th.done("hub teeth", M.white_flat)
        B("tape run", (0, -.0285, .0061), (.068, .0004, .0038), M.tape_brown, bev=0)
        gd = Batch()
        for x, y in ((-.034, -.026), (.034, -.026), (-.0215, -.0275), (.0215, -.0275)):
            gd.cyl((x, y, .0061), .0024, .007, seg=12)
        gd.done("tape guides", M.white_flat)
        B("pressure pad", (0, -.0272, .0061), (.006, .0018, .003), M.felt, bev=0)
        B("pad spring", (0, -.0255, .0061), (.008, .0012, .0026), M.steel, bev=0)
        sc = Batch()
        for x, y in ((-.046, -.028), (.046, -.028), (-.046, .028), (.046, .028), (0, -.026)):
            sc.cyl((x, y, .01225), .0016, .0006, seg=10)
        sc.done("screws", M.steel)
        B("head plate", (0, -.0255, .01245), (.052, .010, .0004), M.clear, bev=0, uv=.05)
        label_quads("label", (-.045, -.012, .045, .028),
                    [(-.045, .013, .045, .028), (-.045, -.012, .045, -.002), (-.045, -.002, -.031, .013), (.031, -.002, .045, .013)],
                    .01235, M.cass_label)

    @later
    def _():
        for nm in ("hub_l", "hub_r"):
            keyed(hubs[nm], "rotation_euler", [(1, (0, 0, 0)), (30, (0, 0, -2 * PI))], "CODE.audio_cassette:spin")
    return r


def build_soldering_iron():
    r = root("soldering_iron")
    with under(r):
        loft("stand base", [(0, .14, .10, .012), (.011, .14, .10, .012), (.015, .132, .092, .01)], M.black_metal, axis="Z", uv=.15)
        B("sponge tray", (-.035, 0, .0156), (.06, .075, .0012), M.slot, bev=0)
        B("sponge", (-.035, 0, .0195), (.054, .068, .008), M.sponge, bev=.002, uv=.06)
        residue("burn a", (-.04, .01, .0236), "+Z", .02, seed=19, mat=M.burn)
        residue("burn b", (-.025, -.015, .0236), "+Z", .012, seed=20, mat=M.burn)
        d = Vector((-.3, .55, -.78)).normalized()
        S0 = Vector((.035, 0., .095))
        e1 = d.orthogonal().normalized(); e2 = d.cross(e1)
        pts = []
        for k in range(71):
            t = k / 70; a = 2 * PI * 7 * t
            c = S0 + d * (.07 * t)
            rr = .017 - .009 * t
            pts.append(c + (e1 * math.cos(a) + e2 * math.sin(a)) * rr)
        T("holder spring", pts, .0011, M.steel, res=2, bres=1)
        rd = Batch()
        endc = S0 + d * .07
        rd.between((.02, .035, .015), endc + Vector((0, 0, -.006)), .0022, seg=8)
        rd.between((.045, -.005, .015), S0 + Vector((0, 0, -.016)), .0022, seg=8)
        rd.torus(S0, .0175, .0016, d, seg=24, mseg=5)
        rd.cyl((.02, .035, .0155), .005, .002, seg=10); rd.cyl((.045, -.005, .0155), .005, .002, seg=10)
        rd.done("holder rods", M.steel)

        def Pt(s):
            return S0 + d * s
        ib = Batch(); ib.between(Pt(.094), Pt(.077), .0003, .0026, seg=12); ib.done("iron tip", M.copper)
        sh = Batch()
        sh.between(Pt(.077), Pt(-.012), .0032, seg=14)
        sh.between(Pt(-.012), Pt(-.022), .006, .0055, seg=16)
        sh.done("iron shaft", M.steel)
        hd = Batch()
        hd.between(Pt(-.022), Pt(-.118), .0095, .0108, seg=20)
        hd.between(Pt(-.118), Pt(-.124), .0108, .008, seg=20)
        hd.done("iron handle", M.charcoal, uv=.06)
        gp = Batch()
        for k in range(7):
            gp.torus(Pt(-.035 - k * .009), .0098 + k * .0001, .0011, d, seg=20, mseg=5)
        gp.between(Pt(-.124), Pt(-.15), .0065, .0035, seg=14)
        gp.done("grip rings", M.rubber, uv=.05)
        T("iron cable", [Pt(-.15), Pt(-.165) + Vector((0, 0, -.004)), (.11, -.10, .15), (.15, -.06, .05), (.16, 0, .006),
                         (.15, .08, .0045), (.10, .12, .0045)], .0028, M.cable, res=4, bres=1)
    return r


def build_toggle_box():
    r = root("toggle_box")
    with under(r):
        loft("box body", [(0, .10, .065, .003), (.052, .10, .065, .003)], M.grey_metal, axis="Z", uv=.12)
        loft("box lid", [(.052, .1012, .0662, .0032), (.0575, .1012, .0662, .0032), (.0585, .1, .065, .0028)], M.grey_metal, axis="Z", uv=.12)
        sc, sl = Batch(), Batch()
        for sx in (-1, 1):
            for sy in (-1, 1):
                sc.cyl((sx * .045, sy * .0285, .0588), .0025, .0012, seg=12)
                sl.box((sx * .045, sy * .0285, .0595), (.0035, .0006, .0004), rot=(0, 0, .5 * sx))
        sc.done("lid screws", M.steel)
        B("rocker bezel", (-.02, -.0337, .03), (.024, .0028, .016), M.black, bev=.001, uv=.05)
        sw = pivot("CODE.toggle_box.switch", (-.02, -.0352, .03))
        with under(sw):
            B("rocker", (-.02, -.0372, .03), (.019, .004, .0125), M.red_switch, bev=.0016)
            B("rocker mark", (-.02, -.0395, .035), (.006, .0004, .0012), M.white_flat, bev=0)
        C("pilot bezel", (.02, -.0335, .034), .0062, .002, M.steel, axis="Y", verts=20)
        S("pilot lens", (.02, -.0347, .034), .0048, M.lamp_red, scale=(1, .7, 1), seg=16)
        for x, mt in ((.012, M.red), (.03, M.black)):
            C("banana jack", (x, -.0355, .014), .0042, .006, mt, axis="Y", verts=16, bev=.0008, uv=.04)
            sl.cyl((x, -.0386, .014), .0016, .0004, "Y", 10)
        C("toggle nut", (.025, .012, .0595), .0055, .003, M.steel, verts=6)
        tb = Batch(); tb.between((.025, .012, .061), (.029, .006, .077), .0016, .0011, seg=10); tb.done("toggle bat", M.steel)
        C("knob skirt", (-.025, .008, .0592), .011, .0015, M.alu, verts=24, uv=.04)
        C("knob", (-.025, .008, .0645), .009, .009, M.black, verts=24, bev=.0012, uv=.04)
        B("knob pointer", (-.025, .0015, .0691), (.0012, .006, .0004), M.white_flat, bev=0)
        C("cable gland", (.03, .0355, .025), .005, .006, M.black, axis="Y", verts=12)
        sl.done("details", M.slot)
        T("lead cable", [(.03, .038, .025), (.032, .05, .02), (.035, .065, .004), (.06, .09, .0035)], .0025, M.cable, res=3)
        sticker("tested", (-.02, -.0325, .011), "-Y", (.03, .01), 0, rot=.03, fold=.3)
        sticker("price tag", (.02, .01, .0585), "+Z", (.022, .016), 1, rot=.4)

    @later
    def _():
        keyed(sw, "rotation_euler", [(1, (-.2, 0, 0)), (8, (.2, 0, 0))], "CODE.toggle_box:switch")
    return r


def build_speaker():
    r = root("speaker_small")
    with under(r):
        loft("cabinet", [(0, .118, .108, .007), (.004, .12, .11, .008), (.176, .12, .11, .008), (.18, .116, .106, .006)],
             M.speaker_grey, axis="Z", uv=.2)
        loft("baffle", [(-.0548, .112, .172, .006, 0, .09), (-.0575, .110, .17, .005, 0, .09)], M.charcoal, uv=.15)
        C("woofer grille", (0, -.0583, .075), .045, .0016, M.perf, axis="Y", verts=48, uv=.03)
        TOR("woofer rim", (0, -.0587, .075), .0455, .0018, M.charcoal, axis="Y")
        C("tweeter grille", (0, -.0583, .145), .014, .0016, M.perf, axis="Y", verts=32, uv=.03)
        TOR("tweeter rim", (0, -.0587, .145), .0145, .0013, M.charcoal, axis="Y")
        C("port", (.036, -.0581, .142), .0065, .0012, M.slot, axis="Y", verts=16)
        B("terminal plate", (0, .0555, .04), (.04, .002, .03), M.black, bev=.0005, uv=.05)
        for x, mt in ((-.008, M.red), (.008, M.black)):
            C("terminal", (x, .058, .04), .004, .005, mt, axis="Y", verts=12)
        ft = Batch()
        for sx in (-1, 1):
            for sy in (-1, 1):
                ft.cyl((sx * .045, sy * .04, .0015), .006, .003, seg=10)
        ft.done("feet", M.rubber)
        T("speaker wire", [(0, .06, .04), (0, .075, .025), (.01, .085, .0035), (.05, .1, .003)], .002, M.cable, res=3)
        sticker("rating plate", (0, .055, .12), "+Y", (.04, .04), 3)
        sticker("price tag", (.02, .0, .18), "+Z", (.03, .02), 1, rot=.3, fold=.25)
    return r


# ============================================================== PROPS
def build_cable_tangle():
    r = root("cable_tangle")
    rng = random.Random(11)
    with under(r):
        pl = Batch()
        for k in range(13):
            x, y = rng.uniform(-.1, .1), rng.uniform(-.07, .07); a = rng.uniform(0, 2 * PI)
            pts = []
            for j in range(9):
                a += rng.uniform(-1.6, 1.6)
                x = max(-.17, min(.17, x + math.cos(a) * .05)); y = max(-.12, min(.12, y + math.sin(a) * .05))
                core = max(0, 1 - math.hypot(x / .17, y / .12))
                z = .0045 + (rng.uniform(.004, .05) * core if 0 < j < 8 else 0)
                pts.append((x, y, z))
            T(f"cable {k}", pts, rng.uniform(.0024, .0045), M.cable if k % 4 else M.cable_grey, res=3, bres=1)
            if k % 2 == 0:
                p = Vector(pts[-1]); q = Vector(pts[-2]); d = (p - q).normalized()
                pl.between(p, p + d * .025, .006, .005, seg=8)
        pl.done("plugs", M.black)
    return r


def build_case_stack():
    r = root("cartridge_case_stack")
    rng = random.Random(5)
    with under(r):
        z = 0
        for k in range(5):
            rot = rng.uniform(-.14, .14); ox, oy = rng.uniform(-.006, .006), rng.uniform(-.006, .006)
            cs, sn = math.cos(rot), math.sin(rot)

            def at(dx, dy, zz):
                return (ox + dx * cs - dy * sn, oy + dx * sn + dy * cs, zz)
            B("case", at(0, 0, z + .0085), (.11, .07, .0165), M.case_clear, bev=.001, rot=(0, 0, rot), uv=.1)
            B("cassette", at(.002, 0, z + .0075), (.1, .063, .011), M.charcoal, bev=.0008, rot=(0, 0, rot), uv=.08)
            B("cassette label", at(.002, .012, z + .01305), (.08, .022, .0003), M.paper_flat, bev=0, rot=(0, 0, rot))
            B("j-card", at(0, 0, z + .0156), (.105, .066, .0006), M.jc[k % 4], bev=0, rot=(0, 0, rot))
            B("j-card title", at(.005, .016, z + .0160), (.07, .012, .0003), M.white_flat, bev=0, rot=(0, 0, rot))
            B("spine", at(-.0528, 0, z + .0085), (.0008, .066, .0145), M.jc[(k + 1) % 4], bev=0, rot=(0, 0, rot))
            z += .0168
    return r


def build_parts_bin():
    r = root("parts_bin")
    rng = random.Random(3)
    with under(r):
        B("bin floor", (0, 0, .003), (.30, .20, .006), M.blue, bev=.002, uv=.2)
        B("bin back", (0, .097, .063), (.30, .006, .114), M.blue, bev=.002, uv=.2)
        B("bin front", (0, -.097, .033), (.30, .006, .054), M.blue, bev=.002, uv=.2)
        for sx in (-1, 1):
            x0, x1 = sx * .147 - .003, sx * .147 + .003
            prof = [(-.1, .0), (.1, .0), (.1, .12), (-.1, .06)]
            vs = [(x0, y, z) for y, z in prof] + [(x1, y, z) for y, z in prof]
            mesh_obj("bin side", vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)],
                     M.blue, uv=.2, recalc=True)
        B("label holder", (0, -.1012, .042), (.08, .002, .022), M.blue, bev=.0008, uv=.1)
        decal("bin label", (0, -.1022, .042), "-Y", (.07, .018), M.bin_label, off=.0001)
        bats = {k: Batch() for k in ("chip", "tan", "blue", "steel", "black", "pcb", "red")}
        for i in range(80):
            x, y = rng.uniform(-.135, .135), rng.uniform(-.085, .085)
            heap = .006 + .03 * (1 - abs(x) / .15) * (.6 + .4 * (y + .1) / .2)
            z = .006 + rng.uniform(.0, heap)
            a = rng.uniform(0, PI)
            kind = rng.choice(("chip", "chip", "tan", "blue", "steel", "steel", "black", "pcb", "red"))
            if kind == "chip":
                bats[kind].box((x, y, z), (.018, .007, .004), rot=(rng.uniform(-.4, .4), rng.uniform(-.4, .4), a))
            elif kind == "tan":
                bats[kind].cyl((x, y, z), .0014, .007, rot=(PI / 2, 0, a), seg=8)
            elif kind == "blue":
                bats[kind].cyl((x, y, z), .004, .009, rot=(rng.uniform(0, PI), 0, a), seg=10)
            elif kind == "steel":
                bats[kind].cyl((x, y, z), .0018, .009, rot=(rng.uniform(0, PI), 0, a), seg=6)
            elif kind == "black":
                bats[kind].cyl((x, y, z), .007, .008, rot=(rng.uniform(-.5, .5), 0, a), seg=12)
            elif kind == "pcb":
                bats[kind].box((x, y, z), (.035, .022, .0016), rot=(rng.uniform(-.5, .5), rng.uniform(-.5, .5), a))
            else:
                bats[kind].cyl((x, y, z), .0025, .006, rot=(rng.uniform(0, PI), 0, a), seg=8)
        mats = {"chip": M.chip, "tan": M.tan, "blue": M.blue_cap, "steel": M.steel, "black": M.black, "pcb": M.pcb, "red": M.led_off}
        for k, bt in bats.items():
            bt.done(f"bin {k}", mats[k], uv=.08)
        sticker("price tag", (.1, -.1005, .02), "-Y", (.025, .016), 1, rot=-.2)
    return r


# ============================================================== registry / manifest
BUILDERS = [
    ("crt_monitor", build_crt, {"label": "CRT 모니터", "role": "hero", "display": ["shelf", "counter", "table", "floor"],
                                "clips": [{"name": "CODE.crt_monitor:power", "trigger": "click", "label": "전원 버튼"},
                                          {"name": "CODE.crt_monitor:tilt", "trigger": "toggle", "label": "화면 기울이기"}]}),
    ("desktop_case", build_desktop, {"label": "데스크톱 본체", "role": "hero", "display": ["shelf", "counter", "table", "floor"],
                                     "clips": [{"name": "CODE.desktop_case:eject", "trigger": "click", "label": "플로피 꺼내기"},
                                               {"name": "CODE.desktop_case:tray", "trigger": "toggle", "label": "트레이 열기"}]}),
    ("keyboard", build_keyboard, {"label": "기계식 키보드", "role": "hero", "display": ["counter", "table", "shelf"],
                                  "clips": [{"name": "CODE.keyboard:type", "trigger": "click", "label": "키 누르기"}]}),
    ("handheld_console", build_handheld, {"label": "휴대용 게임기", "role": "hero", "display": ["counter", "shelf", "table"],
                                          "pose": "upright, screen faces front",
                                          "clips": [{"name": "CODE.handheld_console:press", "trigger": "click", "label": "버튼 누르기"}]}),
    ("camcorder", build_camcorder, {"label": "캠코더", "role": "hero", "display": ["shelf", "counter", "table"],
                                    "clips": [{"name": "CODE.camcorder:tape_door", "trigger": "toggle", "label": "테이프 덮개 열기"},
                                              {"name": "CODE.camcorder:lcd", "trigger": "toggle", "label": "화면 펼치기"}]}),
    ("microwave", build_microwave, {"label": "전자레인지", "role": "hero", "display": ["shelf", "floor", "counter"],
                                    "clips": [{"name": "CODE.microwave:door", "trigger": "toggle", "label": "문 열기"},
                                              {"name": "CODE.microwave:dial", "trigger": "click", "label": "다이얼 돌리기"}]}),
    ("cassette_deck", build_deck, {"label": "카세트 데크", "role": "hero", "display": ["shelf", "counter", "table"],
                                   "clips": [{"name": "CODE.cassette_deck:eject", "trigger": "click", "label": "꺼내기"},
                                             {"name": "CODE.cassette_deck:play", "trigger": "click", "label": "재생 버튼"}]}),
    ("circuit_board", build_circuit_board, {"label": "회로 기판", "role": "item", "display": ["counter", "table", "shelf"],
                                            "pose": "flat, components up", "clips": []}),
    ("ram_stick", build_ram, {"label": "메모리 모듈", "role": "item", "display": ["counter", "table"], "pose": "flat", "clips": []}),
    ("power_adapter", build_adapter, {"label": "멀티 어댑터", "role": "item", "display": ["counter", "table", "shelf"],
                                      "clips": [{"name": "CODE.power_adapter:pins", "trigger": "toggle", "label": "플러그 핀 꺼내기"}]}),
    ("cable_coil_av", build_av_cable, {"label": "AV 케이블", "role": "item", "display": ["counter", "table", "shelf"], "clips": []}),
    ("game_cartridge", build_cartridge, {"label": "게임 카트리지", "role": "item", "display": ["shelf", "counter", "table"],
                                         "pose": "upright, label faces front", "clips": []}),
    ("audio_cassette", build_cassette, {"label": "카세트테이프", "role": "item", "display": ["counter", "table", "shelf"],
                                        "pose": "flat, label up",
                                        "clips": [{"name": "CODE.audio_cassette:spin", "trigger": "click", "label": "릴 돌리기"}]}),
    ("soldering_iron", build_soldering_iron, {"label": "인두와 거치대", "role": "item", "display": ["counter", "table"], "clips": []}),
    ("toggle_box", build_toggle_box, {"label": "스위치 박스", "role": "item", "display": ["counter", "table", "shelf"],
                                      "clips": [{"name": "CODE.toggle_box:switch", "trigger": "toggle", "label": "스위치 켜기"}]}),
    ("speaker_small", build_speaker, {"label": "소형 스피커", "role": "item", "display": ["shelf", "counter", "floor"], "clips": []}),
    ("cable_tangle", build_cable_tangle, {"label": "엉킨 케이블", "role": "prop", "display": ["table", "floor", "counter"], "clips": []}),
    ("cartridge_case_stack", build_case_stack, {"label": "케이스 더미", "role": "prop", "display": ["shelf", "counter", "table"], "clips": []}),
    ("parts_bin", build_parts_bin, {"label": "부품 통", "role": "prop", "display": ["shelf", "counter", "table", "floor"], "clips": []}),
]
BUDGET = {"hero": 40000, "item": 12000, "prop": 5000}


def shot(root_name, suffix, frame=1, direction=(.55, -1.1, .55), dist=1.0, res=(900, 900), samples=32):
    s = bpy.context.scene
    s.frame_set(frame)
    r = bpy.data.objects[root_name]
    lo, hi = m.bounds(r)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    size = max(hi[i] - lo[i] for i in range(3))
    cam = s.camera
    cam.location = c + Vector(direction) * size * 1.6 * dist
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = str(m.ROOT / "previews" / f"{KIT}__{root_name.split('.')[-1]}_{suffix}.png")
    bpy.ops.render.render(write_still=True)
    s.frame_set(1)


def main():
    m.reset()
    bpy.context.scene.render.fps = 30  # CONTRACT: clips are authored at 30 fps (factory default is 24)
    bpy.context.scene.render.fps_base = 1
    build_materials()
    roots, tris, man = [], {}, {}
    for name, fn, meta in BUILDERS:
        if ONLY and name not in ONLY:
            continue
        LATER.clear()
        CUR.clear()
        r = fn()
        consolidate(r)
        settle(r)
        CUR.append(r)
        for f in LATER:
            f()
        CUR.clear()
        tris[r.name] = tri_count(r)
        man[r.name] = dict(meta, tris=tris[r.name])
        roots.append(r)
        print(f"BUILT {r.name} tris={tris[r.name]} budget={BUDGET[meta['role']]}", flush=True)
    res, step, cols = m.export(KIT, roots, man, meta={"shop": "CODE", "fps": 30})
    for v in res["variants"]:
        print("VARIANT", v["node"], v["size"], v["tris"], v["parts"], [c["name"] for c in v["clips"]], flush=True)
    print("GLB_BYTES", res["bytes"], flush=True)
    if "noprev" in OPT:
        return
    try:  # use the GPU when available (falls back to CPU silently)
        cp = bpy.context.preferences.addons["cycles"].preferences
        for dev in ("OPTIX", "CUDA"):
            try:
                cp.compute_device_type = dev
                cp.get_devices()
                if any(d.type == dev for d in cp.devices):
                    for d in cp.devices:
                        d.use = d.type == dev
                    bpy.context.scene.cycles.device = "GPU"
                    break
            except Exception:
                pass
    except Exception:
        pass
    m.preview(KIT, step, cols, res=(1600, 1000), samples=24)
    bpy.context.scene.camera.data.clip_start = .005
    heroes = [n for n, _, mt in BUILDERS if mt["role"] == "hero" and (not ONLY or n in ONLY)]
    for n in heroes:
        m.closeup(KIT, f"CODE.{n}", res=(900, 900), samples=32)
    if "items" in OPT:
        for n, _, mt in BUILDERS:
            if mt["role"] != "hero" and (not ONLY or n in ONLY):
                m.closeup(KIT, f"CODE.{n}", res=(600, 600), samples=24)
    if "detail" in OPT:
        for n, d, dist in (("keyboard", (.25, -.7, .8), .5), ("camcorder", (-.9, -.6, .5), .9), ("crt_monitor", (.0, -1.2, .25), .75)):
            if not ONLY or n in ONLY:
                shot(f"CODE.{n}", "detail", 1, direction=d, dist=dist, res=(800, 800), samples=24)
    if "open" in OPT:
        for n, fr in (("desktop_case", 30), ("camcorder", 24), ("microwave", 30)):
            if not ONLY or n in ONLY:
                shot(f"CODE.{n}", "open", fr, direction=(-.7, -1.0, .6), res=(700, 700), samples=24)


main()
