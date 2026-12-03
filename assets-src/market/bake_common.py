"""Shared helpers for the AO bake (bake_ao.py) — see BAKE.md.

- open a kit .blend exactly as it was exported (re-applies env_common._half_rough, which only lived in memory)
- second UV "AO" (TEXCOORD_1): one shared lightmap-style layout per module (smart project + pack, island gap)
- temporary bake target (joined copies of the module meshes) + context geometry (floor / back wall / neighbour tiles)
- Cycles AO bake on GPU, island-aware post (glass composite, edge bleed), grey JPEG / RGBA PNG writers
- per-module material copies "<name> ~ao <MODULE>" with a glTF Material Output Occlusion input (UV "AO")
- contact-shadow plane "<MODULE>.ground"
- GLB export with the same settings as market_core.export(), manifest = old manifest + bytes + "ao": true
"""
import sys, math, json, time, hashlib, struct
from contextlib import contextmanager
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parent              # assets-src/market
GLEORA = ROOT.parent.parent
WEB_OUT = GLEORA / "src" / "assets" / "market"
TEX_DIR = ROOT / "textures"
BLEND_DIR = ROOT / "blend"
PREV = ROOT / "previews"

AO_UV = "AO"                       # second UV layer name → glTF TEXCOORD_1
GLTF_GROUP = "glTF Material Output"
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def argv():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {}
    for t in a:
        k, _, v = t.partition("=")
        out[k.lstrip("-")] = v if v else True
    return out


# ---------------------------------------------------------------- open / scene

def open_kit(kit):
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_DIR / f"{kit}.blend"))
    # env_common._half_rough halved some roughness maps in memory only (never saved to disk). Redo it so the
    # unchanged materials export byte-identical to the original GLB.
    n = 0
    for img in bpy.data.images:
        if img.get("env_half"):
            w, h = img.size
            if w > 128:
                img.scale(w // 2, h // 2)
                n += 1
    log("opened", kit, "half-res roughness maps restored:", n)
    return bpy.context.scene


def setup_cycles(samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    dev = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = t
            except TypeError:
                continue
            prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == t
                dev = t
                break
    except Exception as e:                         # noqa: BLE001
        log("GPU setup failed, CPU bake:", e)
    s.cycles.device = "GPU" if dev != "CPU" else "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.render.dither_intensity = 0.0
    return dev


@contextmanager
def bake_world(distance):
    s = bpy.context.scene
    old = s.world
    w = bpy.data.worlds.new("ao bake world")
    w.light_settings.distance = distance
    s.world = w
    try:
        yield w
    finally:
        s.world = old
        bpy.data.worlds.remove(w)


@contextmanager
def only_render(keep):
    """Everything not in `keep` is hidden from render (no occluder) while baking."""
    s = bpy.context.scene
    keep = set(keep)
    saved = {o.name: o.hide_render for o in s.objects}
    for o in s.objects:
        o.hide_render = o not in keep
    try:
        yield
    finally:
        for o in s.objects:
            if o.name in saved:
                o.hide_render = saved[o.name]


def select_only(objs, active=None):
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o is not None and o.select_get():
            o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


# ---------------------------------------------------------------- module geometry

def module_meshes(root):
    return [o for o in root.children_recursive if o.type == "MESH" and not o.name.endswith(".ground")]


_SEE = {}


def is_glass(mat):
    """See-through material: alpha-blended (glass) or an alpha-tested decal that is mostly transparent (box stamp).
    Such surfaces are baked but never occlude (a stamp 1.5 mm in front of a box must not black out the box)."""
    if mat is None:
        return False
    if mat.name in _SEE:
        return _SEE[mat.name]
    res = getattr(mat, "surface_render_method", "") == "BLENDED"
    bs = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None
    if not res and bs is not None and bs.inputs["Alpha"].is_linked:
        lk = bs.inputs["Alpha"].links[0]
        node, sock = lk.from_node, lk.from_socket
        while node.type != "TEX_IMAGE" and any(i.is_linked for i in node.inputs):
            lk = next(i for i in node.inputs if i.is_linked).links[0]
            node, sock = lk.from_node, lk.from_socket
        if node.type == "TEX_IMAGE" and node.image is not None:
            px = np.empty(node.image.size[0] * node.image.size[1] * 4, np.float32)
            node.image.pixels.foreach_get(px)
            res = float(px.reshape(-1, 4)[:, 3 if sock.name == "Alpha" else 0].mean()) < .5
    _SEE[mat.name] = res
    return res


def geo_sig(objs):
    """Hash of positions, topology, first UV, corner normals, material names (must not change)."""
    h = hashlib.md5()
    for o in sorted(objs, key=lambda x: x.name):
        me = o.data
        co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
        lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv)
        h.update(o.name.encode()); h.update(co.tobytes()); h.update(lv.tobytes()); h.update(uv.tobytes())
        try:
            cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn)
            h.update(np.round(cn, 5).tobytes())
        except Exception:                          # noqa: BLE001
            pass
        h.update(repr([tuple(o.matrix_local)]).encode())
    return h.hexdigest()


