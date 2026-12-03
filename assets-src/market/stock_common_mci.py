"""Shared helpers for the MOTION / COLOR / ICON background-stock kits (stock_motion.py, stock_color.py, stock_icon.py).

Built on market_core + mci_common (neither is changed):
- Atlas: many small painted cells packed into ONE texture set per kit, so a module is mostly a single material
  (cheap to instance by the dozen). Geometry maps its UVs into a cell (fit) or onto a cell centre (solid colour).
- cheap primitives with explicit UVs: box (per-face cells, optional hidden faces), cylinder/cone, lathe, sweep
  (cables, wire handles), outline plate (signs), all placed with a matrix
- run(): build -> finalize (join per material) -> recenter to bottom centre -> budget/size checks -> export -> preview
"""
import sys, math
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402

TAU = math.tau
smooth = m._smooth


def lin(rgb):
    """sRGB -> linear (flat()/tint() colours are linear; Canvas colours stay sRGB)."""
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in rgb)


def RNG(seed):
    return np.random.default_rng(seed)


# ---------------------------------------------------------------- atlas

class Atlas:
    """Row-packed texture atlas. put(key, canvas) blits a c.Canvas; uv(key) -> (u0, v0, u1, v1)."""

    def __init__(self, name, w=512, h=512, bg=(.5, .5, .5)):
        self.name, self.W, self.H = name, w, h
        self.rgb = np.ones((h, w, 3)) * np.array(bg, float)
        self.hgt = np.zeros((h, w))
        self.rough = np.full((h, w), .6)
        self.metal = np.zeros((h, w))
        self.alpha = np.ones((h, w))
        self.rects = {}
        self.x = self.y = self.row = 0
        self.mat = None

    def put(self, key, cv):
        w, h = cv.w, cv.h
        if self.x + w > self.W:
            self.x, self.y, self.row = 0, self.y + self.row, 0
        assert self.y + h <= self.H, f"atlas {self.name} full at {key} ({w}x{h}, y={self.y})"
        x0, y0 = self.x, self.y
        sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        self.rgb[sl] = cv.rgb
        self.hgt[sl] = cv.hgt
        self.rough[sl] = cv.rough
        self.metal[sl] = cv.metal
        self.alpha[sl] = cv.alpha
        self.rects[key] = (x0, y0, x0 + w, y0 + h)
        self.x += w
        self.row = max(self.row, h)
        return key

    def newrow(self):
        if self.x:
            self.x, self.y, self.row = 0, self.y + self.row, 0

    def uv(self, key, inset=2.0):
        x0, y0, x1, y1 = self.rects[key]
        return ((x0 + inset) / self.W, 1 - (y1 - inset) / self.H, (x1 - inset) / self.W, 1 - (y0 + inset) / self.H)

    def sub(self, key, fx0, fy0, fx1, fy1, inset=1.0):
        """UV rect of a fraction of a cell (fractions in canvas pixel space, y down)."""
        x0, y0, x1, y1 = self.rects[key]
        w, h = x1 - x0, y1 - y0
        return ((x0 + fx0 * w + inset) / self.W, 1 - (y0 + fy1 * h - inset) / self.H,
                (x0 + fx1 * w - inset) / self.W, 1 - (y0 + fy0 * h + inset) / self.H)

    def dot(self, key):
        """Degenerate UV rect at the cell centre (solid colour sampling)."""
        x0, y0, x1, y1 = self.rects[key]
        u, v = (x0 + x1) / 2 / self.W, 1 - (y0 + y1) / 2 / self.H
        return (u, v, u, v)

    def material(self, normal=.4, alpha=False, clip=False):
        metal = self.metal if self.metal.max() > 0 else 0.0
        self.mat = c.arr_mat(self.name, np.clip(self.rgb, 0, 1), self.rough, self.hgt, metal, normal,
                             self.alpha if alpha else None, clip)
        return self.mat


def cell(w, h, col, rough=.6, metal=0.0, seed=0, var=.08, grime=.12, scratches=0, hn=.15, cells=6):
    """Plain painted/plastic/metal cell with gentle colour variation, grime and optional scratches."""
    rng = RNG(seed)
    cv = c.Canvas(w, h, bg=col, rough=rough, metal=metal)
    n = c.noise(h, w, cells, rng, 4)
    cv.rgb = cv.rgb * (1 - var + 2 * var * n[..., None])
    cv.hgt = cv.hgt + hn * c.noise(h, w, cells * 6, rng, 2)
    if grime:
        cv.grime(rng, grime, 3)
    if scratches:
        sc = m._scratches(max(w, h), rng, scratches)[:h, :w]
        cv.rgb = cv.rgb * (1 - .12 * sc[..., None]) + .06 * sc[..., None]
        cv.rough = np.clip(cv.rough + .15 * sc, 0, 1)
        cv.hgt = cv.hgt - .2 * sc
    return cv


