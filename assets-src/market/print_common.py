"""Shared helpers for the GRAPHIC and TYPE prop kits (props_graphic.py / props_type.py).

market_core 위에 얹는 인쇄·활자 키트 전용 도구 (market_core 동작은 바꾸지 않는다):
- 글자 래스터라이저: Blender FONT 곡선을 삼각형으로 바꿔 numpy 로 그려 텍스처에 찍는다 (상표 없는 일반 글자).
- 아틀라스: 한 장의 1024 텍스처에 포스터·신문·엽서·라벨 등을 모아 그리고, 사각형 이름으로 UV 를 건다.
- 형상: 단면 압출(prism), 회전체(lathe), 매개곡면(surface), 상자 묶음(boxes), UV 지정 사각형(quad),
  양각 글자 메시(text_relief, 활자처럼 좌우 반전).
- 재질: market_core.pbr 래퍼 (노멀까지 JPEG 로 다시 저장해 GLB 용량 절약), 단색, 아틀라스, 알파 마스크.
- 마무리: 모디파이어 적용 + (부모, 재질)별 병합, 삼각형 집계, 변형별 썸네일 → 한 장의 시트.
"""
import sys, math, os
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402

ROOT = m.ROOT
PREV = ROOT / "previews"
FONTS = Path("C:/Windows/Fonts")


# ---------------------------------------------------------------- materials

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
    bpy.data.images.remove(img)
    return new


def _jpeg_all(mm):
    for nd in mm.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.file_format == "PNG":
            nd.image = _resave_jpeg(nd.image)


@m.preset
def print_paint(n, rng, color=(.14, .22, .19)):
    """Machine enamel (presses, typewriters): satin paint, sparse small chips to dark iron, light grime."""
    paint = m._col(color) * (.9 + .14 * m.fbm(n, 8, rng, 4)[..., None])
    chip = m._smooth(m.fbm(n, 14, rng, 5), .76, .785)
    grime = m._smooth(m.fbm(n, 3, rng, 4), .5, .85)
    alb = m._mix(paint, m._col((.06, .055, .05)), chip) * (1 - .18 * grime[..., None])
    return alb, .38 + .3 * chip + .15 * grime, (1 - chip) * .25 + m.fbm(n, 60, rng, 2) * .05


@m.preset
def brushed(n, rng, color=(.62, .62, .60)):
    """Ground / brushed machine steel: fine streaks along texture X, faint oily grime, few scratches."""
    streak = m.fbm(n, 60, rng, 3, sx=.08, sy=6)
    grime = m._smooth(m.fbm(n, 3, rng, 4), .55, .9)
    sc = m._scratches(n, rng, 25)
    alb = m._col(color) * (.88 + .18 * streak[..., None]) * (1 - .22 * grime[..., None])
    return alb, .28 + .12 * streak + .2 * grime + .1 * sc, streak * .15 - sc * .1


_PCACHE = {}


def P(name, kind, color=None, size=256, seed=1, metallic=0.0, normal=.5, rough=1.0):
    """Textured PBR (market_core preset), all maps JPEG. Name prefix keeps texture files per kit."""
    key = (name, kind, tuple(color) if color else None, size, seed, metallic, normal, rough)
    if key in _PCACHE:
        return _PCACHE[key]
    mm = m.pbr(name, kind, color=color, metallic=metallic, seed=seed, size=size, normal=normal, rough_scale=rough)
    _jpeg_all(mm)
    _PCACHE[key] = mm
    return mm


_FCACHE = {}


def F(name, color, metallic=0.0, rough=.5, alpha=None, emission=None):
    key = name
    if key not in _FCACHE:
        _FCACHE[key] = m.flat(name, color, metallic, rough, alpha, emission)
    return _FCACHE[key]


def arrays_mat(name, alb, rough, h=None, metallic=0.0, normal=.6, alpha=None):
    """Material from generated arrays (albedo HxWx3, roughness HxW, optional height HxW).
    alpha → PNG albedo with alpha, exported as glTF alpha MASK (Math Round node)."""
    tag = name.replace(" ", "_").replace("/", "_")
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes.get("Principled BSDF")
    alb = np.clip(alb, 0, 1)
    ia = nt.nodes.new("ShaderNodeTexImage")
    if alpha is None:
        ia.image = _resave_jpeg(m._save(f"{tag}_albedo", alb, fmt="PNG"))
    else:
        hh, ww = alb.shape[:2]
        rgba = np.concatenate([alb, np.clip(alpha, 0, 1)[..., None]], -1).astype(np.float32)
        img = bpy.data.images.new(f"{tag}_albedo", ww, hh, alpha=True, float_buffer=False)
        img.pixels.foreach_set(np.flipud(rgba).ravel())
        img.filepath_raw = str(m.TEX_DIR / f"{tag}_albedo.png")
        img.file_format = "PNG"
        img.save()
        ia.image = img
        rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"
        nt.links.new(ia.outputs["Alpha"], rd.inputs[0])
        nt.links.new(rd.outputs[0], bs.inputs["Alpha"])
        try:
            mm.surface_render_method = "DITHERED"
        except Exception:
            pass
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    if np.ndim(rough) == 0:
        bs.inputs["Roughness"].default_value = float(rough)
    else:
        ir = nt.nodes.new("ShaderNodeTexImage")
        ir.image = _resave_jpeg(m._save(f"{tag}_rough", np.clip(rough, .04, 1), True, "PNG"))
        ir.image.colorspace_settings.name = "Non-Color"
        nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if h is not None and normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = _resave_jpeg(m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "PNG"))
        inn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    mm.diffuse_color = (*np.clip(alb.reshape(-1, 3).mean(0), 0, 1), 1)
    return mm


