"""Shared helpers for the MOTION / COLOR / ICON prop kits (props_motion.py, props_color.py, props_icon.py).

Sits on top of market_core (never changes it):
- materials: preset PBR with JPEG-only maps, array-driven PBR (labels, signs, atlases, alpha cut-outs),
  tinted materials (shared greyscale detail texture x baseColorFactor -> one texture for many colours)
- 2D raster canvas: anti-aliased circles / capsules / polygons / text (Blender's built-in font rasterised
  from its own triangles), enamel wear
- geometry: extruded outlines (prism), polar discs with sector holes (film reels), lathe, ribbons, rods
- finishing: modifiers applied and meshes merged per (parent, material) to keep draw calls low; tri counts
- check renders: arbitrary camera shots at a given frame (toggle clips open)
"""
import sys, math
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402

ROOT = m.ROOT
PREV = ROOT / "previews"
TEX = m.TEX_DIR
TAU = math.tau
smooth = m._smooth


# ---------------------------------------------------------------- noise on rectangles

def noise(h, w, cells, rng, octaves=4, sx=1, sy=1, gain=.5):
    n = max(h, w)
    return m.fbm(n, cells, rng, octaves, sx, sy, gain)[:h, :w]


# ---------------------------------------------------------------- image + material

def save_img(name, arr, non_color=False, alpha=None, quality=88):
    arr = np.asarray(arr, np.float32)
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), np.float32)
    if arr.ndim == 2:
        rgba[..., :3] = arr[..., None]
    else:
        rgba[..., :3] = arr[..., :3]
    if alpha is not None:
        rgba[..., 3] = alpha
    rgba = np.clip(rgba, 0, 1)
    png = alpha is not None
    img = bpy.data.images.new(name, w, h, alpha=png, float_buffer=False)
    img.pixels.foreach_set(np.flipud(rgba).ravel())
    img.filepath_raw = str(TEX / f"{name}.{'png' if png else 'jpg'}")
    img.file_format = "PNG" if png else "JPEG"
    try:
        img.save(quality=quality) if not png else img.save()
    except TypeError:
        img.save()
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def _rejpeg(img):
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    new = save_img(img.name + "_j", np.flipud(px)[..., :3], non_color=img.colorspace_settings.name == "Non-Color")
    try:
        p = Path(img.filepath_raw)
        if p.suffix == ".png":
            p.unlink()
    except OSError:
        pass
    return new


def pmat(name, kind, color=None, size=256, seed=1, metal=0.0, normal=.5, rough_scale=1.0, alpha=None):
    """market_core.pbr preset, every map stored as JPEG (normal too) to keep the GLB small."""
    mt = m.pbr(name, kind, color=color, metallic=metal, seed=seed, size=size, normal=normal,
               rough_scale=rough_scale, alpha=alpha)
    nt = mt.node_tree
    bs = nt.nodes.get("Principled BSDF")
    for nd in list(nt.nodes):
        if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.file_format == "PNG":
            nd.image = _rejpeg(nd.image)
    for lk in list(nt.links):
        if lk.to_socket == bs.inputs["Roughness"] and lk.from_node.type == "TEX_IMAGE":
            img = lk.from_node.image
            w, h = img.size
            px = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            rough = np.flipud(px.reshape(h, w, 4))[..., 0]
            _link_orm(nt, bs, img.name.replace("_rough", "") + "_orm", rough, bs.inputs["Metallic"].default_value)
            nt.nodes.remove(lk.from_node)
            break
    return mt


def _link_orm(nt, bs, name, rough, metal):
    """One RGB JPEG: R=1 (occlusion), G=roughness, B=metallic -> exported as-is as metallicRoughnessTexture
    (a separate greyscale roughness image would be repacked by the exporter into a PNG)."""
    rough = np.asarray(rough, float)
    h, w = rough.shape
    orm = np.ones((h, w, 3))
    orm[..., 1] = np.clip(rough, .04, 1)
    orm[..., 2] = np.clip(np.broadcast_to(metal, (h, w)), 0, 1)
    t = _tex(nt, save_img(name, orm, True))
    sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t.outputs["Color"], sp.inputs[0])
    nt.links.new(sp.outputs[1], bs.inputs["Roughness"])
    nt.links.new(sp.outputs[2], bs.inputs["Metallic"])


