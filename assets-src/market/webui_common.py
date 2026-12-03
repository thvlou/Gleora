"""Shared helpers for the WEB (props_web) and UI (props_ui) prop kits.

Built on market_core (imported, never modified). Adds:
- extra texture presets registered into market_core.PRESETS at import time (slate, bakelite, hammertone,
  crinkle, brushed, copper, porcelain) — registration only, existing presets untouched;
- a print/screen texture atlas (Canvas + Atlas) with a 5x7 bitmap font, ticks, dials, so scales, screens,
  key legends and plates are generated textures (no fonts, no brands);
- mesh builders: polygon extrusion, rounded-rect bezel rings, lathe, sweep (ellipse tubes, coiled cords),
  tapered keycap batches, UV-rect quads and parametric surfaces (CRT glass, paper);
- finalize(): apply modifiers + join per (parent, material) to keep draw calls low; tris(); check shots.

Coordinates passed to builders are LOCAL to the given parent (market_core parents without inverse).
"""
import sys, math
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402

PREV = m.ROOT / "previews"

# ---------------------------------------------------------------- extra presets (registered, not edited)
_c, _mix, _sm, fbm = m._col, m._mix, m._smooth, m.fbm


def _reg(fn):
    m.PRESETS.setdefault("wu_" + fn.__name__, fn)
    return fn


@_reg
def slate(n, rng, color=(.17, .19, .20)):
    layers = fbm(n, 3, rng, 5, sx=.15, sy=6)
    fine = fbm(n, 40, rng, 3)
    alb = _c(color) * (.82 + .3 * layers[..., None]) * (.92 + .12 * fine[..., None])
    scuff = _sm(fbm(n, 6, rng, 5), .62, .75)
    alb = _mix(alb, _c((.42, .43, .42)), scuff * .18)
    return alb, .55 + .2 * fine - .15 * scuff, layers * .5 + fine * .2


@_reg
def bakelite(n, rng, color=(.12, .06, .035)):
    mot = fbm(n, 6, rng, 5)
    alb = _c(color) * (.75 + .5 * mot[..., None])
    sc = m._scratches(n, rng, 40)
    dull = _sm(fbm(n, 4, rng, 4), .5, .8)
    return alb + _c((.05, .04, .03)) * sc[..., None] * .5, .22 + .25 * dull + .2 * sc, mot * .1 - sc * .15


@_reg
def hammertone(n, rng, color=(.33, .38, .36)):
    d1, d2 = m.voronoi(n, 40, rng)
    dimple = np.clip(d1 * 1.5, 0, 1)
    alb = _c(color) * (.86 + .22 * dimple[..., None]) * (.94 + .1 * fbm(n, 5, rng, 3)[..., None])
    chip = _sm(fbm(n, 10, rng, 6), .70, .72) * _sm(fbm(n, 2, rng, 3), .5, .7)
    alb = _mix(alb, _c((.42, .42, .40)), chip * .8)
    grime = _sm(fbm(n, 3, rng, 4), .55, .9)
    alb = alb * (1 - .12 * grime[..., None])
    return alb, .34 + .16 * (1 - dimple) + .2 * chip + .1 * grime, dimple * .7 - chip * .2


@_reg
def aged_plastic(n, rng, color=(.78, .72, .60)):
    """Moulded ABS: soft low-frequency yellowing, fine speckle texture, faint grime and rare scuffs."""
    yel = fbm(n, 2, rng, 4)
    alb = _c(color) * (1 - .07 * yel[..., None])
    alb = alb + _c((.03, .015, -.025)) * _sm(yel, .4, .8)[..., None]
    speck = fbm(n, 110, rng, 2)
    alb = alb * (.97 + .05 * speck[..., None])
    grime = _sm(fbm(n, 5, rng, 5), .62, .9)
    alb = alb * (1 - .14 * grime[..., None])
    sc = m._scratches(n, rng, 18)
    alb = alb * (1 - .08 * sc[..., None])
    return alb, .5 + .08 * grime + .08 * sc - .04 * speck, speck * .35 - sc * .15


@_reg
def enamel_steel(n, rng, color=(.55, .56, .53)):
    """Painted steel sheet: sound paint, a few small chips to dark primer, grime in low spots."""
    paint = _c(color) * (.93 + .1 * fbm(n, 6, rng, 3)[..., None])
    chip = _sm(fbm(n, 24, rng, 5), .72, .74) * _sm(fbm(n, 2, rng, 3), .45, .7)
    alb = _mix(paint, _c((.30, .28, .26)), chip)
    grime = _sm(fbm(n, 3, rng, 5), .55, .85)
    alb = alb * (1 - .15 * grime[..., None])
    sc = m._scratches(n, rng, 25)
    alb = alb + _c((.08, .08, .08)) * sc[..., None] * .5
    return alb, .42 + .25 * chip + .1 * grime + .1 * sc, (1 - chip) * .3 - sc * .1