def clean_paper(name, color, size=256, seed=1, fibre=.07, fleck=0.0, normal=.35, rough=.86):
    """Paper / board without the big foxing blotches of the 'paper' preset (reads clean at small uv)."""
    rng = np.random.default_rng(seed)
    n = size
    fib = m.fbm(n, 40, rng, 3, sx=4, sy=.5)
    mot = m.fbm(n, 4, rng, 4)
    alb = np.ones((n, n, 3)) * np.array(color)
    alb *= (1 - fibre / 2 + fibre * fib)[..., None] * (1 - .05 * mot)[..., None]
    if fleck:
        fl = m._smooth(m.fbm(n, 90, rng, 2), .74, .8) * fleck
        alb = alb * (1 - fl[..., None] * .5)
    return arrays_mat(name, alb, rough + .06 * fib, h=fib * .3 + mot * .1, normal=normal)


def preset_arrays(kind, size, seed, color=None):
    rng = np.random.default_rng(seed)
    fn = m.PRESETS[kind]
    return fn(size, rng, color) if color else fn(size, rng)


# ---------------------------------------------------------------- text rasteriser (FONT curve → triangles → numpy)

_FONTS = {}


def font(key):
    """'sans' = Blender built-in, 'serif' / 'mono' / 'bold' / 'cond' = Windows system fonts when present."""
    if key in _FONTS:
        return _FONTS[key]
    files = {"serif": ["georgia.ttf", "times.ttf"], "serif_b": ["georgiab.ttf", "timesbd.ttf"],
             "mono": ["cour.ttf", "consola.ttf"], "bold": ["arialbd.ttf", "verdanab.ttf"],
             "cond": ["ARIALNB.TTF", "impact.ttf"], "garamond": ["GARA.TTF", "pala.ttf", "georgia.ttf"],
             "garamond_i": ["GARAIT.TTF", "palai.ttf", "georgiai.ttf"]}.get(key, [])
    f = None
    for fn in files:
        p = FONTS / fn
        if p.exists():
            try:
                f = bpy.data.fonts.load(str(p), check_existing=True)
                break
            except Exception:
                pass
    if f is None:
        f = bpy.data.fonts.load("<builtin>", check_existing=True)
    _FONTS[key] = f
    return f