def local_bounds(root, objs):
    inv = root.matrix_world.inverted()
    lo = np.full(3, 1e9); hi = np.full(3, -1e9)
    for o in objs:
        m = np.array(inv @ o.matrix_world)
        co = np.empty(len(o.data.vertices) * 3, np.float64); o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        lo = np.minimum(lo, co.min(0)); hi = np.maximum(hi, co.max(0))
    return lo, hi


def _hemi_dirs(n=24):
    """Deterministic cosine-weighted hemisphere directions (z up)."""
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        r = math.sqrt((i + .5) / n)
        a = i * ga
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(max(0.0, 1 - r * r))))
    return out


def hidden_faces(objs, quads, offsets, occluders=None, reach=0.1, open_frac=0.25):
    """Per polygon: True when (almost) every short hemisphere ray hits something within `reach` — faces resting on
    the floor / against the wall / buried in other parts / tile ends against the neighbour. Those islands get
    little UV space (they are never seen at runtime). quads: extra world-space quads (context surfaces);
    offsets: world translations of neighbour copies of the module; occluders: module meshes that block (not glass)."""
    from mathutils.bvhtree import BVHTree
    V, P = [], []
    for off in [Vector((0, 0, 0))] + [Vector(x) for x in offsets]:
        for o in (objs if occluders is None else occluders):
            M = o.matrix_world
            b = len(V)
            V += [M @ v.co + off for v in o.data.vertices]
            P += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    for q in quads:
        b = len(V)
        V += [Vector(p) for p in q]
        P.append((b, b + 1, b + 2, b + 3))
    bvh = BVHTree.FromPolygons(V, P, epsilon=0.0)
    dirs = _hemi_dirs()
    res = {}
    for o in objs:
        M = o.matrix_world
        N3 = M.to_3x3().inverted().transposed()
        flags = np.zeros(len(o.data.polygons), bool)
        vco = [M @ v.co for v in o.data.vertices]
        for p in o.data.polygons:
            if p.area < 1e-12:
                continue
            n = (N3 @ p.normal).normalized()
            t = n.orthogonal().normalized()
            b = n.cross(t)
            c0 = M @ p.center
            # centre + a point toward every corner: the face is hidden only if all of them are (a brace crossing
            # another one at its centre, a plank resting on a cleat, ... stay visible)
            pts = [c0] + [c0 + (vco[i] - c0) * .8 for i in p.vertices]
            hid = True
            for c in pts:
                c = c + n * 2e-4
                free = sum(1 for (x, y, z) in dirs if bvh.ray_cast(c, t * x + b * y + n * z, reach)[0] is None)
                if free >= open_frac * len(dirs):
                    hid = False
                    break
            flags[p.index] = hid
        res[o.name] = flags
    return res


