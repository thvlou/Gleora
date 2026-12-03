"""Shared helpers for the UI / GRAPHIC / TYPE background-stock kits (stock_ui, stock_graphic, stock_type).

Built on market_core (imported, never modified). See STOCK.md.

- Low-poly mesh builder (bmesh): every module accumulates ONE mesh per material, so a module that the runtime
  instances 20-80 times costs only a few draw calls. Primitives: box (face skipping + per-face atlas UVs),
  cylinder / frustum (12-16 sides, optional caps, wrap or disc UVs), open tray, prism, tube along points,
  torus with wrap UVs, mound (heap of parts) and crumpled lump.
- Every module is re-centred on finish: origin = bottom centre (x, y centred, min z = 0).
- Materials: market_core.pbr (all maps re-saved as JPEG for small GLBs), flat colours, and one numpy-drawn
  print atlas per kit (meter scales, numbers, page edges, mirrored single type glyphs; no words, no brands).
- Kit.export(): manifest (role prop, Korean label, display), budget / size / shelf-slot checks, GLB, preview,
  and an optional per-module check sheet (`-- --sheet=<dir>`).
Extra texture presets are registered under an `ugt_` prefix (registration only, existing presets untouched).
"""
import sys, math, random
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402  (text rasteriser only, read-only use)

# ---------------------------------------------------------------- presets (ugt_ prefix)


def _reg(fn):
    m.PRESETS.setdefault("ugt_" + fn.__name__, fn)
    return fn


@_reg
def clean_paper(n, rng, color=(.92, .91, .87)):
    fib = m.fbm(n, 40, rng, 3, sx=4, sy=.5)
    mot = m.fbm(n, 4, rng, 4)
    alb = m._col(color) * (.96 + .07 * fib[..., None]) * (1 - .05 * mot[..., None])
    return alb, .86 + .08 * fib, fib * .3 + mot * .1


@_reg
def kraft(n, rng, color=(.56, .42, .27)):
    fib = m.fbm(n, 30, rng, 3, sx=4, sy=.6)
    fl = m._smooth(m.fbm(n, 90, rng, 2), .79, .85)
    mot = m.fbm(n, 3, rng, 4)
    crease = m._cracks(n, rng, 3, .003)
    alb = m._col(color) * (.92 + .12 * fib[..., None]) * (1 - .1 * mot[..., None]) * (1 - .15 * fl[..., None])
    alb *= (1 - .08 * crease[..., None])
    return alb, .82 + .1 * fib, fib * .35 - crease * .4


@_reg
def brushed(n, rng, color=(.62, .62, .60)):
    streak = m.fbm(n, 60, rng, 3, sx=.08, sy=6)
    grime = m._smooth(m.fbm(n, 3, rng, 4), .55, .9)
    sc = m._scratches(n, rng, 25)
    alb = m._col(color) * (.88 + .18 * streak[..., None]) * (1 - .22 * grime[..., None])
    return alb, .3 + .12 * streak + .2 * grime + .1 * sc, streak * .15 - sc * .1


@_reg
def pine(n, rng, color=(.74, .60, .42)):
    """Plain pine boards: calm grain along texture X, a few small knots, light grime."""
    grain = m.fbm(n, 4, rng, 5, sx=.12, sy=6)
    fine = m.fbm(n, 40, rng, 2, sx=.08, sy=4)
    rings = np.sin(grain * 18 + fine * 2) * .5 + .5
    knots = m._smooth(m.fbm(n, 24, rng, 3), .74, .77)
    alb = m._col(color) * (.88 + .12 * rings[..., None]) * (.95 + .08 * fine[..., None])
    alb *= (1 - .22 * knots[..., None]) * (1 - .1 * m._smooth(m.fbm(n, 3, rng, 4), .55, .85)[..., None])
    return alb, .72 + .1 * rings, rings * .3 + fine * .2 - knots * .3