def _text_object(s, fkey="sans", offset=0.0, extrude=0.0, res=4, spacing=1.0, align="LEFT"):
    cu = bpy.data.curves.new("tmp text", "FONT")
    cu.body = s
    cu.font = font(fkey)
    cu.size = 1.0
    cu.resolution_u = res
    cu.offset = offset
    cu.extrude = extrude
    cu.space_character = spacing
    cu.align_x = align
    ob = bpy.data.objects.new("tmp text", cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def text_tris(s, fkey="sans", offset=0.0, spacing=1.0):
    """2D triangles (N,3,2) of a filled text string, font units (size 1, baseline y=0)."""
    ob = _text_object(s, fkey, offset, 0.0, 3, spacing)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    co = np.array([v.co[:2] for v in me.vertices]) if len(me.vertices) else np.zeros((0, 2))
    tri = np.array([t.vertices[:] for t in me.loop_triangles], dtype=int) if len(me.loop_triangles) else np.zeros((0, 3), int)
    out = co[tri] if len(tri) else np.zeros((0, 3, 2))
    ev.to_mesh_clear()
    cu = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return out


def raster_tris(tris, scale, w, h, ox=0.0, oy=0.0, ss=3):
    """Coverage mask h×w of triangles; font unit → px via scale; (ox,oy) px origin of baseline-left (y down)."""
    W, H = w * ss, h * ss
    img = np.zeros((H, W), dtype=np.float32)
    for t in tris:
        p = np.empty((3, 2))
        p[:, 0] = (t[:, 0] * scale + ox) * ss
        p[:, 1] = (oy - t[:, 1] * scale) * ss
        x0 = max(int(np.floor(p[:, 0].min())), 0); x1 = min(int(np.ceil(p[:, 0].max())) + 1, W)
        y0 = max(int(np.floor(p[:, 1].min())), 0); y1 = min(int(np.ceil(p[:, 1].max())) + 1, H)
        if x0 >= x1 or y0 >= y1:
            continue
        ys, xs = np.mgrid[y0:y1, x0:x1]
        xs = xs + .5; ys = ys + .5
        (ax, ay), (bx, by), (cx, cy) = p
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d
        l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
        l3 = 1 - l1 - l2
        inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        img[y0:y1, x0:x1] = np.maximum(img[y0:y1, x0:x1], inside)
    return img.reshape(h, ss, w, ss).mean((1, 3))


_TCACHE = {}


def text_mask(s, px, fkey="sans", offset=0.0, spacing=1.0, mirror=False):
    """Coverage mask for a one-line string whose 1 font unit = px pixels. Returns (mask, baseline_row)."""
    key = (s, px, fkey, offset, spacing, mirror)
    if key in _TCACHE:
        return _TCACHE[key]
    tr = text_tris(s, fkey, offset, spacing)
    if not len(tr):
        out = (np.zeros((max(2, int(px * 1.25)), max(2, int(px * .4)))), int(px * .95))
        _TCACHE[key] = out
        return out
    xmin = min(0.0, tr[..., 0].min()); xmax = tr[..., 0].max()
    w = int(math.ceil((xmax - xmin) * px)) + 2
    h = int(math.ceil(px * 1.25)) + 2
    base = int(px * .95) + 1
    msk = raster_tris(tr, px, w, h, ox=1 - xmin * px, oy=base)
    if mirror:
        msk = msk[:, ::-1]
    _TCACHE[key] = (msk, base)
    return msk, base


def put_text(img, s, x, y, px, color, fkey="sans", align="left", alpha=1.0, mirror=False, spacing=1.0,
             offset=0.0, rot90=False, max_w=None):
    """Stamp text into HxWx3 img. (x,y) = baseline anchor in px (y down). align left|center|right.
    Returns drawn width in px."""
    msk, base = text_mask(s, px, fkey, offset, spacing, mirror)
    if max_w and msk.shape[1] > max_w:
        k = max_w / msk.shape[1]
        msk, base = text_mask(s, px * k, fkey, offset, spacing, mirror) if px * k > 3 else (msk[:, :max_w], base)
    if rot90:
        msk = np.rot90(msk)
        hh, ww = msk.shape
        x0, y0 = int(x - base), int(y - hh if align == "left" else y - hh / 2)
    else:
        hh, ww = msk.shape
        x0 = int(x - (ww / 2 if align == "center" else ww if align == "right" else 0))
        y0 = int(y - base)
    H, W = img.shape[:2]
    xs0, ys0 = max(0, x0), max(0, y0)
    xs1, ys1 = min(W, x0 + ww), min(H, y0 + hh)
    if xs0 >= xs1 or ys0 >= ys1:
        return ww
    a = msk[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0][..., None] * alpha
    sl = img[ys0:ys1, xs0:xs1]
    sl[:] = sl * (1 - a) + np.array(color) * a
    return ww


# ---------------------------------------------------------------- raster drawing primitives (y down, px)

def grid_xy(h, w):
    ys, xs = np.mgrid[0:h, 0:w]
    return xs + .5, ys + .5


def fill_rect(img, x0, y0, x1, y1, color, alpha=1.0):
    H, W = img.shape[:2]
    x0, x1 = int(max(0, min(x0, x1))), int(min(W, max(x0, x1)))
    y0, y1 = int(max(0, min(y0, y1))), int(min(H, max(y0, y1)))
    if x0 < x1 and y0 < y1:
        sl = img[y0:y1, x0:x1]
        sl[:] = sl * (1 - alpha) + np.array(color) * alpha


def blend(img, mask, color, alpha=1.0):
    a = np.clip(mask, 0, 1)[..., None] * alpha
    img[:] = img * (1 - a) + np.array(color) * a


def disc_mask(h, w, cx, cy, r, soft=1.0):
    xs, ys = grid_xy(h, w)
    d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
    return np.clip(r - d + .5 * soft, 0, soft) / soft


def ring_mask(h, w, cx, cy, r0, r1):
    xs, ys = grid_xy(h, w)
    d = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
    return np.clip(np.minimum(d - r0, r1 - d) + .5, 0, 1)


def poly_mask(h, w, pts, ss=2):
    """Convex or concave polygon (pixel coords) → coverage via fan triangulation even-odd."""
    pts = np.array(pts, float)
    W, H = w * ss, h * ss
    xs, ys = np.mgrid[0:H, 0:W][::-1]
    xs = xs + .5; ys = ys + .5
    P = pts * ss
    inside = np.zeros((H, W), bool)
    n = len(P)
    for i in range(n):
        (x1, y1), (x2, y2) = P[i], P[(i + 1) % n]
        cond = ((y1 > ys) != (y2 > ys))
        xint = (x2 - x1) * (ys - y1) / ((y2 - y1) + 1e-12) + x1
        inside ^= cond & (xs < xint)
    return inside.reshape(h, ss, w, ss).mean((1, 3))


def halftone(h, w, cell, value_fn, angle=.26, ox=0.0, oy=0.0):
    """Halftone dot mask: value_fn(x,y)→0..1 coverage at dot centres. Rotated screen."""
    xs, ys = grid_xy(h, w)
    ca, sa = math.cos(angle), math.sin(angle)
    u = (xs * ca + ys * sa) / cell
    v = (-xs * sa + ys * ca) / cell
    fu, fv = u - np.floor(u) - .5, v - np.floor(v) - .5
    cu, cv = np.floor(u) + .5, np.floor(v) + .5
    cx = (cu * ca - cv * sa) * cell + ox
    cy = (cu * sa + cv * ca) * cell + oy
    val = np.clip(value_fn(cx, cy), 0, 1)
    r = np.sqrt(val / math.pi) * 1.05
    d = np.sqrt(fu * fu + fv * fv)
    return np.clip((r - d) * cell + .5, 0, 1)


def paper_base(h, w, color, rng, fibre=.06, fox=.25):
    f = m.fbm(max(h, w), 40, rng, 3, sx=4, sy=.5)[:h, :w]
    fx = m._smooth(m.fbm(max(h, w), 8, rng, 4)[:h, :w], .66, .82)
    img = np.ones((h, w, 3)) * np.array(color)
    img *= (1 - fibre / 2 + fibre * f)[..., None]
    img = img * (1 - fox * .5 * fx[..., None]) + np.array((.10, .06, .02)) * fx[..., None] * fox * .35
    return img


def ink_texture(img, rng, amount=.12):
    """Uneven ink lay-down / paper show-through on an already printed region."""
    h, w = img.shape[:2]
    n = m.fbm(max(h, w), 30, rng, 3)[:h, :w]
    return img * (1 - amount / 2 + amount * n[..., None])


# ---------------------------------------------------------------- atlas

class Atlas:
    """One texture (N×N) holding many printed designs. rect(name) gives (u0,v0,u1,v1) for UVs."""

    def __init__(self, name, w=2048, h=1024, color=(.9, .88, .82)):
        self.name, self.W, self.H = name, w, h
        self.img = np.ones((h, w, 3)) * np.array(color)
        self.rough = np.full((h, w), .82)
        self.rects = {}
        self._x = self._y = self._row = 0
        self.mat = None

    def alloc(self, key, w, h):
        """Shelf packer; returns a view (h×w×3) to draw into."""
        if self._x + w > self.W:
            self._x = 0; self._y += self._row; self._row = 0
        if self._y + h > self.H:
            raise RuntimeError(f"atlas {self.name} full at {key}")
        x, y = self._x, self._y
        self._x += w + 2
        self._row = max(self._row, h + 2)
        self.rects[key] = (x, y, w, h)
        return self.img[y:y + h, x:x + w]

    def put(self, key, arr, rough=None):
        h, w = arr.shape[:2]
        v = self.alloc(key, w, h)
        v[:] = arr
        if rough is not None:
            x, y, _, _ = self.rects[key]
            self.rough[y:y + h, x:x + w] = rough

    def uv(self, key, sub=None):
        """(u0,v0,u1,v1) in glTF-friendly Blender UV (v up). sub = (fx0,fy0,fx1,fy1) fractions, y down."""
        x, y, w, h = self.rects[key]
        if sub:
            fx0, fy0, fx1, fy1 = sub
            x, y, w, h = x + fx0 * w, y + fy0 * h, (fx1 - fx0) * w, (fy1 - fy0) * h
        W, H = self.W, self.H
        return ((x + .5) / W, 1 - (y + h - .5) / H, (x + w - .5) / W, 1 - (y + .5) / H)

    def material(self, rough_default=None, metallic=0.0):
        self.mat = arrays_mat(self.name, self.img, self.rough if rough_default is None else rough_default,
                              metallic=metallic)
        return self.mat


# ---------------------------------------------------------------- geometry

def _place(o, center, rotm, parent):
    """Coordinates are in the parent's local space (same convention as market_core.box/cyl)."""
    o.parent = parent
    o.matrix_parent_inverse = Matrix()
    o.matrix_basis = Matrix.Translation(Vector(center)) @ rotm.to_4x4()
    return o


def mesh(name, verts, faces, mat_, parent=None, uvs=None, smooth=False, uv=.1, weld=False, loop_uvs=None,
         mat_idx=None, mats=None):
    """Mesh from lists. uvs = per-vertex; loop_uvs = per-face list of per-corner uvs; else cube projection."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if uvs is not None or loop_uvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        for pi, poly in enumerate(me.polygons):
            for k, li in enumerate(poly.loop_indices):
                lay.data[li].uv = loop_uvs[pi][k] if loop_uvs is not None else uvs[me.loops[li].vertex_index]
    if weld:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mats:
        for mm in mats:
            me.materials.append(mm)
        if mat_idx is not None:
            for p, i in zip(me.polygons, mat_idx):
                p.material_index = i
    elif mat_ is not None:
        me.materials.append(mat_)
    if parent:
        o.parent = parent
    if uvs is None and loop_uvs is None and uv:
        m.uv_box(o, uv)
    return o


def quad(name, center, size, mat_, parent=None, uvr=(0, 0, 1, 1), rot=(0, 0, 0), flipu=False):
    """Flat quad in local XY (normal +Z) centred at center, rotated by euler rot. uvr = (u0,v0,u1,v1)."""
    w, h = size[0] / 2, size[1] / 2
    u0, v0, u1, v1 = uvr
    if flipu:
        u0, u1 = u1, u0
    o = mesh(name, [(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [(0, 1, 2, 3)], mat_, None,
             uvs=[(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    o.rotation_euler = rot
    o.location = center
    bpy.context.view_layer.update()
    _apply_tf(o)
    if parent:
        o.parent = parent
    return o


def face_quad(name, center, size, facing, mat_, parent=None, uvr=(0, 0, 1, 1), up=None, flipu=False):
    """Quad whose normal = facing ('-Y','+Z','+X',...) — handy for labels on box faces. u→right, v→up."""
    rots = {"+Z": (0, 0, 0), "-Z": (math.pi, 0, 0), "-Y": (math.pi / 2, 0, 0), "+Y": (math.pi / 2, 0, math.pi),
            "+X": (math.pi / 2, 0, math.pi / 2), "-X": (math.pi / 2, 0, -math.pi / 2)}
    return quad(name, center, size, mat_, parent, uvr, rots[facing], flipu)


def _apply_tf(o):
    me = o.data
    me.transform(o.matrix_basis)
    o.matrix_basis = Matrix()


def boxes(name, items, mat_, parent=None, uv=.05, top_uvs=None, top_mat=None, mat_bottom=True):
    """Many axis-aligned boxes in one mesh. items = [(center, size, rotz?)].
    top_uvs: per-item (u0,v0,u1,v1) for the +Z face using a second material slot (top_mat)."""
    verts, faces, fidx, luv = [], [], [], []
    for it in items:
        c, s = it[0], it[1]
        rz = it[2] if len(it) > 2 else 0.0
        rx = it[3] if len(it) > 3 else 0.0
        R = (Matrix.Rotation(rz, 3, "Z") @ Matrix.Rotation(rx, 3, "X"))
        b = len(verts)
        for z in (-1, 1):
            for y in (-1, 1):
                for x in (-1, 1):
                    v = R @ Vector((x * s[0] / 2, y * s[1] / 2, z * s[2] / 2))
                    verts.append(tuple(Vector(c) + v))
        fl = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        for k, f in enumerate(fl):
            if k == 0 and not mat_bottom:
                continue
            faces.append(tuple(b + i for i in f))
            fidx.append(1 if (k == 1 and top_uvs is not None) else 0)
    o = mesh(name, verts, faces, mat_, parent, uv=uv if top_uvs is None else 0,
             mats=[mat_, top_mat] if top_uvs is not None else None, mat_idx=fidx if top_uvs is not None else None)
    if top_uvs is not None:
        m.uv_box(o, uv)
        lay = o.data.uv_layers.active
        ti = 0
        for p in o.data.polygons:
            if p.material_index == 1:
                u0, v0, u1, v1 = top_uvs[ti]; ti += 1
                cs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
                for k, li in enumerate(p.loop_indices):
                    lay.data[li].uv = cs[k]
    return o


def blk(name, lo, hi, mat_, parent=None, bev=.002, uv=.1):
    lo, hi = Vector(lo), Vector(hi)
    return m.box(name, tuple((lo + hi) / 2), tuple(hi - lo), mat_, parent, bev=bev, uv=uv)


def rod(name, p0, p1, r, mat_, parent=None, verts=8, uv=.05):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = m.cyl(name, (0, 0, 0), r, d.length, mat_, None, verts=verts, bev=0, uv=uv)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return _place(o, (p0 + p1) / 2, q.to_matrix(), parent)


def polyline_tube(name, pts, r, mat_, parent=None, sides=6, closed=False, uv_len=.05, smooth=True):
    """Tube mesh along a polyline with parallel-transport frames (no curve object → exact tri count)."""
    P = [Vector(p) for p in pts]
    n = len(P)
    T = []
    for i in range(n):
        a = P[(i - 1) % n] if (closed or i > 0) else P[i]
        b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
        t = (b - a)
        T.append(t.normalized() if t.length > 1e-9 else Vector((1, 0, 0)))
    up = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
    N = (up - T[0] * up.dot(T[0])).normalized()
    verts, uvs = [], []
    acc = 0.0
    for i in range(n):
        if i > 0:
            N = (N - T[i] * N.dot(T[i])).normalized()
            acc += (P[i] - P[i - 1]).length
        B = T[i].cross(N)
        for k in range(sides + 1):
            a = 2 * math.pi * k / sides
            verts.append(tuple(P[i] + (N * math.cos(a) + B * math.sin(a)) * r))
            uvs.append((k / sides * 2 * math.pi * r / uv_len, acc / uv_len))
    faces = []
    W = sides + 1
    rows = n if closed else n - 1
    for i in range(rows):
        j = (i + 1) % n
        for k in range(sides):
            faces.append((i * W + k, i * W + k + 1, j * W + k + 1, j * W + k))
    return mesh(name, verts, faces, mat_, parent, uvs=uvs, smooth=smooth)


def surface(name, nu, nv, fn, mat_, parent=None, uvfn=None, smooth=True, weld=False, uvscale=(1, 1)):
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            verts.append(fn(u, v))
            uvs.append(uvfn(u, v) if uvfn else (u * uvscale[0], v * uvscale[1]))
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
    return mesh(name, verts, faces, mat_, parent, uvs=uvs, smooth=smooth, weld=weld)


def lathe(name, prof, mat_, parent=None, segs=24, loc=(0, 0, 0), uvsize=.1, smooth=True, cap_top=False,
          cap_bottom=False, rot=None):
    """Revolve [(r, z), ...] around local Z. Optional flat caps (n-gon). rot = euler applied after."""
    acc = [0.0]
    for a, b in zip(prof, prof[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    rmax = max(p[0] for p in prof) or .01
    circ = 2 * math.pi * rmax
    verts, uvs, faces = [], [], []
    W = segs + 1
    for j, (r, z) in enumerate(prof):
        for i in range(W):
            a = 2 * math.pi * i / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
            uvs.append((i / segs * circ / uvsize, acc[j] / uvsize))
    for j in range(len(prof) - 1):
        for i in range(segs):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
    if cap_bottom and prof[0][0] > 1e-6:
        faces.append(tuple(reversed(range(0, segs))))
    if cap_top and prof[-1][0] > 1e-6:
        b = (len(prof) - 1) * W
        faces.append(tuple(b + i for i in range(segs)))
    o = mesh(name, verts, faces, mat_, None, uvs=uvs, smooth=smooth, weld=True)
    if rot:
        o.rotation_euler = rot
    o.location = loc
    bpy.context.view_layer.update()
    _apply_tf(o)
    if parent:
        o.parent = parent
    return o


def prism(name, prof, x0, x1, mat_, parent=None, bev=.003, seg=2, uv=.1, axis="X"):
    """Extrude a closed 2D profile [(a,b)...] (CCW) along axis. axis X: profile in (y,z); axis Y: (x,z); Z: (x,y)."""
    n = len(prof)
    verts = []
    for x in (x0, x1):
        for a, b in prof:
            verts.append({"X": (x, a, b), "Y": (a, x, b), "Z": (a, b, x)}[axis])
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    if axis == "Y":
        faces = [tuple(reversed(f)) for f in faces]
    o = mesh(name, verts, faces, mat_, parent, uv=uv)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    if bev:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bev; b.segments = seg; b.limit_method = "ANGLE"
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
    return o


def rounded_rect(w, h, r, seg=4):
    """CCW outline of a rounded rectangle centred at origin."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180),
                       (w / 2 - r, -h / 2 + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def disc(name, center, r, mat_, parent=None, segs=16, uvr=(0, 0, 1, 1), rot=(0, 0, 0)):
    """Flat n-gon disc (normal +Z) with circular UVs fitted into rect uvr."""
    u0, v0, u1, v1 = uvr
    verts, uvs = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        verts.append((r * math.cos(a), r * math.sin(a), 0))
        uvs.append((u0 + (u1 - u0) * (.5 + .5 * math.cos(a)), v0 + (v1 - v0) * (.5 + .5 * math.sin(a))))
    o = mesh(name, verts, [tuple(range(segs))], mat_, None, uvs=uvs)
    o.rotation_euler = rot
    o.location = center
    bpy.context.view_layer.update()
    _apply_tf(o)
    if parent:
        o.parent = parent
    return o


def text_relief(name, s, height, depth, mat_face, mat_side, parent=None, fkey="sans", offset=.0, mirror=True,
                res=2, align="CENTER"):
    """Extruded letterform mesh (real geometry, like type). Glyph lies in XY with relief toward +Z,
    face (z=depth) gets mat_face, sides mat_side. Mirrored like real type when mirror=True.
    Returns object whose bbox is centred on X/Y origin, z from 0..depth. height = cap height in metres."""
    ob = _text_object(s, fkey, offset, .5, res, 1.0, align)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    cu = ob.data
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    zmin, zmax = min(zs), max(zs)
    capk = height / max(1e-6, (max(ys) - min(ys)))
    for v in bm.verts:
        x = (v.co.x - cx) * capk
        y = (v.co.y - cy) * capk
        z = (v.co.z - zmin) / (zmax - zmin) * depth
        v.co = Vector((-x if mirror else x, y, z))
    if mirror:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 0 if f.normal.z > .7 else 1
        f.smooth = False
    bm.to_mesh(me); bm.free()
    me.materials.append(mat_face); me.materials.append(mat_side)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if parent:
        o.parent = parent
    m.uv_box(o, .03)
    return o


def stencil_plate(name, ch, w, h, thick, mat_, parent=None, fkey="bold", bridges=True):
    """Brass stencil plate with the letter cut through (boolean), with stencil bridges across counters."""
    plate = m.box(name, (0, 0, thick / 2), (w, h, thick), mat_, None, bev=0, uv=.05)
    cutter = text_relief(name + " cutter", ch, h * .62, thick * 4, mat_, mat_, None, fkey, 0.0, False, 3)
    cutter.location = (0, 0, -thick * 1.5)
    bpy.context.view_layer.update()
    md = plate.modifiers.new("cut", "BOOLEAN")
    md.operation = "DIFFERENCE"; md.object = cutter
    try:
        md.solver = "EXACT"
    except Exception:
        pass
    _active(plate)
    bpy.ops.object.modifier_apply(modifier="cut")
    bpy.data.objects.remove(cutter)
    if bridges:
        bw = h * .045
        bridge = m.box(name + " bridge", (0, 0, thick / 2), (w * .9, bw, thick * .98), mat_, None, bev=0, uv=.05)
        _join(plate, [bridge])
    if parent:
        plate.parent = parent
    return plate


def _active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def _join(target, others):
    bpy.ops.object.select_all(action="DESELECT")
    for o in [target, *others]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    return target


def set_parent_keep(o, parent):
    mw = o.matrix_world.copy()
    o.parent = parent
    o.matrix_world = mw
    return o


# ---------------------------------------------------------------- finishing

def finalize(root, keep=()):
    """Apply modifiers / convert curves, then join mesh children per (parent, material)."""
    objs = [o for o in root.children_recursive if o.type in {"MESH", "CURVE", "FONT"}]
    if not objs:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target="MESH")
    bake_local(root)
    groups = {}
    short = root.name.split(".", 1)[-1]
    for o in [o for o in root.children_recursive if o.type == "MESH"]:
        if o.name in keep:
            continue
        mn = "+".join(sorted(mm.name for mm in o.data.materials if mm)) or "none"
        groups.setdefault((o.parent.name, mn), []).append(o)
    for (pn, mn), objs in groups.items():
        if len(objs) > 1:
            _join(objs[0], objs[1:])
        o = objs[0]
        o.name = f"{short}~{mn[:40]}" + ("" if pn == root.name else f"@{pn.split('.')[-1]}")


def bake_local(root):
    """Bake each mesh's transform (incl. parent inverse) into its vertices → identity transform under its parent.
    Keeps AABB-based sizes tight and glTF nodes clean."""
    bpy.context.view_layer.update()
    for o in [o for o in root.children_recursive if o.type == "MESH"]:
        mtx = o.matrix_parent_inverse @ o.matrix_basis
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.transform(mtx)
        if mtx.determinant() < 0:
            o.data.flip_normals()
        o.matrix_parent_inverse = Matrix()
        o.matrix_basis = Matrix()
    bpy.context.view_layer.update()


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

def studio(samples=16, threads=6):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.threads_mode = "FIXED"
    s.render.threads = threads
    s.view_settings.view_transform = "AgX"
    w = s.world or bpy.data.worlds.new("World")
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.93, .90, .84, 1)
    bg.inputs[1].default_value = .8
    if s.camera is None:
        cd = bpy.data.cameras.new("check cam")
        cam = bpy.data.objects.new("check cam", cd)
        s.collection.objects.link(cam)
        s.camera = cam
    if not any(o.type == "LIGHT" for o in s.objects):
        ld = bpy.data.lights.new("check sun", "SUN")
        ld.energy = 3.0
        ld.angle = math.radians(8)
        lo = bpy.data.objects.new("check sun", ld)
        s.collection.objects.link(lo)
        lo.rotation_euler = (math.radians(48), math.radians(8), math.radians(30))
    if "check floor" not in bpy.data.objects:
        me = bpy.data.meshes.new("check floor")
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60); bm.to_mesh(me); bm.free()
        fo = bpy.data.objects.new("check floor", me); bpy.context.collection.objects.link(fo)
        fo.data.materials.append(m.flat("check floor", (.72, .68, .62), 0, .85))
    return s


