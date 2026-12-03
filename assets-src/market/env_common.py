"""Shared helpers for the environment kits (env_alley / env_shop / env_cover).

market_core 위에 얹는 환경 키트 전용 도구:
- 재질: env 접두사 pbr 래퍼(노멀맵을 JPEG 로 다시 저장해 GLB 용량 절약), 배열→재질, 컷아웃(알파) 재질
- 형상: 판재(board), 막대(rod), 회전체(lathe), 매개곡면(surface), 골함석(corrugated), 사슬(chain), 처짐선(catenary)
- 마무리: 모디파이어 적용 + 재질별 병합(드로콜 절약), 삼각형 수 집계
- 확인 렌더: 스튜디오 조명 + 임의 카메라 샷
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


# ---------------------------------------------------------------- materials

def _resave_jpeg(img, quality=86):
    """Copy a generated texture into a new JPEG image (GLB then embeds JPEG instead of PNG). Returns new image."""
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    p = Path(img.filepath_raw)
    nm = img.name + "_j"
    new = bpy.data.images.new(nm, w, h, alpha=False, float_buffer=False)
    new.pixels.foreach_set(px)
    new.filepath_raw = str(p.with_suffix(".jpg"))
    new.file_format = "JPEG"
    try:
        new.save(quality=quality)
    except TypeError:
        new.save()
    new.colorspace_settings.name = img.colorspace_settings.name
    new["env_jpeg"] = 1
    try:
        p.unlink() if p.suffix == ".png" else None
    except OSError:
        pass
    return new


def _half_rough(mat_):
    """Roughness maps are repacked to PNG by the glTF exporter — keep them at half resolution."""
    bs = mat_.node_tree.nodes.get("Principled BSDF")
    if not bs or not bs.inputs["Roughness"].is_linked:
        return
    img = bs.inputs["Roughness"].links[0].from_node.image
    if img is None or img.get("env_half"):
        return
    w, h = img.size
    if w > 128:
        img.scale(w // 2, h // 2)
    img["env_half"] = 1


def _jpeg_all(mat_):
    for nd in mat_.node_tree.nodes:
        if nd.type == "TEX_IMAGE" and nd.image is not None and nd.image.file_format == "PNG":
            nd.image = _resave_jpeg(nd.image)
    _half_rough(mat_)


def mat(name, kind, color=None, size=512, seed=1, metallic=0.0, normal=.6, rough_scale=1.0, alpha=None, emission=None):
    """market_core.pbr with an 'env ' name prefix; all maps stored as JPEG (normal too)."""
    mm = m.pbr("env " + name, kind, color=color, metallic=metallic, seed=seed, size=size, normal=normal,
               rough_scale=rough_scale, alpha=alpha, emission=emission)
    _jpeg_all(mm)
    return mm


def flat(name, color, metallic=0.0, rough=.5, alpha=None, emission=None):
    return m.flat("env " + name, color, metallic, rough, alpha, emission)


def _save_rgba(name, rgba):
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False)
    img.pixels.foreach_set(np.flipud(rgba.astype(np.float32)).ravel())
    img.filepath_raw = str(m.TEX_DIR / f"{name}.png")
    img.file_format = "PNG"
    img.save()
    return img


def mat_arrays(name, alb, rough, h=None, metallic=0.0, normal=.6, alpha=None, clip=False, emission=None,
               emission_map=None):
    """Material from generated arrays. alpha: HxW array → PNG albedo with alpha.
    clip=True → alpha-mask (glTF MASK via Math Round), else alpha-blend."""
    tag = ("env " + name).replace(" ", "_")
    mm = bpy.data.materials.new("env " + name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes.get("Principled BSDF")
    alb = np.clip(alb, 0, 1)
    if alpha is None:
        ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = m._save(f"{tag}_albedo", alb)
        ia.image = _resave_jpeg(ia.image)
    else:
        rgba = np.concatenate([alb, np.clip(alpha, 0, 1)[..., None]], -1)
        ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = _save_rgba(f"{tag}_albedo", rgba)
        if clip:
            rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"
            nt.links.new(ia.outputs["Alpha"], rd.inputs[0])
            nt.links.new(rd.outputs[0], bs.inputs["Alpha"])
            try:
                mm.surface_render_method = "DITHERED"
            except Exception:
                pass
        else:
            nt.links.new(ia.outputs["Alpha"], bs.inputs["Alpha"])
            try:
                mm.surface_render_method = "BLENDED"
            except Exception:
                mm.blend_method = "BLEND"
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    rq = np.clip(rough, .04, 1)
    if rq.shape[0] > 128:
        rq = rq[::2, ::2]
    ir = nt.nodes.new("ShaderNodeTexImage"); ir.image = m._save(f"{tag}_rough", rq, True)
    ir.image = _resave_jpeg(ir.image)
    nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if h is not None and normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "PNG")
        inn.image = _resave_jpeg(inn.image)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    if emission is not None:
        bs.inputs["Emission Color"].default_value = (*emission[0], 1)
        bs.inputs["Emission Strength"].default_value = emission[1]
    mm.diffuse_color = (*np.clip(alb.reshape(-1, 3).mean(0), 0, 1), 1)
    return mm


def preset_arrays(kind, size, seed, color=None):
    rng = np.random.default_rng(seed)
    fn = m.PRESETS[kind]
    return fn(size, rng, color) if color else fn(size, rng)


# ---------------------------------------------------------------- small raster helpers (labels, scribbles)

FONT5x7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "o": ["00000", "00000", "01110", "10001", "10001", "10001", "01110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    " ": ["00000"] * 7,
}


def stamp_text(img, text, x, y, px, color, rng, ink=.85):
    """Stamp blocky text into an HxWx3 array (top-left at x,y; px = pixel size of a font cell)."""
    h, w = img.shape[:2]
    cx = x
    for ch in text:
        g = FONT5x7.get(ch, FONT5x7[" "])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    y0, x0 = int(y + r * px), int(cx + c * px)
                    if 0 <= y0 < h and 0 <= x0 < w:
                        a = ink * (.75 + .25 * rng.random())
                        sl = img[y0:y0 + int(round(px)), x0:x0 + int(round(px))]
                        sl[:] = sl * (1 - a) + np.array(color) * a
        cx += 6 * px


def draw_stroke(img, pts, radius, color, alpha=1.0):
    """Splat a polyline (pixel coords) into img with a soft round brush."""
    h, w = img.shape[:2]
    r = max(1, int(math.ceil(radius)))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    brush = np.clip(1 - (np.sqrt(xx * xx + yy * yy) - radius + 1), 0, 1)
    col = np.array(color)
    for (x, y) in pts:
        xi, yi = int(x), int(y)
        if xi - r < 0 or yi - r < 0 or xi + r + 1 > w or yi + r + 1 > h:
            continue
        sl = img[yi - r:yi + r + 1, xi - r:xi + r + 1]
        a = (brush * alpha)[..., None]
        sl[:] = sl * (1 - a) + col * a


# ---------------------------------------------------------------- geometry

def _place(o, center, rotm, parent):
    o.matrix_world = Matrix.Translation(Vector(center)) @ rotm.to_4x4()
    if parent:
        mw = o.matrix_world.copy()
        o.parent = parent
        o.matrix_world = mw
    return o


def board(name, p0, p1, width, thick, normal, mat_, parent=None, bev=.004, uv=.5):
    """Plank from p0 to p1 (centre line). Long axis = texture X (wood grain follows the plank).
    normal = thickness direction (face normal)."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0)
    L = ax.length
    ax.normalize()
    ny = Vector(normal).normalized()
    ny = (ny - ax * ny.dot(ax)).normalized()
    nz = ax.cross(ny)
    rotm = Matrix((ax, ny, nz)).transposed()
    o = box1(name, (0, 0, 0), (L, thick, width), mat_, None, bev=bev, uv=uv)
    return _place(o, (p0 + p1) / 2, rotm, parent)


