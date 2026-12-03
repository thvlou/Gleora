"""STOCK MOTION B — 영사실 · 필름 가게 재고, 이미지 레퍼런스 5~12칸 (stock_motion_b). See IMAGE_ASSETS.md.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_motion_b.py [-- vs]

레퍼런스: ref_prototype/design/asset-refs/motion/prop-reference-sheet.png
5 필름 코어가 담긴 등나무 바구니        6 짧은 축에 꽂아 쌓은 스플라이싱 테이프
7 크림색 영사 전구 상자 3개            8 검은 케이스에 든 비디오테이프 줄 (맨 앞은 카세트 면)
9 다리 없는 삼각대 헤드 3개            10 케이블 드럼 한 쌍 (빨강 · 은색)
11 철사 선반에 세워 꽂은 필름 깡통 (청록 · 은색 번갈아)   12 펼쳐 놓은 색 젤 시트
글자 · 상표 없음. 색이 다른 부분은 ' tint' 재질 (밝은 회색 결 텍스처 x 대표 색).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import bpy  # noqa: E402
import market_core as m  # noqa: E402
import print_common as pc  # noqa: E402
import stock_common_ugt as S  # noqa: E402
import tmc_common as tc  # noqa: E402

R = math.radians
TAU = math.tau
V3 = m.Vector
kit = tc.StockKitB("motion")
RNG = np.random.default_rng(9200)

# ---------------------------------------------------------------- materials (5 texture sets)
WICKER = kit.pbr("wicker", "tmc_wicker", (.70, .50, .27), seed=921, size=256, normal=.8)
TINM = kit.pbr("tinplate", "galvanized", (.62, .63, .62), seed=922, size=256, metallic=.9, normal=.3)
CORE = kit.tint("core plastic", (.36, .37, .39), "ugt_kraft", seed=924, rough_scale=.6, normal=.3)
CARTON = kit.tint("bulb carton", (.88, .82, .68), "ugt_kraft", seed=924, rough_scale=1.0, normal=.5)
SLEEVE = kit.tint("tape sleeve", (.12, .12, .125), "ugt_kraft", seed=924, rough_scale=.7, normal=.5)
HEAD = kit.tint("head paint", (.27, .28, .29), "tmc_hammertone", seed=925, metal=.3, normal=.4)
DRUM = kit.tint("drum paint", (.60, .16, .12), "tmc_hammertone", seed=925, normal=.4)
CAN = kit.tint("can paint", (.18, .42, .42), "tmc_hammertone", seed=925, normal=.4)
BASE = kit.tint("spindle base", (.36, .42, .38), "tmc_hammertone", seed=925, normal=.4)
TAPE_C = kit.tint("tape colour", (.66, .14, .10), None, rough=.3)
GELS = [kit.tint(f"gel {n}", col, None, rough=.12, alpha=.78) for n, col in (
    ("red", (.82, .08, .10)), ("amber", (.95, .50, .05)), ("yellow", (.95, .82, .08)), ("green", (.08, .55, .20)),
    ("blue", (.08, .18, .80)))]

TAPE = kit.flat("tape clear", (.86, .82, .70), 0, .22)
STEEL = kit.flat("steel", (.56, .56, .55), 1.0, .35)
WIRE = kit.flat("rack wire", (.42, .40, .36), .9, .5)
RUBBER = kit.flat("black rubber", (.07, .07, .07), 0, .7)
CABLE = kit.flat("cable", (.09, .09, .09), 0, .55)
HOLE = kit.flat("dark hole", (.05, .05, .05), 0, .9)
CASS = kit.flat("cassette shell", (.11, .11, .115), 0, .45)
WINDOW = kit.flat("cassette window", (.30, .32, .33), 0, .15)
REELW = kit.flat("cassette reel", (.80, .80, .78), 0, .4)


def flip(fs):
    for f in fs:
        f.normal_flip()
    return fs


# ---------------------------------------------------------------- 5 basket of film cores

def core_basket():
    md = kit.module("core_basket", "필름 코어 바구니", ["shelf", "counter"], (.23, .1, .23), 800)
    pw, pk, ph = md.p(WICKER, .08), md.p(CORE, .08), md.p(HOLE, .05)
    R0, R1, H = .08, .114, .082
    pw.cyl((0, 0, H / 2), R0, H, n=16, r2=R1, top=False, bottom=True)
    flip(pw.cyl((0, 0, H / 2 + .003), R0 - .005, H - .006, n=16, r2=R1 - .006, top=False, bottom=False))
    pw.disc((0, 0, .006), R0 - .005, n=16)
    pw.torus((0, 0, H), R1 - .003, .0055, seg=16, sides=4)
    cores = [((-.045, -.02, .04), (R(70), 0, R(20))), ((.0, -.05, .04), (R(75), 0, R(-35))),
             ((.05, -.01, .04), (R(65), 0, R(60))), ((-.02, .045, .04), (R(80), 0, R(100))),
             ((.045, .045, .042), (R(60), 0, R(150))), ((-.065, .03, .06), (R(25), R(10), 0)),
             ((.005, .0, .068), (R(15), R(-20), R(40))), ((.06, .025, .072), (R(40), R(15), R(-60))),
             ((-.025, -.04, .078), (R(30), R(-10), R(200)))]
    for cpos, rot in cores:
        M = S.T(cpos, rot)
        rc = .033 + RNG.uniform(-.003, .004)
        pk.cyl((0, 0, 0), rc, .024, n=10, M=M)
        for s in (1, -1):
            ph.disc((0, 0, s * .0124), rc * .5, n=8, M=M, flip=s < 0)
    return md.finish()


# ---------------------------------------------------------------- 6 splicing tape on a spindle

def splice_tape_spindle():
    md = kit.module("splice_tape_spindle", "스플라이싱 테이프 축", ["shelf", "back"], (.13, .16, .13), 600)
    pb, ps, pt, pr, ph = md.p(BASE, .08), md.p(STEEL, .05), md.p(TAPE, .06), md.p(TAPE_C, .06), md.p(HOLE, .05)
    pb.cyl((0, 0, .007), .064, .014, n=18, r2=.06)
    ps.cyl((0, 0, .014 + .075), .0075, .15, n=8, bottom=False)
    z = .014
    for k, (rr, h, part) in enumerate(((.047, .022, pt), (.045, .02, pt), (.046, .018, pr), (.044, .022, pt),
                                       (.046, .02, pt))):
        ox, oy = RNG.uniform(-.002, .002), RNG.uniform(-.002, .002)
        part.cyl((ox, oy, z + h / 2), rr, h, n=18, bottom=False, top=True)
        ph.disc((ox, oy, z + h + .0003), .02, n=12)
        z += h + .0006
    return md.finish()


# ---------------------------------------------------------------- 7 projector bulb cartons

def bulb_cartons():
    md = kit.module("bulb_cartons", "영사 전구 상자", ["shelf", "back"], (.13, .125, .13), 300)
    p = md.p(CARTON, .1)
    for cpos, size, rz in (((-.03, .03, .061), (.052, .052, .122), R(8)), ((.035, .038, .058), (.05, .05, .116), R(-6)),
                           ((.0, -.03, .0265), (.125, .053, .053), R(4))):
        M = S.T(cpos, (0, 0, rz))
        p.box((0, 0, 0), size, M=M)
        w, d, h = size
        # tuck-flap seam: a thin lid band around the top (upright) or the end (lying)
        if h > w:
            p.box((0, 0, h / 2 - .008), (w + .0012, d + .0012, .0012), M=M, skip=("+z", "-z"))
        else:
            p.box((w / 2 - .01, 0, 0), (.0012, d + .0012, h + .0012), M=M, skip=("+x", "-x"))
    return md.finish()


# ---------------------------------------------------------------- 8 video tapes in black sleeves

def tape_sleeves():
    md = kit.module("tape_sleeves", "비디오테이프 줄", ["shelf", "back"], (.17, .19, .14), 500)
    ps, pc_, pw, pr = md.p(SLEEVE, .1), md.p(CASS, .1), md.p(WINDOW, .05), md.p(REELW, .05)
    W, H, T = .104, .188, .0265
    for k in range(5):
        x = (k - 2) * .017
        y = .056 - k * .028
        if k < 4:
            ps.box((x, y, H / 2), (W, T, H))
            ps.box((x, y, H - .001), (W - .008, T - .008, .0025), skip=("-z",))
        else:
            pc_.box((x, y, H / 2), (W, T, H))
            yf = y - T / 2 - .0004
            pw.quad((x, yf, H * .56), W * .66, H * .3, "-y")
            for s in (-1, 1):
                pr.disc((x + s * .0, yf - .0004, H * .56 + s * H * .075), .0135, n=10, rot=(R(90), 0, 0))
                pc_.disc((x, yf - .0008, H * .56 + s * H * .075), .005, n=6, rot=(R(90), 0, 0))
            pc_.box((x, yf, H * .2), (W * .7, .0012, H * .12), skip=("+y",))
    return md.finish()


# ---------------------------------------------------------------- 9 spare tripod heads

def tripod_heads():
    md = kit.module("tripod_heads", "삼각대 헤드", ["shelf", "counter"], (.26, .12, .15), 900)
    p, pr, ps = md.p(HEAD, .08), md.p(RUBBER, .05), md.p(STEEL, .05)
    # ball head
    x, y = -.085, -.035
    p.cyl((x, y, .011), .03, .022, n=12)
    p.cyl((x, y, .03), .019, .016, n=10, top=False, bottom=False)
    p.lump((x, y, .052), (.05, .05, .05), RNG, sub=2, jitter=0, flatten=-1)
    p.cyl((x, y, .08), .022, .009, n=12)
    ps.cyl((x, y, .089), .004, .009, n=6, bottom=False)
    p.cyl((x + .034, y, .05), .011, .02, n=8, rot=(0, R(90), 0))
    # pan / tilt head with a long handle
    x, y = .0, .04
    p.cyl((x, y, .012), .032, .024, n=12)
    p.box((x, y, .045), (.044, .044, .042))
    p.box((x, y, .074), (.062, .05, .014))
    ps.cyl((x, y, .085), .004, .008, n=6, bottom=False)
    p.cyl((x - .03, y, .045), .012, .016, n=8, rot=(0, R(90), 0))
    a, b = V3((x + .02, y - .005, .05)), V3((x + .1, y - .025, .118))
    p.tube([a, a.lerp(b, .55)], .006, sides=5)
    pr.tube([a.lerp(b, .55), b], .011, sides=6)
    # compact head with a quick-release plate
    x, y = .09, -.04
    p.cyl((x, y, .01), .03, .02, n=12)
    p.cyl((x, y, .028), .02, .016, n=10, top=False, bottom=False)
    p.box((x, y, .05), (.04, .04, .03), rot=(0, 0, R(20)))
    p.box((x, y, .071), (.066, .042, .012), rot=(0, 0, R(20)))
    ps.box((x, y, .0785), (.05, .03, .004), rot=(0, 0, R(20)), skip=("-z",))
    p.cyl((x + .03, y + .012, .05), .0105, .02, n=8, rot=(0, R(90), R(20)))
    return md.finish()


# ---------------------------------------------------------------- 10 cable drums

def drum(md, flange_part, cx, cy, RR, w, rz):
    pcab, pw, pr, ps = md.p(CABLE, .05), md.p(WIRE, .05), md.p(RUBBER, .05), md.p(STEEL, .05)
    M = S.T((cx, cy, 0), (0, 0, rz))
    zc = RR + .012
    rx = (R(90), 0, 0)
    for s in (-1, 1):
        flange_part.cyl((0, s * (w / 2 - .002), zc), RR, .004, n=16, rot=rx, M=M)
    pcab.cyl((0, 0, zc), RR * .74, w - .008, n=16, rot=rx, M=M, top=False, bottom=False)
    ps.cyl((0, -w / 2 - .003, zc), .012, .006, n=8, rot=rx, M=M, top=False)
    yf = w / 2 + .012
    top = 2 * RR + .05
    pw.tube([(0, -yf, 0), (0, -yf, zc + RR * .6), (0, -yf * .55, top), (0, yf * .55, top), (0, yf, zc + RR * .6),
             (0, yf, 0)], .0055, sides=4, M=M)
    for s in (-1, 1):
        pw.tube([(-RR * .85, s * yf, .0055), (RR * .85, s * yf, .0055)], .0055, sides=4, M=M)
    pr.tube([(0, -yf * .5, top), (0, yf * .5, top)], .009, sides=6, M=M)


def cable_drums():
    md = kit.module("cable_drums", "케이블 드럼", ["shelf", "counter"], (.28, .21, .16), 900)
    drum(md, md.p(DRUM, .1), -.058, .018, .078, .062, R(-18))
    drum(md, md.p(TINM, .1), .078, -.02, .062, .056, R(-12))
    return md.finish()


# ---------------------------------------------------------------- 11 film cans on edge in a wire rack

def can_rack():
    md = kit.module("can_rack", "철사 선반의 필름 깡통", ["shelf", "counter"], (.25, .21, .2), 900)
    pt, ps, pw = md.p(CAN, .1), md.p(TINM, .1), md.p(WIRE, .05)
    RC, T = .094, .034
    ry = (0, R(90), 0)
    n = 5
    pitch = .044
    for k in range(n):
        x = (k - (n - 1) / 2) * pitch
        part = pt if k % 2 == 0 else ps
        tilt = (0, R(90) + R(RNG.uniform(-2, 2)), 0)
        part.cyl((x, 0, RC + .012), RC, T, n=16, rot=tilt)
        part.cyl((x - T * .22, 0, RC + .012), RC + .0025, T * .45, n=16, rot=tilt, top=False, bottom=False)
    # wire rack: base frame, top rails, dividers
    L = n * pitch + .02
    yb, yt, zt = .06, .098, .07
    w = .0028
    for y in (-yb, yb):
        pw.tube([(-L / 2, y, w), (L / 2, y, w)], w, sides=3)
    for y in (-yt, yt):
        pw.tube([(-L / 2, y, zt), (L / 2, y, zt)], w, sides=3)
    for k in range(n + 1):
        x = -L / 2 + .003 + k * (L - .006) / n
        pw.tube([(x, -yt, zt), (x, -yb, w), (x, yb, w), (x, yt, zt)], w * .9, sides=3)
    return md.finish()


# ---------------------------------------------------------------- 12 fanned colour gels

def gel_fan():
    md = kit.module("gel_fan", "색 젤 시트", ["shelf", "counter"], (.24, .009, .24), 300)
    W, D = .14, .175
    piv = V3((.06, -.075, 0))
    nx, ny = 3, 3
    for k, mat in enumerate(GELS[::-1]):          # blue at the bottom, red on top
        p = md.p(mat, .2)
        M = S.T(piv, (0, 0, R(-26 + k * 13))) @ S.T((-piv.x - .0, -piv.y, 0))
        M = S.T(piv, (0, 0, R(-22 + k * 10))) @ S.T((-W / 2, D / 2, 0))
        pts = []
        for j in range(ny + 1):
            for i in range(nx + 1):
                u, v = i / nx, j / ny
                wav = .0005 * math.sin(u * 4 + k * 1.3) * math.sin(v * 3 + k) + .0025 * (u * v) ** 2
                pts.append(M @ V3(((u - .5) * W, (v - .5) * D, .0008 + k * .0018 + abs(wav))))
        polys = []
        for j in range(ny):
            for i in range(nx):
                a = j * (nx + 1) + i
                polys.append((a, a + 1, a + nx + 2, a + nx + 1))
        p.faces_shared(pts, polys, smooth=True)
    return md.finish()


for fn in (core_basket, splice_tape_spindle, bulb_cartons, tape_sleeves, tripod_heads, cable_drums, can_rack, gel_fan):
    fn()
res, roots = kit.export()
bpy.context.scene.frame_set(1)
tc.overview(kit.kit, roots)
if "vs" in tc.args():
    tc.compare(kit.kit, "motion", [(r.name, i + 5) for i, r in enumerate(roots)])