def shot(path, look, cam_loc, lens=50, res=(480, 400), samples=None):
    s = bpy.context.scene
    cam = s.camera
    cam.data.lens = lens
    cam.data.clip_start = .005
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    if samples:
        s.cycles.samples = samples
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return path


def frame_root(root_name, dirv=(.6, -1.0, .62), lens=50, margin=1.15):
    r = bpy.data.objects[root_name]
    lo, hi = m.bounds(r)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    rad = (Vector(hi) - Vector(lo)).length / 2
    d = Vector(dirv).normalized()
    fov = 2 * math.atan(18 / lens)
    dist = rad * margin / math.sin(fov / 2)
    return c, c + d * dist


def sheet(kit, roots, cols=5, cell=(360, 300), samples=12, suffix="sheet", dirv=(.6, -1.0, .62), hide_others=True):
    """Render each variant alone (others hidden) and tile them into previews/<kit>__<suffix>.png."""
    s = studio(samples)
    tmp = PREV / "_tmp"
    tmp.mkdir(exist_ok=True)
    tops = [o for o in s.objects if o.parent is None and o.type == "EMPTY"]
    tiles = []
    for rn in roots:
        if hide_others:
            for t in tops:
                hide = t.name != rn
                for o in [t, *t.children_recursive]:
                    o.hide_render = hide
        look, cam = frame_root(rn, dirv)
        p = tmp / f"{kit}_{rn.split('.')[-1]}.png"
        shot(p, look, cam, 50, cell, samples)
        img = bpy.data.images.load(str(p))
        px = np.array(img.pixels[:], dtype=np.float32).reshape(cell[1], cell[0], 4)
        bpy.data.images.remove(img)
        tiles.append(np.flipud(px)[..., :3])
    for t in tops:
        for o in [t, *t.children_recursive]:
            o.hide_render = False
    rows = math.ceil(len(tiles) / cols)
    W, H = cell
    out = np.ones((rows * H, cols * W, 4), dtype=np.float32)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        out[r * H:(r + 1) * H, c * W:(c + 1) * W, :3] = t
    img = bpy.data.images.new(f"{kit}_{suffix}", cols * W, rows * H, alpha=False)
    img.pixels.foreach_set(np.flipud(out).ravel())
    img.filepath_raw = str(PREV / f"{kit}__{suffix}.png")
    img.file_format = "PNG"
    img.save()
    print("SHEET", img.filepath_raw, flush=True)


