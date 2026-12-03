"""Check renders for the env kits (opens the saved .blend; does not touch exported files).

    blender --background --factory-startup --python assets-src/market/env_shots.py -- <kit> <mode> [names...]

mode:
  close  — studio close-ups of the named variant roots (all if none)
  alley  — eye-level mock of the alley built from env_alley instances, with fog (compare to 02-market.png)
  shop   — eye-level mock of a shop corridor from env_shop instances (compare to 03-code-shop.png)
  cover  — cover composition mock from env_cover (+ env_alley) instances (compare to 01-cover.png)
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector, Matrix
import market_core as m
import env_common as E

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
KIT, MODE = argv[0], argv[1]
NAMES = argv[2:]
SAMPLES = 24
for a in list(NAMES):
    if a.startswith("samples="):
        SAMPLES = int(a.split("=")[1]); NAMES.remove(a)


def open_kit(kit):
    bpy.ops.wm.open_mainfile(filepath=str(m.ROOT / "blend" / f"{kit}.blend"))


def roots():
    return [o for o in bpy.context.scene.objects if o.parent is None and o.type == "EMPTY" and o.name.startswith("ENV.")]


def clear_helpers():
    for o in list(bpy.context.scene.objects):
        if o.type in {"CAMERA", "LIGHT"} or o.name.startswith(("preview floor", "check floor")):
            bpy.data.objects.remove(o, do_unlink=True)


def as_collections(rts):
    """Move each root hierarchy into its own collection (excluded from the view layer) for instancing."""
    cols = {}
    sc = bpy.context.scene.collection
    for r in rts:
        c = bpy.data.collections.new("C " + r.name)
        sc.children.link(c)
        for o in [r, *r.children_recursive]:
            for uc in list(o.users_collection):
                uc.objects.unlink(o)
            c.objects.link(o)
        c.instance_offset = r.location.copy()
        cols[r.name] = c
    vl = bpy.context.view_layer
    for c in cols.values():
        vl.layer_collection.children[c.name].exclude = True
    return cols


def inst(cols, name, loc, rotz=0.0, scale=1.0):
    e = bpy.data.objects.new("I " + name, None)
    e.instance_type = "COLLECTION"
    e.instance_collection = cols[name]
    e.location = loc
    e.rotation_euler = (0, 0, math.radians(rotz))
    e.scale = (scale,) * 3
    bpy.context.scene.collection.objects.link(e)
    return e


def local_point(cols, name, child, rotz, loc):
    """World position of an empty `child` of variant `name` placed at loc/rotz."""
    c = cols[name]
    ch = bpy.data.objects[child]
    rel = ch.matrix_world.translation - c.instance_offset
    R = Matrix.Rotation(math.radians(rotz), 4, "Z")
    return Vector(loc) + (R @ rel.to_4d()).to_3d()


def fog_world(color=(.92, .88, .82), density=.05, strength=1.2, engine="EEVEE"):
    s = bpy.context.scene
    w = bpy.data.worlds.new("fog world")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength
    if density > 0:
        # finite fog box (a world volume would also extinguish the sun / sky completely)
        fm = bpy.data.materials.new("fog")
        fm.use_nodes = True
        fnt = fm.node_tree
        fnt.nodes.remove(fnt.nodes["Principled BSDF"])
        vol = fnt.nodes.new("ShaderNodeVolumePrincipled")
        vol.inputs["Color"].default_value = (*color, 1)
        vol.inputs["Density"].default_value = density
        vol.inputs["Anisotropy"].default_value = .2
        fnt.links.new(vol.outputs[0], fnt.nodes["Material Output"].inputs["Volume"])
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 25, 4))
        fb = bpy.context.object
        fb.name = "fog box"
        fb.scale = (40, 90, 8)
        fb.data.materials.append(fm)
    s.view_settings.view_transform = "AgX"
    if engine == "EEVEE":
        try:
            s.render.engine = "BLENDER_EEVEE"
        except TypeError:
            s.render.engine = "BLENDER_EEVEE_NEXT"
        ee = s.eevee
        for attr, val in (("taa_render_samples", 64), ("use_shadows", True), ("volumetric_tile_size", "4"),
                          ("volumetric_end", 80.0), ("use_raytracing", True), ("volumetric_samples", 64)):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass
    else:
        s.render.engine = "CYCLES"
        s.cycles.samples = SAMPLES
        s.cycles.use_denoising = True
        s.render.threads_mode = "FIXED"; s.render.threads = 8


def sun(rot=(55, 0, 150), energy=2.5, color=(1, .93, .82), angle=8):
    ld = bpy.data.lights.new("sun", "SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle)
    lo = bpy.data.objects.new("sun", ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = tuple(math.radians(a) for a in rot)
    return lo


def point(loc, energy=40, color=(1, .75, .45), radius=.05):
    ld = bpy.data.lights.new("lamp", "POINT")
    ld.energy = energy; ld.color = color; ld.shadow_soft_size = radius
    lo = bpy.data.objects.new("lamp", ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = loc
    return lo


def camera(loc, look, lens=28):
    s = bpy.context.scene
    cd = bpy.data.cameras.new("mock cam")
    cam = bpy.data.objects.new("mock cam", cd)
    s.collection.objects.link(cam)
    cd.lens = lens
    cd.clip_start = .05
    cam.location = loc
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    s.camera = cam
    return cam


def render(fname, res=(1400, 790)):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = str(E.PREV / fname)
    bpy.ops.render.render(write_still=True)
    print("SHOT", s.render.filepath, flush=True)


# ---------------------------------------------------------------- modes

def mode_close():
    open_kit(KIT)
    clear_helpers()
    E.studio(samples=SAMPLES)
    E.floor_plane()
    rts = roots()
    sel = [r for r in rts if not NAMES or r.name in NAMES or r.name.split(".")[-1] in NAMES]
    bpy.data.objects["check floor"].location.z = -.05
    for r in sel:
        lo, hi = m.bounds(r)
        if lo[2] < -.01:            # hanging modules (awnings, bulb string): lift above the test floor
            r.location.z -= lo[2]
        big = max(hi[0] - lo[0], hi[1] - lo[1])
        E.shot_root(KIT, r.name, (.42, -1.0, .38), 1.0 if big < 3 else .9, res=(900, 680))


def alley_layout(cols):
    """Two rows of stalls facing a 4 m alley along +Y; returns camera start."""
    import random
    rnd = random.Random(3)
    kinds = ["a", "c", "b", "a", "b", "c", "a", "c", "b", "c"]
    signs = []
    for side in (-1, 1):
        for i in range(6):
            k = kinds[(i * 2 + (side > 0)) % len(kinds)]
            name = f"ENV.stall_front_{k}"
            rotz = -90 * side          # left row (side -1) faces +X, right row faces -X
            loc = (side * 3.2, 2.5 + i * 5.0, 0)
            inst(cols, name, loc, rotz)
            if i % 3 != 2:
                p = local_point(cols, name, f"{name}.sign", rotz, loc)
                inst(cols, "ENV.signboard", tuple(p), rotz)
            else:
                aw = ["ENV.awning_cloth_red", "ENV.awning_tarp_yellow", "ENV.awning_cloth_cream"][(i + side) % 3]
                p = local_point(cols, name, f"{name}.sign", rotz, loc)
                inst(cols, aw, (side * 2.0, p.y, 2.95), rotz)
    for k in range(4):
        y = 6 + k * 10
        inst(cols, "ENV.ground_tile", (0, y - 4, 0)); inst(cols, "ENV.ground_tile", (0, y, 0))
        inst(cols, "ENV.ground_tile", (0, y + 4, 0))
    for y in range(-6, 60, 4):
        inst(cols, "ENV.ground_tile", (0, y, 0))
    inst(cols, "ENV.pole_wires", (2.15, 9.5, 0), 90)
    inst(cols, "ENV.pole_wires", (2.15, 19.5, 0), 90)
    inst(cols, "ENV.pole_wires", (-2.15, 29.5, 0), 90)
    for y in (7.5, 17.5, 27.5):
        inst(cols, "ENV.bulb_string", (0, y, 3.1), 0)
    inst(cols, "ENV.umbrella_market", (-1.25, 13.5, 0))
    inst(cols, "ENV.table_round", (-1.3, 13.2, 0))
    inst(cols, "ENV.chair_folding", (-.9, 12.7, 0), 200)
    inst(cols, "ENV.bucket_flowers", (-1.65, 4.6, .0), 10)
    inst(cols, "ENV.crate_metal", (1.6, 6.3, 0), 80)
    inst(cols, "ENV.crate_wood", (1.65, 6.9, 0), 95)
    inst(cols, "ENV.stool", (-1.75, 3.0, 0))
    inst(cols, "ENV.stool", (1.7, 4.0, 0))
    inst(cols, "ENV.clothes_rack", (1.5, 18.0, 0), 90)
    inst(cols, "ENV.umbrella_market", (1.3, 24.0, 0))
    inst(cols, "ENV.table_round", (1.2, 24.3, 0))
    inst(cols, "ENV.crate_wood", (-1.7, 21.0, 0), 5)


def mode_alley():
    open_kit("env_alley")
    clear_helpers()
    cols = as_collections(roots())
    alley_layout(cols)
    eng = NAMES[0] if NAMES else "EEVEE"
    fog_world(color=(.95, .92, .86), density=float(NAMES[1]) if len(NAMES) > 1 else .04, strength=2.2, engine=eng)
    sun((58, 0, 200), 6.0)
    bpy.context.scene.view_settings.exposure = .6
    camera((.2, -1.0, 1.6), (0, 20, 1.45), 26)
    render(f"env_alley__mock_{eng.lower()}.png")
    camera((-1.2, 3.8, 1.6), (1.7, 7.5, 1.4), 24)        # looking into a right-side shop front
    render(f"env_alley__mock_front_{eng.lower()}.png")


def shop_layout(cols):
    """Corridor x∈[-2.2,2.2], y∈[0,12]. Left-wall items face +X (rotz 90), right-wall items face -X (rotz -90)."""
    for y in range(0, 12, 2):
        for x in (-1.0, 1.0):
            inst(cols, "ENV.room_floor", (x, y + 1, 0))
            inst(cols, "ENV.room_ceiling", (x, y + 1, 0))
        inst(cols, "ENV.room_wall" if (y // 2) % 3 else "ENV.room_wall_b", (-1.85, y + 1, 0), 90)
        inst(cols, "ENV.room_wall_b" if (y // 2) % 2 else "ENV.room_wall", (1.85, y + 1, 0), -90)
    inst(cols, "ENV.exit_frame", (0, 12, 0), 0)
    for y in (1.2, 3.3, 7.7, 9.8):
        inst(cols, "ENV.shelf_wall", (-1.6, y, 0), 90)
    inst(cols, "ENV.drawer_cabinet", (-1.6, 5.5, 0), 90)
    inst(cols, "ENV.pegboard", (1.82, 2.4, 1.15), -90)
    inst(cols, "ENV.shelf_wall", (1.6, 4.6, 0), -90)
    inst(cols, "ENV.glass_cabinet", (1.45, 1.4, 0), -90)
    inst(cols, "ENV.glass_cabinet", (1.45, 7.0, 0), -90)
    inst(cols, "ENV.counter", (1.45, 9.2, 0), -90)
    inst(cols, "ENV.glass_cabinet", (-1.45, 11.0, 0), 90)
    inst(cols, "ENV.stool_bar", (.35, 6.0, 0))
    inst(cols, "ENV.crate_stack", (1.4, 11.0, 0), 80)
    inst(cols, "ENV.box_stack", (-1.45, .3, 0), 95)
    inst(cols, "ENV.desk_lamp_arm", (1.4, 9.6, .95), 200)
    for y in (2.5, 6.5, 10.0):
        inst(cols, "ENV.pendant_lamp", (0, y, 3.2))


def mode_shop():
    open_kit("env_shop")
    clear_helpers()
    cols = as_collections(roots())
    shop_layout(cols)
    eng = NAMES[0] if NAMES else "EEVEE"
    fog_world(color=(.9, .86, .8), density=.02, strength=.5, engine=eng)
    sun((40, 0, 170), 4.0)
    for y in (2.5, 6.5, 10.0):
        point((0, y, 2.35), 25)
    # bright outdoor beyond the exit
    ld = bpy.data.lights.new("exit", "AREA"); ld.energy = 600; ld.size = 1.6; ld.color = (1, .95, .85)
    lo = bpy.data.objects.new("exit", ld); bpy.context.scene.collection.objects.link(lo)
    lo.location = (0, 12.6, 1.4); lo.rotation_euler = (math.radians(-90), 0, 0)
    camera((.15, .3, 1.6), (0, 12, 1.3), 24)
    render(f"env_shop__mock_{eng.lower()}.png")
    camera((-.3, 4.0, 1.5), (1.8, 6.0, 1.0), 26)
    render(f"env_shop__mock_side_{eng.lower()}.png")


def mode_cover():
    open_kit("env_cover")
    clear_helpers()
    # bring the alley kit in as background (stall fronts, ground)
    path = str(m.ROOT / "blend" / "env_alley.blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects]
    for o in dst.objects:
        if o is not None and o.type in {"MESH", "EMPTY"}:
            bpy.context.scene.collection.objects.link(o)
    cols = as_collections(roots())
    c = lambda n, *a, **k: inst(cols, n, *a, **k)
    for y in range(-2, 40, 4):
        c("ENV.ground_tile", (0, y, 0))
    for i in range(6):
        c("ENV.stall_front_" + "abc"[i % 3], (-3.4, 3 + i * 5, 0), 90)
        c("ENV.stall_front_" + "cab"[i % 3], (3.4, 3 + i * 5, 0), -90)
    c("ENV.pole_wires", (2.2, 9, 0), 90)
    # left foreground
    c("ENV.cover_side_table", (-1.05, .9, 0), 8)
    c("ENV.cover_books", (-.95, .95, .745), 12)
    c("ENV.cover_vase_branch", (-.9, 1.12, .745), 0)
    c("ENV.cover_letter", (-1.15, .55, .745), 25)
    c("ENV.cover_desk_lamp", (-1.3, 1.1, .745), 35)
    c("ENV.cover_cloth_hanging", (-.95, 2.6, 2.75), 5)
    # right foreground
    c("ENV.cover_awning_red", (1.9, 3.2, 2.9), -90)
    c("ENV.cover_coat_hook", (1.05, .9, 1.25), 0)
    c("ENV.cover_side_table", (1.15, 1.3, 0), -10)
    c("ENV.cover_frame", (1.2, 1.45, .745), -18)
    c("ENV.cover_teapot", (.95, 1.0, .745), -30)
    eng = NAMES[0] if NAMES else "CYCLES"
    fog_world(color=(.95, .92, .86), density=.05, strength=2.2, engine=eng)
    sun((55, 0, 195), 6.0)
    bpy.context.scene.view_settings.exposure = .5
    camera((0, -1.0, 1.25), (0, 8, 1.4), 26)
    render(f"env_cover__mock_{eng.lower()}.png")


def mode_overview():
    open_kit(KIT)
    clear_helpers()
    rts = roots()
    sizes = []
    for r in rts:
        lo, hi = m.bounds(r)
        if lo[2] < -.01:
            r.location.z -= lo[2]
        sizes.append(max(hi[0] - lo[0], hi[1] - lo[1]))
    cols = max(1, math.ceil(math.sqrt(len(rts))))
    step = max(sizes) + .25
    m.preview(KIT, step, cols, res=(1600, 1000), samples=SAMPLES)


{"overview": mode_overview, "close": mode_close, "alley": mode_alley, "shop": mode_shop, "cover": mode_cover}[MODE]()