def uv_islands(me, layer):
    """Island id per polygon (polygons joined where they share a vertex with the same UV)."""
    nl = len(me.loops)
    uv = np.empty(nl * 2, np.float64); me.uv_layers[layer].data.foreach_get("uv", uv)
    uv = np.round(uv.reshape(-1, 2), 6)
    lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
    lp = np.empty(nl, np.int32)
    for p in me.polygons:
        lp[p.loop_start:p.loop_start + p.loop_total] = p.index
    parent = list(range(len(me.polygons)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    seen = {}
    for i in range(nl):
        k = (int(lv[i]), float(uv[i, 0]), float(uv[i, 1]))
        if k in seen:
            ra, rb = find(lp[i]), find(seen[k])
            if ra != rb:
                parent[ra] = rb
        else:
            seen[k] = int(lp[i])
    return np.array([find(i) for i in range(len(me.polygons))]), lp


def make_ao_uv(objs, margin, hidden=None, hidden_scale=0.15):
    """Second UV layer 'AO' for all module meshes, packed together into one 0..1 space.
    margin = per-island padding as a fraction of the map (gap between islands = 2 × margin).
    hidden: {object name: bool per polygon} → islands made only of hidden faces are shrunk before packing."""
    for o in objs:
        me = o.data
        assert me.users == 1, f"shared mesh {me.name}"
        if AO_UV not in me.uv_layers:
            me.uv_layers.new(name=AO_UV, do_init=False)
        me.uv_layers.active = me.uv_layers[AO_UV]
    ts = bpy.context.scene.tool_settings
    ts.use_uv_select_sync = True
    select_only(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.reveal()
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    shrunk = 0
    if hidden:
        for o in objs:
            me = o.data
            isl, lp = uv_islands(me, AO_UV)
            hid = hidden[o.name]
            lay = me.uv_layers[AO_UV]
            uv = np.empty(len(me.loops) * 2, np.float64); lay.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
            for k in np.unique(isl):
                polys = isl == k
                if hid[polys].all():
                    sel = polys[lp]
                    c = (uv[sel].min(0) + uv[sel].max(0)) / 2
                    uv[sel] = c + (uv[sel] - c) * hidden_scale
                    shrunk += 1
            lay.data.foreach_set("uv", uv.ravel())
    select_only(objs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY", scale=True, margin_method="FRACTION", margin=margin,
                            shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        uvl = o.data.uv_layers
        uvl.active_index = 0
        assert uvl[0].active_render and uvl[AO_UV].name == uvl[1].name, "UVMap must stay TEXCOORD_0"
    return shrunk


def joined_copy(objs, name, coll):
    """World-space joined copy of objs (keeps both UV layers). Returns the temp object (and its mesh)."""
    copies = []
    for o in objs:
        c = o.copy()
        c.data = o.data.copy()
        c.animation_data_clear()
        c.parent = None
        c.matrix_world = o.matrix_world.copy()
        coll.objects.link(c)
        copies.append(c)
    select_only(copies)
    if len(copies) > 1:
        bpy.ops.object.join()
    t = bpy.context.view_layer.objects.active
    t.name = name
    t.data.name = name
    return t


def quad(name, pts, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2, 3)])
    me.update()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def ctx_floor(root, coll, z=0.0, half=6.0):
    M = root.matrix_world
    return quad("ao ctx floor", [M @ Vector(p) for p in ((-half, -half, z), (half, -half, z), (half, half, z),
                                                         (-half, half, z))], coll)


def ctx_ceiling(root, coll, z, half=6.0):
    M = root.matrix_world
    return quad("ao ctx ceiling", [M @ Vector(p) for p in ((-half, -half, z), (-half, half, z), (half, half, z),
                                                           (half, -half, z))], coll)


def ctx_wall(root, coll, y, z0=-2.0, z1=3.2, half=6.0):
    """Vertical plane at module-local y (wall behind the module, facing -Y)."""
    M = root.matrix_world
    return quad("ao ctx wall", [M @ Vector(p) for p in ((-half, y, z0), (half, y, z0), (half, y, z1),
                                                        (-half, y, z1))], coll)


def ctx_neighbours(root, src, coll, offsets):
    out = []
    R = root.matrix_world.to_3x3()
    for i, off in enumerate(offsets):
        n = bpy.data.objects.new(f"ao ctx neighbour {i}", src.data)
        n.matrix_world = Matrix.Translation(R @ Vector(off)) @ src.matrix_world
        coll.objects.link(n)
        out.append(n)
    return out


# ---------------------------------------------------------------- bake

def _bake_material(img):
    m = bpy.data.materials.new("ao bake tmp")
    m.use_nodes = True
    n = m.node_tree.nodes.new("ShaderNodeTexImage")
    n.image = img
    m.node_tree.nodes.active = n
    return m


def bake_ao(target, w, h, uv, samples, margin):
    """AO of `target` (render-visible scene = occluders) into a float array [h, w] (row 0 = v 0)."""
    s = bpy.context.scene
    s.cycles.samples = samples
    img = bpy.data.images.new("ao bake tmp", w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    mat = _bake_material(img)
    me = target.data
    me.materials.clear()
    me.materials.append(mat)
    me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    select_only([target])
    t = time.time()
    bpy.ops.object.bake(type="AO", margin=margin, margin_type="EXTEND", use_clear=True, uv_layer=uv,
                        target="IMAGE_TEXTURES")
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    me.materials.clear()
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    log(f"   bake {target.name} {w}x{h} {samples} spp {time.time() - t:.1f}s")
    return px.reshape(h, w, 4)[..., 0].copy()


def raster_uv(objs, uv, w, h, poly_mask=None):
    """Coverage of the UV triangles (texel centres inside) → bool [h, w]. poly_mask: only these polygons
    (bool array per polygon, single object)."""
    mask = np.zeros((h, w), bool)
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        nl = len(me.loops)
        a = np.empty(nl * 2, np.float64)
        me.uv_layers[uv].data.foreach_get("uv", a)
        a = a.reshape(-1, 2) * (w, h)
        tl = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("loops", tl)
        P = a[tl.reshape(-1, 3)]
        if poly_mask is not None:
            tp = np.empty(len(me.loop_triangles), np.int32)
            me.loop_triangles.foreach_get("polygon_index", tp)
            P = P[poly_mask[tp]]
        for p in P:
            x0, y0 = np.floor(p.min(0) - .5).astype(int)
            x1, y1 = np.ceil(p.max(0) - .5).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, w - 1), min(y1, h - 1)
            if x1 < x0 or y1 < y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            (ax, ay), (bx, by), (cx, cy) = p
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-12:
                continue
            l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
            l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
            l3 = 1 - l1 - l2
            e = -1e-6
            mask[y0:y1 + 1, x0:x1 + 1] |= (l1 >= e) & (l2 >= e) & (l3 >= e)
    return mask


def _nb4(a, fill=0):
    p = np.pad(a, 1, constant_values=fill)
    return p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]


def grow_labels(lab, steps):
    """Spread non-zero labels into zero pixels (4-neighbour, `steps` rings)."""
    lab = lab.copy()
    for _ in range(steps):
        z = lab == 0
        if not z.any():
            break
        for nb in _nb4(lab):
            take = z & (nb > 0)
            lab[take] = nb[take]
            z &= ~take
    return lab


def _pushpull(v, ok):
    h, w = v.shape
    if ok.all():
        return v
    if not ok.any() or h <= 2 or w <= 2:
        return np.where(ok, v, v[ok].mean() if ok.any() else 1.0)
    H2, W2 = (h + 1) // 2, (w + 1) // 2
    vp = np.zeros((2 * H2, 2 * W2)); vp[:h, :w] = np.where(ok, v, 0)
    op = np.zeros((2 * H2, 2 * W2)); op[:h, :w] = ok
    vs = vp.reshape(H2, 2, W2, 2).sum((1, 3)); ws = op.reshape(H2, 2, W2, 2).sum((1, 3))
    f2 = _pushpull(np.where(ws > 0, vs / np.maximum(ws, 1e-9), 0), ws > 0)
    up = f2.repeat(2, 0).repeat(2, 1)[:h, :w]
    return np.where(ok, v, up)


def bleed(val, valid, rings=24):
    """Fill every invalid pixel with the average of already-valid neighbours, ring by ring for `rings` pixels, then
    a push-pull fill for whatever is left (full bleed, so mip levels never pull in background)."""
    v = np.where(valid, val, 0.0).astype(np.float64)
    ok = valid.copy()
    for _ in range(rings):
        if ok.all():
            break
        okf = ok.astype(np.float64)
        p = np.pad(v * okf, 1); q = np.pad(okf, 1)
        s = p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]
        c = q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] + q[:-2, :-2] + q[:-2, 2:] + q[2:, :-2] + q[2:, 2:]
        new = (~ok) & (c > 0)
        if not new.any():
            v[~ok] = v[ok].mean() if ok.any() else 1.0
            break
        v[new] = s[new] / c[new]
        ok |= new
    return _pushpull(v, ok)


