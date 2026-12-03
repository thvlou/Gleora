"""Shared helpers for the PHOTO / CODE / WEB background-stock kits (stock_photo, stock_code, stock_web).

Only used by stock_photo.py, stock_code.py and stock_web.py. market_core.py is imported unchanged.

- Atlas: one generated texture per kit that holds every printed face (film-box ends, box prints,
  drawer fronts, key fields ...) plus small finish swatches (cloth, gilt, chrome, coloured plastic).
  Many differently coloured parts then share ONE material -> few draw calls per instanced module.
- B (builder): low-poly geometry written straight into per-material vertex lists (box, hexa, cyl,
  lathe, torus, sweep, dome). Each module becomes one mesh object per material under its root.
- Kit: registers modules, writes the manifest, exports, renders the preview and optional close-ups.

Blender axes: Z-up, front -Y (glTF +Z), wall side +Y. Module origin = bottom centre (auto-centred).
"""
import sys, math
from pathlib import Path
from contextlib import contextmanager
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import bpy
import numpy as np
from mathutils import Vector, Matrix, Euler

PI = math.pi
rad = math.radians
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OPT = dict((a.split("=", 1) + ["1"])[:2] for a in ARGV)
SCRATCH = Path(OPT["shots"]) if "shots" in OPT else None


# ====================================================================== materials

_MATS = {}


def _img_node(nt, img):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = img
    return n


def _down(a, size):
    """Box-filter downsample a square array to size×size."""
    n = a.shape[0]
    if n == size:
        return a
    k = n // size
    if a.ndim == 2:
        return a.reshape(size, k, size, k).mean((1, 3))
    return a.reshape(size, k, size, k, a.shape[2]).mean((1, 3))


def arr_mat(name, alb, rough, metal=None, height=None, normal=.5, aux=None):
    """Principled material from arrays: albedo JPEG + ORM JPEG (G rough, B metal) + JPEG normal.
    aux = side length for ORM / normal maps (defaults to albedo size)."""
    if name in _MATS:
        return _MATS[name]
    tag = name.replace(" ", "_")
    alb = np.clip(alb, 0, 1)
    rough = np.clip(rough, .04, 1)
    metal = np.zeros_like(rough) if metal is None else np.clip(metal, 0, 1)
    aux = aux or alb.shape[0]
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = _img_node(nt, m._save(f"{tag}_albedo", alb))
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    r, mm = _down(rough, aux), _down(metal, aux)
    orm = np.stack([np.ones_like(r), r, mm], -1)
    io = _img_node(nt, m._save(f"{tag}_orm", orm, True))
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(io.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bs.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bs.inputs["Metallic"])
    if height is not None and normal:
        h = _down(height, aux)
        inn = _img_node(nt, m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "JPEG"))
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    mt.diffuse_color = (*alb.reshape(-1, 3).mean(0), 1)
    _MATS[name] = mt
    return mt


def spbr(name, kind, color=None, seed=1, size=256, normal=.5, metal=0.0, rough_scale=1.0):
    """Preset-driven tiling PBR material (market_core.PRESETS), JPEG maps."""
    if name in _MATS:
        return _MATS[name]
    rng = np.random.default_rng(seed)
    fn = m.PRESETS[kind]
    out = fn(size, rng, color) if color is not None else fn(size, rng)
    alb, rough, h = out[:3]
    return arr_mat(name, alb, rough * rough_scale, np.full(rough.shape, float(metal)), h, normal)


def sflat(name, color, metal=0.0, rough=.5, alpha=None):
    if name not in _MATS:
        _MATS[name] = m.flat(name, color, metal, rough, alpha)
    return _MATS[name]


@m.preset
def pcw_kraft(n, rng, color=(.55, .42, .28)):
    """Clean corrugated-box kraft: fine fibre, soft tone drift, light scuffs (no mould spots)."""
    fib = m.fbm(n, 70, rng, 3, sx=3, sy=.5)
    tone = m.fbm(n, 3, rng, 4)
    scuff = m._smooth(m.fbm(n, 9, rng, 4), .68, .8)
    alb = np.asarray(color)[None, None, :] * ((.9 + .14 * tone) * (.95 + .07 * fib) * (1 - .05 * scuff))[..., None]
    return alb, .84 + .08 * fib, fib * .2 - scuff * .04


@m.preset
def pcw_plastic(n, rng, color=(.62, .57, .47)):
    """Slightly aged moulded plastic: soft yellowing drift, grime in patches, fine orange-peel."""
    tone = m.fbm(n, 2, rng, 3)
    grime = m._smooth(m.fbm(n, 7, rng, 4), .6, .85)
    peel = m.fbm(n, 90, rng, 2)
    alb = np.asarray(color)[None, None, :] * ((1 - .07 * tone) * (1 - .14 * grime) * (.97 + .04 * peel))[..., None]
    return alb, .42 + .12 * grime + .05 * peel, peel * .12