def box1(name, loc, size, mat_, parent=None, bev=.004, uv=.5, seg=1):
    """m.box with a single-segment chamfer (half the triangles of the 2-segment default)."""
    o = m.box(name, loc, size, mat_, parent, bev=0, uv=uv)
    w = min(bev, min(size) * .3)
    if w > 0:
        m.bevel(o, w, seg)
    return o


def blk(name, lo, hi, mat_, parent=None, bev=.004, uv=.5):
    """Axis-aligned box from min corner to max corner."""
    lo, hi = Vector(lo), Vector(hi)
    return box1(name, tuple((lo + hi) / 2), tuple(hi - lo), mat_, parent, bev=bev, uv=uv)


def rod(name, p0, p1, r, mat_, parent=None, verts=8, bev=0.0, uv=.25):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = m.cyl(name, (0, 0, 0), r, d.length, mat_, None, verts=verts, bev=bev, uv=uv)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return _place(o, (p0 + p1) / 2, q.to_matrix(), parent)


def mesh(name, verts, faces, mat_, parent=None, uvs=None, smooth=False, uv=.5, weld=False):
    """Build a mesh. uvs: per-vertex (u,v) list → written per loop. Otherwise cube projection (uv size)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if uvs is not None:
        lay = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                lay.data[li].uv = uvs[me.loops[li].vertex_index]
    if weld:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mat_ is not None:
        me.materials.append(mat_)
    if parent:
        o.parent = parent
    if uvs is None and uv:
        m.uv_box(o, uv)
    return o


def surface(name, nu, nv, fn, mat_, parent=None, uvscale=(1, 1), uvfn=None, smooth=True, weld=False):
    """Parametric grid surface, fn(u,v)->(x,y,z), u,v in [0,1]. UV = (u*su, v*sv) or uvfn(u,v)."""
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


def lathe(name, prof, mat_, parent=None, segs=24, loc=(0, 0, 0), uvsize=.25, smooth=True, squash=(1, 1)):
    """Revolve profile [(r, z), ...] (bottom→top or along the outline) around Z. Seam welded."""
    # arc length for v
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
            verts.append((loc[0] + r * math.cos(a) * squash[0], loc[1] + r * math.sin(a) * squash[1], loc[2] + z))
            uvs.append((i / segs * circ / uvsize, acc[j] / uvsize))
    for j in range(len(prof) - 1):
        for i in range(segs):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
    return mesh(name, verts, faces, mat_, parent, uvs=uvs, smooth=smooth, weld=True)


def corrugated(name, width, height, mat_, parent=None, pitch=.076, amp=.009, seg=6, uvsize=1.0,
               wobble=0.0, seed=0, ragged=0.0, top=None):
    """Corrugated sheet in local XZ (ridges vertical along Z), faces -Y, x∈[-w/2,w/2], z∈[0,h].
    ragged: random bottom-edge raggedness (m)."""
    rng = np.random.default_rng(seed)
    nu = max(2, int(width / pitch * seg))
    ph = rng.random() * 6
    rag = [ragged * rng.random() for _ in range(nu + 1)]

    def fn(u, v):
        x = -width / 2 + u * width
        z = v * (top(x) if top else height)
        if v == 0:
            z = rag[int(round(u * nu))]
        y = amp * math.sin(2 * math.pi * x / pitch) + wobble * math.sin(z * 2.1 + ph) * math.sin(x * 1.7 + ph)
        return (x, y, z)
    nv = 3 if wobble else 1
    return surface(name, nu, nv, fn, mat_, parent, uvfn=lambda u, v: (u * width / uvsize, v * height / uvsize),
                   smooth=True)


def catenary(p0, p1, sag, n=8):
    p0, p1 = Vector(p0), Vector(p1)
    pts = []
    for i in range(n + 1):
        t = i / n
        p = p0.lerp(p1, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(tuple(p))
    return pts


def cable(name, p0, p1, sag, r, mat_, parent=None, n=6, res=3):
    o = m.tube(name, catenary(p0, p1, sag, n), r, mat_, parent, res=res)
    o.data.bevel_resolution = 1
    return o


def _link_mesh(L, R, wire, nseg=8, nmin=4):
    """Low-poly stadium chain link in XZ plane (long axis X)."""
    verts, faces = [], []
    ring = []
    half = (L - 2 * R) / 2
    for i in range(nseg):
        a = 2 * math.pi * i / nseg
        cx = math.cos(a) * R + (half if math.cos(a) >= 0 else -half)
        cz = math.sin(a) * R
        ring.append((cx, cz, a))
    for (cx, cz, a) in ring:
        for k in range(nmin):
            b = 2 * math.pi * k / nmin
            rr = wire * math.cos(b)
            verts.append((cx + rr * math.cos(a), wire * math.sin(b), cz + rr * math.sin(a)))
    for i in range(nseg):
        for k in range(nmin):
            i2, k2 = (i + 1) % nseg, (k + 1) % nmin
            faces.append((i * nmin + k, i2 * nmin + k, i2 * nmin + k2, i * nmin + k2))
    return verts, faces


def chain(name, p0, p1, mat_, parent=None, link=.032, wire=.0035):
    """Chain of alternating links from p0 to p1 as one mesh."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    n = max(1, int(d.length / (link * .72)))
    lv, lf = _link_mesh(link, link * .3, wire)
    q = Vector((1, 0, 0)).rotation_difference(d.normalized()).to_matrix()
    verts, faces = [], []
    for i in range(n):
        c = p0 + d * ((i + .5) / n)
        rot = q @ Matrix.Rotation(math.pi / 2 * (i % 2), 3, "X")
        base = len(verts)
        verts += [tuple(c + rot @ Vector(v)) for v in lv]
        faces += [tuple(base + k for k in f) for f in lf]
    return mesh(name, verts, faces, mat_, parent, smooth=True, uv=.1)


