"""Shared helpers for the image-reference kits of the CODE and WEB shops:
props_code_c / stock_code_b / props_web_c / stock_web_b  (IMAGE_ASSETS.md, 2026-11-14).

market_core / webui_common / print_common / props_b_common_guw are imported read-only (nothing in them changes).
Adds:
- MB: a tiny mesh builder that accumulates boxes / cylinders / lathes / sweeps / quads per material into ONE mesh
  per material (exact triangle counts, per-face atlas UVs) — used for low-poly stock and for item details.
- Atlas / Region: numpy print atlas (y down, px) with simple draw ops → one material (opaque or alpha MASK).
- tex_mat(): material from arrays with optional baseColorFactor (Mix Multiply → glTF factor), alpha MASK or BLEND,
  emission; textures saved as JPEG (PNG only when alpha). tint(): grey-grain texture × representative colour,
  for stock parts whose material name ends with " tint" (runtime multiplies the palette colour in).
  Tint materials of one kit share a few grey texture sets (GLB stores each image once).
- run(): finalize → tris → export → checks (budgets, display limits, prefixes, tints) → renders:
  hero close-ups, `<kit>__vs_ref.png` (reference cell beside the render), whole-kit preview.
"""
import sys, math
from pathlib import Path
from contextlib import contextmanager
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix, Euler  # noqa: E402
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402,F401  (registers wu_* presets)
import print_common as pc  # noqa: E402
import props_b_common_guw as cg  # noqa: E402

PI = math.pi
RAD = math.radians
PREV = m.ROOT / "previews"
REFS = Path("C:/Users/user/Desktop/AIA/ref_prototype/design/asset-refs")
_sm, _col, _mix, fbm = m._smooth, m._col, m._mix, m.fbm


def setup():
    return cg.setup()


def args():
    return cg.args()


# ---------------------------------------------------------------- materials

_IMG = {}


def _img(tag, arr, non_color=False, alpha=None):
    """Save an array once per tag (JPEG, or PNG when alpha) and return the bpy image (shared between materials)."""
    if tag in _IMG:
        return _IMG[tag]
    if alpha is None:
        im = pc._resave_jpeg(m._save(tag, np.clip(arr, 0, 1), non_color, "PNG"))
        if non_color:
            im.colorspace_settings.name = "Non-Color"
    else:
        hh, ww = arr.shape[:2]
        rgba = np.concatenate([np.clip(arr, 0, 1), np.clip(alpha, 0, 1)[..., None]], -1).astype(np.float32)
        im = bpy.data.images.new(tag, ww, hh, alpha=True, float_buffer=False)
        im.pixels.foreach_set(np.flipud(rgba).ravel())
        im.filepath_raw = str(m.TEX_DIR / f"{tag}.png")
        im.file_format = "PNG"
        im.save()
    _IMG[tag] = im
    return im


