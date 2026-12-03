"""GRAPHIC 이미지 레퍼런스 재고 키트 — 인쇄소·화방 선반 재고 8종 (stock_graphic_b, IMAGE_ASSETS.md).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_graphic_b.py

레퍼런스: ref_prototype/design/asset-refs/graphic/prop-reference-sheet.png 칸 5~12.
5 철사 선반의 색지  6 마스킹 테이프 탑  7 잉크 병 줄  8 기대어 세운 칩보드
9 색연필 깡통  10 끈으로 묶은 인쇄물 두루마리  11 클립보드 걸이(작은 받침 틀째)  12 크라프트 스케치북 더미
- 모듈마다 재질당 메시 하나 (stock_common_ugt.Part), 원점 = 바닥 중앙, 정면 -Y.
- 색 바꾸기 재질은 이름 끝이 " tint": 회색 결 텍스처(아틀라스의 회색 칸 / 회색 크라프트 / 회색 도장) × 기본색.
- 글자·상표 없음. 인쇄물은 추상 잉크 얼룩만.
"""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix, Euler  # noqa: E402
import market_core as m  # noqa: E402
import stock_common_ugt as su  # noqa: E402
import ug_c_common as uc  # noqa: E402

pi = math.pi
K = uc.StockKit("graphic")
S = uc.s255


def c8(r, g, b):
    return (r / 255, g / 255, b / 255)


# ---------------------------------------------------------------- one atlas (grey cells for tints, colour cells fixed)
AT = su.Atlas("stock graphic b atlas", 512, bg=(.9, .9, .9))
rng = np.random.default_rng(77)

a_lines, UV_LINES = AT.region(128, 64)          # page edges: fine horizontal lines
a_lines[:] = .93
for y in range(0, 64, 3):
    a_lines[y:y + 1] *= .78 + .1 * rng.random()
su.grime(a_lines, rng, .06, 4)
a_plain, UV_PLAIN = AT.region(64, 64)           # sheet top
a_plain[:] = .95
su.grime(a_plain, rng, .05, 8)
a_bot, UV_BOT = AT.region(64, 128)              # ink bottle: clear top with drips, ink below
a_bot[:] = .98
a_bot[58:] = .62
for k in range(9):
    x = int(rng.uniform(2, 62))
    su.rect(a_bot, x, 0, x + rng.uniform(1.5, 4), rng.uniform(14, 58), (.66, .66, .66), .85)
for k in range(40):
    su.disc(a_bot, rng.uniform(0, 64), rng.uniform(0, 58), rng.uniform(.6, 1.8), (.64, .64, .64), .8)
su.grime(a_bot, rng, .08, 4)
UV_SPL = []
for k, cols in enumerate(((c8(84, 150, 214),), (c8(232, 110, 160), c8(240, 200, 70)), (c8(232, 110, 160), c8(84, 150, 214)))):
    a, uv = AT.region(128, 96)                  # abstract ink splashes on white paper
    a[:] = np.array(c8(238, 234, 222))
    for col in cols:
        f = m.fbm(128, 4, rng, 5)[:96, :128]
        g = m.fbm(128, 32, rng, 2)[:96, :128]
        msk = m._smooth(f + .12 * g, .50, .55) * (.8 + .2 * g)
        su.blend(a, msk, col)
    su.grime(a, rng, .05, 4)
    UV_SPL.append(uv)
PENCILS = [c8(206, 60, 44), c8(232, 150, 40), c8(236, 200, 60), c8(60, 130, 80), c8(50, 96, 170), c8(120, 70, 140),
           c8(214, 110, 150), c8(90, 60, 44)]
a_pen, UV_PEN = AT.region(64, 16)
a_tip, UV_TIP = AT.region(64, 16)
for k, col in enumerate(PENCILS):
    a_pen[:, k * 8:(k + 1) * 8] = np.array(col)
    a_tip[:, k * 8:(k + 1) * 8] = np.array(c8(216, 182, 134))
    a_tip[:6, k * 8:(k + 1) * 8] = np.array(col) * .8
