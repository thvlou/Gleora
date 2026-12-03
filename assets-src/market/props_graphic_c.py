"""GRAPHIC 이미지 레퍼런스 키트 — 인쇄소·화방 물건 4종 (props_graphic_c, IMAGE_ASSETS.md).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_graphic_c.py [-- only=long_stapler nosheet nopreview norender]

레퍼런스: ref_prototype/design/asset-refs/graphic/prop-reference-sheet.png 칸 1~4.
1 긴 팔 스테이플러 (손잡이 누르기, click)        2 크림색 링 제본기 (파란 레버 당기기, click)
3 주물 3공 펀치 (손잡이 누르기, click)           4 크라프트 화통 + 어깨끈 (뚜껑 끼우기, click)
재질 접두사 "graphic c ". 글자·상표 없음.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402,F401
from mathutils import Vector  # noqa: E402
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402
import print_common as pc  # noqa: E402
import props_b_common_guw as cg  # noqa: E402
import ug_c_common as uc  # noqa: E402  (also registers ugt_* presets)
from print_common import P, F  # noqa: E402

KIT, K, PRE = "props_graphic_c", "GRAPHIC", "graphic c "
pi = math.pi
RAD = math.radians
cg.setup()
S = uc.s255

BLUE = P("graphic c slate blue enamel", "print_paint", (.17, .23, .36), 256, 501, normal=.5)
LEVERB = P("graphic c lever blue enamel", "print_paint", (.34, .48, .64), 256, 502, normal=.5)
STEEL = P("graphic c steel", "brushed", (.64, .63, .60), 256, 503, metallic=1, normal=.3)
GRIP = P("graphic c rubber grip", "rubber", (.06, .06, .06), 256, 504, normal=.4)
CREAM = P("graphic c cream enamel", "wu_enamel_steel", (.86, .82, .70), 512, 505, normal=.4)
CAST = P("graphic c cast grey", "wu_hammertone", (.22, .25, .23), 512, 506, normal=.6)
KRAFT = P("graphic c kraft tube", "ugt_kraft", (.66, .50, .33), 512, 507, normal=.5)
ALU = P("graphic c aluminium", "brushed", (.78, .78, .76), 256, 508, metallic=1, normal=.3)
STRAP = P("graphic c webbing", "cloth", (.45, .35, .25), 256, 509, normal=.9)
BAKE = P("graphic c black bakelite", "wu_bakelite", (.03, .028, .026), 256, 510, normal=.3)
HOLE = F("graphic c dark slot", S(14, 14, 14), 0, .8)
TEETH = F("graphic c comb teeth", S(126, 126, 122), .8, .4)
KIN = F("graphic c tube inside", S(120, 96, 66), 0, .85)


def root(v):
    return m.empty(f"{K}.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"{K}.{v}.{p}", loc, parent, rot)


def C(name, c, r, d, mat, parent, axis="Z", verts=16, bev=.0008, uv=.08):
    return m.cyl(name, c, r, d, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv)


# ================================================================ 1 long-reach stapler

def long_stapler():
    v = "long_stapler"
    r = root(v)
    # long steel base rail with a guide rail on top and a stop block at the far end
    pc.blk("base rail", (-.20, -.022, 0), (.215, .022, .011), STEEL, r, bev=.0015, uv=.12)
    pc.blk("guide rail", (-.11, -.009, .011), (.20, .009, .017), STEEL, r, bev=.001, uv=.12)
    pc.blk("guide slot", (-.10, -.002, .0168), (.19, .002, .0173), HOLE, r, bev=0)
    pc.blk("end stop", (.193, -.026, 0), (.217, .026, .026), STEEL, r, bev=.002, uv=.1)
    for x in (-.06, .03, .12):
        for sy in (-1, 1):
            C("rail rivet", (x, sy * .0222, .0055), .0024, .001, STEEL, r, axis="Y", verts=8, bev=0)
    # blue foot + anvil under the head
    pc.blk("foot", (-.222, -.03, 0), (-.16, .03, .015), BLUE, r, bev=.003, uv=.1)
    pc.blk("anvil", (-.21, -.011, .015), (-.184, .011, .017), STEEL, r, bev=.0006, uv=.05)
    # column and chunky head
    pc.blk("column", (-.166, -.014, .011), (-.138, .014, .078), STEEL, r, bev=.0015, uv=.08)
    pc.prism("head", [(-.213, .036), (-.204, .027), (-.136, .036), (-.128, .088), (-.15, .104), (-.2, .096),
                      (-.213, .074)], -.021, .021, BLUE, r, bev=.003, axis="Y", uv=.08)
    pc.blk("magazine", (-.209, -.011, .022), (-.15, .011, .037), STEEL, r, bev=.001, uv=.06)
    pc.blk("driver", (-.2065, -.008, .0175), (-.2035, .008, .026), STEEL, r, bev=0, uv=.05)
    for sy in (-1, 1):
        C("head rivet", (-.19, sy * .0212, .06), .003, .0012, STEEL, r, axis="Y", verts=10, bev=0)
    px, pz = -.14, .098
    C("pivot pin", (px, 0, pz), .006, .05, STEEL, r, axis="Y", verts=14)
    # lever handle (raised at rest), black ribbed grip
    REST = -.5
    hd = part(v, "handle", (px, 0, pz), r, rot=(0, REST, 0))
    pc.prism("lever arm", [(-.016, -.012), (.15, -.007), (.168, .004), (.15, .016), (.0, .02), (-.016, .012)],
             -.0155, .0155, BLUE, hd, bev=.002, axis="Y", uv=.08)
    pc.prism("grip", [(.058, -.012), (.176, -.01), (.187, .004), (.176, .022), (.058, .025)], -.0195, .0195, GRIP, hd,
             bev=.005, seg=3, axis="Y", uv=.06)
    for k in range(8):
        x = .068 + k * .0135
        pc.blk("grip rib", (x, -.02, .0215), (x + .0055, .02, .0262), GRIP, hd, bev=.0012, uv=.05)
    m.anim(hd, "rotation_euler", [(1, (0, REST, 0)), (6, (0, -.1, 0)), (9, (0, -.1, 0)), (18, (0, REST, 0))],
           f"{K}.{v}:staple")
    return r


# ================================================================ 2 comb-binding machine

def comb_binder():
    v = "comb_binder"
    r = root(v)
    pc.blk("base", (-.15, -.12, .008), (.15, .12, .06), CREAM, r, bev=.008, uv=.12)
    pc.blk("housing", (-.142, .0, .055), (.142, .116, .12), CREAM, r, bev=.008, uv=.12)
    for sx in (-1, 1):
        for sy in (-1, 1):
            C("foot", (sx * .125, sy * .095, .004), .012, .008, BAKE, r, verts=14)
    # punch throat on the deck + paper-edge tick row
    pc.blk("punch throat", (-.122, -.03, .0597), (.122, -.019, .0603), HOLE, r, bev=0)
    for k in range(21):
        x = -.11 + k * .011
        pc.blk("deck slot", (x - .0022, -.062, .0597), (x + .0022, -.059, .0603), HOLE, r, bev=0)
    # exposed comb teeth in a dark recess at the foot of the housing
    pc.blk("comb recess", (-.118, -.0012, .0605), (.118, .001, .1), HOLE, r, bev=0)
    for k in range(22):
        x = -.1113 + k * .0106
        pc.blk("comb tooth", (x - .0016, -.0065, .0605), (x + .0016, -.001, .095), TEETH, r, bev=.0006, uv=.04)
    pc.blk("comb bar", (-.118, -.008, .0605), (.118, -.0015, .0665), TEETH, r, bev=.0008, uv=.05)
    # side hub + blue pivoting lever with a black handle
    hx, hy, hz = .15, .058, .088
    C("hub", (hx + .005, hy, hz), .017, .012, STEEL, r, axis="X", verts=24)
    REST = -.12
    lv = part(v, "lever", (hx + .014, hy, hz), r, rot=(REST, 0, 0))
    pc.prism("lever arm", [(-.02, -.024), (.02, -.024), (.015, .2), (-.015, .2)], 0, .007, LEVERB, lv, bev=.002,
             axis="X", uv=.08)
    C("lever boss", (.0045, 0, 0), .025, .01, LEVERB, lv, axis="X", verts=28, bev=.0015)
    C("boss cap", (.0105, 0, 0), .011, .003, STEEL, lv, axis="X", verts=16)
    C("handle", (-.04, 0, .188), .0145, .088, BAKE, lv, axis="X", verts=20, bev=.003)
    for k in range(7):
        C("handle rib", (-.076 + k * .0105, 0, .188), .0155, .0038, BAKE, lv, axis="X", verts=20, bev=.0008)
    m.anim(lv, "rotation_euler", [(1, (REST, 0, 0)), (10, (1.25, 0, 0)), (14, (1.25, 0, 0)), (26, (REST, 0, 0))],
           f"{K}.{v}:pull")
    return r


# ================================================================ 3 heavy cast paper punch

def hole_punch_heavy():
    v = "hole_punch_heavy"
    r = root(v)
    w.extrude("base", w.rrect(.264, .176, .014, 3), "Z", 0, .018, CAST, r, bev=.004, uv=.07)
    pc.blk("deck", (-.118, -.068, .018), (.118, .05, .0225), CAST, r, bev=.002, uv=.07)
    PX_ = (-.072, 0.0, .072)
    for x in PX_:
        w.disk("die hole", .0085, HOLE, r, loc=(x, -.012, .0228), axis="Z", segs=16)
        w.disk("front hole", .0055, HOLE, r, loc=(x, -.052, .0228), axis="Z", segs=12)
    # cheeks carrying the hinge
    for sx in (-1, 1):
        x0 = sx * .106
        pc.prism("cheek", [(-.04, .018), (.056, .018), (.056, .08), (.04, .1), (.014, .1), (-.04, .05)], x0 - .009,
                 x0 + .009, CAST, r, bev=.003, axis="X", uv=.07)
    py, pz = .03, .086
    C("hinge axle", (0, py, pz), .0058, .262, STEEL, r, axis="X", verts=14)
    for sx in (-1, 1):
        C("axle cap", (sx * .1335, py, pz), .0105, .005, STEEL, r, axis="X", verts=18, bev=.0012)
    # springs and guide sleeves (static); ram with three punch heads (moves down)
    for x in PX_:
        C("guide sleeve", (x, -.012, .03), .0105, .015, STEEL, r, verts=16)
        w.sweep("spring", w.helix((x, -.012, .037), (x, -.012, .062), .0105, 3.5, 9), .0014, STEEL, r, segs=5)
    ram = part(v, "ram", (0, -.012, .062), r)
    pc.blk("ram beam", (-.098, -.02, 0), (.098, .026, .02), CAST, ram, bev=.003, uv=.07)
    for x in PX_:
        C("punch head", (x, 0, -.012), .0075, .03, STEEL, ram, verts=14)
        C("punch collar", (x, 0, .001), .0125, .004, STEEL, ram, verts=18)
    # hinged handle: two arms + broad grip bar; rest angle baked into geometry (part rotation 0 at rest)
    REST = -.72
    hd = part(v, "handle", (0, py, pz), r)
    ca, sa = math.cos(REST), math.sin(REST)

    def rx(y, z):
        return (y * ca - z * sa, y * sa + z * ca)

    for sx in (-1, 1):
        y, z = rx(-.068, .0)
        m.box("handle arm", (sx * .124, y, z), (.014, .168, .026), CAST, hd, bev=.003, rot=(REST, 0, 0), uv=.07)
        C("arm boss", (sx * .124, 0, 0), .017, .014, CAST, hd, axis="X", verts=22, bev=.002)
    y, z = rx(-.15, .002)
    m.box("grip bar", (0, y, z), (.256, .046, .018), CAST, hd, bev=.005, rot=(REST, 0, 0), uv=.07)
    y, z = rx(-.03, -.004)
    m.box("press bar", (0, y, z), (.24, .018, .012), CAST, hd, bev=.003, rot=(REST, 0, 0), uv=.07)
    n = f"{K}.{v}:press"
    m.anim(hd, "rotation_euler", [(1, (0, 0, 0)), (7, (.5, 0, 0)), (10, (.5, 0, 0)), (20, (0, 0, 0))], n)
    m.anim(ram, "location", [(1, (0, -.012, .062)), (7, (0, -.012, .05)), (10, (0, -.012, .05)),
                             (20, (0, -.012, .062))], n)
    return r


# ================================================================ 4 kraft poster tube with strap

def strap_mesh(name, ctrl, width, mat, parent):
    """Webbing along (position, surface normal) control points; width axis = tangent × normal."""
    pos = cg.catmull([c[0] for c in ctrl], 5, closed=False)
    nor = cg.catmull([c[1] for c in ctrl], 5, closed=False)
    P_ = [Vector(p) for p in pos]
    verts, uvs, faces = [], [], []
    acc = 0.0
    side = None
    for i, p in enumerate(P_):
        t = (P_[min(i + 1, len(P_) - 1)] - P_[max(i - 1, 0)]).normalized()
        s = t.cross(Vector(nor[i]).normalized())
        s = s.normalized() if s.length > 1e-6 else side
        if side is not None and s.dot(side) < 0:
            s = -s
        side = s
        if i:
            acc += (p - P_[i - 1]).length
        verts += [tuple(p - s * width / 2), tuple(p + s * width / 2)]
        uvs += [(0, acc / width), (1, acc / width)]
    for i in range(len(P_) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    o = pc.mesh(name, verts, faces, mat, parent, uvs=uvs, smooth=True)
    sd = o.modifiers.new("solid", "SOLIDIFY")
    sd.thickness = .0018
    return o


def poster_tube_strap():
    v = "poster_tube_strap"
    r = root(v)
    R, L = .043, .46
    x0, zc = -L / 2, R + .0026
    w.lathe("tube", [(R, 0), (R, L)], KRAFT, r, loc=(x0, 0, zc), axis="X", segs=40, cap=False, uv=.2)
    w.lathe("tube inside", [(R - .004, .14), (R - .004, 0), (R, 0)], KIN, r, loc=(x0, 0, zc), axis="X", segs=32,
            cap=False)
    w.disk("tube dark", R - .004, HOLE, r, loc=(x0 + .14, 0, zc), axis="-X", segs=24)
    # threaded aluminium collar at the open end, closed aluminium end cap at the other
    thr = [(R - .003, -.004), (R + .0012, -.004)]
    for k in range(5):
        thr += [(R + .0026, -.003 + k * .0042), (R + .0012, -.001 + k * .0042)]
    thr += [(R + .0022, .022), (R + .0022, .03), (R + .0004, .031)]
    w.lathe("thread collar", thr, ALU, r, loc=(x0, 0, zc), axis="X", segs=36, cap=False, uv=.08)
    w.lathe("end cap", [(0, 0), (R * .9, 0), (R + .0022, .003), (R + .0022, .024), (R + .0004, .025)], ALU, r,
            loc=(-x0 + .004, 0, zc), axis="-X", segs=36, cap=False, uv=.08)
    # strap bands + D-rings
    XA, XB = -.146, .176
    for xb in (XA, XB):
        w.lathe("strap band", [(R + .0006, 0), (R + .0022, .001), (R + .0022, .013), (R + .0006, .014)], STEEL, r,
                loc=(xb - .007, 0, zc), axis="X", segs=32, cap=False, uv=.06)
        m.torus("d ring", (xb, -.004, 2 * R + .0096), .0095, .0014, STEEL, r, axis="X", seg=14, uv=.03)
    ctrl = [((XA, -.004, 2 * R + .0145), (0, 0, 1)), ((XA, -.03, 2 * R - .001), (0, -.55, .83)),
            ((XA, -.047, R), (0, -1, 0)), ((XA, -.052, .014), (0, -1, .15)), ((XA + .004, -.078, .0025), (0, 0, 1)),
            ((-.105, -.108, .0025), (0, 0, 1)), ((-.02, -.126, .0025), (0, 0, 1)), ((.075, -.122, .0025), (0, 0, 1)),
            ((.14, -.104, .0025), (0, 0, 1)), ((XB - .004, -.078, .0025), (0, 0, 1)), ((XB, -.052, .014), (0, -1, .15)),
            ((XB, -.047, R), (0, -1, 0)), ((XB, -.03, 2 * R - .001), (0, -.55, .83)),
            ((XB, -.004, 2 * R + .0145), (0, 0, 1))]
    strap_mesh("strap", ctrl, .024, STRAP, r)
    # slide buckle on the strap
    pc.blk("buckle bar a", (.056, -.141, .003), (.086, -.137, .0062), STEEL, r, bev=.0008, uv=.04)
    pc.blk("buckle bar b", (.056, -.108, .003), (.086, -.104, .0062), STEEL, r, bev=.0008, uv=.04)
    pc.blk("buckle bar c", (.056, -.141, .003), (.0595, -.104, .0062), STEEL, r, bev=.0008, uv=.04)
    pc.blk("buckle bar d", (.0825, -.141, .003), (.086, -.104, .0062), STEEL, r, bev=.0008, uv=.04)
    pc.blk("buckle slide", (.069, -.141, .0045), (.073, -.104, .0072), STEEL, r, bev=.0008, uv=.04)
    # loose screw cap lying next to the open end (click: lifts, turns and seats on the thread, then comes back)
    DX, DY = .058, .047                      # footprint centre → root origin
    for o in r.children:
        o.location.x += DX
        o.location.y += DY
    sh = lambda p: (p[0] + DX, p[1] + DY, p[2])
    A = sh((x0 - .075, -.062, 0))
    cap = part(v, "cap", A, r)
    w.lathe("cap", [(0, 0), (R + .003, 0), (R + .0046, .0018), (R + .0046, .024), (R + .0032, .024),
                    (R + .0032, .003), (0, .003)], ALU, cap, segs=40, cap=False, uv=.08)
    for k in range(3):
        w.lathe("cap grip ring", [(R + .0046, .006 + k * .005), (R + .0056, .0072 + k * .005),
                                  (R + .0046, .0084 + k * .005)], ALU, cap, segs=40, cap=False, uv=.08)
    ON = sh((x0 - .006, 0, zc))
    OFF = sh((x0 - .04, 0, zc))
    UP = sh((x0 - .07, -.04, .075))
    pc.anim_multi(cap, {
        "location": [(1, A), (8, UP), (14, OFF), (20, ON), (28, ON), (34, OFF), (40, UP), (48, A)],
        "rotation_euler": [(1, (0, 0, 0)), (8, (0, .7, 0)), (14, (0, pi / 2, 0)), (20, (0, pi / 2, 0)),
                           (28, (0, pi / 2, 0)), (34, (0, pi / 2, 0)), (40, (0, .7, 0)), (48, (0, 0, 0))],
    }, f"{K}.{v}:cap")
    return r


SPECS = [
    ("long_stapler", long_stapler, "hero", "긴 팔 스테이플러", ["shelf", "counter", "table"],
     [("staple", "click", "찍기")]),
    ("comb_binder", comb_binder, "hero", "링 제본기", ["shelf", "counter", "table"], [("pull", "click", "레버 당기기")]),
    ("hole_punch_heavy", hole_punch_heavy, "hero", "주물 3공 펀치", ["shelf", "counter", "table"],
     [("press", "click", "누르기")]),
    ("poster_tube_strap", poster_tube_strap, "hero", "어깨끈 화통", ["shelf", "counter", "table"],
     [("cap", "click", "뚜껑 끼우기")]),
]
CELLS = [(1, "GRAPHIC.long_stapler", (-.35, -1.0, .45)), (2, "GRAPHIC.comb_binder", (.5, -1.0, .42)),
         (3, "GRAPHIC.hole_punch_heavy", (-.3, -1.0, .42)), (4, "GRAPHIC.poster_tube_strap", (-.45, -1.0, .5))]

cg.run(KIT, K, PRE, SPECS, meta={"shop": "GRAPHIC", "supplement_of": "props_graphic",
                                 "reference": "asset-refs/graphic/prop-reference-sheet.png 1-4"},
       poses=[("long_stapler", 7, "_down"), ("comb_binder", 12, "_pulled"), ("hole_punch_heavy", 8, "_pressed"),
              ("poster_tube_strap", 24, "_capped")])
if "norender" not in cg.args():
    uc.props_compare(KIT, "graphic", CELLS)
print("GRAPHIC_C_DONE", flush=True)
