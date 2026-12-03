"""env_fixtures — 가게별 진열 가구 키트 (FIX.*): 짙은 나무 선반, 세로 유리 진열장, 도면 서랍장, 활자 케이스 캐비닛, 페인트 색 견본대.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/env_fixtures.py            (렌더 생략: 끝에 `-- --no-render`)

계약 (THEMES.md › env_fixtures, CONTRACT.md):
- 원점 = 바닥 중앙 (z=0, 깊이 가운데). 정면 -Y. 벽에 붙는 모듈은 뒷면이 +Y 끝.
- 진열면 높이(런타임과 약속):
    FIX.wood_shelf    선반 윗면 0.35 / 0.75 / 1.15 / 1.55 / 1.95 (깊이 0.42)
    FIX.vitrine       유리 선반 윗면 0.45 / 0.85 / 1.25 / 1.65
    FIX.flat_file     윗면 0.95
    FIX.type_cabinet  앞 작업면 1.05 (y -0.35…0.05, 깊이 0.4), 뒤 0.3 m 에 경사 활자 케이스 (1.05 → 1.45)
    FIX.swatch_wall   벽에 z 0.95 로 단다 (판 아래 가장자리 = 원점)
- 재질 이름(런타임이 이름으로 색을 바꾼다): fix shelf wood, fix vitrine glass, fix vitrine wood,
  fix flatfile paint, fix type oak, fix swatch board. 작은 부품은 `fix ` 접두사.
- 글자 없음: 라벨 카드는 비어 있고, 색 견본에도 이름이 없다.
"""
import sys, math, colorsys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
import market_core as m
import env_common as E

KIT = "env_fixtures"
NO_RENDER = "--no-render" in sys.argv
m.reset()
bpy.context.scene.render.fps = 30


# ---------------------------------------------------------------- local helpers (this kit only)

JR = np.random.default_rng(99)


def jit(o):
    """Random UV offset so same-sized parts don't show the identical patch of texture."""
    if o.type == "MESH" and o.data.uv_layers:
        lay = o.data.uv_layers.active.data
        a = np.empty(len(lay) * 2, dtype=np.float32)
        lay.foreach_get("uv", a)
        a[0::2] += JR.random()
        a[1::2] += JR.random()
        lay.foreach_set("uv", a)
    return o


def blk(name, lo, hi, mat_, parent, bev=.003, uv=.8):
    """Axis-aligned box lo→hi (horizontal grain: texture U runs along X)."""
    return jit(E.blk(name, lo, hi, mat_, parent, bev=bev, uv=uv))