def tex_mat(name, alb, rough=.5, h=None, normal=.5, metallic=0.0, factor=None, mask=None, blend=None,
            emission=None, tag=None):
    """Principled material from arrays. factor=(r,g,b) as an sRGB (as-seen) colour → Mix Multiply, stored
    linear (exports as baseColorFactor).
    mask (HxW) → alpha MASK; blend=float → alpha BLEND with that alpha. emission=strength (albedo drives it)."""
    tag = (tag or name).replace(" ", "_").replace("/", "_")
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage")
    ia.image = _img(f"{tag}_albedo", alb, alpha=mask)
    col_out = ia.outputs["Color"]
    if factor is not None:
        factor = tuple(((c + .055) / 1.055) ** 2.4 if c > .04045 else c / 12.92 for c in factor)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.blend_type = "MULTIPLY"
        mx.inputs[0].default_value = 1.0
        nt.links.new(ia.outputs["Color"], mx.inputs[6])
        mx.inputs[7].default_value = (*factor, 1)
        col_out = mx.outputs[2]
    nt.links.new(col_out, bs.inputs["Base Color"])
    if mask is not None:
        rd = nt.nodes.new("ShaderNodeMath")
        rd.operation = "ROUND"
        nt.links.new(ia.outputs["Alpha"], rd.inputs[0])
        nt.links.new(rd.outputs[0], bs.inputs["Alpha"])
        try:
            mm.surface_render_method = "DITHERED"
        except Exception:
            pass
    if np.ndim(rough) == 0:
        bs.inputs["Roughness"].default_value = float(rough)
    else:
        ir = nt.nodes.new("ShaderNodeTexImage")
        ir.image = _img(f"{tag}_rough", np.clip(rough, .04, 1), True)
        nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if h is not None and normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = _img(f"{tag}_normal", m._normal_from_height(h, normal), True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    if blend is not None:
        bs.inputs["Alpha"].default_value = blend
        try:
            mm.surface_render_method = "BLENDED"
        except Exception:
            mm.blend_method = "BLEND"
    if emission is not None:
        nt.links.new(col_out, bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emission
    base = np.clip(np.asarray(alb).reshape(-1, 3).mean(0), 0, 1)
    if factor is not None:
        base = base * np.array(factor)
    mm.diffuse_color = (*base, 1)
    return mm


def preset(kind, size, seed, color=None):
    return pc.preset_arrays(kind, size, seed, color)


def pmat(name, kind, color=None, size=256, seed=1, metallic=0.0, normal=.5, rough_mul=1.0, rough_add=0.0, **kw):
    """Textured PBR from a preset (all JPEG)."""
    alb, r, h = preset(kind, size, seed, color)
    return tex_mat(name, alb, np.clip(r * rough_mul + rough_add, .04, 1), h, normal, metallic, **kw)


# grey grain sets for tint materials (lightness / grain only)
def _grey(kind, size, seed):
    rng = np.random.default_rng(seed)
    n = size
    if kind == "plastic":
        g = .88 + .06 * fbm(n, 3, rng, 4) + .03 * fbm(n, 90, rng, 2)
        g -= .12 * _sm(fbm(n, 6, rng, 5), .62, .85)                     # grime
        sc = m._scratches(n, rng, 30)
        g -= .06 * sc
        return g, .48 + .1 * _sm(fbm(n, 5, rng, 4), .5, .8) + .08 * sc, fbm(n, 80, rng, 2) * .2 - sc * .15
    if kind == "metal":
        br = fbm(n, 6, rng, 4, sx=.03, sy=30)
        g = .80 + .14 * br - .16 * _sm(fbm(n, 4, rng, 5), .55, .85)
        sc = m._scratches(n, rng, 50)
        return g + .05 * sc, .32 + .15 * br + .15 * _sm(fbm(n, 3, rng, 4), .5, .8), br * .25 - sc * .2
    if kind == "fabric":
        i = np.arange(n)
        weave = (np.sin(i[None, :] * 1.3) * np.sin(i[:, None] * 1.3)) * .5 + .5
        fade = fbm(n, 3, rng, 4)
        g = .80 + .12 * fade + .06 * weave - .14 * _sm(fbm(n, 7, rng, 4), .6, .8)
        return g, .9 + .05 * weave, weave * .4 + fbm(n, 40, rng, 2) * .1
    if kind == "card":
        fib = fbm(n, 40, rng, 3, sx=4, sy=.5)
        g = .86 + .06 * fib + .05 * fbm(n, 3, rng, 4) - .1 * _sm(fbm(n, 8, rng, 4), .66, .8)
        return g, .82 + .08 * fib, fib * .2
    if kind == "crinkle":
        c = fbm(n, 9, rng, 5)
        cr = 1 - _sm(np.abs(fbm(n, 5, rng, 4) - .5), 0, .03)
        g = .78 + .2 * c + .1 * cr
        return g, .25 + .2 * (1 - c), c * .9 + cr * .5
    raise KeyError(kind)


def tint(prefix, label, color, kind="plastic", size=256, seed=7, metallic=0.0, normal=.4, blend=None, rough_add=0.0):
    """Material '<prefix><label> tint' = grey grain texture × representative colour (shared grey image per kind)."""
    g, r, h = _grey(kind, size, seed)
    alb = np.repeat(np.clip(g, 0, 1)[..., None], 3, -1)
    tag = f"{prefix.strip()}_grey_{kind}".replace(" ", "_")
    return tex_mat(f"{prefix}{label} tint", alb, np.clip(r + rough_add, .04, 1), h, normal, metallic,
                   factor=color, blend=blend, tag=tag)


_FL = {}


def flat(name, color, metallic=0.0, rough=.5, alpha=None, emission=None):
    if name not in _FL:
        _FL[name] = m.flat(name, color, metallic, rough, alpha, emission)
    return _FL[name]


# ---------------------------------------------------------------- atlas

class Region:
    """View into an atlas (y down, pixel units)."""

    def __init__(self, atlas, x, y, w, h):
        self.A, self.x, self.y, self.w, self.h = atlas, x, y, w, h
        sl = (slice(y, y + h), slice(x, x + w))
        self.img = atlas.img[sl]
        self.rough = atlas.rough[sl]
        self.hgt = atlas.hgt[sl]
        self.alpha = atlas.alpha[sl]
        A = atlas
        self.uv = ((x + .5) / A.W, 1 - (y + h - .5) / A.H, (x + w - .5) / A.W, 1 - (y + .5) / A.H)

    def sub(self, fx0, fy0, fx1, fy1):
        """uv rect of a sub-area given in region fractions (y down)."""
        u0, v0, u1, v1 = self.uv
        return (u0 + (u1 - u0) * fx0, v1 - (v1 - v0) * fy1, u0 + (u1 - u0) * fx1, v1 - (v1 - v0) * fy0)

    def _xy(self):
        ys, xs = np.mgrid[0:self.h, 0:self.w]
        return xs + .5, ys + .5

    def paint(self, mask, color=None, rough=None, hgt=None, alpha=None):
        a = np.clip(mask, 0, 1)
        if color is not None:
            self.img[...] = self.img * (1 - a[..., None]) + np.array(color) * a[..., None]
        if rough is not None:
            self.rough[...] = self.rough * (1 - a) + rough * a
        if hgt is not None:
            self.hgt[...] = self.hgt * (1 - a) + hgt * a
        if alpha is not None:
            self.alpha[...] = self.alpha * (1 - a) + alpha * a
        return self

    def fill(self, color, rough=None, hgt=0.0, alpha=1.0):
        return self.paint(np.ones((self.h, self.w)), color, rough, hgt, alpha)

    def rect(self, x0, y0, x1, y1, color=None, rough=None, hgt=None, alpha=None, frac=True):
        if frac:
            x0, x1, y0, y1 = x0 * self.w, x1 * self.w, y0 * self.h, y1 * self.h
        xs, ys = self._xy()
        mk = np.clip(np.minimum.reduce([xs - x0 + .5, x1 - xs + .5, ys - y0 + .5, y1 - ys + .5]), 0, 1)
        return self.paint(mk, color, rough, hgt, alpha)

    def disc(self, cx, cy, r, color=None, rough=None, hgt=None, alpha=None, frac=True, rx=None, ry=None):
        if frac:
            cx, cy = cx * self.w, cy * self.h
        xs, ys = self._xy()
        rx, ry = rx or r, ry or r
        d = np.sqrt(((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2)
        mk = np.clip((1 - d) * min(rx, ry) + .5, 0, 1)
        return self.paint(mk, color, rough, hgt, alpha)

    def ring(self, cx, cy, r0, r1, color=None, rough=None, hgt=None, alpha=None, frac=True):
        if frac:
            cx, cy = cx * self.w, cy * self.h
        xs, ys = self._xy()
        d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
        mk = np.clip(np.minimum(d - r0, r1 - d) + .5, 0, 1)
        return self.paint(mk, color, rough, hgt, alpha)

    def poly(self, pts, color=None, rough=None, hgt=None, alpha=None, frac=True):
        if frac:
            pts = [(x * self.w, y * self.h) for x, y in pts]
        mk = pc.poly_mask(self.h, self.w, pts)
        return self.paint(mk, color, rough, hgt, alpha)

    def line(self, x0, y0, x1, y1, width, color=None, rough=None, hgt=None, alpha=None, frac=True):
        if frac:
            x0, x1, y0, y1 = x0 * self.w, x1 * self.w, y0 * self.h, y1 * self.h
        xs, ys = self._xy()
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy + 1e-9
        t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / L2, 0, 1)
        d = np.sqrt((xs - x0 - t * dx) ** 2 + (ys - y0 - t * dy) ** 2)
        mk = np.clip(width / 2 - d + .5, 0, 1)
        return self.paint(mk, color, rough, hgt, alpha)

    def noise(self, amount=.08, cells=6, seed=1, grime=0.0):
        """Multiply brightness by fbm (and optional dark grime blotches)."""
        rng = np.random.default_rng(seed)
        n = max(self.w, self.h)
        f = fbm(n, cells, rng, 4)[:self.h, :self.w]
        k = 1 - amount / 2 + amount * f
        if grime:
            k *= 1 - grime * _sm(fbm(n, 4, rng, 4)[:self.h, :self.w], .55, .85)
        self.img[...] = self.img * k[..., None]
        self.hgt[...] += (f - .5) * amount
        return self

    def specks(self, count, colors, rmin=.6, rmax=1.6, seed=1, box=(0, 0, 1, 1)):
        rng = np.random.default_rng(seed)
        for i in range(count):
            cx = (box[0] + (box[2] - box[0]) * rng.random()) * self.w
            cy = (box[1] + (box[3] - box[1]) * rng.random()) * self.h
            self.disc(cx, cy, rmin + (rmax - rmin) * rng.random(), colors[i % len(colors)], frac=False)
        return self


class Atlas:
    def __init__(self, name, W=512, H=512, bg=(.5, .5, .5), rough=.6):
        self.name, self.W, self.H = name, W, H
        self.img = np.ones((H, W, 3)) * np.array(bg)
        self.rough = np.full((H, W), rough)
        self.hgt = np.zeros((H, W))
        self.alpha = np.ones((H, W))
        self.cx = self.cy = self.row = 0

    def region(self, w, h):
        if self.cx + w > self.W:
            self.cx, self.cy, self.row = 0, self.cy + self.row, 0
        assert self.cy + h <= self.H, f"atlas {self.name} full"
        r = Region(self, self.cx, self.cy, w, h)
        self.cx += w
        self.row = max(self.row, h)
        return r

    def usage(self):
        return (self.cy + self.row) * self.W / (self.W * self.H)

    def material(self, normal=.4, metallic=0.0, mask=False, **kw):
        return tex_mat(self.name, self.img, self.rough, self.hgt, normal, metallic,
                       mask=self.alpha if mask else None, **kw)


# ---------------------------------------------------------------- mesh builder

_ORIENT = {"Z": Euler((0, 0, 0)), "X": Euler((0, PI / 2, 0)), "Y": Euler((-PI / 2, 0, 0)),
           "-Y": Euler((PI / 2, 0, 0)), "-X": Euler((0, -PI / 2, 0)), "-Z": Euler((PI, 0, 0))}

# box face corners (BL, BR, TR, TL as seen from outside) in unit-cube signs
_BOXF = {
    "ny": [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)],
    "py": [(1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)],
    "px": [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],
    "nx": [(-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)],
    "pz": [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
    "nz": [(-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)],
}
_FDIM = {"ny": (0, 2), "py": (0, 2), "px": (1, 2), "nx": (1, 2), "pz": (0, 1), "nz": (0, 1)}


def _pick(d, key):
    if isinstance(d, dict):
        return d.get(key, d.get("*"))
    return d


def _quv(uv, w, h, off=(0, 0)):
    if uv is None:
        uv = .1
    if isinstance(uv, (int, float)):
        u0, v0 = off
        return [(u0, v0), (u0 + w / uv, v0), (u0 + w / uv, v0 + h / uv), (u0, v0 + h / uv)]
    if hasattr(uv, "uv"):
        uv = uv.uv
    u0, v0, u1, v1 = uv
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


class MB:
    """Accumulate geometry per material, emit one mesh per material. Coordinates in the target parent's space."""

    def __init__(self):
        self.g = {}
        self.M = [Matrix.Identity(4)]

    @contextmanager
    def at(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        T = Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
        if scale != 1.0:
            T = T @ (Matrix.Diagonal((*scale, 1)) if isinstance(scale, (tuple, list)) else Matrix.Scale(scale, 4))
        self.M.append(self.M[-1] @ T)
        try:
            yield self
        finally:
            self.M.pop()

    def add(self, mat, verts, faces, fuvs, smooth=False):
        V, F, U, S = self.g.setdefault(mat, ([], [], [], []))
        b = len(V)
        Mx = self.M[-1]
        V += [tuple(Mx @ Vector(v)) for v in verts]
        for f, uv in zip(faces, fuvs):
            F.append([b + i for i in f])
            U.append(uv)
            S.append(smooth)

    def box(self, mat, c, s, rot=(0, 0, 0), uv=None, skip=(), taper=None):
        """Box centred at c, size s. mat/uv may be dicts per face ('ny','py','px','nx','pz','nz','*').
        taper=(tx, ty): top face scaled (pyramidal frustum)."""
        with self.at(c, rot):
            hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
            for f, cs in _BOXF.items():
                if f in skip:
                    continue
                vs = []
                for sx, sy, sz in cs:
                    k = taper if (taper and sz > 0) else (1, 1)
                    vs.append((sx * hx * k[0], sy * hy * k[1], sz * hz))
                a, b = _FDIM[f]
                self.add(_pick(mat, f), vs, [[0, 1, 2, 3]], [_quv(_pick(uv, f), s[a], s[b])])

    def cyl(self, mat, c, r, h, axis="Z", n=12, uv=None, cap=None, caps=(True, True), r2=None, rot=None,
            smooth=True, a0=0.0, rep=None):
        """Cylinder / frustum along axis centred at c. uv = side (region→wraps; float→metres). cap = cap uv."""
        r2 = r if r2 is None else r2
        R = rot if rot is not None else _ORIENT[axis]
        with self.at(c, R):
            bot = [(r * math.cos(a0 + 2 * PI * i / n), r * math.sin(a0 + 2 * PI * i / n), -h / 2) for i in range(n)]
            top = [(r2 * math.cos(a0 + 2 * PI * i / n), r2 * math.sin(a0 + 2 * PI * i / n), h / 2) for i in range(n)]
            circ = 2 * PI * max(r, r2)
            for i in range(n):
                j = (i + 1) % n
                if uv is None or isinstance(uv, (int, float)):
                    s = uv or .1
                    q = [(i / n * circ / s, 0), ((i + 1) / n * circ / s, 0), ((i + 1) / n * circ / s, h / s),
                         (i / n * circ / s, h / s)]
                else:
                    u0, v0, u1, v1 = uv.uv if hasattr(uv, "uv") else uv
                    f0, f1 = i / n, (i + 1) / n
                    if rep:                                   # region repeated `rep` times around (n % rep == 0)
                        f0 = (i * rep / n) % 1.0
                        f1 = f0 + rep / n
                    q = [(u0 + (u1 - u0) * f0, v0), (u0 + (u1 - u0) * f1, v0),
                         (u0 + (u1 - u0) * f1, v1), (u0 + (u1 - u0) * f0, v1)]
                self.add(_pick(mat, "side"), [bot[i], bot[j], top[j], top[i]], [[0, 1, 2, 3]], [q], smooth)
            cu = cap if cap is not None else uv
            for k, (ring, rr) in enumerate(((bot, r), (top, r2))):
                if not caps[k] or rr <= 1e-6:
                    continue
                if cu is None or isinstance(cu, (int, float)):
                    s = cu or .1
                    q = [(p[0] / s, p[1] / s) for p in ring]
                else:
                    u0, v0, u1, v1 = cu.uv if hasattr(cu, "uv") else cu
                    q = [(u0 + (u1 - u0) * (.5 + .5 * p[0] / rr), v0 + (v1 - v0) * (.5 + .5 * p[1] / rr)) for p in ring]
                idx = list(range(n))
                if k == 0:
                    idx = idx[::-1]
                    q = q[::-1]
                self.add(_pick(mat, "cap"), ring, [idx], [q])

    def lathe(self, mat, prof, c=(0, 0, 0), axis="Z", n=16, uv=None, smooth=True, caps=(False, False), rot=None):
        """Revolve [(r, z)] around local Z then orient to axis. uv region: u around, v along the profile."""
        R = rot if rot is not None else _ORIENT[axis]
        with self.at(c, R):
            L = [0.0]
            for a, b in zip(prof, prof[1:]):
                L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
            tot = L[-1] or 1
            rmax = max(p[0] for p in prof) or .01
            rings = [[(r * math.cos(2 * PI * i / n), r * math.sin(2 * PI * i / n), z) for i in range(n)] for r, z in prof]
            for j in range(len(prof) - 1):
                for i in range(n):
                    k = (i + 1) % n
                    if uv is None or isinstance(uv, (int, float)):
                        s = uv or .1
                        cu = 2 * PI * rmax / s
                        q = [(i / n * cu, L[j] / s), ((i + 1) / n * cu, L[j] / s), ((i + 1) / n * cu, L[j + 1] / s),
                             (i / n * cu, L[j + 1] / s)]
                    else:
                        u0, v0, u1, v1 = uv.uv if hasattr(uv, "uv") else uv
                        q = [(u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * L[j] / tot),
                             (u0 + (u1 - u0) * (i + 1) / n, v0 + (v1 - v0) * L[j] / tot),
                             (u0 + (u1 - u0) * (i + 1) / n, v0 + (v1 - v0) * L[j + 1] / tot),
                             (u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * L[j + 1] / tot)]
                    a, b = rings[j], rings[j + 1]
                    if prof[j][0] < 1e-6:
                        self.add(mat, [a[i], b[k], b[i]], [[0, 1, 2]], [[q[0], q[2], q[3]]], smooth)
                    elif prof[j + 1][0] < 1e-6:
                        self.add(mat, [a[i], a[k], b[i]], [[0, 1, 2]], [[q[0], q[1], q[3]]], smooth)
                    else:
                        self.add(mat, [a[i], a[k], b[k], b[i]], [[0, 1, 2, 3]], [q], smooth)
            for k, j in ((0, 0), (1, len(prof) - 1)):
                if caps[k] and prof[j][0] > 1e-6:
                    ring = rings[j]
                    rr = prof[j][0]
                    if uv is None or isinstance(uv, (int, float)):
                        s = uv or .1
                        q = [(p[0] / s, p[1] / s) for p in ring]
                    else:
                        u0, v0, u1, v1 = uv.uv if hasattr(uv, "uv") else uv
                        q = [(u0 + (u1 - u0) * (.5 + .5 * p[0] / rr), v0 + (v1 - v0) * (.5 + .5 * p[1] / rr)) for p in ring]
                    idx = list(range(n))
                    if k == 0:
                        idx, q = idx[::-1], q[::-1]
                    self.add(mat, ring, [idx], [q])

    def sweep(self, mat, pts, r, sides=6, uv=None, caps=True, smooth=True):
        """Tube along a polyline (local coordinates). r float or (rx, ry) or callable(t)."""
        P, T, N, B = w._frames(pts)
        L = len(P)
        acc = [0.0]
        for i in range(1, L):
            acc.append(acc[-1] + (P[i] - P[i - 1]).length)
        rings = []
        for i in range(L):
            rr = r(i / (L - 1)) if callable(r) else r
            rx, ry = (rr, rr) if not isinstance(rr, (tuple, list)) else rr
            rings.append([P[i] + N[i] * math.cos(2 * PI * k / sides) * rx + B[i] * math.sin(2 * PI * k / sides) * ry
                          for k in range(sides)])
        circ = 2 * PI * (r if isinstance(r, (int, float)) else .003)
        for i in range(L - 1):
            for k in range(sides):
                q2 = (k + 1) % sides
                if uv is None or isinstance(uv, (int, float)):
                    s = uv or .05
                    q = [(k / sides * circ / s, acc[i] / s), ((k + 1) / sides * circ / s, acc[i] / s),
                         ((k + 1) / sides * circ / s, acc[i + 1] / s), (k / sides * circ / s, acc[i + 1] / s)]
                else:
                    u0, v0, u1, v1 = uv.uv if hasattr(uv, "uv") else uv
                    t0, t1 = acc[i] / acc[-1], acc[i + 1] / acc[-1]
                    q = [(u0 + (u1 - u0) * k / sides, v0 + (v1 - v0) * t0), (u0 + (u1 - u0) * (k + 1) / sides, v0 + (v1 - v0) * t0),
                         (u0 + (u1 - u0) * (k + 1) / sides, v0 + (v1 - v0) * t1), (u0 + (u1 - u0) * k / sides, v0 + (v1 - v0) * t1)]
                a, b = rings[i], rings[i + 1]
                self.add(mat, [tuple(a[k]), tuple(a[q2]), tuple(b[q2]), tuple(b[k])], [[0, 1, 2, 3]], [q], smooth)
        if caps:
            for ring, rev in ((rings[0], True), (rings[-1], False)):
                idx = list(range(sides))
                if rev:
                    idx = idx[::-1]
                self.add(mat, [tuple(p) for p in ring], [idx], [[(0, 0)] * sides])

    def quad(self, mat, pts, uv=None):
        """Quad from 4 points (BL, BR, TR, TL as seen from the front side)."""
        P = [Vector(p) for p in pts]
        self.add(mat, [tuple(p) for p in P], [[0, 1, 2, 3]], [_quv(uv, (P[1] - P[0]).length, (P[3] - P[0]).length)])

    def fquad(self, mat, c, wdt, hgt, facing="-Y", uv=None, rot=0.0, both=False):
        """Quad centred at c facing an axis; local right/up like a box face (see _BOXF)."""
        right, up = {"-Y": ((1, 0, 0), (0, 0, 1)), "Y": ((-1, 0, 0), (0, 0, 1)), "X": ((0, 1, 0), (0, 0, 1)),
                     "-X": ((0, -1, 0), (0, 0, 1)), "Z": ((1, 0, 0), (0, 1, 0)), "-Z": ((1, 0, 0), (0, -1, 0))}[facing]
        R, U = Vector(right), Vector(up)
        if rot:
            cr, sr = math.cos(rot), math.sin(rot)
            R, U = R * cr + U * sr, U * cr - R * sr
        C = Vector(c)
        pts = [C - R * wdt / 2 - U * hgt / 2, C + R * wdt / 2 - U * hgt / 2, C + R * wdt / 2 + U * hgt / 2,
               C - R * wdt / 2 + U * hgt / 2]
        self.quad(mat, pts, uv)
        if both:
            self.quad(mat, [pts[1], pts[0], pts[3], pts[2]], uv)

    def disk(self, mat, c, r, axis="-Y", n=16, uv=None, rot=0.0):
        R = _ORIENT[{"-Y": "-Y", "Y": "Y", "Z": "Z", "-Z": "-Z", "X": "X", "-X": "-X"}[axis]]
        with self.at(c, R):
            ring = [(r * math.cos(rot + 2 * PI * i / n), r * math.sin(rot + 2 * PI * i / n), 0) for i in range(n)]
            if uv is None or isinstance(uv, (int, float)):
                s = uv or .1
                q = [(p[0] / s, p[1] / s) for p in ring]
            else:
                u0, v0, u1, v1 = uv.uv if hasattr(uv, "uv") else uv
                q = [(u0 + (u1 - u0) * (.5 + .5 * math.cos(2 * PI * i / n)), v0 + (v1 - v0) * (.5 + .5 * math.sin(2 * PI * i / n)))
                     for i in range(n)]
            self.add(mat, ring, [list(range(n))], [q])

    def prism(self, mat, outline, z0, z1, uv=None, cap_uv=None, caps=(True, True), smooth=False):
        """Extrude a CCW 2D outline (x, y) between z0 and z1 (local). cap_uv region maps the outline bbox."""
        n = len(outline)
        xs = [p[0] for p in outline]
        ys = [p[1] for p in outline]
        bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
        per = [0.0]
        for i in range(n):
            a, b = outline[i], outline[(i + 1) % n]
            per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        s = uv if isinstance(uv, (int, float)) else .1
        for i in range(n):
            j = (i + 1) % n
            a, b = outline[i], outline[j]
            q = [(per[i] / s, z0 / s), (per[i + 1] / s, z0 / s), (per[i + 1] / s, z1 / s), (per[i] / s, z1 / s)]
            if uv is not None and not isinstance(uv, (int, float)):
                u0, v0, u1, v1 = uv.uv if hasattr(uv, "uv") else uv
                q = [(u0 + (u1 - u0) * per[i] / per[-1], v0), (u0 + (u1 - u0) * per[i + 1] / per[-1], v0),
                     (u0 + (u1 - u0) * per[i + 1] / per[-1], v1), (u0 + (u1 - u0) * per[i] / per[-1], v1)]
            self.add(_pick(mat, "side"), [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
                     [[0, 1, 2, 3]], [q], smooth)
        cu = cap_uv if cap_uv is not None else uv
        for k, z in ((0, z0), (1, z1)):
            if not caps[k]:
                continue
            if cu is None or isinstance(cu, (int, float)):
                sc = cu or .1
                q = [(p[0] / sc, p[1] / sc) for p in outline]
            else:
                u0, v0, u1, v1 = cu.uv if hasattr(cu, "uv") else cu
                q = [(u0 + (u1 - u0) * (p[0] - bx0) / (bx1 - bx0), v0 + (v1 - v0) * (p[1] - by0) / (by1 - by0)) for p in outline]
            idx = list(range(n))
            if k == 0:
                idx, q = idx[::-1], q[::-1]
            self.add(_pick(mat, "cap" if k else "bot"), [(p[0], p[1], z) for p in outline], [idx], [q])

    def build(self, name, parent=None):
        out = []
        for mat, (V, F, U, S) in self.g.items():
            o = pc.mesh(f"{name}", V, F, mat, None, loop_uvs=U, weld=False)
            for p, s in zip(o.data.polygons, S):
                p.use_smooth = s
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
            bm.to_mesh(o.data); bm.free()
            if parent:
                o.parent = parent
            out.append(o)
        self.g = {}
        return out


def tris_mb(objs):
    t = 0
    for o in objs:
        o.data.calc_loop_triangles()
        t += len(o.data.loop_triangles)
    return t


# ---------------------------------------------------------------- shapes

def rrect(w_, h_, r, seg=4, cx=0.0, cy=0.0):
    return w.rrect(w_, h_, r, seg, cx, cy)


def rbox(name, c, size, r, mat, parent=None, axis="Y", seg=4, bev=.002, uv=.1, smooth=False):
    """Box with rounded edges along `axis` (rounded-rect outline extruded), centred at c."""
    sx, sy, sz = size
    cx, cy, cz = c
    if axis == "Y":
        pts = rrect(sx, sz, r, seg, cx, cz)
        return w.extrude(name, pts, "Y", cy - sy / 2, cy + sy / 2, mat, parent, bev, uv, smooth)
    if axis == "Z":
        pts = rrect(sx, sy, r, seg, cx, cy)
        return w.extrude(name, pts, "Z", cz - sz / 2, cz + sz / 2, mat, parent, bev, uv, smooth)
    pts = rrect(sy, sz, r, seg, cy, cz)
    return w.extrude(name, pts, "X", cx - sx / 2, cx + sx / 2, mat, parent, bev, uv, smooth)


def knurl(n, r0, r1):
    """Star outline (ridged knob) with 2n points."""
    return [((r1 if i % 2 == 0 else r0) * math.cos(PI * i / n), (r1 if i % 2 == 0 else r0) * math.sin(PI * i / n))
            for i in range(2 * n)]


@contextmanager
def group(M=None, parent=None):
    """Objects created inside are transformed by M (world) then parented (keep transform) to `parent`."""
    col = pc.Collect()
    with col:
        yield col
    objs = col.objs
    if M is not None or parent is not None:
        pc.xform(objs, M if M is not None else Matrix(), parent)


def TR(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    T = Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    if scale != 1.0:
        T = T @ Matrix.Scale(scale, 4)
    return T


# ---------------------------------------------------------------- checks / renders

STOCK_LIM = {  # display: (Hmin, Hmax, Dmax, Wmin, Wmax)
    "shelf": (0, .34, .26, .10, .45), "back": (0, .34, .18, .10, .40), "top": (.35, .85, .30, .25, .60),
    "counter": (0, .55, .50, .15, .60), "floor": (0, .95, .55, .35, .70)}


def _tex_sets(roots):
    imgs, mats = set(), set()
    for r in roots:
        for o in r.children_recursive:
            if o.type == "MESH":
                for mm in o.data.materials:
                    if not mm:
                        continue
                    ims = {nd.image.name for nd in mm.node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image}
                    if ims:
                        mats.add(mm.name)
                        imgs |= {i.split("_albedo")[0].split("_rough")[0].split("_normal")[0] for i in ims}
    return mats, imgs


def check(kit, prefix, manifest, roots, stock):
    probs = []
    for v in manifest["variants"]:
        W, H, D = v["size"]
        t = v["tris"]
        if stock:
            big = any(d in ("top", "floor") for d in v["display"]) or v.get("large")
            lim = 1500 if big else 800
            if t > lim:
                probs.append(f"{v['node']} tris {t} > {lim}")
            for d in v["display"]:
                h0, h1, dm, w0, w1 = STOCK_LIM[d]
                if not (h0 <= H <= h1 and D <= dm and w0 - .01 <= W <= w1):
                    probs.append(f"{v['node']} {d} limit: W {W} H {H} D {D}")
        else:
            lim = 40000 if v["role"] == "hero" else 12000
            if t > lim:
                probs.append(f"{v['node']} tris {t} > {lim}")
            if "shelf" in v["display"] and (H > .36 or D > .36):
                probs.append(f"{v['node']} shelf limit: H {H} D {D}")
        root = bpy.data.objects[v["node"]]
        lo, hi = m.bounds(root)
        rl = root.location
        off = ((lo[0] + hi[0]) / 2 - rl.x, (lo[1] + hi[1]) / 2 - rl.y, lo[2] - rl.z)
        if abs(off[2]) > .002:
            probs.append(f"{v['node']} bottom not at z=0 ({off[2]:+.4f})")
        if abs(off[0]) > .03 or abs(off[1]) > .03:
            probs.append(f"{v['node']} footprint off-centre {off[0]:+.3f},{off[1]:+.3f}")
        for o in root.children_recursive:
            if o.type == "MESH":
                if not o.data.materials:
                    probs.append(f"{v['node']} mesh {o.name} without material")
                for mm in o.data.materials:
                    if mm and not mm.name.startswith(prefix):
                        probs.append(f"{v['node']} material '{mm.name}' lacks prefix")
        print(f"CHECK {v['node']:<36} {v['role']:<5} size={v['size']} tris={t} off=({off[0]:+.3f},{off[1]:+.3f},{off[2]:+.4f})"
              f" display={v['display']} tints={v.get('tints', [])}", flush=True)
    mats, imgs = _tex_sets(roots)
    print(f"CHECK textured materials={len(mats)} texture sets={len(imgs)}: {sorted(imgs)}", flush=True)
    lim = 1.5 * 1024 * 1024 if stock else 6 * 1024 * 1024
    if manifest["bytes"] > lim:
        probs.append(f"GLB {manifest['bytes']} > {lim}")
    if stock and len(imgs) > 6:
        probs.append(f"texture sets {len(imgs)} > 6")
    for p in probs:
        print("PROBLEM", p, flush=True)
    print(f"CHECK_DONE {kit} bytes={manifest['bytes']} problems={len(probs)}", flush=True)
    return probs


def _load_rgb(path):
    im = bpy.data.images.load(str(path))
    W, H = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, im.channels)
    bpy.data.images.remove(im)
    return np.flipud(px)[..., :3]


def vs_ref(kit, shop, pairs, dirs=None, cell_px=362, samples=20, cols=2):
    """pairs = [(cell_no 1..12, root_name)]. Writes previews/<kit>__vs_ref.png: [reference cell | render] tiles."""
    s = pc.studio(samples)
    ref = _load_rgb(REFS / shop / "prop-reference-sheet.png")
    RH, RW = ref.shape[:2]
    cw, ch = RW / 4, RH / 3
    tmp = PREV / "_tmp"
    tmp.mkdir(exist_ok=True)
    tops = [o for o in s.objects if o.parent is None and o.type == "EMPTY"]
    tiles = []
    for cell, rn in pairs:
        r_, c_ = divmod(cell - 1, 4)
        crop = ref[int(r_ * ch):int(r_ * ch) + cell_px, int(c_ * cw):int(c_ * cw) + cell_px]
        if crop.shape[0] < cell_px or crop.shape[1] < cell_px:
            pad = np.ones((cell_px, cell_px, 3), np.float32) * crop.mean((0, 1))
            pad[:crop.shape[0], :crop.shape[1]] = crop
            crop = pad
        for t in tops:
            hide = t.name != rn
            for o in [t, *t.children_recursive]:
                o.hide_render = hide
        dv = (dirs or {}).get(rn, (.25, -1.0, .32))
        look, cam = pc.frame_root(rn, dv, 50, 1.02)
        p = tmp / f"{kit}_vs_{rn.split('.')[-1]}.png"
        pc.shot(p, look, cam, 50, (cell_px, cell_px), samples)
        tiles.append((crop, _load_rgb(p)))
    for t in tops:
        for o in [t, *t.children_recursive]:
            o.hide_render = False
    gap, pad = 6, 14
    tw = cell_px * 2 + gap
    rows = math.ceil(len(tiles) / cols)
    Wd = cols * tw + (cols + 1) * pad
    Hd = rows * cell_px + (rows + 1) * pad
    out = np.ones((Hd, Wd, 4), np.float32)
    out[..., :3] = .18
    for i, (a, b) in enumerate(tiles):
        r_, c_ = divmod(i, cols)
        y0 = pad + r_ * (cell_px + pad)
        x0 = pad + c_ * (tw + pad)
        out[y0:y0 + cell_px, x0:x0 + cell_px, :3] = a
        out[y0:y0 + cell_px, x0 + cell_px + gap:x0 + 2 * cell_px + gap, :3] = b
    img = bpy.data.images.new(f"{kit}_vs_ref", Wd, Hd, alpha=False)
    img.pixels.foreach_set(np.flipud(out).ravel())
    img.filepath_raw = str(PREV / f"{kit}__vs_ref.png")
    img.file_format = "PNG"
    img.save()
    print("VS_REF", img.filepath_raw, flush=True)


def run(kit, K, prefix, specs, shop, stock=False, before_finalize=None, meta=None, poses=(), dirs=None):
    """specs: [(variant, builder, role, label, display, clips[(action, trigger, label)], cell)]."""
    roots, man = [], {}
    for sp in specs:
        v, fn, role, label, disp, clips, cell = sp[:7]
        rt = fn()
        roots.append(rt)
        e = {"label": label, "role": role, "display": disp, "ref_cell": cell}
        if len(sp) > 7:
            e.update(sp[7])
        if clips:
            e["clips"] = [{"name": f"{K}.{v}:{a}", "trigger": t, "label": lb} for a, t, lb in clips]
        man[rt.name] = e
    if before_finalize:
        before_finalize()
    for rt in roots:
        pc.finalize(rt)
    bpy.context.scene.frame_set(1)
    for rt in roots:
        man[rt.name]["tris"] = pc.tris(rt)
        tints = sorted({mm.name for o in rt.children_recursive if o.type == "MESH" for mm in o.data.materials
                        if mm and mm.name.endswith(" tint")})
        if stock:
            man[rt.name]["tints"] = tints
    snap = pc.snapshot_parts()
    manifest, step, cols = m.export(kit, roots, man, meta=meta)
    pc.restore_parts(snap)
    bpy.context.scene.frame_set(1)
    check(kit, prefix, manifest, roots, stock)
    for v in manifest["variants"]:
        print(f"VAR {v['node']:<36} {v['role']:<5} tris={v['tris']:>6} size={v['size']} "
              f"clips={[c['name'] + '/' + c['trigger'] if isinstance(c, dict) else c for c in v['clips']]}", flush=True)
    a = args()
    if "norender" in a:
        return manifest
    vs_ref(kit, shop, [(sp[6], rt.name) for sp, rt in zip(specs, roots)], dirs, samples=16 if stock else 20)
    if "nocloseup" not in a:
        heroes = [rt.name for rt, sp in zip(roots, specs) if sp[2] == "hero"]
        if heroes:
            pc.closeups(kit, heroes, res=(900, 720), samples=24, lens=60, margin=1.0)
        for v, frame, suffix in poses:
            pc.set_frame_pose(frame)
            pc.closeups(kit, [f"{K}.{v}"], res=(720, 576), samples=20, lens=60, margin=1.0, suffix=suffix)
            bpy.context.scene.frame_set(1)
    if "nopreview" not in a:
        fl = bpy.data.objects.get("check floor")
        if fl:
            bpy.data.objects.remove(fl)
        bpy.context.scene.frame_set(1)
        m.preview(kit, step, cols, res=(1400, 900), samples=16)
    return manifest