a_spi, UV_SPI = AT.region(48, 48)               # rolled-paper end
a_spi[:] = np.array(c8(226, 216, 196))
for rad in range(8, 24, 3):
    su.ring(a_spi, 24, 24, rad, rad + 1, c8(170, 156, 132), .8)
su.disc(a_spi, 24, 24, 8, c8(92, 78, 60))
T_ATLAS = uc.image_tex("stock graphic b atlas", AT.img)
K.textures.add("atlas")


def sub(uv, a0, b0, a1, b1):
    u0, v0, u1, v1 = uv
    return (u0 + (u1 - u0) * a0, v0 + (v1 - v0) * b0, u0 + (u1 - u0) * a1, v0 + (v1 - v0) * b1)


# ---------------------------------------------------------------- materials (5 textures: atlas, kraft, tin, wire, wood)
T_KRAFT = K.grey("kraft grey", "ugt_kraft", seed=601, size=256, normal=.5, mean=.86)
T_TIN = K.grey("tin grey", "ugt_enamel_steel", seed=602, size=256, color=(.6, .6, .6), normal=.5, mean=.82)
WIRE = K.pbr("rack wire", "painted_metal", (.74, .70, .60), seed=603, normal=.4)
WOOD = K.pbr("peg rail wood", "wood", (.42, .29, .18), seed=604, normal=.5)

ATLAS = K.tex("atlas print", T_ATLAS, rough=.8)
PAGES = K.tex("page edges", T_ATLAS, S(236, 226, 200), rough=.85)
PAPERS = [K.tint(f"paper {n}", T_ATLAS, c, rough=.85) for n, c in
          (("white", S(240, 238, 230)), ("kraft", S(196, 160, 112)), ("pink", S(232, 150, 168)),
           ("blue", S(120, 164, 208)), ("yellow", S(236, 214, 120)))]
INKS = [K.tint(f"ink {n}", T_ATLAS, c, rough=.35) for n, c in
        (("pink", S(214, 84, 138)), ("blue", S(84, 120, 190)), ("yellow", S(240, 200, 50)))]
CHIP = K.tint("chipboard", T_KRAFT, S(182, 150, 112))
COVER = K.tint("sketchbook cover", T_KRAFT, S(176, 140, 98))
CLIPD = K.tint("clipboard", T_KRAFT, S(142, 102, 68))
CLIPL = K.tint("clipboard light", T_KRAFT, S(200, 164, 118))
TAPEY = K.tint("masking tape", T_KRAFT, S(216, 188, 96))
TAPEC = K.tex("tape cream", T_KRAFT, S(228, 210, 172))
TIN = K.tint("pencil tin", T_TIN, S(104, 112, 76), metallic=.3)
TWINE = K.flat_tint("twine", S(180, 142, 92), 0, .8)
CORE = K.flat("tape core", S(150, 120, 86), 0, .8)
CAPC = K.flat("bottle cap", S(226, 214, 198), 0, .5)
NICKEL = K.flat("clip steel", S(150, 150, 144), .9, .4)
LIDM = K.flat("tin lid", S(150, 152, 140), .8, .45)
TININ = K.flat("tin inside", S(70, 72, 64), .5, .5)


def cyl_ring(p, c, r_out, r_in, h, n=16, rot=(0, 0, 0), inner=None):
    """Open ring: outer + inner walls (inner may use another Part) and two annular ends, along local Z."""
    p.cyl(c, r_out, h, n, rot=rot, top=False, bottom=False)
    (inner or p).cyl(c, r_in, h, n, rot=rot, top=False, bottom=False)
    R = Euler(rot, "XYZ").to_matrix()
    for s in (-1, 1):
        cc = Vector(c) + R @ Vector((0, 0, s * h / 2))
        p.cyl(tuple(cc), r_out, 1e-5, n, rot=rot, r2=r_in, top=False, bottom=False, smooth=False)


def stack(p, c, size, rz=0.0, top=None):
    """Sheet stack / page block: sides show page lines, top is plain."""
    uvs = {k: UV_LINES for k in ("-y", "+y", "+x", "-x")}
    uvs["+z"] = top or UV_PLAIN
    p.box(c, size, rot=(0, 0, rz), skip=("-z",), uvs=uvs)


