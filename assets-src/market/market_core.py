"""Gleora market kit — shared Blender helpers (geometry, procedural PBR textures, export, previews).

Every kit script imports this module and is run headless:

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/<kit>.py

Conventions (see CONTRACT.md):
- Metres. Blender Z-up, object front faces -Y. The glTF exporter converts to Y-up / front +Z.
- Each variant has an empty root named "<KIT>.<variant>" whose origin is the bottom centre of the object.
- Moving parts are separate named nodes "<KIT>.<variant>.<part>" with pivots set at the hinge.
- Textures are generated here with numpy, saved as JPEG/PNG beside the .blend and embedded in the GLB,
  so the glTF has real baseColor / roughness / normal maps (no Blender-only procedural shaders).
"""
import bpy, bmesh, math, json, random
from pathlib import Path
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parent              # assets-src/market
GLEORA = ROOT.parent.parent                         # Gleora repo
WEB_OUT = GLEORA / "src" / "assets" / "market"     # GLBs the site loads
TEX_DIR = ROOT / "textures"
for d in (ROOT / "blend", ROOT / "previews", TEX_DIR, WEB_OUT):
    d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- scene

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    return s


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.empty_display_size = .05
    if parent:
        o.parent = parent
    return o


def _link(o, name, material, parent, uv):
    o.name = name
    if material is not None:
        o.data.materials.clear()
        o.data.materials.append(material)
    if parent:
        o.parent = parent
    if uv and o.type == "MESH":
        uv_box(o, uv)
    return o


def _active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def uv_box(o, size=.5):
    """World-scaled cube projection so texel density is consistent (size = metres per texture tile)."""
    if not o.data.polygons:
        return
    _active(o)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=size, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")


def bevel(o, width=.004, segments=2):
    if width <= 0:
        return o
    b = o.modifiers.new("Edge wear bevel", "BEVEL")
    b.width = width
    b.segments = segments
    b.limit_method = "ANGLE"
    o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return o


def box(name, loc, size, material, parent=None, bev=.004, rot=(0, 0, 0), uv=.5):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel(o, min(bev, min(size) * .3))
    return _link(o, name, material, parent, uv)


def cyl(name, loc, radius, depth, material, parent=None, axis="Z", verts=32, bev=.002, uv=.5, rot=None):
    r = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}[axis] if rot is None else rot
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=r)
    o = bpy.context.object
    bevel(o, min(bev, depth * .25, radius * .25))
    for p in o.data.polygons:
        p.use_smooth = True
    return _link(o, name, material, parent, uv)


def cone(name, loc, r1, r2, depth, material, parent=None, axis="Z", verts=32, uv=.5):
    r = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}[axis]
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=r)
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = True
    return _link(o, name, material, parent, uv)


def sphere(name, loc, radius, material, parent=None, scale=(1, 1, 1), seg=24, uv=.5):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=radius, location=loc)
    o = bpy.context.object
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in o.data.polygons:
        p.use_smooth = True
    return _link(o, name, material, parent, uv)


def torus(name, loc, radius, tube, material, parent=None, axis="Z", seg=32, uv=.5):
    r = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}[axis]
    bpy.ops.mesh.primitive_torus_add(major_segments=seg, minor_segments=10, major_radius=radius,
                                     minor_radius=tube, location=loc, rotation=r)
    o = bpy.context.object
    for p in o.data.polygons:
        p.use_smooth = True
    return _link(o, name, material, parent, uv)


def plane(name, loc, size, material, parent=None, rot=(0, 0, 0), uv=None):
    """Flat quad, UVs 0..1 across the whole plane (good for labels, prints, posters)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _link(o, name, material, parent, uv)


def tube(name, pts, radius, material, parent=None, res=6):
    """Cable / rod along points (converted to mesh on export)."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = radius
    c.bevel_resolution = 2
    c.resolution_u = res
    sp = c.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, co in zip(sp.bezier_points, pts):
        bp.co = co
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    return _link(o, name, material, parent, None)


def mesh_from(name, verts, faces, material, parent=None, smooth=False, uv=.5):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return _link(o, name, material, parent, uv)


def anim(o, channel, keys, name):
    """keys = [(frame, value)], 30 fps. Pushed to its own NLA track so the GLB carries a named clip."""
    for frame, value in keys:
        setattr(o, channel, value)
        o.keyframe_insert(data_path=channel, frame=frame)
    act = o.animation_data.action
    act.name = name
    tr = o.animation_data.nla_tracks.new()
    tr.name = name
    tr.strips.new(name, int(keys[0][0]), act)
    o.animation_data.action = None
    setattr(o, channel, keys[0][1])


# ---------------------------------------------------------------- procedural textures (numpy)