def gauss_blur(a, sigma):
    r = max(1, int(math.ceil(sigma * 3)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    p = np.pad(a, ((0, 0), (r, r)), mode="edge")
    a = sum(k[i] * p[:, i:i + a.shape[1]] for i in range(2 * r + 1))
    p = np.pad(a, ((r, r), (0, 0)), mode="edge")
    return sum(k[i] * p[i:i + a.shape[0], :] for i in range(2 * r + 1))


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- image files

def save_grey_jpeg(arr, name, quality=90):
    """arr [h, w] 0..1 (linear AO) → single-channel JPEG in textures/, loaded back as a clean FILE image."""
    h, w = arr.shape
    s = bpy.context.scene
    tmp = bpy.data.images.new(name + " tmp", w, h, alpha=False, float_buffer=False)
    tmp.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = np.clip(arr, 0, 1)
    tmp.pixels.foreach_set(rgba.ravel())
    st = s.render.image_settings
    st.file_format = "JPEG"
    st.color_mode = "BW"
    st.quality = quality
    st.color_management = "OVERRIDE"
    st.view_settings.view_transform = "Standard"
    st.view_settings.look = "None"
    st.view_settings.exposure = 0.0
    st.view_settings.gamma = 1.0
    st.display_settings.display_device = "sRGB"
    path = TEX_DIR / f"{name}.jpg"
    tmp.save_render(str(path), scene=s)
    bpy.data.images.remove(tmp)
    return load_image(path, name, "Non-Color")


def save_rgba_png(rgba, name):
    h, w = rgba.shape[:2]
    tmp = bpy.data.images.new(name + " tmp", w, h, alpha=True, float_buffer=False)
    tmp.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    path = TEX_DIR / f"{name}.png"
    tmp.filepath_raw = str(path)
    tmp.file_format = "PNG"
    tmp.save()
    bpy.data.images.remove(tmp)
    return load_image(path, name, "sRGB")


def load_image(path, name, cs):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.load(str(path), check_existing=False)
    img.name = name
    img.colorspace_settings.name = cs
    return img


# ---------------------------------------------------------------- materials

def gltf_group():
    ng = bpy.data.node_groups.get(GLTF_GROUP)
    if ng is None:
        ng = bpy.data.node_groups.new(GLTF_GROUP, "ShaderNodeTree")
        sk = ng.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        sk.default_value = 1.0
        sk.min_value, sk.max_value = 0.0, 1.0
        ng.nodes.new("NodeGroupInput")
    return ng


def ao_copy(mat, module, img):
    """Exact copy of `mat` + glTF occlusion texture (UV 'AO' → texCoord 1)."""
    name = f"{mat.name} ~ao {module}"
    assert len(name) <= 63, name
    old = bpy.data.materials.get(name)
    if old:
        bpy.data.materials.remove(old)
    c = mat.copy()
    c.name = name
    nt = c.node_tree
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = AO_UV
    uvn.location = (-900, -700)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    tex.extension = "EXTEND"
    tex.label = "baked AO"
    tex.location = (-650, -700)
    g = nt.nodes.new("ShaderNodeGroup")
    g.node_tree = gltf_group()
    g.location = (-300, -700)
    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], g.inputs["Occlusion"])
    c["ao_source"] = mat.name
    return c