@_reg
def crinkle(n, rng, color=(.045, .045, .045)):
    wr = fbm(n, 70, rng, 3)
    wear = _sm(fbm(n, 5, rng, 5), .72, .8)
    alb = _c(color) * (.75 + .5 * wr[..., None])
    alb = _mix(alb, _c((.30, .30, .29)), wear * .3)
    return alb, .62 + .2 * wr - .2 * wear, wr * .9


@_reg
def brushed(n, rng, color=(.66, .66, .64)):
    br = fbm(n, 6, rng, 4, sx=.02, sy=40)
    grime = _sm(fbm(n, 4, rng, 5), .55, .85)
    alb = _c(color) * (.86 + .2 * br[..., None]) * (1 - .3 * grime[..., None])
    sc = m._scratches(n, rng, 50)
    return alb, .3 + .15 * br + .2 * grime + .15 * sc, br * .3 - sc * .2


@_reg
def copper(n, rng, color=(.72, .38, .20)):
    tarn = fbm(n, 5, rng, 5)
    pat = _sm(fbm(n, 7, rng, 5), .66, .74)
    alb = _mix(_c(color), _c((.36, .17, .09)), _sm(tarn, .4, .8) * .8)
    alb = _mix(alb, _c((.30, .50, .42)), pat * .55)
    sc = m._scratches(n, rng, 60)
    return alb, .3 + .3 * tarn + .3 * pat - .1 * sc, -sc * .2


@_reg
def porcelain(n, rng, color=(.90, .88, .82)):
    alb, r, h = m.PRESETS["crackle"](n, rng, color)
    return alb, r * .8, h * .5


# ---------------------------------------------------------------- materials

_FLAT = {}
_JPEG_DONE = set()


def _resave_jpeg(img, quality=88):
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    p = Path(img.filepath_raw)
    new = bpy.data.images.new(img.name + "_j", w, h, alpha=False, float_buffer=False)
    new.pixels.foreach_set(px)
    new.filepath_raw = str(p.with_suffix(".jpg"))
    new.file_format = "JPEG"
    try:
        new.save(quality=quality)
    except TypeError:
        new.save()
    new.colorspace_settings.name = img.colorspace_settings.name
    if p.suffix == ".png":
        try:
            p.unlink()
        except OSError:
            pass
    return new


def PBR(name, kind, color=None, seed=1, size=256, metallic=0.0, normal=.5, rough_scale=1.0, emission=None):
    """market_core.pbr + normal map re-saved as JPEG (smaller GLB). kind may be a wu_* preset."""
    if "wu_" + kind in m.PRESETS and kind not in m.PRESETS:
        kind = "wu_" + kind
    mm = m.pbr(name, kind, color=color, metallic=metallic, seed=seed, size=size, normal=normal,
               rough_scale=rough_scale, emission=emission)
    if mm.name not in _JPEG_DONE:
        for nd in mm.node_tree.nodes:
            if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.file_format == "PNG":
                nd.image = _resave_jpeg(nd.image)
        _JPEG_DONE.add(mm.name)
    return mm


def FLAT(name, color, metallic=0.0, rough=.5, emission=None, alpha=None):
    if name not in _FLAT:
        _FLAT[name] = m.flat(name, color, metallic, rough, alpha=alpha, emission=emission)
    return _FLAT[name]


