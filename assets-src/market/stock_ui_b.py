"""UI 이미지 레퍼런스 재고 키트 — 계기·스위치 부품상 선반 재고 8종 (stock_ui_b, IMAGE_ASSETS.md).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_ui_b.py

레퍼런스: ref_prototype/design/asset-refs/ui/prop-reference-sheet.png 칸 5~12.
5 커넥터 봉지 걸이(작은 받침 틀째)  6 단자대 더미  7 투명 릴레이 줄  8 램프 소켓 쟁반
9 케이블 타이 묶음  10 수축 튜브 롤  11 소형 변압기 무리  12 버튼 캡 유리병 줄
- 모듈마다 재질당 메시 하나 (stock_common_ugt.Part), 원점 = 바닥 중앙, 정면 -Y.
- 색 바꾸기 재질은 이름 끝이 " tint" (회색 결 텍스처 × 기본색). 글자·상표 없음.
"""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401
import webui_common as w  # noqa: E402,F401  (registers wu_* presets)
import ug_c_common as uc  # noqa: E402
from mathutils import Vector, Matrix, Euler  # noqa: E402

pi = math.pi
K = uc.StockKit("ui")
S = uc.s255            # colours picked from the reference image (sRGB 0..255 → linear)

# ---------------------------------------------------------------- materials (5 textures)
T_TRAY = K.grey("tray steel", "wu_hammertone", seed=401, size=256, color=(.5, .5, .5), normal=.5)
T_CARD = K.grey("header card", "paper", seed=402, size=256, color=(.8, .8, .8), normal=.3, mean=.88)
BAKE = K.pbr("bakelite", "wu_bakelite", (.03, .028, .026), seed=403, normal=.3)
PORC = K.pbr("porcelain", "wu_aged_plastic", (.80, .76, .64), seed=404, normal=.3)
IRON = K.pbr("transformer iron", "painted_metal", (.13, .12, .11), seed=405, normal=.5)

TRAY = K.tint("tray steel", T_TRAY, S(112, 120, 108), metallic=.3)
CARD = K.tint("header card", T_CARD, S(214, 200, 172))
STRIPC = K.flat_tint("strip cream", S(222, 210, 180), 0, .45)
COIL = K.flat_tint("coil tape", S(190, 112, 58), .4, .4)
TIEG = K.flat_tint("cable tie", S(122, 128, 108), 0, .5)
SHRINK = K.flat_tint("shrink tube", S(182, 62, 50), 0, .5)
WIND = K.flat_tint("winding", S(172, 98, 58), .25, .45)
LID = K.flat_tint("jar lid", S(170, 168, 160), .85, .35)

STEEL = K.flat("stand steel", S(70, 72, 70), .6, .45)
NICKEL = K.flat("nickel", S(200, 198, 190), 1.0, .3)
CLEAR = K.flat("clear bag", S(170, 176, 176), 0, .25, alpha=.2)
COVER = K.flat("clear cover", S(160, 154, 136), 0, .08, alpha=.2)
GLASS = K.flat("jar glass", S(130, 146, 138), 0, .08, alpha=.14)
CONN = K.flat("connector metal", S(150, 150, 146), .9, .35)
RED = K.flat("red insulator", S(170, 40, 30), 0, .45)
BLACK = K.flat("black plastic", S(32, 32, 32), 0, .5)
NYLON = K.flat("white nylon", S(232, 228, 214), 0, .45)
COPPER = K.flat("copper", S(200, 120, 70), 1.0, .35)
BAND = K.flat("rubber band", S(196, 150, 80), 0, .6)
CHAR = K.flat("charcoal tube", S(58, 58, 58), 0, .55)
PAPER_W = K.flat("winding paper", S(196, 160, 96), 0, .6)
PHEN = K.flat("phenolic strip", S(60, 40, 28), 0, .5)
BRASS = K.flat("brass thread", S(200, 160, 90), 1.0, .35)
DARK = K.flat("socket well", S(20, 20, 20), 0, .8)
CAPS = [K.flat(f"caps {n}", c, 0, .3) for n, c in (("red", S(176, 40, 32)), ("amber", S(226, 150, 30)),
                                                   ("green", S(30, 110, 60)), ("cream", S(232, 224, 196)))]


def cyl_ring(p, c, r_out, r_in, h, n=16, rot=(0, 0, 0)):
    """Open ring (roll / thread): outer + inner walls and two annular ends, along local Z."""
    p.cyl(c, r_out, h, n, rot=rot, top=False, bottom=False)
    p.cyl(c, r_in, h, n, rot=rot, top=False, bottom=False)
    R = Euler(rot, "XYZ").to_matrix()
    for s in (-1, 1):
        cc = Vector(c) + R @ Vector((0, 0, s * h / 2))
        p.cyl(tuple(cc), r_out, 1e-5, n, rot=rot, r2=r_in, top=False, bottom=False, smooth=False)