def assign_copies(objs, copies):
    for o in objs:
        for i, slot in enumerate(o.material_slots):
            m = slot.material
            if m is None or m.name not in copies:
                continue
            if slot.link == "OBJECT":
                slot.material = copies[m.name]
            else:
                o.data.materials[i] = copies[m.name]


def ground_material(module, img):
    name = f"bake ground shadow ~ao {module}"
    assert len(name) <= 63, name
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"
    tex.location = (-500, 200)
    nt.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bs.inputs["Alpha"])
    bs.inputs["Roughness"].default_value = 1.0
    bs.inputs["Metallic"].default_value = 0.0
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = True
    m.diffuse_color = (0, 0, 0, .5)
    return m


def ground_plane(root, x0, x1, y0, y1, z=0.002):
    name = f"{root.name}.ground"
    if bpy.data.objects.get(name):
        bpy.data.objects.remove(bpy.data.objects[name])
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    for li, l in enumerate(me.loops):
        co = me.vertices[l.vertex_index].co
        uv.data[li].uv = ((co.x - x0) / (x1 - x0), (co.y - y0) / (y1 - y0))
    o = bpy.data.objects.new(name, me)
    for c in root.users_collection:
        c.objects.link(o)
    o.parent = root
    o.matrix_parent_inverse = Matrix.Identity(4)
    o.matrix_basis = Matrix.Identity(4)
    return o