def arr_mat(name, alb, rough=.6, metallic=0.0, h=None, normal=.5, emission=None, alpha=None):
    """Material from arrays. rough may be scalar or array; emission=(strength) uses the albedo map as emissive."""
    tag = name.replace(" ", "_")
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage")
    ia.image = m._save(f"{tag}_albedo", np.clip(alb, 0, 1))
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    if np.ndim(rough) == 0:
        bs.inputs["Roughness"].default_value = float(rough)
    else:
        ir = nt.nodes.new("ShaderNodeTexImage"); ir.image = m._save(f"{tag}_rough", np.clip(rough, .04, 1), True)
        nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if h is not None and normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = _resave_jpeg(m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "PNG"))
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    if emission is not None:
        nt.links.new(ia.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emission
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        try:
            mm.surface_render_method = "BLENDED"
        except Exception:
            mm.blend_method = "BLEND"
    mm.diffuse_color = (*np.clip(np.asarray(alb).reshape(-1, 3).mean(0), 0, 1), 1)
    return mm


# ---------------------------------------------------------------- raster drawing

FONT = {}
_F = """
A 01110 10001 10001 11111 10001 10001 10001
B 11110 10001 10001 11110 10001 10001 11110
C 01110 10001 10000 10000 10000 10001 01110
D 11110 10001 10001 10001 10001 10001 11110
E 11111 10000 10000 11110 10000 10000 11111
F 11111 10000 10000 11110 10000 10000 10000
G 01110 10001 10000 10111 10001 10001 01111
H 10001 10001 10001 11111 10001 10001 10001
I 01110 00100 00100 00100 00100 00100 01110
J 00111 00010 00010 00010 00010 10010 01100
K 10001 10010 10100 11000 10100 10010 10001
L 10000 10000 10000 10000 10000 10000 11111
M 10001 11011 10101 10101 10001 10001 10001
N 10001 11001 10101 10011 10001 10001 10001
O 01110 10001 10001 10001 10001 10001 01110
P 11110 10001 10001 11110 10000 10000 10000
Q 01110 10001 10001 10001 10101 10010 01101
R 11110 10001 10001 11110 10100 10010 10001
S 01111 10000 10000 01110 00001 00001 11110
T 11111 00100 00100 00100 00100 00100 00100
U 10001 10001 10001 10001 10001 10001 01110
V 10001 10001 10001 10001 10001 01010 00100
W 10001 10001 10001 10101 10101 10101 01010
X 10001 10001 01010 00100 01010 10001 10001
Y 10001 10001 01010 00100 00100 00100 00100
Z 11111 00001 00010 00100 01000 10000 11111
0 01110 10001 10011 10101 11001 10001 01110
1 00100 01100 00100 00100 00100 00100 01110
2 01110 10001 00001 00010 00100 01000 11111
3 11110 00001 00001 01110 00001 00001 11110
4 00010 00110 01010 10010 11111 00010 00010
5 11111 10000 11110 00001 00001 10001 01110
6 00110 01000 10000 11110 10001 10001 01110
7 11111 00001 00010 00100 01000 01000 01000
8 01110 10001 10001 01110 10001 10001 01110
9 01110 10001 10001 01111 00001 00010 01100
: 00000 01100 01100 00000 01100 01100 00000
> 01000 00100 00010 00001 00010 00100 01000
< 00010 00100 01000 10000 01000 00100 00010
_ 00000 00000 00000 00000 00000 00000 11111
/ 00001 00010 00010 00100 01000 01000 10000
- 00000 00000 00000 11111 00000 00000 00000
. 00000 00000 00000 00000 00000 01100 01100
, 00000 00000 00000 00000 01100 00100 01000
= 00000 00000 11111 00000 11111 00000 00000
+ 00000 00100 00100 11111 00100 00100 00000
* 00000 00100 10101 01110 10101 00100 00000
# 01010 01010 11111 01010 11111 01010 01010
% 11000 11001 00010 00100 01000 10011 00011
( 00010 00100 01000 01000 01000 00100 00010
) 01000 00100 00010 00010 00010 00100 01000
[ 01110 01000 01000 01000 01000 01000 01110
] 01110 00010 00010 00010 00010 00010 01110
? 01110 10001 00001 00010 00100 00000 00100
! 00100 00100 00100 00100 00100 00000 00100
@ 11111 11111 11111 11111 11111 11111 11111
~ 00000 00000 01000 10101 00010 00000 00000
' 00100 00100 01000 00000 00000 00000 00000
"""
for _ln in _F.strip().splitlines():
    _p = _ln.split()
    FONT[_p[0]] = _p[1:]
FONT[" "] = ["00000"] * 7


def _cov1(a0, a1, n):
    """Coverage of [a0,a1) over pixel cells 0..n-1 (1D, fractional)."""
    i = np.arange(n)
    return np.clip(np.minimum(i + 1, a1) - np.maximum(i, a0), 0, 1)


class Canvas:
    """Drawing target: alb (HxWx3), rough (HxW), h (HxW). y grows downward (row 0 = top of image)."""

    def __init__(self, alb, rough, h):
        self.alb, self.rough, self.h = alb, rough, h
        self.H, self.W = alb.shape[:2]

    def sub(self, x, y, w, h):
        return Canvas(self.alb[y:y + h, x:x + w], self.rough[y:y + h, x:x + w], self.h[y:y + h, x:x + w])

    def _paint(self, ys, xs, a, color=None, rough=None, height=None):
        if color is not None:
            sl = self.alb[ys, xs]
            sl[:] = sl * (1 - a[..., None]) + np.asarray(color)[None, None, :] * a[..., None]
        if rough is not None:
            r = self.rough[ys, xs]; r[:] = r * (1 - a) + rough * a
        if height is not None:
            hh = self.h[ys, xs]; hh[:] = hh * (1 - a) + height * a

    def fill(self, color, rough=None, height=None):
        self.alb[:] = color
        if rough is not None:
            self.rough[:] = rough
        if height is not None:
            self.h[:] = height

    def rect(self, x0, y0, x1, y1, color=None, alpha=1.0, rough=None, height=None):
        ix0, iy0 = max(0, int(math.floor(x0))), max(0, int(math.floor(y0)))
        ix1, iy1 = min(self.W, int(math.ceil(x1))), min(self.H, int(math.ceil(y1)))
        if ix1 <= ix0 or iy1 <= iy0:
            return
        cx = _cov1(x0 - ix0, x1 - ix0, ix1 - ix0)
        cy = _cov1(y0 - iy0, y1 - iy0, iy1 - iy0)
        a = cy[:, None] * cx[None, :] * alpha
        self._paint(slice(iy0, iy1), slice(ix0, ix1), a, color, rough, height)

    def _win(self, x0, y0, x1, y1):
        ix0, iy0 = max(0, int(x0) - 1), max(0, int(y0) - 1)
        ix1, iy1 = min(self.W, int(x1) + 2), min(self.H, int(y1) + 2)
        if ix1 <= ix0 or iy1 <= iy0:
            return None
        yy, xx = np.mgrid[iy0:iy1, ix0:ix1] + .5
        return slice(iy0, iy1), slice(ix0, ix1), xx, yy

    def disk(self, cx, cy, r, color=None, alpha=1.0, rough=None, height=None, r_in=0.0):
        w = self._win(cx - r, cy - r, cx + r, cy + r)
        if w is None:
            return
        ys, xs, xx, yy = w
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        a = np.clip(r - d + .5, 0, 1)
        if r_in > 0:
            a = a * np.clip(d - r_in + .5, 0, 1)
        self._paint(ys, xs, a * alpha, color, rough, height)

    def line(self, x0, y0, x1, y1, width, color=None, alpha=1.0, rough=None, height=None):
        hw = width / 2
        w = self._win(min(x0, x1) - hw, min(y0, y1) - hw, max(x0, x1) + hw, max(y0, y1) + hw)
        if w is None:
            return
        ys, xs, xx, yy = w
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1e-9
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
        d = np.sqrt((xx - x0 - t * dx) ** 2 + (yy - y0 - t * dy) ** 2)
        a = np.clip(hw - d + .5, 0, 1)
        self._paint(ys, xs, a * alpha, color, rough, height)

    def text(self, s, x, y, px, color=None, anchor="l", alpha=1.0, rough=None, height=None, spacing=6):
        wtot = (len(s) * spacing - 1) * px
        if anchor == "c":
            x -= wtot / 2
        elif anchor == "r":
            x -= wtot
        y -= 0 if anchor in "lcr" else 0
        for k, ch in enumerate(s):
            g = FONT.get(ch.upper() if ch.upper() in FONT else ch, FONT[" "])
            for r, row in enumerate(g):
                c = 0
                while c < 5:
                    if row[c] == "1":
                        c2 = c
                        while c2 + 1 < 5 and row[c2 + 1] == "1":
                            c2 += 1
                        gx = x + (k * spacing + c) * px
                        self.rect(gx, y + r * px, gx + (c2 - c + 1) * px, y + (r + 1) * px, color, alpha, rough, height)
                        c = c2 + 1
                    else:
                        c += 1
        return wtot

    def ctext(self, s, cx, cy, px, color=None, **kw):
        """Text centred on (cx, cy)."""
        self.text(s, cx, cy - 3.5 * px, px, color, anchor="c", **kw)

    def ticks(self, cx, cy, r0, r1, a0, a1, n, width, color, major=0, r_major=None, wmaj=None, height=None):
        """Radial ticks from angle a0 to a1 (degrees, 0 = up, clockwise), n ticks."""
        for i in range(n):
            t = i / (n - 1) if n > 1 else 0
            ang = math.radians(a0 + (a1 - a0) * t)
            big = major and i % major == 0
            rr0 = (r_major if (big and r_major) else r0)
            ww = (wmaj or width * 1.8) if big else width
            sx, sy = math.sin(ang), -math.cos(ang)
            self.line(cx + sx * rr0, cy + sy * rr0, cx + sx * r1, cy + sy * r1, ww, color, height=height)

    def arc(self, cx, cy, r, a0, a1, width, color, height=None, steps=None):
        steps = steps or max(8, int(abs(a1 - a0) / 3))
        pts = []
        for i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + math.sin(ang) * r, cy - math.cos(ang) * r))
        for p, q in zip(pts, pts[1:]):
            self.line(p[0], p[1], q[0], q[1], width, color, height=height)

    def grime(self, rng, amount=.25, cells=6, color=(.25, .2, .14)):
        g = _sm(m.fbm(max(self.H, self.W), cells, rng, 4)[:self.H, :self.W], .45, .9)
        self.alb[:] = self.alb * (1 - amount * g[..., None]) + np.asarray(color) * amount * g[..., None]
        self.rough[:] = np.clip(self.rough + .15 * g, 0, 1)