# ================================================================ 5 coloured paper in a wire rack

def paper_wire_rack():
    md = K.module("paper_wire_rack", "철사 선반의 색지", ["shelf", "counter"], (.26, .30, .20), 800, 5)
    wr = md.p(WIRE, uv=.08)
    W_, D_, H_ = .25, .19, .30
    hx, hy = W_ / 2, D_ / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            wr.tube([(sx * hx, sy * hy, 0), (sx * hx, sy * hy, H_ - .012), (sx * hx * .96, sy * hy, H_)], .0045, 4)
    wr.tube([(-hx * .96, -hy, H_), (-hx * .96, hy, H_), (hx * .96, hy, H_), (hx * .96, -hy, H_)], .004, 4)
    rr = random.Random(55)
    for i in range(5):
        z = .028 + i * .054
        for sx in (-1, 1):
            wr.tube([(sx * hx, -hy, z), (sx * hx, hy, z)], .0036, 4, caps=False)
        wr.tube([(-hx, hy, z), (hx, hy, z)], .0036, 4, caps=False)
        wr.tube([(-hx, -hy, z - .006), (hx, -hy, z - .006)], .003, 4, caps=False)
        th = .024 if i else .02
        stack(md.p(PAPERS[4 - i]), (rr.uniform(-.004, .004), -.004 + rr.uniform(-.004, .004), z + .003 + th / 2),
              (.222, .176, th), rz=rr.uniform(-.03, .03))
    return md.finish()


# ================================================================ 6 tower of masking-tape rolls