def _vnoise(n, cells, rng, sx=1, sy=1):
    """Tileable value noise, n×n, `cells` lattice cells (stretch with sx/sy)."""
    cx, cy = max(1, int(cells * sx)), max(1, int(cells * sy))
    g = rng.random((cy, cx))
    ys = np.linspace(0, cy, n, endpoint=False)
    xs = np.linspace(0, cx, n, endpoint=False)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = ys - y0; fx = xs - x0
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cy; x1 = (x0 + 1) % cx
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def fbm(n, cells, rng, octaves=5, sx=1, sy=1, gain=.5):
    out = np.zeros((n, n)); amp = 1; tot = 0
    for i in range(octaves):
        out += _vnoise(n, cells * 2 ** i, rng, sx, sy) * amp
        tot += amp; amp *= gain
    return out / tot


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def _col(c):
    return np.array(c, dtype=np.float64)[None, None, :]


def _cracks(n, rng, cells=6, width=.012):
    v = np.abs(fbm(n, cells, rng, 4) - .5)
    return 1 - _smooth(v, 0, width)


def _scratches(n, rng, count=60):
    img = np.zeros((n, n))
    for _ in range(count):
        x, y = rng.random() * n, rng.random() * n
        ang = rng.random() * math.pi; ln = rng.random() * n * .25 + 8
        for t in np.linspace(0, 1, int(ln)):
            px = int(x + math.cos(ang) * ln * t) % n
            py = int(y + math.sin(ang) * ln * t) % n
            img[py, px] = 1
    return img


PRESETS = {}


def preset(fn):
    PRESETS[fn.__name__] = fn
    return fn


# Each preset returns (albedo HxWx3 linear-ish sRGB 0..1, roughness HxW, height HxW).
@preset
def painted_wood(n, rng, color=(.55, .12, .09)):
    grain = fbm(n, 3, rng, 5, sx=.25, sy=4)
    wood = _mix(_col((.36, .24, .14)), _col((.20, .12, .07)), grain)
    peel = _smooth(fbm(n, 4, rng, 6), .52, .58)
    dirt = fbm(n, 6, rng, 4)
    paint = _col(color) * (.85 + .3 * fbm(n, 12, rng, 3)[..., None])
    alb = _mix(paint, wood, peel) * (1 - .25 * dirt[..., None])
    rough = .62 + .25 * peel + .1 * dirt
    h = (1 - peel) * .6 + grain * .25
    return alb, rough, h


@preset
def wood(n, rng, color=(.42, .28, .16)):
    grain = fbm(n, 3, rng, 5, sx=.2, sy=5)
    rings = np.sin(grain * 40) * .5 + .5
    alb = _col(color) * (.7 + .35 * rings[..., None]) * (.85 + .2 * fbm(n, 8, rng, 3)[..., None])
    return alb, .7 + .15 * rings, rings * .4


@preset
def rust_iron(n, rng, color=(.09, .09, .085)):
    base = _col(color) * (.8 + .4 * fbm(n, 10, rng, 4)[..., None])
    rust_m = _smooth(fbm(n, 4, rng, 6), .48, .62)
    rust = _mix(_col((.33, .14, .05)), _col((.52, .26, .10)), fbm(n, 20, rng, 3))
    alb = _mix(base, rust, rust_m)
    pits = _smooth(fbm(n, 40, rng, 2), .7, .8)
    return alb, .55 + .4 * rust_m, rust_m * .5 - pits * .3


@preset
def painted_metal(n, rng, color=(.55, .55, .5)):
    chip = _smooth(fbm(n, 6, rng, 6), .6, .64)
    iron = _col((.08, .07, .06))
    rust = _col((.40, .18, .07))
    paint = _col(color) * (.9 + .15 * fbm(n, 10, rng, 3)[..., None])
    under = _mix(iron, rust, fbm(n, 8, rng, 3))
    grime = fbm(n, 3, rng, 4)
    alb = _mix(paint, under, chip) * (1 - .2 * grime[..., None])
    return alb, .5 + .35 * chip, (1 - chip) * .4


@preset
def brass(n, rng, color=(.62, .45, .20)):
    tarnish = fbm(n, 5, rng, 5)
    alb = _mix(_col(color), _col((.25, .18, .08)), _smooth(tarnish, .45, .75))
    sc = _scratches(n, rng, 80)
    return alb, .32 + .3 * tarnish - .15 * sc, sc * -.2


@preset
def chrome(n, rng, color=(.72, .72, .70)):
    sc = _scratches(n, rng, 120)
    grime = fbm(n, 6, rng, 4)
    alb = _col(color) * (1 - .35 * _smooth(grime, .5, .8)[..., None])
    return alb, .22 + .3 * grime + .2 * sc, -sc * .15


@preset
def plastic(n, rng, color=(.78, .72, .60)):
    yellow = fbm(n, 2, rng, 3)
    grime = _smooth(fbm(n, 8, rng, 5), .55, .8)
    alb = _col(color) * (1 - .12 * yellow[..., None]) * (1 - .35 * grime[..., None])
    alb[..., 2] *= (1 - .15 * yellow)
    sc = _scratches(n, rng, 30)
    return alb, .5 + .15 * grime + .1 * sc, fbm(n, 60, rng, 2) * .1 - sc * .1