def text(cv, txt, x, y, cap, col, rot=0.0, bold=.02, condense=1.0, align="center", opacity=1.0, h=None):
    cv.paint(cv.text(txt, x, y, cap, align, bold, condense, rot), col, opacity=opacity, h=h)
    return cv


def preset_mat(name, kind, color=None, size=256, seed=1, metal=0.0, normal=.5):
    """Tiled PBR material from a market_core preset, built through c.arr_mat so the glTF keeps its
    roughness/metal map (one JPEG ORM) as well as baseColor + normal."""
    alb, rough, h = m.PRESETS[kind](size, RNG(seed), color) if color else m.PRESETS[kind](size, RNG(seed))
    return c.arr_mat(name, np.clip(alb, 0, 1), np.clip(rough, .04, 1), h, np.full(rough.shape, float(metal)), normal)


# ---------------------------------------------------------------- geometry

def xf(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    if isinstance(scale, (int, float)):
        scale = (scale, scale, scale)
    S = Matrix.Diagonal((*scale, 1))
    return Matrix.Translation(Vector(loc)) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ S


def _map(rect, u, v):
    u0, v0, u1, v1 = rect
    return (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v)


def mk(name, verts, faces, fuvs, mat, parent, M=None, smooth_faces=None, recalc=False):
    """Mesh from verts/faces with per-face-corner UVs; M = local transform under parent."""
    o = c.mesh(name, verts, faces, mat, None, fuvs=fuvs)
    me = o.data
    if smooth_faces is True:
        for p in me.polygons:
            p.use_smooth = True
    elif smooth_faces:
        for i in smooth_faces:
            me.polygons[i].use_smooth = True
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    if M is not None:
        o.matrix_basis = M
    o.parent = parent
    return o


FACES = ("front", "back", "left", "right", "top", "bottom")


def box(name, size, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), rect=None, rects=None, skip=("bottom",), M=None,
        tile=None):
    """Axis box centred at loc (z = centre). rects: {face: uvrect}; rect = default. Faces in `skip` are omitted.
    tile: metres per texture repeat (for tiled PBR materials) -> per-face rects from the face size."""
    sx, sy, sz = (s / 2 for s in size)
    rects = dict(rects or {})
    if tile:
        dims = {"front": (size[0], size[2]), "back": (size[0], size[2]), "left": (size[1], size[2]),
                "right": (size[1], size[2]), "top": (size[0], size[1]), "bottom": (size[0], size[1])}
        for f, (a, b) in dims.items():
            rects.setdefault(f, (0, 0, a / tile, b / tile))
    # each face: 4 corners (bottom-left, bottom-right, top-right, top-left) as seen from outside
    F = {
        "front": [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, -sy, sz), (-sx, -sy, sz)],
        "back": [(sx, sy, -sz), (-sx, sy, -sz), (-sx, sy, sz), (sx, sy, sz)],
        "left": [(-sx, sy, -sz), (-sx, -sy, -sz), (-sx, -sy, sz), (-sx, sy, sz)],
        "right": [(sx, -sy, -sz), (sx, sy, -sz), (sx, sy, sz), (sx, -sy, sz)],
        "top": [(-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)],
        "bottom": [(-sx, sy, -sz), (sx, sy, -sz), (sx, -sy, -sz), (-sx, -sy, -sz)],
    }
    verts, faces, fuvs = [], [], []
    for f in FACES:
        if f in skip:
            continue
        r = rects.get(f, rect)
        k = len(verts)
        verts += F[f]
        faces.append((k, k + 1, k + 2, k + 3))
        fuvs.append([_map(r, 0, 0), _map(r, 1, 0), _map(r, 1, 1), _map(r, 0, 1)])
    return mk(name, verts, faces, fuvs, mat, parent, M if M is not None else xf(loc, rot))


