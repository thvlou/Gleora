"""MOTION 가게 물건 키트 C — 이미지 레퍼런스 1~4칸 (props_motion_c). See IMAGE_ASSETS.md.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_motion_c.py [-- close vs]

레퍼런스: ref_prototype/design/asset-refs/motion/prop-reference-sheet.png (1행)
1 손 크랭크 무비 카메라 — 일반형: 크기가 다른 두 원이 이어진 얇은 매거진, 낮고 긴 몸통, 옆면 접이식 크랭크
  (실존 기종과 닮지 않게 비례 · 세부를 바꿈. 글자 · 상표 없음)
2 원통형 디렉터스 뷰파인더 (청록 원뿔 몸통, 2단 알루미늄 슬리브, 접안 링)
3 좁은 나무 받침 위 필름 되감개 한 쌍 (구멍 6개 은색 릴 · 살 6개 빨간 릴, 크랭크)
4 소형 프레넬 조명 (동심원 유리, 경첩 달린 반도어 4장, 기울임 요크)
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

KIT = "props_motion_c"
K = "MOTION"
RAD = math.radians
TAU = math.tau
M = {}
PRE = "motion c "


def mats():
    M["gun"] = c.pmat(PRE + "gunmetal", "tmc_hammertone", (.25, .26, .27), 512, 821, normal=.5)
    M["gun_d"] = c.pmat(PRE + "dark gunmetal", "tmc_hammertone", (.14, .145, .15), 256, 822, normal=.5)
    M["green"] = c.pmat(PRE + "cast greygreen", "tmc_hammertone", (.36, .41, .33), 256, 823, normal=.5)
    M["teal"] = c.pmat(PRE + "teal paint", "tmc_hammertone", (.15, .38, .38), 256, 824, normal=.5)
    M["red"] = c.pmat(PRE + "reel red", "tmc_hammertone", (.56, .14, .11), 256, 825, normal=.4)
    M["alu"] = c.pmat(PRE + "aluminium", "chrome", (.66, .67, .67), 256, 826, metal=1, rough_scale=1.7, normal=.3)
    M["chrome"] = c.pmat(PRE + "chrome", "chrome", (.74, .74, .72), 256, 827, metal=1, normal=.3)
    M["brass"] = c.pmat(PRE + "brass", "tmc_aged_brass", (.55, .43, .22), 256, 828, metal=1, normal=.3)
    M["wood"] = c.pmat(PRE + "bench wood", "wood_weathered", (.40, .27, .16), 512, 829, normal=.6)
    M["leather"] = c.pmat(PRE + "red leather", "leatherette", (.40, .10, .07), 256, 830, normal=.6)
    M["rubber"] = c.flat(PRE + "black rubber", (.02, .02, .02), 0, .75)
    M["grip"] = c.flat(PRE + "black grip", (.03, .028, .026), 0, .45)
    M["lens"] = c.flat(PRE + "lens glass", (.012, .02, .028), 0, .04)
    M["fresnel"] = c.flat(PRE + "fresnel glass", (.36, .33, .27), .7, .16)
    M["dark"] = c.flat(PRE + "dark cavity", (.01, .01, .01), 0, .9)


def root(v):
    return m.empty(f"{K}.{v}")


def clip(v, action, trigger, label):
    return {"name": f"{K}.{v}:{action}", "trigger": trigger, "label": label}


def knurl(name, loc, r, depth, mat, parent, axis="X", n=28, rib=.0012):
    """Ribbed ring (alternating radius), axis X or Y."""
    verts, faces = [], []
    for s in (-1, 1):
        for i in range(2 * n):
            a = TAU * i / (2 * n)
            rr = r + (rib if i % 2 else 0)
            u, v = rr * math.cos(a), rr * math.sin(a)
            p = (s * depth / 2, u, v) if axis == "X" else (u, s * depth / 2, v)
            verts.append((loc[0] + p[0], loc[1] + p[1], loc[2] + p[2]))
    N = 2 * n
    for i in range(N):
        j = (i + 1) % N
        faces.append((i, j, N + j, N + i))
    faces.append(tuple(range(N - 1, -1, -1)))
    faces.append(tuple(range(N, 2 * N)))
    o = c.mesh(name, verts, faces, mat, parent, uv=.05)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    return o


# ---------------------------------------------------------------- 1 hand-crank camera (generic)

def lobes_outline(c1, r1, c2, r2, n=56):
    cx, cz = (c1[0] + c2[0]) / 2, (c1[1] + c2[1]) / 2
    pts = []
    for i in range(n):
        a = TAU * i / n
        d0, d1 = math.cos(a), math.sin(a)
        best = 0
        for (ox, oz), r in ((c1, r1), (c2, r2)):
            px, pz = cx - ox, cz - oz
            b = px * d0 + pz * d1
            disc = b * b - (px * px + pz * pz - r * r)
            if disc >= 0:
                best = max(best, -b + math.sqrt(disc))
        pts.append((cx + best * d0, cz + best * d1))
    return pts


def crank_camera():
    V = "crank_camera"
    r = root(V)
    g, gd, ch = M["gun"], M["gun_d"], M["chrome"]
    # low long body on a tripod block (lens toward -X, crank side toward the viewer)
    c.blk("tripod block", (-.055, -.04, 0), (.06, .04, .016), gd, r, bev=.003)
    c.blk("body", (-.085, -.05, .016), (.085, .05, .15), g, r, bev=.008)
    c.blk("side door", (-.07, -.0535, .03), (.07, -.049, .136), g, r, bev=.003)
    for x, z in ((-.062, .038), (.062, .038), (-.062, .128), (.062, .128)):
        c.screw("door screw", (x, -.0538, z), .003, ch, r, axis="Y")
    c.cyl("footage window ring", (-.035, -.0545, .11), .013, .004, ch, r, axis="Y", verts=20)
    c.cyl("footage window", (-.035, -.0562, .11), .0095, .001, M["lens"], r, axis="Y", verts=16, bev=0)
    c.blk("door latch", (.04, -.057, .1), (.058, -.0535, .112), ch, r, bev=.0015)
    # thin magazine: two joined circles of different size, rims in bright metal
    C1, R1, C2, R2 = (-.03, .195), .046, (.04, .21), .064
    c.prism("magazine", lobes_outline(C1, R1, C2, R2), .07, [g], r, plane="XZ", loc=(0, .008, 0), bev=.004)
    for (cx, cz), rr in ((C1, R1), (C2, R2)):
        for y in (-.027, .043):
            c.rim("magazine rim", rr - .002, .0016, M["alu"], r, loc=(cx, y, cz), axis="Y", segs=40, sides=5)
        c.cyl("magazine hub", (cx, -.0275, cz), .009, .004, ch, r, axis="Y", verts=14)
    c.blk("magazine throat", (-.05, -.027, .148), (.06, .043, .168), g, r, bev=.003)
    # leather carry strap between two lugs
    for x in (-.03, .05):
        c.blk("strap lug", (x - .008, -.004, .245 if x < 0 else .272), (x + .008, .02, .252 if x < 0 else .279),
              ch, r, bev=.0015)
    pts = c.spline([(-.03, .008, .25), (-.015, .008, .285), (.012, .008, .298), (.04, .008, .298), (.05, .008, .278)], 5)
    c.ribbon("carry strap", pts, [(0, 1, 0)] * len(pts), .02, M["leather"], r, tile=.04)
    pts2 = [(p[0], p[1], p[2] - .003) for p in pts]
    c.ribbon("carry strap under", pts2[::-1], [(0, 1, 0)] * len(pts2), .02, M["leather"], r, tile=.04)
    # lens on a square front plate
    c.blk("lens plate", (-.092, -.036, .07), (-.084, .036, .142), gd, r, bev=.003)
    c.lathe("lens barrel", [(.029, -.092), (.029, -.108), (.033, -.11), (.033, -.13), (.03, -.132), (.03, -.146),
                            (.037, -.149), (.037, -.168), (.033, -.168), (.029, -.156)], gd, r, segs=28,
            loc=(0, 0, .106), axis="X")
    c.lathe("lens rings", [(.0335, -.113), (.034, -.118), (.0335, -.123)], ch, r, segs=28, loc=(0, 0, .106), axis="X")
    c.lathe("lens front ring", [(.0375, -.15), (.038, -.158), (.0375, -.167)], ch, r, segs=28, loc=(0, 0, .106),
            axis="X")
    c.cyl("lens glass", (-.155, 0, .106), .0295, .002, M["lens"], r, axis="X", verts=24, bev=0)
    # side finder tube
    c.blk("finder", (-.075, -.066, .132), (.0, -.05, .152), gd, r, bev=.003)
    c.blk("finder front", (-.079, -.068, .13), (-.073, -.048, .154), ch, r, bev=.0015)
    c.blk("finder glass", (-.0795, -.064, .134), (-.0785, -.052, .15), M["lens"], r, bev=0)
    # folding crank on the side
    CX, CZ = .028, .068
    c.cyl("crank boss", (CX, -.056, CZ), .02, .006, gd, r, axis="Y", verts=24)
    ck = m.empty(f"{K}.{V}.crank", (CX, -.059, CZ), r)
    c.cyl("crank hub", (0, -.004, 0), .013, .01, ch, ck, axis="Y", verts=20, bev=.002)
    A = RAD(-38)
    ex, ez = math.cos(A) * .062, math.sin(A) * .062
    arm = m.box("crank arm", (0, 0, 0), (.072, .005, .012), ch, None, bev=.002, uv=.05)
    arm.matrix_basis = Matrix.Translation((ex / 2, -.0085, ez / 2)) @ Matrix.Rotation(-A, 4, "Y")
    arm.parent = ck
    c.cyl("fold knuckle", (ex, -.011, ez), .0065, .012, ch, ck, axis="Y", verts=14)
    c.cyl("grip stem", (ex, -.022, ez), .0035, .014, ch, ck, axis="Y", verts=10, bev=0)
    c.lathe("crank grip", [(.0065, -.028), (.0095, -.032), (.0105, -.05), (.0092, -.066), (.006, -.07), (.001, -.071)],
            M["grip"], ck, segs=18, loc=(ex, 0, ez), axis="Y")
    n = f"{K}.{V}:crank"
    m.anim(ck, "rotation_euler", [(1, (0, 0, 0)), (17, (0, -TAU * 2 / 3, 0)), (33, (0, -TAU * 4 / 3, 0)),
                                  (49, (0, -TAU * 2, 0))], n)
    return r


# ---------------------------------------------------------------- 2 director's viewfinder

def director_finder():
    V = "director_finder"
    r = root(V)
    body = m.empty(f"{K}.{V}.body", (0, 0, .04), r, rot=(0, RAD(2.3), RAD(30)))
    L = dict(segs=32, axis="X")
    c.lathe("cone", [(.0345, -.02), (.0345, -.012), (.033, -.01), (.0205, .105), (.0215, .107), (.0215, .112)],
            M["teal"], body, **L)
    c.lathe("front collar", [(.033, -.034), (.0365, -.032), (.0365, -.02), (.0345, -.019)], M["alu"], body, **L)
    c.lathe("rear collar", [(.0215, .112), (.0235, .113), (.0235, .121), (.021, .122)], M["chrome"], body, **L)
    sl = m.empty(f"{K}.{V}.sleeve", (0, 0, 0), body)
    c.lathe("sleeve", [(.0325, -.03), (.0325, -.08), (.037, -.082), (.037, -.096), (.0405, -.098), (.0405, -.116),
                       (.037, -.118), (.035, -.116), (.035, -.04)], M["alu"], sl, **L)
    c.cyl("front element", (-.045, 0, 0), .0348, .002, M["lens"], sl, axis="X", verts=24, bev=0)
    er = m.empty(f"{K}.{V}.eye_ring", (.131, 0, 0), body)
    knurl("eyepiece ring", (0, 0, 0), .0262, .018, M["grip"], er, axis="X", n=30)
    c.lathe("eyecup", [(.022, .14), (.0235, .142), (.027, .158), (.0275, .164), (.025, .165), (.019, .15)],
            M["rubber"], body, **L)
    c.cyl("eye lens", (.149, 0, 0), .0192, .002, M["lens"], body, axis="X", verts=20, bev=0)
    n = f"{K}.{V}:telescope"
    m.anim(sl, "location", [(1, (0, 0, 0)), (14, (-.032, 0, 0)), (26, (-.032, 0, 0)), (40, (0, 0, 0))], n)
    m.anim(er, "rotation_euler", [(1, (0, 0, 0)), (14, (RAD(70), 0, 0)), (26, (RAD(70), 0, 0)), (40, (0, 0, 0))], n)
    return r


# ---------------------------------------------------------------- 3 rewind bench

def reel_flange(name, R, thick, mat, parent, y, holes):
    if holes == "round":
        return holed_disc(name, R, [(R * .56 * math.cos(TAU * k / 6 + .5), R * .56 * math.sin(TAU * k / 6 + .5), R * .2)
                                    for k in range(6)], thick, mat, parent, y)
    radii = [R * k for k in (.1, .16, .24, .32, .4, .5, .6, .7, .8, .88, .94, 1.0)]
    nang = 72
    angles = [TAU * i / nang for i in range(nang)]
    if holes == "round":
        cs = [(R * .56 * math.cos(TAU * k / 6), R * .56 * math.sin(TAU * k / 6)) for k in range(6)]

        def hole(rm, a):
            x, z = rm * math.cos(a), rm * math.sin(a)
            return any(math.hypot(x - cx, z - cz) < R * .205 for cx, cz in cs)
    else:
        def hole(rm, a):
            if not (R * .25 < rm < R * .86):
                return False
            ph = (a % (TAU / 6)) / (TAU / 6)
            return .1 < ph < .9
    return c.polar_disc(name, radii, angles, hole, thick, mat, parent, loc=(0, y, 0), axis="Y", uvsize=.09)


def holed_disc(name, R, holes, thick, mat, parent, y, n=56, nh=18):
    """Flange with true round holes (2D polygon with hole loops, tessellated, then solidified). Axis Y."""
    from mathutils.geometry import tessellate_polygon
    import bmesh
    loops = [[Vector((R * math.cos(TAU * i / n), R * math.sin(TAU * i / n), 0)) for i in range(n)]]
    for cx, cz, rh in holes:
        loops.append([Vector((cx + rh * math.cos(-TAU * i / nh), cz + rh * math.sin(-TAU * i / nh), 0))
                      for i in range(nh)])
    flat = [p for lp in loops for p in lp]
    tris = tessellate_polygon(loops)
    verts = [(p.x, y, p.y) for p in flat]
    o = c.mesh(name, verts, [tuple(t) for t in tris], mat, parent, uvs=[(.5 + p.x / .09, .5 + p.y / .09) for p in flat])
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    sm = o.modifiers.new("thickness", "SOLIDIFY")
    sm.thickness = thick
    sm.offset = 0
    return o


def rewinder(r, V, side, x0, reel_mat, holes):
    gr, ch = M["green"], M["chrome"]
    HZ = .152
    c.blk("stand foot", (x0 - .045, -.03, .04), (x0 + .045, .03, .049), gr, r, bev=.002)
    out = [(-.036, .049), (.036, .049), (.05, .095), (.05, .112), (.02, .13), (.016, HZ + .004), (.008, HZ + .016),
           (-.008, HZ + .016), (-.016, HZ + .004), (-.02, .1)]
    c.prism("stand", out, .018, [gr], r, plane="XZ", loc=(x0, .012, 0), bev=.003)
    c.cyl("gear case", (x0, .012, HZ), .024, .026, gr, r, axis="Y", verts=24, bev=.003)
    c.cyl("crank boss", (x0 + .038, .006, .103), .014, .032, gr, r, axis="Y", verts=18, bev=.002)
    c.cyl("spindle", (x0, -.012, HZ), .0045, .05, ch, r, axis="Y", verts=10, bev=0)
    # reel (spins)
    R = .07
    re = m.empty(f"{K}.{V}.reel_{side}", (x0, -.024, HZ), r)
    for y in (-.007, .007):
        reel_flange("reel flange", R, .0014, reel_mat, re, y, holes)
        c.rim("reel rim", R * .985, .0018, reel_mat, re, loc=(0, y, 0), axis="Y", segs=48, sides=5)
    c.cyl("reel hub", (0, 0, 0), R * .2, .014, reel_mat, re, axis="Y", verts=20, bev=.001)
    c.cyl("reel nut", (0, -.0105, 0), .0075, .006, ch, re, axis="Y", verts=6, bev=.001)
    # crank (in front, lower right of the reel)
    ck = m.empty(f"{K}.{V}.crank_{side}", (x0 + .038, -.012, .103), r)
    c.cyl("crank shaft", (0, -.014, 0), .004, .03, ch, ck, axis="Y", verts=10, bev=0)
    A = RAD(-28)
    ex, ez = math.cos(A) * .05, math.sin(A) * .05
    arm = m.box("crank arm", (0, 0, 0), (.062, .005, .011), ch, None, bev=.002, uv=.05)
    arm.matrix_basis = Matrix.Translation((ex / 2, -.03, ez / 2)) @ Matrix.Rotation(-A, 4, "Y")
    arm.parent = ck
    c.cyl("crank hub", (0, -.03, 0), .009, .008, ch, ck, axis="Y", verts=14, bev=.001)
    c.lathe("crank grip", [(.004, -.033), (.0075, -.036), (.0085, -.052), (.007, -.066), (.001, -.068)], M["grip"],
            ck, segs=14, loc=(ex, 0, ez), axis="Y")
    return re, ck


def rewind_bench():
    V = "rewind_bench"
    r = root(V)
    wd = M["wood"]
    c.blk("bench board", (-.2, -.042, .018), (.2, .042, .04), wd, r, bev=.003, uv=.3)
    for x in (-.165, .165):
        c.blk("bench foot", (x - .016, -.048, 0), (x + .016, .048, .018), wd, r, bev=.003, uv=.3)
    c.cyl("guide post", (0, 0, .055), .004, .03, M["chrome"], r, verts=10, bev=0)
    c.lathe("guide knob", [(.004, .068), (.0075, .071), (.008, .076), (.005, .081), (.001, .082)], M["chrome"], r,
            segs=14)
    n = f"{K}.{V}:rewind"
    for side, x0, mat, holes in (("l", -.115, M["alu"], "round"), ("r", .105, M["red"], "spoke")):
        re, ck = rewinder(r, V, side, x0, mat, holes)
        m.anim(ck, "rotation_euler", [(1, (0, 0, 0)), (17, (0, -TAU * 2 / 3, 0)), (33, (0, -TAU * 4 / 3, 0)),
                                      (49, (0, -TAU * 2, 0))], n)
        m.anim(re, "rotation_euler", [(1, (0, 0, 0)), (17, (0, TAU, 0)), (33, (0, TAU * 2, 0)),
                                      (49, (0, TAU * 3, 0))], n)
    return r


# ---------------------------------------------------------------- 4 fresnel spotlight

def fresnel_spot():
    V = "fresnel_spot"
    r = root(V)
    g, gd, ch = M["gun"], M["gun_d"], M["chrome"]
    PZ = .152                                    # tilt pivot height
    c.blk("base plate", (-.055, -.045, 0), (.055, .045, .008), gd, r, bev=.002)
    c.cyl("spigot", (0, 0, .024), .012, .034, ch, r, verts=16)
    c.cyl("yoke clamp", (0, 0, .046), .018, .014, gd, r, verts=18)
    YX = .09
    c.blk("yoke bottom", (-YX - .003, -.013, .05), (YX + .003, .013, .056), g, r, bev=.002)
    for s in (-1, 1):
        c.blk("yoke arm", (s * YX - .003, -.013, .05), (s * YX + .003, .013, PZ + .016), g, r, bev=.002)
        c.cyl("tilt knob", (s * (YX + .013), 0, PZ), .015, .016, M["grip"], r, axis="X", verts=18, bev=.003)
        knurl("tilt knob ribs", (s * (YX + .013), 0, PZ), .0152, .01, M["grip"], r, axis="X", n=14, rib=.0012)
        c.cyl("tilt bolt", (s * (YX - .006), 0, PZ), .006, .012, ch, r, axis="X", verts=10, bev=0)
    hd = m.empty(f"{K}.{V}.head", (0, 0, PZ), r)
    RH = .072
    c.lathe("housing", [(.03, .092), (.055, .086), (RH, .07), (RH, -.05), (RH + .004, -.052), (RH + .004, -.066),
                        (RH - .004, -.066), (RH - .006, -.058)], g, hd, segs=36, axis="Y")
    c.cyl("rear cap", (0, .09, 0), .031, .006, gd, hd, axis="Y", verts=20)
    for k in range(5):
        y = -.02 + k * .018
        for sx in (-1, 1):
            b = c.blk("vent slot", (-.014, y - .0035, RH - .002), (.014, y + .0035, RH + .0008), M["dark"], None, bev=0)
            b.matrix_basis = Matrix.Rotation(RAD(sx * 22), 4, "Y") @ b.matrix_basis
            b.parent = hd
    pc.polyline_tube("top handle", [(-.04, .05, RH - .004), (-.04, .05, RH + .03), (-.034, .05, RH + .036),
                                    (.034, .05, RH + .036), (.04, .05, RH + .03), (.04, .05, RH - .004)], .004, g, hd,
                     sides=6)
    # fresnel lens: concentric ribs
    prof = [(0, -.064)]
    nr = 8
    for k in range(1, nr + 1):
        rr = (RH - .006) * k / nr
        prof += [(rr - .0015, -.0605), (rr, -.064 if k < nr else -.058)]
    c.lathe("fresnel lens", prof, M["fresnel"], hd, segs=36, axis="Y", smooth=False)
    # barn-door frame + four hinged leaves
    FY = -.068
    FR = RH + .004
    c.lathe("door ring", [(FR - .004, FY + .002), (FR + .003, FY + .002), (FR + .003, FY - .003), (FR - .004, FY - .003)],
            gd, hd, segs=36, axis="Y")
    doors = {}
    T = .0016
    for name, piv, lo, hi, axis, open_a in (
            ("door_l", (-FR, FY - .004, 0), (0, -T, -.055), (.07, 0, .055), "Z", RAD(-118)),
            ("door_r", (FR, FY - .004, 0), (-.07, -T, -.055), (0, 0, .055), "Z", RAD(118)),
            ("door_t", (0, FY - .006, FR), (-.058, -T, -.05), (.058, 0, 0), "X", RAD(-112)),
            ("door_b", (0, FY - .006, -FR), (-.058, -T, 0), (.058, 0, .05), "X", RAD(112))):
        rot = (0, 0, open_a) if axis == "Z" else (open_a, 0, 0)
        e = m.empty(f"{K}.{V}.{name}", piv, hd, rot=rot)
        c.blk("barn door", lo, hi, gd, e, bev=.0006)
        if axis == "Z":
            c.cyl("door hinge", (0, 0, 0), .003, .1, ch, e, verts=8, bev=0)
        else:
            c.cyl("door hinge", (0, 0, 0), .003, .1, ch, e, axis="X", verts=8, bev=0)
        doors[name] = (e, axis, open_a)
    n = f"{K}.{V}:barn_doors"
    for name, (e, axis, a) in doors.items():
        shut = a * .32
        ks = [(1, a), (16, shut), (26, shut), (42, a)]
        m.anim(e, "rotation_euler", [(f, ((0, 0, v) if axis == "Z" else (v, 0, 0))) for f, v in ks], n)
    m.anim(hd, "rotation_euler", [(1, (0, 0, 0)), (16, (RAD(-12), 0, 0)), (26, (RAD(-12), 0, 0)), (42, (0, 0, 0))], n)
    return r


SH = ["shelf", "counter", "table"]
VIEW = {"crank_camera": (-.5, -1.0, .4), "director_finder": (.1, -1.0, .6), "rewind_bench": (.25, -1.0, .4),
        "fresnel_spot": (-.55, -1.0, .35)}
SPECS = [
    ("crank_camera", crank_camera, "hero", "손 크랭크 무비 카메라", SH, ("crank", "click", "크랭크 돌리기"), 1),
    ("director_finder", director_finder, "hero", "디렉터스 뷰파인더", SH, ("telescope", "click", "슬리브 당기기"), 2),
    ("rewind_bench", rewind_bench, "hero", "필름 되감개 받침", SH, ("rewind", "click", "필름 되감기"), 3),
    ("fresnel_spot", fresnel_spot, "hero", "소형 프레넬 조명", SH, ("barn_doors", "click", "반도어 여닫기"), 4),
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
        bpy.context.view_layer.update()
        lo, hi = m.bounds(rt)
        if abs(lo[2]) > 1e-5:                       # rest the object on the ground (tilted finder)
            for ch_ in rt.children:
                ch_.location.z -= lo[2]
        roots.append(rt)
        man[rt.name] = {"label": label, "role": role, "display": disp, "tris": pc.tris(rt), "clips": [clip(v, *cl)]}
    snap = pc.snapshot_parts()
    manifest, step, cols = m.export(KIT, roots, man, meta={"feature": "motion", "source": "image reference c"})
    pc.restore_parts(snap)
    for v in manifest["variants"]:
        print(f"VAR {v['node']:<28} {v['role']:<5} tris={v['tris']:>6} size={v['size']} parts={[p.split('.')[-1] for p in v['parts']]}")
    print("BYTES", manifest["bytes"])
    bpy.context.scene.frame_set(1)
    tc.overview(KIT, roots)
    if "close" in a:
        pc.closeups(KIT, [rt.name for rt in roots], res=(800, 640), samples=24)
    if "vs" in a:
        tc.compare(KIT, "motion", [(rt.name, s[-1], VIEW[s[0]]) for rt, s in zip(roots, SPECS)])


main()