@_reg
def enamel_steel(n, rng, color=(.42, .46, .44)):
    """Satin painted sheet steel: slight mottling, small chips to dark steel, soft grime."""
    paint = m._col(color) * (.9 + .14 * m.fbm(n, 8, rng, 4)[..., None])
    chip = m._smooth(m.fbm(n, 34, rng, 4), .69, .72) * m._smooth(m.fbm(n, 3, rng, 3), .5, .68)
    grime = m._smooth(m.fbm(n, 3, rng, 4), .5, .9)
    sc = m._scratches(n, rng, 30)
    alb = m._mix(paint, m._col((.13, .13, .13)), chip) * (1 - .18 * grime[..., None]) * (1 - .12 * sc[..., None])
    return alb, .42 + .3 * chip + .15 * grime, (1 - chip) * .3 - sc * .05


# ---------------------------------------------------------------- materials

def _resave_jpeg(img, quality=86):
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
    bpy.data.images.remove(img)
    return new


def jpeg_all(mm):
    for nd in mm.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.file_format == "PNG":
            nd.image = _resave_jpeg(nd.image)


# ---------------------------------------------------------------- 2D drawing on atlas regions (y down, px)

def _grid(img):
    h, w = img.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    return xs + .5, ys + .5


def blend(img, a, color):
    a = np.clip(a, 0, 1)[..., None]
    img[:] = img * (1 - a) + np.asarray(color, dtype=np.float64) * a


def rect(img, x0, y0, x1, y1, color, alpha=1.0):
    xs, ys = _grid(img)
    a = np.clip(np.minimum.reduce([xs - x0 + .5, x1 - xs + .5, ys - y0 + .5, y1 - ys + .5]), 0, 1) * alpha
    blend(img, a, color)


def disc(img, cx, cy, r, color, alpha=1.0):
    xs, ys = _grid(img)
    d = np.hypot(xs - cx, ys - cy)
    blend(img, np.clip(r - d + .5, 0, 1) * alpha, color)


def ring(img, cx, cy, r0, r1, color, alpha=1.0):
    xs, ys = _grid(img)
    d = np.hypot(xs - cx, ys - cy)
    blend(img, np.clip(np.minimum(d - r0 + .5, r1 - d + .5), 0, 1) * alpha, color)


def seg(img, x0, y0, x1, y1, width, color, alpha=1.0):
    xs, ys = _grid(img)
    dx, dy = x1 - x0, y1 - y0
    L2 = max(dx * dx + dy * dy, 1e-9)
    t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / L2, 0, 1)
    d = np.hypot(xs - (x0 + t * dx), ys - (y0 + t * dy))
    blend(img, np.clip(width / 2 - d + .5, 0, 1) * alpha, color)


def grime(img, rng, amount=.12, cells=6):
    h, w = img.shape[:2]
    n = max(h, w)
    g = m.fbm(n, cells, rng, 4)[:h, :w]
    img *= (1 - amount * g)[..., None]


def text(img, s, x, y, px, color, align="center", font="bold", mirror=False, alpha=1.0):
    """Digits / single glyphs only (STOCK.md: no words). (x, y) = baseline anchor."""
    return pc.put_text(img, s, x, y, px, color, fkey=font, align=align, alpha=alpha, mirror=mirror)


