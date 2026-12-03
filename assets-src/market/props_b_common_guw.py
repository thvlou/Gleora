"""Shared helpers for the supplementary item kits props_graphic_b / props_ui_b / props_web_b.

market_core / print_common / webui_common are imported read-only (nothing in them is changed).
Adds:
- setup(): empty scene at 30 fps (CONTRACT clip rate).
- img_mat(): material from generated arrays with optional alpha MASK (Round node → glTF MASK) and emission
  (albedo also drives the emissive colour → backlit film, CRT trace).
- flat_shape(): flat plastic / card part from a 2D outline with holes (2D curve fill → mesh).
- frame_xy(): horizontal frame between two outlines (rims around inset panels).
- catmull(): smooth closed / open outline through control points.
- run(): finalize → tris → export → checks (budgets, display limits, material prefix, origin) →
  closeups at inspect distance, animated-pose closeups, contact sheet, whole-kit preview.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402

PREV = m.ROOT / "previews"
RAD = math.radians


def setup():
    m.reset()
    s = bpy.context.scene
    s.render.fps = 30          # clips are authored at 30 fps (reset() leaves 24)
    s.render.fps_base = 1.0
    return s


def args():
    a = sys.argv
    return a[a.index("--") + 1:] if "--" in a else []


# ---------------------------------------------------------------- materials

def img_mat(name, alb, rough=.5, alpha=None, emission=None, metallic=0.0, h=None, normal=.5):
    """Material from arrays. alpha (HxW) → RGBA PNG + Round → glTF alpha MASK.
    emission = strength: albedo image also feeds Emission Color (exported as emissiveTexture)."""
    tag = name.replace(" ", "_").replace("/", "_")
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes.get("Principled BSDF")
    alb = np.clip(alb, 0, 1)
    ia = nt.nodes.new("ShaderNodeTexImage")
    if alpha is None:
        ia.image = pc._resave_jpeg(m._save(f"{tag}_albedo", alb, fmt="PNG"))
    else:
        hh, ww = alb.shape[:2]
        rgba = np.concatenate([alb, np.clip(alpha, 0, 1)[..., None]], -1).astype(np.float32)
        img = bpy.data.images.new(f"{tag}_albedo", ww, hh, alpha=True, float_buffer=False)
        img.pixels.foreach_set(np.flipud(rgba).ravel())
        img.filepath_raw = str(m.TEX_DIR / f"{tag}_albedo.png")
        img.file_format = "PNG"
        img.save()
        ia.image = img
        rd = nt.nodes.new("ShaderNodeMath")
        rd.operation = "ROUND"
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
        ir.image = pc._resave_jpeg(m._save(f"{tag}_rough", np.clip(rough, .04, 1), True, "PNG"))
        ir.image.colorspace_settings.name = "Non-Color"
        nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if h is not None and normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = pc._resave_jpeg(m._save(f"{tag}_normal", m._normal_from_height(h, normal), True, "PNG"))
        inn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    if emission is not None:
        nt.links.new(ia.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emission
    bs.inputs["Metallic"].default_value = metallic
    mm.diffuse_color = (*np.clip(alb.reshape(-1, 3).mean(0), 0, 1), 1)
    return mm


# ---------------------------------------------------------------- geometry

def catmull(ctrl, per=6, closed=True):
    """Smooth outline through 2D/3D control points (Catmull-Rom)."""
    C = [Vector(c) for c in ctrl]
    n = len(C)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = C[(i - 1) % n] if closed else C[max(i - 1, 0)]
        p1 = C[i]
        p2 = C[(i + 1) % n] if closed else C[i + 1]
        p3 = C[(i + 2) % n] if closed else C[min(i + 2, n - 1)]
        for s in range(per):
            t = s / per
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                             + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(C[-1])
    return [tuple(p) for p in out]


def circle(cx, cy, r, n=16, rx=None, ry=None, rot=0.0):
    rx = rx or r
    ry = ry or r
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + c * x - s * y, cy + s * x + c * y))
    return pts


def flat_shape(name, outer, holes, z0, thick, mat, parent=None, uv=.1, bev=0.0):
    """Flat part from a 2D outline (XY, metres) with optional holes, bottom at z0, extruded `thick`."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = thick / 2
    for loop in [outer] + list(holes):
        sp = cu.splines.new("POLY")
        sp.points.add(len(loop) - 1)
        for p, (x, y) in zip(sp.points, loop):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.location = (0, 0, z0 + thick / 2)
    pc._active(o)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.view_layer.objects.active
    o.data.transform(Matrix.Translation((0, 0, z0 + thick / 2)))
    o.location = (0, 0, 0)
    o.data.materials.clear()
    o.data.materials.append(mat)
    if bev:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bev; b.segments = 1; b.limit_method = "ANGLE"
    if parent:
        o.parent = parent
    m.uv_box(o, uv)
    o.name = name
    return o