class Atlas:
    """One texture atlas per kit purpose (print labels, glowing screens). Regions are packed in shelves."""

    def __init__(self, name, size=1024, bg=(.5, .5, .5), rough=.6, metallic=0.0, emission=None, normal=.6):
        self.name, self.S = name, size
        self.alb = np.ones((size, size, 3)) * np.asarray(bg)
        self.rough = np.ones((size, size)) * rough
        self.h = np.zeros((size, size))
        self.metallic, self.emission, self.normal = metallic, emission, normal
        self.cx = self.cy = self.row_h = 0
        self.regions = {}
        self._mat = None

    def region(self, key, w, h):
        """Allocate w×h px; returns (Canvas, uvrect). uvrect = (u0, v0, u1, v1)."""
        if key in self.regions:
            return self.regions[key]
        w, h = int(w), int(h)
        if self.cx + w > self.S:
            self.cx, self.cy, self.row_h = 0, self.cy + self.row_h + 2, 0
        if self.cy + h > self.S:
            raise RuntimeError(f"atlas {self.name} full at {key}")
        x, y = self.cx, self.cy
        self.cx += w + 2
        self.row_h = max(self.row_h, h)
        cv = Canvas(self.alb, self.rough, self.h).sub(x, y, w, h)
        uv = (x / self.S, 1 - (y + h) / self.S, (x + w) / self.S, 1 - y / self.S)
        self.regions[key] = (cv, uv)
        return cv, uv

    def mat(self):
        if self._mat is None:
            self._mat = bpy.data.materials.new(self.name)
            self._mat.use_nodes = True
        return self._mat

    def bake(self):
        """Write the drawn arrays into the material (call once, after all regions are drawn)."""
        mm = self.mat()
        tmp = arr_mat(self.name + " src", self.alb, self.rough, self.metallic,
                      self.h if self.normal else None, self.normal, self.emission)
        # move node tree contents: simplest is to swap users
        mm.user_remap(tmp)
        bpy.data.materials.remove(mm)
        tmp.name = self.name
        self._mat = tmp
        return tmp