def closeups(kit, root_names, res=(900, 700), samples=20, dirv=(.6, -1.0, .62), suffix="", lens=60, margin=1.0):
    s = studio(samples)
    tops = [o for o in s.objects if o.parent is None and o.type == "EMPTY"]
    for rn in root_names:
        for t in tops:
            hide = t.name != rn
            for o in [t, *t.children_recursive]:
                o.hide_render = hide
        look, cam = frame_root(rn, dirv, lens, margin)
        shot(PREV / f"{kit}__{rn.split('.')[-1]}{suffix}.png", look, cam, lens, res, samples)
    for t in tops:
        for o in [t, *t.children_recursive]:
            o.hide_render = False


def set_frame_pose(frame):
    """Evaluate NLA at a frame (for 'open' pose check renders)."""
    bpy.context.scene.frame_set(frame)


def args():
    a = sys.argv
    return a[a.index("--") + 1:] if "--" in a else []


# ---------------------------------------------------------------- animation / transforms

def anim_multi(o, channels, name):
    """Several channels of one object in ONE action / NLA track (market_core.anim does one channel).
    channels = {"location": [(frame, value)...], "rotation_euler": [...]}. Rest pose = first key of each."""
    for ch, keys in channels.items():
        for frame, value in keys:
            setattr(o, ch, value)
            o.keyframe_insert(data_path=ch, frame=frame)
    act = o.animation_data.action
    act.name = name
    tr = o.animation_data.nla_tracks.new()
    tr.name = name
    start = min(int(k[0][0]) for k in channels.values())
    tr.strips.new(name, start, act)
    o.animation_data.action = None
    for ch, keys in channels.items():
        setattr(o, ch, keys[0][1])