# ====================================================================== atlas

# 5x7 bitmap glyphs: digits and a few neutral symbols only (no letters -> no words possible)
FONT = {
    '0': "01110 10001 10011 10101 11001 10001 01110", '1': "00100 01100 00100 00100 00100 00100 01110",
    '2': "01110 10001 00001 00010 00100 01000 11111", '3': "11110 00001 00001 01110 00001 00001 11110",
    '4': "00010 00110 01010 10010 11111 00010 00010", '5': "11111 10000 11110 00001 00001 10001 01110",
    '6': "00110 01000 10000 11110 10001 10001 01110", '7': "11111 00001 00010 00100 01000 01000 01000",
    '8': "01110 10001 10001 01110 10001 10001 01110", '9': "01110 10001 10001 01111 00001 00010 01100",
    '.': "00000 00000 00000 00000 00000 01100 01100", '/': "00001 00010 00010 00100 01000 01000 10000",
    ':': "00000 01100 01100 00000 01100 01100 00000", '-': "00000 00000 00000 01110 00000 00000 00000",
    '+': "00000 00100 00100 11111 00100 00100 00000", ' ': "00000 00000 00000 00000 00000 00000 00000",
}
GLYPH = {k: np.array([[c == "1" for c in row] for row in v.split()], bool) for k, v in FONT.items()}


def text_w(s, sc=1):
    return (len(s) * 6 - 1) * sc


class Atlas:
    """Square texture atlas packed in shelves. Draw into regions, then .material() bakes it (once)."""

    def __init__(self, name, size=512, seed=3, pad=3, aux=None):
        self.name, self.S, self.pad, self.aux = name, size, pad, aux
        S = size
        self.alb = np.ones((S, S, 3)) * .5
        self.rough = np.ones((S, S)) * .7
        self.metal = np.zeros((S, S))
        self.h = np.zeros((S, S))
        rng = np.random.default_rng(seed)
        self.nlo = m.fbm(S, 6, rng, 4)
        self.nmid = m.fbm(S, 26, rng, 3)
        self.nhi = m.fbm(S, 110, rng, 2)
        self.ngrain = m.fbm(S, 5, rng, 5, sx=.06, sy=10)
        self.ncrinkle = np.abs(m.fbm(S, 150, rng, 2) - .5) * 2
        self.sky = [[0, 0, size]]          # skyline packer: segments [x, y, width]
        self._mat = None

    def region(self, w, h):
        p = self.pad
        W, H = w + 2 * p, h + 2 * p
        best = None
        for i, (x, _, _) in enumerate(self.sky):
            if x + W > self.S:
                break
            y, need, j = 0, W, i
            while need > 0:
                sx, sy, sw = self.sky[j]
                y = max(y, sy)
                need -= sw - (x - sx if j == i else 0)
                j += 1
            if y + H <= self.S and (best is None or (y, x) < best[:2]):
                best = (y, x)
        if best is None:
            raise RuntimeError(f"atlas {self.name} full")
        y, x = best
        new = []
        for sx, sy, sw in self.sky:                 # carve [x, x+W) out of the skyline
            if sx + sw <= x or sx >= x + W:
                new.append([sx, sy, sw])
                continue
            if sx < x:
                new.append([sx, sy, x - sx])
            if sx + sw > x + W:
                new.append([x + W, sy, sx + sw - x - W])
        new.append([x, y + H, W])
        new.sort()
        merged = [new[0]]
        for seg in new[1:]:
            if seg[1] == merged[-1][1] and merged[-1][0] + merged[-1][2] == seg[0]:
                merged[-1][2] += seg[2]
            else:
                merged.append(seg)
        self.sky = merged
        return Region(self, x + p, y + p, w, h)

    def usage(self):
        return max(s[1] for s in self.sky) / self.S

    def material(self, normal=.6):
        if self._mat is None:
            self._mat = arr_mat(self.name, self.alb, self.rough, self.metal, self.h, normal, self.aux)
        return self._mat