def glyph(img, ch, px, color, font="bold", mirror=True, alpha=1.0):
    """One glyph centred by its ink box in img (mirrored like real type)."""
    msk, base = pc.text_mask(ch, px, font, mirror=mirror)
    ys, xs = np.nonzero(msk > .2)
    if not len(xs):
        return
    msk = msk[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = img.shape[:2]
    mh, mw = msk.shape
    if mh > h or mw > w:
        k = min(h / mh, w / mw)
        return glyph(img, ch, px * k * .95, color, font, mirror, alpha)
    y0, x0 = (h - mh) // 2, (w - mw) // 2
    sl = img[y0:y0 + mh, x0:x0 + mw]
    a = msk[..., None] * alpha
    sl[:] = sl * (1 - a) + np.asarray(color) * a


class Atlas:
    """One print texture per kit; regions packed in rows. region() → (pixel view, uv rect u0 v0 u1 v1)."""

    def __init__(self, name, n=512, bg=(.5, .5, .5)):
        self.name, self.n = name, n
        self.img = np.ones((n, n, 3)) * np.asarray(bg)
        self.x = self.y = self.rowh = 0
        self.mat = None

    def region(self, w, h, pad=2):
        if self.x + w > self.n:
            self.x, self.y, self.rowh = 0, self.y + self.rowh + pad, 0
        x0, y0 = self.x, self.y
        assert y0 + h <= self.n, f"atlas {self.name} full"
        self.x += w + pad
        self.rowh = max(self.rowh, h)
        n = self.n
        uv = ((x0 + .5) / n, 1 - (y0 + h - .5) / n, (x0 + w - .5) / n, 1 - (y0 + .5) / n)
        return self.img[y0:y0 + h, x0:x0 + w], uv

    def material(self, rough=.7):
        self.mat = m.image_mat(self.name, np.clip(self.img, 0, 1), rough)
        return self.mat


def sub_uv(uv, i, n, j=0, rows=1):
    u0, v0, u1, v1 = uv
    du, dv = (u1 - u0) / n, (v1 - v0) / rows
    return (u0 + i * du, v1 - (j + 1) * dv, u0 + (i + 1) * du, v1 - j * dv)


# ---------------------------------------------------------------- mesh builder

def T(loc=(0, 0, 0), rot=(0, 0, 0), M=None):
    t = Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    return (M @ t) if M is not None else t


def _rect_uv(uv):
    u0, v0, u1, v1 = uv
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


class Part:
    """All geometry of one module that uses one material."""

    def __init__(self, mat, uv=.15):
        self.mat, self.uvs = mat, uv
        self.bm = bmesh.new()
        self.uvl = self.bm.loops.layers.uv.new("UVMap")
        self.xl = self.bm.faces.layers.int.new("xuv")

    # -- low level
    def face(self, pts, uvs=None, smooth=False):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.smooth = smooth
        if uvs is not None:
            for l, uv in zip(f.loops, uvs):
                l[self.uvl].uv = uv
            f[self.xl] = 1
        return f

    def faces_shared(self, pts, polys, smooth=False, uvs=None):
        """pts: list of world points, polys: index tuples. uvs: optional {poly_i: [uv per corner]}."""
        vs = [self.bm.verts.new(p) for p in pts]
        out = []
        for i, poly in enumerate(polys):
            f = self.bm.faces.new([vs[k] for k in poly])
            f.smooth = smooth
            if uvs and i in uvs:
                for l, uv in zip(f.loops, uvs[i]):
                    l[self.uvl].uv = uv
                f[self.xl] = 1
            out.append(f)
        return out

    # -- primitives
    _BOX = {  # face: corner signs BL, BR, TR, TL as seen from outside
        "-y": ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)),
        "+y": ((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)),
        "+x": ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)),
        "-x": ((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)),
        "+z": ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)),
        "-z": ((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)),
    }

    def box(self, c, s, rot=(0, 0, 0), M=None, skip=(), uvs=None, only=None):
        """Axis box centred at c (size s) rotated by rot, then by M. uvs: {face: uv rect}."""
        X = T(c, rot, M)
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        out = []
        for k, corners in self._BOX.items():
            if k in skip or (only is not None and k not in only):
                continue
            pts = [X @ Vector((a * hx, b * hy, cc * hz)) for a, b, cc in corners]
            uv = _rect_uv(uvs[k]) if uvs and k in uvs else None
            out.append(self.face(pts, uv))
        return out

    def quad(self, c, w, h, facing="-y", rot=(0, 0, 0), M=None, uv=None):
        """Single face of a zero-thickness box (w along the face's right, h along its up)."""
        X = T(c, rot, M)
        size = {"-y": (w, 0, h), "+y": (w, 0, h), "+x": (0, w, h), "-x": (0, w, h),
                "+z": (w, h, 0), "-z": (w, h, 0)}[facing]
        hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
        pts = [X @ Vector((a * hx, b * hy, cc * hz)) for a, b, cc in self._BOX[facing]]
        return self.face(pts, _rect_uv(uv) if uv else None)

    def cyl(self, c, r, h, n=12, rot=(0, 0, 0), M=None, r2=None, top=True, bottom=True, smooth=True,
            side_uv=None, top_uv=None, bottom_uv=None, a0=0.0):
        """Cylinder / frustum along local Z, centred at c. side_uv wraps an atlas rect around."""
        X = T(c, rot, M)
        r2 = r if r2 is None else r2
        ang = [a0 + 2 * math.pi * i / n for i in range(n)]
        B = [X @ Vector((r * math.cos(a), r * math.sin(a), -h / 2)) for a in ang]
        Tp = [X @ Vector((r2 * math.cos(a), r2 * math.sin(a), h / 2)) for a in ang]
        pts = B + Tp
        polys, uvs = [], {}
        circ = 2 * math.pi * max(r, r2)
        for i in range(n):
            j = (i + 1) % n
            polys.append((i, j, n + j, n + i))
            if side_uv:
                u0, v0, u1, v1 = side_uv
                ua, ub = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
                uvs[len(polys) - 1] = [(ua, v0), (ub, v0), (ub, v1), (ua, v1)]
            else:
                ua, ub = circ * i / n / self.uvs, circ * (i + 1) / n / self.uvs
                vb, vt = 0, h / self.uvs
                uvs[len(polys) - 1] = [(ua, vb), (ub, vb), (ub, vt), (ua, vt)]
        side_n = len(polys)

        def disc_uv(rect, flip=False):
            u0, v0, u1, v1 = rect
            uc, vc, hu, hv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2, (v1 - v0) / 2
            return [(uc + hu * math.cos(a) * (-1 if flip else 1), vc + hv * math.sin(a)) for a in ang]

        if top:
            polys.append(tuple(range(n, 2 * n)))
            if top_uv:
                uvs[len(polys) - 1] = disc_uv(top_uv)
        if bottom:
            polys.append(tuple(reversed(range(n))))
            if bottom_uv:
                uvs[len(polys) - 1] = list(reversed(disc_uv(bottom_uv, True)))
        fs = self.faces_shared(pts, polys, uvs=uvs)
        for f in fs[:side_n]:
            f.smooth = smooth
        return fs

    def disc(self, c, r, n=12, rot=(0, 0, 0), M=None, uv=None, a0=0.0, flip=False):
        """Flat n-gon facing local +Z (cap of a cylinder made in another material). uv: rect → disc."""
        X = T(c, rot, M)
        ang = [a0 + 2 * math.pi * i / n for i in range(n)]
        if flip:
            ang = ang[::-1]
        pts = [X @ Vector((r * math.cos(a), r * math.sin(a), 0)) for a in ang]
        uvs = None
        if uv:
            u0, v0, u1, v1 = uv
            uc, vc, hu, hv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2, (v1 - v0) / 2
            uvs = [(uc + hu * math.cos(a), vc + hv * math.sin(a)) for a in ang]
        return self.face(pts, uvs)

    def tray(self, c, w, d, h, t, rot=(0, 0, 0), M=None, bottom=False, floor=True, floor_uv=None):
        """Open-top box (walls t thick, inner floor at z=t). c = bottom centre."""
        X = T(c, rot, M)
        x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
        a0, a1, b0, b1 = x0 + t, x1 - t, y0 + t, y1 - t
        ring = lambda xa, xb, ya, yb, z: [(xa, ya, z), (xb, ya, z), (xb, yb, z), (xa, yb, z)]
        P = ring(x0, x1, y0, y1, 0) + ring(x0, x1, y0, y1, h) + ring(a0, a1, b0, b1, h) + ring(a0, a1, b0, b1, t)
        pts = [X @ Vector(p) for p in P]
        polys = []
        for i in range(4):
            j = (i + 1) % 4
            polys.append((i, j, 4 + j, 4 + i))             # outer wall
            polys.append((4 + i, 4 + j, 8 + j, 8 + i))     # rim
            polys.append((12 + j, 12 + i, 8 + i, 8 + j))   # inner wall
        uvs = {}
        if floor:
            polys.append((12, 13, 14, 15))
            if floor_uv:
                uvs[len(polys) - 1] = _rect_uv(floor_uv)
        if bottom:
            polys.append((3, 2, 1, 0))
        return self.faces_shared(pts, polys, uvs=uvs)

    def prism(self, prof, a0, a1, axis="Y", M=None, rot=(0, 0, 0), c=(0, 0, 0), caps=True):
        """Extrude a CCW 2D profile. axis Y: profile (x, z), from y=a0..a1. axis X: profile (y, z), x=a0..a1."""
        X = T(c, rot, M)
        if axis == "Y":
            P0 = [(p[0], a0, p[1]) for p in prof]
            P1 = [(p[0], a1, p[1]) for p in prof]
        else:
            P0 = [(a1, p[0], p[1]) for p in prof]
            P1 = [(a0, p[0], p[1]) for p in prof]
        n = len(prof)
        pts = [X @ Vector(p) for p in P0 + P1]
        polys = []
        if caps:
            polys.append(tuple(range(n)))
            polys.append(tuple(reversed(range(n, 2 * n))))
        for i in range(n):
            j = (i + 1) % n
            polys.append((i, n + i, n + j, j))
        fs = self.faces_shared(pts, polys)
        bmesh.ops.recalc_face_normals(self.bm, faces=fs)
        return fs

    def tube(self, pts, r, sides=4, closed=False, caps=True, smooth=True, M=None):
        """Low-poly rod along a polyline (cords, twine, wire ends)."""
        X = M if M is not None else Matrix.Identity(4)
        P = [X @ Vector(p) for p in pts]
        n = len(P)
        tans = []
        for i in range(n):
            if closed:
                a, b = P[(i - 1) % n], P[(i + 1) % n]
            else:
                a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
            tans.append((b - a).normalized())
        ref = Vector((0, 0, 1)) if abs(tans[0].z) < .9 else Vector((1, 0, 0))
        nrm = tans[0].cross(ref).normalized()
        rings = []
        for i in range(n):
            t = tans[i]
            nrm = (nrm - t * nrm.dot(t)).normalized()
            bi = t.cross(nrm)
            rings.append([P[i] + (nrm * math.cos(2 * math.pi * k / sides) + bi * math.sin(2 * math.pi * k / sides)) * r
                          for k in range(sides)])
        flat_pts = [p for rr in rings for p in rr]
        polys = []
        segs = n if closed else n - 1
        for i in range(segs):
            i2 = (i + 1) % n
            for k in range(sides):
                k2 = (k + 1) % sides
                polys.append((i * sides + k, i * sides + k2, i2 * sides + k2, i2 * sides + k))
        nside = len(polys)
        if caps and not closed:
            polys.append(tuple(reversed(range(sides))))
            polys.append(tuple(range((n - 1) * sides, n * sides)))
        fs = self.faces_shared(flat_pts, polys)
        bmesh.ops.recalc_face_normals(self.bm, faces=fs)
        for f in fs[:nside]:
            f.smooth = smooth
        return fs

    def torus(self, c, R, r, seg=12, sides=6, rot=(0, 0, 0), M=None, uv=None, smooth=True, squash=1.0):
        """Ring (coil / hank). uv: atlas rect, u along the ring, v around the tube."""
        X = T(c, rot, M)
        pts = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            for k in range(sides):
                b = 2 * math.pi * k / sides
                rr = R + r * math.cos(b)
                pts.append(X @ Vector((rr * math.cos(a), rr * math.sin(a), r * math.sin(b) * squash)))
        polys, uvs = [], {}
        for i in range(seg):
            i2 = (i + 1) % seg
            for k in range(sides):
                k2 = (k + 1) % sides
                polys.append((i * sides + k, i2 * sides + k, i2 * sides + k2, i * sides + k2))
                if uv:
                    u0, v0, u1, v1 = uv
                    ua, ub = u0 + (u1 - u0) * i / seg, u0 + (u1 - u0) * (i + 1) / seg
                    va, vb = v0 + (v1 - v0) * k / sides, v0 + (v1 - v0) * (k + 1) / sides
                    uvs[len(polys) - 1] = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
        return self.faces_shared(pts, polys, smooth=smooth, uvs=uvs)

    def mound(self, c, w, d, h, rng, nx=4, ny=3, rot=(0, 0, 0), M=None, uv=None, rough=.35):
        """Heap of loose parts: dome-shaped grid patch, edges at z=0 (sits inside a bin / box)."""
        X = T(c, rot, M)
        pts, uvs = [], []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / ny
                x, y = (u - .5) * w, (v - .5) * d
                edge = 0 if i in (0, nx) or j in (0, ny) else 1
                dome = math.sin(math.pi * u) * math.sin(math.pi * v)
                z = h * (dome ** .4) * (1 + rough * (rng.random() * 2 - 1)) * edge
                pts.append(X @ Vector((x, y, z)))
                uvs.append((u, v))
        polys, puv = [], {}
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                polys.append((a, a + 1, a + nx + 2, a + nx + 1))
                if uv:
                    u0, v0, u1, v1 = uv
                    puv[len(polys) - 1] = [(u0 + (u1 - u0) * uvs[k][0], v0 + (v1 - v0) * uvs[k][1])
                                           for k in polys[-1]]
        return self.faces_shared(pts, polys, smooth=True, uvs=puv)

    def slope_heap(self, c, w, d, z_front, z_back, rng, nx=4, ny=4, M=None, uv=None, bump=.006):
        """Bin filled with loose parts: lumpy surface sloping down to the open front (edges hidden by walls)."""
        X = T(c, (0, 0, 0), M)
        pts, uvs = [], []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / ny
                inner = 0 < i < nx and 0 < j < ny
                z = z_front + (z_back - z_front) * v ** .8 + (bump * (rng.random() * 2 - .6) if inner else 0)
                pts.append(X @ Vector(((u - .5) * w, (v - .5) * d, z)))
                uvs.append((u, v))
        polys, puv = [], {}
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                polys.append((a, a + 1, a + nx + 2, a + nx + 1))
                if uv:
                    u0, v0, u1, v1 = uv
                    puv[len(polys) - 1] = [(u0 + (u1 - u0) * uvs[k][0], v0 + (v1 - v0) * uvs[k][1]) for k in polys[-1]]
        return self.faces_shared(pts, polys, smooth=True, uvs=puv)

    def lump(self, c, size, rng, rot=(0, 0, 0), M=None, sub=2, jitter=.25, flatten=-.35, smooth=True):
        """Crumpled cloth / knot: jittered icosphere (sub=1 → 20 tris, sub=2 → 80 tris)."""
        X = T(c, rot, M)
        tb = bmesh.new()
        bmesh.ops.create_icosphere(tb, subdivisions=sub, radius=1.0)
        tb.verts.ensure_lookup_table()
        pts = []
        for v in tb.verts:
            p = v.co.normalized() * (1 + jitter * (rng.random() * 2 - 1))
            p.z = max(p.z, flatten)
            pts.append(X @ Vector((p.x * size[0] / 2, p.y * size[1] / 2, p.z * size[2] / 2)))
        polys = [tuple(v.index for v in f.verts) for f in tb.faces]
        tb.free()
        return self.faces_shared(pts, polys, smooth=smooth)

    def tris(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)


