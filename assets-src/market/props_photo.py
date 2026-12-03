"""Gleora market — PHOTO shop prop kit (cameras, lenses, film, prints).

Run headless (see CONTRACT.md):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_photo.py -- [render=all|heroes|none] [shots=name,name]

Output: src/assets/market/props_photo.glb + .json, assets-src/market/blend/props_photo.blend,
previews in assets-src/market/previews/props_photo*.png.

All objects are generic and unbranded. Text on objects is only numbers / "ISO 400" style marks.
Blender: Z-up, object front looks -Y. Every variant root "PHOTO.<variant>" has its origin at the
bottom centre of its bounding box. Moving parts are empties "PHOTO.<variant>.<part>" placed on the
hinge / spindle; static meshes are merged per material under each owner node to keep draw calls low.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

KIT = "props_photo"
PI = math.pi
TAU = 2 * math.pi
rad = math.radians

# ====================================================================== textures / presets

S, C, MIX, FBM = m._smooth, m._col, m._mix, m.fbm


@m.preset
def photo_chrome(n, rng, color=(.66, .66, .64)):
    brush = FBM(n, 6, rng, 4, sx=.08, sy=3)
    grime = S(FBM(n, 4, rng, 5), .62, .92)
    pits = S(FBM(n, 140, rng, 1), .80, .86)
    sc = m._scratches(n, rng, 45)
    alb = C(color) * (.92 + .1 * brush[..., None]) * (1 - .22 * grime[..., None]) * (1 - .22 * pits[..., None])
    rough = .13 + .10 * brush + .22 * grime + .12 * sc + .15 * pits
    return alb, rough, brush * .1 - sc * .12 - pits * .1


@m.preset
def photo_blackpaint(n, rng, color=(.024, .023, .022)):
    region = S(FBM(n, 3, rng, 3), .52, .72)
    chips = S(FBM(n, 26, rng, 3), .66, .70) * region
    sc = m._scratches(n, rng, 40)
    rub = S(FBM(n, 3, rng, 4), .5, .8)
    paint = C(color) * (.85 + .3 * FBM(n, 40, rng, 2)[..., None])
    brass = C((.46, .38, .23)) * (.75 + .35 * FBM(n, 24, rng, 3)[..., None])
    t = np.clip(chips + sc * .45, 0, 1)
    alb = MIX(paint + .02 * rub[..., None], brass, t)
    rough = .44 - .14 * rub + .06 * FBM(n, 30, rng, 2) - .12 * t
    return alb, rough, -t * .3 - sc * .1 + .04 * FBM(n, 40, rng, 2), t


@m.preset
def photo_leatherette(n, rng, color=(.03, .028, .026)):
    pebble = FBM(n, 90, rng, 2)
    wear = S(FBM(n, 5, rng, 4), .62, .85)
    alb = C(color) * (.8 + .4 * pebble[..., None]) + C((.035, .03, .025)) * wear[..., None]
    return alb, .66 - .12 * wear - .06 * pebble, pebble * .8


@m.preset
def photo_plastic(n, rng, color=(.83, .79, .69)):
    tone = FBM(n, 2, rng, 3)
    grime = S(FBM(n, 10, rng, 4), .62, .85)
    sc = m._scratches(n, rng, 25)
    alb = C(color) * (1 - .06 * tone[..., None]) * (1 - .12 * grime[..., None])
    return alb, .42 + .1 * grime + .1 * sc, FBM(n, 70, rng, 2) * .12 - sc * .08


@m.preset
def photo_wood(n, rng, color=(.34, .15, .08)):
    fine = FBM(n, 6, rng, 5, sx=.12, sy=8)
    fig = FBM(n, 2, rng, 4, sx=.3, sy=2)
    lines = S(np.abs(np.sin((fine * 6 + fig * 3) * math.pi)), .0, .25)
    pores = S(FBM(n, 60, rng, 2, sx=.2, sy=6), .62, .75)
    alb = C(color) * (.78 + .22 * fig[..., None] + .12 * fine[..., None]) * (1 - .25 * (1 - lines)[..., None]) * (1 - .2 * pores[..., None])
    wear = S(FBM(n, 4, rng, 4), .62, .8)
    alb = alb + C((.10, .06, .03)) * wear[..., None]
    return alb, .38 + .12 * fine + .25 * wear + .1 * pores, fine * .25 - pores * .2


@m.preset
def photo_brass(n, rng, color=(.66, .50, .27)):
    tarn = S(FBM(n, 5, rng, 5), .5, .8)
    sc = m._scratches(n, rng, 50)
    alb = C(color) * (.9 + .15 * FBM(n, 30, rng, 2)[..., None]) * (1 - .32 * tarn[..., None])
    alb = MIX(alb, C((.30, .32, .22)), .18 * S(FBM(n, 12, rng, 3), .7, .8))
    return alb, .26 + .25 * tarn + .1 * sc, -sc * .15


@m.preset
def photo_gilt(n, rng, color=(.80, .60, .26)):
    wear = S(FBM(n, 7, rng, 6), .64, .71)
    under = MIX(C((.48, .17, .08)), C((.86, .80, .66)), S(FBM(n, 10, rng, 3), .4, .7))
    gold = C(color) * (.75 + .35 * FBM(n, 20, rng, 3)[..., None])
    grime = S(FBM(n, 4, rng, 5), .5, .85)
    alb = MIX(gold, under, wear) * (1 - .4 * grime[..., None])
    return alb, .28 + .3 * grime + .5 * wear, -wear * .4 + FBM(n, 30, rng, 3) * .2, 1 - wear


@m.preset
def photo_bellows(n, rng, color=(.21, .045, .035)):
    grain = FBM(n, 70, rng, 3)
    wear = S(FBM(n, 5, rng, 5), .6, .82)
    alb = C(color) * (.75 + .4 * grain[..., None]) + C((.10, .06, .04)) * wear[..., None]
    return alb, .58 + .15 * grain - .12 * wear, grain * .5


@m.preset
def photo_leather(n, rng, color=(.40, .22, .11)):
    grain = FBM(n, 60, rng, 3)
    scuff = S(FBM(n, 5, rng, 5), .62, .82)
    dark = S(FBM(n, 2, rng, 4), .45, .8)
    alb = C(color) * (.8 + .3 * grain[..., None]) * (1 - .3 * dark[..., None]) + C((.12, .09, .06)) * scuff[..., None]
    return alb, .5 + .15 * grain + .2 * scuff, grain * .6 - scuff * .2


@m.preset
def photo_zinc(n, rng, color=(.62, .63, .62)):
    sp = np.floor(FBM(n, 7, rng, 3) * 7) / 7
    grime = S(FBM(n, 4, rng, 5), .55, .85)
    alb = C(color) * (.85 + .2 * sp[..., None]) * (1 - .35 * grime[..., None])
    sc = m._scratches(n, rng, 40)
    return alb, .32 + .2 * sp + .3 * grime + .15 * sc, sp * .1 - sc * .15


_MC = {}


def ppbr(name, kind, color=None, metal=0.0, seed=1, size=256, normal=.5, rough_scale=1.0):
    """Like market_core.pbr but normal maps saved as JPEG (smaller GLB) and optional metal map."""
    if name in _MC:
        return _MC[name]
    rng = np.random.default_rng(seed)
    fn = m.PRESETS[kind]
    out = fn(size, rng, color) if color is not None else fn(size, rng)
    alb, rough, h = out[:3]
    metal_map = out[3] if len(out) > 3 else None
    alb = np.clip(alb, 0, 1)
    rough = np.clip(rough * rough_scale, .05, 1)
    tag = name.replace(" ", "_")
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = m._save(f"{tag}_albedo", alb)
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    mm = np.clip(metal_map, 0, 1) if metal_map is not None else np.full(rough.shape, float(metal))
    orm = np.stack([np.ones_like(rough), rough, mm], -1)
    ir = nt.nodes.new("ShaderNodeTexImage"); ir.image = m._save(f"{tag}_orm", orm, True)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ir.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bs.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bs.inputs["Metallic"])
    if normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "JPEG")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    mt.diffuse_color = (*np.clip(alb.mean((0, 1)), 0, 1), 1)
    _MC[name] = mt
    return mt


def fl(name, col, metal=0.0, rough=.5, alpha=None):
    if name not in _MC:
        _MC[name] = m.flat(name, col, metal, rough, alpha)
    return _MC[name]


def imat(name, arr, rough=.5, metal=0.0):
    if name in _MC:
        return _MC[name]
    mt = m.image_mat(name, np.clip(arr, 0, 1), rough)
    mt.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = metal
    mt.diffuse_color = (*np.clip(np.asarray(arr)[..., :3].mean((0, 1)), 0, 1), 1)
    _MC[name] = mt
    return mt


# ---------------------------------------------------------------- tiny bitmap font + drawing

_F = {
    '0': "01110 10001 10011 10101 11001 10001 01110", '1': "00100 01100 00100 00100 00100 00100 01110",
    '2': "01110 10001 00001 00010 00100 01000 11111", '3': "11110 00001 00001 01110 00001 00001 11110",
    '4': "00010 00110 01010 10010 11111 00010 00010", '5': "11111 10000 11110 00001 00001 10001 01110",
    '6': "00110 01000 10000 11110 10001 10001 01110", '7': "11111 00001 00010 00100 01000 01000 01000",
    '8': "01110 10001 10001 01110 10001 10001 01110", '9': "01110 10001 10001 01111 00001 00010 01100",
    '.': "00000 00000 00000 00000 00000 01100 01100", '/': "00001 00010 00010 00100 01000 01000 10000",
    ':': "00000 01100 01100 00000 01100 01100 00000", '-': "00000 00000 00000 01110 00000 00000 00000",
    '=': "00000 00000 11111 00000 11111 00000 00000", '>': "01000 00100 00010 00001 00010 00100 01000",
    'I': "01110 00100 00100 00100 00100 00100 01110", 'S': "01111 10000 10000 01110 00001 00001 11110",
    'O': "01110 10001 10001 10001 10001 10001 01110", 'B': "11110 10001 10001 11110 10001 10001 11110",
    'f': "00110 01001 01000 11100 01000 01000 01000", 'm': "00000 00000 11010 10101 10101 10001 10001",
    'Q': "00000 00000 01010 10101 01010 00000 00000", 'x': "00000 00000 10001 01010 00100 01010 10001",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}
_GL = {k: np.array([[c == '1' for c in row] for row in v.split()], float) for k, v in _F.items()}


def glyphs(s, sc=1, sy=None):
    sy = sy or sc
    out = np.zeros((7, max(1, len(s) * 6 - 1)))
    for i, ch in enumerate(s):
        out[:, i * 6:i * 6 + 5] = _GL.get(ch, _GL[' '])
    out = np.kron(out, np.ones((sy, sc)))
    k = max(1, min(sc, sy) // 2)
    p = np.pad(out, k + 1)
    for _ in range(k):
        p = (p + np.roll(p, 1, 0) + np.roll(p, -1, 0) + np.roll(p, 1, 1) + np.roll(p, -1, 1)) / 5
    if k == 1:
        return p * 1.4
    return S(p, .3, .6)


def put(img, mask, cx, cy, col):
    mask = np.clip(mask, 0, 1)
    mh, mw = mask.shape
    H, W = img.shape[:2]
    x0, y0 = int(round(cx - mw / 2)), int(round(cy - mh / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + mw), min(H, y0 + mh)
    if xa >= xb or ya >= yb:
        return
    mk = mask[ya - y0:yb - y0, xa - x0:xb - x0][..., None]
    img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - mk) + np.array(col)[None, None, :] * mk


def put_rot(img, mask, cx, cy, ang, col):
    """Stamp mask centred at (cx,cy), rotated clockwise by ang (image y down)."""
    mask = np.clip(mask, 0, 1)
    mh, mw = mask.shape
    H, W = img.shape[:2]
    R = int(math.hypot(mh, mw) / 2) + 2
    y0, y1, x0, x1 = max(0, int(cy) - R), min(H, int(cy) + R), max(0, int(cx) - R), min(W, int(cx) + R)
    if y0 >= y1 or x0 >= x1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    dx, dy = xx - cx, yy - cy
    c, s = math.cos(ang), math.sin(ang)
    lx = c * dx + s * dy + mw / 2
    ly = -s * dx + c * dy + mh / 2
    ok = (lx >= 0) & (lx < mw) & (ly >= 0) & (ly < mh)
    v = np.zeros(lx.shape)
    v[ok] = mask[ly[ok].astype(int), lx[ok].astype(int)]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - v[..., None]) + np.array(col)[None, None, :] * v[..., None]


def seg(img, p0, p1, w, col, alpha=1.0):
    H, W = img.shape[:2]
    x0, x1 = int(max(0, min(p0[0], p1[0]) - w - 2)), int(min(W, max(p0[0], p1[0]) + w + 2))
    y0, y1 = int(max(0, min(p0[1], p1[1]) - w - 2)), int(min(H, max(p0[1], p1[1]) + w + 2))
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    ax, ay = p1[0] - p0[0], p1[1] - p0[1]
    L2 = max(ax * ax + ay * ay, 1e-9)
    t = np.clip(((xx - p0[0]) * ax + (yy - p0[1]) * ay) / L2, 0, 1)
    d = np.hypot(xx - (p0[0] + t * ax), yy - (p0[1] + t * ay))
    v = np.clip(w / 2 + .5 - d, 0, 1)[..., None] * alpha
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - v) + np.array(col)[None, None, :] * v


def arc_text(img, s, cx, cy, rr, ang_mid, col, sc=1, step=None):
    """Characters along a circle (clockwise angle from 'up'), each upright to the radius."""
    step = step or (6 * sc) / rr
    a0 = ang_mid - step * (len(s) - 1) / 2
    for i, ch in enumerate(s):
        a = a0 + i * step
        put_rot(img, glyphs(ch, sc), cx + rr * math.sin(a), cy - rr * math.cos(a), a, col)


def brushed(h, w, base, rng, k=.08):
    rows = np.interp(np.linspace(0, 1, h), np.linspace(0, 1, h // 2 + 2), rng.random(h // 2 + 2))
    n = rows[:, None] * .7 + .3 * rng.random((h, w))
    return C(base) * (1 - k + 2 * k * n[..., None])


def band_img(r, length, labels, spacing, *, bg, fg, sc=2, W=2048, ty=.5, ticks=None, rng=None, cols=None):
    """Cylindrical scale band. u=.5 sits on the 'up' side of the lathe. Pixels are kept square."""
    H = max(24, int(round(W * length / (TAU * r))))
    rng = rng or np.random.default_rng(len(labels))
    img = brushed(H, W, bg, rng, .06) if sum(bg) > .5 else np.ones((H, W, 3)) * C(bg)
    du = spacing / (TAU * r) * W
    n = len(labels)
    for i, s in enumerate(labels):
        x = W / 2 + (i - (n - 1) / 2) * du
        put(img, glyphs(s, sc), x, H * ty, (cols[i] if cols else fg))
        if ticks == "top":
            seg(img, (x, 0), (x, H * .22), max(1, sc * .8), fg)
        elif ticks == "bottom":
            seg(img, (x, H * .78), (x, H), max(1, sc * .8), fg)
    return img


def dial_img(n, labels, *, bg, fg, a0=-140, a1=140, rl=.66, sc=2, ticks=True, rng=None, chrome=True, cols=None):
    rng = rng or np.random.default_rng(len(labels) + n)
    y, x = np.mgrid[0:n, 0:n].astype(float)
    rr = np.hypot(x - n / 2, y - n / 2) / (n / 2)
    img = np.ones((n, n, 3)) * C(bg)
    if chrome:
        img = img * (.9 + .1 * np.sin(rr * 160)[..., None] * .5 + .05)
    for i, s in enumerate(labels):
        a = rad(a0 + (a1 - a0) * i / max(1, len(labels) - 1))
        put_rot(img, glyphs(s, sc), n / 2 + rl * n / 2 * math.sin(a), n / 2 - rl * n / 2 * math.cos(a), a,
                cols[i] if cols else fg)
        if ticks:
            seg(img, (n / 2 + .86 * n / 2 * math.sin(a), n / 2 - .86 * n / 2 * math.cos(a)),
                (n / 2 + .96 * n / 2 * math.sin(a), n / 2 - .96 * n / 2 * math.cos(a)), 2, fg)
    return img


# ---------------------------------------------------------------- procedural photographs

def _g(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    return x / (w - 1), y / (h - 1)


def _ridge(w, rng, cells=5, octv=4):
    x = np.linspace(0, 1, w); out = np.zeros(w); amp = 1.; tot = 0.
    for o in range(octv):
        k = int(cells * 2 ** o) + 2
        out += np.interp(x * (k - 1), np.arange(k), rng.random(k)) * amp; tot += amp; amp *= .5
    return out / tot


def _n2(w, h, cells, rng, octv=4, sx=1, sy=1):
    n = max(w, h)
    return FBM(n, cells, rng, octv, sx, sy)[:h, :w]


def _blur(a, k=1):
    for _ in range(k):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a


def _ell(X, Y, cx, cy, rx, ry, s=.15):
    d = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
    return np.clip((1 - d) / s, 0, 1)


def _box(X, Y, x0, y0, x1, y1, s=.002):
    return S(X, x0 - s, x0 + s) * (1 - S(X, x1 - s, x1 + s)) * S(Y, y0 - s, y0 + s) * (1 - S(Y, y1 - s, y1 + s))


def scene(kind, w, h, seed):
    """Soft generic photograph (RGB 0..1). No text, no landmarks."""
    rng = np.random.default_rng(seed)
    X, Y = _g(w, h)
    asp = w / h
    if kind == "hills":
        hor = .42 + .1 * rng.random()
        img = MIX(C((.50, .62, .78)), C((.88, .87, .82)), np.clip(Y / hor, 0, 1))
        cl = _n2(w, h, 3, rng, 5)
        img = MIX(img, C((.95, .94, .92)), .6 * S(cl, .5, .78) * (Y < hor))
        far = hor - .13 * _ridge(w, rng, 3)[None, :]
        img = MIX(img, C((.56, .61, .68)) * (.9 + .2 * _n2(w, h, 6, rng)[..., None]), S(Y - far, 0, .006))
        near = hor + .05 - .09 * _ridge(w, rng, 4)[None, :]
        grass = C((.32, .40, .22)) * (.75 + .45 * _n2(w, h, 14, rng, 3)[..., None])
        img = MIX(img, grass * (1.15 - .4 * Y[..., None]), S(Y - near, 0, .006))
        for _ in range(rng.integers(3, 8)):
            cx = rng.random(); cy = near[0, int(cx * (w - 1))]; r = .03 + .05 * rng.random()
            img = MIX(img, C((.12, .16, .09)), _ell(X, Y, cx, cy - r * .5, r / asp * .7, r * .6, .3))
        path = _ell(X, Y, .5 + .2 * (rng.random() - .5), 1.05, .25, .35, .4) * (Y > .75)
        img = MIX(img, C((.62, .55, .40)), path * .7)
    elif kind == "street":
        vx, vy = .55 + .15 * rng.random(), .45 + .06 * rng.random()
        img = MIX(C((.80, .80, .78)), C((.42, .40, .38)), S(Y, vy - .02, vy + .1))
        # left colonnade
        for k in range(14):
            s = 1 / (1 + k * .42)
            x = vx + (.06 - vx) * s; cw = .055 * s
            top, bot = vy - .55 * s, vy + .48 * s
            img = MIX(img, C((.20, .19, .18)) * (1 + .4 * (1 - s)), _box(X, Y, x - cw / 2, top, x + cw / 2, bot, .002))
        roof = Y < vy - .55 * np.clip((vx - X) / vx, 0, 1)
        img = MIX(img, C((.15, .14, .13)), (roof & (X < vx)).astype(float) * .9)
        # right facade with windows in perspective
        rx = np.clip((X - vx) / (1 - vx), 0, 1)
        wall = (X > vx) & (Y > vy - .5 * rx) & (Y < vy + .3 * rx)
        u = np.log(np.maximum(rx, 1e-3) * 30) * 6
        win = ((np.mod(u, 1) < .45) & (np.mod((Y - vy) / np.maximum(rx, 1e-3) * 6, 1) < .5))
        img = MIX(img, C((.62, .58, .52)), wall * .9)
        img = MIX(img, C((.25, .24, .24)), (wall & win) * .8)
        for _ in range(rng.integers(2, 5)):
            s = .25 + .6 * rng.random(); fx = vx + (rng.random() - .5) * .5 * s
            fy = vy + .45 * s; hh = .28 * s
            img = MIX(img, C((.08, .08, .08)), _ell(X, Y, fx, fy - hh * .55, .045 * s / asp * 2, hh * .45, .3))
            img = MIX(img, C((.08, .08, .08)), _ell(X, Y, fx, fy - hh * 1.05, .02 * s / asp * 2, .03 * s, .3))
    elif kind == "city":
        hor = .62
        img = MIX(C((.70, .74, .80)), C((.90, .88, .84)), np.clip(Y / hor, 0, 1))
        x = 0.
        while x < 1:
            bw = .03 + .08 * rng.random(); bh = .1 + .32 * rng.random() ** 1.5
            tone = .25 + .35 * rng.random()
            b = _box(X, Y, x, hor - bh, x + bw, 1.1, .002)
            img = MIX(img, C((tone, tone * .98, tone * .96)), b)
            winm = (np.mod((X - x) * 90, 1) < .4) & (np.mod(Y * 70, 1) < .45) & (b > .5) & (Y > hor - bh + .02)
            img = MIX(img, C((tone * .6,) * 3), winm * .7)
            x += bw + .005 * rng.random()
        ground = S(Y, .78, .80)
        img = MIX(img, C((.30, .32, .26)) * (.8 + .4 * _n2(w, h, 20, rng, 3)[..., None]), ground)
        for _ in range(8):
            cx = rng.random(); r = .03 + .03 * rng.random()
            img = MIX(img, C((.14, .17, .12)), _ell(X, Y, cx, .80, r / asp * 1.4, r * 1.1, .35))
    elif kind == "sea":
        hor = .48 + .08 * (rng.random() - .5)
        sx = .3 + .4 * rng.random()
        img = MIX(C((.55, .66, .80)), C((.95, .88, .76)), np.clip(Y / hor, 0, 1) ** 1.5)
        img = img + C((.25, .18, .06)) * _ell(X, Y, sx, hor - .08, .25 / asp * 1.6, .25, 1.0)[..., None] * .6
        waves = _n2(w, h, 6, rng, 4, sx=.3, sy=4)
        sea = C((.30, .42, .52)) * (.75 + .5 * waves[..., None])
        img = MIX(img, sea, S(Y - hor, 0, .003))
        glit = S(waves, .6, .75) * _ell(X, Y, sx, hor + .15, .06, .2, 1.0)
        img = img + glit[..., None] * .4
        beach = .82 + .1 * _ridge(w, rng, 3)[None, :]
        img = MIX(img, C((.78, .70, .55)) * (.85 + .25 * _n2(w, h, 30, rng, 2)[..., None]), S(Y - beach, 0, .01))
        bx_ = rng.random() * .6 + .2
        img = MIX(img, C((.1, .1, .1)), _box(X, Y, bx_, hor - .006, bx_ + .05, hor + .006, .002))
        img = MIX(img, C((.1, .1, .1)), _box(X, Y, bx_ + .02, hor - .05, bx_ + .024, hor, .002))
    elif kind == "portrait":
        img = C((.62, .60, .56)) * (.75 + .5 * _n2(w, h, 3, rng, 5)[..., None])
        img = img * (1 - .5 * np.clip(np.hypot((X - .5) * asp, Y - .45) - .2, 0, 1)[..., None])
        body = _ell(X, Y, .5, 1.05, .34 / asp, .42, .12)
        head = _ell(X, Y, .5, .40, .10 / asp * 1.25, .13, .12)
        img = MIX(img, C((.20, .18, .17)), np.clip(body + head * .9, 0, 1))
        img = img + C((.35, .30, .26)) * _ell(X, Y, .47, .38, .07 / asp, .09, 1.0)[..., None] * .5
    else:  # "tree"
        hor = .66
        img = MIX(C((.70, .72, .74)), C((.92, .91, .88)), np.clip(Y / hor, 0, 1))
        img = MIX(img, C((.48, .50, .40)) * (.8 + .3 * _n2(w, h, 20, rng, 3)[..., None]), S(Y - hor, 0, .01))
        tx = .35 + .3 * rng.random()
        img = MIX(img, C((.12, .11, .10)), _box(X, Y, tx - .012, hor - .25, tx + .012, hor + .01, .003))
        crown = np.zeros_like(X)
        for _ in range(9):
            crown = np.maximum(crown, _ell(X, Y, tx + (rng.random() - .5) * .25, hor - .3 - rng.random() * .15,
                                           (.06 + .06 * rng.random()) / asp * 1.4, .07 + .05 * rng.random(), .4))
        img = MIX(img, C((.14, .16, .12)) * (.8 + .4 * _n2(w, h, 25, rng, 3)[..., None]), crown)
    return np.clip(img, 0, 1)


def finish(img, mode, seed, grain=.035, vig=.4, blur=1):
    rng = np.random.default_rng(seed + 999)
    h, w = img.shape[:2]
    X, Y = _g(w, h)
    lum = img @ np.array([.3, .59, .11])
    if mode == "bw":
        g = np.clip((lum - .5) * 1.25 + .5, 0, 1)
        out = g[..., None] * C((.98, .97, .95))
    elif mode == "sepia":
        g = np.clip((lum - .5) * 1.1 + .52, 0, 1)
        out = g[..., None] ** .9 * C((1.0, .80, .56)) + C((.05, .03, .01))
    elif mode == "faded":
        out = img * .72 + C((.20, .15, .12))
        out[..., 2] *= .88
    elif mode == "neg":
        out = (1 - img) * C((.95, .55, .28)) * .85 + C((.05, .02, .0))
    else:
        out = img
    out = out + rng.normal(0, grain, (h, w))[..., None]
    out = out * (1 - vig * np.clip(np.hypot(X - .5, Y - .5) * 1.4 - .25, 0, 1) ** 1.5)[..., None]
    if blur:
        out = _blur(out, blur)
    return np.clip(out, 0, 1)


def photo(kind, w, h, seed, mode):
    return finish(scene(kind, w, h, seed), mode, seed)


KINDS = ["hills", "street", "city", "sea", "tree", "portrait"]

# ====================================================================== geometry helpers

AX = {
    "Z": ((0, 0, 1), (1, 0, 0), (0, -1, 0)), "-Z": ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
    "-Y": ((0, -1, 0), (-1, 0, 0), (0, 0, 1)), "Y": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "X": ((1, 0, 0), (0, 1, 0), (0, 0, 1)), "-X": ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
}


def _axes(axis):
    if isinstance(axis, str):
        return [Vector(v) for v in AX[axis]]
    return [Vector(v) for v in axis]


def wm(o):
    return (wm(o.parent) @ o.matrix_parent_inverse @ o.matrix_basis) if o.parent else o.matrix_basis.copy()


def _uvlayer(bm):
    return bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")


def _uvbox(bm, s):
    uvl = _uvlayer(bm)
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            co = lp.vert.co
            uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)
            lp[uvl].uv = (uv[0] / s, uv[1] / s)


def _mk(name, bm, mat, parent=None, smooth=None, bev=0.0, segs=2, uv=None):
    if uv:
        _uvbox(bm, uv)
    else:
        _uvlayer(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(mat)
    if smooth or bev:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if smooth is not True and isinstance(smooth, (int, float)) and not bev:
            me.set_sharp_from_angle(angle=rad(smooth))
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = wm(parent).inverted()
    if bev:
        m.bevel(o, bev, segs)
    return o


def part(name, pivot, parent):
    e = m.empty(name, (0, 0, 0), parent)
    e.location = wm(parent).inverted() @ Vector(pivot)
    return e


def bx(name, c, s, mat, parent=None, bev=.0008, segs=1, uv=.05, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    R = rot if isinstance(rot, Matrix) else (Euler(rot).to_matrix() if rot else Matrix.Identity(3))
    M = Matrix.Translation(Vector(c)) @ R.to_4x4() @ Matrix.Diagonal((*s, 1))
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return _mk(name, bm, mat, parent, bev=min(bev, min(s) * .3), segs=segs, uv=uv)


def beam(name, p0, p1, w, t, mat, parent=None, bev=.0005, uv=.05, up=(0, 0, 1)):
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized()
    upv = Vector(up)
    if abs(ax.dot(upv)) > .97:
        upv = Vector((0, 1, 0)) if abs(ax.y) < .9 else Vector((1, 0, 0))
    side = ax.cross(upv).normalized()
    upv = side.cross(ax).normalized()
    R = Matrix((side, ax, upv)).transposed()
    return bx(name, (p0 + p1) / 2, (w, (p1 - p0).length, t), mat, parent, bev, 1, uv, R)


def rrect(w, h, r, seg=6, off=(0, 0)):
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cy, a0 in [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                       (w / 2 - r, -h / 2 + r, 270)]:
        for i in range(seg + 1):
            a = rad(a0 + 90 * i / seg)
            p = (off[0] + cx + r * math.cos(a), off[1] + cy + r * math.sin(a))
            if not pts or (abs(p[0] - pts[-1][0]) + abs(p[1] - pts[-1][1])) > 1e-7:
                pts.append(p)
    if abs(pts[0][0] - pts[-1][0]) + abs(pts[0][1] - pts[-1][1]) < 1e-7:
        pts.pop()
    return pts


def prism(name, pts, a0, a1, mat, parent=None, plane="XY", bev=.001, segs=2, uv=.05):
    def P(p, a):
        return (p[0], p[1], a) if plane == "XY" else (p[0], a, p[1]) if plane == "XZ" else (a, p[0], p[1])
    bm = bmesh.new()
    b = [bm.verts.new(P(p, a0)) for p in pts]
    t = [bm.verts.new(P(p, a1)) for p in pts]
    n = len(pts)
    bm.faces.new(b); bm.faces.new(t)
    for i in range(n):
        bm.faces.new((b[i], b[(i + 1) % n], t[(i + 1) % n], t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mk(name, bm, mat, parent, bev=bev, segs=segs, uv=uv)


def hull(name, pts, mat, parent=None, bev=.001, segs=2, uv=.05):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mk(name, bm, mat, parent, bev=bev, segs=segs, uv=uv)


def lathe(name, prof, mat, parent=None, c=(0, 0, 0), axis="Z", segs=48, img=False, uvs=.05, smooth=35):
    """Surface of revolution. prof = [(r, d[, knurl])], d along axis. Outer surfaces listed back->front.
    img=True: u = angle (0..1, .5 on the 'up' side), v = (d-dmin)/(dmax-dmin) for printed scale bands."""
    a, side, up = _axes(axis)
    c = Vector(c)
    bm = bmesh.new()
    uvl = _uvlayer(bm)
    rings = []
    for p in prof:
        r, d = p[0], p[1]
        k = p[2] if len(p) > 2 else 0
        if r <= 1e-9:
            rings.append([bm.verts.new(c + a * d)])
            continue
        ring = []
        for j in range(segs):
            ph = TAU * (j / segs - .5)
            rr = r - (k if j % 2 else 0)
            ring.append(bm.verts.new(c + a * d + (side * math.sin(ph) + up * math.cos(ph)) * rr))
        rings.append(ring)
    ds = [p[1] for p in prof]
    dmin, dmax = min(ds), max(ds)
    cum = [0.]
    for i in range(1, len(prof)):
        cum.append(cum[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
    rmax = max(p[0] for p in prof)

    def V(i):
        if img:
            return (prof[i][1] - dmin) / (dmax - dmin) if dmax > dmin else .5
        return cum[i] / uvs

    def U(j):
        return j / segs if img else j / segs * TAU * rmax / uvs

    for i in range(len(prof) - 1):
        A, B = rings[i], rings[i + 1]
        dd, dr = prof[i + 1][1] - prof[i][1], prof[i + 1][0] - prof[i][0]
        if len(A) == 1 and len(B) == 1:
            continue
        if abs(dd) < 1e-10 and abs(dr) < 1e-10 and (len(prof[i]) < 3 and len(prof[i + 1]) < 3):
            continue
        for j in range(segs):
            j2 = (j + 1) % segs
            uv = {}
            vs = []
            if len(A) == 1:
                vs = [A[0], B[j], B[j2]]
                uv = {A[0]: (U(j + .5), V(i)), B[j]: (U(j), V(i + 1)), B[j2]: (U(j + 1), V(i + 1))}
            elif len(B) == 1:
                vs = [A[j], A[j2], B[0]]
                uv = {A[j]: (U(j), V(i)), A[j2]: (U(j + 1), V(i)), B[0]: (U(j + .5), V(i + 1))}
            else:
                vs = [A[j], A[j2], B[j2], B[j]]
                uv = {A[j]: (U(j), V(i)), A[j2]: (U(j + 1), V(i)), B[j2]: (U(j + 1), V(i + 1)), B[j]: (U(j), V(i + 1))}
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            f.normal_update()
            ph = TAU * ((j + .5) / segs - .5)
            want = a * (-dr) + (side * math.sin(ph) + up * math.cos(ph)) * dd
            if want.length < 1e-12:
                want = a * (1 if prof[i + 1][1] >= prof[i][1] else -1)
            if f.normal.dot(want) < 0:
                f.normal_flip()
            for lp in f.loops:
                lp[uvl].uv = uv[lp.vert]
    return _mk(name, bm, mat, parent, smooth=smooth)


def disc(name, c, r, mat, parent=None, axis="Z", r_in=0., segs=48):
    """Flat disc / annulus with planar UV (image 'up' = front for top discs, = +Z otherwise)."""
    a = Vector(AX[axis][0]) if isinstance(axis, str) else Vector(axis)
    upv = Vector((0, -1, 0)) if abs(a.z) > .9 else Vector((0, 0, 1))
    if a.z < -.9:
        upv = Vector((0, 1, 0))
    right = upv.cross(a)
    c = Vector(c)
    bm = bmesh.new()
    uvl = _uvlayer(bm)
    outer = [bm.verts.new(c + (right * math.sin(TAU * j / segs) + upv * math.cos(TAU * j / segs)) * r) for j in range(segs)]
    faces = []
    if r_in > 0:
        inner = [bm.verts.new(c + (right * math.sin(TAU * j / segs) + upv * math.cos(TAU * j / segs)) * r_in) for j in range(segs)]
        for j in range(segs):
            faces.append(bm.faces.new((outer[j], outer[(j + 1) % segs], inner[(j + 1) % segs], inner[j])))
    else:
        faces.append(bm.faces.new(outer))
    for f in faces:
        f.normal_update()
        if f.normal.dot(a) < 0:
            f.normal_flip()
        for lp in f.loops:
            d = lp.vert.co - c
            lp[uvl].uv = (.5 + d.dot(right) / (2 * r), .5 + d.dot(upv) / (2 * r))
    return _mk(name, bm, mat, parent)


def rod(name, p0, p1, r, mat, parent=None, segs=12, caps=True, smooth=40):
    p0, p1 = Vector(p0), Vector(p1)
    a = p1 - p0
    L = a.length
    a.normalize()
    up = Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((0, 1, 0))
    side = a.cross(up).normalized()
    up = side.cross(a).normalized()
    prof = [(0, 0), (r, 0), (r, L), (0, L)] if caps else [(r, 0), (r, L)]
    return lathe(name, prof, mat, parent, p0, (a, side, up), segs, smooth=smooth)


def sph(name, c, r, mat, parent=None, u=16, v=8, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(c)) @ Matrix.Diagonal((*scale, 1)), verts=bm.verts)
    return _mk(name, bm, mat, parent, smooth=True, uv=.05)


def tor(name, c, R, t, mat, parent=None, axis="Z", seg=24, mseg=8):
    a, side, up = _axes(axis)
    c = Vector(c)
    bm = bmesh.new()
    rows = []
    for i in range(seg):
        th = TAU * i / seg
        rd = side * math.cos(th) + up * math.sin(th)
        rows.append([bm.verts.new(c + rd * (R + t * math.cos(TAU * k / mseg)) + a * (t * math.sin(TAU * k / mseg)))
                     for k in range(mseg)])
    for i in range(seg):
        for k in range(mseg):
            bm.faces.new((rows[i][k], rows[(i + 1) % seg][k], rows[(i + 1) % seg][(k + 1) % mseg], rows[i][(k + 1) % mseg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mk(name, bm, mat, parent, smooth=True, uv=.03)


def ribbon(name, pts, ups, width, mat, parent=None, uvlen=None):
    """Strip through pts; each point extruded by ups[i]*width. UV u along length (0..1), v across."""
    bm = bmesh.new()
    uvl = _uvlayer(bm)
    lo = [bm.verts.new(Vector(p)) for p in pts]
    hi = [bm.verts.new(Vector(p) + Vector(u) * width) for p, u in zip(pts, ups)]
    L = [0.]
    for i in range(1, len(pts)):
        L.append(L[-1] + (Vector(pts[i]) - Vector(pts[i - 1])).length)
    tot = uvlen or L[-1]
    for i in range(len(pts) - 1):
        f = bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
        for lp, uv in zip(f.loops, [(L[i] / tot, 0), (L[i + 1] / tot, 0), (L[i + 1] / tot, 1), (L[i] / tot, 1)]):
            lp[uvl].uv = uv
    return _mk(name, bm, mat, parent, smooth=True)


def card(name, c, s, mat, parent=None, face="-Y", rect=(0, 0, 1, 1), edge=(.004, .004), rects=None, rot=None):
    """Thin box whose `face` shows image rect (u0,v0,u1,v1); other faces sample `edge` uv.
    rects={'-Y':rect,'+Z':rect,...} maps several faces (film box)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    uvl = _uvlayer(bm)
    rects = rects or {face: rect}
    for f in bm.faces:
        f.normal_update()
        n = f.normal
        key = ("+" if max(n) > .5 else "-") + "XYZ"[max(range(3), key=lambda i: abs(n[i]))]
        if key == "+Y" and "+Y" not in rects and "Y" in rects:
            key = "Y"
        for lp in f.loops:
            co = lp.vert.co
            if key in rects:
                u0, v0, u1, v1 = rects[key]
                if key in ("-Y", "+Y"):
                    uu, vv = (co.x + .5) if key == "-Y" else (.5 - co.x), co.z + .5
                elif key in ("+X", "-X"):
                    uu, vv = (co.y + .5) if key == "+X" else (.5 - co.y), co.z + .5
                elif key == "+Z":
                    uu, vv = co.x + .5, co.y + .5
                else:
                    uu, vv = co.x + .5, .5 - co.y
                lp[uvl].uv = (u0 + (u1 - u0) * uu, v0 + (v1 - v0) * vv)
            else:
                lp[uvl].uv = edge
    R = (Euler(rot).to_matrix() if rot else Matrix.Identity(3)).to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(c)) @ R @ Matrix.Diagonal((*s, 1)), verts=bm.verts)
    return _mk(name, bm, mat, parent)