def frame_xy(name, outer, inner, z0, z1, mat, parent=None, uv=.1, inner_z=None):
    """Horizontal frame between two closed XY outlines (same vertex count), top z1 (inner edge at inner_z)."""
    n = len(outer)
    assert len(inner) == n
    iz = z1 if inner_z is None else inner_z
    v = [(x, y, z1) for x, y in outer] + [(x, y, iz) for x, y in inner] + \
        [(x, y, z0) for x, y in outer] + [(x, y, z0) for x, y in inner]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])
        f.append([2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j])
        f.append([i, 2 * n + i, 2 * n + j, j])
        f.append([n + i, n + j, 3 * n + j, 3 * n + i])
    o = pc.mesh(name, v, f, mat, parent, uv=uv)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    return o


def cyl_surface(name, center, axis, r, length, nu, mat, parent, uvr, a0=0.0, smooth=True):
    """Open cylinder wall (outward normals) with the atlas rect uvr wrapped around (u = around, v = along)."""
    u0, v0, u1, v1 = uvr
    cx, cy, cz = center

    def fn(u, v):
        a = a0 + 2 * math.pi * u
        t = -length / 2 + v * length
        if axis == "X":
            return (cx + t, cy + r * math.cos(a), cz + r * math.sin(a))
        if axis == "Z":
            return (cx + r * math.cos(a), cy + r * math.sin(a), cz + t)
        return (cx + r * math.sin(a), cy + t, cz + r * math.cos(a))
    o = pc.surface(name, nu, 1, fn, mat, parent, uvfn=lambda u, v: (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v),
                   smooth=smooth)
    bm = bmesh.new(); bm.from_mesh(o.data)
    c = Vector(center)
    flip = 0
    for f in bm.faces:
        f.normal_update()
        d = f.calc_center_median() - c
        if axis == "X":
            d.x = 0
        elif axis == "Z":
            d.z = 0
        else:
            d.y = 0
        if f.normal.dot(d) < 0:
            flip += 1
    if flip > len(bm.faces) / 2:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    return o


# ---------------------------------------------------------------- run / export / checks / renders

SHELF = (.36, .36)       # max height, max depth
FLOOR = (.32, .42)
COUNTER = (.6, .6)


