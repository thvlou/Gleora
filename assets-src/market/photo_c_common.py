"""Shared helpers for the PHOTO image-reference kits props_photo_c / stock_photo_b (2026-11-14).

Only used by props_photo_c.py and stock_photo_b.py. market_core.py is imported unchanged; the geometry
helpers below are copies of the ones in props_photo.py (that script builds its kit on import, so it
cannot be imported), plus:
- tint_mat(): ` tint` materials for stock (light-grey value/grain texture x baseColorFactor),
- compare_sheet(): renders every module from the reference's view and pastes it next to the cropped
  reference cell -> assets-src/market/previews/<kit>__vs_ref.png.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

PI = math.pi
TAU = 2 * math.pi
rad = math.radians
S, C, MIX, FBM = m._smooth, m._col, m._mix, m.fbm
REF_DIR = Path("C:/Users/user/Desktop/AIA/ref_prototype/design/asset-refs/photo")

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


# ====================================================================== stock: tint materials

def tint_mat(name, grey, rough, height, color, normal=.5, tex_key=None):
    """` tint` material: light-grey albedo (value + grain only) multiplied by a constant colour
    (exported as glTF baseColorFactor, which the runtime swaps per instance). Several tint materials can
    share one texture set through tex_key (same images -> no extra texture bytes)."""
    assert name.endswith(" tint"), name
    if name in _MC:
        return _MC[name]
    key = tex_key or name
    imgs = _MC.get(("tintimg", key))
    if imgs is None:
        tag = key.replace(" ", "_")
        g = np.clip(grey, 0, 1)
        alb = np.stack([g, g, g], -1)
        orm = np.stack([np.ones_like(rough), np.clip(rough, .04, 1), np.zeros_like(rough)], -1)
        imgs = (m._save(f"{tag}_albedo", alb), m._save(f"{tag}_orm", orm, True),
                m._save(f"{tag}_normal", m._normal_from_height(height, normal), True, "JPEG") if normal else None)
        _MC[("tintimg", key)] = imgs
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = imgs[0]
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    nt.links.new(ia.outputs["Color"], mx.inputs[6])
    mx.inputs[7].default_value = (*color, 1)
    nt.links.new(mx.outputs[2], bs.inputs["Base Color"])
    io = nt.nodes.new("ShaderNodeTexImage"); io.image = imgs[1]
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(io.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bs.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bs.inputs["Metallic"])
    if imgs[2] is not None:
        inn = nt.nodes.new("ShaderNodeTexImage"); inn.image = imgs[2]
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    mt.diffuse_color = (*[c * float(np.mean(grey)) for c in color], 1)
    _MC[name] = mt
    return mt


# ====================================================================== reference comparison sheet

def _load_px(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)
    bpy.data.images.remove(img)
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones((h, w, 1), np.float32)], 2)
    return a                                   # rows bottom-up, raw (display) values


def _resize(a, W, H):
    h, w = a.shape[:2]
    out = np.zeros((H, W, a.shape[2]), np.float32)
    for fy in (.25, .75):
        for fx in (.25, .75):
            ys = np.clip(((np.arange(H) + fy) * h / H).astype(int), 0, h - 1)
            xs = np.clip(((np.arange(W) + fx) * w / W).astype(int), 0, w - 1)
            out += a[ys][:, xs]
    return out / 4


def _save_png(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("photo_c_sheet_tmp", w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def view_render(root, path, res=420, samples=24, view=(.30, -1.0, .48), lens=50, frame=.96):
    """Render one root alone (others hidden) from the reference sheet's 'slightly high three-quarter front'."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.view_settings.view_transform = "AgX"
    s.render.resolution_x = s.render.resolution_y = res
    s.render.film_transparent = False
    w = s.world or bpy.data.worlds.new("World")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.80, .78, .76, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    cam = bpy.data.objects.get("photo_c view cam")
    if cam is None:
        cd = bpy.data.cameras.new("photo_c view cam")
        cam = bpy.data.objects.new("photo_c view cam", cd)
        s.collection.objects.link(cam)
        sun = bpy.data.lights.new("photo_c view sun", "SUN"); sun.energy = 2.6; sun.angle = rad(12)
        so = bpy.data.objects.new("photo_c view sun", sun); s.collection.objects.link(so)
        so.rotation_euler = (rad(42), rad(8), rad(28))
        fm = bpy.data.meshes.new("photo_c view floor")
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60); bm.to_mesh(fm); bm.free()
        fo = bpy.data.objects.new("photo_c view floor", fm); s.collection.objects.link(fo)
        fo.data.materials.append(m.flat("photo_c view floor", (.66, .64, .62), 0, .9))
    cam.data.lens = lens
    cam.data.clip_start = .005
    s.camera = cam
    roots = [o for o in s.objects if o.parent is None and o.type == "EMPTY"]
    for r in roots:
        for o in [r, *r.children_recursive]:
            o.hide_render = r is not root
    for o in s.objects:                         # other studio rigs (market_core.preview sun / floor)
        if o.parent is None and o.type != "EMPTY" and not o.name.startswith("photo_c view"):
            o.hide_render = True
    bpy.context.view_layer.update()
    lo, hi = m.bounds(root)
    bpy.data.objects["photo_c view floor"].location = (0, 0, lo[2])
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    corners = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    d = Vector(view).normalized()
    rot = d.to_track_quat("Z", "Y")             # camera -Z looks along -d (towards the object)
    Rm = rot.to_matrix()
    t = math.tan(math.atan(18 / lens))          # 36 mm sensor, square frame
    need = 0
    for p in corners:
        q = Rm.transposed() @ (p - c)           # camera space: x right, y up, z towards camera
        for k in (0, 1):
            need = max(need, abs(q[k]) * frame / t + q[2])
    cam.location = c + d * need
    cam.rotation_euler = rot.to_euler()
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    for r in roots:
        for o in [r, *r.children_recursive]:
            o.hide_render = False


