"""TYPE 가게 물건 키트 C — 이미지 레퍼런스 1~4칸 (props_type_c). See IMAGE_ASSETS.md.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_type_c.py [-- close vs]

레퍼런스: ref_prototype/design/asset-refs/type/prop-reference-sheet.png (1행)
1 무거운 사무용 타자기 (검은 크링클 도장, 크림 키캡은 비움, 캐리지 · 되돌림 레버)
2 황동 조판 스틱 (낱개 납 활자 4개 — 면마다 좌우 반전된 낱글자 하나, 움직이는 니(knee)와 조임 나사)
3 검은 잉크판 + 비스듬히 얹은 팔레트 나이프
4 손 교정 롤러 (고무 원통 · 황동 틀 · 호두나무 손잡이)
나무 활자와 같은 방향 규칙: text_relief(mirror=True) 를 X 축으로 90° 세워 앞면(-Y)에 둔다.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
import mci_common as c  # noqa: E402
import tmc_common as tc  # noqa: E402

KIT = "props_type_c"
K = "TYPE"
RAD = math.radians
TAU = math.tau
M = {}


def mats():
    M["crinkle"] = c.pmat("type c crinkle black", "tmc_crinkle", (.06, .055, .048), 512, 801, normal=.8)
    M["chrome"] = pc.P("type c chrome", "brushed", (.74, .73, .70), 256, 802, metallic=1, normal=.25)
    M["key"] = c.flat("type c keytop cream", (.78, .72, .56), 0, .45)
    M["rubber"] = pc.P("type c platen rubber", "rubber", (.035, .034, .034), 256, 803, normal=.3)
    M["brass"] = pc.P("type c brass", "tmc_aged_brass", (.46, .38, .22), 256, 804, metallic=1, normal=.35)
    M["lead"] = pc.P("type c type metal", "brushed", (.44, .44, .455), 256, 805, metallic=.7, normal=.3, rough=1.6)
    M["inked"] = c.flat("type c inked face", (.018, .018, .02), 0, .5)
    M["walnut"] = pc.P("type c walnut", "wood_varnish", (.34, .18, .08), 256, 806, normal=.5)
    M["slab"] = pc.P("type c slab paint", "tmc_black_slab", (.12, .105, .088), 512, 808, normal=.7)
    M["dark"] = c.flat("type c dark cavity", (.015, .014, .013), 0, .9)
    M["foot"] = c.flat("type c rubber foot", (.03, .03, .03), 0, .8)
    M["ink"] = ink_slab_mat()
    M["steel"] = knife_steel_mat()


def knife_steel_mat():
    """Palette-knife steel: brushed, dried black ink smears."""
    n = 256
    rng = np.random.default_rng(810)
    alb, rough, h = pc.preset_arrays("brushed", n, 807, (.70, .70, .68))
    ink = m._smooth(m.fbm(n, 5, rng, 5), .56, .64)
    alb = alb * (1 - ink[..., None]) + np.array((.02, .02, .025)) * ink[..., None]
    rough = rough * (1 - ink) + .3 * ink
    return pc.arrays_mat("type c knife steel", alb, rough, h + ink * .4, .85, .4)


def ink_slab_mat():
    """Top of the ink slab: worn dark wood border, glossy black ink worked out in the middle (no marks)."""
    n = 512
    rng = np.random.default_rng(809)
    base_alb, base_r, base_h = pc.preset_arrays("tmc_black_slab", n, 808, (.12, .105, .088))
    yy, xx = np.mgrid[0:n, 0:n] / n
    edge = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy))
    rag = m.fbm(n, 6, rng, 5)
    ink = m._smooth(edge + (rag - .5) * .2, .13, .19)
    streak = m.fbm(n, 30, rng, 3, sx=.15, sy=5)
    blot = m._smooth(m.fbm(n, 9, rng, 4), .62, .7) * m._smooth(edge, .03, .06)
    ink = np.clip(ink + blot * .7, 0, 1)
    thin = m._smooth(m.fbm(n, 5, rng, 4), .35, .65)          # where ink is thinner, slab colour shows through
    ink_col = np.array((.012, .012, .014)) * (1 + .6 * streak[..., None])
    base_alb = base_alb * 1.7 + .025
    alb = base_alb * (1 - ink[..., None]) + (ink_col * (1 - .25 * thin[..., None]) + base_alb * .25 * thin[..., None]) * ink[..., None]
    rough = base_r * (1 - ink) + (.28 + .25 * thin + .1 * streak) * ink
    h = base_h * (1 - ink) + (ink * .6 + streak * .3 * ink)
    return pc.arrays_mat("type c ink slab top", alb, rough, h, 0.0, .6)


def root(v):
    return m.empty(f"{K}.{v}")


def clip(v, action, trigger, label):
    return {"name": f"{K}.{v}:{action}", "trigger": trigger, "label": label}


# ---------------------------------------------------------------- 1 office typewriter

def office_typewriter():
    V = "office_typewriter"
    r = root(V)
    cr, ch = M["crinkle"], M["chrome"]
    X0 = .158                                   # half width of the body
    pc.blk("chassis", (-X0, -.15, .007), (X0, .14, .05), cr, r, bev=.012, uv=.12)
    for x in (-X0 + .02, X0 - .02):
        for y in (-.13, .12):
            c.cyl("foot", (x, y, .0035), .011, .007, M["foot"], r, verts=12, bev=.001)
    cheek = [(-.15, .03), (.14, .03), (.14, .15), (.118, .168), (.03, .168), (-.005, .14), (-.115, .085),
             (-.15, .072)]
    for x0, x1 in ((-X0, -X0 + .016), (X0 - .016, X0)):
        pc.prism("cheek", cheek, x0, x1, cr, r, bev=.006, seg=2, uv=.12, axis="X")
    # rear housing: two tall side blocks, a lower well in the middle for the type segment
    for xa, xb in ((-X0 + .016, -.062), (.062, X0 - .016)):
        pc.prism("rear block", [(.0, .05), (.14, .05), (.14, .15), (.118, .166), (.03, .166), (.0, .14)],
                 xa, xb, cr, r, bev=.004, seg=2, uv=.12, axis="X")
    pc.prism("well", [(.0, .05), (.14, .05), (.14, .128), (.0, .128)], -.062, .062, cr, r, bev=.002, uv=.12,
             axis="X")
    # keyboard deck (steep slope), keys on stems, space bar
    pc.prism("key deck", [(-.15, .05), (.0, .05), (.0, .128), (-.15, .066)], -X0 + .016, X0 - .016, cr, r,
             bev=.002, uv=.12, axis="X")

    def deck_z(y):
        return .066 + (y + .15) / .15 * .062

    rows = [(10, -.118, -.004), (10, -.09, .006), (10, -.062, -.002), (10, -.034, .008)]
    for j, (n, y, off) in enumerate(rows):
        for i in range(n):
            x = (i - (n - 1) / 2) * .0262 + off
            zt = deck_z(y) + .02 + j * .003
            c.cyl("key rim", (x, y, zt), .0086, .0034, ch, r, verts=14, bev=.0006, uv=.05)
            c.cyl("key top", (x, y, zt + .0018), .0072, .0036, M["key"], r, verts=14, bev=.0009, uv=.05)
            c.rod("key stem", (x, y + .006, deck_z(y + .006) - .002), (x, y, zt - .0015), .0016, ch, r, verts=6)
    pc.blk("space bar", (-.075, -.158, .056), (.075, -.149, .063), ch, r, bev=.0028, uv=.05)
    for x in (-.06, .06):
        c.rod("space arm", (x, -.153, .058), (x, -.125, .074), .002, ch, r, verts=6)
    # type segment: radial typebars fanned in the well, rising to the printing point
    c.lathe("segment", [(.04, .126), (.066, .126), (.066, .134), (.04, .134)], cr, r, segs=24, loc=(0, .062, 0))
    for k in range(25):
        a = math.pi * (k + .5) / 25
        p0 = Vector((math.cos(a) * .062, .062 - math.sin(a) * .045, .135))
        p1 = Vector((math.cos(a) * .022, .07 - math.sin(a) * .008, .152))
        c.rod("typebar", tuple(p0), tuple(p1), .0017, ch, r, verts=4)
    c.blk("type guide", (-.007, .068, .145), (.007, .075, .163), ch, r, bev=.001)
    # ribbon spool cups
    for x in (-.105, .105):
        c.cyl("spool cup", (x, .06, .171), .029, .011, cr, r, verts=24, bev=.002)
        c.cyl("spool", (x, .06, .178), .02, .005, M["rubber"], r, verts=20, bev=.001)
        c.cyl("spool hub", (x, .06, .182), .006, .006, ch, r, verts=12, bev=.001)
    # carriage
    CZ = .2
    car = m.empty(f"{K}.{V}.carriage", (0, .1, CZ), r)
    pc.blk("carriage rail", (-.172, -.018, -.034), (.172, .03, -.022), cr, car, bev=.003, uv=.1)
    c.rod("rear rail", (-.17, .034, -.012), (.17, .034, -.012), .0035, ch, car, verts=8)
    for x in (-.163, .163):
        pc.prism("carriage end", [(-.024, -.034), (.034, -.034), (.03, .008), (.0, .026), (-.024, .012)],
                 x - .006, x + .006, cr, car, bev=.002, uv=.08, axis="X")
        sx = -1 if x < 0 else 1
        c.cyl("knob", (x + sx * .021, 0, 0), .019, .022, cr, car, axis="X", verts=20, bev=.004)
        c.cyl("knob cap", (x + sx * .033, 0, 0), .009, .004, ch, car, axis="X", verts=16, bev=.001)
    plat = m.empty(f"{K}.{V}.platen", (0, 0, 0), car)
    c.cyl("platen", (0, 0, 0), .023, .315, M["rubber"], plat, axis="X", verts=28, bev=.002)
    c.cyl("platen shaft", (0, 0, 0), .006, .34, ch, plat, axis="X", verts=10, bev=0)
    c.rod("paper bail", (-.15, -.024, .018), (.15, -.024, .018), .0028, ch, car, verts=8)
    for x in (-.06, .06):
        c.cyl("bail roller", (x, -.024, .018), .0055, .014, M["rubber"], car, axis="X", verts=10, bev=.001)
    pc.blk("scale bar", (-.12, -.03, -.006), (.12, -.026, .004), ch, car, bev=.001, uv=.05)
    lev = m.empty(f"{K}.{V}.return_lever", (-.172, -.012, .014), car)
    c.cyl("lever pivot", (0, 0, 0), .007, .008, ch, lev, axis="Y", verts=12, bev=.001)
    pc.polyline_tube("lever", [(0, 0, 0), (-.02, -.006, .03), (-.045, -.018, .052), (-.062, -.03, .06)], .0036,
                     ch, lev, sides=6)
    pc.blk("lever paddle", (-.085, -.046, .055), (-.058, -.024, .062), ch, lev, bev=.0025, uv=.04)
    n = f"{K}.{V}:carriage_return"
    pc.anim_multi(lev, {"rotation_euler": [(1, (0, 0, 0)), (6, (0, 0, RAD(-22))), (16, (0, 0, RAD(-22))),
                                           (20, (0, 0, 0)), (57, (0, 0, 0))]}, n)
    pc.anim_multi(plat, {"rotation_euler": [(1, (0, 0, 0)), (6, (RAD(-30), 0, 0)), (56, (RAD(-30), 0, 0)),
                                            (57, (0, 0, 0))]}, n)
    keys = [(1, (0, .1, CZ)), (6, (0, .1, CZ)), (16, (.05, .1, CZ))]
    for k in range(5):
        f = 22 + k * 7
        keys += [(f, (.05 - .01 * k, .1, CZ)), (f + 2, (.05 - .01 * (k + 1), .1, CZ))]
    keys.append((57, (0, .1, CZ)))
    pc.anim_multi(car, {"location": keys}, n)
    return r


# ---------------------------------------------------------------- 2 brass composing stick

def bar(name, p0, p1, w, t, mat, parent):
    """Flat bar from p0 to p1 lying in the YZ plane (thickness t along X, width w)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = m.box(name, (0, 0, 0), (t, d.length + w * .6, w), mat, None, bev=.0012, uv=.04)
    q = Vector((0, 1, 0)).rotation_difference(d.normalized())
    o.matrix_basis = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
    o.parent = parent
    return o