# ---------------------------------------------------------------- geometry

def mk(name, verts, faces, mat, parent=None, uvs=None, smooth=False, uv=.1, weld=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if uvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        for lp in me.loops:
            lay.data[lp.index].uv = uvs[lp.vertex_index]
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if weld:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    return m._link(o, name, mat, parent, None if uvs is not None else uv)


def _orient(axis):
    """Matrix mapping local +Z to the given axis ('X','-X','Y','-Y','Z','-Z')."""
    return {
        "Z": Matrix.Identity(3), "-Z": Matrix.Rotation(math.pi, 3, "X"),
        "Y": Matrix.Rotation(-math.pi / 2, 3, "X"), "-Y": Matrix.Rotation(math.pi / 2, 3, "X"),
        "X": Matrix.Rotation(math.pi / 2, 3, "Y"), "-X": Matrix.Rotation(-math.pi / 2, 3, "Y"),
    }[axis]


def rrect(w, h, r, seg=4, cx=0.0, cy=0.0):
    """Rounded rectangle outline (CCW), r clamped. seg = segments per corner (0 → sharp)."""
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    pts = []
    corners = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for (x, y, a0) in corners:
        if seg == 0 or r <= 0:
            pts.append((cx + x + math.copysign(r, x), cy + y + math.copysign(r, y)))
            continue
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + x + r * math.cos(a), cy + y + r * math.sin(a)))
    return pts