# ================================================================ 5 connector bags on a small stand

def connector_bags():
    md = K.module("connector_bags", "커넥터 봉지 걸이", ["shelf", "counter", "back"], (.24, .30, .08), 800, 5)
    st, ni = md.p(STEEL), md.p(NICKEL)
    st.box((0, .006, .003), (.235, .075, .006), skip=("-z",))
    for x in (-.112, .112):
        st.cyl((x, .014, .15), .003, .288, 6, bottom=False)
    st.cyl((0, .014, .294), .003, .23, 6, rot=(0, pi / 2, 0), top=False, bottom=False)
    rr = random.Random(5)
    BW_, BH_, BD_ = .084, .146, .028
    for k, x in enumerate((-.068, 0.0, .068)):
        y = -.006 + .008 * (k % 2)
        rz = (k - 1) * .06
        M = Matrix.Translation(Vector((x, y, 0))) @ Matrix.Rotation(rz, 4, "Z")
        ni.tube([(x, .014, .298), (x, .006, .3), (x, -.002, .293), (x, -.001, .283), (x, y, .277)], .0013, 4)
        md.p(CARD).box((0, 0, .262), (BW_, .007, .04), M=M)
        md.p(CLEAR).box((0, 0, .242 - BH_ / 2), (BW_, BD_, BH_), M=M, skip=("+z",))
        z0 = .242 - BH_ + .004
        if k == 0:      # round multi-pin connectors
            for (dx, dz, a) in ((-.02, .018, .3), (.018, .016, -.4), (-.004, .05, .9), (.02, .054, .1)):
                md.p(CONN).cyl((dx, 0, z0 + dz), .0165, .02, 10, rot=(pi / 2, a, 0), M=M)
                md.p(BLACK).disc((dx, -.0102, z0 + dz), .011, 8, rot=(pi / 2, 0, 0), M=M)
        elif k == 1:    # red / black jack bodies
            for i in range(6):
                dx, dz = -.026 + i * .0105, .014 + (i % 3) * .022
                md.p(RED if i % 2 == 0 else BLACK).cyl((dx, -.004 + .008 * (i % 2), z0 + dz), .0058, .032, 6,
                                                       rot=(rr.uniform(-.5, .5), rr.uniform(-.6, .6), 0), M=M)
        else:           # white nylon housings
            for (dx, dz) in ((-.02, .012), (.016, .013), (-.006, .036), (.02, .04), (-.022, .058)):
                md.p(NYLON).box((dx, 0, z0 + dz), (.026, .018, .019), rot=(0, rr.uniform(-.4, .4), 0), M=M)
    return md.finish()


# ================================================================ 6 terminal strips

def strip(md, c, n, body, rz=0.0):
    """Barrier terminal strip, n positions, bottom centre c, long along X (rotated rz about Z)."""
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, "Z")
    pitch = .0165
    L = n * pitch + .005
    pb, ps = md.p(body), md.p(NICKEL)
    pb.box((0, 0, .0055), (L, .026, .011), M=M, skip=("-z",))
    for i in range(n + 1):
        x = -L / 2 + .0025 + i * pitch
        pb.box((x, 0, .016), (.003, .028, .010), M=M, skip=("-z",))
    for i in range(n):
        x = -L / 2 + .0025 + pitch * (i + .5)
        ps.quad((x, -.001, .0113), .011, .013, "+z", M=M)
        ps.cyl((x, -.001, .0138), .0048, .005, 6, M=M, bottom=False, smooth=False)
    return L


def terminal_strips():
    md = K.module("terminal_strips", "단자대 더미", ["shelf", "counter"], (.17, .05, .10), 800, 6)
    blk = md.p(BAKE)
    strip(md, (-.012, -.034, 0), 7, BAKE)
    blk.box((.0, -.004, .007), (.11, .02, .014), skip=("-z",))            # hidden supports
    strip(md, (-.004, -.008, .014), 7, STRIPC)
    blk.box((.01, .028, .014), (.10, .022, .028), skip=("-z",))
    strip(md, (.012, .03, .028), 6, BAKE)
    strip(md, (.078, -.002, 0), 3, BAKE, rz=pi / 2 - .12)
    return md.finish()


# ================================================================ 7 clear relays