def tube(name, pts, r, mat, parent=None, res=4):
    o = m.tube(name, pts, r, mat, None, res)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = wm(parent).inverted()
    return o


def fwin(name, c, w, h, mat_glass, mat_bezel, parent, axis="-Y", depth=.0011):
    """Window: bezel + glass pane on a face (default front)."""
    a = Vector(AX[axis][0])
    c = Vector(c)
    if abs(a.y) > .5:
        bx(name + " bezel", c + a * (depth * .3), (w + .0024, depth, h + .0024), mat_bezel, parent, .0004)
        bx(name + " glass", c + a * (depth * .55), (w, depth, h), mat_glass, parent, 0)
    elif abs(a.z) > .5:
        bx(name + " bezel", c + a * (depth * .3), (w + .0024, h + .0024, depth), mat_bezel, parent, .0004)
        bx(name + " glass", c + a * (depth * .55), (w, h, depth), mat_glass, parent, 0)
    else:
        bx(name + " bezel", c + a * (depth * .3), (depth, w + .0024, h + .0024), mat_bezel, parent, .0004)
        bx(name + " glass", c + a * (depth * .55), (depth, w, h), mat_glass, parent, 0)


def lug(name, c, side, parent, mat, ring=True):
    """Strap lug: stub + eyelet on a camera end. side=+1/-1 along X."""
    c = Vector(c)
    rod(name + " stub", c, c + Vector((side * .0045, 0, 0)), .0021, mat, parent, 12)
    tor(name + " eye", c + Vector((side * .0062, 0, 0)), .0027, .0009, mat, parent, "Y", 16, 6)
    if ring:
        tor(name + " ring", c + Vector((side * .0082, 0, -.0028)), .0040, .00055, mat, parent, (Vector((0, 1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))), 20, 5)