def _finish(A, ys, xs, color, finish):
    """Albedo / rough / metal / height for an atlas pixel block."""
    c = np.asarray(color, float)[None, None, :]
    nl, nm, nh, ng = A.nlo[ys, xs], A.nmid[ys, xs], A.nhi[ys, xs], A.ngrain[ys, xs]
    zero = np.zeros_like(nl)
    if finish == "print":     # printed card / labels
        return c * (.92 + .1 * nl + .05 * nh)[..., None], .55 + .15 * nm, zero, .06 * nh
    if finish == "card":      # raw paper / board
        return c * (.9 + .07 * nm + .06 * nh)[..., None], .82 + .12 * nh, zero, .25 * nh
    if finish == "cloth":
        H, W = nl.shape
        yy, xx = np.mgrid[0:H, 0:W]
        weave = (np.sin(xx * 2.2) * np.sin(yy * 2.2)) * .5 + .5
        return c * ((.78 + .3 * nl) * (.9 + .12 * weave))[..., None], .9 + .05 * weave, zero, .45 * weave
    if finish == "leather":
        wear = m._smooth(nl, .55, .8)
        return c * (.88 + .16 * nh + .04 * nm)[..., None] + .025 * wear[..., None], .48 + .15 * nh + .1 * wear, zero, .22 * nh
    if finish == "plastic":
        return c * (.94 + .08 * nl + .03 * nh)[..., None], .36 + .12 * nm, zero, .05 * nh
    if finish == "gloss":
        return c * (.96 + .05 * nl)[..., None], .14 + .1 * nm, zero, .02 * nh
    if finish == "rubber":
        return c * (.88 + .2 * nh)[..., None], .82 + .08 * nm, zero, .3 * nh
    if finish == "metal":
        return c * (.8 + .28 * ng)[..., None], .22 + .22 * nm, np.ones_like(nl), .12 * ng
    if finish == "crinkle":   # reflector foil
        cr = A.ncrinkle[ys, xs]
        return c * (.86 + .22 * cr)[..., None], .16 + .2 * cr, np.ones_like(nl), .5 * cr
    if finish == "gilt":
        wear = m._smooth(nm, .7, .76) * .8
        bole = np.asarray((.40, .22, .12))[None, None, :]
        alb = c * (.78 + .32 * nh)[..., None] * (1 - wear[..., None]) + bole * wear[..., None]
        return alb, .3 + .4 * wear + .1 * nl, 1 - wear, .3 * (1 - wear) + .1 * nh
    if finish == "wood":
        return c * ((.68 + .45 * ng) * (.92 + .1 * nh))[..., None], .62 + .12 * ng, zero, .35 * ng
    if finish == "glass":
        return c * (.85 + .3 * nl)[..., None], .05 + .08 * nl, zero, zero
    if finish == "flatcol":
        return c * np.ones_like(nl)[..., None], .5 + zero, zero, zero
    raise KeyError(finish)