# ---------------------------------------------------------------- export (= market_core.export settings)

def _no_orm_merge():
    """The glTF exporter merges an occlusion map with a same-sized roughness/metallic map into one ORM PNG (and
    then samples both through one texCoord). Our AO lives on TEXCOORD_1 and the roughness maps must stay exactly
    as before, so switch the merge off for this export. Materials without occlusion (all original ones) never take
    that path, so their output is unchanged."""
    import importlib
    gm = importlib.import_module("io_scene_gltf2.blender.exp.material.materials")
    name = "__gather_orm_texture"
    assert hasattr(gm, name), "glTF exporter changed: ORM merge hook not found"
    setattr(gm, name, lambda bmat, export_settings: None)


def export_kit(kit, man_old, ao_nodes):
    _no_orm_merge()
    roots = [bpy.data.objects[v["node"]] for v in man_old["variants"]]
    bpy.ops.object.select_all(action="DESELECT")
    for r in roots:
        for o in [r, *r.children_recursive]:
            o.select_set(True)
    glb = WEB_OUT / f"{kit}.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", use_selection=True, export_apply=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS",
                              export_cameras=False, export_lights=False, export_image_format="AUTO",
                              export_yup=True)
    man = json.loads(json.dumps(man_old))
    man["bytes"] = glb.stat().st_size
    for v in man["variants"]:
        if v["node"] in ao_nodes:
            v["ao"] = True
    (WEB_OUT / f"{kit}.json").write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
    log("EXPORTED", glb, man["bytes"])
    return man


# ---------------------------------------------------------------- GLB reading (verification)

def read_glb(path):
    b = Path(path).read_bytes()
    off, js, binc = 12, None, b""
    while off < len(b):
        cl, ct = struct.unpack("<I4s", b[off:off + 8])
        off += 8
        if ct == b"JSON":
            js = json.loads(b[off:off + cl])
        elif ct == b"BIN\x00":
            binc = b[off:off + cl]
        off += cl
    return js, binc, len(b)