def relay_row():
    md = K.module("relay_row", "투명 릴레이 줄", ["shelf", "back"], (.13, .07, .036), 800, 7)
    rr = random.Random(7)
    for k, x in enumerate((-.044, 0, .044)):
        y = rr.uniform(-.002, .002)
        for i in range(4):
            for sy in (-1, 1):
                md.p(NICKEL).box((x - .012 + i * .008, y + sy * .007, .004), (.0018, .0034, .008),
                                 skip=("+z", "-z"))
        md.p(BAKE).box((x, y, .013), (.038, .032, .010), skip=("-z",))
        md.p(COVER).box((x, y, .042), (.038, .032, .048), skip=("-z",))
        md.p(COIL).cyl((x - .006, y + .002, .034), .0098, .024, 10, bottom=False)
        md.p(BAKE).cyl((x - .006, y + .002, .0475), .0108, .003, 10, bottom=False)
        md.p(NICKEL).box((x + .008, y + .002, .036), (.003, .022, .034), skip=("-z",))
        md.p(NICKEL).box((x + .001, y + .002, .0515), (.018, .022, .0025))
        md.p(COPPER).box((x + .0125, y - .005, .034), (.0012, .007, .03), rot=(0, .08, 0))
        md.p(COPPER).box((x + .0155, y + .006, .034), (.0012, .007, .03), rot=(0, -.06, 0))
    return md.finish()


# ================================================================ 8 lamp sockets in a shallow tray

def lamp_socket_tray():
    md = K.module("lamp_socket_tray", "램프 소켓 쟁반", ["shelf", "counter"], (.23, .045, .21), 800, 8)
    md.p(TRAY, uv=.08).tray((0, 0, 0), .23, .21, .03, .003, bottom=True)
    spots = [(-.07, .058, PORC), (.004, .064, BAKE), (.073, .052, PORC), (-.071, -.05, PORC), (.0, -.014, BAKE),
             (.071, -.052, PORC)]
    rr = random.Random(8)
    for (x, y, mat) in spots:
        p = md.p(mat, uv=.1)
        tilt = (rr.uniform(-.1, .1), rr.uniform(-.1, .1), rr.uniform(0, 1))
        M = Matrix.Translation(Vector((x, y, .004))) @ Euler(tilt, "XYZ").to_matrix().to_4x4()
        p.cyl((0, 0, .003), .036, .006, 8, M=M, bottom=False, smooth=False)
        p.cyl((0, 0, .021), .0275, .03, 12, M=M, r2=.0245, top=False, bottom=False)
        p.cyl((0, 0, .036), .0245, 1e-5, 12, M=M, r2=.0185, top=False, bottom=False, smooth=False)
        md.p(BRASS).cyl((0, 0, .0245), .0185, .023, 10, M=M, top=False, bottom=False)
        md.p(DARK).disc((0, 0, .0135), .0185, 10, M=M)
    return md.finish()


# ================================================================ 9 cable tie bundles

def tie_bundle(md, mat, c, L, n, rz, seed):
    """Ties pinched by a band near the middle; heads stack at -X, tails fan out at +X."""
    rr = random.Random(seed)
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rz, 4, "Z")
    p = md.p(mat)
    k = 0
    for (j, cnt) in [(0, 4), (1, 4), (2, 4), (3, 3)]:
        for i in range(cnt):
            if k >= n:
                break
            y = (i - (cnt - 1) / 2) * .0052
            z = .009 + j * .0042
            fan = rr.uniform(-.2, .2) + (i - (cnt - 1) / 2) * .05
            lift = (j - 1.5) * .07 + rr.uniform(-.03, .03)
            Mt = M @ Matrix.Translation(Vector((0, y, z))) @ Matrix.Rotation(fan, 4, "Z") @ Matrix.Rotation(-lift, 4, "Y")
            sh = rr.uniform(-.008, .008)
            p.box((L * .06 + sh, 0, 0), (L, .0062, .0016), M=Mt, skip=("-x", "+x"))
            p.box((-L * .44 + sh - .0045, 0, 0), (.0095, .009, .0075), M=Mt)
            k += 1
    md.p(BAND).torus((0, 0, .0155), .0135, .002, 10, 4, rot=(0, pi / 2, 0), M=M)


def cable_tie_bundles():
    md = K.module("cable_tie_bundles", "케이블 타이 묶음", ["shelf", "counter"], (.23, .045, .16), 800, 9)
    tie_bundle(md, BLACK, (.0, .032, 0), .2, 15, .22, 91)
    tie_bundle(md, TIEG, (.012, -.04, 0), .155, 13, .12, 92)
    return md.finish()


# ================================================================ 10 heat-shrink rolls

def ribbon(p, pts, width_dir, width, thick=.0014):
    """Flat band along points; width_dir = fixed width axis."""
    wd = Vector(width_dir).normalized() * width / 2
    P = [Vector(q) for q in pts]
    for a, b in zip(P, P[1:]):
        nrm = (b - a).cross(wd).normalized() * thick / 2
        p.face([tuple(q) for q in (a - wd + nrm, b - wd + nrm, b + wd + nrm, a + wd + nrm)])
        p.face([tuple(q) for q in (a + wd - nrm, b + wd - nrm, b - wd - nrm, a - wd - nrm)])