def type_sort(name, ch, x, y_front, w, d, h, parent, z0=0.0):
    """One lead sort standing on its feet, face toward -Y with ONE mirrored glyph (wood-type convention)."""
    pc.blk(name, (x - w / 2, y_front, z0), (x + w / 2, y_front + d, z0 + h), M["lead"], parent, bev=.0006, uv=.03)
    c.blk(name + " nick", (x - w / 2 - .0002, y_front + d * .3, z0 + h * .2),
          (x + w / 2 + .0002, y_front + d * .38, z0 + h * .26), M["dark"], parent, bev=0)
    if ch:
        rel = pc.text_relief(name + " face", ch, h * .45, .0016, M["inked"], M["lead"], None, "bold", 0, True, 2)
        pc.xform([rel], Matrix.Translation((x, y_front, z0 + h * .56)) @ Matrix.Rotation(RAD(90), 4, "X"), parent)


def composing_stick_brass():
    V = "composing_stick_brass"
    r = root(V)
    br = M["brass"]
    L, D = .235, .062
    pc.blk("stick base", (-L / 2, -D / 2, 0), (L / 2, D / 2, .005), br, r, bev=.0012, uv=.06)
    pc.blk("back wall", (-L / 2, D / 2 - .005, 0), (L / 2, D / 2, .024), br, r, bev=.0015, uv=.06)
    pc.blk("front lip", (-L / 2, -D / 2, 0), (L / 2, -D / 2 + .005, .014), br, r, bev=.0015, uv=.06)
    pc.blk("head wall", (-L / 2, -D / 2, 0), (-L / 2 + .006, D / 2, .026), br, r, bev=.0015, uv=.06)
    pc.blk("tail wall", (L / 2 - .006, -D / 2, 0), (L / 2, D / 2, .034), br, r, bev=.0015, uv=.06)
    for x in (-L / 2 + .003, L / 2 - .003):
        for y in (-.015, .015):
            c.cyl("rivet", (x, y, .018), .0018, .0075, br, r, axis="X", verts=8, bev=0)
    sw, sd, sh = .02, .03, .044
    x = -L / 2 + .006 + sw / 2 + .002
    for ch in "GAKR":
        type_sort(f"sort {ch}", ch, x, D / 2 - .005 - sd, sw, sd, sh, r, .005)
        x += sw + .0006
    # knee (slides along X) with its lock screw on the front
    KX = .022
    kn = m.empty(f"{K}.{V}.knee", (KX, 0, 0), r)
    pc.blk("knee block", (-.007, -D / 2 + .005, .005), (.007, D / 2 - .005, .034), br, kn, bev=.0015, uv=.05)
    pc.blk("knee shoe", (-.007, -D / 2 - .004, .003), (.02, -D / 2 + .005, .026), br, kn, bev=.002, uv=.05)
    sc = m.empty(f"{K}.{V}.lock_screw", (.01, -D / 2 - .004, .016), kn)
    c.cyl("screw shank", (0, -.005, 0), .0045, .01, br, sc, axis="Y", verts=10, bev=0)
    c.cyl("thumb nut", (0, -.016, 0), .0145, .013, br, sc, axis="Y", verts=24, bev=.0015)
    for k in range(20):
        a = TAU * k / 20
        o = c.blk("knurl", (-.0008, -.0222, -.0005), (.0008, -.0098, .0005), br, None, bev=0)
        o.location = (math.cos(a) * .0142, -.016, math.sin(a) * .0142)
        o.rotation_euler = (0, -a, 0)
        o.parent = sc
    c.cyl("nut face", (0, -.0228, 0), .009, .0016, br, sc, axis="Y", verts=16, bev=.0004)
    n = f"{K}.{V}:adjust"
    pc.anim_multi(sc, {"rotation_euler": [(1, (0, 0, 0)), (14, (0, -TAU * 1.25, 0)), (44, (0, -TAU * 1.25, 0)),
                                          (58, (0, 0, 0))]}, n)
    pc.anim_multi(kn, {"location": [(1, (KX, 0, 0)), (14, (KX, 0, 0)), (26, (KX + .045, 0, 0)),
                                    (32, (KX + .045, 0, 0)), (44, (KX, 0, 0)), (58, (KX, 0, 0))]}, n)
    return r