def extrude(name, pts, axis, a0, a1, mat, parent=None, bev=.002, uv=.1, smooth=False, seg=2):
    """Extrude a 2D polygon. axis 'X': pts=(y,z) along x∈[a0,a1]; 'Y': pts=(x,z) along y; 'Z': pts=(x,y) along z."""
    n = len(pts)

    def P(p, a):
        if axis == "X":
            return (a, p[0], p[1])
        if axis == "Y":
            return (p[0], a, p[1])
        return (p[0], p[1], a)
    verts = [P(p, a0) for p in pts] + [P(p, a1) for p in pts]
    # orientation-safe: build both caps then let normals recalc
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    o = mk(name, verts, faces, mat, parent, smooth=smooth, uv=uv)
    _recalc(o)
    if bev:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bev; b.segments = seg; b.limit_method = "ANGLE"
        b.angle_limit = math.radians(35)
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
    return o


def _recalc(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()


def bezel(name, outer, inner, y0, y1, mat, parent=None, inner_y=None, uv=.1, smooth=False, bev=0):
    """Frame between two closed outlines (same vertex count) in the XZ plane, front at y0, back at y1.
    inner_y: y of the inner edge front (to make a sloped/recessed bezel lip)."""
    n = len(outer)
    assert len(inner) == n
    iy = y0 if inner_y is None else inner_y
    v = [(x, y0, z) for x, z in outer] + [(x, iy, z) for x, z in inner] + \
        [(x, y1, z) for x, z in outer] + [(x, y1, z) for x, z in inner]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])                 # front face ring
        f.append([2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j])  # back ring
        f.append([i, 2 * n + i, 2 * n + j, j])          # outer wall
        f.append([n + i, n + j, 3 * n + j, 3 * n + i])  # inner wall
    o = mk(name, v, f, mat, parent, smooth=smooth, uv=uv)
    _recalc(o)
    if bev:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bev; b.segments = 2; b.limit_method = "ANGLE"
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
    return o


def lathe(name, prof, mat, parent=None, loc=(0, 0, 0), axis="Z", segs=24, smooth=True, uv=.1, cap=True,
          uvrect=None, flat_rings=()):
    """Revolve [(r, z), ...] about local Z, then orient +Z to `axis` and move to loc.
    If the profile starts/ends at r>0 and cap=True, flat caps are added.
    uvrect: planar-project UVs (x,y in the disk plane) into an atlas rect (for dial faces)."""
    R = _orient(axis)
    verts, faces = [], []
    W = segs
    for (r, z) in prof:
        for i in range(W):
            a = 2 * math.pi * i / W
            verts.append(R @ Vector((r * math.cos(a), r * math.sin(a), z)) + Vector(loc))
    for j in range(len(prof) - 1):
        for i in range(W):
            k = (i + 1) % W
            faces.append([j * W + i, j * W + k, (j + 1) * W + k, (j + 1) * W + i])
    if cap:
        if prof[0][0] > 1e-6:
            faces.append(list(range(W))[::-1])
        if prof[-1][0] > 1e-6:
            L = (len(prof) - 1) * W
            faces.append(list(range(L, L + W)))
    uvs = None
    if uvrect:
        rmax = max(p[0] for p in prof)
        u0, v0, u1, v1 = uvrect
        uvs = []
        for (r, z) in prof:
            for i in range(W):
                a = 2 * math.pi * i / W
                x, y = r * math.cos(a) / rmax, r * math.sin(a) / rmax
                uvs.append((u0 + (x * .5 + .5) * (u1 - u0), v0 + (y * .5 + .5) * (v1 - v0)))
    o = mk(name, verts, faces, mat, parent, uvs=uvs, smooth=smooth, uv=uv,
           weld=any(p[0] < 1e-6 for p in prof))
    _recalc(o)
    if smooth:
        _sharp_angle(o, 50)
    return o


def _sharp_angle(o, deg):
    try:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))
        o.select_set(False)
    except Exception:
        pass


def disk(name, r, mat, parent=None, loc=(0, 0, 0), axis="-Y", segs=32, uvrect=None):
    """Flat round face (dial faces, labels). Normal along `axis`."""
    R = _orient(axis)
    verts = [R @ Vector((0, 0, 0)) + Vector(loc)]
    uvs = [(.5, .5)]
    for i in range(segs):
        a = 2 * math.pi * i / segs
        x, y = math.cos(a), math.sin(a)
        verts.append(R @ Vector((x * r, y * r, 0)) + Vector(loc))
        uvs.append((x * .5 + .5, y * .5 + .5))
    if uvrect:
        u0, v0, u1, v1 = uvrect
        uvs = [(u0 + u * (u1 - u0), v0 + v * (v1 - v0)) for u, v in uvs]
    faces = [[0, i + 1, (i + 1) % segs + 1] for i in range(segs)]
    return mk(name, verts, faces, mat, parent, uvs=uvs)