def roll(md, mat, c, ro, ri, wdt, rz, tail):
    p = md.p(mat)
    cyl_ring(p, (c[0], c[1], ro), ro, ri, wdt, 24, (pi / 2, 0, rz))
    ax = Matrix.Rotation(rz, 3, "Z") @ Vector((0, -1, 0))        # roll axis (horizontal)
    fw = Matrix.Rotation(rz, 3, "Z") @ Vector((1, 0, 0))         # across-axis direction on the floor
    base = Vector((c[0], c[1], 0))
    pts = [base + fw * (ro * .5) + Vector((0, 0, ro * .14)), base + fw * (ro * .1) + Vector((0, 0, .001))]
    for d, lift in tail:
        pts.append(base + fw * (-d) + Vector((0, 0, .001 + lift)))
    ribbon(p, [tuple(q) for q in pts], ax, wdt * .98)


def heat_shrink_rolls():
    md = K.module("heat_shrink_rolls", "수축 튜브 롤", ["shelf", "counter"], (.23, .10, .16), 800, 10)
    roll(md, SHRINK, (-.035, -.01, 0), .05, .041, .06, -.55, [(.035, .0), (.075, .0), (.105, .001), (.125, .006)])
    roll(md, CHAR, (.062, .03, 0), .044, .0355, .054, -.2, [(.02, .0), (.045, .0), (.06, .003)])
    return md.finish()


# ================================================================ 11 small iron transformers

def transformer(md, c, W, H, D, coil_mat):
    x, y, z = c
    iron = md.p(IRON, uv=.1)
    iron.box((x, y, z + H / 2 + .002), (W * .86, D * .78, H), skip=("-z",))
    for sx in (-1, 1):
        iron.box((x + sx * W * .44, y, z + H / 2 + .002), (W * .06, D, H * .96), skip=("-z",))
        iron.box((x + sx * (W * .44 + .009), y, z + .001), (.02, D * .62, .002))
    hw, hh = W * .33, H * .35      # coil (octagonal prism along Y), framed by the core
    oct_ = [(hw, -hh * .6), (hw, hh * .6), (hw * .7, hh), (-hw * .7, hh), (-hw, hh * .6), (-hw, -hh * .6),
            (-hw * .7, -hh), (hw * .7, -hh)]
    md.p(coil_mat).prism([(px + x, pz + z + H * .5) for px, pz in oct_], y - D * .5 - .007, y + D * .5 + .007, "Y")
    md.p(PHEN).box((x, y - D * .2, z + H + .005), (W * .5, D * .3, .006), skip=("-z",))
    for i in range(3):
        md.p(NICKEL).box((x - W * .15 + i * W * .15, y - D * .2, z + H + .012), (.005, .002, .009), skip=("-z",))


def transformer_group():
    md = K.module("transformer_group", "소형 변압기 무리", ["shelf", "counter"], (.20, .085, .14), 800, 11)
    transformer(md, (.01, .03, 0), .078, .066, .058, WIND)
    transformer(md, (-.055, -.036, 0), .062, .05, .048, WIND)
    transformer(md, (.058, -.042, 0), .056, .044, .042, PAPER_W)
    return md.finish()


# ================================================================ 12 jars of button caps

def button_cap_jars():
    md = K.module("button_cap_jars", "버튼 캡 유리병 줄", ["shelf", "back", "counter"], (.18, .095, .044), 800, 12)
    rr = random.Random(12)
    R, Hj = .0205, .074
    for k, x in enumerate((-.0675, -.0225, .0225, .0675)):
        cm = CAPS[k]
        md.p(GLASS).cyl((x, 0, Hj / 2), R, Hj, 12, top=False)
        md.p(GLASS).cyl((x, 0, Hj + .003), R, .006, 12, r2=R * .86, top=False, bottom=False)
        md.p(LID).cyl((x, 0, Hj + .012), R * .92, .013, 12, bottom=False)
        md.p(cm).cyl((x, 0, .029), R * .84, .056, 10, bottom=False)
        for i in range(5):
            a = -pi / 2 + rr.uniform(-.9, .9)
            zc = .009 + i * .0105 + rr.uniform(-.002, .002)
            md.p(cm).cyl((x + math.cos(a) * R * .87, math.sin(a) * R * .87, zc), .0085, .0034, 6,
                         rot=(pi / 2, 0, a + pi / 2 + rr.uniform(-.3, .3)), bottom=False, smooth=False)
    return md.finish()


connector_bags()
terminal_strips()
relay_row()
lamp_socket_tray()
cable_tie_bundles()
heat_shrink_rolls()
transformer_group()
button_cap_jars()
K.export()
print("STOCK_UI_B_DONE", flush=True)