def screw(name, c, r, axis, mat, parent):
    a = Vector(AX[axis][0])
    lathe(name, [(r, 0), (r, .0003), (r * .8, .0006), (0, .0007)], mat, parent, c, axis, 12)


def shoe(name, c, parent, mat):
    x, y, z = c
    bx(name + " base", (x, y, z + .0006), (.019, .019, .0012), mat, parent, .0003)
    for s in (-1, 1):
        bx(name + " rail", (x, y + s * .0085, z + .0022), (.019, .0022, .0022), mat, parent, .0003)
        bx(name + " lip", (x, y + s * .0068, z + .0031), (.019, .0030, .0006), mat, parent, .0002)


# ====================================================================== build bookkeeping

PENDING = []


def clip(o, channel, keys, name):
    """keys = [(frame, delta tuple)] relative to the rest value (applied after settle)."""
    PENDING.append((o, channel, keys, name))


def settle(root):
    bpy.context.view_layer.update()
    lo, hi = m.bounds(root)
    off = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    for ch in root.children:
        ch.location = ch.location - off


def merge(root):
    """Apply modifiers and join static meshes per material under each owner (root or part empty)."""
    owners = [root] + [o for o in root.children_recursive if o.type == "EMPTY"]
    short = root.name.split(".", 1)[1]
    for ow in owners:
        groups = {}
        for ch in ow.children:
            if ch.type in {"MESH", "CURVE"}:
                groups.setdefault(ch.active_material.name if ch.active_material else "", []).append(ch)
        for mname, objs in groups.items():
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.object.convert(target="MESH")
            if len(objs) > 1:
                bpy.ops.object.join()
            o = bpy.context.view_layer.objects.active
            tag = "body" if ow is root else ow.name.rsplit(".", 1)[-1]
            o.name = o.data.name = f"{short}_{tag}_{mname.replace('photo ', '').replace(' ', '_')}"
            uvs = o.data.uv_layers
            while len(uvs) > 1:
                uvs.remove(uvs[-1])
            if len(uvs):
                uvs[0].name = "UVMap"


def finalize(root):
    settle(root)
    merge(root)
    ends = {}
    for o, ch, keys, name in PENDING:
        ends[name] = max(ends.get(name, 30), keys[-1][0])
    for i, (o, ch, keys, name) in enumerate(PENDING):
        if keys[-1][0] < ends[name]:
            PENDING[i] = (o, ch, keys + [(ends[name], keys[-1][1])], name)
    for o, ch, keys, name in PENDING:
        rest = list(getattr(o, ch))
        m.anim(o, ch, [(f, tuple(r + d for r, d in zip(rest, dv))) for f, dv in keys], name)
    PENDING.clear()
    return root


def tris(root):
    n = 0
    for o in [root, *root.children_recursive]:
        if o.type == "MESH":
            n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    return n


# ====================================================================== materials

MT = {}


def materials():
    MT.update(
        CH=ppbr("photo chrome", "photo_chrome", None, 1.0, 31, 512, .35),
        BP=ppbr("photo black paint", "photo_blackpaint", None, 0, 32, 512, .4),
        LB=ppbr("photo leatherette black", "photo_leatherette", (.030, .028, .026), 0, 33, 512, .6),
        LBR=ppbr("photo leatherette brown", "photo_leatherette", (.075, .045, .028), 0, 34, 256, .6),
        LT=ppbr("photo leather tan", "photo_leather", (.30, .16, .085), 0, 35, 256, .5),
        WD=ppbr("photo mahogany", "photo_wood", (.34, .15, .08), 0, 36, 512, .35),
        BR=ppbr("photo brass", "photo_brass", (.66, .50, .27), 1.0, 37, 256, .3),
        GILT=ppbr("photo gilt", "photo_gilt", None, 0, 38, 256, .5),
        BEL=ppbr("photo bellows", "photo_bellows", None, 0, 39, 256, .6),
        CR=ppbr("photo cream plastic", "photo_plastic", (.83, .79, .69), 0, 40, 256, .3),
        GR=ppbr("photo grey plastic", "photo_plastic", (.15, .15, .15), 0, 41, 256, .3),
        BK=ppbr("photo black plastic", "photo_plastic", (.035, .034, .033), 0, 42, 256, .3),
        RB=ppbr("photo rubber", "rubber", None, 0, 43, 256, .4),
        AL=ppbr("photo aluminium", "photo_chrome", (.86, .86, .85), 1.0, 44, 256, .2, rough_scale=.55),
        ZN=ppbr("photo zinc", "photo_zinc", None, 1.0, 45, 256, .3),
        CB=ppbr("photo card", "cardboard", (.45, .34, .22), 0, 46, 256, .3),
        GL=fl("photo lens glass", (.008, .012, .018), 0, .03),
        GLP=fl("photo coated glass", (.018, .010, .026), .2, .03),
        GLC=fl("photo clear glass", (.55, .60, .62), 0, .02, alpha=.10),
        FROST=fl("photo frosted glass", (.80, .82, .80), 0, .8),
        BLK=fl("photo matte black", (.010, .010, .010), 0, .85),
        RED=fl("photo red plastic", (.58, .07, .04), 0, .35),
        WHT=fl("photo white plastic", (.86, .85, .82), 0, .45),
        FILM=fl("photo film base", (.42, .17, .05), 0, .25),
        THREAD=fl("photo thread", (.78, .70, .52), 0, .8),
        BAND=fl("photo rubber band", (.48, .14, .08), 0, .6),
        STRING=fl("photo string", (.72, .66, .55), 0, .9),
    )
    return MT


# ====================================================================== shared camera parts

def lens_bands(prefix, parent, c, axis, r, labels, spacing, length, bg, fg, sc=2, ty=.5, ticks=None, cols=None,
               metal=.0, rough=.45, d0=0., seed=0, step=None):
    """Printed scale ring between d0 and d0+length at radius r (step = radius at the front edge)."""
    img = band_img(r, length + (.0003 if step else 0), labels, spacing, bg=bg, fg=fg, sc=sc, ty=ty, ticks=ticks,
                   cols=cols, rng=np.random.default_rng(seed))
    mt = imat(f"photo {prefix} scale", img, rough, metal)
    prof = [(r, d0), (r, d0 + length)] + ([(step, d0 + length + .0003)] if step else [])
    return lathe(f"{prefix} scale", prof, mt, parent, c, axis, 96, img=True)


# ====================================================================== HERO: rangefinder

def rangefinder():
    V = "PHOTO.rangefinder"
    R = m.empty(V)
    CH, LB, BP, BK = MT["CH"], MT["LB"], MT["BP"], MT["BK"]
    W, D = .138, .032
    st = rrect(W, D, D / 2, 10)
    prism("rf base plate", st, 0, .0065, CH, R, bev=.0012)
    prism("rf body", rrect(W - .0012, D - .0012, D / 2 - .0006, 10), .0065, .0545, LB, R, bev=.0004, uv=.04)
    prism("rf top plate", st, .0545, .077, CH, R, bev=.0022, segs=3)
    # thin black seam where top plate meets body
    prism("rf seam", rrect(W - .0006, D - .0006, D / 2 - .0003, 10), .0540, .0548, MT["BLK"], R, bev=0)
    # front windows
    fwin("rf finder", (-.040, -D / 2, .066), .015, .0105, MT["GL"], BP, R)
    fwin("rf illum", (-.016, -D / 2, .066), .011, .0085, MT["FROST"], BP, R)
    fwin("rf rangewin", (.041, -D / 2, .066), .0095, .0095, MT["GLP"], BP, R)
    # rear eyepiece
    fwin("rf eyepiece", (-.040, D / 2, .066), .012, .0085, MT["GL"], BP, R, axis="Y")
    TOP = .077
    # shutter speed dial
    dx, dy = -.026, .002
    lathe("rf dial base", [(.0098, 0), (.0098, .0015), (.0112, .0016)], CH, R, (dx, dy, TOP), "Z", 48)
    lathe("rf dial knurl", [(.0112, .0016), (.0112, .00175, .0005), (.0112, .0050, .0005), (.0112, .0052), (.0105, .0058)],
          CH, R, (dx, dy, TOP), "Z", 80)
    dimg = dial_img(256, ["1000", "500", "250", "125", "60", "30", "15", "8", "4", "2", "1", "B"], bg=(.62, .62, .6),
                    fg=(.03, .03, .03), a0=-150, a1=150, rl=.68, sc=2)
    disc("rf dial top", (dx, dy, TOP + .0058), .0105, imat("photo rf dial", dimg, .3, .9), R, "Z")
    lathe("rf dial cap", [(.0030, .0058), (.0030, .0064), (0, .0066)], CH, R, (dx, dy, TOP), "Z", 24)
    # advance spindle, lever and release button
    ax_, ay_ = -.051, .004
    lathe("rf spindle", [(.0068, 0), (.0068, .0030), (.0061, .0033), (.0061, .0040), (.0068, .0043), (.0068, .0070),
                         (.0060, .0075), (.0040, .0076)], CH, R, (ax_, ay_, TOP), "Z", 40)
    lever = part(f"{V}.advance_lever", (ax_, ay_, .0845), R)
    lathe("rf lever hub", [(.0040, 0), (.0064, 0), (.0066, .0011), (.0064, .0022), (.0040, .0022)], CH, lever,
          (ax_, ay_, .0845), "Z", 32)
    prism("rf lever arm", [(-.0458, .0003), (-.0170, .0070), (-.0170, .0127), (-.0460, .0078)], .0848, .0866, CH, lever,
          bev=.0005, segs=1)
    bx("rf lever tip", (-.0136, .0099, .0858), (.0074, .0068, .0044), BK, lever, .0014, 2)
    lathe("rf release collar", [(.0038, .0060), (.0038, .0110, .00025), (.0036, .0112), (.0030, .0113), (.0030, .0100)],
          CH, R, (ax_, ay_, TOP), "Z", 40)
    btn = part(f"{V}.shutter_button", (ax_, ay_, TOP + .0108), R)
    lathe("rf release", [(.0026, -.002), (.0026, .0012), (.0022, .0021), (.0012, .0025), (0, .0026)], CH, btn,
          (ax_, ay_, TOP + .0108), "Z", 24)
    # frame counter window
    lathe("rf counter bezel", [(.0042, 0), (.0042, .0006), (.0032, .0008)], CH, R, (-.040, -.008, TOP), "Z", 24)
    disc("rf counter", (-.040, -.008, TOP + .0007), .0032, MT["GL"], R, "Z", segs=20)
    # accessory shoe
    shoe("rf shoe", (.004, .002, TOP), R, CH)
    # rewind knob
    rx_, ry_ = .048, .003
    lathe("rf rewind collar", [(.0068, 0), (.0068, .0020), (.0060, .0022)], CH, R, (rx_, ry_, TOP), "Z", 32)
    lathe("rf rewind knob", [(.0060, .0022), (.0112, .0024), (.0112, .0026, .0006), (.0112, .0084, .0006),
                             (.0112, .0086), (.0104, .0094)], CH, R, (rx_, ry_, TOP), "Z", 80)
    rimg = dial_img(128, ["1", "2", "3", "4", "5", "6", "7", "8"], bg=(.55, .55, .53), fg=(.03, .03, .03), a0=-120,
                    a1=120, rl=.62, sc=1, ticks=True)
    seg(rimg, (64, 64), (64, 22), 4, (.6, .05, .03))
    disc("rf rewind top", (rx_, ry_, TOP + .0094), .0104, imat("photo rf rewind", rimg, .3, .9), R, "Z", segs=40)
    lathe("rf rewind rivet", [(.0025, .0094), (.0025, .0100), (0, .0102)], CH, R, (rx_, ry_, TOP), "Z", 16)
    # top plate screws
    for p in [(-.030, -.010), (.030, -.010), (.022, .010)]:
        screw("rf screw", (p[0], p[1], TOP), .0011, "Z", CH, R)
    # strap lugs
    for s in (-1, 1):
        lug("rf lug", (s * (W / 2 - .0005), 0, .066), s, R, CH)
    # front: self timer lever, lens release, frame selector
    lathe("rf timer hub", [(.0034, 0), (.0034, .0020), (0, .0022)], CH, R, (-.038, -D / 2, .041), "-Y", 20)
    bx("rf timer lever", (-.0405, -D / 2 - .0017, .0465), (.0034, .0016, .012), CH, R, .0005, rot=(0, rad(-25), 0))
    lathe("rf release btn", [(.0034, 0), (.0034, .0023), (.0028, .0028), (0, .0029)], CH, R, (.036, -D / 2, .016), "-Y", 20)
    bx("rf selector", (-.006, -D / 2 - .0008, .0505), (.0024, .0016, .0072), CH, R, .0004)
    # bottom: tripod socket + key
    disc("rf socket", (.004, 0, -.0001), .0035, MT["BLK"], R, "-Z", segs=16)
    lathe("rf key", [(.0070, 0), (.0070, .0008), (0, .0009)], CH, R, (-.050, 0, 0), "-Z", 24)
    # ---------------- lens (separate assembly)
    c = Vector((.004, -D / 2, .036))
    lens = part(f"{V}.lens", c, R)
    lathe("rf mount", [(.0262, -.0006), (.0262, .0006), (.0248, .0008), (.0248, .0034), (.0238, .0036)], CH, lens, c, "-Y", 64)
    focus = part(f"{V}.focus_ring", c, lens)
    lathe("rf focus knurl", [(.0238, .0036), (.0238, .0038, .0006), (.0238, .0090, .0006), (.0238, .0092), (.0230, .0095)],
          CH, focus, c, "-Y", 112)
    lens_bands("rf distance", focus, c, "-Y", .0230, ["Q", "10", "5", "3", "2", "1.5", "1.2", "1"], .0042, .0034,
               (.62, .62, .6), (.03, .03, .03), sc=2, ticks="top", metal=.9, rough=.3, d0=.0095, step=.0224, seed=3)
    tab0 = c + Vector((0, -.0068, -.0232))
    bx("rf focus tab", tab0 + Vector((0, 0, -.0028)), (.0045, .0040, .0062), CH, focus, .0008)
    lathe("rf focus knob", [(0, -.0024), (.0033, -.0024), (.0033, .0024), (0, .0024)], BK, focus,
          tab0 + Vector((0, 0, -.0064)), "-Y", 20)
    lens_bands("rf dof", lens, c, "-Y", .0224, ["16", "8", "4", "", "4", "8", "16"], .0034, .0030, (.62, .62, .6),
               (.03, .03, .03), sc=1, ty=.62, ticks="top", metal=.9, rough=.3, d0=.0132, step=.0219, seed=4)
    lathe("rf sleeve", [(.0217, .0160), (.0217, .0205)], CH, lens, c, "-Y", 48)
    front = part(f"{V}.lens_front", c, lens)
    lathe("rf aperture knurl", [(.0219, .0165), (.0219, .0167, .0004), (.0219, .0183, .0004), (.0219, .0185)], CH, front,
          c, "-Y", 96)
    lens_bands("rf aperture", front, c, "-Y", .0219, ["2.8", "4", "5.6", "8", "11", "16"], .0046, .0038,
               (.62, .62, .6), (.03, .03, .03), sc=2, metal=.9, rough=.3, d0=.0185, step=.0212, seed=5)
    lathe("rf front barrel", [(.0212, .0226), (.0207, .0230), (.0207, .0296), (.0213, .0300), (.0213, .0332),
                              (.0176, .0334)], CH, front, c, "-Y", 64)
    lathe("rf front inner", [(.0176, .0334), (.0172, .0306)], MT["BLK"], front, c, "-Y", 48)
    nimg = np.ones((256, 256, 3)) * .02
    arc_text(nimg, "1:2.8", 128, 128, 112, rad(-40), (.85, .85, .82), sc=2)
    arc_text(nimg, "50", 128, 128, 112, rad(40), (.85, .85, .82), sc=2)
    disc("rf name ring", c + Vector((0, -.0305, 0)), .0172, imat("photo rf namering", nimg, .5), front, "-Y", .0150, 48)
    lathe("rf glass", [(.0151, .0302), (.0120, .0311), (.0070, .0318), (0, .0321)], MT["GLP"], front, c, "-Y", 48)
    lathe("rf inner element", [(.0090, .0296), (0, .0298)], MT["GL"], front, c, "-Y", 32)
    # ---- clips
    clip(btn, "location", [(1, (0, 0, 0)), (3, (0, 0, -.0014)), (7, (0, 0, -.0014)), (11, (0, 0, 0))], f"{V}:shutter")
    clip(lever, "rotation_euler", [(1, (0, 0, 0)), (10, (0, 0, rad(135))), (13, (0, 0, rad(138))), (22, (0, 0, rad(4))),
                                   (25, (0, 0, 0))], f"{V}:advance")
    clip(focus, "rotation_euler", [(1, (0, 0, 0)), (16, (0, rad(70), 0)), (22, (0, rad(70), 0)), (36, (0, 0, 0))], f"{V}:focus")
    clip(front, "location", [(1, (0, 0, 0)), (16, (0, -.0024, 0)), (22, (0, -.0024, 0)), (36, (0, 0, 0))], f"{V}:focus")
    return finalize(R)