def xform(objs, M, parent=None):
    """Apply matrix M (world) to unparented objects, then parent them (keep transform)."""
    bpy.context.view_layer.update()
    for o in objs:
        o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update()
    if parent:
        for o in objs:
            set_parent_keep(o, parent)
    return objs


class Collect:
    """Context helper: records objects created inside the block (to transform them together)."""

    def __enter__(self):
        self.before = set(bpy.data.objects.keys())
        self.objs = []
        return self

    def __exit__(self, *a):
        self.objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in self.before]
        return False


def relief_grid(name, hgrid, size, z_top, depth, mat_, parent=None, z_floor=None):
    """Height-field relief: hgrid (nv+1, nu+1) in 0..1 (1 = raised). Plate in XY centred, top z_top,
    recess z_top - depth. Adds a skirt down to z_floor. UV 0..1 over the plate (v up = +Y)."""
    nv, nu = hgrid.shape[0] - 1, hgrid.shape[1] - 1
    sx, sy = size
    zf = z_floor if z_floor is not None else z_top - depth * 1.5
    verts, uvs, faces = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            verts.append((-sx / 2 + u * sx, -sy / 2 + v * sy, z_top - depth * (1 - hgrid[j, i])))
            uvs.append((u, v))
    W = nu + 1
    for j in range(nv):
        for i in range(nu):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
    ring = [(0, i) for i in range(nu + 1)] + [(j, nu) for j in range(1, nv + 1)] + \
           [(nv, i) for i in range(nu - 1, -1, -1)] + [(j, 0) for j in range(nv - 1, 0, -1)]
    base = len(verts)
    for (j, i) in ring:
        x, y, _ = verts[j * W + i]
        verts.append((x, y, zf))
        uvs.append((i / nu, j / nv))
    n = len(ring)
    for k in range(n):
        a, b = ring[k], ring[(k + 1) % n]
        ia, ib = a[0] * W + a[1], b[0] * W + b[1]
        faces.append((ia, base + k, base + (k + 1) % n, ib))
    o = mesh(name, verts, faces, mat_, parent, uvs=uvs, smooth=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    return o


def loop_rect(cx, cz, hw, hh, r, seg=3, plane="XZ", other=0.0):
    """Closed rounded-rectangle loop points in a plane (for twine / straps around stacks)."""
    pts = []
    for (qx, qz, a0) in ((hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180), (hw - r, -hh + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            u, v = cx + qx + r * math.cos(a), cz + qz + r * math.sin(a)
            pts.append({"XZ": (u, other, v), "YZ": (other, u, v), "XY": (u, v, other)}[plane])
    return pts


def band(name, pts, half_w, axis, mat_, parent=None, closed=True, uv_len=.05):
    """Flat strap along a closed polyline, width 2*half_w along `axis` (e.g. (0,1,0)). Double-sided material."""
    ax = Vector(axis).normalized() * half_w
    verts, uvs, faces = [], [], []
    acc = 0.0
    P = [Vector(p) for p in pts]
    for i, p in enumerate(P):
        if i:
            acc += (p - P[i - 1]).length
        verts += [tuple(p - ax), tuple(p + ax)]
        uvs += [(0, acc / uv_len), (2 * half_w / uv_len, acc / uv_len)]
    n = len(P)
    rows = n if closed else n - 1
    for i in range(rows):
        j = (i + 1) % n
        faces.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    o = mesh(name, verts, faces, mat_, parent, uvs=uvs, smooth=True)
    return o


def snapshot_parts():
    """Rest transforms of all part empties (the glTF exporter can leave NLA-evaluated poses behind)."""
    return {o.name: (o.location.copy(), o.rotation_euler.copy()) for o in bpy.data.objects
            if o.type == "EMPTY" and o.parent is not None}


def restore_parts(snap):
    for n, (loc, rot) in snap.items():
        o = bpy.data.objects.get(n)
        if o:
            o.location, o.rotation_euler = loc, rot
    bpy.context.view_layer.update()