class Module:
    def __init__(self, kit, name, label, display, spec, budget):
        self.kit, self.name, self.label, self.display = kit, name, label, list(display)
        self.spec, self.budget = spec, budget
        self.root = m.empty(f"STOCK.{kit.shop}.{name}")
        self.parts = {}
        self.tri_count = 0

    def p(self, mat, uv=.15):
        if mat.name not in self.parts:
            self.parts[mat.name] = Part(mat, uv)
        return self.parts[mat.name]

    def finish(self):
        allv = [v.co for p in self.parts.values() for v in p.bm.verts]
        lo = Vector((min(v.x for v in allv), min(v.y for v in allv), min(v.z for v in allv)))
        hi = Vector((max(v.x for v in allv), max(v.y for v in allv), max(v.z for v in allv)))
        shift = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
        short = self.name
        for mn, part in self.parts.items():
            bm = part.bm
            for v in bm.verts:
                v.co += shift
            bm.normal_update()
            for e in bm.edges:
                lf = e.link_faces
                if len(lf) == 2 and lf[0].smooth != lf[1].smooth:
                    e.smooth = False
                elif len(lf) == 2 and lf[0].smooth and lf[0].normal.angle(lf[1].normal, 0) > math.radians(75):
                    e.smooth = False
            s = part.uvs
            for f in bm.faces:
                if f[part.xl]:
                    continue
                nx, ny, nz = (abs(f.normal.x), abs(f.normal.y), abs(f.normal.z))
                for l in f.loops:
                    co = l.vert.co
                    if nx >= ny and nx >= nz:
                        uv = (co.y * (1 if f.normal.x > 0 else -1), co.z)
                    elif ny >= nz:
                        uv = (co.x * (-1 if f.normal.y > 0 else 1), co.z)
                    else:
                        uv = (co.x, co.y)
                    l[part.uvl].uv = (uv[0] / s, uv[1] / s)
            self.tri_count += part.tris()
            me = bpy.data.meshes.new(f"{short} ~ {mn}")
            bm.to_mesh(me)
            bm.free()
            if "xuv" in me.attributes:
                me.attributes.remove(me.attributes["xuv"])
            me.materials.append(part.mat)
            o = bpy.data.objects.new(f"{short} ~ {mn}", me)
            bpy.context.collection.objects.link(o)
            o.parent = self.root
        self.parts = {}
        return self