def overview(kit, roots, res=(1600, 1000), samples=24, view=(.25, -1.0, .62), lens=50, frame=1.03):
    """Whole-kit render with every root in frame -> previews/<kit>.png (roots stay where the caller put them)."""
    path = m.ROOT / "previews" / f"{kit}.png"
    view_render(roots[0], path, 64, 1)                      # builds the studio rig (camera, sun, floor)
    s = bpy.context.scene
    for r in roots:
        for o in [r, *r.children_recursive]:
            o.hide_render = False
    bpy.context.view_layer.update()
    pts = []
    for r in roots:
        lo, hi = m.bounds(r)
        pts += [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    c = sum(pts, Vector()) / len(pts)
    cam = bpy.data.objects["photo_c view cam"]
    cam.data.lens = lens
    d = Vector(view).normalized()
    rot = d.to_track_quat("Z", "Y")
    Rm = rot.to_matrix()
    tx = 18 / lens
    ty = tx * res[1] / res[0]
    need = 0
    for p in pts:
        q = Rm.transposed() @ (p - c)
        need = max(need, abs(q[0]) * frame / tx + q[2], abs(q[1]) * frame / ty + q[2])
    cam.location = c + d * need
    cam.rotation_euler = rot.to_euler()
    bpy.data.objects["photo_c view floor"].location = (0, 0, 0)
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", path, flush=True)


def compare_sheet(kit, pairs, tile=420, samples=24, tmp_dir=None, cols=2):
    """pairs = [(root, ref_cell_number[, view_vector])]. Writes previews/<kit>__vs_ref.png: per module the cropped
    reference cell (left) and the render from the same kind of view (right)."""
    tmp = Path(tmp_dir) if tmp_dir else (m.ROOT / "previews" / "_tmp")
    tmp.mkdir(parents=True, exist_ok=True)
    full = _load_px(REF_DIR / "photo-detail.webp")
    H, W = full.shape[:2]
    gap = 8
    rows = math.ceil(len(pairs) / cols)
    pw = 2 * tile + gap
    sheet = np.ones((rows * (tile + gap) + gap, cols * pw + (cols + 1) * 3 * gap, 4), np.float32)
    sheet[..., :3] = .16
    for i, pr in enumerate(pairs):
        root, n = pr[0], pr[1]
        p = tmp / f"{kit}__{root.name.split('.')[-1]}__view.png"
        if len(pr) > 2 and pr[2]:
            view_render(root, p, tile, samples, view=pr[2])
        else:
            view_render(root, p, tile, samples)
        rend = _load_px(p)
        r, cc = (n - 1) // 4, (n - 1) % 4
        ch, cw = H / 4, W / 4
        y1 = H - int(round(r * ch)); y0 = H - int(round((r + 1) * ch))
        ref = _resize(full[y0:y1, int(round(cc * cw)):int(round((cc + 1) * cw))], tile, tile)
        rr, k = i // cols, i % cols
        y = sheet.shape[0] - (rr + 1) * (tile + gap)
        x = 3 * gap + k * (pw + 3 * gap)
        sheet[y:y + tile, x:x + tile] = ref
        sheet[y:y + tile, x + tile + gap:x + 2 * tile + gap] = rend[:tile, :tile]
    out = m.ROOT / "previews" / f"{kit}__vs_ref.png"
    _save_png(sheet, out)
    print("VS_REF", out, flush=True)
    return out