def _bsdf(name):
    mt = bpy.data.materials.new(name)
    mt.use_nodes = True
    nt = mt.node_tree
    return mt, nt, nt.nodes.get("Principled BSDF")


def _tex(nt, img):
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = img
    return n


def _blend(mt, clip=False):
    try:
        mt.surface_render_method = "DITHERED" if clip else "BLENDED"
    except Exception:
        mt.blend_method = "CLIP" if clip else "BLEND"


def normal_img(name, h, strength=.5):
    return save_img(name + "_normal", m._normal_from_height(np.asarray(h, np.float64), strength), True)


def arr_mat(name, alb, rough=.5, h=None, metal=0.0, normal=.5, alpha=None, clip=False, emission=None):
    """Material from generated arrays. rough / metal: scalar or HxW. alpha: HxW (PNG RGBA albedo).
    clip=True -> alpha mask (glTF MASK), else alpha blend. emission=(strength) uses the albedo as emission."""
    tag = name.replace(" ", "_").replace("/", "_")
    mt, nt, bs = _bsdf(name)
    ia = _tex(nt, save_img(tag + "_albedo", alb, alpha=alpha))
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    if alpha is not None:
        if clip:
            rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"
            nt.links.new(ia.outputs["Alpha"], rd.inputs[0])
            nt.links.new(rd.outputs[0], bs.inputs["Alpha"])
        else:
            nt.links.new(ia.outputs["Alpha"], bs.inputs["Alpha"])
        _blend(mt, clip)
    if np.ndim(rough) == 2 or np.ndim(metal) == 2:
        hw = (rough if np.ndim(rough) == 2 else metal).shape
        _link_orm(nt, bs, tag + "_orm", np.broadcast_to(rough, hw), metal)
    else:
        bs.inputs["Roughness"].default_value = float(rough)
        bs.inputs["Metallic"].default_value = float(metal)
    if h is not None and normal:
        inn = _tex(nt, normal_img(tag, h, normal))
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    if emission:
        nt.links.new(ia.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emission
    a = np.asarray(alb).reshape(-1, 3).mean(0)
    mt.diffuse_color = (*np.clip(a, 0, 1), 1)
    return mt


def tint(name, color, rough=.5, metal=0.0, detail=None, nrm=None, alpha=None, emission=None, rough_img=None):
    """Colour x shared greyscale detail image (exported as baseColorTexture + baseColorFactor).
    nrm: shared normal image. Many colours -> one texture set."""
    mt, nt, bs = _bsdf(name)
    if detail is not None:
        it = _tex(nt, detail)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        a = [s for s in mix.inputs if s.identifier == "A_Color"][0]
        b = [s for s in mix.inputs if s.identifier == "B_Color"][0]
        b.default_value = (*color, 1)
        nt.links.new(it.outputs["Color"], a)
        out = [s for s in mix.outputs if s.identifier == "Result_Color"][0]
        nt.links.new(out, bs.inputs["Base Color"])
    else:
        bs.inputs["Base Color"].default_value = (*color, 1)
    if rough_img is not None:
        ir = _tex(nt, rough_img)
        nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    else:
        bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if nrm is not None:
        inn = _tex(nt, nrm)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        _blend(mt)
    if emission is not None:
        bs.inputs["Emission Color"].default_value = (*emission[0], 1)
        bs.inputs["Emission Strength"].default_value = emission[1]
    mt.diffuse_color = (*color, 1)
    return mt


def glass(name, color=(.85, .9, .88), alpha=.22, rough=.05, detail=None):
    mt = tint(name, color, rough, 0.0, detail=detail, alpha=alpha)
    bs = mt.node_tree.nodes.get("Principled BSDF")
    try:
        bs.inputs["IOR"].default_value = 1.5
    except KeyError:
        pass
    return mt


def flat(name, color, metal=0.0, rough=.5, alpha=None, emission=None):
    return m.flat(name, color, metal, rough, alpha, emission)


# ---------------------------------------------------------------- 2D canvas (pixel coords, y down)

_TEXT_CACHE = {}


def _text_tris(txt, bold=0.0):
    key = (txt, bold)
    if key in _TEXT_CACHE:
        return _TEXT_CACHE[key]
    cu = bpy.data.curves.new("_txt", "FONT")
    cu.body = txt
    cu.offset = bold
    cu.resolution_u = 6
    ob = bpy.data.objects.new("_txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    co = np.array([v.co[:2] for v in me.vertices]) if len(me.vertices) else np.zeros((0, 2))
    tri = np.array([t.vertices[:] for t in me.loop_triangles], int) if len(me.loop_triangles) else np.zeros((0, 3), int)
    out = co[tri] if len(tri) else np.zeros((0, 3, 2))
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    _TEXT_CACHE[key] = out
    return out


class Canvas:
    """Layered raster: rgb, height, rough, metal, alpha. Coverage functions return full-size arrays 0..1."""

    def __init__(self, w, h, bg=(1, 1, 1), rough=.5, metal=0.0, alpha=1.0, height=0.0):
        self.w, self.h = w, h
        self.rgb = np.ones((h, w, 3)) * np.array(bg, float)
        self.hgt = np.full((h, w), float(height))
        self.rough = np.full((h, w), float(rough))
        self.metal = np.full((h, w), float(metal))
        self.alpha = np.full((h, w), float(alpha))
        yy, xx = np.mgrid[0:h, 0:w]
        self.X = xx + .5
        self.Y = yy + .5

    # coverage primitives ----------------------------------------------------
    def circle(self, c, r):
        d = np.hypot(self.X - c[0], self.Y - c[1])
        return np.clip(r - d + .5, 0, 1)

    def ring(self, c, r, w):
        d = np.abs(np.hypot(self.X - c[0], self.Y - c[1]) - r)
        return np.clip(w / 2 - d + .5, 0, 1)

    def capsule(self, p0, p1, r):
        p0 = np.array(p0, float); p1 = np.array(p1, float)
        d = p1 - p0
        L2 = max(d @ d, 1e-9)
        t = np.clip(((self.X - p0[0]) * d[0] + (self.Y - p0[1]) * d[1]) / L2, 0, 1)
        dist = np.hypot(self.X - p0[0] - t * d[0], self.Y - p0[1] - t * d[1])
        return np.clip(r - dist + .5, 0, 1)

    def polyline(self, pts, r):
        c = np.zeros((self.h, self.w))
        for a, b in zip(pts, pts[1:]):
            c = np.maximum(c, self.capsule(a, b, r))
        return c

    def rect(self, x0, y0, x1, y1, rad=0.0):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hx, hy = abs(x1 - x0) / 2 - rad, abs(y1 - y0) / 2 - rad
        qx = np.abs(self.X - cx) - hx
        qy = np.abs(self.Y - cy) - hy
        d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rad
        return np.clip(.5 - d, 0, 1)

    def poly(self, pts, ss=4):
        pts = np.asarray(pts, float)
        out = np.zeros((self.h, self.w))
        x0 = max(int(math.floor(pts[:, 0].min())) - 1, 0); x1 = min(int(math.ceil(pts[:, 0].max())) + 1, self.w)
        y0 = max(int(math.floor(pts[:, 1].min())) - 1, 0); y1 = min(int(math.ceil(pts[:, 1].max())) + 1, self.h)
        if x1 <= x0 or y1 <= y0:
            return out
        xs = x0 + (np.arange((x1 - x0) * ss) + .5) / ss
        ys = y0 + (np.arange((y1 - y0) * ss) + .5) / ss
        X, Y = np.meshgrid(xs, ys)
        inside = np.zeros(X.shape, bool)
        n = len(pts)
        for i in range(n):
            xa, ya = pts[i]; xb, yb = pts[(i + 1) % n]
            if ya == yb:
                continue
            cond = ((ya > Y) != (yb > Y)) & (X < (xb - xa) * (Y - ya) / (yb - ya) + xa)
            inside ^= cond
        out[y0:y1, x0:x1] = inside.reshape(y1 - y0, ss, x1 - x0, ss).mean((1, 3))
        return out

    def tris(self, tris, ss=3):
        """Union of triangles (N,3,2) in pixel coords."""
        out = np.zeros((self.h, self.w))
        if not len(tris):
            return out
        x0 = max(int(math.floor(tris[..., 0].min())) - 1, 0); x1 = min(int(math.ceil(tris[..., 0].max())) + 1, self.w)
        y0 = max(int(math.floor(tris[..., 1].min())) - 1, 0); y1 = min(int(math.ceil(tris[..., 1].max())) + 1, self.h)
        if x1 <= x0 or y1 <= y0:
            return out
        W, H = (x1 - x0) * ss, (y1 - y0) * ss
        hit = np.zeros((H, W), bool)
        for t in tris:
            tx = (t[:, 0] - x0) * ss; ty = (t[:, 1] - y0) * ss
            bx0 = max(int(tx.min()), 0); bx1 = min(int(tx.max()) + 2, W)
            by0 = max(int(ty.min()), 0); by1 = min(int(ty.max()) + 2, H)
            if bx1 <= bx0 or by1 <= by0:
                continue
            X, Y = np.meshgrid(np.arange(bx0, bx1) + .5, np.arange(by0, by1) + .5)
            (ax, ay), (bx, by), (cx, cy) = zip(tx, ty)
            e0 = (bx - ax) * (Y - ay) - (by - ay) * (X - ax)
            e1 = (cx - bx) * (Y - by) - (cy - by) * (X - bx)
            e2 = (ax - cx) * (Y - cy) - (ay - cy) * (X - cx)
            ins = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
            hit[by0:by1, bx0:bx1] |= ins
        out[y0:y1, x0:x1] = hit.reshape(y1 - y0, ss, x1 - x0, ss).mean((1, 3))
        return out

    def text(self, txt, x, y, cap, align="center", bold=0.0, condense=1.0, rot=0.0):
        """Text with cap height `cap` px; (x, y) = anchor at the vertical middle of the caps."""
        ref = _text_tris("H", bold)
        capu = ref[..., 1].max() - ref[..., 1].min()
        tr = _text_tris(txt, bold).copy()
        if not len(tr):
            return np.zeros((self.h, self.w))
        s = cap / capu
        gx = tr[..., 0] * s * condense
        gy = -(tr[..., 1] - capu / 2) * s
        if align == "center":
            gx -= (gx.min() + gx.max()) / 2
        elif align == "right":
            gx -= gx.max()
        else:
            gx -= gx.min()
        if rot:
            ca, sa = math.cos(rot), math.sin(rot)
            gx, gy = gx * ca - gy * sa, gx * sa + gy * ca
        tr[..., 0] = gx + x
        tr[..., 1] = gy + y
        return self.tris(tr)

    # painting -----------------------------------------------------------------
    def paint(self, cov, color=None, h=None, rough=None, metal=None, alpha=None, opacity=1.0):
        a = np.clip(cov * opacity, 0, 1)
        if color is not None:
            self.rgb = self.rgb * (1 - a[..., None]) + np.array(color, float) * a[..., None]
        if h is not None:
            self.hgt = self.hgt * (1 - a) + h * a
        if rough is not None:
            self.rough = self.rough * (1 - a) + rough * a
        if metal is not None:
            self.metal = self.metal * (1 - a) + metal * a
        if alpha is not None:
            self.alpha = self.alpha * (1 - a) + alpha * a
        return self

    def grime(self, rng, amount=.2, cells=4, tint=(.25, .2, .14)):
        g = noise(self.h, self.w, cells, rng, 5)
        self.rgb = self.rgb * (1 - amount * g[..., None]) + np.array(tint) * amount * .3 * g[..., None]
        self.rough = np.clip(self.rough + .15 * amount * g, 0, 1)
        return self


def worn_paint(n, rng, color=(.3, .33, .3)):
    """Hammertone / factory paint on small machines: fine orange-peel, sparse small chips to dark primer,
    soft handling grime. (Registered as preset 'mci_worn_paint'; market_core presets stay untouched.)"""
    f = m.fbm
    paint = m._col(color) * (.9 + .14 * f(n, 8, rng, 4)[..., None])
    hammer = f(n, 48, rng, 2)
    paint = paint * (.94 + .1 * hammer[..., None])
    chipv = f(n, 14, rng, 5)
    chip = smooth(chipv, .695, .71)
    halo = np.clip(smooth(chipv, .64, .695) - chip, 0, 1)
    under = m._mix(m._col((.07, .065, .06)), m._col((.30, .15, .07)), smooth(f(n, 30, rng, 3), .55, .7))
    grime = smooth(f(n, 3, rng, 5), .35, .9)
    alb = m._mix(paint * (1 - .18 * halo[..., None]), under, chip)
    alb = alb * (1 - .22 * grime[..., None])
    sc = m._scratches(n, rng, 40)
    alb = alb * (1 - .12 * sc[..., None]) + .05 * sc[..., None]
    rough = .42 + .18 * grime + .35 * chip + .1 * sc - .05 * hammer
    return alb, rough, hammer * .35 - chip * .6 - sc * .1


m.PRESETS["mci_worn_paint"] = worn_paint


def enamel_wear(cv, rng, amount=1.0, edge=None, iron=True, cells=7, base_rough=.18, under=(.10, .08, .06)):
    """Chip vitreous enamel on a Canvas: chips to dark iron with rust halos, yellowing, scratches.
    edge: HxW 0..1 'near edge' mask that raises chip probability."""
    h, w = cv.h, cv.w
    v = noise(h, w, cells, rng, 6)
    th = .67 - .07 * amount
    if edge is not None:
        v = v + .16 * edge * amount
    chip = smooth(v, th, th + .02)
    halo = np.clip(smooth(v, th - .07, th) - chip, 0, 1)
    yel = noise(h, w, 2, rng, 3)
    cv.rgb = cv.rgb * (1 - .12 * yel[..., None]) + np.array((.10, .07, .0)) * .12 * yel[..., None]
    if iron:
        rust = np.array((.42, .19, .07))
        cv.rgb = cv.rgb * (1 - .55 * halo[..., None]) + rust * .55 * halo[..., None]
        ir = noise(h, w, 25, rng, 3)
        col = np.stack([.08 + .3 * ir, .07 + .12 * ir, .06 + .03 * ir], -1)
        cv.rgb = cv.rgb * (1 - chip[..., None]) + col * chip[..., None]
    else:
        cv.rgb = cv.rgb * (1 - .2 * halo[..., None])
        cv.rgb = cv.rgb * (1 - chip[..., None]) + np.array(under) * chip[..., None]
    cv.rough = np.clip(base_rough + .1 * yel, 0, 1) * (1 - chip) + .75 * chip
    cv.metal = cv.metal * (1 - chip)
    cv.hgt = cv.hgt - .6 * chip - .2 * halo
    sc = m._scratches(max(h, w), rng, int(40 * amount))[:h, :w]
    cv.rough = np.clip(cv.rough + .25 * sc, 0, 1)
    cv.rgb = cv.rgb * (1 - .15 * sc[..., None])
    return cv


def edge_mask(h, w, px=24):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    return np.clip(1 - d / px, 0, 1)


def canvas_mat(name, cv, normal=.5, alpha=False, clip=False, emission=None):
    return arr_mat(name, cv.rgb, cv.rough, cv.hgt, cv.metal if cv.metal.max() > 0 else 0.0, normal,
                   cv.alpha if alpha else None, clip, emission)


# ---------------------------------------------------------------- geometry

def _place(o, center, rotm, parent):
    """Local placement (coordinates are in the parent's space, like market_core children)."""
    o.matrix_basis = Matrix.Translation(Vector(center)) @ rotm.to_4x4()
    if parent:
        o.parent = parent
    return o


def spline(pts, n=8):
    """Catmull-Rom through pts (n samples per segment)."""
    P = [Vector(p) for p in pts]
    out = []
    for i in range(len(P) - 1):
        p0 = P[i - 1] if i > 0 else P[i]; p1 = P[i]; p2 = P[i + 1]
        p3 = P[i + 2] if i + 2 < len(P) else P[i + 1]
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1])
    return [tuple(v) for v in out]