# ---------------------------------------------------------------- 3 ink slab + palette knife

def ink_slab_knife():
    V = "ink_slab_knife"
    r = root(V)
    W, D, H = .27, .22, .05
    pc.blk("slab", (-W / 2, -D / 2, 0), (W / 2, D / 2, H), M["slab"], r, bev=.008, uv=.22)
    pc.quad("ink top", (0, 0, H + .0003), (W - .014, D - .014), M["ink"], r)
    # palette knife along local +X, tip at the pivot
    ANG = RAD(30)
    p0 = Vector((-.1, -.07, H + .0007))
    rest = (0, RAD(-5.5), ANG)
    kn = m.empty(f"{K}.{V}.knife", tuple(p0), r, rot=rest)
    bw = .019
    blade = [(bw + bw * math.cos(math.pi / 2 + math.pi * k / 10), bw * math.sin(math.pi / 2 + math.pi * k / 10))
             for k in range(11)]
    blade = blade + [(.115, -bw), (.138, -.0065), (.145, -.005), (.145, .005), (.138, .0065), (.115, bw)]
    blade = blade[::-1] if _area(blade) < 0 else blade
    c.prism("blade", blade, .0013, [M["steel"]], kn, plane="XY", loc=(0, 0, .00065), bev=.0003)
    c.lathe("ferrule", [(.0055, .141), (.0092, .145), (.0095, .165), (.0088, .169)], M["brass"], kn, segs=16,
            axis="X")
    c.lathe("handle", [(.0086, .169), (.0115, .176), (.0145, .21), (.0155, .25), (.0138, .282), (.0098, .294),
                       (.003, .298)], M["walnut"], kn, segs=18, axis="X")
    n = f"{K}.{V}:scrape"
    lift = (0, RAD(-18), ANG)
    low = (0, RAD(-8), ANG)
    dvec = Vector((math.cos(ANG), math.sin(ANG), 0))
    p1 = p0 - dvec * .04
    pc.anim_multi(kn, {"rotation_euler": [(1, rest), (8, lift), (12, low), (24, low), (30, lift), (38, rest)],
                       "location": [(1, tuple(p0)), (12, tuple(p0)), (24, tuple(p1)), (30, tuple(p0)),
                                    (38, tuple(p0))]}, n)
    return r