def cyl(name, r, h, mat, parent, M=None, segs=14, side=None, top=None, bottom=None, r2=None, z0=0.0,
        a0=0.0, smooth=True):
    """Cylinder / truncated cone on local Z from z0 to z0+h (r bottom, r2 top). side/top/bottom = uv rects
    (None = face omitted). Side UV: u around, v up. Caps: planar."""
    r2 = r if r2 is None else r2
    verts, faces, fuvs, sm = [], [], [], []
    if side is not None:
        for i in range(segs + 1):
            a = a0 + TAU * i / segs
            verts += [(r * math.cos(a), r * math.sin(a), z0), (r2 * math.cos(a), r2 * math.sin(a), z0 + h)]
        for i in range(segs):
            k = 2 * i
            faces.append((k, k + 2, k + 3, k + 1))
            u0, u1 = i / segs, (i + 1) / segs
            fuvs.append([_map(side, u0, 0), _map(side, u1, 0), _map(side, u1, 1), _map(side, u0, 1)])
            sm.append(len(faces) - 1)
    for rect, z, rr, up in ((top, z0 + h, r2, True), (bottom, z0, r, False)):
        if rect is None:
            continue
        k = len(verts)
        ring = []
        for i in range(segs):
            a = a0 + TAU * i / segs
            verts.append((rr * math.cos(a), rr * math.sin(a), z))
            ring.append((.5 + .5 * math.cos(a), .5 + .5 * math.sin(a)))
        idx = list(range(k, k + segs))
        if not up:
            idx = idx[::-1]
            ring = ring[::-1]
        faces.append(tuple(idx))
        fuvs.append([_map(rect, *q) for q in ring])
    nside = 2 * (segs + 1) if side is not None else 0
    o = mk(name, verts, faces, fuvs, mat, parent, M, smooth_faces=sm if smooth else None)
    if nside:  # weld the side seam only (caps keep their own verts -> crisp rim shading)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bmesh.ops.remove_doubles(bm, verts=[bm.verts[i] for i in range(nside)], dist=1e-7)
        bm.to_mesh(o.data)
        bm.free()
    return o


def lathe(name, prof, mat, parent, rect, M=None, segs=14, planar=False, smooth=True, a0=0.0):
    """Revolve [(r, z), ...] about local Z; UVs fitted into rect (u around / v along profile, or planar)."""
    acc = [0.0]
    for a, b in zip(prof, prof[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    tot = acc[-1] or 1
    rmax = max(p[0] for p in prof) or .01
    verts, faces, fuvs = [], [], []
    W = segs + 1
    for j, (r, z) in enumerate(prof):
        for i in range(W):
            a = a0 + TAU * i / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
    uvf = (lambda i, j: _map(rect, .5 + .5 * prof[j][0] / rmax * math.cos(a0 + TAU * i / segs),
                             .5 + .5 * prof[j][0] / rmax * math.sin(a0 + TAU * i / segs))) if planar else \
        (lambda i, j: _map(rect, i / segs, acc[j] / tot))
    for j in range(len(prof) - 1):
        for i in range(segs):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
            fuvs.append([uvf(i, j), uvf(i + 1, j), uvf(i + 1, j + 1), uvf(i, j + 1)])
    o = mk(name, verts, faces, fuvs, mat, parent, M, smooth_faces=True if smooth else None)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(o.data)
    bm.free()
    return o


def _frames(P):
    T = []
    for i in range(len(P)):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, len(P) - 1)]
        T.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
    N = [T[0].cross(ref).normalized()]
    for i in range(1, len(P)):
        n = N[-1] - T[i] * N[-1].dot(T[i])
        N.append(n.normalized() if n.length > 1e-8 else N[-1])
    B = [t.cross(n) for t, n in zip(T, N)]
    return T, N, B


def sweep(name, pts, radius, mat, parent, rect, sides=6, M=None, caps=False, flat=1.0, smooth=True, flat_b=1.0):
    """Tube along points (parallel-transport frames). flat / flat_b < 1 squash the section along N / B
    (straps, ribbons; N starts perpendicular to the first tangent and world Z)."""
    P = [Vector(p) for p in pts]
    T, N, B = _frames(P)
    rr = radius if callable(radius) else (lambda t: radius)
    acc = [0.0]
    for a, b in zip(P, P[1:]):
        acc.append(acc[-1] + (b - a).length)
    tot = acc[-1] or 1
    verts, faces, fuvs = [], [], []
    W = sides + 1
    for j, p in enumerate(P):
        r = rr(acc[j] / tot)
        for i in range(W):
            a = TAU * i / sides
            verts.append(tuple(p + (N[j] * math.cos(a) * flat + B[j] * math.sin(a) * flat_b) * r))
    for j in range(len(P) - 1):
        for i in range(sides):
            faces.append((j * W + i, (j + 1) * W + i, (j + 1) * W + i + 1, j * W + i + 1))
            fuvs.append([_map(rect, acc[j] / tot, i / sides), _map(rect, acc[j + 1] / tot, i / sides),
                         _map(rect, acc[j + 1] / tot, (i + 1) / sides), _map(rect, acc[j] / tot, (i + 1) / sides)])
    if caps:
        for j, rev in ((0, True), (len(P) - 1, False)):
            idx = [j * W + i for i in range(sides)]
            faces.append(tuple(idx[::-1] if rev else idx))
            fuvs.append([_map(rect, acc[j] / tot, .5)] * sides)
    o = mk(name, verts, faces, fuvs, mat, parent, M, smooth_faces=list(range(len(P) * 0, (len(P) - 1) * sides))
           if smooth else None)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bm.to_mesh(o.data)
    bm.free()
    return o