def masking_tape_tower():
    md = K.module("masking_tape_tower", "마스킹 테이프 탑", ["shelf", "back"], (.12, .125, .115), 800, 6)
    rolls = [(.0, .0, .05, .027, TAPEC), (.008, .004, .05, .024, TAPEC), (-.004, -.002, .046, .025, TAPEY),
             (.006, .006, .043, .022, TAPEC)]
    z = 0.0
    for (x, y, r_, h, mat) in rolls:
        md.p(mat, uv=.1).cyl((x, y, z + h / 2), r_, h, 16, bottom=False)
        z += h
    cyl_ring(md.p(TAPEC, uv=.1), (-.002, .0, z + .0125), .039, .029, .025, 16, inner=md.p(CORE))
    # a lifted end of tape on the second roll
    p = md.p(TAPEC, uv=.1)
    zc = .027 + .012
    a0 = -1.9
    pts = [(.008 + .0505 * math.cos(a0 + k * .13) * (1 + .05 * k), .004 + .0505 * math.sin(a0 + k * .13) * (1 + .05 * k))
           for k in range(4)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        p.face([(xa, ya, zc - .011), (xb, yb, zc - .011), (xb, yb, zc + .011), (xa, ya, zc + .011)])
    return md.finish()


# ================================================================ 7 ink bottles in riso colours

def ink_bottle_row():
    md = K.module("ink_bottle_row", "잉크 병 줄", ["shelf", "back", "counter"], (.19, .135, .06), 800, 7)
    for k, x in enumerate((-.064, 0, .064)):
        p = md.p(INKS[k])
        a0 = k * .7
        p.cyl((x, 0, .0425), .03, .085, 12, bottom=False, top=False, side_uv=sub(UV_BOT, 0, 0, 1, .76), a0=a0)
        p.cyl((x, 0, .094), .03, .018, 12, r2=.0165, bottom=False, top=False, side_uv=sub(UV_BOT, 0, .76, 1, .92), a0=a0)
        p.cyl((x, 0, .106), .0165, .006, 12, bottom=False, top=False, side_uv=sub(UV_BOT, 0, .92, 1, 1), a0=a0)
        c = md.p(CAPC)
        c.cyl((x, 0, .12), .0195, .024, 12, bottom=False, smooth=False)
        c.cyl((x, 0, .1075), .021, .003, 12, top=False, bottom=False, smooth=False)
    return md.finish()


# ================================================================ 8 leaning chipboard sheets

def chipboard_lean():
    md = K.module("chipboard_lean", "기대어 세운 칩보드", ["back", "shelf"], (.28, .31, .07), 800, 8)
    p = md.p(CHIP, uv=.2)
    for k, (x, hgt, wd) in enumerate(((-.022, .29, .225), (.006, .305, .22), (.03, .31, .215))):
        lean = -.07 - .012 * k
        p.box((x, k * .017 + .012, hgt / 2), (wd, .0055, hgt), rot=(lean, 0, .0), skip=())
    return md.finish()


# ================================================================ 9 pencil tin

def pencil_tin():
    md = K.module("pencil_tin", "색연필 깡통", ["shelf", "counter"], (.16, .18, .10), 800, 9)
    R, H_ = .046, .105
    tin = md.p(TIN, uv=.12)
    tin.cyl((0, 0, H_ / 2), R, H_, 16, top=False)
    tin.cyl((0, 0, H_), R, 1e-5, 16, r2=R - .0025, top=False, bottom=False, smooth=False)
    for zz in (.012, H_ - .014):
        tin.cyl((0, 0, zz), R + .0012, .004, 16, top=False, bottom=False)
    md.p(TININ).cyl((0, 0, H_ / 2 + .004), R - .0025, H_ - .008, 12, top=False, bottom=False)
    rr = random.Random(9)
    pen, tip = md.p(ATLAS), md.p(ATLAS)
    for i in range(15):
        a = 2 * pi * i / 15 + rr.uniform(-.2, .2)
        rad = rr.uniform(.008, .032)
        bx, by = rad * math.cos(a), rad * math.sin(a)
        tilt = .05 + rad * 4.2
        L = rr.uniform(.145, .165)
        d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
        q = Vector((0, 0, 1)).rotation_difference(d).to_euler("XYZ")
        base = Vector((bx, by, .012))
        ci = i % 8
        pen.cyl(tuple(base + d * L / 2), .0036, L, 6, rot=tuple(q), top=False, bottom=False, smooth=False,
                side_uv=sub(UV_PEN, ci / 8 + .04, .2, (ci + 1) / 8 - .04, .8))
        tip.cyl(tuple(base + d * (L + .0065)), .0036, .013, 6, rot=tuple(q), r2=.0005, bottom=False,
                side_uv=sub(UV_TIP, ci / 8 + .04, .1, (ci + 1) / 8 - .04, .9))
    # lid leaning against the tin
    lid = md.p(LIDM)
    M = Matrix.Translation(Vector((R + .03, -.012, .047))) @ Euler((0, -1.18, .25), "XYZ").to_matrix().to_4x4()
    lid.cyl((0, 0, 0), R + .002, .011, 16, M=M)
    lid.cyl((0, 0, .0062), R - .004, .0015, 16, M=M, bottom=False)
    return md.finish()


# ================================================================ 10 tied rolled prints

def tied_print_rolls():
    md = K.module("tied_print_rolls", "묶은 인쇄물 두루마리", ["shelf", "counter"], (.24, .10, .22), 800, 10)
    M = Matrix.Rotation(.7, 4, "Z")
    R = .0235
    p = md.p(ATLAS)
    spec = [(-.004, -R, R, .225, 1), (.008, R, R, .215, 2), (.0, 0, R + R * 1.72, .235, 0)]
    for (x, y, z, L, k) in spec:
        p.cyl((x, y, z), R, L, 12, rot=(0, pi / 2, 0), M=M, top=False, bottom=False, side_uv=UV_SPL[k], a0=k * 1.1)
        for s in (-1, 1):
            p.disc((x + s * L / 2, y, z), R, 12, rot=(0, s * pi / 2, 0), M=M, uv=UV_SPI)
    tw = md.p(TWINE)
    zt = R + R * 1.72 + R
    for xo in (-.012, -.004):
        loop = [(xo, -2 * R - .002, R * .5), (xo, -2 * R - .002, R * 1.5), (xo, -R * .9, zt - R * .5), (xo, 0, zt + .002),
                (xo, R * .9, zt - R * .5), (xo, 2 * R + .002, R * 1.5), (xo, 2 * R + .002, R * .5), (xo, R, -.001),
                (xo, -R, -.001)]
        tw.tube(loop, .0017, 4, closed=True, M=M)
    for s in (-1, 1):       # bow loops + ends
        bow = [(-.008, 0, zt + .002), (-.008 + s * .01, s * .012, zt + .012), (-.008 + s * .026, s * .02, zt + .01),
               (-.008 + s * .018, s * .008, zt + .004)]
        tw.tube(bow, .0016, 4, closed=True, M=M)
        tw.tube([(-.008, 0, zt + .002), (-.008 - s * .012, s * .02, zt - .004), (-.008 - s * .02, s * .034, zt - .016)],
                .0015, 4, M=M)
    return md.finish()


# ================================================================ 11 clipboards hanging on a short peg rail (with stand)

def clipboard_rail():
    md = K.module("clipboard_rail", "클립보드 걸이", ["shelf", "counter", "back"], (.37, .30, .10), 800, 11)
    wd = md.p(WOOD, uv=.2)
    for sx in (-1, 1):
        wd.box((sx * .172, .012, .006), (.028, .1, .012), skip=("-z",))
        wd.box((sx * .172, .02, .15), (.016, .016, .29), skip=("-z",))
    wd.box((0, .016, .278), (.36, .016, .032))
    pegs = (-.125, -.04, .04, .125)
    for x in pegs:
        wd.cyl((x, -.004, .278), .0062, .028, 8, rot=(pi / 2, 0, 0), top=True, bottom=False)
        wd.cyl((x, -.019, .278), .0085, .006, 8, rot=(pi / 2, 0, 0))
    ni = md.p(NICKEL)
    for (x, y, mat, rz) in ((pegs[0], -.012, CLIPD, .02), (pegs[1] + .012, -.019, CLIPL, -.02), (pegs[3], -.012, CLIPD, .0)):
        Mb = Matrix.Translation(Vector((x, y, 0))) @ Matrix.Rotation(rz, 4, "Y")
        md.p(mat, uv=.15).box((0, 0, .158), (.104, .0045, .158), M=Mb)
        ni.box((0, -.0045, .232), (.05, .005, .02), M=Mb, skip=("+y",))
        ni.box((0, -.0085, .241), (.036, .004, .012), M=Mb, rot=(.5, 0, 0), skip=("+y",))
        py = -.012 - y           # peg position in the board's frame
        ni.tube([(-.012, -.004, .24), (-.007, py * .6, .268), (0, py, .2855), (.007, py * .6, .268),
                 (.012, -.004, .24)], .0012, 3, M=Mb)
    return md.finish()


# ================================================================ 12 stacked kraft sketchbooks

def sketchbook_stack():
    md = K.module("sketchbook_stack", "크라프트 스케치북 더미", ["shelf", "counter"], (.23, .055, .17), 800, 12)
    rr = random.Random(12)
    z = 0.0
    for k in range(3):
        W_, D_, T = .21, .152, .0165
        M = Matrix.Translation(Vector((rr.uniform(-.008, .008), rr.uniform(-.006, .006), z))) @ \
            Matrix.Rotation((k - 1) * .05 + rr.uniform(-.03, .03), 4, "Z")
        cov = md.p(COVER, uv=.2)
        cov.box((0, 0, .001), (W_, D_, .002), M=M)
        cov.box((0, 0, T - .001), (W_, D_, .002), M=M)
        cov.box((-W_ / 2 + .002, 0, T / 2), (.004, D_, T - .003), M=M, skip=("+z", "-z"))
        uvs = {f: UV_LINES for f in ("-y", "+y", "+x")}
        md.p(PAGES).box((.001, 0, T / 2), (W_ - .008, D_ - .006, T - .004), M=M, skip=("+z", "-z", "-x"), uvs=uvs)
        z += T + .0005
    return md.finish()


paper_wire_rack()
masking_tape_tower()
ink_bottle_row()
chipboard_lean()
pencil_tin()
tied_print_rolls()
clipboard_rail()
sketchbook_stack()
K.export()
print("STOCK_GRAPHIC_B_DONE", flush=True)