@preset
def black_plastic(n, rng, color=(.035, .033, .032)):
    alb, r, h = plastic(n, rng, color)
    return alb, r + .05, h


@preset
def leatherette(n, rng, color=(.05, .045, .04)):
    pebble = fbm(n, 90, rng, 2)
    wear = _smooth(fbm(n, 5, rng, 4), .55, .75)
    alb = _col(color) * (.8 + .4 * pebble[..., None]) + _col((.08, .06, .04)) * wear[..., None]
    return alb, .62 - .15 * wear, pebble * .8


@preset
def paper(n, rng, color=(.86, .81, .68)):
    fib = fbm(n, 40, rng, 3, sx=4, sy=.5)
    fox = _smooth(fbm(n, 10, rng, 4), .66, .8)
    alb = _col(color) * (.93 + .1 * fib[..., None]) * (1 - .3 * fox[..., None]) + _col((.12, .07, .02)) * fox[..., None] * .4
    return alb, .85 + .1 * fib, fib * .15


@preset
def cardboard(n, rng, color=(.55, .42, .28)):
    alb, r, h = paper(n, rng, color)
    return alb, r, h


@preset
def concrete(n, rng, color=(.52, .50, .46)):
    agg = fbm(n, 80, rng, 2)
    big = fbm(n, 3, rng, 5)
    cr = _cracks(n, rng, 3, .006)
    wet = _smooth(fbm(n, 2, rng, 4), .58, .7)
    alb = _col(color) * (.8 + .3 * big[..., None]) * (.9 + .15 * agg[..., None])
    alb = alb * (1 - .55 * cr[..., None]) * (1 - .3 * wet[..., None])
    return alb, np.clip(.85 - .55 * wet - .05 * agg, .2, 1), agg * .3 - cr * .8


@preset
def plaster(n, rng, color=(.80, .74, .62)):
    stain = fbm(n, 3, rng, 6)
    chip = _smooth(fbm(n, 7, rng, 5), .64, .68)
    alb = _col(color) * (.82 + .25 * stain[..., None])
    alb = _mix(alb, _col((.45, .35, .28)), chip)
    drip = fbm(n, 2, rng, 4, sx=.1, sy=3)
    alb *= (1 - .18 * _smooth(drip, .5, .8)[..., None])
    return alb, .9 - .1 * chip, fbm(n, 30, rng, 3) * .3 - chip * .5


@preset
def fabric(n, rng, color=(.80, .35, .32)):
    i = np.arange(n)
    weave = (np.sin(i[None, :] * .9) * np.sin(i[:, None] * .9)) * .5 + .5
    fade = fbm(n, 2, rng, 4)
    stain = _smooth(fbm(n, 6, rng, 4), .62, .75)
    alb = _col(color) * (.75 + .3 * fade[..., None]) * (.9 + .1 * weave[..., None])
    alb = _mix(alb, _col((.85, .80, .70)), .25 * fade) * (1 - .25 * stain[..., None])
    return alb, .9 + .05 * weave, weave * .3


@preset
def pcb(n, rng, color=(.06, .22, .10)):
    alb = _col(color) * (.85 + .3 * fbm(n, 6, rng, 3)[..., None])
    i = np.arange(n)
    tr = ((i[None, :] % 24) < 2) | ((i[:, None] % 32) < 2)
    mask = tr & (fbm(n, 6, rng, 2) > .45)
    alb = _mix(alb, _col((.55, .45, .18)), mask.astype(float) * .8)
    pads = (rng.random((n, n)) > .9985).astype(float)
    alb = _mix(alb, _col((.75, .74, .70)), pads)
    return alb, .45 - .2 * mask, mask * .2


@preset
def rubber(n, rng, color=(.03, .03, .03)):
    alb = _col(color) * (.85 + .3 * fbm(n, 20, rng, 3)[..., None])
    return alb, .8 + .1 * fbm(n, 8, rng, 3), fbm(n, 50, rng, 2) * .2


@preset
def glass_dirty(n, rng, color=(.75, .80, .78)):
    smudge = fbm(n, 4, rng, 5)
    return _col(color) * np.ones((n, n, 1)), .05 + .35 * _smooth(smudge, .5, .8), smudge * 0


_MAT_CACHE = {}


def _save(name, arr, non_color=False, fmt="JPEG"):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    if arr.ndim == 2:
        rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = arr
    else:
        rgba[..., :3] = arr
    img.pixels.foreach_set(np.flipud(rgba).ravel())
    path = TEX_DIR / f"{name}.{'jpg' if fmt == 'JPEG' else 'png'}"
    img.filepath_raw = str(path)
    img.file_format = fmt
    img.save()
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def _normal_from_height(h, strength=2.0):
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * strength * h.shape[0] / 64, gy * strength * h.shape[0] / 64, np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l, ny / l, nz / l], -1) * .5 + .5