class Region:
    """A rectangle in the atlas. Coordinates for drawing are fractions (0..1, y down) unless noted."""

    def __init__(self, A, x, y, w, h):
        self.A, self.x, self.y, self.w, self.h = A, x, y, w, h

    # -- UVs
    def sub(self, fx0=0, fy0=0, fx1=1, fy1=1, k=0):
        S = self.A.S
        x0, x1 = self.x + fx0 * self.w + .5, self.x + fx1 * self.w - .5
        y0, y1 = self.y + fy0 * self.h + .5, self.y + fy1 * self.h - .5
        return (x0 / S, 1 - y1 / S, x1 / S, 1 - y0 / S, k)

    @property
    def uv(self):
        return self.sub()

    def rot(self, k):
        return self.sub(0, 0, 1, 1, k)

    # -- drawing
    def _px(self, fx0, fy0, fx1, fy1):
        p = self.A.pad
        x0 = int(round(self.x + fx0 * self.w)) - (p if fx0 <= 0 else 0)
        x1 = int(round(self.x + fx1 * self.w)) + (p if fx1 >= 1 else 0)
        y0 = int(round(self.y + fy0 * self.h)) - (p if fy0 <= 0 else 0)
        y1 = int(round(self.y + fy1 * self.h)) + (p if fy1 >= 1 else 0)
        return slice(max(y0, 0), max(y1, y0 + 1)), slice(max(x0, 0), max(x1, x0 + 1))

    def _put(self, ys, xs, color, finish, mask=None):
        A = self.A
        alb, ro, me, hh = _finish(A, ys, xs, color, finish)
        if mask is None:
            A.alb[ys, xs] = alb
            A.rough[ys, xs] = ro
            A.metal[ys, xs] = me
            A.h[ys, xs] = hh
        else:
            t = np.clip(mask, 0, 1)
            A.alb[ys, xs] = A.alb[ys, xs] * (1 - t[..., None]) + alb * t[..., None]
            A.rough[ys, xs] = A.rough[ys, xs] * (1 - t) + ro * t
            A.metal[ys, xs] = A.metal[ys, xs] * (1 - t) + me * t
            A.h[ys, xs] = A.h[ys, xs] * (1 - t) + hh * t

    def fill(self, color, finish="print"):
        ys, xs = self._px(0, 0, 1, 1)
        self._put(ys, xs, color, finish)
        return self

    def rect(self, fx0, fy0, fx1, fy1, color, finish="print"):
        ys, xs = self._px(fx0, fy0, fx1, fy1)
        self._put(ys, xs, color, finish)
        return self

    def border(self, inset, width, color, finish="print"):
        """Rectangular outline, inset/width in pixels."""
        i, wd = inset, width
        W, H = self.w, self.h
        for (a, b, c, d) in ((i, i, W - i, i + wd), (i, H - i - wd, W - i, H - i), (i, i, i + wd, H - i), (W - i - wd, i, W - i, H - i)):
            self.rect(a / W, b / H, c / W, d / H, color, finish)
        return self

    def ellipse(self, fcx, fcy, rx, ry, color, finish="print", soft=.8):
        """rx, ry in pixels; soft edge of `soft` pixels."""
        ys, xs = self._px(0, 0, 1, 1)
        yy, xx = np.mgrid[ys, xs]
        cx, cy = self.x + fcx * self.w, self.y + fcy * self.h
        d = np.sqrt(((xx + .5 - cx) / max(rx, .1)) ** 2 + ((yy + .5 - cy) / max(ry, .1)) ** 2)
        mask = np.clip((1 - d) * min(rx, ry) / soft + .5, 0, 1)
        self._put(ys, xs, color, finish, mask)
        return self

    def circle(self, fcx, fcy, r, color, finish="print"):
        return self.ellipse(fcx, fcy, r, r, color, finish)

    def ring(self, fcx, fcy, r0, r1, color, finish="print"):
        ys, xs = self._px(0, 0, 1, 1)
        yy, xx = np.mgrid[ys, xs]
        cx, cy = self.x + fcx * self.w, self.y + fcy * self.h
        d = np.sqrt((xx + .5 - cx) ** 2 + (yy + .5 - cy) ** 2)
        mask = np.clip(np.minimum(d - r0, r1 - d) + .5, 0, 1)
        self._put(ys, xs, color, finish, mask)
        return self

    def hlines(self, count, color, fy0=0, fy1=1, width=1, finish="print", jitter=0.0, seed=0):
        rng = np.random.default_rng(seed)
        for i in range(count):
            fy = fy0 + (fy1 - fy0) * (i + .5) / count + (rng.random() - .5) * jitter
            y = int(self.y + fy * self.h)
            ys, xs = slice(y, y + width), self._px(0, 0, 1, 1)[1]
            self._put(ys, xs, color, finish)
        return self

    def vlines(self, count, color, fx0=0, fx1=1, width=1, finish="print", fy0=0, fy1=1):
        for i in range(count):
            fx = fx0 + (fx1 - fx0) * (i + .5) / count
            x = int(self.x + fx * self.w)
            ys = self._px(0, fy0, 1, fy1)[0]
            self._put(ys, slice(x, x + width), color, finish)
        return self

    def text(self, s, fcx, fcy, sc=1, color=(0, 0, 0), finish="print"):
        """Digits / symbols only, centred at (fcx, fcy)."""
        W, H = text_w(s, sc), 7 * sc
        x0 = int(round(self.x + fcx * self.w - W / 2))
        y0 = int(round(self.y + fcy * self.h - H / 2))
        mask = np.zeros((H, W))
        for i, ch in enumerate(s):
            g = GLYPH[ch]
            mask[:, i * 6 * sc:i * 6 * sc + 5 * sc] = np.kron(g, np.ones((sc, sc)))
        self._put(slice(y0, y0 + H), slice(x0, x0 + W), color, finish, mask)
        return self

    def specks(self, n, colors, size=(1, 3), seed=0, finish="plastic", box=(0, 0, 1, 1)):
        rng = np.random.default_rng(seed)
        for _ in range(n):
            c = colors[rng.integers(len(colors))]
            fx = box[0] + rng.random() * (box[2] - box[0])
            fy = box[1] + rng.random() * (box[3] - box[1])
            r = size[0] + rng.random() * (size[1] - size[0])
            self.ellipse(fx, fy, r, r * (.6 + .5 * rng.random()), c, finish)
        return self

    def shade(self, fy0, fy1, amount):
        """Multiply albedo by a vertical gradient (0 at fy0 -> amount at fy1)."""
        ys, xs = self._px(0, fy0, 1, fy1)
        n = ys.stop - ys.start
        g = 1 - amount * np.linspace(0, 1, n)[:, None, None]
        self.A.alb[ys, xs] *= g
        return self


# ====================================================================== geometry builder

