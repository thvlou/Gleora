"""env_decor — 장식·조명 기구 키트 (DECOR.*): 철망, 감은 케이블 다발, 형광등, 나전구, 영사 스크린, 벨벳 커튼,
에나멜 표지판 묶음, 페인트 깡통 무더기.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/env_decor.py [-- --no-render | --preview-only | --only=wire_grid,curtain]

계약 (THEMES.md 'env_decor' 표, CONTRACT.md):
- 바닥·벽 모듈: 원점 = 바닥 중앙 (z=0, 깊이 가운데). 정면 -Y, 벽에 붙는 면은 +Y 끝.
- 매다는 모듈 (cable_hank_*, tube_light, bulb_cord): 원점 = 맨 위 매다는 점 (고리 꼭대기·천장), 물체는 -Z 로 늘어진다.
- 재질 이름 고정: 'decor tube glow'·'decor bulb glow' (발광, 런타임이 세기 조절), 'decor screen' (흰 무광),
  'decor velvet' (짙은 남색 벨벳, 주름은 형상). 나머지 재질도 'decor ' 접두사.
- 표지판은 그림만 (화살표·원+막대·삼각형·십자·손·점 무늬). 글자·실존 상표 없음. 페인트 깡통은 라벨 없음.
헬퍼는 이 파일 안에 둔다 (market_core / env_common 은 읽기만).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
import market_core as m
import env_common as E

KIT = "env_decor"
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--no-render" not in ARGV
PREVIEW_ONLY = "--preview-only" in ARGV
ONLY = next((a.split("=", 1)[1].split(",") for a in ARGV if a.startswith("--only=")), None)

m.reset()
bpy.context.scene.render.fps = 30


# ================================================================ material helpers (exact 'decor ...' names)

def _resave_jpeg(img, quality=88):
    """Copy a generated texture into a JPEG image (GLB embeds JPEG instead of PNG)."""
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


def dmat(name, kind, color=None, size=256, seed=1, metallic=0.0, normal=.5, rough_scale=1.0):
    """market_core.pbr preset material with the exact name; normal map as JPEG, roughness at half size."""
    mm = m.pbr(name, kind, color=color, metallic=metallic, seed=seed, size=size, normal=normal,
               rough_scale=rough_scale)
    for nd in mm.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.file_format == "PNG":
            nd.image = _resave_jpeg(nd.image)
    bs = mm.node_tree.nodes["Principled BSDF"]
    if bs.inputs["Roughness"].is_linked:
        img = bs.inputs["Roughness"].links[0].from_node.image
        if img.size[0] > 128:
            img.scale(img.size[0] // 2, img.size[1] // 2)
    return mm


def dflat(name, color, metallic=0.0, rough=.5, emission=None):
    return m.flat(name, color, metallic, rough, None, emission)


def amat(name, alb, rough, h=None, metal=None, normal=.6, sheen=None):
    """Material from generated arrays (albedo / roughness / optional metallic + height→normal)."""
    tag = name.replace(" ", "_")
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes["Principled BSDF"]
    ia = nt.nodes.new("ShaderNodeTexImage")
    ia.image = m._save(f"{tag}_albedo", np.clip(alb, 0, 1))
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    rq = np.clip(rough, .04, 1)
    mq = None if metal is None else np.clip(metal, 0, 1)
    if rq.shape[0] > 256:
        rq = rq[::2, ::2]
        mq = None if mq is None else mq[::2, ::2]
    ir = nt.nodes.new("ShaderNodeTexImage")
    ir.image = m._save(f"{tag}_rough", rq, True)
    nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if mq is not None:
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = m._save(f"{tag}_metal", mq, True)
        nt.links.new(im.outputs["Color"], bs.inputs["Metallic"])
    if h is not None and normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = _resave_jpeg(m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "PNG"))
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    if sheen:
        bs.inputs["Sheen Weight"].default_value = sheen[0]
        bs.inputs["Sheen Tint"].default_value = (*sheen[1], 1)
        bs.inputs["Sheen Roughness"].default_value = sheen[2]
    mm.diffuse_color = (*np.clip(alb.reshape(-1, 3).mean(0), 0, 1), 1)
    return mm


def mixc(a, b, t):
    b = np.asarray(b, dtype=float)
    if b.ndim == 1:
        b = b[None, None, :]
    return a * (1 - t[..., None]) + b * t[..., None]


# ================================================================ geometry helpers

def mk(name, verts, faces, mat_, parent=None, uvs=None, smooth=True, uvbox=.25, weld=False):
    """Mesh from verts/faces. uvs = per-face list of per-corner (u, v) (seams handled per loop)."""
    used = sorted({i for f in faces for i in f})
    if len(used) < len(verts):                     # drop loose vertices
        remap = {o: n for n, o in enumerate(used)}
        verts = [verts[i] for i in used]
        faces = [tuple(remap[i] for i in f) for f in faces]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if uvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li, uv in zip(poly.loop_indices, uvs[poly.index]):
                lay.data[li].uv = uv
    if weld:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.to_mesh(me)
        bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mat_ is not None:
        me.materials.append(mat_)
    if parent is not None:
        o.parent = parent
    if uvs is None and uvbox:
        m.uv_box(o, uvbox)
    return o


def _frames(P, closed):
    """Parallel-transport frames along a polyline (closed loops get the twist defect spread out)."""
    n = len(P)
    T = []
    for i in range(n):
        if closed:
            a, b = P[(i - 1) % n], P[(i + 1) % n]
        else:
            a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        T.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
    N = [(ref - T[0] * ref.dot(T[0])).normalized()]
    for i in range(1, n):
        v = T[i - 1].rotation_difference(T[i]) @ N[-1]
        N.append((v - T[i] * v.dot(T[i])).normalized())
    if closed:
        v = T[-1].rotation_difference(T[0]) @ N[-1]
        v = (v - T[0] * v.dot(T[0])).normalized()
        ang = math.atan2(T[0].dot(N[0].cross(v)), N[0].dot(v))
        N = [Quaternion(T[i], -ang * i / n) @ N[i] for i in range(n)]
    B = [T[i].cross(N[i]) for i in range(n)]
    return T, N, B


def sweep(name, pts, radius, mat_, parent=None, sides=6, closed=False, uv_len=.05, twist=0.0, phase=0.0,
          ell=(1.0, 1.0), rfn=None, profile=None, region=None, cap0=False, cap1=False):
    """Low-poly tube along points. profile(a) -> (x, y) unit cross-section; twist = radians per ring.
    region=(u0, v0, u1, v1): atlas mapping (around → u, along → v)."""
    P = [Vector(p) for p in pts]
    n = len(P)
    T, N, B = _frames(P, closed)
    base = [profile(2 * math.pi * k / sides) if profile else
            (math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    verts = []
    for i in range(n):
        t = i / (n if closed else max(n - 1, 1))
        rr = rfn(t) if rfn else radius
        tw = phase + twist * i
        c, s_ = math.cos(tw), math.sin(tw)
        for bx, by in base:
            x, y = bx * ell[0], by * ell[1]
            x, y = x * c - y * s_, x * s_ + y * c
            verts.append(P[i] + N[i] * (x * rr) + B[i] * (y * rr))
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (P[i] - P[i - 1]).length)
    total = acc[-1] + ((P[0] - P[-1]).length if closed else 0.0)
    faces, uvs = [], []

    def uvf(al, ar):
        if region:
            u0, v0, u1, v1 = region
            return (u0 + (u1 - u0) * ar, v0 + (v1 - v0) * al / max(total, 1e-9))
        return (al / uv_len, ar)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        a0, a1 = acc[i], (acc[j] if j > i else total)
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, j * sides + k2, j * sides + k))
            uvs.append([uvf(a0, k / sides), uvf(a0, (k + 1) / sides), uvf(a1, (k + 1) / sides), uvf(a1, k / sides)])
    for flag, ring, end in ((cap0, 0, 0), (cap1, n - 1, -1)):
        if flag and not closed:
            ci = len(verts)
            verts.append(P[end])
            for k in range(sides):
                k2 = (k + 1) % sides
                f = (ring * sides + k2, ring * sides + k, ci) if end == 0 else (ring * sides + k, ring * sides + k2, ci)
                faces.append(f)
                uvs.append([uvf(acc[end] if end == 0 else total, .5)] * 3)
    return mk(name, verts, faces, mat_, parent, uvs=uvs)


def lathe_r(name, prof, mat_, parent=None, segs=16, matrix=None, region=None, planar=None, start=0.0, smooth=True):
    """Revolve [(r, z)] around Z. UV: polar into region (u around, v along profile) or planar disc (planar=radius)."""
    acc = [0.0]
    for a, b in zip(prof, prof[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    L = acc[-1] or 1.0
    u0, v0, u1, v1 = region or (0, 0, 1, 1)
    verts = []
    for (rr, z) in prof:
        for i in range(segs):
            a = 2 * math.pi * i / segs + start
            verts.append(Vector((rr * math.cos(a), rr * math.sin(a), z)))

    def uv_of(j, i):
        if planar:
            rr = prof[j][0]
            a = 2 * math.pi * i / segs + start
            return (u0 + (u1 - u0) * (.5 + .5 * rr * math.cos(a) / planar),
                    v0 + (v1 - v0) * (.5 + .5 * rr * math.sin(a) / planar))
        return (u0 + (u1 - u0) * i / segs, v0 + (v1 - v0) * acc[j] / L)
    faces, uvs = [], []
    for j in range(len(prof) - 1):
        for i in range(segs):
            i2 = (i + 1) % segs
            faces.append((j * segs + i, j * segs + i2, (j + 1) * segs + i2, (j + 1) * segs + i))
            uvs.append([uv_of(j, i), uv_of(j, i + 1), uv_of(j + 1, i + 1), uv_of(j + 1, i)])
    if matrix is not None:
        verts = [matrix @ v for v in verts]
    return mk(name, verts, faces, mat_, parent, uvs=uvs, smooth=smooth, weld=True)


def obox(name, size, matrix, mat_, parent=None, uvbox=.1):
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mk(name, [matrix @ Vector(p) for p in v], f, mat_, parent, smooth=False, uvbox=uvbox)


def band(name, c, axis, radius, width, thick, mat_, parent=None, n=10, phase=0.0):
    """Rectangular-section ring (twist tie, strap, zip tie) around `axis` through c."""
    c = Vector(c)
    ax = Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    verts, faces = [], []
    for i in range(n):
        a = 2 * math.pi * i / n + phase
        d = u * math.cos(a) + v * math.sin(a)
        for rr, ww in ((radius, -width / 2), (radius + thick, -width / 2), (radius + thick, width / 2),
                       (radius, width / 2)):
            verts.append(c + d * rr + ax * ww)
    for i in range(n):
        j = (i + 1) % n
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append((i * 4 + k, j * 4 + k, j * 4 + k2, i * 4 + k2))
    return mk(name, verts, faces, mat_, parent, smooth=True, uvbox=.05)


def bez(p0, p1, p2, p3, n):
    P = [Vector(p) for p in (p0, p1, p2, p3)]
    out = []
    for t in np.linspace(0, 1, n):
        u = 1 - t
        out.append(P[0] * u ** 3 + P[1] * 3 * u * u * t + P[2] * 3 * u * t * t + P[3] * t ** 3)
    return out


def extrude_x(name, prof, x0, x1, mat_, parent=None, caps=True, uvbox=.3):
    """Extrude a closed (y, z) profile along X."""
    n = len(prof)
    verts = [(x0, y, z) for y, z in prof] + [(x1, y, z) for y, z in prof]
    faces = [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)]
    o = mk(name, verts, faces, mat_, parent, smooth=True, uvbox=uvbox)
    if caps:
        mk(name + " cap", verts, [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], mat_, parent, smooth=False,
           uvbox=uvbox)
    return o


def rrect_yz(cy, cz, hy, hz, rc, n=3):
    pts = []
    for sy, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccy, ccz = cy + sy * (hy - rc), cz + sz * (hz - rc)
        for k in range(n):
            a = math.radians(a0 + 90 * k / (n - 1))
            pts.append((ccy + rc * math.cos(a), ccz + rc * math.sin(a)))
    return pts


def Rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def Ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def Rz(rad):
    return Matrix.Rotation(rad, 4, "Z")


def Tr(v):
    return Matrix.Translation(Vector(v))


# ================================================================ 2D signed distance helpers (texture painting)

def sd_poly(X, Y, pts):
    """Exact signed distance to a closed polygon (negative inside)."""
    d = np.full(X.shape, 1e9)
    s = np.ones(X.shape)
    n = len(pts)
    for i in range(n):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        wx, wy = X - ax, Y - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        dx, dy = wx - ex * t, wy - ey * t
        d = np.minimum(d, dx * dx + dy * dy)
        c1 = Y >= ay
        c2 = Y < by
        c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s * np.sqrt(d)


def sd_box(X, Y, hx, hy, rr=0.0):
    qx = np.abs(X) - hx + rr
    qy = np.abs(Y) - hy + rr
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - rr


def sd_capsule(X, Y, a, b, rr):
    pax, pay = X - a[0], Y - a[1]
    bax, bay = b[0] - a[0], b[1] - a[1]
    h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay), 0, 1)
    return np.hypot(pax - bax * h, pay - bay * h) - rr


def rot2(X, Y, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return X * c + Y * s, -X * s + Y * c


def pack(sizes, N=1024, pad=6):
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
    x = y = row_h = 0
    pos = [None] * len(sizes)
    for i in order:
        w, h = sizes[i][0] + 2 * pad, sizes[i][1] + 2 * pad
        if x + w > N:
            x, y, row_h = 0, y + row_h, 0
        if y + h > N or w > N:
            return None
        pos[i] = (x + pad, y + pad)
        x += w
        row_h = max(row_h, h)
    return pos


# ================================================================ materials

M = {}
M["wire"] = dmat("decor wire steel", "galvanized", None, 256, 501, metallic=.7, normal=.3)
M["frame"] = dmat("decor frame paint", "sheet_paint", (.13, .135, .13), 512, 502, normal=.4)
M["cable_blk"] = dmat("decor cable black", "rubber", (.035, .035, .035), 256, 503, normal=.3)
M["cable_gry"] = dmat("decor cable grey", "plastic", (.50, .51, .50), 256, 504, normal=.2)
M["tie_red"] = dflat("decor tie red", (.55, .06, .05), 0, .55)
M["tie_wht"] = dflat("decor tie white", (.82, .82, .78), 0, .6)
M["strap"] = dflat("decor strap black", (.025, .025, .028), 0, .9)
M["plug_blk"] = dflat("decor plug black", (.03, .03, .03), 0, .4)
M["chrome"] = dflat("decor plug chrome", (.78, .77, .74), 1.0, .22)
M["plug_red"] = dflat("decor plug red", (.62, .05, .04), 0, .35)
M["plug_wht"] = dflat("decor plug white", (.85, .85, .82), 0, .35)
M["plug_yel"] = dflat("decor plug yellow", (.85, .65, .05), 0, .35)
# emissive: the runtime scales these; base strength gives a sane default look
M["tube_glow"] = dflat("decor tube glow", (.94, .97, 1.0), 0, .3, emission=((.88, .95, 1.0), 4.0))
M["bulb_glow"] = dflat("decor bulb glow", (1.0, .86, .62), 0, .15, emission=((1.0, .66, .32), 5.0))
M["tube_end"] = dflat("decor tube end", (.22, .22, .21), 0, .3)


def fixture_mat():
    """Off-white stove-enamel paint for the fluorescent batten: faint dust, fine specks, no big blotches."""
    n = 256
    rng = np.random.default_rng(505)
    f, g = m.fbm(n, 6, rng, 4), m.fbm(n, 40, rng, 2)
    alb = np.ones((n, n, 3)) * np.array((.85, .84, .79)) * (.965 + .05 * f[..., None])
    alb *= 1 - .06 * m._smooth(g, .62, .8)[..., None]
    return amat("decor fixture paint", alb, .42 + .12 * f, g * .1, normal=.2)


M["fix_paint"] = fixture_mat()
M["alu"] = dflat("decor fixture metal", (.70, .70, .68), .9, .35)
M["holder"] = dflat("decor lampholder", (.80, .79, .75), 0, .45)
M["porcelain"] = dmat("decor porcelain", "crackle", (.90, .88, .83), 256, 506, normal=.25)
M["cord"] = dmat("decor cloth cord", "cloth", (.11, .075, .05), 256, 507, normal=.7)
M["brass"] = dflat("decor brass", (.66, .50, .26), 1.0, .35)
M["border"] = dmat("decor screen border", "cloth", (.03, .03, .033), 256, 508, normal=.4)
M["case"] = dmat("decor screen case", "plastic", (.10, .10, .105), 256, 509, normal=.3)
M["black"] = dflat("decor black plastic", (.025, .025, .025), 0, .5)
M["bar"] = dflat("decor screen bar", (.52, .53, .54), .85, .35)
M["track"] = dflat("decor curtain track", (.05, .05, .05), .6, .5)
M["batten"] = dmat("decor batten wood", "wood_weathered", (.40, .34, .26), 512, 510, normal=.7)
M["screw"] = dflat("decor screw", (.36, .30, .25), .6, .55)


def screen_mat():
    """Matte white projection cloth: faint roll waves, edge soiling, a few dust specks. UV 0..1 over the white face."""
    W, Hh = 1024, 512
    rng = np.random.default_rng(602)
    yy, xx = np.mgrid[0:Hh, 0:W]
    U, V = (xx + .5) / W, 1 - (yy + .5) / Hh
    n1 = m.fbm(1024, 4, rng, 4)[:Hh]
    n2 = m.fbm(1024, 40, rng, 2)[:Hh]
    e = np.clip(np.minimum(U, 1 - U) / .025, 0, 1) * np.clip(np.minimum(V, 1 - V) / .04, 0, 1)
    alb = np.ones((Hh, W, 3)) * np.array((.86, .86, .845))
    alb *= (.975 + .035 * n1[..., None]) * (1 - .05 * (1 - e[..., None]))
    alb = mixc(alb, (.80, .78, .72), np.clip((.25 - V) / .25, 0, 1) * .25 * n1)       # handled bottom edge
    dust = m._smooth(n2, .86, .93) * .06
    alb *= (1 - dust[..., None])
    wave = np.sin(V * 2 * np.pi * 9 + n1 * 3) * .35 * np.clip(V * 2, 0, 1)
    return amat("decor screen", alb, .93 + .04 * n2, wave + n2 * .1, normal=.25)


def velvet_mat():
    """Deep navy velvet: crushed-pile patches, vertical pile streaks; sheen for the grazing glow."""
    n = 512
    rng = np.random.default_rng(601)
    crush = m.fbm(n, 5, rng, 5)
    pile = m.fbm(n, 3, rng, 4, sx=6, sy=.4)
    alb = np.ones((n, n, 3)) * np.array((.032, .045, .125))
    alb = alb * (.70 + .45 * crush[..., None]) * (.88 + .22 * pile[..., None])
    rough = .78 + .1 * crush
    h = m.fbm(n, 90, rng, 2) * .25 + crush * .3 + pile * .15
    return amat("decor velvet", alb, rough, h, normal=.5, sheen=(1.0, (.32, .40, .70), .35))


M["screen"] = screen_mat()
M["velvet"] = velvet_mat()


# ================================================================ DECOR.wire_grid

HOOK_RH = .0022           # hank S-hook wire radius (grid hang slots use it)


def wire_grid():
    """2.0 × 0.03 × 1.8 welded mesh (10 cm grid) in a flat-bar frame. Back face y=+0.015 goes on the wall."""
    r = m.empty("DECOR.wire_grid")
    rng = np.random.default_rng(11)
    W, H, t, hd = 2.0, 1.8, .007, .015
    fm = M["frame"]
    E.blk("frame", (-W / 2, -hd, 0), (W / 2, hd, t), fm, r, bev=.0015, uv=.5)
    E.blk("frame", (-W / 2, -hd, H - t), (W / 2, hd, H), fm, r, bev=.0015, uv=.5)
    E.blk("frame", (-W / 2, -hd, t), (-W / 2 + t, hd, H - t), fm, r, bev=.0015, uv=.5)
    E.blk("frame", (W / 2 - t, -hd, t), (W / 2, hd, H - t), fm, r, bev=.0015, uv=.5)
    rw, yv, yh = .0024, .0026, -.0026          # vertical wires behind, horizontal wires in front
    for i in range(1, 20):
        x = -W / 2 + i * .1
        sweep("wire v", [(x, yv, t), (x, yv, H - t)], rw, M["wire"], r, sides=6, uv_len=.3)
    for j in range(1, 18):
        z = j * .1
        sweep("wire h", [(-W / 2 + t, yh, z), (W / 2 - t, yh, z)], rw, M["wire"], r, sides=6, uv_len=.3)
    # leftover nylon zip ties at a few crossings (cut tails)
    for (i, j) in ((3, 14), (8, 9), (12, 15), (16, 6), (5, 4)):
        x, z = -W / 2 + i * .1 + .012, j * .1
        band("zip tie", (x, yh, z), (1, 0, 0), rw + .0006, .0034, .0011, M["plug_blk"], r, n=8)
        hz = z - rw - .003
        obox("zip head", (.006, .005, .004), Tr((x, yh - .001, hz)), M["plug_blk"], r)
        sweep("zip tail", [(x, yh - .003, hz - .002), (x + .002, yh - .006, hz - .009), (x + .001, yh - .009, hz - .018)],
              .0011, M["plug_blk"], r, sides=3)
    slots = []
    for i, (x, z) in enumerate(((-.65, 1.6), (-.05, 1.6), (.55, 1.6), (-.45, 1.0), (.25, 1.0))):
        m.empty(f"DECOR.wire_grid.hang_{i}", (x, yh, z + rw + 2 * HOOK_RH), r)
        slots.append(f"DECOR.wire_grid.hang_{i}")
    return r, {"mount_z": .95, "grid_pitch": .1, "slots": slots,
               "slot_note": "cable_hank_* 루트(고리 꼭대기)를 그대로 놓으면 가로 철사에 걸린다"}


# ================================================================ DECOR.cable_hank_a/b/c

def s_hook(r):
    """Galvanised S-hook in the YZ plane. Origin = top of the upper bend. Returns contact point under the lower bend."""
    rh, R1, R2 = HOOK_RH, .010, .013
    c1z = -rh - R1
    pts = [(0, R1 * math.sin(a), c1z + R1 * math.cos(a)) for a in np.linspace(math.radians(130), math.radians(-90), 9)]
    zs = c1z - .035
    pts.append((0, -R1, (c1z + zs) / 2))
    c2y = -R1 - R2
    pts += [(0, c2y + R2 * math.cos(b), zs - R2 * math.sin(b)) for b in np.linspace(0, math.pi + .9, 10)]
    sweep("s hook", pts, rh, M["wire"], r, sides=5, uv_len=.05)
    return Vector((0, c2y, zs - R2 - rh))


def power_plug(r, top):
    T = Tr(top)
    lathe_r("plug body", [(0, -.058), (.0155, -.0575), (.0172, -.053), (.0168, -.03), (.0095, -.013), (.0049, 0)],
            M["plug_blk"], r, segs=10, matrix=T)
    for sx in (-1, 1):
        lathe_r("plug pin", [(0, -.077), (.0021, -.0765), (.0024, -.074), (.0024, -.058)], M["chrome"], r, segs=6,
                matrix=T @ Tr((sx * .0095, 0, 0)))
    return .077


def barrel_plug(r, top):
    T = Tr(top)
    lathe_r("plug body", [(.0029, -.034), (.0047, -.031), (.0049, -.012), (.0034, -.004), (.0031, 0)], M["plug_blk"],
            r, segs=8, matrix=T)
    lathe_r("plug tip", [(0, -.046), (.0026, -.0455), (.0028, -.034)], M["chrome"], r, segs=8, matrix=T)
    return .046


def rca_plug(r, top, ring_mat):
    T = Tr(top)
    lathe_r("rca body", [(.0044, -.032), (.0061, -.0305), (.0062, -.012), (.0042, -.004), (.0027, 0)], M["plug_blk"], r,
            segs=8, matrix=T)
    lathe_r("rca ring", [(.0064, -.027), (.0064, -.017)], ring_mat, r, segs=8, matrix=T)
    lathe_r("rca tip", [(0, -.054), (.0012, -.0535), (.0012, -.043), (.0043, -.0425), (.0043, -.032)], M["chrome"], r,
            segs=8, matrix=T)
    return .054


def hank(name, cable, rc, nl, W, H, ties, tie_kind, seed, spread=1.2, wig=.006, droop=(), npts=24, yspread=1.0):
    """Coiled cable hung on an S-hook. Loops lie in the XZ plane (face -Y), gathered at the hook and at ties,
    loose between. Returns (root, helpers dict) so variants can add their own ends."""
    r = m.empty(name)
    rng = np.random.default_rng(seed)
    contact = s_hook(r)
    Rp = rc * math.sqrt(nl) * 1.05
    top_z = contact.z - Rp - rc
    yc = contact.y
    a = .3

    def g(t):
        return math.sin(t) * (a + (1 - a) * (1 - math.cos(t)) / 2)
    gmax = max(abs(g(t)) for t in np.linspace(0, math.pi, 721))

    def base(t):
        return Vector((W / 2 * g(t) / gmax, yc, top_z - H * (1 - math.cos(t)) / 2))

    def tang(t):
        return (base(t + 1e-4) - base(t - 1e-4)).normalized()

    def nrm(t):
        d = tang(t)
        return Vector((-d.z, 0, d.x))

    def mask(t):
        v = math.exp(-((((t + math.pi) % (2 * math.pi)) - math.pi) / .42) ** 2)       # the hook gathers the top
        for tt in ties:
            dt = (t - tt + math.pi) % (2 * math.pi) - math.pi
            v = max(v, math.exp(-(dt / .28) ** 2))
        return v
    gold = math.pi * (3 - math.sqrt(5))
    for i in range(nl):
        rr = Rp * math.sqrt((i + .5) / nl)
        an = i * gold + rng.uniform(-.2, .2)
        pr, py = rr * math.cos(an), rr * math.sin(an)
        ar, pa = rng.uniform(.3, 1, 3) * wig, rng.uniform(0, 2 * math.pi, 3)
        ay, pb = rng.uniform(.3, 1, 3) * wig * yspread, rng.uniform(0, 2 * math.pi, 3)
        dr = .055 if i in droop else 0.0
        pts = []
        for k in range(npts):
            t = 2 * math.pi * k / npts
            free = 1 - mask(t)
            S = 1 + spread * free
            wr = sum(ar[j] * math.sin((j + 1) * t + pa[j]) for j in range(3)) * free
            wy = sum(ay[j] * math.sin((j + 1) * t + pb[j]) for j in range(3)) * free
            p = base(t) + nrm(t) * (pr * S + wr) + Vector((0, 1, 0)) * (py * S * yspread + wy)
            if dr:
                p.z -= dr * free * max(0.0, -math.cos(t)) ** 2
            pts.append(p)
        sweep("coil loop", pts, rc, cable, r, sides=4, closed=True, uv_len=.08, phase=rng.uniform(0, 1))
    for tt in ties:
        c, ax = base(tt), tang(tt)
        if tie_kind == "strap":
            band("velcro strap", c, ax, Rp + rc * .9, .016, .0022, M["strap"], r, n=12)
        else:
            tm = M["tie_red"] if tie_kind == "red" else M["tie_wht"]
            band("twist tie", c, ax, Rp + rc * .9, .0035, .0012, tm, r, n=10)
            d = (nrm(tt) * .5 + Vector((0, -1, 0)) * .85).normalized()
            p0 = c + d * (Rp + rc + .001)
            sweep("tie tail", [p0, p0 + d * .008 + ax * .002, p0 + d * .016 - ax * .001 + Vector((0, 0, -.004))],
                  .0011, tm, r, sides=3)

    def exit_pt(t, out=.7):
        return base(t) + nrm(t) * (Rp * out), tang(t)

    def lead(t, sgn, p_end, rad, n=14, mat_=cable, handle=.10):
        p0, d0 = exit_pt(t)
        d0 = (d0 * sgn + Vector((0, 0, -.8))).normalized()
        pts = bez(p0, p0 + d0 * .06, Vector(p_end) + Vector((0, 0, handle)), p_end, n)
        sweep("lead", pts, rad, mat_, r, sides=4, uv_len=.08)
    return r, dict(base=base, nrm=nrm, tang=tang, lead=lead, exit_pt=exit_pt, yc=yc, Rp=Rp)


def cable_hank_a():
    """Black power cable, red twist ties, round-pin plug hanging below."""
    rc = .0042
    r, h = hank("DECOR.cable_hank_a", M["cable_blk"], rc, 8, .296, .42, (2.05, math.pi, 2 * math.pi - 2.05), "red", 21,
                spread=1.1, wig=.006, yspread=1.6, npts=32)
    yc = h["yc"]
    plug_top = Vector((-.05, yc - .018, -.70 + .077))
    h["lead"](math.pi + .3, 1, plug_top, rc)
    power_plug(r, plug_top)
    p0, d0 = h["exit_pt"](math.pi / 2 + .55)
    pts = bez(p0, p0 + (d0 + Vector((0, 0, -.6))).normalized() * .04, p0 + Vector((.03, -.012, -.07)),
              p0 + Vector((.026, -.014, -.12)), 8)
    sweep("cable end", pts, rc, M["cable_blk"], r, sides=4, uv_len=.08, cap1=True)
    return r, {}


def cable_hank_b():
    """Grey thinner cable, two black hook-and-loop straps, loose bottom with two drooping loops, barrel plug."""
    rc = .003
    r, h = hank("DECOR.cable_hank_b", M["cable_gry"], rc, 9, .31, .43, (1.75, 2 * math.pi - 1.75), "strap", 22,
                spread=1.5, wig=.008, droop=(2, 6), yspread=1.35, npts=30)
    yc = h["yc"]
    plug_top = Vector((.06, yc - .02, -.70 + .046))
    h["lead"](math.pi - .35, -1, plug_top, rc)
    barrel_plug(r, plug_top)
    p0, d0 = h["exit_pt"](2 * math.pi - 1.4)
    pts = bez(p0, p0 + (-d0 + Vector((0, 0, -.6))).normalized() * .03, p0 + Vector((-.02, -.01, -.05)),
              p0 + Vector((-.024, -.012, -.09)), 7)
    sweep("cable end", pts, rc, M["cable_gry"], r, sides=4, uv_len=.08, cap1=True)
    return r, {}


def cable_hank_c():
    """Black AV cable with white twist ties; one end splits into three generic RCA plugs (red / white / yellow)."""
    rc = .0034
    r, h = hank("DECOR.cable_hank_c", M["cable_blk"], rc, 7, .315, .40, (1.9, 2 * math.pi - 1.6), "white", 23,
                spread=1.3, wig=.007, yspread=2.0, npts=32)
    yc = h["yc"]
    sp_top = Vector((-.015, yc - .02, -.575))
    h["lead"](math.pi + .2, 1, sp_top, rc)
    lathe_r("splitter", [(.003, -.03), (.0052, -.026), (.0058, -.008), (.0038, 0)], M["plug_blk"], r, segs=8,
            matrix=Tr(sp_top))
    for k, (dx, dy, mat_) in enumerate(((-.016, .004, M["plug_red"]), (0.0, -.006, M["plug_wht"]),
                                         (.017, .002, M["plug_yel"]))):
        top = sp_top + Vector((dx, dy, -.70 + .054 - sp_top.z))
        p0 = sp_top + Vector((dx * .2, dy * .2, -.03))
        sweep("rca lead", bez(p0, p0 + Vector((dx * .3, dy * .3, -.02)), top + Vector((0, 0, .03)), top, 7), .0022,
              M["cable_blk"], r, sides=3, uv_len=.08)
        rca_plug(r, top, mat_)
    return r, {}


# ================================================================ DECOR.tube_light

def tube_light():
    """Twin-tube fluorescent batten on two 0.45 m hanger wires. Origin = ceiling (top), hangs down."""
    r = m.empty("DECOR.tube_light")
    zb = -.45
    for x in (-.45, .45):
        lathe_r("canopy", [(.004, -.016), (.012, -.014), (.028, -.007), (.029, -.002), (.026, 0)], M["fix_paint"], r,
                segs=12, matrix=Tr((x, 0, 0)))
        sweep("hanger wire", [(x, 0, -.012), (x, 0, zb + .02)], .0011, M["wire"], r, sides=4, uv_len=.2)
        lathe_r("wire gripper", [(.0035, zb + .002), (.0045, zb + .006), (.0045, zb + .03), (.0025, zb + .036)],
                M["alu"], r, segs=8, matrix=Tr((x, 0, 0)))
    sweep("supply cord", bez((.36, .014, -.004), (.40, .03, -.16), (.33, .04, -.36), (.29, .012, zb + .004), 12), .0028,
          M["plug_blk"], r, sides=4, uv_len=.1)
    lathe_r("cord grommet", [(.0035, zb), (.0062, zb + .001), (.0055, zb + .006), (.0034, zb + .007)], M["black"], r,
            segs=8, matrix=Tr((.29, .012, 0)))
    E.blk("gear tray", (-.625, -.032, zb - .042), (.625, .032, zb), M["fix_paint"], r, bev=.004, uv=.3)
    for s in (-1, 1):                      # reflector wings: bent sheet out to y = ±0.06
        y0, y1, z0, z1 = s * .031, s * .06, zb - .040, zb - .060
        mk("reflector", [(-.625, y0, z0), (.625, y0, z0), (.625, y1, z1), (-.625, y1, z1)], [(0, 1, 2, 3)],
           M["fix_paint"], r, smooth=False, uvbox=.5)
        mk("reflector lip", [(-.625, y1, z1), (.625, y1, z1), (.625, y1 + s * .0, z1 - .006), (-.625, y1, z1 - .006)],
           [(0, 1, 2, 3)], M["fix_paint"], r, smooth=False, uvbox=.5)
    for s in (-1, 1):
        mk("end plate", [(s * .625, -.06, zb - .066), (s * .625, .06, zb - .066), (s * .625, .032, zb),
                         (s * .625, -.032, zb)], [(0, 1, 2, 3)], M["fix_paint"], r, smooth=False, uvbox=.2)
        E.blk("lampholder", (min(s * .598, s * .622), -.048, -.55), (max(s * .598, s * .622), .048, zb - .045),
              M["holder"], r, bev=.003, uv=.1)
    zt, rt = -.5235, .0128
    for y in (-.03, .03):
        sweep("tube", [(-.575, y, zt), (.575, y, zt)], rt, M["tube_glow"], r, sides=12, uv_len=.5)
        for s in (-1, 1):
            sweep("tube end", [(s * .575, y, zt), (s * .586, y, zt)], rt, M["tube_end"], r, sides=12)
            m.cyl("tube cap", (s * .592, y, zt), .0132, .012, M["alu"], r, axis="X", verts=10, bev=0, uv=.1)
    return r, {"origin": "천장 매다는 점 (위). 아래(웹 -Y)로 0.55 m", "tubes_local": [[0, -.5235, .03], [0, -.5235, -.03]],
               "tube_length": 1.15, "glow_material": "decor tube glow"}


# ================================================================ DECOR.bulb_cord

def bulb_cord():
    """Bare bulb on a twisted cloth cord with porcelain rose and lampholder. Origin = ceiling (top)."""
    r = m.empty("DECOR.bulb_cord")
    lathe_r("ceiling rose", [(.006, -.034), (.0085, -.028), (.016, -.024), (.033, -.016), (.039, -.007), (.04, -.002),
                             (.038, 0)], M["porcelain"], r, segs=12)

    def peanut(a):                       # two-strand cross-section (wide 3 r × 1.3 r)
        q = 1 + .5 * math.cos(2 * a)
        return (q * math.cos(a), q * math.sin(a))
    zs = np.linspace(-.03, -.737, 36)
    sweep("twisted cord", [(0, 0, z) for z in zs], .0021, M["cord"], r, sides=6, profile=peanut,
          twist=math.radians(60), uv_len=.03)
    lathe_r("lampholder", [(.0135, -.80), (.0196, -.796), (.0198, -.758), (.0175, -.749), (.009, -.738), (.0042, -.734)],
            M["porcelain"], r, segs=12)
    lathe_r("bulb cap", [(.0124, -.8195), (.0134, -.81), (.0134, -.80)], M["brass"], r, segs=12)
    lathe_r("bulb", [(0, -.9), (.015, -.899), (.024, -.894), (.0285, -.886), (.030, -.874), (.0285, -.862), (.024, -.851),
                     (.0175, -.84), (.0135, -.83), (.0124, -.8195)], M["bulb_glow"], r, segs=12)
    return r, {"origin": "천장 매다는 점 (위). 아래(웹 -Y)로 0.9 m", "bulb_local": [0, -.868, 0],
               "glow_material": "decor bulb glow"}


# ================================================================ DECOR.projector_screen

def projector_screen():
    """Roller-case projection screen, black masking border, weighted bottom bar. Origin = bottom centre.
    The white face is its own mesh 'DECOR.projector_screen.face' with UV 0..1 (runtime may project onto it)."""
    r = m.empty("DECOR.projector_screen")
    zc = 1.66
    extrude_x("case", rrect_yz(0, zc, .036, .036, .016), -1.27, 1.27, M["case"], r, caps=False)
    for s in (-1, 1):
        extrude_x("end cap", rrect_yz(0, zc, .04, .04, .018), min(s * 1.27, s * 1.30), max(s * 1.27, s * 1.30),
                  M["black"], r, caps=True, uvbox=.1)
    E.blk("slot lip", (-1.225, -.018, 1.621), (1.225, .002, 1.627), M["black"], r, bev=0, uv=.3)
    xs = [-1.2, -1.15] + list(np.linspace(-1.15, 1.15, 13)[1:-1]) + [1.15, 1.2]
    zs = [.035, .085] + list(np.linspace(.085, 1.47, 9)[1:-1]) + [1.47, 1.632]
    nx, nz = len(xs), len(zs)

    def fy(x, z):
        curl = .006 * (abs(x) / 1.2) ** 8
        rip = .0012 * math.sin(z * 11 + x * .7) * min(1.0, max(0.0, (z - .04) / .4))
        return -.008 + curl + rip
    verts = [(x, fy(x, z), z) for z in zs for x in xs]
    face_f, face_uv, bord_f = [], [], []
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = (j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
            if i == 0 or i == nx - 2 or j == 0 or j == nz - 2:
                bord_f.append(f)
            else:
                face_f.append(f)
                face_uv.append([((verts[k][0] + 1.15) / 2.3, (verts[k][2] - .085) / 1.385) for k in f])
    mk("DECOR.projector_screen.face", verts, face_f, M["screen"], r, uvs=face_uv)
    mk("screen border", verts, bord_f, M["border"], r, uvbox=.3)
    E.blk("bottom bar", (-1.215, -.024, 0), (1.215, .004, .038), M["bar"], r, bev=.003, uv=.3)
    for s in (-1, 1):
        E.blk("bar end", (min(s * 1.215, s * 1.228), -.026, 0), (max(s * 1.215, s * 1.228), .006, .04), M["black"], r,
              bev=.002, uv=.1)
    sweep("pull strap", [(-.022, -.024, .024), (-.022, -.031, .014), (-.01, -.036, .006), (.01, -.036, .006),
                         (.022, -.031, .014), (.022, -.024, .024)], .0022, M["black"], r, sides=4, ell=(1, 3))
    return r, {"face": "DECOR.projector_screen.face", "face_size": [2.3, 1.385], "face_uv": "0..1 (u 오른쪽, v 위)"}


# ================================================================ DECOR.curtain

def curtain():
    """One 2 m drop of deep-navy velvet with real folds (8 uneven folds, tight heading under a ceiling track).
    Origin = bottom centre; depth ±0.075; track top at 3.1 m."""
    r = m.empty("DECOR.curtain")
    rng = np.random.default_rng(71)
    k, NU = 8, 96                                   # 8 folds, 12 samples per fold
    vs = [0, .015, .06, .2, .42, .64, .82, .93, .975, 1.0]
    z_top = 3.065
    fx = rng.uniform(.4, 1.8, 4)
    fz = rng.uniform(.3, 1.4, 4)
    ph = rng.uniform(0, 2 * math.pi, 6)
    wa = rng.uniform(.6, 1.0, 3) * np.array((.035, .022, .012))

    def sstep(a, b, x):
        t = min(1.0, max(0.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)

    def warp(u):                                    # uneven fold widths (monotonic, fixed ends)
        return u + sum(wa[j] * math.sin(math.pi * (2, 3, 5)[j] * u) for j in range(3))

    def point(u, v):
        free = (1 - v) ** 1.2
        phi = sum(.5 * math.sin(2 * math.pi * (fx[j] * u + fz[j] * v) + ph[j]) for j in range(4)) * free
        th = 2 * math.pi * k * warp(u) + phi
        A0 = .072 - .006 * v - .05 * sstep(.8, 1.0, v)
        A = A0 * (1 + .2 * math.sin(2 * math.pi * u * 3.3 + ph[4]) * free + .1 * math.sin(2 * math.pi * u * 6.1 + ph[5]))
        y = -A * (math.sin(th) + .08 * math.sin(2 * th + .6))
        taper = sstep(0, .025, u) * sstep(1, .975, u)
        x = -1 + 2 * u + .15 * A0 * math.cos(th) * taper
        z = v * z_top
        if v == 0:
            z = .006 + .006 * math.sin(th + 1.0)
        return [x, y, z]
    grid = [[point(i / NU, v) for i in range(NU + 1)] for v in vs]
    ylo = min(p[1] for row in grid for p in row)
    yhi = max(p[1] for row in grid for p in row)
    for row in grid:
        for p in row:
            p[1] = (p[1] - (ylo + yhi) / 2) * .149 / (yhi - ylo)
    verts, uvs_v = [], []
    for j, row in enumerate(grid):
        for i, p in enumerate(row):
            verts.append(p)
            uvs_v.append((i / NU * 2.7 / .5, p[2] / .5))
    W = NU + 1
    faces, uvs = [], []
    for j in range(len(vs) - 1):
        for i in range(NU):
            f = (j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i)
            faces.append(f)
            uvs.append([uvs_v[q] for q in f])
    mk("velvet drop", verts, faces, M["velvet"], r, uvs=uvs)
    E.blk("ceiling track", (-1.0, -.02, z_top), (1.0, .02, 3.1), M["track"], r, bev=.003, uv=.3)
    return r, {"tile": 2.0, "note": "여러 폭을 2 m 간격으로 나란히 이어 벽을 덮는다"}


# ================================================================ DECOR.sign_plates_a/b

WHITE, RED, BLUE = (.87, .86, .81), (.64, .08, .06), (.06, .19, .48)
YELLOW, BLACK = (.90, .68, .08), (.035, .035, .04)


def outline(shape):
    kind = shape[0]
    if kind == "rect":
        w, h = shape[1], shape[2]
        rc, pts = .014, []
        for cx, cz, a0 in ((w / 2 - rc, h / 2 - rc, 0), (-w / 2 + rc, h / 2 - rc, 90), (-w / 2 + rc, -h / 2 + rc, 180),
                           (w / 2 - rc, -h / 2 + rc, 270)):
            for kk in range(4):
                a = math.radians(a0 + 90 * kk / 3)
                pts.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
        return pts
    if kind == "disc":
        R = shape[1]
        return [(R * math.cos(2 * math.pi * i / 36), R * math.sin(2 * math.pi * i / 36)) for i in range(36)]
    if kind == "poly":                     # regular polygon with rounded corners, vertex up (3 = triangle, 4 = diamond)
        n, R, rc = shape[1], shape[2], .02
        r_in = R * math.cos(math.pi / n)
        sc = (r_in - rc) / r_in
        pts = []
        for kk in range(n):
            th = math.pi / 2 + 2 * math.pi * kk / n
            cx, cz = R * sc * math.cos(th), R * sc * math.sin(th)
            for j in range(4):
                a = th - math.pi / n + (2 * math.pi / n) * j / 3
                pts.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
        return pts
    raise ValueError(kind)


def picto_sd(pic, X, Y, w, h):
    """Signed distance of the pictogram (plate-local metres, centred). No letters, no marks of real organisations."""
    kind = pic[0]
    S = min(w, h)
    if kind == "arrow":
        Xr, Yr = rot2(X, Y, pic[1])
        L, T = (w if pic[1] % 180 == 0 else h) * .78, S
        shaft = sd_box(Xr + L * .12, Yr, L * .32, T * .085)
        head = sd_poly(Xr, Yr, [(L * .5, 0), (L * .1, T * .26), (L * .1, -T * .26)])
        return np.minimum(shaft, head)
    if kind == "darrow":
        L, T = w * .8, h
        shaft = sd_box(X, Y, L * .34, T * .09)
        h1 = sd_poly(X, Y, [(L * .5, 0), (L * .27, T * .26), (L * .27, -T * .26)])
        h2 = sd_poly(X, Y, [(-L * .5, 0), (-L * .27, -T * .26), (-L * .27, T * .26)])
        return np.minimum(shaft, np.minimum(h1, h2))
    if kind == "circlebar":
        ring = np.abs(np.hypot(X, Y) - .39 * S) - .065 * S
        Xr, Yr = rot2(X, Y, 45)
        return np.minimum(ring, sd_box(Xr, Yr, .39 * S, .06 * S))
    if kind == "bar":
        return sd_box(X, Y, .31 * S, .075 * S, .01 * S)
    if kind in ("tri_outline", "tri_fill"):
        Rt = .40 * S if kind == "tri_outline" else .22 * S
        yo = -.03 * S
        tri = [(0, Rt + yo), (-Rt * .866, -Rt * .5 + yo), (Rt * .866, -Rt * .5 + yo)]
        d = sd_poly(X, Y, tri) - .012 * S
        if kind == "tri_fill":
            return d
        inner = sd_poly(X, Y, [(0, Rt * .3 + yo), (-Rt * .26, -Rt * .15 + yo), (Rt * .26, -Rt * .15 + yo)])
        return np.minimum(np.abs(d + .05 * S) - .05 * S, inner)
    if kind in ("plus", "saltire"):
        if kind == "saltire":
            X, Y = rot2(X, Y, 45)
        a = .34 * S
        return np.minimum(sd_box(X, Y, a, .085 * S), sd_box(X, Y, .085 * S, a))
    if kind == "hand":
        S = S * 1.05
        X = X + .07 * S
        Y = Y + .07 * S
        d = sd_box(X, Y + .12 * S, .2 * S, .19 * S, .06 * S)
        for fx_, top in ((-.15, .40), (-.05, .47), (.05, .45), (.15, .36)):
            d = np.minimum(d, sd_capsule(X, Y, (fx_ * S, .0), (fx_ * S, top * S), .046 * S))
        return np.minimum(d, sd_capsule(X, Y, (.17 * S, -.13 * S), (.36 * S, .05 * S), .05 * S))
    if kind == "dots":
        rows, cols = pic[1], pic[2]
        d = np.full(X.shape, 1.0)
        for i in range(rows):
            for j in range(cols):
                cx = (j - (cols - 1) / 2) * w * .72 / max(cols - 1, 1)
                cy = (i - (rows - 1) / 2) * h * .58 / max(rows - 1, 1)
                rd = min(w * .72 / cols, h * .58 / rows) * (.34 if (i + j) % 2 == 0 else .24)
                d = np.minimum(d, np.hypot(X - cx, Y - cy) - rd)
        return d
    raise ValueError(kind)


def paint_sign_atlas(plates, name, seed):
    """All plates of one set in one 1024 atlas: enamel colour, border line, pictogram, chipped edges with
    dark ground-coat rims and rusty iron, rust run-off below screw holes, grime."""
    N = 1024
    rng = np.random.default_rng(seed)
    n_chip, n_fine = m.fbm(N, 26, rng, 5), m.fbm(N, 110, rng, 2)
    n_big, n_rust = m.fbm(N, 4, rng, 4), m.fbm(N, 40, rng, 3)
    alb = np.ones((N, N, 3)) * np.array((.10, .08, .07))
    rough = np.full((N, N), .8)
    hgt = np.zeros((N, N))
    bbs = [p["bb"] for p in plates]
    for scale in range(1500, 200, -20):
        sizes = [(int(math.ceil((b[2] - b[0]) * scale)), int(math.ceil((b[3] - b[1]) * scale))) for b in bbs]
        pos = pack(sizes)
        if pos:
            break
    for p, (x0, y0), (wc, hc) in zip(plates, pos, sizes):
        minx, minz, maxx, maxz = p["bb"]
        xs = minx + (np.arange(wc) + .5) / scale
        zs = maxz - (np.arange(hc) + .5) / scale
        X, Y = np.meshgrid(xs, zs)
        sl = (slice(y0, y0 + hc), slice(x0, x0 + wc))
        px = 1 / scale
        d = sd_poly(X, Y, p["pts"])
        nb, nf, nc, nr = n_big[sl], n_fine[sl], n_chip[sl], n_rust[sl]
        fade = (.9 + .14 * nb)[..., None]
        col = np.array(p["col"])
        img = np.ones((hc, wc, 3)) * col * fade
        if p["col"] == WHITE:
            img = mixc(img, (.80, .74, .58), .3 * nb)
        if p.get("border") is not None:
            bd = np.abs(d + .019) - .0045
            img = mixc(img, np.array(p["border"]) * fade, np.clip(.5 - bd / px, 0, 1))
        pd = picto_sd(p["pic"], X - p.get("pic_off", (0, 0))[0], Y - p.get("pic_off", (0, 0))[1], maxx - minx,
                      maxz - minz)
        pa = np.clip(.5 - pd / px, 0, 1)
        img = mixc(img, np.array(p["pcol"]) * fade, pa)
        e = np.clip(1 + d / .022, 0, 1) ** 1.5
        hw = np.zeros_like(d)
        for hx, hz in p["holes"]:
            hw = np.maximum(hw, np.clip(1 - (np.hypot(X - hx, Y - hz) - .004) / .016, 0, 1))
        v = nc + .30 * e + .26 * hw + .08 * (nf - .5)
        chip = m._smooth(v, .745, .76)
        halo = np.clip(m._smooth(v, .705, .745) - chip, 0, 1)
        iron = mixc(np.ones((hc, wc, 3)) * np.array((.10, .08, .07)), (.42, .20, .08), nr)
        img = mixc(img, (.07, .08, .11), halo * .85)
        img = mixc(img, iron, chip)
        streak = np.zeros_like(d)
        for hx, hz in p["holes"]:
            dz = hz - Y
            ww = .003 + .006 * np.clip(dz / .12, 0, 1)
            st = np.exp(-((X - hx - .003 * np.sin(dz * 60)) / ww) ** 2) * (dz > 0) * np.exp(-dz / rng.uniform(.05, .13))
            streak = np.maximum(streak, st)
        img = mixc(img, (.36, .17, .07), np.clip(streak * .6, 0, 1))
        g = m._smooth(nb, .45, .85) * .5 + .45 * np.clip((minz + .12 - Y) / .12, 0, 1)
        img = img * (1 - .22 * g[..., None])
        hole = np.zeros_like(d)
        for hx, hz in p["holes"]:
            hole = np.maximum(hole, np.clip(.5 - (np.hypot(X - hx, Y - hz) - .0034) / px, 0, 1))
        img = mixc(img, (.02, .02, .02), hole)
        alb[sl] = img
        rough[sl] = np.clip(.14 + .2 * g + .08 * nf + .7 * chip + .3 * halo + .4 * streak, .05, 1)
        hgt[sl] = -.8 * chip - .25 * halo + .06 * pa - hole
        p["uvmap"] = (lambda lx, lz, x0=x0, y0=y0, minx=minx, maxz=maxz, s=scale:
                      ((x0 + (lx - minx) * s) / N, 1 - (y0 + (maxz - lz) * s) / N))
    return amat(name, alb, rough, hgt, normal=.6)


def sign_plates(root_name, specs, mat_name, seed):
    r = m.empty(root_name)
    rng = np.random.default_rng(seed)
    YB = -.0095                            # batten front face = plate backs; battens run to y = +0.02 (wall)
    BATTENS = (.225, .795)
    for zb in BATTENS:
        E.blk("batten", (-.8, YB, zb - .025), (.8, .02, zb + .025), M["batten"], r, bev=.004, uv=.6)
    plates = []
    for s in specs:
        pts = outline(s["shape"])
        th = math.radians(s.get("rot", 0.0))
        cx, cz = s["c"]
        xs_, zs_ = [q[0] for q in pts], [q[1] for q in pts]
        bb = (min(xs_), min(zs_), max(xs_), max(zs_))
        holes = []
        for zb in BATTENS:
            cand = []
            for xl in np.linspace(bb[0], bb[2], 240):
                zl = (zb - cz + xl * math.sin(th)) / math.cos(th)
                if sd_poly(np.array([xl]), np.array([zl]), pts)[0] < -.024:
                    cand.append((xl, zl))
            if len(cand) >= 2 and cand[-1][0] - cand[0][0] > .12:
                holes += [cand[0], cand[-1]]
            elif cand:
                holes.append(cand[len(cand) // 2])
        plates.append(dict(s, pts=pts, bb=bb, th=th, holes=holes))
    mat_ = paint_sign_atlas(plates, mat_name, seed + 1)
    for p in plates:
        cx, cz = p["c"]
        yb = YB - .0034 * p.get("layer", 0)
        Mx = Tr((cx, yb, cz)) @ Matrix.Rotation(p["th"], 4, "Y") @ Rx(p.get("lean", 0.0))
        pts = p["pts"]
        n = len(pts)
        cen = (sum(q[0] for q in pts) / n, sum(q[1] for q in pts) / n)
        inset = []
        for i in range(n):
            a, b = Vector(pts[i - 1]), Vector(pts[(i + 1) % n])
            tdir = (b - a).normalized()
            nrm_ = Vector((tdir.y, -tdir.x))
            inset.append((pts[i][0] - nrm_.x * .007, pts[i][1] - nrm_.y * .007))
        loc = [(q[0], -.0004, q[1]) for q in pts] + [(q[0], -.0031, q[1]) for q in inset] + [(cen[0], -.0036, cen[1])]
        uvl = [p["uvmap"](q[0], q[1]) for q in pts] + [p["uvmap"](q[0], q[1]) for q in inset] + [p["uvmap"](*cen)]
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + \
                [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
        mk("plate", [Mx @ Vector(v) for v in loc], faces, mat_, r, uvs=[[uvl[q] for q in f] for f in faces])
        for hi, (hx, hz) in enumerate(p["holes"]):
            if hi in p.get("missing", ()):
                continue
            S = Mx @ Tr((hx, -.0031, hz)) @ Rx(90)
            lathe_r("screw head", [(.0062, 0), (.0059, .0012), (.0045, .0026), (.0022, .0034), (0, .0036)], M["screw"], r,
                    segs=8, matrix=S)
            obox("screw slot", (.0095, .0011, .0014), S @ Rz(rng.uniform(0, math.pi)) @ Tr((0, 0, .0031)), M["black"], r)
    # two screws holding each batten to the wall (between plates)
    for zb in BATTENS:
        for x in (-.785, .785):
            S = Tr((x, YB, zb)) @ Rx(90)
            lathe_r("batten screw", [(.0062, 0), (.0059, .0012), (.0045, .0026), (.0022, .0034), (0, .0036)], M["screw"],
                    r, segs=8, matrix=S)
    return r


SIGNS_A = [
    dict(shape=("rect", .62, .40), c=(-.47, .80), rot=-1.5, col=BLUE, border=WHITE, pic=("arrow", 0), pcol=WHITE),
    dict(shape=("disc", .19), c=(.02, .91), layer=1, col=WHITE, pic=("circlebar",), pcol=RED, lean=-.6),
    dict(shape=("rect", .30, .30), c=(.50, .84), rot=3.5, col=YELLOW, border=BLACK, pic=("tri_outline",), pcol=BLACK),
    dict(shape=("rect", .40, .27), c=(-.52, .30), rot=2.0, col=RED, border=WHITE, pic=("saltire",), pcol=WHITE),
    dict(shape=("rect", .30, .42), c=(-.06, .21), col=WHITE, border=RED, pic=("hand",), pcol=BLACK),
    dict(shape=("rect", .36, .24), c=(.44, .27), rot=-3.0, col=BLUE, border=WHITE, pic=("dots", 3, 5), pcol=WHITE),
]
SIGNS_B = [
    dict(shape=("rect", .66, .22), c=(-.40, .875), rot=1.0, col=WHITE, border=RED, pic=("darrow",), pcol=BLACK),
    dict(shape=("disc", .17), c=(.12, .93), col=RED, border=WHITE, pic=("bar",), pcol=WHITE),
    dict(shape=("poly", 3, .21), c=(.55, .86), rot=-2.0, col=YELLOW, border=BLACK, pic=("tri_fill",), pcol=BLACK,
         pic_off=(0, -.01)),
    dict(shape=("poly", 4, .185), c=(-.55, .26), col=BLUE, border=WHITE, pic=("plus",), pcol=WHITE),
    dict(shape=("rect", .32, .32), c=(-.08, .28), rot=-4.0, col=WHITE, border=BLUE, pic=("hand",), pcol=BLUE,
         missing=(1,), lean=1.0),
    dict(shape=("rect", .42, .26), c=(.45, .1351), rot=1.5, col=YELLOW, border=BLACK, pic=("dots", 2, 6), pcol=BLACK,
         layer=1),
]


def sign_plates_a():
    return sign_plates("DECOR.sign_plates_a", SIGNS_A, "decor sign plates a", 91), {}


def sign_plates_b():
    return sign_plates("DECOR.sign_plates_b", SIGNS_B, "decor sign plates b", 95), {}


# ================================================================ DECOR.paint_cans

PAINT = {"blue": (.10, .26, .62), "red": (.70, .10, .07), "yellow": (.93, .70, .10), "cream": (.90, .87, .76),
         "green": (.16, .48, .26), "orange": (.90, .40, .07)}


def can_profile(R, H, kind):
    p = [(R - .002, 0.0), (R + .0025, .003), (R + .0025, .008), (R, .012),        # bottom chime
         (R, H - .012),                                                            # side
         (R + .003, H - .007), (R + .0035, H - .002), (R + .001, H), (R - .004, H - .001),   # top chime
         (R - .006, H - .006)]                                                     # lid well
    idx = {"side0": 3, "side1": 4, "rim": 7, "well": 9}
    if kind in ("closed", "lying"):
        p += [(R - .0085, H - .004), (R - .012, H - .007), (0, H - .0075)]
    else:
        p += [(R - .003, H - .012), (R - .003, H - .035)]
    acc = [0.0]
    for a, b in zip(p, p[1:]):
        acc.append(acc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return p, idx, acc


LID_PROF = lambda R: [(R - .0095, -.0065), (R - .0065, -.003), (R - .006, 0), (R - .0085, .0018), (R - .012, .0005),
                      (0, .0005)]


def paint_can_atlas(cans, lids, swatches, stick_col, rng):
    N = 1024
    nA, nB, nC = m.fbm(N, 6, rng, 5), m.fbm(N, 30, rng, 3), m.fbm(N, 80, rng, 2)
    nS = m.fbm(N, 4, rng, 3, sx=.15, sy=12)
    alb = np.ones((N, N, 3)) * .5
    rough = np.full((N, N), .4)
    metal = np.zeros((N, N))
    hgt = np.zeros((N, N))

    def tin(sl, shape):
        a = np.ones(shape + (3,)) * np.array((.60, .61, .60))
        a = a * (.80 + .3 * nA[sl][..., None]) * (.93 + .1 * nS[sl][..., None])
        a = mixc(a, (.62, .58, .48), .25 * m._smooth(nA[sl], .55, .8))       # warm tint / lacquer
        return a

    others = list(PAINT)
    for ci, c in enumerate(cans):
        rows, cols = 200, 512
        x0, y0 = (ci % 2) * 512, (ci // 2) * 200
        sl = (slice(y0, y0 + rows), slice(x0, x0 + cols))
        c["region"] = (x0 / N, 1 - (y0 + rows) / N, (x0 + cols) / N, 1 - y0 / N)
        R, prof, idx, acc = c["R"], c["prof"], c["idx"], c["acc"]
        L = acc[-1]
        U = (np.arange(cols) + .5) / cols
        F = 1 - (np.arange(rows) + .5) / rows
        UU, FF = np.meshgrid(U, F)
        Cc = 2 * math.pi * R
        XP, SP = UU * Cc, FF * L
        pxm = Cc / cols
        a = tin(sl, (rows, cols))
        mt = np.full((rows, cols), .85)
        rg = .30 + .2 * nB[sl]
        h = .12 * nC[sl] + .25 * nA[sl]
        ds = np.abs(((XP - .12 * Cc + Cc / 2) % Cc) - Cc / 2)
        seam = np.clip(1 - ds / .0018, 0, 1)
        a = a * (1 - .25 * seam[..., None])
        h += .5 * seam
        s0, s1, srim, swell = acc[idx["side0"]], acc[idx["side1"]], acc[idx["rim"]], acc[idx["well"]]
        gb = np.clip((s0 + .03 - SP) / .04, 0, 1)
        rust = m._smooth(nC[sl], .6, .7) * gb
        a = mixc(a * (1 - .3 * gb[..., None]), (.38, .20, .09), rust * .8)
        rg += .3 * gb + .4 * rust
        mt -= .6 * rust
        col = np.array(PAINT[c["col"]])
        paint = np.zeros((rows, cols))
        pc = np.ones((rows, cols, 3)) * col
        flood = m._smooth(nB[sl] + (SP - s1) / .01 * .25, .52, .6) * (SP > s1 - .006)
        if c["kind"] in ("open", "ajar"):
            flood = np.maximum(flood, (SP > srim - .001).astype(float))
        else:
            lid = SP > swell
            ring = np.clip(1 - np.abs(SP - swell - .006) / .007, 0, 1)
            flood = np.maximum(flood, lid * m._smooth(nB[sl] * .8 + ring * .5, .55, .6))
        paint = np.maximum(paint, flood)
        nd = int(rng.integers(8, 14))
        for kk in range(nd):
            xd = rng.uniform(0, Cc)
            w = rng.uniform(.004, .011)
            Ld = (s1 - s0) * rng.choice([.12, .3, .5, .8, 1.02], p=[.25, .25, .2, .15, .15])
            other = rng.random() < .22
            cc = np.array(PAINT[rng.choice([o for o in others if o != c["col"]])]) if other else col
            top = s1 + .003
            bot = top - Ld
            wob = .0015 * np.sin(SP * 90 + kk)
            dx = ((XP - xd - wob + Cc / 2) % Cc) - Cc / 2
            taper = w * (.55 + .45 * np.clip((SP - bot) / (Ld + 1e-6), 0, 1))
            dcap = np.where(SP > bot, np.abs(dx) - taper / 2, np.hypot(dx, SP - bot) - taper / 2)
            dcap = np.where(SP > top + .004, 1.0, dcap)
            bulb = np.hypot(dx, SP - (bot + .3 * w)) - .42 * w
            mask = np.clip(.5 - np.minimum(dcap, bulb) / pxm, 0, 1)
            pc = mixc(pc, cc, mask)
            paint = np.maximum(paint, mask)
        for kk in range(int(rng.integers(1, 3))):         # finger smudges of another colour
            cc = np.array(PAINT[rng.choice([o for o in others if o != c["col"]])])
            xd, sd_ = rng.uniform(0, Cc), rng.uniform(s0 + .02, s1 - .02)
            dx = ((XP - xd + Cc / 2) % Cc) - Cc / 2
            dd = np.hypot(dx, (SP - sd_) * 1.6) - rng.uniform(.006, .014) * (1 + .5 * (nB[sl] - .5))
            mask = np.clip(.5 - dd / pxm, 0, 1) * .85
            pc = mixc(pc, cc, mask)
            paint = np.maximum(paint, mask)
        pcol = pc * (.86 + .16 * nB[sl][..., None])
        a = a * (1 - paint[..., None]) + pcol * paint[..., None]
        mt = mt * (1 - paint)
        rg = rg * (1 - paint) + (.24 + .15 * nC[sl]) * paint
        h = h + paint * .55
        alb[sl], rough[sl], metal[sl], hgt[sl] = a, np.clip(rg, .1, 1), np.clip(mt, 0, 1), h
    for li, ld in enumerate(lids):                         # planar lid regions
        n = 212
        x0, y0 = li * 212, 600
        sl = (slice(y0, y0 + n), slice(x0, x0 + n))
        ld["region"] = (x0 / N, 1 - (y0 + n) / N, (x0 + n) / N, 1 - y0 / N)
        Rl = ld["R"] - .006
        g = (np.arange(n) + .5) / n * 2 - 1
        X, Y = np.meshgrid(g, -g)
        rp = np.hypot(X, Y) * Rl
        ang = np.arctan2(Y, X)
        a = tin(sl, (n, n))
        col = np.array(PAINT[ld["col"]])
        ring = (rp > Rl - .011) * m._smooth(nB[sl] + .25, .5, .58)
        smear = np.zeros((n, n))
        for kk in range(4):
            a0 = rng.uniform(-math.pi, math.pi)
            da = np.abs((ang - a0 + math.pi) % (2 * math.pi) - math.pi)
            smear = np.maximum(smear, (da < rng.uniform(.15, .5)) * (rp > Rl - rng.uniform(.015, .04)))
        paint = np.clip(np.maximum(ring, smear * m._smooth(nB[sl], .4, .5)), 0, 1)
        pcol = col * (.86 + .16 * nB[sl][..., None])
        alb[sl] = a * (1 - paint[..., None]) + pcol * paint[..., None]
        rough[sl] = (.32 + .15 * nB[sl]) * (1 - paint) + (.26 + .1 * nC[sl]) * paint
        metal[sl] = .85 * (1 - paint)
        hgt[sl] = .3 * nA[sl] + .5 * paint + .6 * np.clip(1 - np.abs(rp - (Rl - .006)) / .002, 0, 1)
    sx0 = 848                                              # stir stick region (176 × 212), length = vertical
    sl = (slice(600, 812), slice(sx0, sx0 + 176))
    rows, cols = 212, 176
    Fv = 1 - (np.arange(rows) + .5) / rows
    FF = np.repeat(Fv[:, None], cols, 1)
    grain = m.fbm(256, 4, rng, 4, sx=6, sy=.25)[:rows, :cols]
    wood = np.ones((rows, cols, 3)) * np.array((.72, .58, .40)) * (.82 + .3 * grain[..., None])
    edge = .45 + .03 * np.sin(np.arange(cols) / cols * 2 * np.pi * 3)[None, :]
    pm = np.clip((edge - FF) / .01, 0, 1)
    drips = np.zeros((rows, cols))
    for kk in range(4):
        xc = rng.uniform(0, cols)
        drips = np.maximum(drips, (np.abs(np.arange(cols)[None, :] - xc) < rng.uniform(3, 7)) * (FF < edge + rng.uniform(.02, .07)))
    pm = np.maximum(pm, drips)
    sc_ = np.array(PAINT[stick_col])
    alb[sl] = mixc(wood, sc_ * (.9 + .1 * nB[sl][..., None]), pm)
    rough[sl] = .7 * (1 - pm) + .28 * pm
    metal[sl] = 0
    hgt[sl] = grain * .4 + pm * .3
    stick_region = (sx0 / N, 1 - 812 / N, (sx0 + 176) / N, 1 - 600 / N)
    for si, key in enumerate(swatches):                    # paint surfaces / puddles (planar)
        n = 200
        x0, y0 = si * 205, 816
        sl = (slice(y0, y0 + n), slice(x0, x0 + n))
        g = (np.arange(n) + .5) / n * 2 - 1
        X, Y = np.meshgrid(g, -g)
        rho = np.hypot(X, Y)
        col = np.array(PAINT[key])
        sk = m.fbm(256, 12, rng, 4)[:n, :n]
        a = np.ones((n, n, 3)) * col * (.9 + .14 * nB[sl][..., None]) * (1 - .12 * m._smooth(rho, .72, 1.0))[..., None]
        alb[sl] = a
        rough[sl] = .18 + .12 * nC[sl] + .15 * m._smooth(sk, .55, .7)
        metal[sl] = 0
        hgt[sl] = .5 * sk + .3 * m._smooth(rho, .8, .95)
        swatches[key] = (x0 / N, 1 - (y0 + n) / N, (x0 + n) / N, 1 - y0 / N)
    return amat("decor paint cans", alb, rough, hgt, metal=metal, normal=.6), stick_region


def puddle(r, c, rad, region, rng, mat_, n=14):
    c = Vector(c)
    k = rng.uniform(0, 2 * math.pi, 3)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        q = rad * (1 + .22 * math.sin(2 * a + k[0]) + .14 * math.sin(3 * a + k[1]) + .08 * math.sin(5 * a + k[2]))
        pts.append((c.x + q * math.cos(a), c.y + q * .78 * math.sin(a), .0006))
    verts = pts + [(c.x, c.y, .0013)]
    R = rad * 1.45
    uv = [(region[0] + (region[2] - region[0]) * (.5 + .5 * (v[0] - c.x) / R),
           region[1] + (region[3] - region[1]) * (.5 + .5 * (v[1] - c.y) / R)) for v in verts]
    faces = [(i, (i + 1) % n, n) for i in range(n)]
    mk("paint puddle", verts, faces, mat_, r, uvs=[[uv[q] for q in f] for f in faces])


def paint_cans():
    """Pile of unlabelled paint tins (0.6 × 0.4 × 0.5): stacked, one open with a stir stick, lids ajar,
    drips of several colours, dried puddles. Origin = bottom centre."""
    r = m.empty("DECOR.paint_cans")
    rng = np.random.default_rng(81)
    cans = [
        dict(id="A", R=.083, H=.19, c=(-.2135, .07), z=0, kind="closed", col="blue", rotz=.4, bail=True, segs=20),
        dict(id="D", R=.083, H=.19, c=(-.205, .076), z=.19, kind="closed", col="cream", rotz=2.1, bail=True, segs=20),
        dict(id="E", R=.052, H=.098, c=(-.19, .068), z=.38, kind="ajar", col="green", rotz=1.0, segs=16),
        dict(id="B", R=.083, H=.19, c=(.055, .1135), z=0, kind="open", col="red", rotz=-.6, bail=True, segs=20),
        dict(id="C", R=.055, H=.12, c=(.2415, -.05), z=0, kind="ajar", col="yellow", rotz=.3, segs=16),
        dict(id="F", R=.055, H=.12, c=(-.035, -.132), z=0, kind="lying", col="orange", rotz=.25, segs=16),
    ]
    for c in cans:
        c["prof"], c["idx"], c["acc"] = can_profile(c["R"], c["H"], c["kind"])
    lids = [dict(of="B", R=.083, col="red"), dict(of="C", R=.055, col="yellow"), dict(of="E", R=.052, col="green")]
    swatches = {"red": None, "yellow": None, "green": None, "orange": None, "blue": None}
    mat_, stick_region = paint_can_atlas(cans, lids, swatches, "red", rng)
    byid = {c["id"]: c for c in cans}
    for c in cans:
        R, H = c["R"], c["H"]
        if c["kind"] == "lying":
            Mx = Tr((c["c"][0], c["c"][1], R + .0035)) @ Rz(c["rotz"]) @ Ry(90) @ Tr((0, 0, -H / 2))
        else:
            Mx = Tr((c["c"][0], c["c"][1], c["z"])) @ Rz(c["rotz"])
        c["M"] = Mx
        lathe_r(f"can {c['id']}", c["prof"], mat_, r, segs=c["segs"], matrix=Mx, region=c["region"])
        if c["kind"] in ("open", "ajar"):
            Rin = R - .003
            lathe_r("paint fill", [(Rin, H - .035), (0, H - .034)], mat_, r, segs=c["segs"], matrix=Mx,
                    region=swatches[c["col"]], planar=Rin)
        if c.get("bail"):
            zear = H - .028
            for a in (0, math.pi):
                obox("bail ear", (.014, .004, .013), Mx @ Rz(a) @ Tr((R + .0015, 0, zear)) @ Rz(math.pi / 2),
                     M["wire"], r, uvbox=.05)
            pts = []
            for kk, a in enumerate(np.linspace(0, -math.pi, 11)):
                rr = R + (.006 if 0 < kk < 10 else .004)
                z = zear - .065 * abs(math.sin(a)) ** 1.3
                pts.append(Mx @ Vector((rr * math.cos(a), rr * math.sin(a), z)))
            sweep("bail", pts, .0018, M["wire"], r, sides=3, uv_len=.1)
    # lids: B's lid leans against B on the floor, C and E lids sit ajar on their rims
    lidm = {ld["of"]: ld for ld in lids}
    B = byid["B"]
    ld = lidm["B"]
    Rl = ld["R"] - .006
    LB = Tr((B["c"][0] + .03, B["c"][1] - B["R"] - .03, Rl * math.sin(math.radians(70)) + .0065)) @ Rz(.35) @ Rx(70)
    lathe_r("lid", LID_PROF(ld["R"]), mat_, r, segs=20, matrix=LB, region=ld["region"], planar=Rl)
    for cid, alpha, beta, off in (("C", 2.3, 14, .012), ("E", 2.0, 11, .01)):
        c, ld = byid[cid], lidm[cid]
        d = Vector((math.cos(alpha), math.sin(alpha), 0))
        ax = Vector((0, 0, 1)).cross(d)
        Ct = Vector((c["c"][0], c["c"][1], c["z"] + c["H"]))
        zc = Ct.z + (c["R"] - off) * math.sin(math.radians(beta)) + .004
        Ml = Tr(Ct.xy.to_3d() + d * off + Vector((0, 0, zc))) @ Matrix.Rotation(math.radians(beta), 4, ax)
        lathe_r("lid", LID_PROF(ld["R"]), mat_, r, segs=16, matrix=Ml, region=ld["region"], planar=ld["R"] - .006)
    # stir stick: lower end in B's paint, resting on the front-right rim
    Bc = Vector((B["c"][0], B["c"][1], 0))
    P0 = Bc + Vector((-.045, .04, .13))
    rim = Bc + Vector((B["R"] * math.cos(-.9), B["R"] * math.sin(-.9), B["H"] + .004))
    dvec = (rim - P0).normalized()
    P1 = rim + dvec * .075
    flat_sec = lambda a: (.17 * math.sqrt(2) * math.cos(a + math.pi / 4), math.sqrt(2) * math.sin(a + math.pi / 4))
    sweep("stir stick", [P0, P1], .0125, mat_, r, sides=4, profile=flat_sec, region=stick_region, cap0=True, cap1=True)
    puddle(r, (.135, -.005), .05, swatches["red"], rng, mat_)
    puddle(r, (.215, -.13), .035, swatches["yellow"], rng, mat_)
    puddle(r, (.075, -.158), .028, swatches["orange"], rng, mat_)
    return r, {}


# ================================================================ build, finalize, export

BUILD = [wire_grid, cable_hank_a, cable_hank_b, cable_hank_c, tube_light, bulb_cord, projector_screen, curtain,
         sign_plates_a, sign_plates_b, paint_cans]
roots, extras = [], {}
for fn in BUILD:
    rt, ex = fn()
    roots.append(rt)
    extras[rt.name] = ex
KEEP = {"DECOR.projector_screen.face"}
for rt in roots:
    E.finalize(rt, keep=KEEP)

BUDGET = {"DECOR.wire_grid": 3000, "DECOR.cable_hank_a": 3000, "DECOR.cable_hank_b": 3000,
          "DECOR.cable_hank_c": 3000, "DECOR.tube_light": 1000, "DECOR.bulb_cord": 1000,
          "DECOR.projector_screen": 1000, "DECOR.curtain": 2000, "DECOR.sign_plates_a": 3000,
          "DECOR.sign_plates_b": 3000, "DECOR.paint_cans": 4000}
HANG = {"DECOR.cable_hank_a", "DECOR.cable_hank_b", "DECOR.cable_hank_c", "DECOR.tube_light", "DECOR.bulb_cord"}
LABELS = {
    "DECOR.wire_grid": ("철망 패널", ["wall"]),
    "DECOR.cable_hank_a": ("감은 케이블 다발 — 검정", ["hang"]),
    "DECOR.cable_hank_b": ("감은 케이블 다발 — 회색", ["hang"]),
    "DECOR.cable_hank_c": ("감은 케이블 다발 — 플러그", ["hang"]),
    "DECOR.tube_light": ("형광등 기구", ["hang"]),
    "DECOR.bulb_cord": ("나전구", ["hang"]),
    "DECOR.projector_screen": ("영사 스크린", ["wall"]),
    "DECOR.curtain": ("벨벳 커튼", ["wall"]),
    "DECOR.sign_plates_a": ("에나멜 표지판 묶음 A", ["wall"]),
    "DECOR.sign_plates_b": ("에나멜 표지판 묶음 B", ["wall"]),
    "DECOR.paint_cans": ("페인트 깡통 무더기", ["floor"]),
}
man_v = {}
for rt in roots:
    lab, disp = LABELS[rt.name]
    ex = dict(extras.get(rt.name, {}))
    if rt.name in HANG and "origin" not in ex:
        ex["origin"] = "고리 꼭대기 (매다는 점). 아래(웹 -Y)로 0.7 m"
    man_v[rt.name] = E.manifest_entry(rt, lab, disp, **ex)
    t = man_v[rt.name]["tris"]
    print("TRIS", rt.name, t, "/", BUDGET[rt.name], "OVER" if t > BUDGET[rt.name] else "ok", flush=True)
    lo, hi = m.bounds(rt)
    print("BOUNDS", rt.name, [round(hi[i] - lo[i], 4) for i in range(3)], "lo", [round(v, 4) for v in lo],
          "hi", [round(v, 4) for v in hi], flush=True)

man, step, cols = m.export(KIT, roots, man_v, meta={
    "notes": "THEMES.md env_decor. 바닥·벽 모듈 원점 = 바닥 중앙, 매다는 모듈 원점 = 맨 위 매다는 점. "
             "발광 재질 'decor tube glow' / 'decor bulb glow' 는 런타임이 세기를 조절한다."})
print("GLB bytes", man["bytes"], flush=True)


# ================================================================ check renders

def use_gpu():
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == dt]
                if devs:
                    for d in prefs.devices:
                        d.use = d.type == dt
                    bpy.context.scene.cycles.device = "GPU"
                    return dt
            except Exception:
                pass
    except Exception:
        pass
    return None


if RENDER:
    print("GPU", use_gpu(), flush=True)
    for rt in roots:                                   # hanging modules: lift them so they hang above the floor
        if rt.name in HANG:
            rt.location.z += 1.25 if rt.name != "DECOR.tube_light" else 1.6
    bpy.context.view_layer.update()
    m.preview(KIT, step, cols, res=(1600, 1000), samples=32)
    if not PREVIEW_ONLY:
        views = {"DECOR.wire_grid": 1.0, "DECOR.cable_hank_a": .9, "DECOR.cable_hank_b": .9, "DECOR.cable_hank_c": .9,
                 "DECOR.tube_light": .9, "DECOR.bulb_cord": .8, "DECOR.projector_screen": 1.0, "DECOR.curtain": 1.0,
                 "DECOR.sign_plates_a": .85, "DECOR.sign_plates_b": .85, "DECOR.paint_cans": .9}
        for name, dist in views.items():
            short = name.split(".")[-1]
            if ONLY and short not in ONLY:
                continue
            m.closeup(KIT, name, res=(900, 900), samples=48, dist=dist)
            print("CLOSEUP", name, flush=True)
        if not ONLY or "detail" in ONLY:
            s = bpy.context.scene
            E.shot_root(KIT, "DECOR.sign_plates_a", (.15, -1.0, .05), .45, res=(1000, 700), suffix="_detail", look_z=.75)
            E.shot_root(KIT, "DECOR.paint_cans", (.35, -1.0, .45), .7, res=(1000, 750), suffix="_detail")
            E.shot_root(KIT, "DECOR.cable_hank_c", (.2, -1.0, .1), .55, res=(800, 1000), suffix="_detail", look_z=.3)
            E.shot_root(KIT, "DECOR.curtain", (.5, -1.0, .1), .35, res=(900, 900), suffix="_detail", look_z=.15)
            # dark check of the emissive materials
            w = s.world.node_tree.nodes["Background"]
            w.inputs[1].default_value = .04
            for o in s.objects:
                if o.type == "LIGHT":
                    o.data.energy = .1
            E.shot_root(KIT, "DECOR.bulb_cord", (.3, -1.0, .1), .6, res=(700, 900), suffix="_dark", look_z=.2)
            E.shot_root(KIT, "DECOR.tube_light", (.3, -1.0, -.3), .7, res=(1000, 700), suffix="_dark", look_z=.2)
print("DONE", flush=True)