def quad(name, corners, mat, parent=None, rect=(0, 0, 1, 1)):
    """Single quad; corners = bottom-left, bottom-right, top-right, top-left; UV = atlas rect."""
    u0, v0, u1, v1 = rect
    return mesh(name, corners, [(0, 1, 2, 3)], mat, parent, fuvs=[[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])


def rim(name, R, tube, mat, parent=None, loc=(0, 0, 0), axis="Z", segs=48, sides=6):
    """Torus as an open lathe (cheaper than primitive torus)."""
    prof = [(R + tube * math.cos(a), tube * math.sin(a)) for a in [TAU * k / sides for k in range(sides + 1)]]
    return lathe(name, prof, mat, parent, segs=segs, loc=loc, axis=axis, uvsize=.05)


def mesh(name, verts, faces, mats, parent=None, uvs=None, fuvs=None, fmat=None, smooth=False, uv=.15,
         weld=False, bev=0.0):
    """uvs: per-vertex (u,v). fuvs: per-face list of per-corner (u,v). fmat: per-face material index."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if uvs is not None or fuvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        for pi, poly in enumerate(me.polygons):
            for k, li in enumerate(poly.loop_indices):
                lay.data[li].uv = fuvs[pi][k] if fuvs is not None else uvs[me.loops[li].vertex_index]
    if fmat is not None:
        for p, i in zip(me.polygons, fmat):
            p.material_index = i
    if weld:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    for mt in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(mt)
    if parent:
        o.parent = parent
    if uvs is None and fuvs is None and uv:
        m.uv_box(o, uv)
    if bev:
        m.bevel(o, bev)
    return o


def box(name, loc, size, mat, parent=None, bev=.002, rot=(0, 0, 0), uv=.15):
    return m.box(name, loc, size, mat, parent, bev=bev, rot=rot, uv=uv)


def blk(name, lo, hi, mat, parent=None, bev=.002, uv=.15):
    lo, hi = Vector(lo), Vector(hi)
    return m.box(name, tuple((lo + hi) / 2), tuple(hi - lo), mat, parent, bev=bev, uv=uv)


def cyl(name, loc, r, depth, mat, parent=None, axis="Z", verts=24, bev=.001, uv=.15, rot=None):
    return m.cyl(name, loc, r, depth, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv, rot=rot)


def rod(name, p0, p1, r, mat, parent=None, verts=8, bev=0.0, uv=.1):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = m.cyl(name, (0, 0, 0), r, d.length, mat, None, verts=verts, bev=bev, uv=uv)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return _place(o, (p0 + p1) / 2, q.to_matrix(), parent)


def lathe(name, prof, mat, parent=None, segs=24, loc=(0, 0, 0), uvsize=.1, smooth=True, axis="Z", squash=(1, 1),
          cap_uv=None):
    """Revolve profile [(r, z), ...] around an axis through loc. axis Z (default), Y or X.
    cap_uv: if given, UV = planar projection (x, y)/cap_uv instead of cylindrical (labels on lids etc.)."""
    acc = [0.0]
    for a, b in zip(prof, prof[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    rmax = max(p[0] for p in prof) or .01
    circ = TAU * rmax
    verts, uvs, faces = [], [], []
    W = segs + 1
    for j, (r, z) in enumerate(prof):
        for i in range(W):
            a = TAU * i / segs
            x, y = r * math.cos(a) * squash[0], r * math.sin(a) * squash[1]
            if axis == "Z":
                p = (x, y, z)
            elif axis == "Y":
                p = (x, z, y)
            else:
                p = (z, x, y)
            verts.append((loc[0] + p[0], loc[1] + p[1], loc[2] + p[2]))
            uvs.append((.5 + x / cap_uv, .5 + y / cap_uv) if cap_uv else (i / segs * circ / uvsize, acc[j] / uvsize))
    for j in range(len(prof) - 1):
        for i in range(segs):
            f = (j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i)
            faces.append(f if axis != "Y" else f[::-1])
    return mesh(name, verts, faces, mat, parent, uvs=uvs, smooth=smooth, weld=True)


def prism(name, pts, thick, mats, parent=None, plane="XZ", rect=(0, 0, 1, 1), back_rect=None, bev=.0012,
          loc=(0, 0, 0), side_uv=.05, smooth=False):
    """Extrude a CCW 2D outline. plane XZ: a->x, b->z, thickness on Y, front face at -Y.
    plane XY: a->x, b->y, thickness on Z, front face at +Z. Front/back caps UV-mapped to atlas rects.
    mats: [front, back, side] (shorter lists reuse the last)."""
    mats = list(mats) if isinstance(mats, (list, tuple)) else [mats]
    n = len(pts)
    A = np.array(pts, float)
    amin, bmin = A.min(0); amax, bmax = A.max(0)
    sa, sb = max(amax - amin, 1e-9), max(bmax - bmin, 1e-9)

    def P(a, b, s):
        if plane == "XZ":
            return (loc[0] + a, loc[1] + s * thick / 2, loc[2] + b)
        return (loc[0] + a, loc[1] + b, loc[2] - s * thick / 2)

    def U(a, b, r):
        return (r[0] + (a - amin) / sa * (r[2] - r[0]), r[1] + (b - bmin) / sb * (r[3] - r[1]))
    verts = [P(a, b, -1) for a, b in pts] + [P(a, b, 1) for a, b in pts]
    faces, fuvs, fm = [], [], []
    faces.append(list(range(n))); fuvs.append([U(a, b, rect) for a, b in pts]); fm.append(0)
    br = back_rect or rect
    faces.append(list(range(2 * n - 1, n - 1, -1))); fuvs.append([U(*pts[i - n], br) for i in range(2 * n - 1, n - 1, -1)])
    fm.append(min(1, len(mats) - 1))
    s = 0.0
    for i in range(n):
        j = (i + 1) % n
        L = math.hypot(pts[j][0] - pts[i][0], pts[j][1] - pts[i][1])
        faces.append([i, n + i, n + j, j])
        fuvs.append([(s / side_uv, 0), (s / side_uv, thick / side_uv), ((s + L) / side_uv, thick / side_uv), ((s + L) / side_uv, 0)])
        fm.append(min(2, len(mats) - 1))
        s += L
    o = mesh(name, verts, faces, mats, parent, fuvs=fuvs, fmat=fm, smooth=smooth)
    if bev:
        m.bevel(o, bev, 1)
    return o


def polar_disc(name, radii, angles, hole, thick, mat, parent=None, loc=(0, 0, 0), axis="Y", uvsize=.1, bev=0.0):
    """Annular disc built on a polar grid; faces where hole(r_mid, a_mid) is True are left open
    (crisp sector cut-outs, as on film reels). Solidified to `thick`. axis = disc normal."""
    verts, faces, uvs = [], [], []
    na = len(angles)
    for r in radii:
        for a in angles:
            x, y = r * math.cos(a), r * math.sin(a)
            if axis == "Y":
                verts.append((loc[0] + x, loc[1], loc[2] + y))
            elif axis == "Z":
                verts.append((loc[0] + x, loc[1] + y, loc[2]))
            else:
                verts.append((loc[0], loc[1] + x, loc[2] + y))
            uvs.append((.5 + x / uvsize, .5 + y / uvsize))
    for j in range(len(radii) - 1):
        rm = (radii[j] + radii[j + 1]) / 2
        for i in range(na):
            i2 = (i + 1) % na
            a0 = angles[i]; a1 = angles[i2] if i2 else angles[0] + TAU
            if hole(rm, (a0 + a1) / 2 % TAU):
                continue
            f = (j * na + i, j * na + i2, (j + 1) * na + i2, (j + 1) * na + i)
            faces.append(f if axis != "Y" else f[::-1])
    o = mesh(name, verts, faces, mat, parent, uvs=uvs, weld=True)
    sm = o.modifiers.new("thickness", "SOLIDIFY")
    sm.thickness = thick
    sm.offset = 0
    if bev:
        m.bevel(o, bev, 1)
    return o


def ribbon(name, pts, ups, width, mat, parent=None, tile=None, smooth=True, v0=0.0, along_u=False):
    """Flat strip through pts; ups = across-width direction per point. UV: u across (0..1), v = length/tile
    (along_u=True swaps: u = length/tile, v across)."""
    tile = tile or width
    verts, uvs, faces = [], [], []
    s = v0
    for i, (p, u) in enumerate(zip(pts, ups)):
        p, u = Vector(p), Vector(u).normalized()
        if i:
            s += (p - Vector(pts[i - 1])).length
        verts += [tuple(p - u * width / 2), tuple(p + u * width / 2)]
        uvs += [(s / tile, 0), (s / tile, 1)] if along_u else [(0, s / tile), (1, s / tile)]
    for i in range(len(pts) - 1):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    return mesh(name, verts, faces, mat, parent, uvs=uvs, smooth=smooth)


def grid_surface(name, nu, nv, fn, mat, parent=None, uvfn=None, smooth=True):
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            verts.append(fn(u, v))
            uvs.append(uvfn(u, v) if uvfn else (u, v))
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
    return mesh(name, verts, faces, mat, parent, uvs=uvs, smooth=smooth)


def screw(name, loc, r, mat, parent=None, axis="Y", h=None, slot=True):
    o = m.cyl(name, loc, r, h or r * .55, mat, parent, axis=axis, verts=10, bev=r * .25, uv=.05)
    return o


def rounded_rect(w, h, r, seg=4, cx=0.0, cy=0.0):
    pts = []
    for (qx, qy, a0) in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + qx + r * math.cos(a), cy + qy + r * math.sin(a)))
    return pts


def circle_pts(r, n=32, cx=0.0, cy=0.0, a0=0.0):
    return [(cx + r * math.cos(a0 + TAU * i / n), cy + r * math.sin(a0 + TAU * i / n)) for i in range(n)]


# ---------------------------------------------------------------- finishing

def finalize(root, keep=()):
    """Apply modifiers / convert curves, then join mesh children per (parent, material set)."""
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
        if o.name in keep:
            continue
        mn = "|".join(sorted(mt.name for mt in o.data.materials if mt)) or "none"
        groups.setdefault((o.parent.name, mn), []).append(o)
    for (pn, mn), objs in groups.items():
        if len(objs) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active if len(objs) > 1 else objs[0]
        o.name = f"{short} ~ {mn.split('|')[0]}" + ("" if pn == root.name else f" @ {pn.split('.')[-1]}")
        # bake rotation/scale into the mesh so bounds (manifest size) are tight
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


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


# ---------------------------------------------------------------- check renders

def threads(n=6):
    s = bpy.context.scene
    s.render.threads_mode = "FIXED"
    s.render.threads = n


def shot(fname, look, cam_loc, lens=50, res=(900, 900), samples=24, frame=1):
    s = bpy.context.scene
    s.frame_set(frame)
    cam = s.camera
    cam.data.lens = lens
    cam.data.clip_start = .005
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = str(PREV / fname)
    bpy.ops.render.render(write_still=True)
    print("SHOT", s.render.filepath, flush=True)


def shot_root(kit, root_name, dirv=(.55, -1.1, .55), dist=1.0, lens=50, res=(900, 900), suffix="", frame=1,
              look_z=.5, samples=24):
    r = bpy.data.objects[root_name]
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    lo, hi = m.bounds(r)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * look_z))
    size = max(hi[i] - lo[i] for i in range(3))
    d = Vector(dirv).normalized()
    cam = c + d * size * 1.9 * dist * (lens / 50)
    shot(f"{kit}__{root_name.split('.')[-1]}{suffix}.png", c, cam, lens, res, samples, frame)


def studio_dev(world=(.93, .90, .84)):
    """Minimal studio (camera, sun, floor) for dev renders without export."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.use_denoising = True
    s.view_settings.view_transform = "AgX"
    w = s.world or bpy.data.worlds.new("World")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .9
    cd = bpy.data.cameras.new("dev cam")
    cam = bpy.data.objects.new("dev cam", cd)
    s.collection.objects.link(cam)
    s.camera = cam
    ld = bpy.data.lights.new("dev sun", "SUN")
    ld.energy = 3.2
    lo = bpy.data.objects.new("dev sun", ld)
    s.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    me = bpy.data.meshes.new("dev floor")
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=40); bm.to_mesh(me)
    fo = bpy.data.objects.new("dev floor", me); s.collection.objects.link(fo)
    fo.data.materials.append(m.flat("dev floor", (.8, .78, .74), 0, .9))
    threads()
    return s


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return a


# ---------------------------------------------------------------- export guards

def snapshot(roots):
    """Rest transforms of every part empty (the glTF NLA export can leave nested animated empties displaced)."""
    return {o.name: (o.location.copy(), o.rotation_euler.copy(), o.scale.copy())
            for r in roots for o in r.children_recursive if o.type == "EMPTY"}


def restore(snap, kit=None):
    for n, (l, ro, sc) in snap.items():
        o = bpy.data.objects[n]
        o.location, o.rotation_euler, o.scale = l, ro, sc
    bpy.context.scene.frame_set(1)
    if kit:
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blend" / f"{kit}.blend"))


def overview(kit, roots, samples=24, res=(1400, 900)):
    """Whole-kit shot framed on the actual bounds (wider than market_core.preview's fixed framing)."""
    pts = [m.bounds(r) for r in roots]
    lo = [min(p[0][i] for p in pts) for i in range(3)]
    hi = [max(p[1][i] for p in pts) for i in range(3)]
    cen = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0.05))
    dist = max((hi[0] - lo[0]) * 1.15, (hi[1] - lo[1]) * 1.5)
    shot(f"{kit}_overview.png", cen, cen + Vector((.1, -.8, .75)).normalized() * dist, 35, res, samples, 1)