# corner index i = sx + 2*sy + 4*sz ; face -> (corner loop, u axis, v axis); u x v = outward normal
FACES = {
    "ny": ((0, 1, 5, 4), (1, 0, 0), (0, 0, 1)),
    "py": ((3, 2, 6, 7), (-1, 0, 0), (0, 0, 1)),
    "px": ((1, 3, 7, 5), (0, 1, 0), (0, 0, 1)),
    "nx": ((2, 0, 4, 6), (0, -1, 0), (0, 0, 1)),
    "pz": ((4, 5, 7, 6), (1, 0, 0), (0, 1, 0)),
    "nz": ((2, 3, 1, 0), (1, 0, 0), (0, -1, 0)),
}
AXIS = {"Z": (0, 0, 0), "X": (0, PI / 2, 0), "Y": (PI / 2, 0, 0), "-Y": (-PI / 2, 0, 0)}


def _spec(uv, key):
    if isinstance(uv, dict):
        uv = uv.get(key, uv.get("*", .2))
    if isinstance(uv, Region):
        uv = uv.uv
    return uv


def _rect_uvs(rect):
    u0, v0, u1, v1 = rect[:4]
    k = rect[4] if len(rect) > 4 else 0
    c = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [c[(i + k) % 4] for i in range(4)]


def _lerp_rect(rect, fu, fv):
    u0, v0, u1, v1 = rect[:4]
    k = rect[4] if len(rect) > 4 else 0
    for _ in range(k % 4):              # rotate the sampling frame like _rect_uvs
        fu, fv = 1 - fv, fu
    return (u0 + (u1 - u0) * fu, v0 + (v1 - v0) * fv)