# ---------------------------------------------------------------- kit

SLOTS = {  # STOCK.md 자리 치수: (H max, D max, W min, W max, H min)
    "shelf": (.34, .26, .10, .45, 0), "back": (.34, .18, .10, .40, 0), "top": (.85, .30, .25, .60, .35),
    "counter": (.55, .50, .15, .60, 0), "floor": (.95, .55, .35, .70, 0),
}


class Kit:
    def __init__(self, shop):
        self.shop = shop
        self.kit = f"stock_{shop}"
        self.mods = []
        self._flat = {}
        self.npbr = 0
        m.reset()

    def pbr(self, name, kind, color=None, seed=1, size=256, metallic=0.0, normal=.5, rough=1.0):
        self.npbr += 1
        mm = m.pbr(f"stock {self.shop} {name}", kind, color=color, metallic=metallic, seed=seed, size=size,
                   normal=normal, rough_scale=rough)
        jpeg_all(mm)
        return mm

    def flat(self, name, color, metallic=0.0, rough=.5):
        key = f"stock {self.shop} {name}"
        if key not in self._flat:
            self._flat[key] = m.flat(key, color, metallic, rough)
        return self._flat[key]

    def atlas(self, name, n=512, bg=(.5, .5, .5)):
        return Atlas(f"stock {self.shop} {name}", n, bg)

    def module(self, name, label, display, spec, budget):
        md = Module(self, name, label, display, spec, budget)
        self.mods.append(md)
        return md

    def export(self, sheet_dir=None):
        roots = [md.root for md in self.mods]
        man = {md.root.name: {"label": md.label, "role": "prop", "display": md.display, "tris": md.tri_count}
               for md in self.mods}
        res, step, cols = m.export(self.kit, roots, man)
        print(f"\n==== {self.kit}: {res['bytes']} bytes, {len(roots)} modules, pbr materials {self.npbr}")
        ok = True
        for md, v in zip(self.mods, res["variants"]):
            W, H, D = v["size"]
            md.size_h = H
            sw, sh, sd = md.spec
            notes = []
            for got, want, ax in ((W, sw, "W"), (H, sh, "H"), (D, sd, "D")):
                if not (want * .85 - 1e-4 <= got <= want * 1.15 + 1e-4):
                    notes.append(f"{ax} {got:.3f} vs spec {want:.3f}")
            for slot in md.display:
                hmax, dmax, wmin, wmax, hmin = SLOTS[slot]
                if H > hmax + 1e-4 or D > dmax + 1e-4 or W < wmin - 1e-4 or W > wmax + 1e-4 or H < hmin - 1e-4:
                    notes.append(f"slot {slot} limit")
            if md.tri_count > md.budget:
                notes.append(f"tris {md.tri_count} > {md.budget}")
            ok &= not notes
            print(f"  {v['node']:<34} size [{W:.3f}, {H:.3f}, {D:.3f}]  tris {md.tri_count:5d}/{md.budget:<5d} "
                  f"{','.join(md.display):<14} {'OK' if not notes else 'CHECK: ' + '; '.join(notes)}")
        if res["bytes"] > 1.5e6:
            print("  CHECK: GLB over 1.5 MB")
        print("==== checks", "pass" if ok else "need attention", flush=True)
        # Preview layout only (GLB + .blend are already written): market_core.preview frames a 3x3 grid from the
        # front right, so the grid's front-left cell falls outside the frame and a tall pile hides the cell behind
        # it. Slots (col, row in step units) keep every module visible: top pile mid-right with nothing behind it,
        # floor pile front-centre, small stock in the back cells, the lowest module in front of the top pile.
        slots = {"top": (2, 1), "floor": (.85, 2.05)}
        small = [(0, 0), (1, 0), (0, 1), (1, 1), (2, 1.75), (2, 0), (0, 2)]
        smalls = sorted([md for md in self.mods if not ({"top", "floor"} & set(md.display))],
                        key=lambda md: -md.size_h)
        for md in self.mods:
            for k in ("top", "floor"):
                if k in md.display:
                    md.slot = slots[k]
        order = [3, 1, 2, 0, 4, 5, 6]  # tallest small → (1, 1), lowest small → (2, 1.75)
        for md, k in zip(smalls, order):
            md.slot = small[k]
        for md in self.mods:
            md.root.location = (md.slot[0] * step, -md.slot[1] * step, 0)
        m.preview(self.kit, step, 3)
        if sheet_dir:
            check_sheet(self.kit, roots, Path(sheet_dir))
        return res


