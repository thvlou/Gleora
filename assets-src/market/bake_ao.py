"""bake_ao — bake light-independent ambient occlusion into the shop environment kits (BAKE.md, stage 3).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/bake_ao.py -- kit=env_fixtures        # bake + export one kit
    ... -- kit=env_shop only=ENV.counter,ENV.pegboard noexport          # test a few modules, write nothing to src/
    ... -- check                                                        # corridor check render → previews/bake_ao_check.png
    ... -- verify backup=<dir with the old <kit>.glb/.json>             # GLB / manifest checks for all three kits

What it does per target module (table in BAKE.md):
- second UV "AO" on every module mesh, one shared lightmap layout (smart project + pack, island gap 0.01; faces that can never be seen get 0.15× scale)
- joined world-space copy of the module (glass split off: glass never occludes) + temporary context geometry
  (floor / wall behind at the module's runtime distance / neighbour tiles for walls and ceiling), all other
  objects hidden; Cycles AO bake (GPU), distance 0.45 m, 4096 samples, EXTEND margin, then full bleed
- grey JPEG textures/bake_ao_<MODULE>.jpg; material copies "<name> ~ao <MODULE>" with a glTF Material Output
  Occlusion input fed by that image through UV "AO" (exports as occlusionTexture, texCoord 1)
- floor-standing fixtures: "<MODULE>.ground" plane (z 0.002, footprint +0.2 m front, +0.03 m sides),
  material "bake ground shadow ~ao <MODULE>", black RGBA PNG (alpha = AO darkness, max 0.85), alpha blend
- export with market_core.export()'s glTF settings; manifest = previous manifest + new bytes + "ao": true;
  source .blend untouched, result saved as blend/<kit>_ao.blend
"""
import sys, math, json, time, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import bpy
from mathutils import Vector, Matrix
import bake_common as B

TILE, CEIL = 2.0, 3.2
AO_DIST = 0.45            # module AO distance (BAKE.md: 0.35–0.5 m)
GROUND_DIST = 0.5         # contact shadow reach
SAMPLES = 4096
PACK_MARGIN = 0.005       # per-island UV padding (fraction of the map) → island gap 0.01
JPEG_Q = 90
GROUND_GAIN, GROUND_MAX = 1.0, 0.85
FRONT_FADE, SIDE_FADE = 0.18, 0.03

# (node, kind, map size, wall distance d from module centre (m) or None, ground plane)
KITS = {
    "env_shop": [
        ("ENV.shelf_wall", "floor", 512, .225, True),
        ("ENV.counter", "floor", 512, .40, True),
        ("ENV.glass_cabinet", "floor", 512, .35, True),
        ("ENV.drawer_cabinet", "floor", 512, .29, True),
        ("ENV.box_stack", "floor", 512, None, True),
        ("ENV.pegboard", "hang", 512, .01, False),
        ("ENV.room_wall", "wall", 1024, None, False),
        ("ENV.room_wall_b", "wall", 1024, None, False),
        ("ENV.room_ceiling", "ceiling", 1024, None, False),
    ],
    "env_fixtures": [
        ("FIX.wood_shelf", "floor", 512, .225, True),
        ("FIX.vitrine", "floor", 512, .27, True),
        ("FIX.flat_file", "floor", 512, .43, True),
        ("FIX.type_cabinet", "floor", 512, .36, True),
        ("FIX.swatch_wall", "hang", 512, .06, False),
    ],
    "env_surfaces": [(f"SURF.wall_{n}", "wall", 1024, None, False) for n in
                     ("green_planks", "white_brick", "mint_tile", "dark_wood", "grey_metal", "white_plaster", "tin")],
}
BUDGET = {"env_shop": 1.5e6, "env_fixtures": 1.0e6, "env_surfaces": 1.5e6}
# ENV room tiles: members that run across the tile edge (beam, purlins, wall plate, rails, skirting) have bevelled
# ends, so two tiles meet in a small V-notch. With the neighbour tile in place AO turns that notch into a dark line
# every 2 m; those end-bevel faces are baked without the neighbours (as if the member ran on). SURF walls are built
# seamless (their edge grooves are meant to match the inner ones), so they keep the neighbour bake everywhere.
SEAM_FIX = {"ENV.room_wall", "ENV.room_wall_b", "ENV.room_ceiling"}


def tag(node):
    return node.replace(".", "_")


# ============================================================ bake one module