def vboard(name, lo, hi, mat_, parent, bev=.003, uv=.8):
    """Axis-aligned box lo→hi whose texture U (wood grain) runs along Z (stiles, posts, gables, back planks)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    if dx >= dy:
        o = E.board(name, (cx, cy, z0), (cx, cy, z1), dx, dy, (0, -1, 0), mat_, parent, bev=bev, uv=uv)
    else:
        o = E.board(name, (cx, cy, z0), (cx, cy, z1), dy, dx, (1, 0, 0), mat_, parent, bev=bev, uv=uv)
    return jit(o)


def cyl(name, loc, radius, depth, mat_, parent, axis="Z", verts=10, bev=0.0, uv=.1):
    return jit(m.cyl(name, loc, radius, depth, mat_, parent, axis=axis, verts=verts, bev=bev, uv=uv))


def tblk(name, lo, hi, mat_, parent, T, bev=0.0, uv=.5):
    """Box built in a local frame (lo/hi local), then placed with matrix T (used for the sloped type case)."""
    o = jit(E.blk(name, lo, hi, mat_, None, bev=bev, uv=uv))
    mw = T @ o.matrix_world
    o.matrix_world = mw
    o.parent = parent
    o.matrix_world = mw
    return o


def prism_x(name, pts_yz, x0, x1, mat_, parent, bev=.003, uv=.8):
    """Extrude a convex (y, z) polygon along X from x0 to x1 (triangular cheeks)."""
    n = len(pts_yz)
    verts = [(x0, y, z) for y, z in pts_yz] + [(x1, y, z) for y, z in pts_yz]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    o = E.mesh(name, verts, faces, mat_, parent, uv=uv)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    m.bevel(o, bev, 1)
    return jit(o)


def bin_pull(name, cx, y0, zc, L, R, mat_, parent, segs=6):
    """Brass cup ('bin') pull on a face at y=y0 facing -Y: hood arcs out from the plate and opens downward."""
    phis = np.linspace(0, math.radians(150), segs + 1)
    prof = [(y0 - R * math.sin(p), zc + R * math.cos(p)) for p in phis]
    n = segs + 1
    verts, faces = [], []
    for x in (cx - L / 2, cx + L / 2):
        verts += [(x, y, z) for (y, z) in prof]
    faces += [(i, n + i, n + i + 1, i + 1) for i in range(segs)]
    hood = len(faces)
    zb = prof[-1][1]
    for k, x in enumerate((cx - L / 2, cx + L / 2)):      # closed side cheeks (own verts → flat shading)
        b = len(verts)
        verts += [(x, y, z) for (y, z) in prof] + [(x, y0, zb)]
        ring = list(range(b, b + n + 1))
        faces.append(tuple(ring if k else ring[::-1]))
    o = E.mesh(name, verts, faces, mat_, parent, smooth=False, uv=.08)
    for i, p in enumerate(o.data.polygons):
        p.use_smooth = i < hood
    return jit(o)


def amat(name, alb, rough, h=None, normal=.6, alpha=None, metal=None):
    """Material with an exact name from generated arrays (albedo JPEG, or PNG RGBA when alpha is given → glTF BLEND)."""
    tag = name.replace(" ", "_")
    mm = bpy.data.materials.new(name)
    mm.use_nodes = True
    nt = mm.node_tree
    bs = nt.nodes.get("Principled BSDF")
    alb = np.clip(alb, 0, 1)
    ia = nt.nodes.new("ShaderNodeTexImage")
    if alpha is None:
        ia.image = m._save(f"{tag}_albedo", alb)
    else:
        ia.image = E._save_rgba(f"{tag}_albedo", np.concatenate([alb, np.clip(alpha, 0, 1)[..., None]], -1))
        nt.links.new(ia.outputs["Alpha"], bs.inputs["Alpha"])
        try:
            mm.surface_render_method = "BLENDED"
        except Exception:
            mm.blend_method = "BLEND"
    nt.links.new(ia.outputs["Color"], bs.inputs["Base Color"])
    rq = np.clip(rough, .03, 1)
    if rq.shape[0] > 256:
        rq = rq[::2, ::2]
    ir = nt.nodes.new("ShaderNodeTexImage")
    ir.image = m._save(f"{tag}_rough", rq, True)
    nt.links.new(ir.outputs["Color"], bs.inputs["Roughness"])
    if metal is not None:
        mq = np.clip(metal, 0, 1)
        if mq.shape[0] > 256:
            mq = mq[::2, ::2]
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = m._save(f"{tag}_metal", mq, True)
        nt.links.new(im.outputs["Color"], bs.inputs["Metallic"])
    if h is not None and normal:
        inn = nt.nodes.new("ShaderNodeTexImage")
        inn.image = m._save(f"{tag}_normal", m._normal_from_height(h, normal), True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(inn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    mm.diffuse_color = (*np.clip(alb.reshape(-1, 3).mean(0), 0, 1), 1)
    return mm


def fmat(name, kind, color=None, size=512, seed=1, metallic=0.0, normal=.6, rough_scale=1.0):
    """market_core.pbr with an exact `fix …` name; maps re-saved as JPEG (env_common convention)."""
    mm = m.pbr(name, kind, color=color, metallic=metallic, seed=seed, size=size, normal=normal, rough_scale=rough_scale)
    E._jpeg_all(mm)
    return mm


def blur(a, k=3, it=2):
    for _ in range(it):
        acc = np.zeros_like(a)
        for d in range(-k, k + 1):
            acc += np.roll(a, d, 0)
        a = acc / (2 * k + 1)
        acc = np.zeros_like(a)
        for d in range(-k, k + 1):
            acc += np.roll(a, d, 1)
        a = acc / (2 * k + 1)
    return a


# ---------------------------------------------------------------- materials

def scratches_short(n, rng, count=120, maxlen=36):
    """Short fine scuffs (market_core._scratches draws lines up to n/4 long — too long for furniture up close)."""
    img = np.zeros((n, n))
    for _ in range(count):
        x, y = rng.random() * n, rng.random() * n
        ang = rng.random() * math.pi
        ln = rng.uniform(5, maxlen)
        t = np.linspace(0, 1, int(ln) + 1)
        px = (x + math.cos(ang) * ln * t).astype(int) % n
        py = (y + math.sin(ang) * ln * t).astype(int) % n
        img[py, px] = np.maximum(img[py, px], rng.uniform(.35, 1))
    return img


def varnish_wood(name, color, seed, n=1024, normal=.35):
    """Varnished hardwood: long soft figure, faint pores, rubbed (lighter, duller) varnish, short light scuffs."""
    rng = np.random.default_rng(seed)
    grain = m.fbm(n, 3, rng, 5, sx=.08, sy=6)
    fine = m.fbm(n, 48, rng, 2, sx=.04, sy=3)
    fig = np.sin(grain * 11 + m.fbm(n, 3, rng, 3) * 3) * .5 + .5
    tone = m.fbm(n, 2, rng, 3)
    alb = m._col(color) * (.84 + .2 * fig[..., None]) * (.95 + .07 * fine[..., None]) * (.9 + .16 * tone[..., None])
    wear = m._smooth(m.fbm(n, 5, rng, 5), .62, .78)
    alb = m._mix(alb, alb * 1.08 + .022, wear * .35)                  # rubbed varnish: duller, a touch greyer
    sc = scratches_short(n, rng, 160, 36)
    alb = m._mix(alb, alb * 1.3 + .015, sc * .3)
    rough = .30 + .22 * wear + .18 * sc + .06 * fine
    h = fig * .03 + fine * .1 - sc * .1
    return amat(name, alb, rough, h, normal=normal)


def glass_mat(name, seed, n=512, tint=(.86, .93, .91), base_alpha=.045):
    """Clear, faintly green glass: low alpha, low roughness; faint smudges / dust raise alpha & roughness a little."""
    rng = np.random.default_rng(seed)
    smudge = m._smooth(m.fbm(n, 4, rng, 5), .55, .85)
    prints = m._smooth(m.fbm(n, 14, rng, 3), .68, .76) * m._smooth(m.fbm(n, 2, rng, 3), .5, .7)
    dust = m._smooth(m.fbm(n, 60, rng, 2), .72, .8) * .5
    d = np.clip(smudge * .35 + prints * .3 + dust * .25, 0, 1)
    alb = np.ones((n, n, 3)) * np.array(tint)
    alb = alb * (1 - d[..., None] * .1) + np.array((.60, .58, .52)) * d[..., None] * .1
    alpha = base_alpha + .09 * d
    wav = m.fbm(n, 2, rng, 3) * .4                       # old drawn glass: faint waviness in reflections
    return amat(name, alb, .03 + .25 * d, wav, normal=.12, alpha=alpha)


def paint_mat(name, color, seed, n=1024):
    """Indoor stove-enamelled steel: faint orange peel, a few small chips (clustered) to bare steel, scuffs, ink
    smudges, light grime."""
    rng = np.random.default_rng(seed)
    peel = m.fbm(n, 110, rng, 2)
    cloud = m.fbm(n, 5, rng, 4)
    small = m.fbm(n, 48, rng, 4)
    zone = m._smooth(m.fbm(n, 3, rng, 3), .52, .68)
    chip = m._smooth(small, .70, .715) * zone
    halo = np.clip(m._smooth(small, .665, .70) * zone - chip, 0, 1)
    sc = scratches_short(n, rng, 140, 30)
    grime = m._smooth(m.fbm(n, 3, rng, 5), .5, .85)
    ink = m._smooth(m.fbm(n, 9, rng, 5), .76, .81)
    paint = m._col(color) * (.94 + .08 * cloud[..., None])
    steel = m._col((.24, .24, .25)) * (.8 + .4 * m.fbm(n, 30, rng, 2)[..., None])
    alb = m._mix(paint, paint * .8, halo * .45)
    alb = m._mix(alb, steel, chip)
    alb = m._mix(alb, m._col((.72, .72, .70)), sc * .35)
    alb *= (1 - .1 * grime[..., None])
    alb = m._mix(alb, m._col((.06, .06, .08)), ink * .3)
    print("paint chip coverage", round(float(chip.mean()), 4), flush=True)
    rough = .34 + .12 * grime + .3 * chip + .12 * sc + .08 * ink
    h = peel * .08 - chip * .5 - sc * .12
    return amat(name, alb, rough, h, normal=.4)


def oak_mat(name, seed, n=1024, color=(.35, .23, .12)):
    """Old oak: calm figure, open pores, ray flecks, varnish rubbed through, ink stains, short scuffs."""
    rng = np.random.default_rng(seed)
    grain = m.fbm(n, 4, rng, 5, sx=.08, sy=6)
    fig = np.sin(grain * 9 + m.fbm(n, 3, rng, 3) * 3) * .5 + .5
    pores = m._smooth(m.fbm(n, 70, rng, 2, sx=.03, sy=3), .58, .72)
    rays = m._smooth(m.fbm(n, 24, rng, 3, sx=.35, sy=1.6), .74, .84)
    alb = m._col(color) * (.86 + .14 * fig[..., None]) * (1 - .16 * pores[..., None])
    alb = m._mix(alb, alb * 1.18 + m._col((.03, .02, .005)), rays * .4)
    alb *= (.92 + .14 * m.fbm(n, 2, rng, 3)[..., None])
    wear = m._smooth(m.fbm(n, 4, rng, 5), .62, .78)
    alb = m._mix(alb, alb * 1.08 + .022, wear * .35)
    ink = m._smooth(m.fbm(n, 6, rng, 5), .75, .81)
    alb = m._mix(alb, m._col((.04, .035, .035)), ink * .35)
    sc = scratches_short(n, rng, 160, 36)
    alb = m._mix(alb, alb * 1.3, sc * .3)
    rough = .40 + .25 * wear + .1 * pores + .12 * sc - .1 * ink
    h = fig * .02 - pores * .15 + rays * .04 - sc * .08
    return amat(name, alb, rough, h, normal=.3)


def white_paint(name, seed, n=512, color=(.90, .89, .86)):
    """Clean white painted wood (display frame): faint brush streaks, light dirt, a few scuffs."""
    rng = np.random.default_rng(seed)
    brush = m.fbm(n, 30, rng, 3, sx=.15, sy=3)
    cloud = m.fbm(n, 4, rng, 4)
    dirt = m._smooth(m.fbm(n, 3, rng, 5), .6, .85)
    sc = scratches_short(n, rng, 40, 24)
    alb = m._col(color) * (.97 + .04 * cloud[..., None]) * (1 - .08 * dirt[..., None])
    alb = m._mix(alb, alb * .85, sc * .3)
    return amat(name, alb, .42 + .08 * brush + .1 * dirt, brush * .2 - sc * .1, normal=.2)


def card_mat(name, seed, n=256, color=(.90, .87, .79)):
    """Blank label card stock: fibres, slight uneven yellowing (no text)."""
    rng = np.random.default_rng(seed)
    fib = m.fbm(n, 40, rng, 3, sx=4, sy=.5)
    tone = m.fbm(n, 3, rng, 3)
    alb = m._col(color) * (.95 + .06 * fib[..., None]) * (.94 + .08 * tone[..., None])
    return amat(name, alb, .85 + .05 * fib, fib * .1, normal=.15)


M = {}
M["shelf"] = varnish_wood("fix shelf wood", (.25, .14, .075), 601)
M["vit_wood"] = varnish_wood("fix vitrine wood", (.33, .165, .085), 611, n=512)
M["glass"] = glass_mat("fix vitrine glass", 612)
M["flat"] = paint_mat("fix flatfile paint", (.47, .53, .50), 621)
M["oak"] = oak_mat("fix type oak", 631)
M["frame"] = white_paint("fix swatch frame", 641)
M["brass"] = fmat("fix brass", "brass_old", None, 256, 651, metallic=.9, normal=.08)
M["nickel"] = fmat("fix nickel", "chrome", (.70, .70, .68), 256, 652, metallic=1.0, normal=.1)
M["card"] = card_mat("fix label card", 653)
M["felt"] = fmat("fix felt", "fabric", (.07, .15, .10), 256, 654, normal=.3)
M["shadow"] = m.flat("fix shadow", (.015, .013, .012), 0, .95)
M["black"] = m.flat("fix plinth black", (.035, .032, .03), 0, .6)


# ---------------------------------------------------------------- FIX.wood_shelf  2.0 × 0.45 × 2.2

SHELF_Z = (.35, .75, 1.15, 1.55, 1.95)


def wood_shelf():
    """Dark varnished solid-wood open shelf: gables + face frame, edge-banded shelves (two glued planks each),
    tongue-and-groove plank back, cornice, recessed kick, brass price-tag holders with blank cards."""
    rng = np.random.default_rng(10)
    r = m.empty("FIX.wood_shelf")
    W, D, H = 2.0, .45, 2.2
    X, yF, yB = W / 2, -D / 2, D / 2
    wd = M["shelf"]
    t = .024                          # gable thickness
    xi = X - t                        # gable inner face (0.976)
    xs = X - .045                     # face-frame stile inner edge (0.955)
    yS, yS2 = yF + .01, yF + .03      # face frame front / back (-0.215 / -0.195)
    top0 = H - .03                    # underside of the top board (2.17)
    for s in (-1, 1):
        vboard("gable", (min(s * X, s * xi), yS2, 0), (max(s * X, s * xi), yB, top0), wd, r, bev=.003)
        vboard("stile", (min(s * X, s * xs), yS, 0), (max(s * X, s * xs), yS2, top0), wd, r, bev=.004)
    blk("top", (-X, yF, top0), (X, yB, H), wd, r, bev=.006)
    blk("crown", (-X, yF, top0 - .035), (X, yS, top0), wd, r, bev=.004)
    blk("frieze", (-xs, yS, top0 - .10), (xs, yS2, top0), wd, r, bev=.003)
    blk("kick", (-xs, yS2 + .012, 0), (xs, yS2 + .03, .075), wd, r, bev=.002)
    blk("bottom rail", (-xs, yS, .075), (xs, yS2, .125), wd, r, bev=.003)
    blk("bottom board", (-xi, yS2, .10), (xi, yB - .02, .125), wd, r, bev=.002)
    for i, z in enumerate(SHELF_Z):
        ymid = yS2 + .2
        for (y0, y1) in ((yS2, ymid), (ymid, yB - .02)):          # 0.42 deep incl. nosing; tops exactly at z
            blk("shelf plank", (-xi, y0, z - .022), (xi, y1, z), wd, r, bev=.0015)
        blk("shelf nosing", (-xs, yS, z - .05), (xs, yS2, z), wd, r, bev=.003)
        for s in (-1, 1):
            blk("cleat", (min(s * xi, s * (xi - .016)), yS2 + .01, z - .05),
                (max(s * xi, s * (xi - .016)), yB - .035, z - .022), wd, r, bev=.002)
        m.empty(f"FIX.wood_shelf.slot_{i}", (0, -.005, z), r)
    nb = 16
    pw = 2 * xi / nb
    for k in range(nb):
        x0 = -xi + k * pw
        vboard("back plank", (x0, yB - .02, .10), (x0 + pw, yB - .008, top0), wd, r, bev=.0025)
    for zc in (.32, 1.13, 2.0):
        blk("back batten", (-xi, yB - .008, zc - .04), (xi, yB, zc + .04), wd, r, bev=.003)
    # brass price-tag holders on the nosings (blank cards)
    for z in SHELF_Z:
        for x in rng.choice([-.72, -.36, 0.0, .36, .72], size=int(rng.integers(1, 4)), replace=False):
            x = float(x) + rng.uniform(-.06, .06)
            blk("tag holder", (x - .035, yS - .0025, z - .043), (x + .035, yS, z - .007), M["brass"], r, bev=.001, uv=.1)
            blk("tag lip", (x - .035, yS - .006, z - .043), (x + .035, yS - .0025, z - .039), M["brass"], r, bev=.001,
                uv=.1)
            blk("tag card", (x - .03, yS - .0032, z - .039), (x + .03, yS - .0025, z - .013), M["card"], r, bev=0, uv=.1)
    return r


# ---------------------------------------------------------------- FIX.vitrine  0.95 × 0.5 × 1.95

VIT_Z = (.45, .85, 1.25, 1.65)


def vitrine():
    """Tall glass display case: panelled 0.3 m wooden base, corner posts, glazed sides, glazed door with brass
    hinges/lock/knob, plank back, stepped cornice, 4 glass shelves on brass pins, felt deck."""
    r = m.empty("FIX.vitrine")
    W, D, H = .95, .5, 1.95
    X, Y = W / 2, D / 2
    vw, g = M["vit_wood"], M["glass"]
    # base 0 … 0.30
    blk("toe kick", (-X + .03, -Y + .03, 0), (X - .03, Y - .03, .06), M["black"], r, bev=.002)
    blk("base carcass", (-X + .01, -Y + .01, .06), (X - .01, Y - .01, .28), vw, r, bev=.004)
    blk("base panel", (-X + .055, -Y + .004, .09), (X - .055, -Y + .01, .25), vw, r, bev=.004)
    blk("base field", (-X + .085, -Y + .001, .115), (X - .085, -Y + .004, .225), vw, r, bev=.003)
    for s in (-1, 1):
        vboard("base side panel", (min(s * (X - .01), s * (X - .004)), -Y + .055, .09),
               (max(s * (X - .01), s * (X - .004)), Y - .055, .25), vw, r, bev=.003)
    blk("base cap", (-X, -Y, .28), (X, Y, .30), vw, r, bev=.006)
    blk("deck felt", (-X + .03, -Y + .03, .30), (X - .03, Y - .03, .303), M["felt"], r, bev=0, uv=.12)
    m.empty("FIX.vitrine.slot_deck", (0, 0, .303), r)
    # frame
    pi, po = .43, .465                  # post inner / outer |x|
    qi, qo = Y - .045, Y - .01          # post inner / outer |y| (0.205 / 0.24)
    for sx in (-1, 1):
        for sy in (-1, 1):
            vboard("post", (min(sx * pi, sx * po), min(sy * qi, sy * qo), .30),
                   (max(sx * pi, sx * po), max(sy * qi, sy * qo), 1.86), vw, r, bev=.004)
    for z0, z1 in ((.30, .34), (1.82, 1.86)):
        for sx in (-1, 1):
            blk("side rail", (min(sx * pi, sx * po), -qi, z0), (max(sx * pi, sx * po), qi, z1), vw, r, bev=.003)
        blk("back rail", (-pi, qi, z0), (pi, qo, z1), vw, r, bev=.003)
    # side glass (sits in grooves: overlaps posts / rails by 5 mm)
    for sx in (-1, 1):
        blk("side glass", (sx * .4475 - .002, -qi - .005, .335), (sx * .4475 + .002, qi + .005, 1.825), g, r, bev=0,
            uv=1.0)
    # plank back
    nb = 6
    pw = 2 * pi / nb
    for k in range(nb):
        x0 = -pi + k * pw
        vboard("back plank", (x0, qi + .01, .34), (x0 + pw, qi + .023, 1.82), vw, r, bev=.002)
    # glazed door (front flush with the posts)
    dy0, dy1 = -qo, -qo + .022
    dx = pi - .002
    dz0, dz1 = .302, 1.858
    st = .04
    for s in (-1, 1):
        vboard("door stile", (min(s * dx, s * (dx - st)), dy0, dz0), (max(s * dx, s * (dx - st)), dy1, dz1), vw, r,
               bev=.003)
    blk("door rail", (-dx + st, dy0, dz0), (dx - st, dy1, dz0 + .065), vw, r, bev=.003)
    blk("door rail", (-dx + st, dy0, dz1 - .06), (dx - st, dy1, dz1), vw, r, bev=.003)
    blk("door glass", (-dx + st - .006, dy0 + .009, dz0 + .059), (dx - st + .006, dy0 + .013, dz1 - .054), g, r, bev=0,
        uv=1.0)
    for z in (.42, 1.74):                                    # barrel hinges in the post/door gap
        cyl("hinge", (-(pi - .001), -qo - .005, z), .005, .07, M["brass"], r, verts=10, bev=.0015)
        for zz in (z - .035, z + .035):
            cyl("hinge cap", (-(pi - .001), -qo - .005, zz), .0035, .004, M["brass"], r, verts=8)
    kx = dx - st / 2
    blk("lock plate", (kx - .008, -qo - .0025, .99), (kx + .008, -qo, 1.07), M["brass"], r, bev=.001, uv=.1)
    blk("keyhole", (kx - .0015, -qo - .003, 1.012), (kx + .0015, -qo - .0025, 1.03), M["shadow"], r, bev=0)
    cyl("knob stem", (kx, -qo - .0045, 1.11), .0035, .009, M["brass"], r, axis="Y", verts=8)
    cyl("knob", (kx, -qo - .0065, 1.11), .011, .007, M["brass"], r, axis="Y", verts=14, bev=.003)
    # top
    blk("top board", (-X + .01, -Y + .01, 1.86), (X - .01, Y - .01, 1.885), vw, r, bev=.004)
    blk("cornice", (-X + .004, -Y + .004, 1.885), (X - .004, Y - .004, 1.915), vw, r, bev=.006)
    blk("cornice cap", (-X, -Y, 1.915), (X, Y, H), vw, r, bev=.008)
    # glass shelves on brass pins (tops exactly at VIT_Z)
    for i, z in enumerate(VIT_Z):
        blk("glass shelf", (-.445, -.203, z - .006), (.445, .203, z), g, r, bev=0, uv=1.0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl("shelf pin", (sx * .437, sy * (qi - .007), z - .006 - .0035), .0035, .014, M["brass"], r,
                    axis="Y", verts=8)
        m.empty(f"FIX.vitrine.slot_{i}", (0, 0, z), r)
    return r


# ---------------------------------------------------------------- FIX.flat_file  1.9 × 0.85 × 0.95

def flat_file():
    """Steel plan chest: two stacked 3-drawer units on a plinth, 2 columns × 6 shallow drawers with nickel D-pulls and
    card holders (blank cards), side lifting handles, rolled-edge top (top z = 0.95)."""
    rng = np.random.default_rng(30)
    r = m.empty("FIX.flat_file")
    W, D, H = 1.9, .85, .95
    X, Y = W / 2, D / 2
    pm = M["flat"]
    xs = X - .015                        # carcass side outer face (side handles reach x = ±0.95)
    yf = -Y + .033                       # carcass front face (-0.392); pulls reach y = -0.425
    tk = .018
    blk("plinth", (-xs + .025, yf + .03, 0), (xs - .025, Y - .03, .075), M["black"], r, bev=.003)
    blk("top", (-X, -Y + .02, .92), (X, Y, H), pm, r, bev=.008, uv=.6)
    blk("unit seam", (-xs + .004, yf + .004, .494), (xs - .004, Y - .01, .501), M["shadow"], r, bev=0)
    m.empty("FIX.flat_file.slot_top", (0, 0, H), r)
    extreme, pmax = (1, 0, 1), .0055     # this drawer sits 5.5 mm proud → its pulls define the front bound
    for u, (z0, z1) in enumerate(((.075, .495), (.50, .92))):
        for s in (-1, 1):
            blk("side", (min(s * xs, s * (xs - tk)), yf, z0), (max(s * xs, s * (xs - tk)), Y - .005, z1), pm, r,
                bev=.004, uv=.6)
        blk("back", (-xs + tk, Y - .02, z0), (xs - tk, Y - .005, z1), pm, r, bev=.002, uv=.6)
        blk("rail", (-xs + tk, yf, z0), (xs - tk, yf + .02, z0 + .014), pm, r, bev=.003, uv=.6)
        blk("rail", (-xs + tk, yf, z1 - .014), (xs - tk, yf + .02, z1), pm, r, bev=.003, uv=.6)
        blk("mullion", (-.012, yf, z0 + .014), (.012, yf + .02, z1 - .014), pm, r, bev=.003, uv=.6)
        blk("interior", (-xs + tk, yf + .02, z0 + .014), (xs - tk, yf + .03, z1 - .014), M["shadow"], r, bev=0)
        zz0, zz1 = z0 + .014, z1 - .014
        rh = (zz1 - zz0) / 3
        for c, (cx0, cx1) in enumerate(((-xs + tk + .003, -.015), (.015, xs - tk - .003))):
            cx = (cx0 + cx1) / 2
            for k in range(3):
                zb, zt = zz0 + k * rh + .0015, zz0 + (k + 1) * rh - .0015
                p = pmax if (u, c, k) == extreme else float(rng.choice([0, 0, 0, .001, .002, .003]))
                yfr = yf - p
                blk("drawer front", (cx0, yfr, zb), (cx1, yfr + .016, zt), pm, r, bev=.003, uv=.6)
                zm = (zb + zt) / 2
                blk("label plate", (cx - .05, yfr - .0015, zm - .024), (cx + .05, yfr, zm + .024), M["nickel"], r, bev=0)
                blk("label card", (cx - .043, yfr - .002, zm - .018), (cx + .043, yfr - .0015, zm + .017), M["card"], r,
                    bev=0, uv=.1)
                for (a, b) in ((zm + .017, zm + .024), (zm - .024, zm - .018)):
                    blk("label lip", (cx - .05, yfr - .004, a), (cx + .05, yfr - .0015, b), M["nickel"], r, bev=0)
                for dxp in (-.27, .27):
                    hx = cx + dxp
                    cyl("pull bar", (hx, yfr - .021, zm), .0065, .13, M["nickel"], r, axis="X", verts=8)
                    for e in (-.05, .05):
                        blk("pull post", (hx + e - .005, yfr - .021, zm - .005), (hx + e + .005, yfr, zm + .005),
                            M["nickel"], r, bev=0, uv=.1)
        for s in (-1, 1):                                  # lifting handles on the unit sides
            zc = z1 - .085
            cyl("side handle", (s * (X - .0065), 0, zc), .0065, .16, M["nickel"], r, axis="Y", verts=8)
            for e in (-.06, .06):
                blk("side post", (min(s * xs, s * (X - .0065)), e - .005, zc - .005),
                    (max(s * xs, s * (X - .0065)), e + .005, zc + .005), M["nickel"], r, bev=0, uv=.1)
    return r


# ---------------------------------------------------------------- FIX.type_cabinet  1.9 × 0.7 × 1.05 (+ case to 1.45)

TC_ROWS, TC_UNITS = 7, 16


def case_layout(rng):
    """Irregular job-case compartments in normalised (u, v) ∈ [0,1]² (v = 0 at the low/front edge)."""
    cells, vparts = [], []
    for j in range(TC_ROWS):
        v0, v1 = j / TC_ROWS, (j + 1) / TC_ROWS
        widths, u = [], 0
        while u < TC_UNITS:
            w = int(rng.choice([1, 1, 2, 2, 2, 3] if 1 <= j <= 4 else [1, 1, 1, 2]))
            w = min(w, TC_UNITS - u)
            widths.append(w)
            u += w
        u = 0
        for w in widths:
            cells.append((u / TC_UNITS, (u + w) / TC_UNITS, v0, v1))
            u += w
            if u < TC_UNITS:
                vparts.append((u / TC_UNITS, v0, v1))
    return cells, vparts


LAYOUT = [case_layout(np.random.default_rng(4100 + k)) for k in range(2)]


def typecase_mat(name, seed, Wpx=1024, Hpx=512):
    """Bed of the two job cases (left half / right half of the image): worn dark wood, cells partly filled with
    lead sorts (abstract grey blocks — no glyphs), inked faces, spacers, dust, soft shadow at the partitions."""
    rng = np.random.default_rng(seed)
    big = lambda c, o=4, **k: m.fbm(Wpx, c, rng, o, **k)[:Hpx]
    grain = big(4, 5, sx=.1, sy=5)
    alb = m._col((.20, .13, .075)) * (.75 + .4 * grain[..., None]) * (.85 + .2 * big(30, 2)[..., None])
    dust = m._smooth(big(5, 4), .4, .8)
    alb = m._mix(alb, m._col((.30, .26, .21)), dust * .35)
    rough = np.full((Hpx, Wpx), .78)
    h = grain * .2
    metal = np.zeros((Hpx, Wpx))
    yy, xx = np.mgrid[0:Hpx, 0:Wpx]
    cellmask = np.zeros((Hpx, Wpx))
    blk_r = rng.random((Hpx // 3 + 2, Wpx // 4 + 2))
    blk_i = rng.random((Hpx // 3 + 2, Wpx // 4 + 2))
    edge_n = big(40, 2)
    for half, (cells, _) in enumerate(LAYOUT):
        for (u0, u1, v0, v1) in cells:
            c0, c1 = int((half * .5 + u0 * .5) * Wpx), int((half * .5 + u1 * .5) * Wpx)
            r0, r1 = int((1 - v1) * Hpx), int((1 - v0) * Hpx)
            cellmask[r0 + 2:r1 - 2, c0 + 2:c1 - 2] = 1
            mode = rng.choice(["empty", "part", "part", "part", "full"])
            if mode == "empty":
                continue
            f = 1.0 if mode == "full" else rng.uniform(.25, .8)
            sub = (slice(r0, r1), slice(c0, c1))
            ry, rx = yy[sub] - r0, xx[sub] - c0
            # heap rests on the low (front) side = larger row index; ragged top edge
            lim = (r1 - r0) * (1 - f) + (edge_n[sub] - .5) * 6
            fill = (ry >= lim).astype(float)
            ox, oy = int(rng.integers(0, 4)), int(rng.integers(0, 3))
            bx, by = (rx + ox) // 4, (ry + oy) // 3
            br = blk_r[(by + r0 // 3) % blk_r.shape[0], (bx + c0 // 4) % blk_r.shape[1]]
            bi = blk_i[(by + r0 // 3) % blk_i.shape[0], (bx + c0 // 4) % blk_i.shape[1]]
            line = (((rx + ox) % 4 == 0) | ((ry + oy) % 3 == 0)).astype(float)
            sort = np.stack([.36 + .16 * br, .36 + .16 * br, .38 + .16 * br], -1)
            inked = (bi > .72).astype(float)
            sort = sort * (1 - inked[..., None] * .75)
            spacer = (bi < .04).astype(float)
            sort = sort * (1 - spacer[..., None]) + np.array((.55, .42, .22)) * spacer[..., None]
            sort = sort * (1 - line[..., None] * .6)
            a = fill[..., None]
            alb[sub] = alb[sub] * (1 - a) + sort * a
            rough[sub] = rough[sub] * (1 - fill) + (.38 + .3 * inked + .15 * line) * fill
            h[sub] = h[sub] * (1 - fill) + (1 - .4 * line) * fill
            metal[sub] = metal[sub] * (1 - fill) + (.6 * (1 - inked) * (1 - line)) * fill
    ao = blur(cellmask, 3, 2)
    alb *= (.55 + .45 * ao[..., None])
    return amat(name, alb, rough, h, normal=.8, metal=metal)


M["case"] = typecase_mat("fix type case", 641)


def type_cabinet():
    """Hamilton-style type cabinet: 2 × 10 thin type-case drawers with brass card-holder bin pulls (blank cards),
    panelled sides, oak work top (front 0.4 m, z 1.05) and two partitioned job cases on a 53° rack behind it
    (1.05 → 1.45), resting against a stop rail between triangular cheeks."""
    rng = np.random.default_rng(40)
    r = m.empty("FIX.type_cabinet")
    W, D, H = 1.9, .7, 1.05
    X, Y = W / 2, D / 2
    ok = M["oak"]
    yf = -Y + .02                        # drawer / carcass front face (-0.33); pulls reach -0.35
    xo, xin = X - .006, X - .028         # carcass side outer / inner face (raised side panel adds the last 6 mm)
    top0 = H - .03                       # 1.02
    for s in (-1, 1):
        vboard("side", (min(s * xo, s * xin), yf, 0), (max(s * xo, s * xin), Y, top0), ok, r, bev=.004)
        vboard("side panel", (min(s * X, s * xo), yf + .07, .14), (max(s * X, s * xo), Y - .07, top0 - .08), ok, r,
               bev=.004)
    blk("plinth", (-xin, yf + .035, 0), (xin, Y - .02, .07), M["black"], r, bev=.002)
    blk("bottom rail", (-xin, yf, .07), (xin, yf + .02, .085), ok, r, bev=.003)
    blk("top rail", (-xin, yf, top0 - .018), (xin, yf + .02, top0), ok, r, bev=.003)
    vboard("mullion", (-.012, yf, .085), (.012, yf + .02, top0 - .018), ok, r, bev=.003)
    blk("interior", (-xin, yf + .02, .085), (xin, yf + .03, top0 - .018), M["shadow"], r, bev=0)
    blk("back", (-xin, Y - .018, .07), (xin, Y, top0), ok, r, bev=.002)
    blk("work top", (-X, -Y, top0), (X, Y, H), ok, r, bev=.006)
    m.empty("FIX.type_cabinet.slot_work", (0, -Y + .2, H), r)
    # drawers
    zz0, zz1 = .085, top0 - .018
    rh = (zz1 - zz0) / 10
    extreme = (0, 6)
    for c, (cx0, cx1) in enumerate(((-xin + .003, -.015), (.015, xin - .003))):
        cx = (cx0 + cx1) / 2
        for k in range(10):
            zb, zt = zz0 + k * rh + .0015, zz0 + (k + 1) * rh - .0015
            p = .003 if (c, k) == extreme else float(rng.choice([0, 0, 0, .001, .0015, .002]))
            yfr = yf - p
            blk("drawer front", (cx0, yfr, zb), (cx1, yfr + .018, zt), ok, r, bev=.0025)
            zm = (zb + zt) / 2
            blk("pull plate", (cx - .05, yfr - .0015, zm - .032), (cx + .05, yfr, zm + .03), M["brass"], r, bev=0, uv=.1)
            blk("pull card", (cx - .04, yfr - .002, zm + .004), (cx + .04, yfr - .0015, zm + .024), M["card"], r, bev=0,
                uv=.1)
            for (a, b) in ((zm + .024, zm + .03), (zm, zm + .004)):
                blk("pull lip", (cx - .05, yfr - .0035, a), (cx + .05, yfr - .0015, b), M["brass"], r, bev=0, uv=.1)
            bin_pull("bin pull", cx, yfr - .0015, zm - .012, .085, .0155, M["brass"], r)
    # sloped job-case rack behind the work surface: rim-top plane from (y .05, z 1.05) rising at 53.13°
    ang = math.atan2(.4, .3)
    T = Matrix.Translation((0, .05, H)) @ Matrix.Rotation(ang, 4, "X")     # local (x, v along slope, w normal)
    tri = [(.05, H), (Y, H), (Y, H + .4)]
    for (x0, x1) in ((-X, -xin), (xin, X), (-.012, .012)):
        prism_x("case cheek", tri, x0, x1, ok, r, bev=.003)
    blk("case back", (-xin, Y - .02, H), (xin, Y, H + .4), ok, r, bev=.003)
    tblk("case rack", (-xin, 0, -.012), (xin, .46, 0), ok, r, T, bev=0)
    tblk("case stop", (-xin, 0, -.008), (xin, .022, .02), ok, r, T, bev=.003)
    vs, ve, Tc, rim = .022, .462, .035, .012
    for half, (cx0, cx1) in enumerate(((-xin + .002, -.014), (.014, xin - .002))):
        cells, vparts = LAYOUT[half]
        tblk("case floor", (cx0, vs, 0), (cx1, ve, .01), ok, r, T, bev=0)
        tblk("case rim", (cx0, vs, 0), (cx1, vs + rim, Tc), ok, r, T, bev=.002)
        tblk("case rim", (cx0, ve - rim, 0), (cx1, ve, Tc), ok, r, T, bev=.002)
        tblk("case rim", (cx0, vs + rim, 0), (cx0 + rim, ve - rim, Tc), ok, r, T, bev=.002)
        tblk("case rim", (cx1 - rim, vs + rim, 0), (cx1, ve - rim, Tc), ok, r, T, bev=.002)
        ix0, ix1, iv0, iv1 = cx0 + rim, cx1 - rim, vs + rim, ve - rim
        uh0, uh1 = half * .5, half * .5 + .5
        pts = [(ix0, iv0, .0104), (ix1, iv0, .0104), (ix1, iv1, .0104), (ix0, iv1, .0104)]
        E.mesh("case bed", [tuple(T @ Vector(p)) for p in pts], [(0, 1, 2, 3)], M["case"], r,
               uvs=[(uh0, 0), (uh1, 0), (uh1, 1), (uh0, 1)])
        pt, ph = .003, Tc - .006
        for j in range(1, TC_ROWS):
            v = iv0 + j / TC_ROWS * (iv1 - iv0)
            tblk("partition", (ix0, v - pt / 2, .01), (ix1, v + pt / 2, ph), ok, r, T, bev=0, uv=.3)
        for (u, v0n, v1n) in vparts:
            x = ix0 + u * (ix1 - ix0)
            tblk("partition", (x - pt / 2, iv0 + v0n * (iv1 - iv0) + pt / 2, .01),
                 (x + pt / 2, iv0 + v1n * (iv1 - iv0) - pt / 2, ph), ok, r, T, bev=0, uv=.3)
    return r


# ---------------------------------------------------------------- FIX.swatch_wall  2.0 × 0.12 × 1.6

SW_COLS, SW_ROWS = 12, 14
SW_X0, SW_X1, SW_Z0, SW_Z1 = -.96, .96, .14, 1.56          # chip-board face (UV 0..1 over this rectangle)
CD_X0, CD_X1, CD_Z0, CD_Z1 = -.94, .94, .16, 1.54           # card grid
CW, CH = .135, .086
SAT_COL = [.07, 1.0, .6, .95, .5, .85, .55, .9, .6, 1.0, .55, .85]


def card_rect(i, j):
    """Card i (column) j (row, 0 = top): x0, x1, z0, z1 and the pocket-floor height."""
    px = (CD_X1 - CD_X0) / SW_COLS
    pz = (CD_Z1 - CD_Z0) / SW_ROWS
    cx = CD_X0 + (i + .5) * px
    zb = CD_Z1 - (j + 1) * pz
    return cx - CW / 2, cx + CW / 2, zb + .002, zb + .002 + CH, zb


def to_uv(x, z):
    return (x - SW_X0) / (SW_X1 - SW_X0), (z - SW_Z0) / (SW_Z1 - SW_Z0)


def chip_color(i, j):
    t = j / (SW_ROWS - 1)
    light = .92 - .68 * t
    if i == 0:                                               # warm whites → greys
        return colorsys.hls_to_rgb(.09, light, .08)
    hue = (i - 1) / (SW_COLS - 1)
    sat = (.32 + .6 * math.sin(math.pi * min(1.0, t * .9 + .12))) * SAT_COL[i]
    return colorsys.hls_to_rgb(hue, light, min(1.0, sat))


def swatch_mat(name, seed, n=1024):
    rng = np.random.default_rng(seed)
    alb = np.ones((n, n, 3)) * np.array((.90, .895, .87)) * (.965 + .045 * m.fbm(n, 8, rng, 3)[..., None])
    fiber = m.fbm(n, 60, rng, 2, sx=3, sy=.6)
    rough = np.full((n, n), .8)
    h = m.fbm(n, 40, rng, 2) * .15
    mask = np.zeros((n, n))
    rects = []
    for j in range(SW_ROWS):
        for i in range(SW_COLS):
            x0, x1, z0, z1, _ = card_rect(i, j)
            u0, v0 = to_uv(x0, z0)
            u1, v1 = to_uv(x1, z1)
            c0, c1 = int(round(u0 * n)), int(round(u1 * n))
            r0, r1 = int(round((1 - v1) * n)), int(round((1 - v0) * n))
            rects.append((r0, r1, c0, c1, i, j))
            mask[r0:r1, c0:c1] = 1
    shadow = blur(np.roll(mask, 5, 0), 4, 2)                  # soft contact shadow below / around each card
    alb *= (1 - .32 * (shadow * (1 - mask))[..., None])
    for (r0, r1, c0, c1, i, j) in rects:
        col = np.array(chip_color(i, j))
        hh, ww = r1 - r0, c1 - c0
        grad = np.linspace(1.03, .97, hh)[:, None, None]
        patch = col[None, None, :] * grad * (.975 + .04 * fiber[r0:r1, c0:c1, None])
        strip = int(hh * .28)                                 # blank white name strip (hidden in the pocket)
        patch[hh - strip:] = np.array((.93, .925, .90)) * (.97 + .03 * fiber[r1 - strip:r1, c0:c1, None])
        patch[0, :] *= .82
        patch[:, 0] *= .9
        patch[:, -1] *= .9
        alb[r0:r1, c0:c1] = patch
        rough[r0:r1, c0:c1] = .55
    return amat(name, alb, rough, h, normal=.3)


M["swatch"] = swatch_mat("fix swatch board", 661)


def swatch_wall():
    """Wall-hung paint chip display: white framed board with 12 × 14 chip cards leaning in pocket rails, crown cap,
    bottom tray with a few loose chips, brass screws. Back (wall side) at y = +0.06; hung with its bottom at z 0.95."""
    rng = np.random.default_rng(50)
    r = m.empty("FIX.swatch_wall")
    W, D, H = 2.0, .12, 1.6
    X, Y = W / 2, D / 2
    fr, sw = M["frame"], M["swatch"]
    blk("backboard", (-X, Y - .02, 0), (X, Y, H), fr, r, bev=.003)
    blk("board", (SW_X0, .0225, SW_Z0), (SW_X1, Y - .02, SW_Z1), fr, r, bev=0)
    E.mesh("chip board", [(SW_X0, .022, SW_Z0), (SW_X1, .022, SW_Z0), (SW_X1, .022, SW_Z1), (SW_X0, .022, SW_Z1)],
           [(0, 1, 2, 3)], sw, r, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    for s in (-1, 1):
        vboard("stile", (min(s * X, s * SW_X1), 0, .02), (max(s * X, s * SW_X1), Y - .02, SW_Z1), fr, r, bev=.004)
    blk("cap", (-X, -.03, SW_Z1), (X, Y - .02, H), fr, r, bev=.006)
    blk("cove", (SW_X0, -.012, SW_Z1 - .025), (SW_X1, .022, SW_Z1), fr, r, bev=.004)
    blk("tray base", (-X, -Y, 0), (X, Y - .02, .02), fr, r, bev=.004)
    blk("tray lip", (-X, -Y, .02), (X, -Y + .012, .065), fr, r, bev=.003)
    for s in (-1, 1):
        blk("tray end", (min(s * X, s * (X - .012)), -Y + .012, .02), (max(s * X, s * (X - .012)), 0, .065), fr, r,
            bev=.002)
    blk("back rail", (SW_X0, 0, .02), (SW_X1, Y - .02, SW_Z0), fr, r, bev=.003)
    # pocket rails + leaning chip cards
    verts, faces, uvs = [], [], []
    for j in range(SW_ROWS):
        zb = card_rect(0, j)[4]
        blk("pocket lip", (SW_X0, 0, zb - .003), (SW_X1, .005, zb + .026), fr, r, bev=.0015)
        blk("pocket floor", (SW_X0, .005, zb - .003), (SW_X1, .0225, zb + .002), fr, r, bev=0)
        for i in range(SW_COLS):
            x0, x1, z0, z1, _ = card_rect(i, j)
            a = math.radians(rng.uniform(1.5, 7))
            dx = rng.uniform(-.002, .002)
            yb = .017
            yt, zt = yb - CH * math.sin(a), z0 + CH * math.cos(a)
            b = len(verts)
            verts += [(x0 + dx, yb, z0), (x1 + dx, yb, z0), (x1 + dx, yt, zt), (x0 + dx, yt, zt)]
            u0, v0 = to_uv(x0, z0)
            u1, v1 = to_uv(x1, z1)
            uvs += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            faces.append((b, b + 1, b + 2, b + 3))
    # a few loose chips lying in the tray
    for k in range(3):
        i, j = int(rng.integers(1, SW_COLS)), int(rng.integers(2, SW_ROWS - 2))
        x0, x1, z0, z1, _ = card_rect(i, j)
        u0, v0 = to_uv(x0, z0)
        u1, v1 = to_uv(x1, z1)
        c = Vector((rng.uniform(-.8, .8), rng.uniform(-.042, -.02), .0205 + .0004 * k))
        a = rng.uniform(-.25, .25)
        ex, ey = Vector((math.cos(a), math.sin(a), 0)) * CW / 2, Vector((-math.sin(a), math.cos(a), 0)) * .012
        b = len(verts)
        verts += [tuple(c - ex - ey), tuple(c + ex - ey), tuple(c + ex + ey), tuple(c - ex + ey)]
        uvs += [(u0, v1 - .3 * (v1 - v0)), (u1, v1 - .3 * (v1 - v0)), (u1, v1), (u0, v1)]
        faces.append((b, b + 1, b + 2, b + 3))
    E.mesh("chip cards", verts, faces, sw, r, uvs=uvs)
    for s in (-1, 1):
        for z in (.35, 1.3):
            E.bolt("screw", (s * (X - .02), -.0015, z), .0045, M["brass"], r, axis="Y")
    return r


# ---------------------------------------------------------------- build / export

roots = [wood_shelf(), vitrine(), flat_file(), type_cabinet(), swatch_wall()]
for rt in roots:
    E.finalize(rt)

LABELS = {
    "FIX.wood_shelf": ("짙은 나무 선반", ["wall"], {
        "shelf_z": list(SHELF_Z), "shelf_depth": .42, "back": "y=+0.225 (wall side)",
        "slots": [f"FIX.wood_shelf.slot_{i}" for i in range(5)]}),
    "FIX.vitrine": ("세로 유리 진열장", ["floor"], {
        "shelf_z": list(VIT_Z), "shelf_depth": .406, "deck_z": .303,
        "slots": [f"FIX.vitrine.slot_{i}" for i in range(4)] + ["FIX.vitrine.slot_deck"]}),
    "FIX.flat_file": ("도면 서랍장", ["floor"], {"top_z": .95, "slots": ["FIX.flat_file.slot_top"]}),
    "FIX.type_cabinet": ("활자 케이스 캐비닛", ["floor"], {
        "work_z": 1.05, "work_depth": .4, "work_y_blender": [-.35, .05], "work_z_web": [-.05, .35], "case_top_z": 1.45,
        "slots": ["FIX.type_cabinet.slot_work"]}),
    "FIX.swatch_wall": ("페인트 색 견본대", ["wall"], {"mount_z": .95, "back": "y=+0.06 (wall side)"}),
}
man_v = {}
for rt in roots:
    lab, disp, extra = LABELS[rt.name]
    man_v[rt.name] = E.manifest_entry(rt, lab, disp, **extra)
    print("TRIS", rt.name, man_v[rt.name]["tris"], flush=True)
man, step, cols = m.export(KIT, roots, man_v, meta={"notes": "assets-src/market/THEMES.md › env_fixtures"})
for v in man["variants"]:
    print("SIZE", v["node"], v["size"], flush=True)
print("GLB bytes", man["bytes"], flush=True)

if not NO_RENDER:
    m.preview(KIT, step, cols)
    for rt in roots:
        m.closeup(KIT, rt.name)
    # first-person / detail checks (eye height 1.6 m)
    P = {rt.name: rt.location.copy() for rt in roots}
    s = bpy.context.scene
    s.cycles.samples = 32

    def at(name, x, y, z):
        o = P[name]
        return (o.x + x, o.y + y, z)

    xs_, ys_ = [p.x for p in P.values()], [p.y for p in P.values()]
    cx_, cy_ = (min(xs_) + max(xs_)) / 2, (min(ys_) + max(ys_)) / 2
    E.shot(f"{KIT}__overview.png", (cx_, cy_ + .4, .7), (cx_ + 2.6, cy_ - 7.8, 5.2), 35, res=(1600, 1000))
    E.shot(f"{KIT}__wood_shelf_fp.png", at("FIX.wood_shelf", 0, 0, 1.25), at("FIX.wood_shelf", .45, -1.35, 1.6), 35)
    E.shot(f"{KIT}__vitrine_fp.png", at("FIX.vitrine", 0, 0, 1.15), at("FIX.vitrine", .35, -1.1, 1.6), 35)
    E.shot(f"{KIT}__vitrine_detail.png", at("FIX.vitrine", .3, -.22, 1.1), at("FIX.vitrine", .75, -.65, 1.35), 50)
    E.shot(f"{KIT}__flat_file_detail.png", at("FIX.flat_file", .45, -.42, .62), at("FIX.flat_file", .2, -1.05, 1.15), 50)
    E.shot(f"{KIT}__type_cabinet_fp.png", at("FIX.type_cabinet", 0, .05, 1.05), at("FIX.type_cabinet", .25, -1.05, 1.62),
           35)
    E.shot(f"{KIT}__type_cabinet_detail.png", at("FIX.type_cabinet", .45, -.33, .7),
           at("FIX.type_cabinet", .25, -.85, .95), 50)
    E.shot(f"{KIT}__swatch_wall_detail.png", at("FIX.swatch_wall", .3, 0, .7), at("FIX.swatch_wall", .05, -.75, .95), 50)
