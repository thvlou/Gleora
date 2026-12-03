"""UI 이미지 레퍼런스 키트 — 계기·스위치 부품상 물건 4종 (props_ui_c, IMAGE_ASSETS.md).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_ui_c.py [-- only=estop_box nosheet nopreview norender]

레퍼런스: ref_prototype/design/asset-refs/ui/prop-reference-sheet.png 칸 1~4.
1 비상 정지 버튼함 (빨간 버섯 버튼 누르기, click)
2 쌍 VU 미터 패널 (바늘 흔들기, click)
3 7세그먼트 표시 기판 (토글로 켜면 "88" 세그먼트가 켜짐, toggle) — 이미지 예외로 숫자 8 모양만 쓴다
4 베이클라이트 로터리 선택 스위치 (레버 돌리기, click)
재질 접두사 "ui c ". 글자·상표 없음.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402
import print_common as pc  # noqa: E402
import props_b_common_guw as cg  # noqa: E402
import ug_c_common as uc  # noqa: E402

KIT, K, PRE = "props_ui_c", "UI", "ui c "
pi = math.pi
cg.setup()

# ---------------------------------------------------------------- materials (reference: grey-green hammertone,
# black bakelite, crazed red cap, nickel, cream ceramic, olive PCB)
HAM = w.PBR("ui c grey-green hammertone", "hammertone", (.45, .49, .44), seed=301, size=512, normal=.5)
HAM2 = w.PBR("ui c panel hammertone", "hammertone", (.46, .49, .44), seed=302, size=512, normal=.45)
BLK = w.PBR("ui c black bakelite", "bakelite", (.032, .03, .028), seed=303, size=256, normal=.3)
REDCAP = w.PBR("ui c red cap", "crackle", (.60, .12, .08), seed=304, size=256, normal=.4)
NICKEL = w.PBR("ui c nickel", "chrome", (.70, .69, .66), seed=305, size=256, metallic=1.0, normal=.3)
BRASS = w.PBR("ui c brass", "brass", None, seed=306, size=256, metallic=1.0, normal=.3)
PORC = w.PBR("ui c cream ceramic", "porcelain", (.86, .82, .70), seed=307, size=256, normal=.3)
PCBE = w.PBR("ui c pcb edge", "pcb", (.30, .36, .14), seed=308, size=256, normal=.3)
ALU = w.PBR("ui c aluminium", "brushed", (.70, .70, .68), seed=309, size=256, metallic=1.0, normal=.3)
NEEDLE = w.FLAT("ui c needle black", (.02, .02, .02), 0, .45)
GLASS = w.FLAT("ui c glass", (.86, .88, .86), 0, .04, alpha=.12)
HOLE = w.FLAT("ui c hole black", (.012, .012, .012), 0, .8)
SEGBODY = w.FLAT("ui c display body", (.05, .05, .052), 0, .5)
SEGLIT = w.FLAT("ui c segment lit", (1.0, .22, .06), 0, .3, emission=((1.0, .22, .06), 6.0))
BLUEPL = w.FLAT("ui c blue trimmer", uc.s255(40, 90, 175), 0, .35)
WHITE = w.FLAT("ui c white", (.88, .86, .80), 0, .45)
TAN = w.FLAT("ui c resistor tan", uc.s255(196, 170, 128), 0, .5)
BAND = w.FLAT("ui c resistor band", uc.s255(110, 50, 30), 0, .5)
LEAD = w.FLAT("ui c tinned lead", (.75, .75, .72), 1.0, .3)

AT = w.Atlas("ui c print atlas", 1024, bg=(.5, .5, .5), rough=.55, normal=.5)
INK = (.05, .05, .05)
rng = np.random.default_rng(31)


def B(name, c, s, mat, parent, bev=.0015, rot=(0, 0, 0), uv=.12):
    return m.box(name, c, s, mat, parent, bev, rot, uv)


def C(name, c, r, d, mat, parent, axis="Z", verts=16, bev=.0008, uv=.1):
    return m.cyl(name, c, r, d, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv)


def root(v):
    return m.empty(f"{K}.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"{K}.{v}.{p}", loc, parent, rot)


def knurl_ring(name, loc, r0, r1, z0, z1, n, mat, parent, axis_z=True):
    """Vertical knurled band (alternating radius columns) around local Z at loc."""
    verts, faces = [], []
    for k in range(2 * n):
        a = 2 * pi * k / (2 * n)
        rr = r1 if k % 2 else r0
        for z in (z0, z1):
            verts.append((loc[0] + rr * math.cos(a), loc[1] + rr * math.sin(a), loc[2] + z))
    N = 2 * n
    for k in range(N):
        j = (k + 1) % N
        faces.append((2 * k, 2 * j, 2 * j + 1, 2 * k + 1))
    return pc.mesh(name, verts, faces, mat, parent, smooth=False, uv=.03)


# ================================================================ 1 emergency stop box

def estop_box():
    v = "estop_box"
    r = root(v)
    S, Hh, z0 = .086, .075, .006
    B("housing", (0, 0, z0 + Hh / 2), (S, S, Hh), HAM, r, bev=.004, uv=.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            C("foot", (sx * .034, sy * .034, z0 / 2), .0065, z0, BLK, r, verts=12)
    zt = z0 + Hh
    w.screws("lid screw", [(sx * .0345, sy * .0345, zt) for sx in (-1, 1) for sy in (-1, 1)], .0034, NICKEL, r,
             axis="Z", h=.0012)
    # cable knockout boss on the right side (as in the reference)
    w.lathe("knockout", [(.0135, 0), (.0135, .0016), (.0118, .0026), (.0, .0026)], HAM, r, loc=(S / 2, 0, z0 + .036),
            axis="X", segs=24)
    # collar: flange, knurled nickel ring, inner sleeve
    w.lathe("flange", [(.0255, 0), (.0255, .0025), (.0235, .0035), (.0, .0035)], NICKEL, r, loc=(0, 0, zt), segs=40)
    knurl_ring("knurl", (0, 0, zt), .0228, .0242, .0035, .0135, 30, NICKEL, r)
    w.lathe("knurl top", [(.0242, .0135), (.0185, .0135)], NICKEL, r, loc=(0, 0, zt), segs=30, cap=False)
    w.lathe("sleeve", [(.0185, .0135), (.0185, .0195), (.0172, .0215), (.0145, .0215)], NICKEL, r, loc=(0, 0, zt),
            segs=32)
    w.lathe("bore", [(.0145, .0215), (.0145, .016)], HOLE, r, loc=(0, 0, zt), segs=24, cap=False)
    # plunger (moves down when pressed)
    pz = zt + .0215
    pl = part(v, "plunger", (0, 0, pz), r)
    w.lathe("stem", [(.0136, -.006), (.0136, .011)], REDCAP, pl, segs=28, cap=False)
    w.lathe("mushroom cap", [(.0136, .0105), (.026, .0115), (.0318, .0135), (.0336, .017), (.0334, .022),
                             (.0305, .029), (.0245, .0345), (.015, .0378), (.0, .0388)], REDCAP, pl, segs=44)
    m.anim(pl, "location", [(1, (0, 0, pz)), (4, (0, 0, pz - .0095)), (11, (0, 0, pz - .0095)), (17, (0, 0, pz))],
           f"{K}.{v}:press")
    return r


# ================================================================ 2 twin VU meter panel

def vu_face(cv):
    """Blank cream meter face: tick arc, a thin scale line and a dark lower band with the hub — no numbers."""
    W_, H_ = cv.W, cv.H
    cv.fill((.86, .82, .70), rough=.6)
    px, py = W_ / 2, H_ * 1.08               # pivot below the window
    R = H_ * .92
    cv.arc(px, py, R * .78, -44, 44, 2.0, INK)
    cv.ticks(px, py, R * .78, R * .85, -44, 44, 21, 1.5, INK, major=5, r_major=R * .74, wmaj=2.4)
    cv.arc(px, py, R * .70, 14, 44, 3.2, (.55, .12, .06))
    cv.rect(0, H_ * .83, W_, H_, (.06, .06, .06), rough=.5)
    cv.disk(px, H_ * .86, H_ * .11, (.03, .03, .03))
    cv.grime(np.random.default_rng(int(W_)), .16, cells=4)


def twin_vu_panel():
    v = "twin_vu_panel"
    r = root(v)
    PW, PH, T = .25, .132, .003
    w.extrude("panel", w.rrect(PW, PH, .006, 3, cy=PH / 2), "Y", 0, T, HAM2, r, bev=.0008, uv=.06)
    for sx in (-1, 1):
        for zz in (.011, PH - .011):
            w.disk("mount hole", .0036, HOLE, r, loc=(sx * (PW / 2 - .011), -.0002, zz), axis="-Y", segs=14)
            w.lathe("hole rim", [(.0048, 0), (.0048, .0004), (.0036, .0006)], NICKEL, r,
                    loc=(sx * (PW / 2 - .011), 0, zz), axis="-Y", segs=14, cap=False)
    zc = .068
    BW, BH, WW, WH = .106, .098, .084, .066
    for k, sx in enumerate((-1, 1)):
        x = sx * .0585
        cv, uvr = AT.region(f"vu{k}", 360, 283)
        vu_face(cv)
        outer = [(x + a, zc + b) for a, b in w.rrect(BW, BH, .007, 3)]
        inner = [(x + a, zc + .007 + b) for a, b in w.rrect(WW, WH, .004, 3)]
        w.bezel("bezel", outer, inner, -.013, 0, BLK, r, inner_y=-.010, uv=.1)
        w.quad("dial", (x, -.0035, zc + .007), WW, WH, AT.mat(), r, axis="-Y", uvrect=uvr)
        w.quad("glass", (x, -.0101, zc + .007), WW, WH, GLASS, r, axis="-Y")
        w.screws("bezel screw", [(x + a * .0445, -.013, zc + b * .040) for a in (-1, 1) for b in (-1, 1)], .0024,
                 BLK, r, axis="-Y", h=.001)
        w.screws("zero screw", [(x, -.013, zc - .040)], .0034, NICKEL, r, axis="-Y", h=.0013)
        B("zero slot", (x, -.0145, zc - .040), (.0052, .0006, .0007), HOLE, r, 0)
        # meter can + terminals behind the panel
        C("meter can", (x, T + .016, zc), .033, .032, BLK, r, axis="Y", verts=28)
        for tx in (-.012, .012):
            C("terminal", (x + tx, T + .036, zc - .01), .0028, .01, BRASS, r, axis="Y", verts=8, bev=0)
        # needle: pivot just below the window, swings about Y
        pz = zc + .007 - WH / 2 - .006
        nd = part(v, f"needle_{'l' if sx < 0 else 'r'}", (x, -.0062, pz), r, rot=(0, -.72, 0))
        B("needle", (0, 0, .036), (.0011, .0005, .066), NEEDLE, nd, 0)
        B("needle tail", (0, 0, -.002), (.004, .0006, .008), NEEDLE, nd, 0)
        m.anim(nd, "rotation_euler", [(1, (0, -.72, 0)), (9, (0, .48, 0)), (13, (0, .30, 0)), (17, (0, .40, 0)),
                                      (21, (0, .36, 0)), (34, (0, -.72, 0))], f"{K}.{v}:swing")
    # two bent steel feet behind keep the panel upright
    for sx in (-1, 1):
        B("foot upright", (sx * .085, T + .0012, .022), (.016, .0024, .044), HAM, r, .0006)
        B("foot base", (sx * .085, T + .03, .0012), (.016, .058, .0024), HAM, r, .0006)
    return r


# ================================================================ 3 seven-segment display board

def seg_polys(cx, cz, w_, h_, t, slant=.08):
    """Seven segments of one digit as hexagons in (x, z). Returns {name: [(x, z), ...]}."""
    hw, hh, ht = w_ / 2, h_ / 2, t / 2
    g = t * .18

    def hseg(y):
        x0, x1 = -hw + ht + g, hw - ht - g
        return [(x0 - ht, y), (x0, y - ht), (x1, y - ht), (x1 + ht, y), (x1, y + ht), (x0, y + ht)]

    def vseg(x, y0, y1):
        y0, y1 = y0 + g + ht, y1 - g - ht
        return [(x, y0 - ht), (x + ht, y0), (x + ht, y1), (x, y1 + ht), (x - ht, y1), (x - ht, y0)]

    S = {"a": hseg(hh - ht), "g": hseg(0), "d": hseg(-hh + ht),
         "f": vseg(-hw + ht, 0, hh - ht), "b": vseg(hw - ht, 0, hh - ht),
         "e": vseg(-hw + ht, -hh + ht, 0), "c": vseg(hw - ht, -hh + ht, 0)}
    return {k: [(cx + x + slant * y, cz + y) for x, y in pts] for k, pts in S.items()}


def seg_face(cv, polys_px):
    cv.fill((.07, .07, .075), rough=.35)
    for pts in polys_px.values():
        n = len(pts)
        for i in range(n):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            cv.line(x0, y0, x1, y1, 2.4, (.46, .46, .47))
        cx = sum(p[0] for p in pts) / n
        cy = sum(p[1] for p in pts) / n
        ln = max(abs(pts[0][0] - pts[3][0]), abs(pts[0][1] - pts[3][1]))
        horiz = abs(pts[0][0] - pts[3][0]) > abs(pts[0][1] - pts[3][1])
        if horiz:
            cv.line(cx - ln * .36, cy, cx + ln * .36, cy, 5.5, (.27, .27, .28))
        else:
            cv.line(pts[0][0], pts[0][1] - 3, pts[3][0], pts[3][1] + 3, 5.5, (.27, .27, .28))
    cv.grime(np.random.default_rng(5), .1, cells=3, color=(.2, .2, .2))


def pcb_face(cv, holes_px, pads_px):
    rr = np.random.default_rng(12)
    n = max(cv.H, cv.W)
    g = m.fbm(n, 5, rr, 4)[:cv.H, :cv.W]
    cv.alb[:] = np.array((.30, .36, .15)) * (.78 + .4 * g[..., None])
    cv.rough[:] = .45 + .2 * g
    for k in range(26):                                    # faint traces
        x0, y0 = rr.uniform(0, cv.W), rr.uniform(0, cv.H)
        x1 = x0 + rr.choice([-1, 1]) * rr.uniform(20, 120)
        cv.line(x0, y0, x1, y0, 3, (.33, .42, .17), height=.3)
        cv.line(x1, y0, x1, y0 + rr.uniform(-60, 60), 3, (.33, .42, .17), height=.3)
    for (x, y, rad) in pads_px:                            # gold pads with solder blobs
        cv.disk(x, y, rad, (.70, .55, .24), rough=.3, height=.6)
        cv.disk(x, y, rad * .55, (.72, .72, .70), rough=.25, height=1.0)
    for (x, y, rad) in holes_px:                           # big plated mounting holes
        cv.disk(x, y, rad * 1.7, (.72, .56, .22), rough=.3)
        cv.disk(x, y, rad, (.04, .04, .04), rough=.9, height=-1)
    cv.grime(rr, .22, cells=4, color=(.16, .13, .06))


def seg_display_board():
    v = "seg_display_board"
    r = root(v)
    BW, BH, T, z0 = .172, .096, .0016, .004
    zc = z0 + BH / 2
    cvw, cvh = int(BW * 4000), int(BH * 4000)     # 4 atlas px per mm → 688 x 384 region
    cv, uvr = AT.region("pcb", cvw, cvh)

    def to_px(x, z):
        return ((x + BW / 2) / BW * cvw, (zc + BH / 2 - z) / BH * cvh)

    holes = [to_px(sx * (BW / 2 - .0065), zc + sz * (BH / 2 - .0065)) + (9,) for sx in (-1, 1) for sz in (-1, 1)]
    pads = []
    for k in range(17):
        x = -BW / 2 + .02 + k * .0072
        if x < .062:
            pads.append(to_px(x, zc + BH / 2 - .006) + (5,))
            pads.append(to_px(x, zc - BH / 2 + .006) + (5,))
    for k in range(5):
        pads.append(to_px(.076, zc - .03 + k * .0065) + (4.5,))
    pcb_face(cv, holes, pads)
    w.extrude("board", w.rrect(BW, BH, .0025, 2, cy=zc), "Y", 0, T, PCBE, r, bev=0, uv=.06)
    w.quad("board face", (0, -.0001, zc), BW, BH, AT.mat(), r, axis="-Y", uvrect=uvr)
    # two seven-segment displays ("88" — the image's one allowed numeral form)
    DW, DH, DD = .043, .064, .0075
    lit = part(v, "segments", (0, .0045, 0), r)
    for k, x in enumerate((-.031, .016)):
        B("display body", (x, -DD / 2, zc + .002), (DW, DD, DH), SEGBODY, r, .0006)
        fv, fuv = AT.region(f"seg{k}", 172, 256)
        polys = seg_polys(x - .001, zc + .002, .026, .046, .0052)
        sx_, sz_ = fv.W / DW, fv.H / DH
        ppx = {kk: [((px - (x - DW / 2)) * sx_, (zc + .002 + DH / 2 - pz) * sz_) for px, pz in pts]
               for kk, pts in polys.items()}
        seg_face(fv, ppx)
        w.quad("display face", (x, -DD - .0001, zc + .002), DW, DH, AT.mat(), r, axis="-Y", uvrect=fuv)
        verts, faces = [], []
        for pts in polys.values():
            b = len(verts)
            verts += [(px, -DD - .0004, pz) for px, pz in pts]
            faces.append(tuple(range(b, b + len(pts))))
        pc.mesh("lit segments", verts, faces, SEGLIT, lit, uv=0)
        C("decimal", (x + .016, -DD - .0002, zc - .026), .0022, .0004, SEGBODY, r, axis="Y", verts=10, bev=0)
    # resistors along the left edge
    for k, zz in enumerate((zc - .022, zc - .002, zc + .018)):
        x = -.072
        C("resistor", (x, -.003, zz), .0019, .0075, TAN, r, verts=10, bev=.0005)
        C("band", (x, -.003, zz + .0022), .002, .0011, BAND, r, verts=10, bev=0)
        for dz in (-.0055, .0055):
            C("lead", (x, -.003, zz + dz), .00045, .004, LEAD, r, verts=5, bev=0)
        for dz in (-.0075, .0075):
            B("lead bend", (x, -.0016, zz + dz), (.0009, .003, .0009), LEAD, r, 0)
    # blue trim potentiometer (adjustable rotor)
    tx, tz = .058, zc + .026
    B("trimmer body", (tx, -.0035, tz), (.0125, .007, .0125), BLUEPL, r, .0008)
    C("trimmer rotor", (tx, -.0075, tz), .0047, .0018, WHITE, r, axis="Y", verts=16, bev=.0003)
    B("rotor slot", (tx, -.0085, tz), (.0062, .0007, .0011), HOLE, r, 0, rot=(0, .5, 0))
    B("rotor slot", (tx, -.0085, tz), (.0011, .0007, .0062), HOLE, r, 0, rot=(0, .5, 0))
    # toggle switch at the edge
    gx, gz = .058, zc - .022
    C("toggle nut", (gx, -.0022, gz), .0062, .0034, NICKEL, r, axis="Y", verts=6, bev=.0004)
    C("toggle bushing", (gx, -.0062, gz), .0036, .0058, NICKEL, r, axis="Y", verts=14, bev=.0003)
    B("toggle body", (gx, T + .006, gz), (.012, .012, .016), BLK, r, .001)
    tg = part(v, "toggle", (gx, -.009, gz), r, rot=(.44, 0, 0))
    w.lathe("lever", [(.0021, 0), (.0019, .010), (.0024, .0145), (.0021, .0165), (.0, .0168)], NICKEL, tg, segs=12)
    n = f"{K}.{v}:power"
    m.anim(tg, "rotation_euler", [(1, (.44, 0, 0)), (4, (2.70, 0, 0)), (14, (2.70, 0, 0))], n)
    m.anim(lit, "location", [(1, (0, .0045, 0)), (4, (0, .0045, 0)), (5, (0, 0, 0)), (14, (0, 0, 0))], n)
    # mounting: two aluminium angle brackets behind the bottom corners + screws through the plated holes
    for sx in (-1, 1):
        x = sx * (BW / 2 - .0065)
        B("bracket upright", (x, T + .0012, .016), (.016, .0024, .032), ALU, r, .0005)
        B("bracket foot", (x, T + .022, .0012), (.016, .044, .0024), ALU, r, .0005)
        w.screws("board screw", [(x, -.0001, zc - BH / 2 + .0065)], .0034, NICKEL, r, axis="-Y", h=.0012)
    for sx in (-1, 1):
        w.screws("board screw", [(sx * (BW / 2 - .0065), -.0001, zc + BH / 2 - .0065)], .0034, NICKEL, r, axis="-Y",
                 h=.0012)
    return r


# ================================================================ 4 rotary cam selector switch

def lever_outline():
    """Broad bar knob: long rounded arm down (local -Z), short arm up, in (x, z)."""
    pts = []
    # long end (down) semicircle r .0108 centred at z=-.036
    for i in range(9):
        a = pi + pi * i / 8
        pts.append((.0108 * math.cos(a), -.036 + .0108 * math.sin(a)))
    pts += [(.0128, -.008), (.0105, .02)]
    for i in range(9):
        a = pi * i / 8
        pts.append((.0085 * math.cos(a), .02 + .0085 * math.sin(a)))
    pts += [(-.0105, .02), (-.0128, -.008)]
    return pts[::-1]


def rotary_cam_switch():
    v = "rotary_cam_switch"
    r = root(v)
    P, zc = .080, .040
    w.extrude("front plate", w.rrect(P, P, .004, 2, cy=zc), "Y", -.006, 0, BLK, r, bev=.001, uv=.1)
    w.screws("plate screw", [(sx * .0315, -.006, zc + sz * .0315) for sx in (-1, 1) for sz in (-1, 1)], .0031,
             NICKEL, r, axis="-Y", h=.0012)
    w.lathe("collar", [(.0315, 0), (.0315, .0035), (.0295, .0068), (.0262, .0082), (.0244, .0082)], BLK, r,
            loc=(0, -.006, zc), axis="-Y", segs=44, cap=False)
    w.lathe("collar ring", [(.0244, .0082), (.0244, .0072), (.0222, .0072)], NICKEL, r, loc=(0, -.006, zc), axis="-Y",
            segs=40, cap=False)
    w.disk("collar well", .0223, BLK, r, loc=(0, -.0128, zc), axis="-Y", segs=32)
    # rest angle is baked into the geometry (part rotation 0 at rest → tight bounds)
    REST = .62
    ca, sa = math.cos(REST), math.sin(REST)
    lv = part(v, "lever", (0, -.0128, zc), r)
    w.lathe("hub", [(.0205, 0), (.0205, .004), (.019, .0055)], BLK, lv, axis="-Y", segs=32)
    w.extrude("handle bar", [(x * ca + z * sa, -x * sa + z * ca) for x, z in lever_outline()], "Y", -.0175, -.002,
              BLK, lv, bev=.0022, uv=.06)
    B("index line", (.016 * sa, -.0177, .016 * ca), (.0022, .0004, .02), WHITE, lv, 0, rot=(0, REST, 0))
    m.anim(lv, "rotation_euler", [(1, (0, 0, 0)), (7, (0, .79, 0)), (13, (0, .79, 0)), (21, (0, 0, 0))],
           f"{K}.{v}:turn")
    # ceramic cam stack behind the plate (cream discs, black spacers, brass terminals, tie rods)
    y = 0.0
    for k in range(3):
        C("spacer", (0, y + .002, zc), .0285, .004, BLK, r, axis="Y", verts=24)
        y += .004
        C("cam disc", (0, y + .007, zc), .0305, .014, PORC, r, axis="Y", verts=28, bev=.0012)
        for a in (.55, -.35, pi - .5):
            ca, sa = math.cos(a), math.sin(a)
            B("terminal tab", (ca * .036, y + .006, zc + sa * .036), (.012, .005, .0016), BRASS, r, .0003,
              rot=(0, -a, 0))
            C("terminal screw", (ca * .039, y + .006, zc + sa * .039), .0017, .006, NICKEL, r, axis="Y", verts=6,
              bev=0, uv=.03)
        y += .014
    C("rear cap", (0, y + .004, zc), .029, .008, BLK, r, axis="Y", verts=28, bev=.0012)
    C("rear nut", (0, y + .0095, zc), .006, .004, NICKEL, r, axis="Y", verts=6, bev=.0004)
    for sx in (-1, 1):
        for sz in (-1, 1):
            if sz > 0 or sx > 0:
                C("tie rod", (sx * .0235, y / 2 + .002, zc + sz * .0235), .0013, y + .006, NICKEL, r, axis="Y",
                  verts=6, bev=0)
    return r


SPECS = [
    ("estop_box", estop_box, "hero", "비상 정지 버튼함", ["shelf", "counter", "table"], [("press", "click", "누르기")]),
    ("twin_vu_panel", twin_vu_panel, "hero", "쌍 VU 미터 패널", ["shelf", "counter", "table"],
     [("swing", "click", "바늘 흔들기")]),
    ("seg_display_board", seg_display_board, "hero", "7세그먼트 표시 기판", ["shelf", "counter", "table"],
     [("power", "toggle", "켜기")]),
    ("rotary_cam_switch", rotary_cam_switch, "hero", "로터리 캠 스위치", ["shelf", "counter", "table"],
     [("turn", "click", "레버 돌리기")]),
]
CELLS = [(1, "UI.estop_box"), (2, "UI.twin_vu_panel", (.12, -1.0, .32)), (3, "UI.seg_display_board", (.1, -1.0, .38)),
         (4, "UI.rotary_cam_switch", (-.55, -1.0, .4))]

cg.run(KIT, K, PRE, SPECS, before_finalize=AT.bake, meta={"shop": "UI", "supplement_of": "props_ui",
                                                          "reference": "asset-refs/ui/prop-reference-sheet.png 1-4"},
       poses=[("estop_box", 6, "_pressed"), ("twin_vu_panel", 10, "_swing"), ("seg_display_board", 10, "_on"),
              ("rotary_cam_switch", 9, "_turned")])
if "norender" not in cg.args():
    uc.props_compare(KIT, "ui", CELLS)
print("UI_C_DONE", flush=True)