def _area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts))) / 2


# ---------------------------------------------------------------- 4 hand proof roller

def proof_brayer():
    V = "proof_brayer"
    r = root(V)
    R, L = .03, .1
    YAW = RAD(-35)
    body = m.empty(f"{K}.{V}.body", (0, 0, R), r, rot=(0, 0, YAW))
    rl = m.empty(f"{K}.{V}.roller", (0, 0, 0), body)
    c.cyl("roller", (0, 0, 0), R, L, M["rubber"], rl, axis="X", verts=28, bev=.0025)
    c.cyl("roller core", (0, 0, 0), .008, L + .004, M["brass"], rl, axis="X", verts=12, bev=.0005)
    br = M["brass"]
    hx = L / 2 + .006
    top = Vector((0, .034, .036))
    for s in (-1, 1):
        c.cyl("axle cap", (s * hx - s * .0005, 0, 0), .0085, .006, br, body, axis="X", verts=16, bev=.0012)
        bar("side arm", (s * hx, 0, 0), (s * hx, top.y, top.z), .012, .005, br, body)
    bar_x("cross bar", (-hx - .0025, top.y, top.z), (hx + .0025, top.y, top.z), .012, .005, br, body)
    g = pc.blk("doctor blade", (-L / 2 + .004, -.0015, -.007), (L / 2 - .004, .0015, .007), M["chrome"], None,
               bev=.0008, uv=.05)
    g.matrix_basis = Matrix.Translation((0, .026, .03)) @ Matrix.Rotation(RAD(-55), 4, "X")
    g.parent = body
    dvec = Vector((0, .74, .67)).normalized()
    neck1 = top + dvec * .03
    c.rod("neck", tuple(top), tuple(neck1), .005, br, body, verts=10)
    h = c.lathe("handle", [(.0075, 0), (.0105, .006), (.014, .03), (.018, .068), (.0185, .09), (.0158, .108),
                           (.009, .118), (.002, .12)], M["walnut"], None, segs=20)
    f = c.lathe("handle ferrule", [(.0072, -.014), (.0092, -.012), (.0095, .002), (.0078, .004)], br, None,
                segs=16)
    q = Vector((0, 0, 1)).rotation_difference(dvec)
    for o in (h, f):                      # local placement under the yawed body
        o.parent = body
        o.matrix_parent_inverse = Matrix()
        o.matrix_basis = Matrix.Translation(neck1 + dvec * .012) @ q.to_matrix().to_4x4()
    n = f"{K}.{V}:roll"
    dx, dy = math.sin(YAW) * .06, -math.cos(YAW) * .06
    pc.anim_multi(body, {"location": [(1, (0, 0, R)), (16, (dx, dy, R)), (32, (0, 0, R))]}, n)
    pc.anim_multi(rl, {"rotation_euler": [(1, (0, 0, 0)), (16, (.06 / R, 0, 0)), (32, (0, 0, 0))]}, n)
    return r