def plate(name, pts, thick, mat, parent, front, back=None, side=None, M=None):
    """Flat plate from a CCW outline in (x, z); front face looks -Y, thickness along +Y.
    Front/back UVs: outline bbox -> rect (back mirrored). Side: uv rect (usually a .dot())."""
    n = len(pts)
    A = np.array(pts, float)
    lo, hi = A.min(0), A.max(0)
    span = np.maximum(hi - lo, 1e-9)
    uv = [((p[0] - lo[0]) / span[0], (p[1] - lo[1]) / span[1]) for p in pts]
    verts = [(p[0], -thick / 2, p[1]) for p in pts] + [(p[0], thick / 2, p[1]) for p in pts]
    faces, fuvs = [], []
    faces.append(tuple(range(n)))
    fuvs.append([_map(front, *q) for q in uv])
    bk = back or front
    faces.append(tuple(range(2 * n - 1, n - 1, -1)))
    fuvs.append([_map(bk, 1 - uv[i - n][0], uv[i - n][1]) for i in range(2 * n - 1, n - 1, -1)])
    sd = side or bk
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, n + i, n + j, j))
        fuvs.append([_map(sd, 0, 0), _map(sd, 0, 1), _map(sd, 1, 1), _map(sd, 1, 0)])
    return mk(name, verts, faces, fuvs, mat, parent, M, recalc=True)


def arc(name, R, a0, a1, z0, z1, mat, parent, rect, M=None, segs=3):
    """Curved strip on a cylinder of radius R (labels on jars/cans); angles in radians, -pi/2 = front (-Y)."""
    verts, faces, fuvs = [], [], []
    for i in range(segs + 1):
        a = a0 + (a1 - a0) * i / segs
        verts += [(R * math.cos(a), R * math.sin(a), z0), (R * math.cos(a), R * math.sin(a), z1)]
    for i in range(segs):
        k = 2 * i
        faces.append((k, k + 2, k + 3, k + 1))
        u0, u1 = i / segs, (i + 1) / segs
        fuvs.append([_map(rect, u0, 0), _map(rect, u1, 0), _map(rect, u1, 1), _map(rect, u0, 1)])
    return mk(name, verts, faces, fuvs, mat, parent, M, smooth_faces=True)


def quad(name, corners, mat, parent, rect, M=None):
    """corners: bottom-left, bottom-right, top-right, top-left."""
    return mk(name, corners, [(0, 1, 2, 3)], [[_map(rect, 0, 0), _map(rect, 1, 0), _map(rect, 1, 1), _map(rect, 0, 1)]],
              mat, parent, M)


def rounded_rect(w, h, r, seg=3):
    return c.rounded_rect(w, h, r, seg)


def circle(r, n=24, a0=0.0):
    return c.circle_pts(r, n, a0=a0)


def ngon(r, n, a0=math.pi / 2, rc=0.0, seg=2):
    """Regular polygon (vertex up), optionally with rounded corners."""
    if rc <= 0:
        return [(r * math.cos(a0 + TAU * k / n), r * math.sin(a0 + TAU * k / n)) for k in range(n)]
    r_in = r * math.cos(math.pi / n)
    sc = (r_in - rc) / r_in
    pts = []
    for k in range(n):
        th = a0 + TAU * k / n
        cx, cz = r * sc * math.cos(th), r * sc * math.sin(th)
        for j in range(seg + 1):
            a = th - math.pi / n + (TAU / n) * j / seg
            pts.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
    return pts


# ---------------------------------------------------------------- finishing / checks