def bolt(name, loc, r, mat_, parent=None, axis="Y", h=None):
    return m.cyl(name, loc, r, h or r * .8, mat_, parent, axis=axis, verts=6, bev=0, uv=.1)


# ---------------------------------------------------------------- finishing

def finalize(root, keep=()):
    """Apply modifiers / convert curves, then join mesh children per (parent, material).
    Objects whose names are in `keep` stay separate (e.g. sign face)."""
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
        mn = o.data.materials[0].name if o.data.materials else "none"
        groups.setdefault((o.parent.name, mn), []).append(o)
    for (pn, mn), objs in groups.items():
        if len(objs) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active if len(objs) > 1 else objs[0]
        o.name = f"{short} ~ {mn.replace('env ', '')}" + ("" if pn == root.name else f" @ {pn.split('.')[-1]}")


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

def studio(samples=24, threads=8, world=(.93, .90, .84), strength=.85, sun=3.0, sun_rot=(50, 10, 35)):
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
    bg.inputs[0].default_value = (*world, 1)
    bg.inputs[1].default_value = strength
    if s.camera is None:
        cd = bpy.data.cameras.new("check cam")
        cam = bpy.data.objects.new("check cam", cd)
        s.collection.objects.link(cam)
        s.camera = cam
    if not any(o.type == "LIGHT" for o in s.objects):
        ld = bpy.data.lights.new("check sun", "SUN")
        ld.energy = sun
        lo = bpy.data.objects.new("check sun", ld)
        s.collection.objects.link(lo)
        lo.rotation_euler = tuple(math.radians(a) for a in sun_rot)
    return s