# ====================================================================== HERO: SLR

def slr():
    V = "PHOTO.slr"
    R = m.empty(V)
    CH, LB, BP, BK, RB = MT["CH"], MT["LB"], MT["BP"], MT["BK"], MT["RB"]
    W, D = .146, .036
    prism("slr base", rrect(W, D, .006, 4), 0, .006, BP, R, bev=.0013)
    prism("slr body", rrect(W - .0012, D - .0012, .0055, 4), .006, .059, LB, R, bev=.0004, uv=.04)
    prism("slr top", rrect(W, D, .006, 4), .059, .073, BP, R, bev=.0018, segs=2)
    bx("slr prism base", (0, -.0015, .0755), (.068, .039, .006), BP, R, .0015, 2)
    hull("slr prism", [(-.031, -.020, .078), (.031, -.020, .078), (-.031, .016, .078), (.031, .016, .078),
                       (-.017, -.005, .101), (.017, -.005, .101), (-.017, .011, .101), (.017, .011, .101)], BP, R,
         bev=.0024, segs=2)
    # blank nameplate on prism front slope
    ang = math.atan2(.016, .023)
    bx("slr nameplate", (0, -.0128 - .0005, .0895 + .0003), (.032, .0010, .0095), CH, R, .0004, rot=(-ang, 0, 0))
    shoe("slr shoe", (0, .003, .101), R, BP)
    # eyepiece
    bx("slr eyepiece", (0, .0205, .088), (.025, .007, .019), RB, R, .0025, 2)
    fwin("slr ocular", (0, .024, .088), .014, .010, MT["GL"], BK, R, axis="Y")
    # mount on body
    c0 = Vector((0, -D / 2, .038))
    lathe("slr body mount", [(.0310, -.0004), (.0310, .0028), (.0298, .0033)], CH, R, c0, "-Y", 64)
    mirror = part(f"{V}.mirror", (0, .004, .058), R)
    bx("slr mirror", (0, -.006, .048), (.034, .0008, .030), MT["GLC"], mirror, 0, rot=(rad(45), 0, 0))
    # lens
    c = c0 + Vector((0, -.0033, 0))
    lathe("slr lens mount", [(.0298, 0), (.0298, .0040), (.0304, .0042)], CH, R, c, "-Y", 64)
    lathe("slr ap knurl", [(.0304, .0042), (.0304, .0044, .0007), (.0304, .0064, .0007), (.0304, .0066)], BK, R, c, "-Y", 96)
    lens_bands("slr aperture", R, c, "-Y", .0304, ["16", "11", "8", "5.6", "4", "2.8", "2", "1.4"], .0044, .0036,
               (.02, .02, .02), (.86, .86, .82), sc=2, d0=.0066, step=.0300, seed=11,
               cols=[(.86, .86, .82)] * 7 + [(.85, .62, .12)])
    lens_bands("slr dof", R, c, "-Y", .0300, ["16", "8", "4", "", "4", "8", "16"], .0036, .0028, (.02, .02, .02),
               (.86, .86, .82), sc=1, ticks="bottom", d0=.0105, step=.0312, seed=12,
               cols=[(.85, .62, .12), (.2, .55, .3), (.65, .2, .55), (.9, .9, .9), (.65, .2, .55), (.2, .55, .3), (.85, .62, .12)])
    lathe("slr focus grip", [(.0312, .0136), (.0320, .0140), (.0320, .0142, .0013), (.0320, .0300, .0013), (.0320, .0302),
                             (.0312, .0306)], RB, R, c, "-Y", 120)
    lens_bands("slr distance", R, c, "-Y", .0312, ["Q", "10", "5", "3", "2", "1.5", "1", ".7", ".5"], .0047, .0044,
               (.02, .02, .02), (.86, .86, .82), sc=2, ty=.55, ticks="top", d0=.0306, step=.0318, seed=13,
               cols=[(.86, .86, .82)] * 5 + [(.85, .40, .10)] * 4)
    lathe("slr front barrel", [(.0318, .0353), (.0318, .0436), (.0322, .0437)], BP, R, c, "-Y", 64)
    lathe("slr accent ring", [(.0322, .0437), (.0324, .0439), (.0324, .0447), (.0322, .0449)], CH, R, c, "-Y", 64)
    lathe("slr filter ring", [(.0322, .0449), (.0326, .0452), (.0326, .0480), (.0318, .0485), (.0288, .0486)], BK, R, c, "-Y", 64)
    lathe("slr inner wall", [(.0288, .0486), (.0282, .0441)], MT["BLK"], R, c, "-Y", 48)
    nimg = np.ones((256, 256, 3)) * .02
    arc_text(nimg, "1:1.4", 128, 128, 113, rad(-35), (.86, .86, .82), sc=2)
    arc_text(nimg, "f=50mm", 128, 128, 113, rad(35), (.86, .86, .82), sc=2)
    arc_text(nimg, "52", 128, 128, 113, rad(180), (.86, .86, .82), sc=2)
    disc("slr name ring", c + Vector((0, -.0441, 0)), .0282, imat("photo slr namering", nimg, .5), R, "-Y", .0254, 64)
    lathe("slr glass", [(.0255, .0436), (.021, .0452), (.014, .0466), (.007, .0474), (0, .0476)], MT["GLP"], R, c, "-Y", 56)
    lathe("slr inner element", [(.016, .0430), (0, .0434)], MT["GL"], R, c, "-Y", 32)
    TOP = .073
    # right shoulder (-X): speed dial, advance lever, release
    dx = -.037
    lathe("slr dial", [(.0110, 0), (.0110, .0012), (.0124, .0014), (.0124, .0016, .0007), (.0124, .0068, .0007),
                       (.0124, .0070), (.0116, .0076)], BP, R, (dx, .001, TOP), "Z", 88)
    dimg = dial_img(256, ["B", "1", "2", "4", "8", "15", "30", "60", "125", "250", "500", "1000"], bg=(.02, .02, .02),
                    fg=(.86, .86, .82), a0=-150, a1=150, rl=.68, sc=2, chrome=False,
                    cols=[(.86, .86, .82)] * 7 + [(.85, .62, .12)] + [(.86, .86, .82)] * 4)
    disc("slr dial top", (dx, .001, TOP + .0076), .0116, imat("photo slr dial", dimg, .45), R, "Z")
    ax_, ay_ = -.057, .004
    lathe("slr spindle", [(.0072, 0), (.0072, .0072), (.0062, .0078), (.0040, .0079)], CH, R, (ax_, ay_, TOP), "Z", 40)
    lever = part(f"{V}.advance_lever", (ax_, ay_, TOP + .0080), R)
    lathe("slr lever hub", [(.0040, 0), (.0066, 0), (.0068, .0012), (.0066, .0024), (.0040, .0024)], CH, lever,
          (ax_, ay_, TOP + .0080), "Z", 32)
    prism("slr lever arm", [(-.0512, .0004), (-.0200, .0075), (-.0200, .0132), (-.0514, .0080)], TOP + .0083,
          TOP + .0101, CH, lever, bev=.0005, segs=1)
    bx("slr lever tip", (-.0165, .0104, TOP + .0094), (.0080, .0070, .0046), BK, lever, .0015, 2)
    lathe("slr release collar", [(.0038, .0070), (.0038, .0118, .00025), (.0030, .0120), (.0030, .0110)], CH, R,
          (ax_, ay_, TOP), "Z", 40)
    btn = part(f"{V}.shutter_button", (ax_, ay_, TOP + .0116), R)
    lathe("slr release", [(.0026, -.002), (.0026, .0012), (.0022, .0021), (.0012, .0025), (0, .0026)], CH, btn,
          (ax_, ay_, TOP + .0116), "Z", 24)
    lathe("slr counter bezel", [(.0045, 0), (.0045, .0007), (.0034, .0009)], CH, R, (-.050, -.010, TOP), "Z", 24)
    disc("slr counter", (-.050, -.010, TOP + .0008), .0034, MT["GL"], R, "Z", segs=20)
    # left shoulder (+X): rewind knob + crank
    rx_, ry_ = .052, .002
    lathe("slr rewind knob", [(.0080, 0), (.0080, .0025), (.0125, .0027), (.0125, .0029, .0008), (.0125, .0090, .0008),
                              (.0125, .0092), (.0118, .0098), (0, .0099)], BP, R, (rx_, ry_, TOP), "Z", 80)
    zk = TOP + .0099
    crank = part(f"{V}.rewind_crank", (rx_, ry_, zk), R)
    lathe("slr crank hub", [(.0048, 0), (.0048, .0022), (.0038, .0030), (0, .0031)], CH, crank, (rx_, ry_, zk), "Z", 24)
    arm = part(f"{V}.rewind_crank_arm", (rx_ + .0030, ry_, zk + .0014), crank)
    bx("slr crank arm", (rx_ + .0078, ry_, zk + .0014), (.0105, .0042, .0016), CH, arm, .0005)
    lathe("slr crank knob", [(0, 0), (.0024, 0), (.0024, .0050), (.0018, .0056), (0, .0057)], BK, arm,
          (rx_ + .0118, ry_, zk + .0020), "Z", 16)
    # front levers / buttons
    lathe("slr timer hub", [(.0040, 0), (.0040, .0022), (0, .0024)], CH, R, (-.040, -D / 2, .052), "-Y", 20)
    bx("slr timer lever", (-.0430, -D / 2 - .0018, .0435), (.0040, .0018, .0150), CH, R, .0006, rot=(0, rad(22), 0))
    lathe("slr dof button", [(.0028, 0), (.0028, .0026), (0, .0028)], CH, R, (.037, -D / 2, .030), "-Y", 16)
    lathe("slr lens release", [(.0036, 0), (.0036, .0024), (.0030, .0029), (0, .0030)], CH, R, (.037, -D / 2, .052),
          "-Y", 20)
    for s in (-1, 1):
        lug("slr lug", (s * (W / 2 - .0005), 0, .064), s, R, CH)
    for p in [(-.024, -.012), (.024, -.012), (.040, .012), (-.044, .013)]:
        screw("slr screw", (p[0], p[1], TOP), .0011, "Z", CH, R)
    disc("slr socket", (0, 0, -.0001), .0036, MT["BLK"], R, "-Z", segs=16)
    clip(btn, "location", [(1, (0, 0, 0)), (3, (0, 0, -.0014)), (8, (0, 0, -.0014)), (12, (0, 0, 0))], f"{V}:shutter")
    clip(mirror, "rotation_euler", [(1, (0, 0, 0)), (3, (rad(-44), 0, 0)), (7, (rad(-44), 0, 0)), (11, (0, 0, 0))], f"{V}:shutter")
    clip(arm, "rotation_euler", [(1, (0, 0, 0)), (7, (0, rad(-30), 0)), (47, (0, rad(-30), 0)), (54, (0, 0, 0))], f"{V}:rewind")
    clip(crank, "rotation_euler", [(1, (0, 0, 0)), (7, (0, 0, 0)), (46, (0, 0, -2 * TAU)), (54, (0, 0, -2 * TAU))], f"{V}:rewind")
    return finalize(R)


# ====================================================================== HERO: twin lens reflex