class B:
    """Per-module geometry accumulator. All coordinates are module-local (Blender axes)."""

    def __init__(self, name):
        self.name = name
        self.parts = {}
        self.M = [Matrix.Identity(4)]

    @contextmanager
    def at(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        T = Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
        self.M.append(self.M[-1] @ T)
        try:
            yield
        finally:
            self.M.pop()

    def chunk(self, mat, verts, faces, uvs, smooth=False):
        P = self.parts.setdefault(mat, {"v": [], "f": [], "uv": [], "sm": []})
        M = self.M[-1]
        b = len(P["v"])
        P["v"] += [M @ Vector(v) for v in verts]
        for f, fu in zip(faces, uvs):
            P["f"].append([b + i for i in f])
            P["uv"] += [tuple(x) for x in fu]
            P["sm"].append(smooth if isinstance(smooth, bool) else smooth(f))

    # -- boxes
    def hexa(self, mat, C, uv=.2, skip=()):
        """Six-sided solid from 8 corners (index = sx + 2*sy + 4*sz). uv: tile size (m), rect, Region or
        dict per face ('ny','py','px','nx','pz','nz','*'). mat may also be a dict per face."""
        C = [Vector(c) for c in C]
        for fname, (idx, ua, va) in FACES.items():
            if fname in skip:
                continue
            mt = mat.get(fname, mat.get("*")) if isinstance(mat, dict) else mat
            spec = _spec(uv, fname)
            pts = [C[i] for i in idx]
            if isinstance(spec, (int, float)):
                t = float(spec)
                fu = [(p.dot(Vector(ua)) / t, p.dot(Vector(va)) / t) for p in pts]
            else:
                fu = _rect_uvs(spec)
            self.chunk(mt, pts, [(0, 1, 2, 3)], [fu])

    def box(self, mat, c, s, rot=(0, 0, 0), uv=.2, skip=(), taper=None):
        """Axis box centred at c, size s. taper=(tx, ty) shrinks the top face (pillows, wedges, frusta)."""
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        C = []
        for i in range(8):
            sx, sy, sz = (i & 1) * 2 - 1, ((i >> 1) & 1) * 2 - 1, ((i >> 2) & 1) * 2 - 1
            kx, ky = (taper if (taper and sz > 0) else (1, 1))
            C.append((sx * hx * kx, sy * hy * ky, sz * hz))
        with self.at(c, rot):
            self.hexa(mat, C, uv, skip)

    def quad(self, mat, pts, uv):
        """Single quad from 4 points (CCW seen from the front)."""
        fu = _rect_uvs(_spec(uv, "*"))
        self.chunk(mat, pts, [(0, 1, 2, 3)], [fu])

    # -- round things
    def lathe(self, prof, mats, c=(0, 0, 0), axis="Z", rot=(0, 0, 0), n=12, uv=.2, phase=0.0):
        """Revolve profile [(r, z), ...] (bottom-centre -> out -> up -> in). Each segment is its own band
        (hard edge between bands, smooth around). mats / uv: single value or list per band.
        uv per band: tile size (m) or rect (u around, v along band); flat discs use a planar rect map."""
        nb = len(prof) - 1
        mats = mats if isinstance(mats, (list, tuple)) else [mats] * nb
        uvs = uv if isinstance(uv, list) else [uv] * nb
        angs = [phase + 2 * PI * i / n for i in range(n)]
        with self.at(c, rot):
            with self.at((0, 0, 0), AXIS[axis]):
                for bi in range(nb):
                    (ra, za), (rb, zb) = prof[bi], prof[bi + 1]
                    if ra == 0 and rb == 0:
                        continue
                    spec = _spec(uvs[bi], "*")
                    mat = mats[bi]
                    if za == zb and (ra == 0 or rb == 0):          # flat disc -> ngon
                        r = max(ra, rb)
                        up = ra > rb                                # going inward = facing +Z
                        pts = [(r * math.cos(a), r * math.sin(a), za) for a in angs]
                        order = list(range(n)) if up else list(range(n))[::-1]
                        if isinstance(spec, (int, float)):
                            fu = [(pts[i][0] / spec, pts[i][1] / spec) for i in order]
                        else:
                            fu = [_lerp_rect(spec, .5 + .5 * math.cos(angs[i]), .5 + .5 * math.sin(angs[i]) * (1 if up else -1)) for i in order]
                        self.chunk(mat, pts, [tuple(order)], [fu], False)
                        continue
                    va = [(ra * math.cos(a), ra * math.sin(a), za) for a in angs]
                    vb = [(rb * math.cos(a), rb * math.sin(a), zb) for a in angs]
                    verts = va + vb
                    faces, fuv = [], []
                    L = math.hypot(rb - ra, zb - za)
                    for i in range(n):
                        j = (i + 1) % n
                        f = (i, j, n + j, n + i)
                        uu = (i / n, (i + 1) / n)
                        if isinstance(spec, (int, float)):
                            rr = max(ra, rb) * 2 * PI / spec
                            q = [(uu[0] * rr, za / spec), (uu[1] * rr, za / spec), (uu[1] * rr, (za + L) / spec), (uu[0] * rr, (za + L) / spec)]
                        else:
                            q = [_lerp_rect(spec, uu[0], 0), _lerp_rect(spec, uu[1], 0), _lerp_rect(spec, uu[1], 1), _lerp_rect(spec, uu[0], 1)]
                        faces.append(f)
                        fuv.append(q)
                    self.chunk(mat, verts, faces, fuv, True)

    def cyl(self, mat, c, r, h, axis="Z", n=12, rot=(0, 0, 0), uv=.2, top=None, bot=None, caps=(True, True), r2=None, cap_mat=None):
        """Cylinder (cone with r2) centred at c along axis. top/bot: uv for caps (default = uv)."""
        r2 = r if r2 is None else r2
        prof, mats, uvs = [], [], []
        if caps[1]:
            prof.append((0, -h / 2)); mats.append(cap_mat or mat); uvs.append(bot if bot is not None else uv)
        prof += [(r, -h / 2), (r2, h / 2)]
        mats.append(mat); uvs.append(uv)
        if caps[0]:
            prof.append((0, h / 2)); mats.append(cap_mat or mat); uvs.append(top if top is not None else uv)
        self.lathe(prof, mats, c, axis, rot, n, uvs)

    def torus(self, mat, c, R, r, axis="Z", rot=(0, 0, 0), nmaj=12, nmin=5, uv=.05, squash=1.0):
        verts, faces, fuv = [], [], []
        for i in range(nmaj):
            a = 2 * PI * i / nmaj
            for j in range(nmin):
                b = 2 * PI * j / nmin
                verts.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b) * squash))
        spec = _spec(uv, "*")
        for i in range(nmaj):
            for j in range(nmin):
                i1, j1 = (i + 1) % nmaj, (j + 1) % nmin
                faces.append((i * nmin + j, i1 * nmin + j, i1 * nmin + j1, i * nmin + j1))
                if isinstance(spec, (int, float)):
                    s1, s2 = 2 * PI * R / spec, 2 * PI * r / spec
                    q = [(i / nmaj * s1, j / nmin * s2), ((i + 1) / nmaj * s1, j / nmin * s2), ((i + 1) / nmaj * s1, (j + 1) / nmin * s2), (i / nmaj * s1, (j + 1) / nmin * s2)]
                else:
                    q = [_lerp_rect(spec, i / nmaj, j / nmin), _lerp_rect(spec, (i + 1) / nmaj, j / nmin), _lerp_rect(spec, (i + 1) / nmaj, (j + 1) / nmin), _lerp_rect(spec, i / nmaj, (j + 1) / nmin)]
                fuv.append(q)
        with self.at(c, rot):
            with self.at((0, 0, 0), AXIS[axis]):
                self.chunk(mat, verts, faces, fuv, True)

    def sweep(self, mat, pts, r, sides=5, uv=.05, cap=False, smooth_path=2):
        """Round tube along a polyline (Catmull-Rom smoothed `smooth_path` times)."""
        P = [Vector(p) for p in pts]
        for _ in range(smooth_path):
            Q = [P[0]]
            for k in range(len(P) - 1):
                p0, p1, p2, p3 = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
                Q.append(.5 * (2 * p1 + (-p0 + p2) * .5 + (2 * p0 - 5 * p1 + 4 * p2 - p3) * .25 + (-p0 + 3 * p1 - 3 * p2 + p3) * .125))
                Q.append(p2)
            P = Q
        T = [(P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized() for k in range(len(P))]
        ref = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
        N = T[0].cross(ref).normalized()
        verts, faces, fuv = [], [], []
        dist = 0.0
        spec = _spec(uv, "*")
        for k, p in enumerate(P):
            if k:
                N = (N - N.dot(T[k]) * T[k]).normalized()
                dist += (P[k] - P[k - 1]).length
            Bn = T[k].cross(N)
            for j in range(sides):
                b = 2 * PI * j / sides
                verts.append(p + (N * math.cos(b) + Bn * math.sin(b)) * r)
        total = max(dist, 1e-6)
        dist = 0.0
        for k in range(len(P) - 1):
            d0 = dist
            dist += (P[k + 1] - P[k]).length
            for j in range(sides):
                j1 = (j + 1) % sides
                faces.append((k * sides + j, k * sides + j1, (k + 1) * sides + j1, (k + 1) * sides + j))
                if isinstance(spec, (int, float)):
                    cc = 2 * PI * r / spec
                    q = [(d0 / spec, j / sides * cc), (d0 / spec, (j + 1) / sides * cc), (dist / spec, (j + 1) / sides * cc), (dist / spec, j / sides * cc)]
                else:
                    q = [_lerp_rect(spec, d0 / total, j / sides), _lerp_rect(spec, d0 / total, (j + 1) / sides), _lerp_rect(spec, dist / total, (j + 1) / sides), _lerp_rect(spec, dist / total, j / sides)]
                fuv.append(q)
        self.chunk(mat, verts, faces, fuv, True)
        if cap:
            for k, rev in ((0, True), (len(P) - 1, False)):
                idx = list(range(k * sides, k * sides + sides))
                if rev:
                    idx = idx[::-1]
                vs = [verts[i] for i in idx]
                self.chunk(mat, vs, [tuple(range(sides))], [[(0, 0)] * sides], False)

    def dome(self, mat, c, rx, ry, rz, rot=(0, 0, 0), nseg=8, nring=3, uv=None, bottom=True, bot_uv=None, bot_mat=None, flat=.0):
        """Half ellipsoid (mouse bodies, bags). Planar top-projected rect UVs. flat: fraction of
        vertical straight wall below the curve (soap-bar shape)."""
        verts, faces, fuv = [], [], []
        spec = _spec(uv, "*")
        rings = []
        for k in range(nring):
            e = (PI / 2) * k / nring
            z = rz * flat + rz * (1 - flat) * math.sin(e) if k else 0.0
            rr = math.cos(e)
            rings.append([(rx * rr * math.cos(2 * PI * i / nseg), ry * rr * math.sin(2 * PI * i / nseg), z) for i in range(nseg)])
            if k == 0 and flat > 0:
                rings.append([(x, y, rz * flat) for (x, y, _) in rings[0]])
        for ring in rings:
            verts += ring
        apex = len(verts)
        verts.append((0, 0, rz))

        def puv(v):
            fu, fv = .5 + .5 * v[0] / rx, .5 + .5 * v[1] / ry
            return _lerp_rect(spec, fu, fv) if not isinstance(spec, (int, float)) else (v[0] / spec, v[1] / spec)
        nr = len(rings)
        for k in range(nr - 1):
            for i in range(nseg):
                i1 = (i + 1) % nseg
                f = (k * nseg + i, k * nseg + i1, (k + 1) * nseg + i1, (k + 1) * nseg + i)
                faces.append(f)
                fuv.append([puv(verts[q]) for q in f])
        for i in range(nseg):
            i1 = (i + 1) % nseg
            f = ((nr - 1) * nseg + i, (nr - 1) * nseg + i1, apex)
            faces.append(f)
            fuv.append([puv(verts[q]) for q in f])
        with self.at(c, rot):
            self.chunk(mat, verts, faces, fuv, True)
            if bottom:
                bs = _spec(bot_uv, "*") if bot_uv is not None else spec
                ring = rings[0][::-1]
                if isinstance(bs, (int, float)):
                    bu = [(v[0] / bs, v[1] / bs) for v in ring]
                else:
                    bu = [_lerp_rect(bs, .5 + .5 * v[0] / rx, .5 - .5 * v[1] / ry) for v in ring]
                self.chunk(bot_mat or mat, ring, [tuple(range(nseg))], [bu], False)

    # -- output
    def build(self, root, center=True):
        allv = [v for P in self.parts.values() for v in P["v"]]
        lo = Vector((min(v.x for v in allv), min(v.y for v in allv), min(v.z for v in allv)))
        hi = Vector((max(v.x for v in allv), max(v.y for v in allv), max(v.z for v in allv)))
        off = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)) if center else Vector()
        tris = 0
        short = root.name.split(".")[-1]
        for k, (mat, P) in enumerate(self.parts.items()):
            nm = f"{self.name}_{short}_m{k}"
            me = bpy.data.meshes.new(nm)
            me.from_pydata([tuple(v + off) for v in P["v"]], [], P["f"])
            uvl = me.uv_layers.new(name="UVMap")
            uvl.data.foreach_set("uv", [c for uv in P["uv"] for c in uv])
            me.polygons.foreach_set("use_smooth", P["sm"])
            me.update()
            o = bpy.data.objects.new(nm, me)
            bpy.context.collection.objects.link(o)
            o.data.materials.append(mat)
            o.parent = root
            tris += sum(len(f) - 2 for f in P["f"])
        size = hi - lo
        return tris, (round(size.x, 4), round(size.z, 4), round(size.y, 4))