def pbr(name, kind, color=None, metallic=0.0, seed=1, size=512, normal=1.0, rough_scale=1.0, alpha=None, emission=None):
    """Principled material driven by generated image textures (exports as glTF PBR maps)."""
    key = (name, kind, tuple(color) if color else None, metallic, seed, size)
    if key in _MAT_CACHE:
        return _MAT_CACHE[key]
    rng = np.random.default_rng(seed)
    fn = PRESETS[kind]
    alb, rough, h = fn(size, rng, color) if color else fn(size, rng)
    alb = np.clip(alb, 0, 1) ** (1 / 1.0)
    rough = np.clip(rough * rough_scale, .04, 1)
    tag = f"{name}".replace(" ", "_").replace("/", "_")
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = _save(f"{tag}_albedo", alb)
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    ir = nt.nodes.new("ShaderNodeTexImage"); ir.image = _save(f"{tag}_rough", rough, True)
    nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if normal:
        inn = nt.nodes.new("ShaderNodeTexImage"); inn.image = _save(f"{tag}_normal", _normal_from_height(h, normal), True, "PNG")
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.0
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Metallic"].default_value = metallic
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            m.blend_method = "BLEND"
    if emission is not None:
        bs.inputs["Emission Color"].default_value = (*emission[0], 1)
        bs.inputs["Emission Strength"].default_value = emission[1]
    m.diffuse_color = (*np.clip(alb.mean((0, 1)), 0, 1), 1)
    _MAT_CACHE[key] = m
    return m


def flat(name, color, metallic=0.0, rough=.5, alpha=None, emission=None):
    """Untextured material for tiny parts (screws, LEDs) — keeps texture count down."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            m.blend_method = "BLEND"
    if emission is not None:
        bs.inputs["Emission Color"].default_value = (*emission[0], 1)
        bs.inputs["Emission Strength"].default_value = emission[1]
    m.diffuse_color = (*color, 1)
    return m


def image_mat(name, arr, rough=.8, non_color=False):
    """Material from a supplied albedo array (prints, photos, labels baked as images)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ia = nt.nodes.new("ShaderNodeTexImage"); ia.image = _save(name.replace(" ", "_"), arr)
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = rough
    return m


# ---------------------------------------------------------------- export / manifest / preview

def _convert_curves():
    for o in list(bpy.context.scene.objects):
        if o.type in {"FONT", "CURVE"}:
            _active(o)
            bpy.ops.object.convert(target="MESH")


def bounds(root):
    pts = []
    for o in [root, *root.children_recursive]:
        if o.type == "MESH":
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    if not pts:
        return [0, 0, 0], [0, 0, 0]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return lo, hi