def quad(name, center, w, h, mat, parent=None, axis="-Y", uvrect=(0, 0, 1, 1), rot=0.0):
    """Rectangle facing `axis` (normal). Local x→right, y→up as seen from the front. uvrect maps the whole quad."""
    R = _orient(axis)
    # for -Y facing: local X = +X, local Y = +Z
    basis = {"-Y": (Vector((1, 0, 0)), Vector((0, 0, 1))), "Y": (Vector((-1, 0, 0)), Vector((0, 0, 1))),
             "Z": (Vector((1, 0, 0)), Vector((0, 1, 0))), "-Z": (Vector((1, 0, 0)), Vector((0, -1, 0))),
             "X": (Vector((0, 1, 0)), Vector((0, 0, 1))), "-X": (Vector((0, -1, 0)), Vector((0, 0, 1)))}[axis]
    ux, uy = basis
    if rot:
        c, s = math.cos(rot), math.sin(rot)
        ux, uy = ux * c + uy * s, uy * c - ux * s
    C = Vector(center)
    v = [C - ux * w / 2 - uy * h / 2, C + ux * w / 2 - uy * h / 2, C + ux * w / 2 + uy * h / 2, C - ux * w / 2 + uy * h / 2]
    u0, v0, u1, v1 = uvrect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return mk(name, v, [[0, 1, 2, 3]], mat, parent, uvs=uvs)


def surface(name, nu, nv, fn, mat, parent=None, uvrect=(0, 0, 1, 1), smooth=True, both=False):
    """Parametric grid fn(u, v)->(x,y,z), u,v ∈ [0,1]; UVs map into uvrect."""
    u0, v0, u1, v1 = uvrect
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            verts.append(fn(u, v))
            uvs.append((u0 + u * (u1 - u0), v0 + v * (v1 - v0)))
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            faces.append([j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i])
    o = mk(name, verts, faces, mat, parent, uvs=uvs, smooth=smooth)
    if both:
        o.modifiers.new("solid", "SOLIDIFY").thickness = .0006
    return o


def _frames(pts):
    """Parallel-transport frames along a polyline."""
    P = [Vector(p) for p in pts]
    T = []
    for i in range(len(P)):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, len(P) - 1)]
        t = (b - a)
        T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    ref = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
    N = [(ref - T[0] * ref.dot(T[0])).normalized()]
    for i in range(1, len(P)):
        n = N[-1] - T[i] * N[-1].dot(T[i])
        N.append(n.normalized() if n.length > 1e-9 else N[-1])
    B = [t.cross(n) for t, n in zip(T, N)]
    return P, T, N, B


def sweep(name, pts, radius, mat, parent=None, segs=8, cap=True, smooth=True, uv=.05, twist=0.0):
    """Tube along polyline pts. radius: float, (rx, ry) ellipse, or callable(t)->(rx, ry)."""
    P, T, N, B = _frames(pts)
    verts, faces = [], []
    L = len(P)
    for i in range(L):
        t = i / (L - 1)
        r = radius(t) if callable(radius) else radius
        rx, ry = (r, r) if not isinstance(r, (tuple, list)) else r
        for k in range(segs):
            a = 2 * math.pi * k / segs + twist * t
            verts.append(P[i] + N[i] * math.cos(a) * rx + B[i] * math.sin(a) * ry)
    for i in range(L - 1):
        for k in range(segs):
            q = (k + 1) % segs
            faces.append([i * segs + k, i * segs + q, (i + 1) * segs + q, (i + 1) * segs + k])
    if cap:
        faces.append(list(range(segs))[::-1])
        faces.append(list(range((L - 1) * segs, L * segs)))
    o = mk(name, verts, faces, mat, parent, smooth=smooth, uv=uv)
    _recalc(o)
    return o