def check_sheet(kit, roots, out_dir, cols=4, tile=(440, 360), samples=12, dirv=(.38, -1.0, .42)):
    """Per-module framed renders (shopper's view) composed into one PNG for review."""
    out_dir.mkdir(parents=True, exist_ok=True)
    s = bpy.context.scene
    cam = s.camera
    cam.data.lens = 50
    s.render.resolution_x, s.render.resolution_y = tile
    s.cycles.samples = samples
    halfv = math.atan(18 / 50 * tile[1] / tile[0])
    tiles = []
    for r in roots:
        for rr in roots:
            for o in [rr, *rr.children_recursive]:
                o.hide_render = rr is not r
        lo, hi = m.bounds(r)
        c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
        rad = (Vector(hi) - Vector(lo)).length / 2
        d = Vector(dirv).normalized()
        cam.location = c + d * (rad / math.sin(halfv)) * .92
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = out_dir / f"{kit}__{r.name.split('.')[-1]}.png"
        s.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(p))
        a = np.empty(tile[0] * tile[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        tiles.append(a.reshape(tile[1], tile[0], 4))
        bpy.data.images.remove(img)
    for rr in roots:
        for o in [rr, *rr.children_recursive]:
            o.hide_render = False
    rows = math.ceil(len(tiles) / cols)
    sheet = np.ones((rows * tile[1], cols * tile[0], 4), dtype=np.float32)
    for i, t in enumerate(tiles):
        rr_, cc = i // cols, i % cols
        y0 = (rows - 1 - rr_) * tile[1]
        sheet[y0:y0 + tile[1], cc * tile[0]:(cc + 1) * tile[0]] = t
    img = bpy.data.images.new(f"{kit} sheet", cols * tile[0], rows * tile[1], alpha=True)
    img.pixels.foreach_set(sheet.ravel())
    img.filepath_raw = str(out_dir / f"{kit}__sheet.png")
    img.file_format = "PNG"
    img.save()
    print("SHEET", img.filepath_raw, flush=True)


def sheet_arg():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for a in argv:
        if a.startswith("--sheet="):
            return a.split("=", 1)[1]
    return None


def rnd(seed):
    return random.Random(seed)