def export(kit, roots, manifest_variants, meta=None):
    """Lay variants out on a grid, export <kit>.glb to src/assets/market, save .blend and manifest.

    manifest_variants: {variant_root_name: {...extra fields...}}; size/origin are measured here.
    """
    _convert_curves()
    bpy.context.view_layer.update()
    variants = []
    for root in roots:
        lo, hi = bounds(root)
        # web size: x = width, y = height (blender z), z = depth (blender y)
        info = {"node": root.name, "size": [round(hi[0] - lo[0], 4), round(hi[2] - lo[2], 4), round(hi[1] - lo[1], 4)],
                "parts": sorted(o.name for o in root.children_recursive if o.type == "EMPTY")}
        clips = set()
        for o in [root, *root.children_recursive]:
            ad = o.animation_data
            if ad:
                clips |= {t.name for t in ad.nla_tracks}
        info["clips"] = sorted(clips)
        info.update(manifest_variants.get(root.name, {}))
        variants.append(info)
    # Grid layout for the preview; runtime resets each root's transform.
    cols = max(1, math.ceil(math.sqrt(len(roots))))
    step = max(max(v["size"][0], v["size"][2]) for v in variants) + .25
    for i, r in enumerate(roots):
        r.location = ((i % cols) * step, -(i // cols) * step, r.location.z)
    bpy.ops.object.select_all(action="DESELECT")
    for r in roots:
        for o in [r, *r.children_recursive]:
            o.select_set(True)
    glb = WEB_OUT / f"{kit}.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", use_selection=True, export_apply=True,
                              export_animations=True, export_animation_mode="NLA_TRACKS",
                              export_cameras=False, export_lights=False, export_image_format="AUTO",
                              export_yup=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blend" / f"{kit}.blend"))
    man = {"kit": kit, "file": f"src/assets/market/{kit}.glb", "bytes": glb.stat().st_size,
           "units": "metres", "axes": "glTF Y-up, front +Z; variant origin = bottom centre",
           "variants": variants, **(meta or {})}
    (WEB_OUT / f"{kit}.json").write_text(json.dumps(man, indent=2, ensure_ascii=False), encoding="utf-8")
    print("KIT_DONE", kit, glb.stat().st_size, len(variants), flush=True)
    return man, step, cols


def preview(kit, step, cols, rows=None, res=(1600, 1000), samples=24):
    """Cycles studio render of the whole kit, written to assets-src/market/previews/<kit>.png."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = res
    s.view_settings.view_transform = "AgX"
    w = s.world or bpy.data.worlds.new("World")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.93, .90, .84, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .9
    n = len([o for o in s.objects if o.parent is None and o.type == "EMPTY"])
    rows = rows or math.ceil(n / cols)
    cx, cy = (cols - 1) * step / 2, -(rows - 1) * step / 2
    bpy.ops.object.camera_add(location=(cx + step * cols * .35, cy - step * rows * 1.05, step * rows * .75))
    cam = bpy.context.object
    cam.data.lens = 50
    cam.rotation_euler = (Vector((cx, cy, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.camera = cam
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 10))
    sun = bpy.context.object; sun.data.energy = 3.2; sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    floor = bpy.data.meshes.new("preview floor")
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=step * (cols + rows) * 2); bm.to_mesh(floor)
    fo = bpy.data.objects.new("preview floor", floor); bpy.context.collection.objects.link(fo)
    fo.location = (cx, cy, 0)
    fo.data.materials.append(flat("preview floor", (.8, .78, .74), 0, .9))
    s.render.filepath = str(ROOT / "previews" / f"{kit}.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", s.render.filepath, flush=True)


def closeup(kit, root_name, res=(900, 900), samples=32, dist=1.0):
    """Close-up render of one variant (quality check for inspectable objects)."""
    s = bpy.context.scene
    r = bpy.data.objects[root_name]
    lo, hi = bounds(r)
    c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2))
    size = max(hi[i] - lo[i] for i in range(3))
    cam = s.camera
    cam.location = c + Vector((.55, -1.1, .55)) * size * 1.6 * dist
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = str(ROOT / "previews" / f"{kit}__{root_name.split('.')[-1]}.png")
    bpy.ops.render.render(write_still=True)


def rng_for(*keys):
    return random.Random("|".join(map(str, keys)))


# ---------------------------------------------------------------- env kit presets (env_alley / env_shop / env_cover)
# 새 함수만 추가. 기존 프리셋 동작은 바꾸지 않는다.

def voronoi(n, cells, rng):
    """Tileable jittered-grid Voronoi → (F1, F2) distances in cell units (crackle, stones, chips)."""
    pts = rng.random((cells, cells, 2))
    ys, xs = np.mgrid[0:n, 0:n] / n * cells
    ci = np.floor(xs).astype(int); cj = np.floor(ys).astype(int)
    d1 = np.full((n, n), 9.0); d2 = np.full((n, n), 9.0)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            cx = ci + di; cy = cj + dj
            p = pts[cy % cells, cx % cells]
            dx = cx + p[..., 0] - xs; dy = cy + p[..., 1] - ys
            d = np.sqrt(dx * dx + dy * dy)
            d2 = np.where(d < d1, d1, np.minimum(d2, d))
            d1 = np.minimum(d1, d)
    return d1, d2


@preset
def asphalt(n, rng, color=(.30, .30, .29)):
    agg = fbm(n, 140, rng, 2)
    big = fbm(n, 3, rng, 5)
    stones = _smooth(fbm(n, 90, rng, 2), .68, .76)
    patch = _smooth(fbm(n, 2, rng, 4), .60, .62)
    cr = np.maximum(_cracks(n, rng, 3, .0045), _cracks(n, rng, 7, .003) * _smooth(fbm(n, 2, rng, 3), .55, .65))
    wet = _smooth(fbm(n, 2, rng, 5), .60, .70)
    oil = _smooth(fbm(n, 5, rng, 4), .70, .80)
    alb = _col(color) * (.78 + .38 * big[..., None]) * (.86 + .28 * agg[..., None])
    alb = _mix(alb, _col((.56, .54, .50)), stones * .5)
    alb = _mix(alb, alb * .8, patch * .4)
    alb = alb * (1 - .38 * cr[..., None]) * (1 - .14 * wet[..., None]) * (1 - .12 * oil[..., None])
    rough = np.clip(.93 - .55 * wet - .08 * stones, .25, 1)
    return alb, rough, agg * .5 + stones * .3 - cr * .9 + patch * .1


@preset
def concrete_dusty(n, rng, color=(.50, .48, .44)):
    alb, r, h = concrete(n, rng, color)
    dust = _smooth(fbm(n, 3, rng, 5), .42, .8)
    sc = _scratches(n, rng, 50)
    alb = _mix(alb, _col((.70, .66, .58)), dust * .35)
    alb = alb * (1 - .18 * sc[..., None])
    return alb, np.clip(r + .1 * dust, .2, 1), h - sc * .1


@preset
def sheet_paint(n, rng, color=(.33, .42, .45)):
    """Painted corrugated / sheet metal: sun-bleached paint, chips, vertical rust run-off."""
    paint = _col(color) * (.82 + .25 * fbm(n, 6, rng, 4)[..., None])
    paint = _mix(paint, _col((.78, .76, .70)), .35 * _smooth(fbm(n, 2, rng, 4), .4, .8))
    cv = fbm(n, 9, rng, 6)
    chip = _smooth(cv, .645, .67)
    halo = np.clip(_smooth(cv, .6, .645) - chip, 0, 1)
    streak = _smooth(fbm(n, 2, rng, 4, sx=16, sy=.35), .5, .76) * (.6 + .4 * fbm(n, 30, rng, 2, sx=4, sy=.5))
    rust = _mix(_col((.26, .11, .05)), _col((.48, .24, .09)), fbm(n, 18, rng, 3))
    alb = _mix(paint, paint * .6 + _col((.16, .07, .02)), halo * .5)
    alb = _mix(alb, rust, np.maximum(chip, streak * .5))
    alb *= (1 - .22 * fbm(n, 3, rng, 4)[..., None])
    return alb, .5 + .35 * np.maximum(chip, streak * .5), (1 - chip) * .3 - streak * .1


@preset
def galvanized(n, rng, color=(.60, .62, .62)):
    spang = np.floor(fbm(n, 14, rng, 2) * 6) / 6
    alb = _col(color) * (.82 + .25 * spang[..., None])
    white = _smooth(fbm(n, 9, rng, 4), .62, .70)
    alb = _mix(alb, _col((.80, .80, .76)), white * .6)
    grime = fbm(n, 3, rng, 5)
    rust = _smooth(fbm(n, 8, rng, 5), .70, .74)
    alb = _mix(alb * (1 - .25 * grime[..., None]), _col((.42, .22, .09)), rust * .7)
    return alb, .35 + .3 * white + .2 * grime + .3 * rust, spang * .1 - white * .1


@preset
def enamel(n, rng, color=(.88, .86, .80)):
    """Vitreous enamel: glossy, yellowed, chipped to black iron with rust halos."""
    base = _col(color) * (.92 + .1 * fbm(n, 5, rng, 4)[..., None])
    base = _mix(base, _col((.80, .72, .55)), .3 * fbm(n, 2, rng, 3))
    chipv = fbm(n, 8, rng, 6)
    chip = _smooth(chipv, .675, .69)
    halo = np.clip(_smooth(chipv, .62, .675) - chip, 0, 1)
    iron = _mix(_col((.10, .08, .07)), _col((.45, .20, .07)), fbm(n, 25, rng, 3))
    alb = _mix(base, _col((.55, .33, .16)), halo * .65)
    alb = _mix(alb, iron, chip)
    return alb, .16 + .6 * chip + .25 * halo, (1 - chip) * .5


@preset
def canvas(n, rng, color=(.62, .16, .13)):
    """Awning canvas: sun-bleached, rain streaks, tide-line water stains, mildew specks."""
    i = np.arange(n)
    weave = (np.sin(i[None, :] * 1.6) * .25 + .25) + (np.sin(i[:, None] * 1.6) * .25 + .25)
    alb = _col(color) * (.8 + .25 * fbm(n, 8, rng, 3)[..., None])
    alb = _mix(alb, _col((.86, .80, .70)), .45 * _smooth(fbm(n, 2, rng, 5), .3, .85))
    streak = _smooth(fbm(n, 2, rng, 4, sx=10, sy=.4), .55, .8)
    alb *= (1 - .25 * streak[..., None])
    ring = fbm(n, 4, rng, 5)
    tide = 1 - _smooth(np.abs(ring - .62), 0, .012)
    stain = _smooth(ring, .62, .70)
    alb = _mix(alb, alb * .72 + _col((.10, .07, .03)), stain * .5)
    alb *= (1 - .1 * tide[..., None])
    mil = _smooth(fbm(n, 70, rng, 2), .74, .80) * _smooth(fbm(n, 3, rng, 3), .6, .75)
    alb = _mix(alb, _col((.12, .12, .10)), mil * .35)
    return alb, .88 + .05 * weave, weave * .35


@preset
def tarp(n, rng, color=(.78, .62, .22)):
    """PVC tarpaulin: creases, sun bleach, grime run-off; a bit glossy."""
    base = _col(color) * (.85 + .2 * fbm(n, 4, rng, 4)[..., None])
    base = _mix(base, _col((.86, .82, .66)), .4 * _smooth(fbm(n, 2, rng, 4), .4, .9))
    crease = _cracks(n, rng, 3, .006) * .8 + _cracks(n, rng, 6, .004) * .5
    dirt = _smooth(fbm(n, 3, rng, 5, sx=6, sy=.5), .5, .8)
    alb = base * (1 - .1 * crease[..., None]) * (1 - .3 * dirt[..., None])
    return alb, .45 + .2 * dirt + .1 * crease, -crease * .4 + fbm(n, 50, rng, 2) * .1


@preset
def wood_weathered(n, rng, color=(.50, .46, .40)):
    """Unpainted, sun-greyed boards: grain along texture X, dark splits, rain darkening."""
    grain = fbm(n, 4, rng, 5, sx=.12, sy=5)
    fine = fbm(n, 30, rng, 2, sx=.1, sy=4)
    split = 1 - _smooth(np.abs(fbm(n, 3, rng, 4, sx=.1, sy=3) - .5), 0, .01)
    alb = _col(color) * (.72 + .45 * grain[..., None]) * (.9 + .15 * fine[..., None])
    alb = _mix(alb, _col((.12, .10, .08)), split * .7)
    alb *= (1 - .35 * _smooth(fbm(n, 3, rng, 4), .55, .8)[..., None])
    return alb, .85 - .1 * grain, grain * .5 + fine * .3 - split * .8


@preset
def crackle(n, rng, color=(.88, .86, .80)):
    """Crazed ceramic glaze: Voronoi crack network with dirt in the cracks."""
    j = (fbm(n, 6, rng, 3) - .5) * .25
    d1, d2 = voronoi(n, 14, rng)
    e1, e2 = voronoi(n, 31, rng)
    cr = np.maximum(1 - _smooth(d2 - d1 + j, 0, .035), .6 * (1 - _smooth(e2 - e1 + j, 0, .03)))
    alb = _col(color) * (.93 + .08 * fbm(n, 3, rng, 4)[..., None])
    dirt = _smooth(fbm(n, 3, rng, 4), .45, .8)
    alb = _mix(alb, _col((.33, .28, .20)), cr * (.35 + .45 * dirt))
    alb = _mix(alb, _col((.78, .72, .58)), dirt * .25)
    return alb, .12 + .25 * dirt + .2 * cr, -cr * .35


@preset
def gilt(n, rng, color=(.72, .55, .26)):
    """Worn gilding: tarnished gold leaf rubbed through to red bole and white gesso."""
    tarn = fbm(n, 5, rng, 5)
    wear = _smooth(fbm(n, 7, rng, 5), .58, .64)
    gold = _mix(_col(color), _col((.36, .26, .12)), _smooth(tarn, .4, .8) * .8)
    bole = _mix(_col((.45, .16, .10)), _col((.78, .72, .60)), fbm(n, 12, rng, 3))
    return _mix(gold, bole, wear), .28 + .3 * tarn + .45 * wear, (1 - wear) * .3


@preset
def enamel_rusty(n, rng, color=(.88, .86, .80)):
    """Heavily worn enamel (old lamp shades): large chips, rust bloom."""
    base = _col(color) * (.92 + .1 * fbm(n, 5, rng, 4)[..., None])
    base = _mix(base, _col((.80, .72, .55)), .35 * fbm(n, 2, rng, 3))
    chipv = fbm(n, 9, rng, 6)
    chip = _smooth(chipv, .64, .66)
    halo = np.clip(_smooth(chipv, .58, .64) - chip, 0, 1)
    iron = _mix(_col((.12, .07, .05)), _col((.50, .22, .07)), fbm(n, 25, rng, 3))
    alb = _mix(base, _col((.58, .36, .17)), halo * .7)
    alb = _mix(alb, iron, chip)
    return alb, .2 + .65 * chip + .25 * halo, (1 - chip) * .6


@preset
def paint_worn(n, rng, color=(.55, .12, .09)):
    """Old paint on boards: small flakes to bare wood, dark flake rims, grain cracks, chalky fade."""
    grain = fbm(n, 3, rng, 5, sx=.25, sy=4)
    wood = _mix(_col((.40, .30, .20)), _col((.22, .15, .09)), grain)
    v = fbm(n, 7, rng, 6)
    peel = _smooth(v, .655, .675)
    rim = np.clip(_smooth(v, .615, .655) - peel, 0, 1)
    cr = 1 - _smooth(np.abs(fbm(n, 6, rng, 4, sx=.3, sy=3) - .5), 0, .008)
    paint = _col(color) * (.85 + .25 * fbm(n, 10, rng, 3)[..., None])
    paint = _mix(paint, _col((.85, .82, .75)), .28 * _smooth(fbm(n, 2, rng, 4), .35, .85))
    alb = _mix(paint, paint * .72, rim * .6)
    alb = _mix(alb, _col((.15, .11, .08)), cr * .45)
    alb = _mix(alb, wood, peel)
    alb *= (1 - .2 * _smooth(fbm(n, 3, rng, 4), .45, .8)[..., None])
    return alb, .6 + .25 * peel, (1 - peel) * .4 - cr * .3 + grain * .15


@preset
def plaster_old(n, rng, color=(.80, .75, .64)):
    """Aged render: soft water stains with tide lines, run-off, hairline crack network, small spalls."""
    base = _col(color) * (.88 + .18 * fbm(n, 4, rng, 5)[..., None])
    sv = fbm(n, 2, rng, 5)
    stain = _smooth(sv, .5, .75)
    tide = 1 - _smooth(np.abs(sv - .5), 0, .01)
    drip = _smooth(fbm(n, 2, rng, 4, sx=10, sy=.35), .55, .8)
    d1, d2 = voronoi(n, 6, rng)
    j = (fbm(n, 8, rng, 3) - .5) * .3
    crack = (1 - _smooth(d2 - d1 + j, 0, .012)) * _smooth(fbm(n, 3, rng, 3), .52, .62)
    chip = _smooth(fbm(n, 14, rng, 5), .70, .715)
    alb = _mix(base, base * .86 + _col((.04, .035, .015)), stain * .35)
    alb *= (1 - .05 * tide[..., None]) * (1 - .1 * drip[..., None])
    alb = _mix(alb, _col((.36, .33, .28)), crack * .25)
    alb = _mix(alb, _col((.60, .52, .43)), chip * .8)
    return alb, .88 - .1 * chip, fbm(n, 40, rng, 3) * .25 - crack * .6 - chip * .5


@preset
def cloth(n, rng, color=(.6, .5, .4)):
    """Plain woven garment cloth: twill, gentle fade, faint wear — no heavy stains."""
    i = np.arange(n)
    tw = (np.sin((i[None, :] + i[:, None]) * 1.2) * .5 + .5)
    fade = fbm(n, 3, rng, 4)
    alb = _col(color) * (.82 + .25 * fade[..., None]) * (.93 + .07 * tw[..., None])
    alb *= (1 - .12 * _smooth(fbm(n, 5, rng, 4), .6, .8)[..., None])
    return alb, .88 + .05 * tw, tw * .3 + fbm(n, 40, rng, 2) * .1


@preset
def wood_varnish(n, rng, color=(.40, .25, .13)):
    """Varnished hardwood: fine low-contrast figure, pores, varnish worn through to paler wood, scratches."""
    grain = fbm(n, 4, rng, 5, sx=.1, sy=7)
    pores = fbm(n, 60, rng, 2, sx=.05, sy=4)
    fig = np.sin(grain * 14 + fbm(n, 3, rng, 3) * 4) * .5 + .5
    alb = _col(color) * (.80 + .2 * fig[..., None]) * (.92 + .1 * pores[..., None])
    wear = _smooth(fbm(n, 4, rng, 5), .58, .75)
    alb = _mix(alb, alb * 1.3 + _col((.05, .03, 0)), wear * .35)
    sc = _scratches(n, rng, 50)
    alb *= (1 - .15 * sc[..., None])
    return alb, .32 + .35 * wear + .2 * sc, fig * .15 + pores * .2 - sc * .2


@preset
def concrete_worn(n, rng, color=(.55, .53, .49)):
    """Floor slab: fine aggregate, faint hairline cracks, oil/water stains, dust, pitting."""
    agg = fbm(n, 90, rng, 2)
    big = fbm(n, 3, rng, 5)
    cr = np.maximum(_cracks(n, rng, 3, .0025), _cracks(n, rng, 6, .0018) * _smooth(fbm(n, 2, rng, 3), .5, .65))
    stain = _smooth(fbm(n, 3, rng, 5), .58, .78)
    dust = _smooth(fbm(n, 2, rng, 4), .4, .8)
    pits = _smooth(fbm(n, 70, rng, 2), .74, .80)
    alb = _col(color) * (.82 + .3 * big[..., None]) * (.9 + .15 * agg[..., None])
    alb = _mix(alb, alb * .7 + _col((.02, .02, .015)), stain * .6)
    alb = _mix(alb, _col((.72, .68, .60)), dust * .3)
    alb = alb * (1 - .35 * cr[..., None]) * (1 - .25 * pits[..., None])
    return alb, np.clip(.85 - .2 * stain + .05 * dust, .3, 1), agg * .3 - cr * .5 - pits * .4


@preset
def brass_old(n, rng, color=(.60, .45, .22)):
    """Old brass: soft uneven patina (no spots), rubbed highlights, fine scratches, tiny verdigris specks."""
    pat = fbm(n, 2, rng, 5)
    alb = _mix(_col(color), _col((.30, .22, .11)), _smooth(pat, .3, .85) * .7)
    rub = _smooth(fbm(n, 3, rng, 4), .55, .8)
    alb = _mix(alb, _col(color) * 1.15, rub * .5)
    ver = _smooth(fbm(n, 40, rng, 3), .74, .8) * _smooth(pat, .5, .7)
    alb = _mix(alb, _col((.30, .42, .32)), ver * .6)
    sc = _scratches(n, rng, 90)
    return alb, .3 + .3 * _smooth(pat, .3, .85) - .12 * sc + .3 * ver, -sc * .2