# ====================================================================== kit

class Kit:
    def __init__(self, shop):
        self.shop = shop
        self.kit = f"stock_{shop}"
        self.roots, self.man, self.stats = [], {}, []

    def module(self, name, label, display, fn, budget=800):
        root = m.empty(f"STOCK.{self.shop}.{name}")
        b = B(self.kit)
        fn(b)
        tris, size = b.build(root)
        self.roots.append(root)
        self.man[root.name] = {"label": label, "role": "prop", "display": display}
        self.stats.append((root.name, size, tris, display, budget))
        flag = "" if tris <= budget else "  OVER BUDGET"
        print(f"MODULE {root.name} size(WxHxD)={size} tris={tris} display={display}{flag}", flush=True)
        return root

    def export(self, shots=True):
        man, step, cols = m.export(self.kit, self.roots, self.man)
        for v in man["variants"]:
            print("MANIFEST", v["node"], v["size"], v["display"], flush=True)
        # Preview only (GLB / .blend are already written): regroup the modules into two rows around
        # the point market_core.preview() aims at, big top/floor piles behind, shelf modules in front.
        R = 4                                           # preview(rows=R) pulls the camera back to fit both rows
        cx, cy = step, -(R - 1) * step / 2
        size = {v["node"]: v["size"] for v in man["variants"]}
        big = [r for r in self.roots if {"top", "floor"} & set(self.man[r.name]["display"])]
        small = [r for r in self.roots if r not in big]
        for row, gap, y in ((big, .30, cy + .10), (small, .16, cy - .62)):
            total = sum(size[r.name][0] for r in row) + gap * (len(row) - 1)
            x = cx - total / 2
            for r in row:
                w = size[r.name][0]
                r.location = (x + w / 2, y, 0)
                x += w + gap
        bpy.context.view_layer.update()
        m.preview(self.kit, step, 3, rows=R)
        if SCRATCH and shots:
            contact_sheet(self.kit, self.roots, SCRATCH)
        return man