def recenter(root):
    """Shift children so the module's bounds are centred on X/Y with the bottom at z = 0 (origin = bottom centre)."""
    bpy.context.view_layer.update()
    lo, hi = m.bounds(root)
    off = Vector((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    for o in root.children:
        o.location = o.location + off
    bpy.context.view_layer.update()
    return off


ZONES = {  # display -> (W range, H max, D max) from STOCK.md
    "shelf": ((.10, .45), .34, .26), "back": ((.10, .40), .34, .18), "top": ((.25, .60), .85, .30),
    "counter": ((.15, .60), .55, .50), "floor": ((.35, .70), .95, .55),
}
BUDGET = {"shelf": 800, "back": 800, "counter": 800, "top": 1500, "floor": 2500}


def check(root, entry, target):
    """Print size vs spec (web axes W, H, D) and triangle budget; returns list of problems."""
    lo, hi = m.bounds(root)
    size = (hi[0] - lo[0], hi[2] - lo[2], hi[1] - lo[1])
    probs = []
    for k, (a, b) in enumerate(zip(size, target)):
        if abs(a - b) / b > .15:
            probs.append(f"{'WHD'[k]} {a:.3f} vs {b:.3f} ({(a / b - 1) * 100:+.0f}%)")
    disp = entry["display"]
    for d in disp:
        (w0, w1), hmax, dmax = ZONES[d]
        if size[2] > dmax + 1e-4:
            probs.append(f"depth {size[2]:.3f} > {d} {dmax}")
        if size[1] > hmax + 1e-4:
            probs.append(f"height {size[1]:.3f} > {d} {hmax}")
    budget = min(BUDGET[d] for d in disp)
    if entry["tris"] > budget:
        probs.append(f"tris {entry['tris']} > {budget}")
    off = (abs((lo[0] + hi[0]) / 2), abs((lo[1] + hi[1]) / 2), abs(lo[2]))
    if max(off) > 1e-3:
        probs.append(f"origin off {off}")
    print(f"CHECK {root.name:34s} W{size[0]:.3f} H{size[1]:.3f} D{size[2]:.3f}  target {target}  tris {entry['tris']}"
          f"/{budget}  {'OK' if not probs else 'PROBLEM: ' + '; '.join(probs)}", flush=True)
    return probs


def materials_report(roots):
    mats = set()
    for r in roots:
        for o in r.children_recursive:
            if o.type == "MESH":
                mats |= {mt.name for mt in o.data.materials if mt}
    textured = []
    for mn in sorted(mats):
        mt = bpy.data.materials[mn]
        imgs = {n.image.name for n in mt.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
        if imgs:
            textured.append(mn)
    print("MATERIALS", len(mats), "textured", len(textured), textured, flush=True)
    bad = [mn for mn in mats if not mn.startswith("stock ")]
    if bad:
        print("WARNING material names", bad, flush=True)
    return mats, textured


def run(kit, shop, builders, spec, materials, shots=True):
    """spec: {short_name: (W, H, D)}; builders return (root, entry) with label/display."""
    a = c.args()
    dev = bool(a and a[0] == "dev")
    only = a[1:] if dev else None
    m.reset()
    bpy.context.scene.render.fps = 30
    M = materials()
    roots, man, problems = [], {}, {}
    for fn in builders:
        if only and fn.__name__ not in only:
            continue
        root, entry = fn(M)
        c.finalize(root)
        recenter(root)
        entry["role"] = "prop"
        entry["tris"] = c.tris(root)
        short = root.name.split(".")[-1]
        p = check(root, entry, spec[short])
        if p:
            problems[root.name] = p
        roots.append(root)
        man[root.name] = entry
    materials_report(roots)
    if dev:
        c.studio_dev()
        x = 0
        for rt in roots:
            rt.location.x = x
            x += 1.0
        bpy.context.view_layer.update()
        for rt in roots:
            c.shot_root(kit, rt.name, suffix="_dev", res=(700, 600), samples=16, dist=.85)
        return
    meta = {"shop": shop.upper(), "notes": "background stock (bulk goods) — see assets-src/market/STOCK.md"}
    man_out, step, cols = m.export(kit, roots, man, meta)
    c.threads(12)
    m.preview(kit, step, cols, samples=24)
    if shots:
        for rt in roots:
            c.shot_root(kit, rt.name, res=(640, 540), samples=16, dist=.8, look_z=.4)
    print("PROBLEMS", problems if problems else "none", flush=True)
    return man_out