def bake_module(root, kind, size, d, ground, coll):
    t0 = time.time()
    objs = B.module_meshes(root)
    sig0 = B.geo_sig(objs)
    for o in objs:
        assert len(o.data.materials) >= 1
    # temporary context (module-local → world): what surrounds the module at runtime
    M = root.matrix_world
    lo, hi = B.local_bounds(root, objs)
    E = 6.0

    def wq(pts):
        return [tuple(M @ Vector(p)) for p in pts]

    def floor_q(z=0.0):
        return wq([(-E, -E, z), (E, -E, z), (E, E, z), (-E, E, z)])

    def ceil_q(z=CEIL):
        return wq([(-E, -E, z), (-E, E, z), (E, E, z), (E, -E, z)])

    def wall_q(y, z0, z1):
        return wq([(-E, y, z0), (E, y, z0), (E, y, z1), (-E, y, z1)])
    # bake_q: context geometry for the bake. hide_q: the same surfaces pushed 1 mm away from the module (so faces
    # lying exactly on them test as hidden) + surfaces that only close off never-seen sides of tiles.
    e = .001
    bake_q, hide_q, offs = [], [], []
    if kind == "floor":
        bake_q.append(floor_q()); hide_q.append(floor_q(-e))
        if d is not None:
            bake_q.append(wall_q(d, -.5, CEIL)); hide_q.append(wall_q(d + e, -.5, CEIL))
    elif kind == "hang":
        bake_q.append(wall_q(d, -2.5, 4.0)); hide_q.append(wall_q(d + e, -2.5, 4.0))
    elif kind == "wall":
        bake_q += [floor_q(), ceil_q()]
        hide_q += [floor_q(-e), ceil_q(CEIL + e), wall_q(hi[1] + .002, -.5, CEIL + .5)]   # back of a tile: never seen
        offs = [(-TILE, 0, 0), (TILE, 0, 0)]
    elif kind == "ceiling":
        offs = [(dx * TILE, dy * TILE, 0) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)]
        hide_q.append(ceil_q(hi[2] + .002))                                                # roof side: never seen
    offs_w = [tuple(M.to_3x3() @ Vector(o)) for o in offs]
    glass = [o for o in objs if any(B.is_glass(m) for m in o.data.materials)]
    opaque = [o for o in objs if o not in glass]
    offs_h = [tuple(M.to_3x3() @ (Vector(o) * (1 + e / TILE))) for o in offs]   # neighbours 1 mm apart for the test
    hidden = B.hidden_faces(objs, hide_q, offs_h, occluders=opaque)
    n_hid = sum(int(v.sum()) for v in hidden.values())
    t1 = time.time()
    shrunk = B.make_ao_uv(objs, PACK_MARGIN, hidden)
    B.log(f"   {root.name}: hidden test {t1 - t0:.1f}s, UV {time.time() - t1:.1f}s")
    t_o = B.joined_copy(opaque, f"ao tmp {root.name}", coll)
    t_g = B.joined_copy(glass, f"ao tmp {root.name} glass", coll) if glass else None
    if t_g:
        t_g.visible_shadow = False             # glass bakes, but never occludes (AO rays use shadow visibility)
    ctx = [B.quad(f"ao ctx {i}", q, coll) for i, q in enumerate(bake_q)]
    for i, off in enumerate(offs_w):
        n = bpy.data.objects.new(f"ao ctx neighbour {i}", t_o.data)
        n.matrix_world = Matrix.Translation(Vector(off)) @ t_o.matrix_world
        coll.objects.link(n)
        ctx.append(n)
    temps = [t_o] + ([t_g] if t_g else [])
    mpx = int(math.ceil(size * PACK_MARGIN)) + 1          # Cycles margin ≥ half the island gap
    # tile-end bevel faces (see SEAM_FIX): touch the tile edge and face along the tiling axis
    endp = None
    if root.name in SEAM_FIX:
        Mt = root.matrix_world.inverted() @ t_o.matrix_world
        R3 = Mt.to_3x3()
        co = [Mt @ v.co for v in t_o.data.vertices]
        axes = (0,) if kind == "wall" else (0, 1)
        endp = np.zeros(len(t_o.data.polygons), bool)
        for p in t_o.data.polygons:
            nl = (R3 @ p.normal).normalized()
            endp[p.index] = any(abs(nl[ax]) > .15 and any(abs(co[i][ax]) >= TILE / 2 - .0015 for i in p.vertices)
                                for ax in axes)
    neighbours = ctx[len(bake_q):]
    with B.bake_world(AO_DIST), B.only_render(temps + ctx):
        A = B.bake_ao(t_o, size, size, B.AO_UV, SAMPLES, mpx)
        G = B.bake_ao(t_g, size, size, B.AO_UV, SAMPLES, mpx) if t_g else None
    An = None
    if endp is not None and endp.any():
        with B.bake_world(AO_DIST), B.only_render([o for o in temps + ctx if o not in neighbours]):
            An = B.bake_ao(t_o, size, size, B.AO_UV, SAMPLES, mpx)
    lab = B.raster_uv([t_o], B.AO_UV, size, size).astype(np.int8)
    if t_g:
        lab[B.raster_uv([t_g], B.AO_UV, size, size) & (lab == 0)] = 2
    if An is not None:
        lab[B.raster_uv([t_o], B.AO_UV, size, size, endp)] = 4
    cover = float((lab > 0).mean())
    inside = lab > 0
    lab = B.grow_labels(lab, mpx - 1)
    ao = A if G is None else np.where(lab == 2, G, A)
    if An is not None:
        ao = np.where(lab == 4, An, ao)
        stats_end = int(endp.sum())
    else:
        stats_end = 0
    ao = np.clip(B.bleed(ao, lab > 0), 0, 1)
    vis = ao[inside]
    stats = dict(cover=round(cover, 3), p5=round(float(np.percentile(vis, 5)), 3),
                 p50=round(float(np.percentile(vis, 50)), 3), mean=round(float(vis.mean()), 3), tile_end_faces=stats_end)
    if G is not None:
        gv = G[B.raster_uv([t_g], B.AO_UV, size, size)]
        stats["glass_mean"] = round(float(gv.mean()), 3)
    img = B.save_grey_jpeg(ao, f"bake_ao_{tag(root.name)}", JPEG_Q)
    B.log(f"   {root.name}: AO map done at {time.time() - t0:.1f}s")
    gstat = None
    if ground:
        lo, hi = B.local_bounds(root, objs)
        x0, x1, y0, y1 = lo[0] - .03, hi[0] + .03, lo[1] - .2, hi[1]
        gp = B.ground_plane(root, x0, x1, y0, y1)
        ex, ey = x1 - x0, y1 - y0
        long_px = 512 if max(ex, ey) >= 1.5 else 256
        ppm = long_px / max(ex, ey)
        gw = long_px if ex >= ey else max(64, int(round(ex * ppm / 16)) * 16)
        gh = long_px if ey > ex else max(64, int(round(ey * ppm / 16)) * 16)
        with B.bake_world(GROUND_DIST), B.only_render(temps + [gp]):
            g = B.bake_ao(gp, gw, gh, "UVMap", SAMPLES, 2)
        occ = B.gauss_blur(1.0 - g, 1.5)
        X = x0 + (np.arange(gw) + .5) / gw * ex
        Y = y0 + (np.arange(gh) + .5) / gh * ey
        fade = B.smoothstep(0, FRONT_FADE, Y - y0)[:, None] * B.smoothstep(0, SIDE_FADE, np.minimum(X - x0, x1 - X))[None, :]
        alpha = np.clip(occ * GROUND_GAIN, 0, GROUND_MAX) * fade
        rgba = np.zeros((gh, gw, 4), np.float32)
        rgba[..., 3] = alpha
        gimg = B.save_rgba_png(rgba, f"bake_ao_ground_{tag(root.name)}")
        gp.data.materials.clear()
        gp.data.materials.append(B.ground_material(root.name, gimg))
        jf = min(gh - 1, int(.2 / ey * gh))           # first row under the module's front face
        gstat = dict(size=(gw, gh), extent=(round(ex, 3), round(ey, 3)), alpha_max=round(float(alpha.max()), 3),
                     alpha_at_front=round(float(alpha[jf, gw // 2]), 3),
                     alpha_10cm_out=round(float(alpha[max(0, int(.1 / ey * gh)), gw // 2]), 3))
    # cleanup temp geometry
    meshes = {o.data for o in temps + ctx}
    for o in temps + ctx:
        bpy.data.objects.remove(o)
    for me in meshes:
        if me.users == 0:
            bpy.data.meshes.remove(me)
    # per-module material copies
    copies = {}
    for o in objs:
        for m in o.data.materials:
            if m is not None and m.name not in copies:
                copies[m.name] = B.ao_copy(m, root.name, img)
    B.assign_copies(objs, copies)
    assert B.geo_sig(objs) == sig0, f"geometry / UV0 changed on {root.name}"
    B.log(f"MODULE {root.name} {kind} {size}px meshes={len(objs)} glass={len(glass)} mats={len(copies)} "
          f"hidden faces={n_hid} shrunk islands={shrunk} "
          f"ao={stats} ground={gstat} {time.time() - t0:.1f}s")
    return dict(node=root.name, size=size, ground=bool(ground), stats=stats, ground_stats=gstat, hidden=n_hid,
                mats=sorted(c.name for c in copies.values()))


def run_kit(kit, args):
    man_old = json.loads((B.WEB_OUT / f"{kit}.json").read_text(encoding="utf-8"))
    s = B.open_kit(kit)
    dev = B.setup_cycles(SAMPLES)
    B.log("device", dev)
    coll = bpy.data.collections.new("ao bake tmp")
    s.collection.children.link(coll)
    only = set(args["only"].split(",")) if "only" in args else None
    done = []
    for node, kind, size, d, ground in KITS[kit]:
        if only and node not in only:
            continue
        done.append(bake_module(bpy.data.objects[node], kind, size, d, ground, coll))
    bpy.data.collections.remove(coll)
    if "noexport" in args:
        B.log("noexport: nothing written to src/ or blend/")
        return
    nodes = {r["node"] for r in done}
    if only is None:
        assert nodes == {k[0] for k in KITS[kit]}
    man = B.export_kit(kit, man_old, nodes)
    bpy.context.preferences.filepaths.save_version = 0        # no <kit>_ao.blend1 next to it
    bpy.ops.wm.save_as_mainfile(filepath=str(B.BLEND_DIR / f"{kit}_ao.blend"), copy=True)
    B.log("saved", B.BLEND_DIR / f"{kit}_ao.blend")
    print("SUMMARY", json.dumps(dict(kit=kit, bytes=man["bytes"], modules=done), ensure_ascii=False), flush=True)


# ============================================================ check render

LIGHT = Vector((-.35, -.6, .72)).normalized()
AMB, DIF = .5, .6


def append_modules(kit, wanted):
    path = B.BLEND_DIR / f"{kit}_ao.blend"
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    by = {o.name: o for o in objs}
    out = {}
    for rn in wanted:
        r = by[rn]
        c = bpy.data.collections.new(f"src {rn}")
        bpy.context.scene.collection.children.link(c)
        for o in [r, *r.children_recursive]:
            c.objects.link(o)
        c.instance_offset = r.location.copy()
        out[rn] = c
    for o in objs:
        if o.users == 0:
            bpy.data.objects.remove(o)
    return out


def check_material(m, kvals):
    nt = m.node_tree
    if nt is None:
        return
    bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    outs = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"]
    if bs is None or not outs:
        return
    out = next((n for n in outs if n.is_active_output), outs[0])
    N, L = nt.nodes, nt.links
    bc = bs.inputs["Base Color"]
    if bc.is_linked:
        bc_src = bc.links[0].from_socket
    else:
        rgb = N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = bc.default_value
        bc_src = rgb.outputs[0]
    al = bs.inputs["Alpha"]
    al_src = al.links[0].from_socket if al.is_linked else None
    ao_src = None
    for n in N:
        if n.type == "GROUP" and n.node_tree and n.node_tree.name.startswith(B.GLTF_GROUP):
            occ = n.inputs.get("Occlusion")
            if occ is not None and occ.is_linked:
                ao_src = occ.links[0].from_socket
    k = N.new("ShaderNodeValue"); k.outputs[0].default_value = 1.0
    kvals.append(k)
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; dot.inputs[1].default_value = LIGHT
    L.new(geo.outputs["Normal"], dot.inputs[0])
    mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = 0.0
    L.new(dot.outputs["Value"], mx.inputs[0])
    sh = N.new("ShaderNodeMath"); sh.operation = "MULTIPLY_ADD"
    sh.inputs[1].default_value = DIF; sh.inputs[2].default_value = AMB
    L.new(mx.outputs[0], sh.inputs[0])
    tot = sh.outputs[0]
    if ao_src is not None:                              # aof = 1 + K·(ao − 1)
        sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 1.0
        L.new(ao_src, sub.inputs[0])
        mk = N.new("ShaderNodeMath"); mk.operation = "MULTIPLY_ADD"; mk.inputs[2].default_value = 1.0
        L.new(sub.outputs[0], mk.inputs[0]); L.new(k.outputs[0], mk.inputs[1])
        mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"
        L.new(tot, mt.inputs[0]); L.new(mk.outputs[0], mt.inputs[1])
        tot = mt.outputs[0]
    col = N.new("ShaderNodeVectorMath"); col.operation = "MULTIPLY"
    L.new(bc_src, col.inputs[0]); L.new(tot, col.inputs[1])
    em = N.new("ShaderNodeEmission")
    L.new(col.outputs[0], em.inputs["Color"])
    alpha = al_src
    if m.name.startswith("bake ground shadow"):
        ak = N.new("ShaderNodeMath"); ak.operation = "MULTIPLY"
        L.new(al_src, ak.inputs[0]); L.new(k.outputs[0], ak.inputs[1])
        alpha = ak.outputs[0]
    if alpha is not None or al.default_value < .999:
        tr = N.new("ShaderNodeBsdfTransparent")
        mix = N.new("ShaderNodeMixShader")
        if alpha is not None:
            L.new(alpha, mix.inputs[0])
        else:
            mix.inputs[0].default_value = al.default_value
        L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
        L.new(mix.outputs[0], out.inputs["Surface"])
    else:
        L.new(em.outputs[0], out.inputs["Surface"])


def place(c, loc, rotz=0.0):
    e = bpy.data.objects.new(f"inst {c.name}", None)
    e.instance_type = "COLLECTION"
    e.instance_collection = c
    e.location = loc
    e.rotation_euler = (0, 0, math.radians(rotz))
    bpy.context.scene.collection.objects.link(e)
    return e


def render_views(views, prefix, kvals, res):
    s = bpy.context.scene
    cam = s.camera
    files = []
    for name, loc, look, lens in views:
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        pair = []
        for kv in (0.0, 1.0):
            for k in kvals:
                k.outputs[0].default_value = kv
            s.render.resolution_x, s.render.resolution_y = res
            s.render.filepath = str(Path(prefix) / f"check_{name}_{'ao' if kv else 'noao'}.png")
            bpy.ops.render.render(write_still=True)
            pair.append(s.render.filepath)
        files.append(pair)
        B.log("rendered", name)
    return files


def compose(files, out_path, gap=6):
    rows = []
    for pair in files:
        ims = []
        for f in pair:
            im = bpy.data.images.load(f, check_existing=False)
            w, h = im.size
            px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
            ims.append(px.reshape(h, w, 4))
            bpy.data.images.remove(im)
        h, w = ims[0].shape[:2]
        sep = np.ones((h, gap, 4), np.float32)
        rows.append(np.concatenate([ims[0], sep, ims[1]], 1))
    W = rows[0].shape[1]
    hsep = np.ones((gap, W, 4), np.float32)
    stack = []
    for r in reversed(rows):                      # pixel row 0 = bottom
        stack += [r, hsep]
    arr = np.concatenate(stack[:-1], 0)
    H = arr.shape[0]
    img = bpy.data.images.new("bake_ao_check", W, H, alpha=False)
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = str(out_path)
    img.file_format = "PNG"
    img.save()
    B.log("CHECK", out_path, W, H)


def run_check(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    shop = append_modules("env_shop", ["ENV.room_wall", "ENV.room_wall_b", "ENV.room_floor", "ENV.room_ceiling",
                                       "ENV.shelf_wall", "ENV.counter", "ENV.glass_cabinet", "ENV.drawer_cabinet",
                                       "ENV.box_stack", "ENV.pegboard"])
    fix = append_modules("env_fixtures", ["FIX.wood_shelf", "FIX.vitrine", "FIX.flat_file", "FIX.type_cabinet",
                                          "FIX.swatch_wall"])
    surf = append_modules("env_surfaces", [f"SURF.wall_{n}" for n in ("green_planks", "white_brick", "mint_tile",
                                                                      "dark_wood", "grey_metal", "white_plaster",
                                                                      "tin")] + ["SURF.floor_boards"])
    allc = {**shop, **fix, **surf}
    for c in allc.values():
        bpy.context.view_layer.layer_collection.children[c.name].exclude = True
    kvals = []
    mats = {sl.material for c in allc.values() for o in c.all_objects if o.type == "MESH" for sl in o.material_slots
            if sl.material}
    for m in mats:
        check_material(m, kvals)
    # corridor: x −2…2, y 0…4, walls 2 tiles per side, end wall, floor + ceiling tiles
    for x in (-1, 1):
        for y in (-1, 1, 3):
            place(shop["ENV.room_floor"], (x, y, 0))
            place(shop["ENV.room_ceiling"], (x, y, 0))
    for y in (1, 3):
        place(shop["ENV.room_wall"], (-2, y, 0), 90)
        place(surf["SURF.wall_green_planks"], (2.05, y, 0), -90)
    for x in (-1, 1):
        place(shop["ENV.room_wall_b"], (x, 4, 0))
    place(shop["ENV.shelf_wall"], (-2 + .225, .95, 0), 90)
    place(fix["FIX.wood_shelf"], (2 - .225, 3.0, 0), -90)
    place(shop["ENV.counter"], (0, 4 - .40, 0))
    # lineup (well away from the corridor): every other floor fixture against a wall, wall-hung ones above
    LX, LY = 40.0, 0.0
    furn = [("ENV.glass_cabinet", .35, 1.6), ("ENV.drawer_cabinet", .29, .92), ("FIX.vitrine", .27, .95),
            ("FIX.flat_file", .43, 1.9), ("FIX.type_cabinet", .36, 1.9), ("ENV.box_stack", None, 1.2)]
    for i in range(6):
        for yy in (-1, 1, -3):
            place(surf["SURF.floor_boards"], (LX + 1 + 2 * i, LY + yy, 0))
        place(shop["ENV.room_wall"], (LX + 1 + 2 * i, LY + 2.0, 0))
    x = LX
    for nm, d, w in furn:
        place(allc[nm], (x + w / 2, LY + 2.0 - (d if d is not None else .6), 0))
        x += w + .25
    place(shop["ENV.pegboard"], (LX + 2.0, LY + 2.0 - .01, 1.45))
    place(fix["FIX.swatch_wall"], (LX + 6.0, LY + 2.0 - .06, 1.5))
    # wall seam rows: every SURF wall + both ENV walls as 2 tiles side by side, floor in front
    walls = [surf[f"SURF.wall_{n}"] for n in ("green_planks", "white_brick", "mint_tile", "dark_wood", "grey_metal",
                                              "white_plaster", "tin")] + [shop["ENV.room_wall"], shop["ENV.room_wall_b"]]
    for i, c in enumerate(walls):
        bx = 100.0 + i * 4.5
        off = .05 if c.name.startswith("src SURF") else 0.0
        for t in (-1, 1):
            place(c, (bx + t, 10.0 + off, 0))
            place(surf["SURF.floor_boards"], (bx + t, 9.0, 0))
            place(surf["SURF.floor_boards"], (bx + t, 7.0, 0))
    # render setup
    s.render.engine = "CYCLES"
    B.setup_cycles(48)
    s.cycles.samples = 48
    s.cycles.max_bounces = 0
    s.cycles.transparent_max_bounces = 24
    s.cycles.use_denoising = False
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    w = bpy.data.worlds.new("check world"); s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.02, .02, .025, 1)
    cd = bpy.data.cameras.new("check cam"); cd.clip_start = .02
    cam = bpy.data.objects.new("check cam", cd); s.collection.objects.link(cam); s.camera = cam
    out_dir = Path(args.get("out", str(B.PREV)))
    tmp_dir = Path(args.get("tmp", bpy.app.tempdir or str(B.PREV)))     # single renders (not kept in previews/)
    main = [("corridor", (.15, -1.7, 1.6), (0, 3.3, 1.05), 20),
            ("shelf_wall", (.25, -.25, 1.3), (-1.8, 1.2, .7), 26),
            ("wood_shelf_counter", (-.7, .7, 1.55), (1.45, 3.15, .8), 24),
            ("wall_seam", (-.75, 1.25, 1.05), (-2.0, 2.35, .55), 26)]
    files = render_views(main, tmp_dir, kvals, (800, 520))
    compose(files, out_dir / "bake_ao_check.png")
    if "extra" in args:
        ex = [("lineup", (LX + 4.9, LY - 5.2, 1.8), (LX + 4.9, LY + 1.4, .8), 22),
              ("seams_a", (104.5, 2.2, 1.8), (104.5, 10.0, 1.5), 18),
              ("seams_b", (118.0, 2.2, 1.8), (118.0, 10.0, 1.5), 18),
              ("seams_c", (131.5, 2.2, 1.8), (131.5, 10.0, 1.5), 18),
              ("ceiling", (0.0, 0.2, 1.5), (0.0, 2.6, 3.3), 18)]
        f2 = render_views(ex, tmp_dir, kvals, (1200, 640))
        compose(f2, tmp_dir / "bake_ao_check_extra.png")
        sv = [(f"seam_{i}", (100.0 + i * 4.5 + .35, 8.55, 1.0), (100.0 + i * 4.5, 10.0, .55), 30) for i in range(len(walls))]
        f3 = render_views(sv, tmp_dir, kvals, (700, 440))
        compose(f3, tmp_dir / "bake_ao_check_seams.png")


# ============================================================ verify

def run_verify(args):
    bk = Path(args["backup"]) if "backup" in args else None
    ok_all = True
    for kit, mods in KITS.items():
        js, binc, size = B.read_glb(B.WEB_OUT / f"{kit}.glb")
        nodes = js["nodes"]; meshes = js["meshes"]; mats = js["materials"]
        texs = js.get("textures", []); imgs = js.get("images", [])
        by = {n["name"]: i for i, n in enumerate(nodes)}
        targets = {m[0]: m for m in mods}
        problems = []

        def subtree(i):
            out = [i]
            for c in nodes[i].get("children", []):
                out += subtree(c)
            return out

        man_new = json.loads((B.WEB_OUT / f"{kit}.json").read_text(encoding="utf-8"))
        rows = []
        for v in man_new["variants"]:
            rn = v["node"]
            sub = subtree(by[rn])
            for ni in sub:
                n = nodes[ni]
                if "mesh" not in n:
                    continue
                is_ground = n["name"] == f"{rn}.ground"
                for p in meshes[n["mesh"]]["primitives"]:
                    mt = mats[p["material"]]
                    if rn in targets and not is_ground:
                        if "TEXCOORD_1" not in p["attributes"]:
                            problems.append(f"{n['name']}: no TEXCOORD_1")
                        if not mt["name"].endswith(f" ~ao {rn}"):
                            problems.append(f"{n['name']}: material {mt['name']}")
                        occ = mt.get("occlusionTexture")
                        if not occ or occ.get("texCoord") != 1:
                            problems.append(f"{n['name']}: occlusion {occ}")
                        else:
                            im = imgs[texs[occ["index"]]["source"]]
                            if im.get("mimeType") != "image/jpeg" or not im["name"].startswith("bake_ao_"):
                                problems.append(f"{n['name']}: occlusion image {im.get('name')} {im.get('mimeType')}")
                    elif is_ground:
                        if mt["name"] != f"bake ground shadow ~ao {rn}" or mt.get("alphaMode") != "BLEND":
                            problems.append(f"{n['name']}: ground material {mt['name']} {mt.get('alphaMode')}")
                        bt = mt["pbrMetallicRoughness"].get("baseColorTexture")
                        im = imgs[texs[bt["index"]]["source"]] if bt else {}
                        if im.get("mimeType") != "image/png":
                            problems.append(f"{n['name']}: ground image {im}")
            if rn in targets:
                want_ground = targets[rn][4]
                if (f"{rn}.ground" in by) != want_ground:
                    problems.append(f"{rn}: ground plane present={f'{rn}.ground' in by} expected={want_ground}")
                if want_ground and nodes[by[f"{rn}.ground"]].get("translation"):
                    problems.append(f"{rn}.ground has a node offset")
            rows.append(rn)
        line = [f"VERIFY {kit}: {size} bytes, {len(nodes)} nodes, {len(mats)} materials, {len(imgs)} images"]
        if bk:
            ojs, obin, osize = B.read_glb(bk / f"{kit}.glb")
            onodes = {n["name"]: n for n in ojs["nodes"]}
            nn = {n["name"]: n for n in nodes}
            for name, on in onodes.items():
                if name not in nn:
                    problems.append(f"node {name} missing")
                    continue
                for kf in ("translation", "rotation", "scale", "children"):
                    if kf == "children":
                        a = sorted(ojs["nodes"][c]["name"] for c in on.get("children", []))
                        b = sorted(nodes[c]["name"] for c in nn[name].get("children", []))
                        b = [x for x in b if not x.endswith(".ground")]
                        if a != b:
                            problems.append(f"node {name} children changed")
                    elif on.get(kf) != nn[name].get(kf):
                        problems.append(f"node {name} {kf} changed")
            extra = sorted(set(nn) - set(onodes))
            if any(not x.endswith(".ground") for x in extra):
                problems.append(f"unexpected new nodes {extra}")

            # non-target modules: identical material names per mesh node
            def mats_of(j, root):
                ii = {n["name"]: k for k, n in enumerate(j["nodes"])}
                out = []

                def walk(k):
                    n = j["nodes"][k]
                    if "mesh" in n:
                        out.append((n["name"], tuple(j["materials"][p["material"]]["name"]
                                                     for p in j["meshes"][n["mesh"]]["primitives"])))
                    for c in n.get("children", []):
                        walk(c)
                walk(ii[root])
                return sorted(out)
            for rn in rows:
                if rn not in targets and mats_of(ojs, rn) != mats_of(js, rn):
                    problems.append(f"non-target {rn} materials changed")
            # all old images still byte-identical
            def img_hash(j, b):
                o = {}
                for im in j.get("images", []):
                    bv = j["bufferViews"][im["bufferView"]]
                    o[im["name"]] = hashlib.md5(b[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]).hexdigest()
                return o
            # every "~ao" copy = its original material (factors, modes, same images behind every texture) + occlusion
            def norm_mat(j, m):
                def res(x):
                    if isinstance(x, dict):
                        out = {}
                        for kk, vv in x.items():
                            if kk == "index" and isinstance(vv, int):
                                t = j["textures"][vv]
                                out["image"] = j["images"][t["source"]]["name"]
                                out["sampler"] = j["samplers"][t["sampler"]] if "sampler" in t else None
                            else:
                                out[kk] = res(vv)
                        return out
                    return x
                mm = res(dict(m))
                mm.pop("name", None)
                mm.pop("occlusionTexture", None)
                return mm
            omats = {m["name"]: m for m in ojs["materials"]}
            n_cmp = 0
            for m in mats:
                if " ~ao " in m["name"] and not m["name"].startswith("bake ground shadow"):
                    src = m["name"].split(" ~ao ")[0]
                    if src not in omats or norm_mat(js, m) != norm_mat(ojs, omats[src]):
                        problems.append(f"material {m['name']} differs from {src}")
                    n_cmp += 1
            line.append(f"{n_cmp} '~ao' material copies identical to their originals apart from occlusionTexture")
            oh, nh = img_hash(ojs, obin), img_hash(js, binc)
            changed = [k for k in oh if nh.get(k) != oh[k]]
            new_imgs = sorted(set(nh) - set(oh))
            if changed:
                problems.append(f"old images changed: {changed}")
            if any(not k.startswith("bake_ao_") for k in new_imgs):
                problems.append(f"unexpected new images {new_imgs}")
            ao_bytes = sum(js["bufferViews"][im["bufferView"]]["byteLength"] for im in imgs if im["name"].startswith("bake_ao_"))
            # manifest diff
            man_old = json.loads((bk / f"{kit}.json").read_text(encoding="utf-8"))
            a, b = json.loads(json.dumps(man_old)), json.loads(json.dumps(man_new))
            a.pop("bytes"); b.pop("bytes")
            aos = []
            for v in b["variants"]:
                if v.pop("ao", None) is True:
                    aos.append(v["node"])
            if a != b:
                problems.append("manifest differs beyond bytes/ao")
            if sorted(aos) != sorted(targets):
                problems.append(f"ao flags {aos}")
            if man_new["bytes"] != size:
                problems.append("manifest bytes != glb size")
            grow = size - osize
            if grow > BUDGET[kit]:
                problems.append(f"size growth {grow} over budget {BUDGET[kit]}")
            line.append(f"old {osize} -> new {size} (+{grow}, budget +{int(BUDGET[kit])}); "
                        f"{len(new_imgs)} new images ({ao_bytes} B), {len(oh) - len(changed)}/{len(oh)} old images identical; "
                        f"manifest diff only bytes+ao: {a == b}; ao on {len(aos)} variants")
        line.append("OK" if not problems else f"PROBLEMS {problems}")
        ok_all &= not problems
        print("\n   ".join(line), flush=True)
    print("VERIFY_ALL", "OK" if ok_all else "FAILED", flush=True)


if __name__ == "__main__":
    a = B.argv()
    if "check" in a:
        run_check(a)
    elif "verify" in a:
        run_verify(a)
    else:
        run_kit(a["kit"], a)