def _save_png(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("sheet_tmp", w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def contact_sheet(kit, roots, outdir, cell=(520, 420), samples=20):
    """Shopper's-eye close-up of every module (front, slightly above), tiled into one PNG."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    bpy.context.view_layer.update()
    s = bpy.context.scene
    cam = s.camera
    s.render.resolution_x, s.render.resolution_y = cell
    s.cycles.samples = samples
    tiles = []
    for r in roots:
        lo, hi = m.bounds(r)
        c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
        size = max(hi[i] - lo[i] for i in range(3))
        cam.data.lens = 50
        cam.location = c + Vector((.42, -1.15, .62)).normalized() * size * 2.6
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = outdir / f"{kit}__{r.name.split('.')[-1]}.png"
        s.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(p))
        arr = np.array(img.pixels[:], dtype=np.float32).reshape(cell[1], cell[0], 4)
        bpy.data.images.remove(img)
        tiles.append(arr)
    cols = 4
    rows = math.ceil(len(tiles) / cols)
    sheet = np.ones((rows * cell[1], cols * cell[0], 4), np.float32)
    for i, t in enumerate(tiles):
        rr, cc = i // cols, i % cols
        y0 = (rows - 1 - rr) * cell[1]                  # pixel rows are bottom-up in Blender
        sheet[y0:y0 + cell[1], cc * cell[0]:(cc + 1) * cell[0]] = t
    _save_png(sheet, outdir / f"{kit}__sheet.png")
    print("SHEET", outdir / f"{kit}__sheet.png", flush=True)