def check(kit, prefix, manifest):
    """Budgets, display limits, material prefix, origin — printed as CHECK lines."""
    probs = []
    for v in manifest["variants"]:
        W, H, D = v["size"]
        lim = 40000 if v["role"] == "hero" else 12000
        if v["tris"] > lim:
            probs.append(f"{v['node']} tris {v['tris']} > {lim}")
        disp = v["display"]
        if "shelf" in disp and (H > SHELF[0] or D > SHELF[1]):
            probs.append(f"{v['node']} shelf limit: H {H} D {D}")
        if "floor" in disp and (H > FLOOR[0] or D > FLOOR[1]):
            probs.append(f"{v['node']} floor limit: H {H} D {D}")
        if ("counter" in disp or "table" in disp) and (H > COUNTER[0] or D > COUNTER[1]):
            probs.append(f"{v['node']} counter limit: H {H} D {D}")
        root = bpy.data.objects[v["node"]]
        lo, hi = m.bounds(root)
        rl = root.location
        off = ((lo[0] + hi[0]) / 2 - rl.x, (lo[1] + hi[1]) / 2 - rl.y, lo[2] - rl.z)
        print(f"CHECK {v['node']:<34} {v['role']:<4} size={v['size']} tris={v['tris']} "
              f"centre_off=({off[0]:+.3f},{off[1]:+.3f}) zmin={off[2]:+.4f}", flush=True)
        if abs(off[2]) > .002:
            probs.append(f"{v['node']} bottom not at z=0 ({off[2]:+.4f})")
        if abs(off[0]) > .03 or abs(off[1]) > .03:
            probs.append(f"{v['node']} footprint off-centre {off[0]:+.3f},{off[1]:+.3f}")
        for o in root.children_recursive:
            if o.type == "MESH":
                for mm in o.data.materials:
                    if mm and not mm.name.startswith(prefix):
                        probs.append(f"{v['node']} material '{mm.name}' lacks prefix")
                if not o.data.materials:
                    probs.append(f"{v['node']} mesh {o.name} without material")
    if manifest["bytes"] > 6 * 1024 * 1024:
        probs.append(f"GLB {manifest['bytes']} bytes > 6 MB")
    for p in probs:
        print("PROBLEM", p, flush=True)
    print(f"CHECK_DONE {kit} bytes={manifest['bytes']} problems={len(probs)}", flush=True)
    return probs


def run(kit, K, prefix, specs, before_finalize=None, meta=None, poses=(), render=True, sheet_cols=4):
    """specs: [(variant, builder, role, label, display, [(action, trigger, label)])].
    poses: [(variant, frame, suffix)] extra closeups of animated poses."""
    roots, man = [], {}
    for v, fn, role, label, disp, clips in specs:
        rt = fn()
        roots.append(rt)
        e = {"label": label, "role": role, "display": disp}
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
    snap = pc.snapshot_parts()
    manifest, step, cols = m.export(kit, roots, man, meta=meta)
    pc.restore_parts(snap)
    bpy.context.scene.frame_set(1)
    check(kit, prefix, manifest)
    for v in manifest["variants"]:
        print(f"VAR {v['node']:<34} {v['role']:<5} tris={v['tris']:>6} size={v['size']} parts={v['parts']} "
              f"clips={[c['name'] if isinstance(c, dict) else c for c in v['clips']]}", flush=True)
    a = args()
    if not render or "norender" in a:
        return manifest
    names = [rt.name for rt in roots]
    only = [x for x in a if x.startswith("only=")]
    if only:
        keep = only[0][5:].split(",")
        names = [n for n in names if n.split(".")[-1] in keep]
    # inspect-distance closeups of every variant (heroes larger)
    heroes = [rt.name for rt, sp in zip(roots, specs) if sp[2] == "hero" and rt.name in names]
    items = [rt.name for rt, sp in zip(roots, specs) if sp[2] != "hero" and rt.name in names]
    if heroes:
        pc.closeups(kit, heroes, res=(900, 720), samples=24, lens=60, margin=1.0)
    if items:
        pc.closeups(kit, items, res=(720, 576), samples=20, lens=60, margin=1.0)
    for v, frame, suffix in poses:
        rn = f"{K}.{v}"
        if rn not in names:
            continue
        pc.set_frame_pose(frame)
        pc.closeups(kit, [rn], res=(900, 720), samples=24, lens=60, margin=1.0, suffix=suffix)
        bpy.context.scene.frame_set(1)
    if "nosheet" not in a and not only:
        pc.sheet(kit, [rt.name for rt in roots], cols=sheet_cols, cell=(420, 340), samples=14)
    if "nopreview" not in a and not only:
        fl = bpy.data.objects.get("check floor")
        if fl:
            bpy.data.objects.remove(fl)
        bpy.context.scene.frame_set(1)
        m.preview(kit, step, cols, res=(1400, 900), samples=16)
    return manifest