def twin_lens():
    V = "PHOTO.twin_lens"
    R = m.empty(V)
    CH, LB, BP, BK = MT["CH"], MT["LB"], MT["BP"], MT["BK"]
    W, D = .095, .074
    prism("tlr base", rrect(W, D, .006, 4), 0, .0045, BP, R, bev=.0012)
    prism("tlr body", rrect(W - .0012, D - .0012, .0055, 4), .0045, .1135, LB, R, bev=.0004, uv=.045)
    prism("tlr top", rrect(W, D, .006, 4), .1135, .118, BP, R, bev=.0012)
    # front lens board
    bx("tlr board", (0, -.0405, .0625), (.074, .007, .106), BP, R, .0014, 2)
    for z in (.0662, .0768):
        bx("tlr plate trim", (0, -.0447, z), (.054, .0016, .0011), CH, R, .0003)
    bx("tlr plate", (0, -.0446, .0715), (.054, .0012, .0095), BP, R, .0003)
    # viewing lens
    cv = Vector((0, -.044, .094))
    lathe("tlr view bezel", [(.0205, 0), (.0205, .0030), (.0190, .0034)], CH, R, cv, "-Y", 56)
    lathe("tlr view barrel", [(.0190, .0034), (.0190, .0128), (.0183, .0132)], BP, R, cv, "-Y", 56)
    lathe("tlr view rim", [(.0183, .0132), (.0186, .0134), (.0186, .0150), (.0152, .0152)], CH, R, cv, "-Y", 56)
    lathe("tlr view inner", [(.0152, .0152), (.0148, .0122)], MT["BLK"], R, cv, "-Y", 40)
    nimg = np.ones((256, 256, 3)) * .02
    arc_text(nimg, "1:2.8", 128, 128, 112, rad(-30), (.86, .86, .82), sc=2)
    arc_text(nimg, "80mm", 128, 128, 112, rad(30), (.86, .86, .82), sc=2)
    nm = imat("photo tlr namering", nimg, .5)
    disc("tlr view ring", cv + Vector((0, -.0122, 0)), .0148, nm, R, "-Y", .0128, 48)
    lathe("tlr view glass", [(.0129, .0120), (.009, .0130), (0, .0136)], MT["GL"], R, cv, "-Y", 40)
    # taking lens with leaf shutter housing
    ct = Vector((0, -.044, .0425))
    lathe("tlr shutter", [(.0250, 0), (.0250, .0056), (.0256, .0058), (.0256, .0060, .0005), (.0256, .0084, .0005),
                          (.0256, .0086), (.0230, .0090)], CH, R, ct, "-Y", 96)
    lens_bands("tlr shutter speeds", R, ct, "-Y", .0230, ["1", "2", "4", "8", "15", "30", "60", "125", "250", "500"], .0040,
               .0030, (.62, .62, .6), (.03, .03, .03), sc=1, d0=.0090, step=.0200, metal=.9, rough=.3, seed=21)
    lathe("tlr take barrel", [(.0200, .0123), (.0200, .0170), (.0186, .0175)], BP, R, ct, "-Y", 56)
    lathe("tlr take rim", [(.0186, .0175), (.0189, .0177), (.0189, .0192), (.0156, .0194)], CH, R, ct, "-Y", 56)
    lathe("tlr take inner", [(.0156, .0194), (.0150, .0162)], MT["BLK"], R, ct, "-Y", 40)
    disc("tlr take ring", ct + Vector((0, -.0162, 0)), .0150, nm, R, "-Y", .0130, 48)
    lathe("tlr take glass", [(.0131, .0160), (.009, .0170), (0, .0176)], MT["GLP"], R, ct, "-Y", 40)
    for s in (-1, 1):
        lathe("tlr wheel", [(0, 0), (.0056, 0), (.0056, .0002, .0004), (.0056, .0038, .0004), (.0056, .0040), (0, .0040)],
              CH, R, (s * .0305, -.0485, .0405), "Z", 32)
    # focus knob (+X) and crank (-X)
    cf = Vector((W / 2, -.006, .060))
    lathe("tlr focus knob", [(.0080, 0), (.0080, .0030), (.0215, .0032), (.0215, .0034, .0007), (.0215, .0108, .0007),
                             (.0215, .0110), (.0202, .0118)], CH, R, cf, "X", 112)
    fimg = dial_img(256, ["Q", "10", "5", "3", "2", "1.5", "1.2", "1"], bg=(.02, .02, .02), fg=(.86, .86, .82),
                    a0=-150, a1=150, rl=.66, sc=2, chrome=False)
    disc("tlr focus face", cf + Vector((.0118, 0, 0)), .0202, imat("photo tlr focus", fimg, .45), R, "X", segs=56)
    lathe("tlr focus cap", [(.0050, .0118), (.0050, .0124), (0, .0126)], CH, R, cf, "X", 24)
    cc = Vector((-W / 2, .000, .060))
    lathe("tlr crank hub", [(.0120, 0), (.0120, .0055), (.0100, .0063), (0, .0064)], CH, R, cc, "-X", 48)
    bx("tlr crank arm", cc + Vector((-.0074, 0, -.013)), (.0035, .0070, .0270), CH, R, .0010)
    lathe("tlr crank knob", [(0, 0), (.0042, 0), (.0042, .0060), (.0034, .0068), (0, .0069)], BK, R,
          cc + Vector((-.0092, 0, -.0245)), "-X", 20)
    for s in (-1, 1):
        lug("tlr lug", (s * (W / 2 - .0005), .020, .106), s, R, CH)
    disc("tlr socket", (0, 0, -.0001), .0036, MT["BLK"], R, "-Z", segs=16)
    # waist level finder hood
    for p, s in [((0, -.0320, .1213), (.0700, .0011, .0066)), ((0, .0320, .1213), (.0700, .0011, .0066)),
                 ((-.0350, 0, .1213), (.0011, .0640, .0066)), ((.0350, 0, .1213), (.0011, .0640, .0066))]:
        bx("tlr hood rim", p, s, BP, R, .0003)
    gimg = np.ones((256, 256, 3)) * C((.55, .58, .54))
    gimg = gimg * (.9 + .1 * _n2(256, 256, 40, np.random.default_rng(5), 2)[..., None])
    for k in (85, 171):
        seg(gimg, (k, 0), (k, 255), 1.5, (.25, .27, .25)); seg(gimg, (0, k), (255, k), 1.5, (.25, .27, .25))
    yy, xx = np.mgrid[0:256, 0:256]
    gimg = gimg * (1 - .12 * (np.abs(np.hypot(xx - 128, yy - 128) - 34) < 1.5))[..., None]
    gimg = gimg * (1 - .08 * (np.mod(np.hypot(xx - 128, yy - 128), 9) < 1)[..., None])
    card("tlr screen", (0, 0, .1236), (.066, .060, .0006), imat("photo tlr screen", gimg, .8), R, face="+Z", edge=(.5, .5))
    lid = part(f"{V}.hood_lid", (0, .034, .1315), R)
    bx("tlr lid", (0, -.0005, .1315), (.0744, .0690, .0014), LB, lid, .0005)
    bx("tlr lid skirt f", (0, -.0344, .1272), (.0744, .0012, .0080), BP, lid, .0003)
    for s in (-1, 1):
        bx("tlr lid skirt s", (s * .0366, -.0005, .1272), (.0012, .0690, .0080), BP, lid, .0003)
    hl = part(f"{V}.hood_left", (-.0335, 0, .1250), R)
    bx("tlr hood l", (-.0205, 0, .1254), (.0260, .0580, .0008), BP, hl, .0002)
    hr = part(f"{V}.hood_right", (.0335, 0, .1262), R)
    bx("tlr hood r", (.0205, 0, .1266), (.0260, .0580, .0008), BP, hr, .0002)
    hf = part(f"{V}.hood_front", (0, -.0315, .1278), R)
    bx("tlr hood f", (0, -.0155, .1282), (.0600, .0320, .0008), BP, hf, .0002)
    clip(lid, "rotation_euler", [(1, (0, 0, 0)), (14, (rad(-105), 0, 0)), (30, (rad(-105), 0, 0))], f"{V}:hood")
    clip(hl, "rotation_euler", [(1, (0, 0, 0)), (8, (0, 0, 0)), (20, (0, rad(-90), 0)), (30, (0, rad(-90), 0))], f"{V}:hood")
    clip(hr, "rotation_euler", [(1, (0, 0, 0)), (9, (0, 0, 0)), (21, (0, rad(90), 0)), (30, (0, rad(90), 0))], f"{V}:hood")
    clip(hf, "rotation_euler", [(1, (0, 0, 0)), (12, (0, 0, 0)), (26, (rad(90), 0, 0)), (30, (rad(90), 0, 0))], f"{V}:hood")
    return finalize(R)


# ====================================================================== HERO: wooden field camera

def field_camera():
    V = "PHOTO.field_camera"
    R = m.empty(V)
    WD, BR, BEL = MT["WD"], MT["BR"], MT["BEL"]
    bx("fc base", (0, -.030, .008), (.170, .240, .016), WD, R, .0016, 2, uv=.25)
    for s in (-1, 1):
        bx("fc base cap", (s * .084, -.148, .008), (.004, .006, .0165), BR, R, .0005)
        bx("fc rail", (s * .048, -.040, .0187), (.009, .200, .0054), BR, R, .0007)
    teeth = [(-.135, .0160)]
    for i in range(48):
        y = -.135 + i * .004
        teeth += [(y + .001, .0212), (y + .003, .0212), (y + .004, .0190)]
    teeth += [(.057, .0160)]
    prism("fc rack", teeth, .036, .040, BR, R, plane="YZ", bev=0)
    # rear standard
    for c, s in [((0, .069, .186), (.170, .018, .020)), ((0, .069, .025), (.170, .018, .018)),
                 ((-.0745, .069, .105), (.021, .018, .142)), ((.0745, .069, .105), (.021, .018, .142))]:
        bx("fc rear frame", c, s, WD, R, .0012, 2, uv=.2)
    gg = np.ones((256, 256, 3)) * C((.70, .72, .68))
    gg = gg * (.92 + .08 * _n2(256, 256, 30, np.random.default_rng(9), 2)[..., None])
    for k in (64, 128, 192):
        seg(gg, (k, 0), (k, 255), 1.2, (.45, .47, .44)); seg(gg, (0, k), (255, k), 1.2, (.45, .47, .44))
    card("fc ground glass", (0, .0745, .105), (.128, .002, .142), imat("photo fc ground glass", gg, .7), R, face="+Y", edge=(.5, .5))
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * .081, .105 + sz * .086
            bx("fc corner", (x - sx * .006, .0597, z), (.016, .0010, .0040), BR, R, .0002)
            bx("fc corner", (x, .0597, z - sz * .006), (.0040, .0010, .016), BR, R, .0002)
            screw("fc corner screw", (x - sx * .003, .0592, z - sz * .003), .0009, "-Y", BR, R)
    for s in (-1, 1):
        beam("fc strut", (s * .0875, .002, .016), (s * .0875, .066, .140), .006, .0022, BR, R, up=(1, 0, 0))
        lathe("fc lock knob", [(.0040, 0), (.0040, .0020), (.0070, .0022), (.0070, .0024, .0006), (.0070, .0062, .0006),
                               (.0070, .0064), (.0060, .0070), (0, .0071)], BR, R, (s * .0886, .066, .140), "X" if s > 0 else "-X", 32)
    # bellows
    L = .132
    bel = part(f"{V}.bellows", (0, .060, .106), R)
    bm = bmesh.new()
    rings = []
    N = 23
    for i in range(N):
        t = i / (N - 1)
        hs = .058 + (.040 - .058) * t + (.0050 if i % 2 == 0 else -.0025)
        ch = .0040
        y = .060 - t * L
        pts = [(hs - ch, hs), (-hs + ch, hs), (-hs, hs - ch), (-hs, -hs + ch), (-hs + ch, -hs), (hs - ch, -hs), (hs, -hs + ch), (hs, hs - ch)]
        rings.append([bm.verts.new((p[0], y, .106 + p[1])) for p in pts])
    for i in range(N - 1):
        for k in range(8):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % 8], rings[i + 1][(k + 1) % 8], rings[i + 1][k]))
            f.normal_update()
            cen = f.calc_center_median()
            if f.normal.dot(Vector((cen.x, 0, cen.z - .106))) < 0:
                f.normal_flip()
    o = _mk("fc bellows", bm, BEL, bel, uv=.05)
    # front standard (focus carriage)
    fs = part(f"{V}.front_standard", (0, -.075, .021), R)
    bx("fc carriage", (0, -.075, .0262), (.124, .030, .010), WD, fs, .0012, 2, uv=.2)
    for s in (-1, 1):
        bx("fc upright", (s * .058, -.075, .106), (.012, .012, .150), WD, fs, .0012, 2, uv=.2)
        lathe("fc upright knob", [(.0030, 0), (.0030, .0020), (.0062, .0022), (.0062, .0024, .0005), (.0062, .0052, .0005),
                                  (.0062, .0054), (.0052, .0060), (0, .0061)], BR, fs, (s * .064, -.075, .150), "X" if s > 0 else "-X", 32)
        lathe("fc carriage knob", [(.0030, 0), (.0030, .0020), (.0055, .0022), (.0055, .0050), (0, .0052)], BR, fs,
              (s * .062, -.075, .0262), "X" if s > 0 else "-X", 24)
    bx("fc lensboard", (0, -.076, .106), (.104, .008, .104), WD, fs, .0010, 2, uv=.2)
    bx("fc bellows frame", (0, -.0705, .106), (.088, .004, .088), MT["BLK"], fs, .0006)
    c = Vector((0, -.080, .106))
    lathe("fc lens", [(.0360, 0), (.0360, .0022), (.0300, .0026), (.0270, .0032), (.0270, .0200), (.0290, .0204),
                      (.0290, .0206, .0006), (.0290, .0270, .0006), (.0290, .0272), (.0262, .0278), (.0262, .0420),
                      (.0280, .0424), (.0280, .0470), (.0245, .0474)], BR, fs, c, "-Y", 96)
    for k in range(4):
        a = rad(45 + 90 * k)
        screw("fc flange screw", c + Vector((.032 * math.cos(a), -.0023, .032 * math.sin(a))), .0012, "-Y", BR, fs)
    bx("fc stop slot plate", c + Vector((0, -.012, .0270)), (.020, .009, .0018), BR, fs, .0004)
    bx("fc stop slot", c + Vector((0, -.012, .0282)), (.016, .0025, .0010), MT["BLK"], fs, 0)
    lathe("fc lens inner", [(.0245, .0474), (.0240, .0440)], MT["BLK"], fs, c, "-Y", 48)
    lathe("fc lens glass", [(.0241, .0438), (.017, .0452), (.008, .0460), (0, .0462)], MT["GL"], fs, c, "-Y", 48)
    # focus knob on base side
    kn = part(f"{V}.focus_knob", (.085, -.030, .0105), R)
    lathe("fc focus knob", [(.0040, 0), (.0040, .0030), (.0100, .0032), (.0100, .0034, .0007), (.0100, .0100, .0007),
                            (.0100, .0102), (.0088, .0110), (0, .0111)], BR, kn, (.085, -.030, .0105), "X", 48)
    LF = .030
    clip(fs, "location", [(1, (0, 0, 0)), (16, (0, -LF, 0)), (24, (0, -LF, 0)), (40, (0, 0, 0))], f"{V}:focus")
    clip(bel, "scale", [(1, (0, 0, 0)), (16, (0, LF / L, 0)), (24, (0, LF / L, 0)), (40, (0, 0, 0))], f"{V}:focus")
    clip(kn, "rotation_euler", [(1, (0, 0, 0)), (16, (rad(-200), 0, 0)), (24, (rad(-200), 0, 0)), (40, (0, 0, 0))], f"{V}:focus")
    return finalize(R)


# ====================================================================== HERO: instant camera

def instant_camera():
    V = "PHOTO.instant_camera"
    R = m.empty(V)
    CR, GR, BK, CH = MT["CR"], MT["GR"], MT["BK"], MT["CH"]
    prof = [(-.062, 0), (.066, 0), (.066, .066), (.020, .094), (-.062, .104)]
    prism("ic body", prof, -.058, .058, CR, R, plane="YZ", bev=.0055, segs=3, uv=.1)
    bx("ic front panel", (0, -.0628, .0545), (.108, .004, .088), GR, R, .0018, 2, uv=.08)
    c = Vector((-.012, -.0648, .046))
    lathe("ic lens housing", [(.0275, 0), (.0275, .0075), (.0262, .0086), (.0236, .0090)], BK, R, c, "-Y", 64)
    lathe("ic lens ring", [(.0236, .0090), (.0236, .0108), (.0226, .0112), (.0162, .0114)], CH, R, c, "-Y", 64)
    lathe("ic lens inner", [(.0162, .0114), (.0156, .0088)], MT["BLK"], R, c, "-Y", 40)
    lathe("ic glass", [(.0157, .0086), (.010, .0098), (0, .0104)], MT["GL"], R, c, "-Y", 40)
    zimg = band_img(.0275, .006, ["1", "2", "3", "5", "10", "Q"], .0062, bg=(.03, .03, .03), fg=(.85, .85, .82), sc=2, W=1024)
    lathe("ic zone ring", [(.0277, .0010), (.0277, .0065)], imat("photo ic zones", zimg, .4), R, c, "-Y", 64, img=True)
    fwin("ic finder", (.034, -.0648, .087), .016, .012, MT["GL"], BK, R)
    lathe("ic eye ring", [(.0062, 0), (.0062, .0012), (.0048, .0016)], CH, R, (.034, -.0648, .060), "-Y", 24)
    disc("ic eye", (.034, -.0663, .060), .0048, MT["GL"], R, "-Y", segs=24)
    bx("ic flash body", (-.016, -.048, .1085), (.076, .026, .018), CR, R, .003, 2, uv=.1)
    bx("ic flash lens", (-.016, -.0612, .1085), (.066, .0016, .012), MT["FROST"], R, .0005)
    for k in range(5):
        bx("ic flash rib", (-.016, -.0622, .1037 + k * .0024), (.066, .0008, .0006), MT["FROST"], R, 0)
    btn = part(f"{V}.shutter_button", (.042, -.0648, .028), R)
    lathe("ic button", [(.0078, -.002), (.0078, .0040), (.0068, .0050), (.0040, .0055), (0, .0056)], MT["RED"], btn,
          (.042, -.0648, .028), "-Y", 32)
    lathe("ic button bezel", [(.0092, -.0002), (.0092, .0010), (.0080, .0013)], BK, R, (.042, -.0648, .028), "-Y", 32)
    bx("ic slot", (0, -.0622, .0060), (.094, .0024, .0034), MT["BLK"], R, 0)
    bx("ic slot lip", (0, -.0630, .0083), (.098, .0024, .0012), GR, R, .0004)
    pimg = np.ones((312, 256, 3)) * C((.93, .92, .88))
    pimg[12:12 + 236, 11:11 + 234] = photo("sea", 234, 236, 77, "faded")
    pm = imat("photo ic print", pimg, .35)
    pr = part(f"{V}.print", (0, -.010, .0060), R)
    card("ic print", (0, -.010, .0060), (.086, .105, .0008), pm, pr, face="+Z", edge=(.98, .02))
    fwin("ic eyepiece", (.034, .066, .060), .012, .010, MT["GL"], BK, R, axis="Y")
    bx("ic back seam", (0, .0664, .033), (.104, .0008, .0012), GR, R, 0)
    for s in (-1, 1):
        lug("ic lug", (s * .0585, .040, .060), s, R, BK, ring=False)
        tube("ic strap", [(s * .0650, .036, .060), (s * .0700, .040, .045), (s * .0690, .044, .030)], .0028, BK, R)
    disc("ic socket", (0, .010, -.0001), .004, MT["BLK"], R, "-Z", segs=16)
    lathe("ic lens surround", [(.0330, 0), (.0330, .0012), (.0300, .0030), (.0276, .0032)], GR, R, c + Vector((0, .0002, 0)), "-Y", 64)
    # lighten/darken wheel and focus slider under the finder
    lathe("ic exposure wheel", [(0, 0), (.0070, 0), (.0070, .0002, .0004), (.0070, .0040, .0004), (.0070, .0042), (0, .0042)],
          BK, R, (.056, -.040, .086), "X", 40)
    disc("ic exposure dot", (.0604, -.040, .086), .0030, MT["WHT"], R, "X", segs=16)
    bx("ic focus slot", (-.012, -.0652, .0135), (.040, .0010, .0030), MT["BLK"], R, 0)
    sl = bx("ic focus slider", (-.004, -.0662, .0135), (.0060, .0024, .0050), BK, R, .0008)
    # viewfinder hump on top rear + eyecup
    bx("ic finder hump", (.034, .040, .0890), (.026, .044, .016), CR, R, .004, 2, uv=.1)
    fwin("ic hump eyepiece", (.034, .0622, .0880), .012, .008, MT["GL"], BK, R, axis="Y")
    # back film door seam, latch and counter window
    for z in (.006, .060):
        bx("ic door seam", (0, .0662, z), (.110, .0008, .0010), GR, R, 0)
    bx("ic latch", (-.046, .0668, .034), (.006, .0024, .016), GR, R, .0008)
    lathe("ic counter ring", [(.0060, 0), (.0060, .0010), (.0048, .0013)], BK, R, (.020, .066, .040), "Y", 24)
    disc("ic counter", (.020, .0673, .040), .0048, MT["GL"], R, "Y", segs=20)
    for x in (-.045, .045):
        for y in (-.050, .055):
            lathe("ic foot", [(.0045, 0), (.0045, .0012), (0, .0014)], MT["RB"], R, (x, y, .0), "-Z", 16)
    clip(btn, "location", [(1, (0, 0, 0)), (3, (0, .0022, 0)), (7, (0, 0, 0))], f"{V}:eject")
    clip(pr, "location", [(1, (0, 0, 0)), (5, (0, 0, 0)), (22, (0, -.074, 0)), (42, (0, -.074, 0)), (54, (0, 0, 0))], f"{V}:eject")
    return finalize(R)