def bezier_pts(ctrl, n=24):
    """Catmull-Rom through control points → smooth polyline."""
    C = [Vector(c) for c in ctrl]
    C = [C[0]] + C + [C[-1]]
    out = []
    per = max(2, n // (len(C) - 3))
    for i in range(1, len(C) - 2):
        p0, p1, p2, p3 = C[i - 1], C[i], C[i + 1], C[i + 2]
        for s in range(per):
            t = s / per
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(C[-2])
    return [tuple(p) for p in out]


def helix(p0, p1, radius, turns, n_per_turn=10, ref=(0, 0, 1)):
    """Coiled cord points from p0 to p1."""
    a, b = Vector(p0), Vector(p1)
    ax = (b - a)
    t = ax.normalized()
    r = Vector(ref)
    if abs(r.dot(t)) > .9:
        r = Vector((1, 0, 0))
    u = (r - t * r.dot(t)).normalized(); w = t.cross(u)
    N = int(turns * n_per_turn)
    return [tuple(a + ax * (i / N) + (u * math.cos(2 * math.pi * turns * i / N) + w * math.sin(2 * math.pi * turns * i / N)) * radius)
            for i in range(N + 1)]


def keycaps(name, keys, mat, parent=None, taper=.18, uv=.05, rot=None, dish=0.0):
    """Batch of tapered keycaps in one mesh. keys: [(x, y, z, w, d, h)] (bottom centre, local).
    rot: optional Euler applied about each key's base (to follow a sloped deck)."""
    verts, faces = [], []
    Rm = Euler(rot).to_matrix() if rot else None
    for (x, y, z, w, d, h) in keys:
        b = len(verts)
        tw, td = w * (1 - taper), d * (1 - taper)
        lo = [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)]
        hi = [(-tw / 2, -td / 2 + d * .04, h), (tw / 2, -td / 2 + d * .04, h), (tw / 2, td / 2 + d * .04, h * (1 + dish)),
              (-tw / 2, td / 2 + d * .04, h * (1 + dish))]
        for p in lo + hi:
            v = Vector(p)
            if Rm:
                v = Rm @ v
            verts.append(v + Vector((x, y, z)))
        faces += [[b + 4, b + 5, b + 6, b + 7], [b, b + 1, b + 5, b + 4], [b + 1, b + 2, b + 6, b + 5],
                  [b + 2, b + 3, b + 7, b + 6], [b + 3, b, b + 4, b + 7]]
    o = mk(name, verts, faces, mat, parent, uv=uv)
    return o


def screws(name, pts, r, mat, parent=None, axis="-Y", h=.002, slot=True):
    """Flat round screw heads (6-sided low poly + slot) at local points, facing `axis`."""
    out = []
    for i, p in enumerate(pts):
        out.append(lathe(f"{name}", [(r, 0), (r, h * .4), (r * .8, h), (r * .05, h)], mat, parent, loc=p, axis=axis,
                         segs=10, cap=True, smooth=False))
    return out


# ---------------------------------------------------------------- finishing

def finalize(root):
    """Convert curves/modifiers to mesh, join mesh children per (parent, material)."""
    objs = [o for o in root.children_recursive if o.type in {"MESH", "CURVE"}]
    if not objs:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target="MESH")
    groups = {}
    short = root.name.split(".", 1)[-1]
    for o in [o for o in root.children_recursive if o.type == "MESH"]:
        mn = o.data.materials[0].name if o.data.materials else "none"
        groups.setdefault((o.parent.name, mn), []).append(o)
    for (pn, mn), objs in groups.items():
        if len(objs) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.object.join()
            o = bpy.context.view_layer.objects.active
        else:
            o = objs[0]
        o.name = f"{short} ~ {mn}" + ("" if pn == root.name else f" @ {pn.split('.')[-1]}")
    # bake each joined mesh's own transform into its data so local bounds are tight (manifest size)
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")


def tris(root):
    dg = bpy.context.evaluated_depsgraph_get()
    t = 0
    for o in [root, *root.children_recursive]:
        if o.type == "MESH":
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            me.calc_loop_triangles()
            t += len(me.loop_triangles)
            ev.to_mesh_clear()
    return t


def draw_calls(root):
    n = 0
    for o in root.children_recursive:
        if o.type == "MESH":
            n += len({p.material_index for p in o.data.polygons})
    return n


# ---------------------------------------------------------------- check renders

def shot_root(kit, root_name, dirv=(.55, -1.1, .55), dist=1.0, lens=60, res=(900, 900), suffix="", look_z=.45,
              samples=20, frame=None):
    s = bpy.context.scene
    if frame is not None:
        s.frame_set(frame)
    r = bpy.data.objects[root_name]
    lo, hi = m.bounds(r)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * look_z))
    size = max(hi[i] - lo[i] for i in range(3))
    d = Vector(dirv).normalized()
    cam = s.camera
    cam.data.lens = lens
    cam.data.clip_start = .005
    cam.location = c + d * size * 1.75 * dist * (lens / 50)
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = str(PREV / f"{kit}__{root_name.split('.')[-1]}{suffix}.png")
    bpy.ops.render.render(write_still=True)
    if frame is not None:
        s.frame_set(1)
    print("SHOT", s.render.filepath, flush=True)
