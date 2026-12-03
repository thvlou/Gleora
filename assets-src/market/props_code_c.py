"""CODE 이미지 레퍼런스 물건 키트 (props_code_c, IMAGE_ASSETS.md).

레퍼런스: ref_prototype/design/asset-refs/code/prop-reference-sheet.png 칸 1~4.
  1 휴대용 흑백 브라운관 TV (짧게 뺀 망원 안테나, 채널 다이얼)      → CODE.portable_tv       hero, 클립 tune (다이얼)
  2 휴대용 무전기 (옆면 송신 버튼, 홈 파인 다이얼, 고무 안테나)      → CODE.handheld_radio    hero, 클립 ptt
  3 아날로그 테스터 (회전 선택 손잡이, 눈금만 있는 바늘판, 테스트 리드) → CODE.analog_multimeter hero, 클립 range (손잡이+바늘)
  4 나무 진공관 라디오 (천 그릴, 손잡이 2개, 빈 다이얼 창)           → CODE.tube_radio        hero, 클립 tune (손잡이+지침)

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_code_c.py [-- norender nopreview nocloseup]
글자·숫자·상표 없음 (눈금은 선만).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402
import print_common as pc  # noqa: E402
import codeweb_c_common as cc  # noqa: E402
from codeweb_c_common import PI, RAD, MB  # noqa: E402

KIT, K, PRE = "props_code_c", "CODE", "code c "
cc.setup()

# ---------------------------------------------------------------- materials


def worn_dark(n, seed, color=(.045, .045, .043)):
    """Black moulded plastic rubbed through to grey-tan in specks and edges (old handheld radio)."""
    rng = np.random.default_rng(seed)
    base = cc._col(color) * (.85 + .3 * cc.fbm(n, 8, rng, 4)[..., None])
    sc = cc._sm(cc.fbm(n, 28, rng, 5), .64, .70) * cc._sm(cc.fbm(n, 3, rng, 3), .35, .6)
    sp = cc._sm(cc.fbm(n, 130, rng, 2), .72, .78)
    wear = np.clip(sc * .8 + sp * .8, 0, 1)
    alb = cc._mix(base, cc._col((.36, .32, .26)), wear * .75)
    dust = cc._sm(cc.fbm(n, 3, rng, 4), .45, .85)
    alb = cc._mix(alb, cc._col((.22, .21, .19)), dust * .25)
    return alb, .55 + .25 * wear, -wear * .4 + cc.fbm(n, 90, rng, 2) * .1


def worn_cream(n, seed, color):
    """Cream-grey painted sheet: small chips, dark grime and specks (old portable TV / meter case)."""
    rng = np.random.default_rng(seed)
    alb, r, h = cc.preset("wu_enamel_steel", n, seed, color)
    grime = cc._sm(cc.fbm(n, 5, rng, 5), .5, .85)
    alb = cc._mix(alb, alb * .62 + cc._col((.04, .03, .02)), grime * .55)
    sp = cc._sm(cc.fbm(n, 110, rng, 2), .74, .80)
    alb = cc._mix(alb, cc._col((.16, .13, .10)), sp * .35)
    return alb, r + .15 * grime, h - sp * .2


def burlap(n, seed, color=(.60, .51, .38)):
    rng = np.random.default_rng(seed)
    i = np.arange(n)
    wx = np.abs(np.sin(i * PI / 4))[None, :] * np.ones((n, 1))
    wy = np.abs(np.sin(i * PI / 4))[:, None] * np.ones((1, n))
    chk = ((i[None, :] // 4 + i[:, None] // 4) % 2).astype(float)
    weave = np.where(chk > .5, wx, wy) * .7 + .3 * np.minimum(wx, wy)
    alb = cc._col(color) * (.55 + .5 * weave[..., None]) * (.88 + .2 * cc.fbm(n, 6, rng, 4)[..., None])
    stain = cc._sm(cc.fbm(n, 4, rng, 4), .55, .8)
    alb = cc._mix(alb, alb * .7, stain * .5)
    return alb, .92 + .04 * weave, weave * .8


def worn_wood(n, seed, color):
    rng = np.random.default_rng(seed)
    alb, r, h = cc.preset("wood_varnish", n, seed, color)
    sc = m._scratches(n, rng, 120)
    rub = cc._sm(cc.fbm(n, 9, rng, 5), .6, .72)
    alb = cc._mix(alb, alb * 1.35 + cc._col((.05, .03, .01)), rub * .5)
    alb = cc._mix(alb, cc._col((.10, .05, .03)), cc._sm(cc.fbm(n, 4, rng, 4), .55, .85) * .45)
    alb = alb * (1 + .35 * sc[..., None])
    return alb, np.clip(r + .2 + .2 * rub, 0, 1), h - sc * .2 + rub * .1


SHELL = cc.tex_mat(PRE + "tv shell", *worn_cream(512, 301, (.62, .59, .51)), .4)
BLACK = cc.pmat(PRE + "black plastic", "black_plastic", None, 256, 302, normal=.3)
CHROME = cc.pmat(PRE + "chrome", "chrome", None, 256, 303, metallic=1.0, normal=.25)
GLASS = cc.pmat(PRE + "crt glass", "glass_dirty", (.055, .062, .062), 256, 304, normal=0, rough_add=.02)
_a, _r, _h = worn_dark(512, 305)
RADIO = cc.tex_mat(PRE + "radio body", _a, _r, _h, .5)
CASE = cc.tex_mat(PRE + "meter case", *worn_cream(512, 306, (.50, .46, .38)), .35)
WOOD = cc.tex_mat(PRE + "radio wood", *worn_wood(512, 308, (.36, .15, .07)), .5)
CLOTH = cc.tex_mat(PRE + "grille cloth", *burlap(256, 309), .9)
BAKE = cc.pmat(PRE + "bakelite", "wu_bakelite", (.16, .085, .05), 256, 310, normal=.3)
PTT = cc.flat(PRE + "ptt orange", (.78, .22, .09), 0, .45)
RED = cc.flat(PRE + "lead red", (.62, .07, .04), 0, .4)
LBLK = cc.flat(PRE + "lead black", (.025, .025, .025), 0, .45)
STEEL = cc.flat(PRE + "probe steel", (.72, .72, .70), 1.0, .3)
DARK = cc.flat(PRE + "recess dark", (.012, .012, .012), 0, .8)
MGLASS = cc.flat(PRE + "meter glass", (.85, .88, .88), 0, .05, alpha=.12)
RUBBER = cc.flat(PRE + "rubber foot", (.03, .03, .03), 0, .85)

# dial / scale atlas (lines only, no figures)
AT = cc.Atlas(PRE + "dial atlas", 512, 512, bg=(.5, .5, .5), rough=.6)
INK = (.07, .07, .07)
FACE = AT.region(320, 200).fill((.89, .87, .79), .55)
cx, cy = 160, 236
for k in range(41):
    a = RAD(-48 + 96 * k / 40)
    L = 22 if k % 10 == 0 else (14 if k % 5 == 0 else 8)
    r1 = 170
    FACE.line(cx + math.sin(a) * r1, cy - math.cos(a) * r1, cx + math.sin(a) * (r1 - L), cy - math.cos(a) * (r1 - L),
              2.2 if k % 5 == 0 else 1.4, INK, frac=False)
for k in range(200):
    a = RAD(-48 + 96 * k / 199)
    FACE.disc(cx + math.sin(a) * 170, cy - math.cos(a) * 170, 1.1, INK, frac=False)
    FACE.disc(cx + math.sin(a) * 128, cy - math.cos(a) * 128, .8, INK, frac=False)
    if k > 160:
        FACE.disc(cx + math.sin(a) * 176, cy - math.cos(a) * 176, 2.2, (.62, .10, .07), frac=False)
for k in range(21):
    a = RAD(-48 + 96 * k / 20)
    FACE.line(cx + math.sin(a) * 128, cy - math.cos(a) * 128, cx + math.sin(a) * 136, cy - math.cos(a) * 136, 1.4, INK, frac=False)
FACE.rect(.0, .0, 1, .03, (.70, .67, .58)).rect(0, .97, 1, 1, (.70, .67, .58))
FACE.noise(.12, 3, 11, grime=.25)
WIN = AT.region(192, 128).fill((.86, .80, .62), .45)
WIN.noise(.18, 2, 14, grime=.3)
PLATE = AT.region(256, 200).fill((.045, .045, .045), .5)
pcx, pcy = 128, 102
for k in range(31):
    a = RAD(-140 + 280 * k / 30)
    if k in (10, 20):
        continue
    L = 13 if k % 5 == 0 else 8
    PLATE.line(pcx + math.sin(a) * 74, pcy - math.cos(a) * 74, pcx + math.sin(a) * (74 + L), pcy - math.cos(a) * (74 + L),
               2.0, (.78, .76, .70), frac=False)
for g in range(3):
    for k in range(40):
        a = RAD(-138 + g * 94 + 84 * k / 39)
        PLATE.disc(pcx + math.sin(a) * 92, pcy - math.cos(a) * 92, 1.0, (.70, .68, .62), frac=False)
PLATE.noise(.25, 4, 12)
TVRING = AT.region(128, 128).fill((.58, .56, .50), .5).disc(.5, .5, 36, (.05, .05, .05), frac=False)
for k in range(12):
    a = 2 * PI * k / 12
    TVRING.line(64 + math.sin(a) * 46, 64 - math.cos(a) * 46, 64 + math.sin(a) * 58, 64 - math.cos(a) * 58, 3, INK, frac=False)
TVRING.noise(.15, 3, 13)
BLK = AT.region(32, 32).fill((.04, .04, .04), .5)
DIAL = AT.material(normal=.3)


def root(v):
    return m.empty(f"{K}.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"{K}.{v}.{p}", loc, parent, rot)


def B(name, c, s, mat, parent, bev=.002, rot=(0, 0, 0), uv=.08):
    return m.box(name, c, s, mat, parent, bev, rot, uv)


def C(name, c, r, d, mat, parent, axis="Z", verts=16, bev=.001, uv=.06):
    return m.cyl(name, c, r, d, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv)


# ---------------------------------------------------------------- 1 portable CRT TV

def portable_tv():
    v = "portable_tv"
    r = root(v)
    W, H, D, ft = .26, .20, .20, .008
    zc = ft + H / 2
    top = ft + H
    cc.rbox("body", (0, .011, zc), (W, D - .022, H), .02, SHELL, r, "Y", 4, .003, .25)
    w.bezel("front lip", cc.rrect(W, H, .02, 4, 0, zc), cc.rrect(W - .016, H - .016, .013, 4, 0, zc),
            -D / 2, -D / 2 + .024, SHELL, r, inner_y=-D / 2 + .004, uv=.25, bev=.001)
    sx, sz = -.034, zc + .002
    w.bezel("front panel", cc.rrect(W - .015, H - .015, .012, 4, 0, zc), cc.rrect(.170, .150, .014, 4, sx, sz),
            -D / 2 + .0035, -D / 2 + .007, BLACK, r, uv=.1)
    # screen: recessed black bezel + bulged dark glass
    w.bezel("screen bezel", cc.rrect(.176, .156, .014, 4, sx, sz), cc.rrect(.150, .128, .016, 4, sx, sz),
            -D / 2 + .0028, -D / 2 + .022, BLACK, r, inner_y=-D / 2 + .011, uv=.1)

    def glass(u, vv):
        bul = .007 * (1 - (2 * u - 1) ** 2) * (1 - (2 * vv - 1) ** 2)
        return (sx + (u - .5) * .150, -D / 2 + .017 - bul, sz + (vv - .5) * .128)
    w.surface("crt glass", 10, 8, glass, GLASS, r)
    # right control panel: tuning dial with ring, speaker slots, small buttons
    kx, kz = .088, zc + .046
    mb = MB()
    mb.disk(DIAL, (kx, -D / 2 + .0028, kz), .031, "-Y", 32, TVRING)
    mb.fquad(DARK, (kx, -D / 2 + .0029, zc - .035), .052, .072, "-Y")
    for i in range(10):
        mb.box(BLACK, (kx, -D / 2 + .0018, zc - .068 + i * .0074), (.054, .003, .0034))
    for i, x in enumerate((.072, .088, .104)):
        mb.cyl(BLACK, (x, -D / 2 + .0015, ft + .014), .0034, .004, "Y", 10)
    for i in range(9):                                            # side vents (right)
        mb.fquad(DARK, (W / 2 + .0004, .012 + i * .0075, zc + .01), .0036, .07, "X")
    for sxx in (-1, 1):
        for syy in (-1, 1):
            mb.cyl(RUBBER, (sxx * .10, syy * .07, ft / 2), .009, ft, "Z", 12)
    mb.build("tv details", r)
    kn = part(v, "knob", (kx, -D / 2 + .002, kz), r)
    w.extrude("knob body", cc.knurl(18, .0205, .0218), "Y", -.016, 0, BLACK, kn, bev=.0012, uv=.05)
    B("knob bar", (0, -.019, 0), (.0075, .008, .041), BLACK, kn, .0025)
    B("knob mark", (0, -.0232, .016), (.0022, .0006, .008), CHROME, kn, 0)
    # carry handle: chrome posts + black bar
    for sxx in (-1, 1):
        B("handle post", (sxx * .092, -.012, top + .012), (.012, .014, .026), CHROME, r, .003)
        B("handle foot", (sxx * .092, -.012, top + .0015), (.022, .02, .003), CHROME, r, .001)
    C("handle bar", (0, -.012, top + .026), .0075, .20, BLACK, r, axis="X", verts=16, bev=.002)
    # telescopic antenna from the back-right corner, pulled out a little and leaning left
    base = (.105, .062, top)
    B("antenna swivel", (base[0], base[1], top + .006), (.016, .016, .012), CHROME, r, .003)
    d = np.array((-.66, .10, .74))
    d /= np.linalg.norm(d)
    p = np.array((base[0], base[1], top + .010))
    for L, rr in ((.052, .0036), (.047, .003), (.042, .0025), (.037, .0019)):
        q = p + d * L
        pc.rod("antenna", tuple(p), tuple(q), rr, CHROME, r, verts=10)
        p = q - d * .006
    m.sphere("antenna tip", tuple(p + d * .008), .0042, CHROME, r, seg=12)
    m.anim(kn, "rotation_euler", [(1, (0, 0, 0)), (6, (0, RAD(45), 0)), (12, (0, RAD(90), 0)),
                                  (20, (0, RAD(30), 0)), (28, (0, 0, 0))], f"{K}.{v}:tune")
    return r


# ---------------------------------------------------------------- 2 handheld radio

def handheld_radio():
    v = "handheld_radio"
    r = root(v)
    Wd, Dd, Hb = .072, .040, .118
    cc.rbox("body", (0, 0, Hb / 2), (Wd, Dd, Hb), .007, RADIO, r, "Z", 4, .003, .08)
    cc.rbox("head", (0, .0, Hb + .0065), (Wd - .006, Dd - .005, .013), .005, RADIO, r, "Z", 3, .002, .08)
    mb = MB()
    mb.fquad(DARK, (.011, -Dd / 2 - .0002, .089), .041, .058, "-Y")
    for i in range(11):
        mb.box(RADIO, (.011, -Dd / 2 - .0012, .063 + i * .0052), (.040, .0026, .0026), uv=.05)
    mb.box(RADIO, (-.019, -Dd / 2 - .0008, .089), (.008, .0018, .06), uv=.05)
    mb.cyl(BLACK, (-Wd / 2 - .001, .006, .064), .0032, .004, "X", 10)
    mb.disk(DARK, (-Wd / 2 - .0031, .006, .064), .0016, "-X", 8)
    for z in (.012, .118):
        mb.cyl(CHROME, (.022, -Dd / 2 - .0004, z), .0018, .0012, "Y", 8)
    mb.box(RADIO, (0, Dd / 2 + .004, .072), (.03, .005, .07), uv=.05)            # belt clip
    mb.box(RADIO, (0, Dd / 2 + .002, .106), (.03, .006, .008), uv=.05)
    # rubber antenna (lathe) + collar, ridged knob (top right)
    ax, ay = -.015, .002
    prof = [(.0075, 0), (.0075, .009), (.0064, .010)]
    for k in range(3):
        prof += [(.0066, .012 + k * .005), (.0060, .0145 + k * .005)]
    prof += [(.0058, .028), (.0050, .048), (.0044, .060), (.0036, .065), (.0018, .0685), (0, .0695)]
    mb.lathe(BLACK, prof, (ax, ay, Hb + .013), "Z", 14)
    mb.cyl(BLACK, (.017, .0, Hb + .0145), .0075, .004, "Z", 12)
    mb.build("radio details", r)
    w.extrude("knob", [(x + .017, y) for x, y in cc.knurl(18, .0118, .0128)], "Z", Hb + .016, Hb + .034, BLACK, r,
              bev=.0008, uv=.04)
    # push-to-talk on the left side
    pz, py = .088, -.009
    pt = part(v, "ptt", (-Wd / 2, py, pz), r)
    cc.rbox("ptt button", (-.0028, 0, 0), (.0075, .018, .03), .0045, PTT, pt, "X", 3, .0014, .04)
    m.anim(pt, "location", [(1, (-Wd / 2, py, pz)), (4, (-Wd / 2 + .0032, py, pz)),
                            (14, (-Wd / 2 + .0032, py, pz)), (18, (-Wd / 2, py, pz))], f"{K}.{v}:ptt")
    return r


# ---------------------------------------------------------------- 3 analogue multimeter with leads

def analog_multimeter():
    v = "analog_multimeter"
    r = root(v)
    Wm, Hm, Dm = .135, .19, .05
    mx = -.055
    cc.rbox("case", (mx, 0, Hm / 2), (Wm, Dm, Hm), .012, CASE, r, "Y", 4, .003, .2)
    fz = .141
    yF = -Dm / 2 - .0006
    w.bezel("window frame", cc.rrect(.116, .076, .006, 3, mx, fz), cc.rrect(.104, .064, .004, 3, mx, fz),
            -Dm / 2 - .0052, -Dm / 2 + .001, BLACK, r, inner_y=-Dm / 2 - .0042, uv=.05)
    mb = MB()
    mb.fquad(DIAL, (mx, yF, fz), .104, .064, "-Y", FACE)
    mb.fquad(MGLASS, (mx, -Dm / 2 - .0040, fz), .104, .064, "-Y")
    mb.box({"ny": DIAL, "*": DIAL}, (mx, -Dm / 2 - .0008, .057), (.114, .0024, .086), uv={"ny": PLATE, "*": BLK})
    mb.cyl(BLACK, (mx, yF - .0006, .113), .005, .0016, "Y", 12)                 # needle pivot boss
    mb.cyl(BLACK, (mx, -Dm / 2 - .0012, .1035), .0032, .003, "Y", 10)          # zero screw
    for x, mat in ((mx - .04, RED), (mx + .04, BLACK)):
        mb.cyl(mat, (x, -Dm / 2 - .0035, .024), .0068, .005, "Y", 14)
        mb.disk(DARK, (x, -Dm / 2 - .0061, .024), .0028, "-Y", 10)
    for sxx in (-1, 1):
        mb.box(RUBBER, (mx + sxx * .05, 0, .002), (.016, .036, .004))
    mb.build("meter details", r)
    nd = part(v, "needle", (mx, yF - .0018, .113), r, rot=(0, RAD(-38), 0))
    B("needle", (0, -.0004, .031), (.0011, .0007, .058), BLACK, nd, 0)
    B("needle tail", (0, -.0004, -.003), (.002, .0007, .008), BLACK, nd, 0)
    sz = .060
    sel = part(v, "selector", (mx, -Dm / 2 - .002, sz), r, rot=(0, RAD(-50), 0))
    C("selector skirt", (0, -.004, 0), .0262, .008, BLACK, sel, axis="Y", verts=32, bev=.0015)
    B("selector bar", (0, -.012, 0), (.0095, .012, .05), BLACK, sel, .003)
    B("selector mark", (0, -.0182, .019), (.0024, .0006, .009), cc.flat(PRE + "mark white", (.82, .80, .74), 0, .5), sel, 0)
    # test leads lying beside the case
    for x0, mat, R_, cyc, ph in ((.072, RED, .040, (.066, -.004), 0.0), (.098, LBLK, .036, (.072, .006), 1.3)):
        lb = MB()
        prof = [(0, 0), (.0048, .003), (.0054, .014), (.0058, .062), (.0074, .068), (.0074, .073), (.0042, .076),
                (.0038, .086), (.0014, .090)]
        with lb.at((x0, .040, .0076), (RAD(90), 0, RAD(-6))):
            lb.lathe(mat, prof, (0, 0, 0), "Z", 12)
            lb.cyl(STEEL, (0, 0, .102), .0011, .026, "Z", 6, r2=.0005)
        lb.build("probe", r)
        pts = [(x0, .040, .0075), (x0 - .004, .050, .006)]
        n = 26
        for i in range(n + 1):
            t = i / n
            a = ph + 2 * PI * 1.6 * t
            pts.append((cyc[0] + math.cos(a) * R_, cyc[1] + math.sin(a) * R_ * .8, .004 + .010 * t))
        pts.append((mx + .085, .012, .006))
        pts.append((mx + .07, .004, .0035))
        w.sweep("lead", w.bezier_pts(pts, 60), .0021, mat, r, segs=7)
    keys_sel = [(1, (0, RAD(-50), 0)), (5, (0, RAD(-20), 0)), (10, (0, RAD(-20), 0)), (14, (0, RAD(10), 0)),
                (22, (0, RAD(10), 0)), (28, (0, RAD(-50), 0))]
    keys_nd = [(1, (0, RAD(-38), 0)), (5, (0, RAD(-38), 0)), (9, (0, RAD(-4), 0)), (11, (0, RAD(-12), 0)),
               (16, (0, RAD(28), 0)), (19, (0, RAD(20), 0)), (23, (0, RAD(24), 0)), (28, (0, RAD(-38), 0))]
    m.anim(sel, "rotation_euler", keys_sel, f"{K}.{v}:range")
    m.anim(nd, "rotation_euler", keys_nd, f"{K}.{v}:range")
    return r


# ---------------------------------------------------------------- 4 wooden tube radio

def _radio_outline(Wr, Hr, rt, rb, seg, cz):
    pts = []
    for cx_, cz_, rr, a0 in ((Wr / 2 - rt, Hr / 2 - rt, rt, 0), (-Wr / 2 + rt, Hr / 2 - rt, rt, 90),
                             (-Wr / 2 + rb, -Hr / 2 + rb, rb, 180), (Wr / 2 - rb, -Hr / 2 + rb, rb, 270)):
        for i in range(seg + 1):
            a = RAD(a0 + 90 * i / seg)
            pts.append((cx_ + rr * math.cos(a), cz + cz_ + rr * math.sin(a)))
    return pts


def tube_radio():
    v = "tube_radio"
    r = root(v)
    Wr, Hr, Dr, ft = .30, .17, .14, .008
    zc = ft + Hr / 2
    w.extrude("cabinet", _radio_outline(Wr, Hr, .042, .012, 6, zc), "Y", -Dr / 2 + .006, Dr / 2, WOOD, r, .004, .3)
    w.bezel("front lip", _radio_outline(Wr, Hr, .042, .012, 6, zc), _radio_outline(Wr - .026, Hr - .026, .03, .006, 6, zc),
            -Dr / 2, -Dr / 2 + .007, WOOD, r, inner_y=-Dr / 2 + .0045, uv=.3, bev=.0012)
    mb = MB()
    gx, gz, gw, gh = -.072, zc - .002, .122, .118
    mb.box(WOOD, (gx, -Dr / 2 + .0062, gz), (gw + .012, .002, gh + .012), uv=.3)                # grille frame
    mb.box(CLOTH, (gx, -Dr / 2 + .0050, gz), (gw, .002, gh), uv=.12)
    dx, dz = .078, zc + .03
    mb.fquad(DIAL, (dx, -Dr / 2 + .0058, dz), .086, .056, "-Y", WIN)
    for sxx in (-1, 1):
        for syy in (-1, 1):
            mb.box(BAKE, (sxx * (Wr / 2 - .03), syy * (Dr / 2 - .025), ft / 2), (.03, .018, ft), uv=.05)
    mb.build("radio details", r)
    w.bezel("dial frame", cc.rrect(.098, .068, .006, 3, dx, dz), cc.rrect(.086, .056, .004, 3, dx, dz),
            -Dr / 2 + .0005, -Dr / 2 + .0065, BAKE, r, inner_y=-Dr / 2 + .0035, uv=.05)
    # knobs: left = volume (static), right = tuning (clip) moving the dial pointer
    kz = ft + .038
    for name, x in (("volume knob", .052), ("tune", .104)):
        if name == "tune":
            kn = part(v, "tune", (x, -Dr / 2 + .004, kz), r)
            par, c0 = kn, (0, 0, 0)
        else:
            par, c0 = r, (x, -Dr / 2 + .004, kz)
        w.lathe(name + " skirt", [(.0175, 0), (.0175, .003), (.0155, .005)], BAKE, par,
                loc=(c0[0], c0[1], c0[2]), axis="-Y", segs=28, cap=False)
        w.extrude(name + " grip", [(c0[0] + x_, c0[2] + z_) for x_, z_ in cc.knurl(14, .0128, .0138)], "Y",
                  c0[1] - .016, c0[1] - .004, BAKE, par, bev=.001, uv=.04)
        w.disk(name + " cap", .0118, BAKE, par, loc=(c0[0], c0[1] - .0162, c0[2]), axis="-Y", segs=24)
    pt = part(v, "pointer", (dx - .03, -Dr / 2 + .0052, dz), r)
    B("pointer", (0, 0, 0), (.0014, .0007, .046), cc.flat(PRE + "pointer red", (.55, .08, .05), 0, .4), pt, 0)
    m.anim(kn, "rotation_euler", [(1, (0, 0, 0)), (12, (0, RAD(150), 0)), (18, (0, RAD(150), 0)), (30, (0, 0, 0))],
           f"{K}.{v}:tune")
    p0 = (dx - .03, -Dr / 2 + .0052, dz)
    m.anim(pt, "location", [(1, p0), (12, (p0[0] + .055, p0[1], p0[2])), (18, (p0[0] + .055, p0[1], p0[2])), (30, p0)],
           f"{K}.{v}:tune")
    return r


SPECS = [
    ("portable_tv", portable_tv, "hero", "휴대용 흑백 텔레비전", ["shelf", "counter", "table"], [("tune", "click", "채널 돌리기")], 1),
    ("handheld_radio", handheld_radio, "hero", "휴대용 무전기", ["shelf", "counter", "table"], [("ptt", "click", "송신 버튼")], 2),
    ("analog_multimeter", analog_multimeter, "hero", "아날로그 테스터", ["shelf", "counter", "table"],
     [("range", "click", "범위 돌리기")], 3),
    ("tube_radio", tube_radio, "hero", "나무 진공관 라디오", ["shelf", "counter", "table"], [("tune", "click", "튜닝 돌리기")], 4),
]

DIRS = {f"{K}.handheld_radio": (-.32, -1.0, .30), f"{K}.analog_multimeter": (.18, -1.0, .40)}
cc.run(KIT, K, PRE, SPECS, "code", dirs=DIRS, meta={"shop": "CODE", "supplement_of": "props_code", "source": "IMAGE_ASSETS.md"},
       poses=[("analog_multimeter", 16, "_range"), ("tube_radio", 14, "_tune")])
print("CODE_C_DONE", flush=True)