# ====================================================================== HERO: light meter

def light_meter():
    V = "PHOTO.light_meter"
    R = m.empty(V)
    CH, BP, BK = MT["CH"], MT["BP"], MT["BK"]
    prism("lm body", rrect(.060, .100, .014, 6, (0, .050)), -.0125, .0125, BK, R, plane="XZ", bev=.003, segs=3, uv=.06)
    prism("lm front plate", rrect(.054, .094, .011, 6, (0, .050)), -.0136, -.0122, CH, R, plane="XZ", bev=.0006, segs=1)
    prism("lm back plate", rrect(.052, .088, .010, 6, (0, .050)), .0122, .0132, BP, R, plane="XZ", bev=.0005, segs=1)
    # dial
    cd = Vector((0, -.0136, .068))
    rd = .0215
    n = 512
    img = np.ones((n, n, 3)) * C((.90, .89, .85))
    sc_ = n / (2 * rd)
    px, py = n / 2, n / 2 + .014 * sc_
    for i in range(25):
        a = -.62 + 1.40 * i / 24
        r1, r2 = .0250 * sc_, (.0275 if i % 4 == 0 else .0265) * sc_
        col = (.62, .06, .04) if i > 20 else (.04, .04, .04)
        seg(img, (px + r1 * math.sin(a), py - r1 * math.cos(a)), (px + r2 * math.sin(a), py - r2 * math.cos(a)), 2.4, col)
        if i % 4 == 0:
            rt = .0300 * sc_
            put_rot(img, glyphs(str(2 + i // 2 * 1), 2), px + rt * math.sin(a), py - rt * math.cos(a), a, (.04, .04, .04))
    for i in range(200):
        a = -.62 + 1.40 * i / 199
        rr_ = .0247 * sc_
        img[int(py - rr_ * math.cos(a)), int(px + rr_ * math.sin(a))] = (.04, .04, .04)
    seg(img, (px - .012 * sc_, py - .010 * sc_), (px + .012 * sc_, py - .010 * sc_), 1, (.5, .5, .5), .3)
    disc("lm dial face", cd + Vector((0, -.0003, 0)), rd, imat("photo lm dial", img, .5), R, "-Y", segs=56)
    lathe("lm bezel", [(.0250, 0), (.0250, .0015), (.0238, .0019), (.0216, .0019)], CH, R, cd, "-Y", 64)
    disc("lm window", cd + Vector((0, -.0016, 0)), .0218, MT["GLC"], R, "-Y", segs=48)
    ndl = part(f"{V}.needle", (0, -.0146, .054), R)
    bx("lm needle", (0, -.0146, .0685), (.0007, .0004, .029), MT["BLK"], ndl, 0)
    bx("lm needle tip", (0, -.0146, .0815), (.0012, .0004, .004), MT["RED"], ndl, 0)
    lathe("lm needle hub", [(.0020, -.0004), (.0020, .0004), (0, .0006)], MT["BLK"], ndl, (0, -.0146, .054), "-Y", 16)
    ndl.rotation_euler = (0, rad(-32), 0)
    # calculator dial
    cc = Vector((0, -.0136, .022))
    lathe("lm calc knurl", [(.0175, 0), (.0175, .0004, .0005), (.0175, .0036, .0005), (.0175, .0040), (.0150, .0045)],
          CH, R, cc, "-Y", 96)
    cimg = dial_img(256, ["1", "2", "4", "8", "15", "30", "60", "125", "250", "500"], bg=(.03, .03, .03),
                    fg=(.88, .88, .84), a0=-160, a1=160, rl=.78, sc=1, chrome=False)
    inner = dial_img(256, ["1.4", "2", "2.8", "4", "5.6", "8", "11", "16", "22"], bg=(.03, .03, .03),
                     fg=(.88, .65, .15), a0=-150, a1=150, rl=.52, sc=1, ticks=False, chrome=False)
    yy, xx = np.mgrid[0:256, 0:256]
    rr = np.hypot(xx - 128, yy - 128)
    cimg = np.where((rr < 96)[..., None], inner, cimg)
    disc("lm calc face", cc + Vector((0, -.0045, 0)), .0150, imat("photo lm calc", cimg, .4), R, "-Y", segs=48)
    lathe("lm calc cap", [(.0040, .0045), (.0040, .0052), (0, .0055)], CH, R, cc, "-Y", 24)
    bx("lm calc pointer", (0, -.0140, .0412), (.0016, .0008, .0040), MT["RED"], R, 0)
    # top diffuser dome
    ct = Vector((0, 0, .100))
    lathe("lm dome collar", [(.0132, -.0030), (.0132, .0030), (.0122, .0036)], CH, R, ct, "Z", 48)
    lathe("lm dome", [(.0122, .0036), (.0116, .0070), (.0090, .0105), (.0050, .0127), (0, .0133)], MT["WHT"], R, ct, "Z", 48)
    # side button, eyelet + cord
    lathe("lm side button", [(.0035, 0), (.0035, .0020), (.0028, .0026), (0, .0027)], CH, R, (.030, 0, .062), "X", 20)
    tor("lm eyelet", (-.0272, 0, .0040), .0030, .0010, CH, R, "Y", 16, 6)
    tube("lm cord", [(-.0300, 0, .0025), (-.0380, -.004, .0015), (-.0450, .004, .0030), (-.0330, .006, .0060)], .0012,
         MT["BLK"], R)
    clip(ndl, "rotation_euler", [(1, (0, 0, 0)), (8, (0, rad(78), 0)), (13, (0, rad(62), 0)), (17, (0, rad(69), 0)),
                                 (21, (0, rad(66), 0)), (40, (0, rad(66), 0)), (54, (0, 0, 0))], f"{V}:needle")
    return finalize(R)


# ====================================================================== HERO: box camera

def box_camera():
    V = "PHOTO.box_camera"
    R = m.empty(V)
    LBR, BP, CH = MT["LBR"], MT["BP"], MT["CH"]
    bx("bc box", (0, 0, .050), (.085, .118, .100), LBR, R, .0045, 3, uv=.05)
    bx("bc front", (0, -.0602, .050), (.0835, .0030, .0985), BP, R, .0012, 2, uv=.08)
    for z in (.016, .0205, .025, .075, .0795, .084):
        if z > .07:
            bx("bc deco", (0, -.0619, z), (.034, .0007, .0014), CH, R, .0002)
        else:
            bx("bc deco", (0, -.0619, z), (.074, .0007, .0014), CH, R, .0002)
    c = Vector((0, -.0617, .050))
    lathe("bc lens ring", [(.0135, 0), (.0135, .0020), (.0118, .0027), (.0108, .0027)], CH, R, c, "-Y", 48)
    lathe("bc lens cone", [(.0108, .0027), (.0080, .0003)], MT["BLK"], R, c, "-Y", 40)
    lathe("bc glass", [(.0081, .0002), (.006, .0010), (0, .0014)], MT["GL"], R, c, "-Y", 32)
    for s in (-1, 1):
        fwin("bc finder", (s * .0280, -.0617, .0840), .0105, .0105, MT["GL"], CH, R)
        fwin("bc finder top", (s * .0280, -.044, .1000), .0105, .0105, MT["GL"], CH, R, axis="Z")
        lathe("bc pull", [(.0020, 0), (.0020, .0040), (.0030, .0044), (.0030, .0058), (0, .0060)], CH, R,
              (s * .012, -.050, .100), "Z", 16)
    # handle strap
    tube("bc handle", [(0, -.034, .1005), (0, -.026, .1095), (0, 0, .1130), (0, .026, .1095), (0, .034, .1005)], .0026,
         MT["LT"], R)
    for s in (-1, 1):
        bx("bc handle clip", (0, s * .035, .1012), (.010, .007, .0022), CH, R, .0005)
    # winding knob (+X)
    wk = part(f"{V}.wind_knob", (.0425, .030, .068), R)
    lathe("bc wind knob", [(.0060, 0), (.0060, .0030), (.0090, .0032), (.0090, .0034, .0006), (.0090, .0078, .0006),
                           (.0090, .0080), (.0080, .0087), (0, .0088)], CH, wk, (.0425, .030, .068), "X", 48)
    bx("bc wind key", (.0425 + .0098, .030, .068), (.0028, .0036, .0150), CH, wk, .0006)
    # shutter lever (+X front)
    sl = part(f"{V}.shutter_lever", (.0430, -.040, .040), R)
    lathe("bc lever pivot", [(.0040, 0), (.0040, .0018), (0, .0020)], CH, sl, (.0430, -.040, .040), "X", 16)
    bx("bc lever", (.0446, -.040, .0505), (.0016, .0040, .022), CH, sl, .0005)
    sph("bc lever ball", (.0446, -.040, .0620), .0030, MT["BLK"], sl, 12, 6)
    # back: red window + latches
    lathe("bc red ring", [(.0068, 0), (.0068, .0012), (.0052, .0015)], CH, R, (0, .059, .062), "Y", 24)
    disc("bc red window", (0, .0603, .062), .0052, MT["RED"], R, "Y", segs=24)
    for s in (-1, 1):
        lathe("bc latch", [(.0040, 0), (.0040, .0022), (.0030, .0028), (0, .0029)], CH, R, (s * .0425, .046, .090),
              "X" if s > 0 else "-X", 16)
        for z in (.004, .096):
            bx("bc corner", (s * .040, .056, z), (.006, .007, .006), CH, R, .0012)
    clip(sl, "rotation_euler", [(1, (0, 0, 0)), (4, (rad(40), 0, 0)), (7, (rad(-8), 0, 0)), (11, (0, 0, 0))], f"{V}:shutter")
    clip(wk, "rotation_euler", [(1, (0, 0, 0)), (24, (TAU, 0, 0)), (28, (TAU, 0, 0))], f"{V}:wind")
    return finalize(R)


# ====================================================================== ITEMS

def lens_standard():
    V = "PHOTO.lens_standard"
    R = m.empty(V)
    CH, BK = MT["CH"], MT["BK"]
    c = Vector((0, 0, 0))
    lathe("ls rear cap", [(0, 0), (.0255, 0), (.0262, .0008), (.0262, .0010, .0008), (.0262, .0095, .0008),
                          (.0262, .0097), (.0250, .0105), (.0235, .0108)], BK, R, c, "Z", 96)
    lathe("ls mount", [(.0235, .0108), (.0240, .0110), (.0240, .0150), (.0248, .0152)], CH, R, c, "Z", 64)
    fr = part(f"{V}.focus_ring", (0, 0, 0), R)
    lathe("ls zebra chrome", [(.0248, .0152), (.0251, .0155), (.0251, .0160)], CH, fr, c, "Z", 64)
    lathe("ls zebra black 1", [(.0251, .0160), (.0251, .0162, .0006), (.0251, .0200, .0006), (.0251, .0202)], BK, fr, c, "Z", 112)
    lathe("ls zebra chrome 2", [(.0251, .0202), (.0251, .0215)], CH, fr, c, "Z", 64)
    lathe("ls zebra black 2", [(.0251, .0215), (.0251, .0217, .0006), (.0251, .0255, .0006), (.0251, .0257)], BK, fr, c, "Z", 112)
    lens_bands("ls distance", fr, c, "Z", .0251, ["Q", "10", "5", "3", "2", "1.5", "1", ".8", ".6"], .0042, .0043,
               (.62, .62, .6), (.03, .03, .03), sc=2, ticks="bottom", metal=.9, rough=.3, d0=.0257, step=.0245, seed=31)
    lens_bands("ls dof", R, c, "Z", .0245, ["16", "8", "4", "", "4", "8", "16"], .0034, .0025, (.62, .62, .6),
               (.03, .03, .03), sc=1, ticks="top", metal=.9, rough=.3, d0=.0303, step=.0248, seed=32)
    lathe("ls ap knurl", [(.0248, .0331), (.0248, .0333, .0005), (.0248, .0350, .0005), (.0248, .0352)], BK, R, c, "Z", 96)
    lens_bands("ls aperture", R, c, "Z", .0248, ["2", "2.8", "4", "5.6", "8", "11", "16"], .0045, .0033, (.02, .02, .02),
               (.86, .86, .82), sc=2, d0=.0352, step=.0240, seed=33)
    lathe("ls front", [(.0240, .0388), (.0236, .0392), (.0236, .0450), (.0242, .0454), (.0242, .0480), (.0205, .0483)],
          CH, R, c, "Z", 64)
    lathe("ls inner", [(.0205, .0483), (.0200, .0455)], MT["BLK"], R, c, "Z", 48)
    nimg = np.ones((256, 256, 3)) * .02
    arc_text(nimg, "1:2", 128, 128, 112, rad(-30), (.86, .86, .82), sc=2)
    arc_text(nimg, "f=5cm", 128, 128, 112, rad(30), (.86, .86, .82), sc=2)
    disc("ls name ring", (0, 0, .0455), .0200, imat("photo ls namering", nimg, .5), R, "Z", .0180, 48)
    lathe("ls glass", [(.0181, .0453), (.012, .0467), (0, .0474)], MT["GLP"], R, c, "Z", 48)
    clip(fr, "rotation_euler", [(1, (0, 0, 0)), (14, (0, 0, rad(80))), (20, (0, 0, rad(80))), (32, (0, 0, 0))], f"{V}:focus")
    return finalize(R)


def lens_tele():
    V = "PHOTO.lens_tele"
    R = m.empty(V)
    CH, BP, BK, RB = MT["CH"], MT["BP"], MT["BK"], MT["RB"]
    c = Vector((0, .088, .046))
    lathe("lt rear cap", [(0, 0), (.0270, 0), (.0285, .0008), (.0285, .0010, .0008), (.0285, .0100, .0008),
                          (.0285, .0102), (.0275, .0110)], BK, R, c, "-Y", 96)
    lathe("lt mount", [(.0275, .0110), (.0285, .0112), (.0285, .0150), (.0295, .0152)], CH, R, c, "-Y", 64)
    lathe("lt ap knurl", [(.0295, .0152), (.0300, .0155), (.0300, .0157, .0006), (.0300, .0185, .0006), (.0300, .0187)],
          BK, R, c, "-Y", 96)
    lens_bands("lt aperture", R, c, "-Y", .0300, ["32", "22", "16", "11", "8", "5.6", "4"], .0046, .0038, (.02, .02, .02),
               (.86, .86, .82), sc=2, d0=.0187, step=.0305, seed=41)
    lathe("lt barrel 1", [(.0305, .0228), (.0305, .0560), (.0312, .0562)], BP, R, c, "-Y", 64)
    lathe("lt collar", [(.0312, .0562), (.0345, .0568), (.0345, .0720), (.0312, .0726)], BP, R, c, "-Y", 64)
    yc = c.y - .0644
    bx("lt foot stem", (0, yc, .0125), (.012, .012, .010), BP, R, .0012)
    bx("lt foot", (0, yc, .0035), (.028, .040, .007), BP, R, .0015, 2)
    disc("lt foot socket", (0, yc, -.0001), .0035, MT["BLK"], R, "-Z", segs=16)
    lathe("lt collar knob", [(.0040, 0), (.0040, .0030), (.0060, .0032), (.0060, .0034, .0005), (.0060, .0070, .0005),
                             (.0060, .0072), (0, .0074)], CH, R, (.0340, yc, .052), "X", 32)
    lathe("lt barrel 2", [(.0312, .0726), (.0312, .0780), (.0322, .0782)], BP, R, c, "-Y", 64)
    lathe("lt focus grip", [(.0322, .0782), (.0328, .0786), (.0328, .0788, .0012), (.0328, .1160, .0012), (.0328, .1162),
                            (.0322, .1166)], RB, R, c, "-Y", 120)
    lens_bands("lt distance", R, c, "-Y", .0322, ["Q", "30", "15", "10", "7", "5", "4", "3.5"], .0050, .0074,
               (.02, .02, .02), (.86, .86, .82), sc=2, ticks="top", d0=.1166, step=.0326, seed=42,
               cols=[(.86, .86, .82)] * 4 + [(.85, .40, .10)] * 4)
    lathe("lt barrel 3", [(.0326, .1243), (.0330, .1400), (.0340, .1405)], BP, R, c, "-Y", 64)
    lathe("lt hood", [(.0340, .1405), (.0400, .1420), (.0400, .1760), (.0386, .1765)], BP, R, c, "-Y", 72)
    lathe("lt hood inner", [(.0386, .1765), (.0372, .1452), (.0300, .1450)], MT["BLK"], R, c, "-Y", 56)
    nimg = np.ones((256, 256, 3)) * .02
    arc_text(nimg, "1:4", 128, 128, 112, rad(-30), (.86, .86, .82), sc=2)
    arc_text(nimg, "f=200mm", 128, 128, 112, rad(35), (.86, .86, .82), sc=2)
    disc("lt name ring", c + Vector((0, -.1449, 0)), .0300, imat("photo lt namering", nimg, .5), R, "-Y", .0272, 56)
    lathe("lt glass", [(.0273, .1446), (.020, .1462), (.010, .1472), (0, .1476)], MT["GLP"], R, c, "-Y", 56)
    return finalize(R)


def film_canister():
    V = "PHOTO.film_canister"
    R = m.empty(V)
    CH, BK = MT["CH"], MT["BK"]
    c = Vector((0, 0, 0))
    lathe("fcn bottom", [(0, 0), (.0128, 0), (.0131, .0008), (.0131, .0022), (.0122, .0024)], CH, R, c, "Z", 48)
    Wd, Hd = 512, int(512 * .0432 / (TAU * .0122))
    img = np.ones((Hd, Wd, 3)) * C((.17, .36, .45))
    img = img * (.92 + .1 * _n2(Wd, Hd, 20, np.random.default_rng(3), 2)[..., None])
    img[int(Hd * .14):int(Hd * .24)] = (.88, .84, .74)
    img[int(Hd * .76):int(Hd * .86)] = (.86, .42, .10)
    for u in (.5, .02, .98):
        put(img, glyphs("400", 5, 6), Wd * u, Hd * .5, (.95, .93, .86))
    put(img, glyphs("36", 2), Wd * .5 + 62, Hd * .19, (.17, .36, .45))
    lathe("fcn label", [(.0122, .0024), (.0122, .0456)], imat("photo canister label", img, .35), R, c, "Z", 48, img=True)
    lathe("fcn top", [(.0122, .0456), (.0131, .0458), (.0131, .0472), (.0128, .0480), (.0060, .0482)], CH, R, c, "Z", 48)
    lathe("fcn spool", [(.0060, .0482), (.0045, .0484), (.0045, .0545), (.0035, .0550), (0, .0551)], BK, R, c, "Z", 24)
    bx("fcn lip", (.0118, -.0040, .0240), (.0026, .0055, .0405), MT["BLK"], R, .0006)
    pts, ups = [], []
    for i in range(9):
        t = i / 8
        a = -.3 - t * 1.1
        pts.append((.0130 + t * .016 * math.cos(.4 * t), -.0045 - t * .022 + .006 * t * t, .0075))
        ups.append((0, 0, 1))
    ribbon("fcn leader", pts, ups, .029, MT["FILM"], R)
    return finalize(R)


def film_box():
    V = "PHOTO.film_box"
    R = m.empty(V)
    Wb, Db, Hb = .038, .034, .064
    IW, IH = 1024, 768
    img = np.ones((IH, IW, 3)) * C((.36, .16, .30))
    img = img * (.92 + .1 * _n2(IW, IH, 30, np.random.default_rng(8), 2)[..., None])
    pxm = 256 / .038
    fh = int(.064 * pxm)
    rect = {}

    def region(key, col0, w_m):
        x0 = col0
        x1 = x0 + int(w_m * pxm)
        rect[key] = (x0 / IW, 1 - fh / IH, x1 / IW, 1.0)
        return x0, x1

    for key, col0, w_m in [("-Y", 0, Wb), ("+Y", 256, Wb), ("+X", 512, Db), ("-X", 768, Db)]:
        x0, x1 = region(key, col0, w_m)
        cx = (x0 + x1) / 2
        sub = img[:fh, x0:x1]
        hh = sub.shape[0]
        for k in range(hh):
            xs = int((k * .6) % (x1 - x0))
        diag = np.add.outer(np.arange(hh), np.arange(x1 - x0) * 1.3)
        stripe = (np.abs(diag - hh * .55) < 26)
        sub[stripe] = (.86, .66, .18)
        if key in ("-Y", "+Y"):
            put(img, glyphs("400", 7, 8), cx, fh * .30, (.95, .93, .86))
            put(img, glyphs("ISO 400", 2), cx, fh * .80, (.95, .93, .86))
            put(img, glyphs("36", 3), cx, fh * .90, (.95, .93, .86))
        else:
            put(img, glyphs("400", 4), cx, fh * .25, (.95, .93, .86))
            for k in range(6):
                seg(img, (x0 + 30, fh * .62 + k * 14), (x1 - 30 - (k % 3) * 25, fh * .62 + k * 14), 3, (.86, .82, .74))
    th = int(Db * pxm)
    img[fh:fh + th, 0:256] = (.86, .66, .18)
    put(img, glyphs("ISO 400", 2), 128, fh + th / 2, (.36, .16, .30))
    rect["+Z"] = (0, 1 - (fh + th) / IH, 256 / IW, 1 - fh / IH)
    rect["-Z"] = (256 / IW, 1 - (fh + th) / IH, 512 / IW, 1 - fh / IH)
    mt = imat("photo film box print", img, .55)
    card("fb box", (0, 0, Hb / 2), (Wb, Db, Hb), mt, R, rects=rect, edge=(.002, .998))
    return finalize(R)


def slide_mount_stack():
    V = "PHOTO.slide_mount_stack"
    R = m.empty(V)
    T = 256
    img = np.ones((2 * T, 4 * T, 3)) * C((.90, .88, .82))
    img = img * (.95 + .06 * _n2(4 * T, 2 * T, 60, np.random.default_rng(2), 2)[..., None])
    ww, wh = int(T * .036 / .050), int(T * .024 / .050)
    for i in range(8):
        tx, ty = (i % 4) * T, (i // 4) * T
        cx, cy = tx + T // 2, ty + T // 2
        x0, y0 = cx - ww // 2, cy - wh // 2
        img[y0 - 4:y0 + wh + 4, x0 - 4:x0 + ww + 4] *= .85
        img[y0:y0 + wh, x0:x0 + ww] = photo(KINDS[i % 5], ww, wh, 100 + i, "faded")
        put(img, glyphs(str(10 + i * 3), 2), tx + 30, ty + 26, (.35, .33, .30))
        put(img, glyphs("35", 1), tx + T - 28, ty + T - 22, (.45, .43, .40))
        yy, xx = np.mgrid[0:16, 0:16]
        dot = (np.hypot(xx - 8, yy - 8) < 5)
        img[ty + T - 40:ty + T - 24, tx + 20:tx + 36][dot] = (.70, .10, .07)
    mt = imat("photo slide atlas", img, .55)
    rng = np.random.default_rng(14)
    t = .0017
    for i in range(16):
        k = i % 8
        rect = ((k % 4) / 4, 1 - (k // 4 + 1) / 2, (k % 4 + 1) / 4, 1 - (k // 4) / 2)
        ang = (rng.random() - .5) * .14
        off = ((rng.random() - .5) * .003, (rng.random() - .5) * .003)
        card("sm slide", (off[0], off[1], t / 2 + i * t), (.050, .050, t), mt, R, face="+Z", rect=rect,
             edge=(rect[0] + .01, rect[1] + .01), rot=(0, 0, ang))
    for j, (dx, dy, ang) in enumerate([(.024, -.016, .5), (.030, .006, -.35)]):
        k = 5 + j
        rect = ((k % 4) / 4, 1 - (k // 4 + 1) / 2, (k % 4 + 1) / 4, 1 - (k // 4) / 2)
        card("sm loose", (dx, dy, t / 2 + j * t), (.050, .050, t), mt, R, face="+Z", rect=rect,
             edge=(rect[0] + .01, rect[1] + .01), rot=(0, 0, ang))
    Hs = 16 * t
    bx("sm band top", (0, 0, Hs + .0004), (.0042, .0515, .0008), MT["BAND"], R, 0)
    bx("sm band bot", (0, 0, -.0001), (.0042, .0515, .0006), MT["BAND"], R, 0)
    for s in (-1, 1):
        bx("sm band side", (0, s * .0257, Hs / 2), (.0042, .0008, Hs + .0010), MT["BAND"], R, 0)
    return finalize(R)


def contact_sheet():
    V = "PHOTO.contact_sheet"
    R = m.empty(V)
    IW, IH = 960, 768
    pxm = IW / .254
    img = np.ones((IH, IW, 3)) * C((.93, .92, .88))
    img = img * (.96 + .05 * _n2(IW, IH, 30, np.random.default_rng(4), 3)[..., None])
    sh = int(.0335 * pxm)
    fw, fhh, pitch = int(.036 * pxm), int(.024 * pxm), int(.038 * pxm)
    x_start = (IW - 6 * pitch) // 2
    y_start = (IH - 6 * sh) // 2
    n = 0
    for row in range(6):
        y0 = y_start + row * sh
        img[y0:y0 + sh - 2, x_start - 20:x_start + 6 * pitch + 10] = .10
        for k in range(int((6 * pitch + 30) / 18)):
            hx = x_start - 14 + k * 18
            img[y0 + 3:y0 + 11, hx:hx + 8] = .02
            img[y0 + sh - 13:y0 + sh - 5, hx:hx + 8] = .02
        for f in range(6):
            fx = x_start + f * pitch + (pitch - fw) // 2
            fy = y0 + (sh - fhh) // 2
            img[fy:fy + fhh, fx:fx + fw] = photo(KINDS[(row * 6 + f) % 6], fw, fhh, 300 + n, "bw")
            put(img, glyphs(str(n + 1), 1), fx + fw // 2, y0 + sh - 3 - 4, (.85, .85, .82))
            n += 1
    gx, gy = x_start + 3 * pitch + pitch // 2, y_start + 2 * sh + sh // 2
    for i in range(40):
        a0, a1 = TAU * i / 40, TAU * (i + 1) / 40
        seg(img, (gx + 80 * math.cos(a0), gy + 52 * math.sin(a0)), (gx + 80 * math.cos(a1), gy + 52 * math.sin(a1)), 4,
            (.72, .12, .10), .85)
    fx, fy = x_start + pitch // 2, y_start + 4 * sh + sh // 2
    seg(img, (fx - 40, fy - 25), (fx + 40, fy + 25), 4, (.72, .12, .10), .85)
    seg(img, (fx - 40, fy + 25), (fx + 40, fy - 25), 4, (.72, .12, .10), .85)
    mt = imat("photo contact sheet", img, .45)
    bm = bmesh.new()
    uvl = _uvlayer(bm)
    NX, NY = 16, 13
    rng = np.random.default_rng(6)
    wav = rng.random((NY + 1, NX + 1)) * .0006
    vs = {}
    for j in range(NY + 1):
        for i in range(NX + 1):
            u, v = i / NX, j / NY
            z = .0004 + wav[j, i] + .006 * max(0, u - .82) ** 2 / .0324 * max(0, v - .7) / .3 + .002 * max(0, .15 - u) / .15 * v
            vs[i, j] = bm.verts.new(((u - .5) * .254, (v - .5) * .203, z))
    for j in range(NY):
        for i in range(NX):
            f = bm.faces.new((vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]))
            for lp in f.loops:
                co = lp.vert.co
                lp[uvl].uv = (co.x / .254 + .5, co.y / .203 + .5)
    _mk("cs sheet", bm, mt, R, smooth=True)
    return finalize(R)


def picture_frame_gilt():
    V = "PHOTO.picture_frame_gilt"
    R = m.empty(V)
    GILT = MT["GILT"]
    W, H = .150, .195
    prof = [(.020, 0), (0, 0), (0, .010), (.002, .014), (.0035, .017), (.0060, .0195), (.0085, .0185), (.0105, .0160),
            (.0130, .0140), (.0160, .0142), (.0185, .0160), (.0205, .0158), (.0225, .0130), (.0245, .0090), (.0260, .0060),
            (.0260, .0030), (.0200, .0030)]
    bm = bmesh.new()
    rings = []
    for o, h in prof:
        hw, hh = W / 2 - o, H / 2 - o
        rings.append([bm.verts.new((x, -h, z + H / 2)) for x, z in [(hw, hh), (-hw, hh), (-hw, -hh), (hw, -hh)]])
    inward = [Vector((0, 0, -1)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((-1, 0, 0))]
    n = len(prof)
    for i in range(n):
        i2 = (i + 1) % n
        do, dh = prof[i2][0] - prof[i][0], prof[i2][1] - prof[i][1]
        for k in range(4):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % 4], rings[i2][(k + 1) % 4], rings[i2][k]))
            f.normal_update()
            want = inward[k] * (-dh) + Vector((0, -1, 0)) * do
            if f.normal.dot(want) < 0:
                f.normal_flip()
    _mk("pf moulding", bm, GILT, R, smooth=25, uv=.04)
    # bead row on the top ridge and on the inner ridge
    for (o, h, step, rb) in [(.006, .0195, .0055, .0016), (.0185, .0162, .0045, .0011)]:
        hw, hh = W / 2 - o, H / 2 - o
        per = 2 * (2 * hw + 2 * hh)
        cnt = int(per / step)
        bmb = bmesh.new()
        for i in range(cnt):
            s = i / cnt * per
            if s < 2 * hw:
                x, z = -hw + s, hh
            elif s < 2 * hw + 2 * hh:
                x, z = hw, hh - (s - 2 * hw)
            elif s < 4 * hw + 2 * hh:
                x, z = hw - (s - 2 * hw - 2 * hh), -hh
            else:
                x, z = -hw, -hh + (s - 4 * hw - 2 * hh)
            r = bmesh.ops.create_uvsphere(bmb, u_segments=6, v_segments=4, radius=rb)
            bmesh.ops.translate(bmb, vec=Vector((x, -h + rb * .3, z + H / 2)), verts=r["verts"])
        _mk("pf beads", bmb, GILT, R, smooth=True, uv=.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = sx * (W / 2 - .010), H / 2 + sz * (H / 2 - .010)
            sph("pf corner shell", (cx, -.0200, cz), .0090, GILT, R, 12, 6, (1, .45, 1))
            for k in range(3):
                a = rad(-90 + 45 * k)
                dx, dz = math.cos(a) * -sx, math.sin(a) * -sz
                sph("pf leaf", (cx + dx * .010, -.0185, cz + dz * .010), .0045, GILT, R, 8, 4, (1, .5, 1))
    pimg = np.ones((352, 256, 3))
    pimg[:] = photo("tree", 256, 352, 58, "sepia")
    card("pf photo", (0, -.0024, H / 2), (W - .042, .0004, H - .042), imat("photo frame sepia", pimg, .4), R, face="-Y",
         edge=(.5, .5))
    bx("pf glass", (0, -.0028, H / 2), (W - .044, .0003, H - .044), MT["GLC"], R, 0)
    bx("pf backing", (0, .0010, H / 2), (W - .022, .002, H - .022), MT["CB"], R, .0004, uv=.1)
    tilt = Matrix.Rotation(rad(-12), 4, "X")
    for o in list(R.children):
        o.matrix_basis = tilt @ o.matrix_basis
    p0 = tilt @ Vector((0, .002, .105))
    beam("pf strut", p0, Vector((0, p0.y + .050, .001)), .022, .0025, MT["BLK"], R, up=(0, 1, 0))
    return finalize(R)


def loupe():
    V = "PHOTO.loupe"
    R = m.empty(V)
    BK = MT["BK"]
    for c, s in [((0, -.0185, .0025), (.042, .005, .005)), ((0, .0185, .0025), (.042, .005, .005)),
                 ((-.0185, 0, .0025), (.005, .032, .005)), ((.0185, 0, .0025), (.005, .032, .005))]:
        bx("lp base", c, s, BK, R, .0008, 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam("lp leg", (sx * .0185, sy * .0185, .004), (sx * .0105, sy * .0105, .0385), .0042, .0042, BK, R, .0008)
    c = Vector((0, 0, .036))
    lathe("lp head", [(.0120, 0), (.0170, 0), (.0176, .0010), (.0176, .0022), (.0176, .0024, .0005), (.0176, .0072, .0005),
                      (.0176, .0074), (.0166, .0086), (.0140, .0090), (.0132, .0080)], BK, R, c, "Z", 80)
    lathe("lp lens", [(0, .0030), (.0134, .0030), (.0134, .0068), (.010, .0080), (.005, .0087), (0, .0089)], MT["GLC"], R,
          c, "Z", 40)
    bx("lp skirt", (0, 0, .0010), (.030, .030, .0004), MT["GLC"], R, 0)
    return finalize(R)


def film_reel_tin():
    V = "PHOTO.film_reel_tin"
    R = m.empty(V)
    ZN = MT["ZN"]
    c = Vector((0, 0, 0))
    lathe("rt tin", [(0, 0), (.0690, 0), (.0700, .0010), (.0700, .0170), (.0706, .0175), (.0706, .0186), (.0694, .0189),
                     (.0686, .0184), (.0686, .0016), (0, .0016)], ZN, R, c, "Z", 96, uvs=.06)
    lathe("rt film", [(.0560, .0030), (.0560, .0128), (.0120, .0128)], MT["FILM"], R, c, "Z", 72)
    n = 512
    img = np.ones((n, n, 3)) * C((.55, .56, .55))
    img = img * (.85 + .2 * _n2(n, n, 8, np.random.default_rng(1), 3)[..., None])
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    rr = np.hypot(xx - n / 2, yy - n / 2) / (n / 2)
    an = np.arctan2(yy - n / 2, xx - n / 2)
    holes = (rr > .25) & (rr < .82) & (np.cos(5 * an) > .25)
    img[holes] = C((.10, .05, .02))[0, 0]
    img[(rr < .16) & (rr > .07)] *= .7
    img[rr < .07] = .05
    disc("rt reel flange", (0, 0, .0140), .0640, imat("photo reel flange", img, .35, .8), R, "Z", segs=72)
    lid = part(f"{V}.lid", (0, .0712, .0178), R)
    lathe("rt lid", [(0, .0038), (.0705, .0038), (.0705, .0004), (.0712, 0), (.0718, .0005), (.0718, .0042), (.0712, .0047),
                     (.0650, .0047), (.0640, .0052), (.0600, .0052), (.0590, .0047), (0, .0047)], ZN, lid, (0, 0, .0165),
          "Z", 96, uvs=.06)
    limg = np.ones((256, 256, 3)) * C((.88, .84, .72))
    limg = limg * (.92 + .1 * _n2(256, 256, 20, np.random.default_rng(7), 3)[..., None])
    put(limg, glyphs("16", 5), 128, 80, (.12, .14, .30))
    rng = np.random.default_rng(12)
    for k in range(3):
        y = 130 + k * 28
        xs = 50
        while xs < 200:
            x2 = xs + 10 + rng.random() * 18
            seg(limg, (xs, y + rng.random() * 6 - 3), (x2, y + rng.random() * 6 - 3), 2.2, (.12, .14, .30))
            xs = x2 + 3
    disc("rt label", (0, 0, .0213), .0300, imat("photo reel label", limg[::-1, ::-1].copy(), .8), lid, "Z", segs=40)
    clip(lid, "rotation_euler", [(1, (0, 0, 0)), (10, (rad(-62), 0, 0)), (30, (rad(-62), 0, 0)), (42, (0, 0, 0))], f"{V}:lid")
    return finalize(R)


def tripod_mini():
    V = "PHOTO.tripod_mini"
    R = m.empty(V)
    CH, BP, BK, RB = MT["CH"], MT["BP"], MT["BK"], MT["RB"]
    lathe("tp hub", [(0, .140), (.0150, .140), (.0175, .144), (.0175, .154), (.0120, .158), (0, .158)], BP, R, (0, 0, 0), "Z", 36)
    for k in range(3):
        a = rad(90 + 120 * k)
        d = Vector((math.cos(a), math.sin(a), 0))
        top = d * .0165 + Vector((0, 0, .150))
        foot = d * .105 + Vector((0, 0, .0062))
        bx("tp hinge", d * .0185 + Vector((0, 0, .150)), (.008, .008, .010), BP, R, .0012, rot=(0, 0, a))
        mid = top.lerp(foot, .55)
        rod("tp leg upper", top, mid, .0058, BP, R, 14)
        rod("tp collar", top.lerp(foot, .52), top.lerp(foot, .58), .0068, BK, R, 14)
        rod("tp leg lower", top.lerp(foot, .55), foot, .0043, CH, R, 12)
        sph("tp foot", foot, .0062, RB, R, 12, 6)
    rod("tp column", (0, 0, .128), (0, 0, .197), .0060, CH, R, 20)
    lathe("tp lock", [(0, 0), (.0040, 0), (.0040, .0040), (.0060, .0042), (.0060, .0044, .0006), (.0060, .0080, .0006),
                      (.0060, .0082), (0, .0084)], BK, R, (.0170, 0, .149), "X", 24)
    lathe("tp socket", [(.0062, .1960), (.0132, .1975), (.0132, .2050), (.0104, .2090)], BP, R, (0, 0, 0), "Z", 36)
    sph("tp ball", (0, 0, .2070), .0108, CH, R, 20, 10)
    rod("tp stem", (0, 0, .2140), (0, 0, .2230), .0042, CH, R, 16)
    lathe("tp plate", [(0, .2225), (.0170, .2225), (.0172, .2262), (0, .2262)], BP, R, (0, 0, 0), "Z", 40)
    disc("tp pad", (0, 0, .2265), .0158, RB, R, "Z", segs=40)
    lathe("tp screw", [(.0030, .2265), (.0030, .2312), (.0024, .2318), (0, .2318)], CH, R, (0, 0, 0), "Z", 16)
    lathe("tp ball knob", [(.0030, 0), (.0030, .0030), (.0055, .0032), (.0055, .0034, .0005), (.0055, .0072, .0005),
                           (.0055, .0074), (0, .0076)], BK, R, (.0128, 0, .2015), "X", 24)
    return finalize(R)


def flash_bulb_unit():
    V = "PHOTO.flash_bulb_unit"
    R = m.empty(V)
    CH, BK, AL, BP = MT["CH"], MT["BK"], MT["AL"], MT["BP"]
    c = Vector((0, 0, 0))
    lathe("fl base cap", [(0, 0), (.0150, 0), (.0162, .0015), (.0162, .0045), (.0156, .0048)], CH, R, c, "Z", 40)
    lathe("fl handle", [(.0156, .0048), (.0156, .0200), (.0158, .0202, .0006), (.0158, .0700, .0006), (.0156, .0702),
                        (.0156, .0950), (.0160, .0955)], BK, R, c, "Z", 64)
    lathe("fl collar", [(.0160, .0955), (.0162, .0960), (.0162, .1040), (.0120, .1048), (0, .1050)], CH, R, c, "Z", 40)
    lathe("fl test btn", [(.0030, 0), (.0030, .0022), (0, .0024)], MT["RED"], R, (0, -.0157, .086), "-Y", 16)
    bx("fl bracket", (0, -.006, .1125), (.014, .022, .016), BP, R, .0015, 2)
    cs = Vector((0, -.012, .128))
    lathe("fl socket", [(0, -.010), (.0112, -.010), (.0112, .0060), (.0090, .0080), (.0090, .0140), (.0070, .0145)], CH, R, cs,
          "-Y", 40)
    cb = cs + Vector((0, -.032, 0))
    lathe("fl bulb neck", [(.0068, -.018), (.0068, -.012), (.0060, -.010)], MT["CH"], R, cb, "-Y", 24)
    lathe("fl bulb", [(.0060, -.0105), (.0105, -.0050), (.0122, .0020), (.0108, .0090), (.0060, .0130), (0, .0140)],
          MT["GLC"], R, cb, "-Y", 32)
    sph("fl foil", cb + Vector((0, -.001, 0)), .0068, fl("photo bulb foil", (.75, .75, .72), 1.0, .5), R, 10, 6, (1, 1.2, 1))
    disc("fl blue dot", cb + Vector((0, -.0141, 0)), .0035, fl("photo blue dot", (.08, .22, .62), 0, .3), R, "-Y", segs=16)
    hub = cs + Vector((0, -.0145, 0))
    lathe("fl hub", [(.0145, 0), (.0145, .0020), (.0095, .0024)], CH, R, hub, "-Y", 40)
    f = .030
    blades = []
    NB = 8
    for i in range(NB):
        bp = part(f"{V}.blade_{i}", hub, R)
        bm = bmesh.new()
        uvl = _uvlayer(bm)
        grid = {}
        RS = [.0145, .030, .046, .060, .072]
        AS = np.linspace(-26, 26, 6)
        for a_i, a in enumerate(AS):
            for r_i, rr in enumerate(RS):
                x = rr * math.sin(rad(a))
                z = rr * math.cos(rad(a))
                y = -(rr * rr) / (4 * f) - .002 - i * .00045
                grid[a_i, r_i] = bm.verts.new(hub + Vector((x, y, z)))
        for a_i in range(len(AS) - 1):
            for r_i in range(len(RS) - 1):
                fc = bm.faces.new((grid[a_i, r_i], grid[a_i + 1, r_i], grid[a_i + 1, r_i + 1], grid[a_i, r_i + 1]))
                fc.normal_update()
                if fc.normal.y > 0:
                    fc.normal_flip()
                for lp in fc.loops:
                    co = lp.vert.co
                    lp[uvl].uv = (co.x / .05, co.z / .05)
        _mk(f"fl blade {i}", bm, AL, bp, smooth=True)
        rims = [hub + Vector((rr * math.sin(rad(26)), -(rr * rr) / (4 * f) - .002 - i * .00045, rr * math.cos(rad(26)))) for rr in RS[1:]]
        blades.append(bp)
        clip(bp, "rotation_euler", [(1, (0, 0, 0)), (6, (0, 0, 0)), (24, (0, rad(i * 360 / NB), 0)), (30, (0, rad(i * 360 / NB), 0))],
             f"{V}:fan")
    tube("fl cord", [(-.0158, 0, .060), (-.024, -.004, .050), (-.030, .006, .036), (-.026, .010, .022)], .0018, BK, R)
    return finalize(R)


# ====================================================================== PROPS

def photo_print_hanging():
    V = "PHOTO.photo_print_hanging"
    R = m.empty(V)
    img = np.ones((360, 256, 3)) * C((.94, .93, .90))
    img[14:14 + 332, 12:12 + 232] = photo("street", 232, 332, 21, "bw")
    card("ph print", (0, 0, .070), (.100, .0005, .140), imat("photo hanging print", img, .5), R, face="-Y", edge=(.02, .98))
    tube("ph string", [(-.15, .0, .166), (-.05, 0, .1610), (.05, 0, .1610), (.15, 0, .166)], .0007, MT["STRING"], R, res=4)
    for s in (-1, 1):
        x = s * .036
        for k in (-1, 1):
            bx("ph pin", (x, k * .0021, .158), (.0075, .0034, .034), MT["WD"], R, .0007, uv=.05)
        tor("ph spring", (x, 0, .160), .0030, .0007, MT["CH"], R, "Y", 12, 5)
    return finalize(R)


def film_strip_curl():
    V = "PHOTO.film_strip_curl"
    R = m.empty(V)
    LEN = .40
    IW, IH = 2048, int(2048 * .035 / LEN)
    img = np.ones((IH, IW, 3)) * C((.62, .32, .12))
    pxm = IW / LEN
    fw, fh, pitch = int(.036 * pxm), int(.024 * pxm), int(.038 * pxm)
    for k in range(10):
        x0 = 20 + k * pitch
        y0 = (IH - fh) // 2
        img[y0:y0 + fh, x0:x0 + fw] = photo(KINDS[k % 6], fw, fh, 500 + k, "neg")
        put(img, glyphs(str(k + 1), 1), x0 + fw // 2, IH - 7, (.30, .14, .05))
    hp = int(.00475 * pxm)
    for k in range(int(IW / hp)):
        x = k * hp + 4
        img[4:13, x:x + 7] = (.88, .80, .66)
        img[IH - 14:IH - 5, x:x + 7] = (.88, .80, .66)
    mt = imat("photo film strip", img, .25)
    pts, ups = [], []
    N = 70
    for i in range(N + 1):
        t = i / N
        s = t * LEN
        if s < .25:
            a = s / .25 * rad(560)
            rr = .042 - .016 * (s / .25)
            pts.append((rr * math.cos(a), rr * math.sin(a), .0 + .0015 * math.sin(a * .5)))
        else:
            a = rad(560)
            rr = .026
            p0 = Vector((rr * math.cos(a), rr * math.sin(a), 0))
            tang = Vector((-math.sin(a), math.cos(a), 0))
            pts.append(tuple(p0 + tang * (s - .25) * -1 + Vector((0, 0, 0))))
        ups.append((0, 0, 1))
    pts = pts[::-1]
    ribbon("fs strip", pts, ups, .035, mt, R, uvlen=None)
    return finalize(R)


def camera_case_leather():
    V = "PHOTO.camera_case_leather"
    R = m.empty(V)
    LT = MT["LT"]
    prism("cc lower", rrect(.152, .050, .022, 6), 0, .058, LT, R, bev=.004, segs=2, uv=.08)
    prism("cc seam", rrect(.153, .051, .0225, 6), .0565, .0595, ppbr("photo leather dark", "photo_leather", (.18, .09, .045), 0, 47, 256, .5), R, bev=.0008, segs=1, uv=.08)
    prism("cc lid", rrect(.150, .048, .021, 6), .058, .090, LT, R, bev=.006, segs=3, uv=.08)
    lathe("cc lens bulge", [(.0330, 0), (.0330, .020), (.0310, .027), (.0240, .0315), (.012, .0335), (0, .0340)], LT, R,
          (.006, -.024, .046), "-Y", 40, uvs=.08)
    bmb = bmesh.new()
    pts = rrect(.1505, .0505, .0222, 10)
    per = []
    for i in range(len(pts)):
        per.append((Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])))
    for z in (.053, .0625):
        acc = 0
        for p, q in per:
            L = (q - p).length
            d = (q - p).normalized() if L > 0 else Vector((1, 0))
            s = (.0035 - acc) % .0035
            while s < L:
                cpt = p + d * s
                r = bmesh.ops.create_cube(bmb, size=1.0)
                ang = math.atan2(d.y, d.x)
                M = Matrix.Translation((cpt.x, cpt.y, z)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((.0022, .0008, .0007, 1))
                bmesh.ops.transform(bmb, matrix=M, verts=r["verts"])
                s += .0035
            acc = (acc + L) % .0035
    _mk("cc stitches", bmb, MT["THREAD"], R, uv=.02)
    lathe("cc snap", [(.0050, 0), (.0050, .0012), (.0040, .0020), (0, .0024)], MT["CH"], R, (-.048, -.0252, .060), "-Y", 20)
    for s in (-1, 1):
        tor("cc ring", (s * .0790, 0, .074), .0060, .0010, MT["CH"], R, "Y", 16, 6)
        tube("cc strap stub", [(s * .0820, 0, .070), (s * .0880, -.004, .055), (s * .0870, .002, .035)], .0030, LT, R)
    return finalize(R)


# ====================================================================== manifest + main

BUILD = [
    (rangefinder, "레인지파인더 카메라", "hero", ["shelf", "counter", "table"],
     [("shutter", "click", "셔터"), ("advance", "click", "필름 감기 레버"), ("focus", "click", "초점링")]),
    (slr, "일안 반사식 카메라", "hero", ["shelf", "counter", "table"],
     [("shutter", "click", "미러·셔터"), ("rewind", "click", "되감기 크랭크")]),
    (twin_lens, "이안 반사식 카메라", "hero", ["shelf", "counter", "table"], [("hood", "toggle", "파인더 후드")]),
    (field_camera, "목제 필드 카메라", "hero", ["counter", "table", "shelf"], [("focus", "click", "벨로즈 초점")]),
    (instant_camera, "즉석 카메라", "hero", ["shelf", "counter", "table"], [("eject", "click", "사진 배출")]),
    (light_meter, "노출계", "hero", ["shelf", "counter", "table"], [("needle", "click", "바늘")]),
    (box_camera, "박스 카메라", "hero", ["shelf", "counter", "table"],
     [("shutter", "click", "셔터 레버"), ("wind", "click", "필름 감기")]),
    (lens_standard, "표준 렌즈", "item", ["shelf", "counter", "table"], [("focus", "click", "초점링")]),
    (lens_tele, "망원 렌즈", "item", ["shelf", "counter", "table"], []),
    (film_canister, "35mm 필름통", "item", ["shelf", "counter", "table"], []),
    (film_box, "필름 상자", "item", ["shelf", "counter", "table"], []),
    (slide_mount_stack, "슬라이드 묶음", "item", ["counter", "table", "shelf"], []),
    (contact_sheet, "밀착 인화지", "item", ["table", "counter"], []),
    (picture_frame_gilt, "금박 액자", "item", ["shelf", "counter", "table"], []),
    (loupe, "확대 루페", "item", ["table", "counter", "shelf"], []),
    (film_reel_tin, "필름 릴 깡통", "item", ["shelf", "counter", "table"], [("lid", "click", "뚜껑")]),
    (tripod_mini, "탁상 삼각대", "item", ["shelf", "counter", "table"], []),
    (flash_bulb_unit, "부채형 플래시", "item", ["shelf", "counter"], [("fan", "toggle", "반사갓")]),
    (photo_print_hanging, "걸린 사진", "prop", ["hang", "wall"], []),
    (film_strip_curl, "말린 필름", "prop", ["table", "counter", "shelf"], []),
    (camera_case_leather, "가죽 카메라 케이스", "prop", ["shelf", "counter"], []),
]


def shot(root_name, direction, tag, res=(900, 900), samples=28, dist=1.0):
    """Extra close-up from a chosen direction (blender axes), written next to the standard closeups."""
    s = bpy.context.scene
    r = bpy.data.objects[root_name]
    lo, hi = m.bounds(r)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    size = max(hi[i] - lo[i] for i in range(3))
    cam = s.camera
    cam.location = c + Vector(direction).normalized() * size * 2.2 * dist
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = str(m.ROOT / "previews" / f"{KIT}__{root_name.split('.')[-1]}_{tag}.png")
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in args if "=" in a)
    render = opt.get("render", "all")
    m.reset()
    bpy.context.scene.render.fps = 30
    bpy.context.scene.render.fps_base = 1.0
    materials()
    roots, man = [], {}
    for fn, label, role, display, clips in BUILD:
        r = fn()
        roots.append(r)
        man[r.name] = {"label": label, "role": role, "display": display, "tris": tris(r),
                       "clips": [{"name": f"{r.name}:{a}", "trigger": t, "label": l} for a, t, l in clips]}
        print("VARIANT", r.name, man[r.name]["tris"], flush=True)
    man_out, step, cols = m.export(KIT, roots, man)
    for v in man_out["variants"]:
        print("SIZE", v["node"], v["size"], v["tris"], len(v["parts"]), [c["name"] for c in v["clips"]], flush=True)
    if render == "none":
        return
    m.preview(KIT, step, cols, res=(1600, 1000), samples=24)
    heroes = [r.name for r, b in zip(roots, BUILD) if b[2] == "hero"]
    targets = heroes if render in ("all", "heroes") else []
    if "shots" in opt:
        targets = [f"PHOTO.{n}" for n in opt["shots"].split(",") if n]
    bpy.context.scene.camera.data.clip_start = .002
    for n in targets:
        m.closeup(KIT, n, res=(900, 900), samples=28)
    if "pose" in opt:
        bpy.context.scene.frame_set(int(opt["pose"]))
        for n in opt.get("posed", "twin_lens,field_camera,instant_camera,flash_bulb_unit,rangefinder").split(","):
            shot(f"PHOTO.{n}", (.6, -1.0, .7), f"pose{opt['pose']}", res=(600, 600), samples=16)
        bpy.context.scene.frame_set(1)
    if render == "all":
        for n in [r.name for r, b in zip(roots, BUILD) if b[2] != "hero"]:
            m.closeup(KIT, n, res=(600, 600), samples=20)


main()