def shot(fname, look, cam_loc, lens=50, res=(1000, 800), samples=None):
    s = bpy.context.scene
    cam = s.camera
    cam.data.lens = lens
    cam.data.clip_start = .01
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    if samples:
        s.cycles.samples = samples
    s.render.filepath = str(PREV / fname)
    bpy.ops.render.render(write_still=True)
    print("SHOT", s.render.filepath, flush=True)


def shot_root(kit, root_name, dirv=(.55, -1.1, .45), dist=1.0, lens=50, res=(900, 700), suffix="", look_z=.5):
    r = bpy.data.objects[root_name]
    lo, hi = m.bounds(r)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * look_z))
    size = max(hi[i] - lo[i] for i in range(3))
    d = Vector(dirv).normalized()
    cam = c + d * size * 1.9 * dist * (50 / lens)
    shot(f"{kit}__{root_name.split('.')[-1]}{suffix}.png", c, cam, lens, res)


def floor_plane(size=200, color=(.8, .78, .74)):
    me = bpy.data.meshes.new("check floor")
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size); bm.to_mesh(me)
    fo = bpy.data.objects.new("check floor", me); bpy.context.collection.objects.link(fo)
    fo.data.materials.append(m.flat("check floor", color, 0, .9))
    return fo


def manifest_entry(root, label, display=("floor",), **extra):
    e = {"label": label, "role": "prop", "display": list(display), "tris": tris(root)}
    e.update(extra)
    return e