def bar_x(name, p0, p1, w, t, mat, parent):
    """Flat bar along X (width w in Z, thickness t in Y)."""
    p0, p1 = Vector(p0), Vector(p1)
    o = m.box(name, tuple((p0 + p1) / 2), ((p1 - p0).length, t, w), mat, None, bev=.0012, uv=.04)
    o.parent = parent
    return o


SH = ["shelf", "counter", "table"]
VIEW = {"office_typewriter": (.5, -1.0, .6), "composing_stick_brass": (.3, -1.0, .7), "ink_slab_knife": (.45, -1.0, .75),
        "proof_brayer": (.5, -1.0, .5)}
SPECS = [
    ("office_typewriter", office_typewriter, "hero", "사무용 타자기", ["counter", "table", "shelf"],
     ("carriage_return", "click", "줄 바꾸기"), 1),
    ("composing_stick_brass", composing_stick_brass, "hero", "황동 조판 스틱", SH, ("adjust", "click", "조임 나사 풀기"), 2),
    ("ink_slab_knife", ink_slab_knife, "hero", "잉크판과 팔레트 나이프", SH, ("scrape", "click", "잉크 긁기"), 3),
    ("proof_brayer", proof_brayer, "hero", "손 교정 롤러", SH, ("roll", "click", "롤러 굴리기"), 4),
]


def main():
    a = tc.args()
    m.reset()
    bpy.context.scene.render.fps = 30
    mats()
    roots, man = [], {}
    for v, fn, role, label, disp, cl, cell in SPECS:
        rt = fn()
        pc.finalize(rt)
        roots.append(rt)
        man[rt.name] = {"label": label, "role": role, "display": disp, "tris": pc.tris(rt), "clips": [clip(v, *cl)]}
    snap = pc.snapshot_parts()
    manifest, step, cols = m.export(KIT, roots, man, meta={"feature": "type", "source": "image reference c"})
    pc.restore_parts(snap)
    for v in manifest["variants"]:
        print(f"VAR {v['node']:<34} {v['role']:<5} tris={v['tris']:>6} size={v['size']} parts={v['parts']}")
    print("BYTES", manifest["bytes"])
    bpy.context.scene.frame_set(1)
    tc.overview(KIT, roots)
    if "close" in a:
        pc.closeups(KIT, [rt.name for rt in roots], res=(800, 640), samples=24)
    if "vs" in a:
        tc.compare(KIT, "type", [(rt.name, s[-1], VIEW[s[0]]) for rt, s in zip(roots, SPECS)])


main()
