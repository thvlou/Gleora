"""UI 보조 키트 — 계기·스위치 부품상 물건 4종 (props_ui_b, ITEMS_B.md 3단계).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_ui_b.py [-- only=oscilloscope_small nosheet nopreview norender]

- 기존 props_ui 와 같은 세계: 해머톤·크링클 도장, 베이클라이트 노브, 크롬 베젤, 호두나무 받침.
- 패널 인쇄·계기 눈금·화면은 webui_common 아틀라스(5x7 비트맵 숫자·기호만, 단어 없음).
- hero: 소형 오실로스코프 — 전원 토글을 켜면 표시등 → 화면 형광 → 파형 순서로 켜진다 (toggle).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import market_core as m  # noqa: E402
import webui_common as w  # noqa: E402
import print_common as pc  # noqa: E402
import props_b_common_guw as cg  # noqa: E402

KIT, K, PRE = "props_ui_b", "UI", "ui b "
pi = math.pi
cg.setup()

# ---------------------------------------------------------------- materials (same families as props_ui)
CAB = w.PBR("ui b blue-grey hammertone", "hammertone", (.30, .36, .40), seed=131, size=512, normal=.6)
HAMMER = w.PBR("ui b green hammertone", "hammertone", (.33, .40, .36), seed=132, size=256, normal=.6)
CRINK = w.PBR("ui b black crinkle", "crinkle", (.045, .045, .045), seed=133, size=256, normal=.6)
GREYST = w.PBR("ui b grey enamel", "enamel_steel", (.52, .54, .52), seed=134, size=256, normal=.5)
BLACKB = w.PBR("ui b black bakelite", "bakelite", (.03, .028, .026), seed=135, size=256, normal=.3)
BROWNB = w.PBR("ui b brown bakelite", "bakelite", (.11, .05, .028), seed=136, size=256, normal=.3)
BRUSHED = w.PBR("ui b brushed aluminium", "brushed", (.72, .72, .70), metallic=1.0, seed=137, size=256, normal=.3)
CHROME = w.PBR("ui b chrome", "chrome", metallic=1.0, seed=138, size=256, normal=.3)
BRASS = w.PBR("ui b brass", "brass", metallic=1.0, seed=139, size=256, normal=.3)
RUBBER = w.PBR("ui b rubber", "rubber", seed=140, size=256, normal=.5)
WALNUT = w.PBR("ui b walnut", "wood", (.28, .16, .09), seed=141, size=256, normal=.4)
GREYPL = w.PBR("ui b grey plastic", "aged_plastic", (.40, .41, .41), seed=142, size=256, normal=.35)
WHITE = w.FLAT("ui b white fill", (.9, .88, .82), 0, .5)
INDEX = w.FLAT("ui b index black", (.02, .02, .02), 0, .5)
SLOTBK = w.FLAT("ui b slot black", (.012, .012, .012), 0, .8)
NEEDLE = w.FLAT("ui b needle red", (.75, .06, .03), 0, .4)
NEEDLE_W = w.FLAT("ui b needle white", (.92, .9, .84), 0, .4)
GLASS = w.FLAT("ui b glass", (.85, .88, .86), 0, .03, alpha=.12)
NICKEL = w.FLAT("ui b nickel", (.70, .70, .68), 1.0, .25)
INSUL = w.FLAT("ui b white insulator", (.86, .85, .80), 0, .4)
JEWEL_OFF = w.FLAT("ui b jewel red dark", (.30, .03, .02), 0, .12)
JEWEL_ON = w.FLAT("ui b jewel red lit", (.95, .12, .05), 0, .1, emission=((.95, .12, .05), 3.0))
JEWEL = {c: w.FLAT(f"ui b jewel {c}", col, 0, .08, emission=(col, 1.0)) for c, col in
         (("green", (.1, .75, .15)), ("amber", (.95, .5, .05)))}
CORD = {c: w.FLAT(f"ui b cord {c}", col, 0, .45) for c, col in
        (("red", (.55, .05, .04)), ("yellow", (.85, .62, .06)), ("blue", (.06, .18, .5)), ("green", (.08, .38, .16)),
         ("black", (.025, .025, .025)), ("grey", (.38, .39, .38)))}
WIRE = {c: w.FLAT(f"ui b wire {c}", col, 0, .5) for c, col in (("red", (.45, .05, .03)), ("black", (.03, .03, .03)),
                                                               ("white", (.8, .78, .72)))}

AT = w.Atlas("ui b print atlas", 1024, bg=(.5, .5, .5), rough=.5, normal=.6)
SC = w.Atlas("ui b screen atlas", 512, bg=(0, 0, 0), rough=.15, emission=1.8, normal=0)
INK_K = (.06, .06, .06)
INK_W = (.90, .88, .82)
rng = np.random.default_rng(23)


def B(name, c, s, mat, parent, bev=.002, rot=(0, 0, 0), uv=.15):
    return m.box(name, c, s, mat, parent, bev, rot, uv)


def C(name, c, r, d, mat, parent, axis="Z", verts=16, bev=.001, uv=.12):
    return m.cyl(name, c, r, d, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv)


def root(v):
    return m.empty(f"UI.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"UI.{v}.{p}", loc, parent, rot)


def satin_bg(cv, col=(.70, .70, .67)):
    n = max(cv.H, cv.W)
    br = m.fbm(n, 6, rng, 4, sx=.02, sy=40)[:cv.H, :cv.W]
    cv.alb[:] = np.asarray(col) * (.88 + .18 * br[..., None])
    cv.rough[:] = .34 + .12 * br
    cv.h[:] = br * .2


def crinkle_bg(cv, col=(.045, .045, .045)):
    n = max(cv.H, cv.W)
    g = m.fbm(n, 60, rng, 3)[:cv.H, :cv.W]
    cv.alb[:] = np.asarray(col) * (.75 + .5 * g[..., None])
    cv.rough[:] = .6 + .2 * g
    cv.h[:] = g * .6


def fmap(W, H, wpx, hpx, cx=0.0, cz=0.0):
    return lambda x, z: ((x - cx + W / 2) / W * wpx, (cz + H / 2 - z) / H * hpx)


def knob(name, loc, r_, parent, mat=BLACKB, skirt=None, axis="-Y", h=.016, flutes=0, pointer=True):
    """Instrument knob on a front face (axis = facing). Optional brushed skirt with index line."""
    x, y, z = loc
    if skirt:
        w.lathe(name + " skirt", [(skirt, 0), (skirt, .003), (skirt * .92, .0045), (r_ * 1.02, .005)], BRUSHED, parent,
                loc=loc, axis=axis, segs=28)
        B(name + " index", (x, y - .0046, z + skirt * .82), (.0016, .0008, skirt * .26), INDEX, parent, 0)
    w.lathe(name, [(r_, 0), (r_, h * .25), (r_ * .93, h * .7), (r_ * .82, h * .95), (r_ * .6, h), (0, h * 1.01)], mat,
            parent, loc=loc, axis=axis, segs=24)
    if flutes:
        for i in range(flutes):
            a = 2 * pi * i / flutes
            B(name + " flute", (x + math.sin(a) * r_ * .97, y - h * .45, z + math.cos(a) * r_ * .97),
              (r_ * .16, h * .7, r_ * .16), mat, parent, .0005, rot=(0, a, 0))
    if pointer:
        B(name + " line", (x, y - h * 1.01 - .0002, z + r_ * .36), (max(.0012, r_ * .1), .0008, r_ * .55), WHITE, parent,
          0)


def bnc(name, loc, parent):
    x, y, z = loc
    C(name + " nut", (x, y - .0012, z), .0078, .0024, NICKEL, parent, axis="Y", verts=6)
    w.lathe(name + " body", [(.0058, 0), (.0058, .011), (.0052, .0115), (.0046, .0115)], NICKEL, parent,
            loc=(x, y - .0024, z), axis="-Y", segs=18, cap=False)
    for s in (-1, 1):
        C(name + " pin", (x + s * .0064, y - .0085, z), .0011, .003, NICKEL, parent, axis="X", verts=6, bev=0)
    w.disk(name + " insulator", .0044, INSUL, parent, loc=(x, y - .012, z), axis="-Y", segs=14)
    C(name + " centre", (x, y - .0125, z), .0007, .002, BRASS, parent, axis="Y", verts=6, bev=0)


# ================================================================ HERO: small oscilloscope
cv_scope, UV_SCOPE = AT.region("scope panel", 512, 348)
cv_g0, UV_G0 = AT.region("gauge 0", 248, 248)
cv_g1, UV_G1 = AT.region("gauge 1", 248, 248)
cv_g2, UV_G2 = AT.region("gauge 2", 248, 248)
cv_crt, UV_CRT_OFF = AT.region("crt off", 248, 248)
cv_tplate, UV_TPLATE = AT.region("thumb plate", 256, 160)
cv_tdig, UV_TDIG = AT.region("thumb digits", 160, 48)
cv_tbtn, UV_TBTN = AT.region("thumb buttons", 64, 32)
cv_patch, UV_PATCH = AT.region("patch face", 680, 90)
cv_glow, UV_CRT_GLOW = SC.region("crt glow", 254, 254)
cv_trace, UV_CRT_TRACE = SC.region("crt trace", 254, 254)


def graticule(cv, col, major_w=1.1, alpha=1.0):
    S = cv.W
    c = S / 2
    gw, gh = S * .78, S * .62
    nx, ny = 10, 8
    for i in range(nx + 1):
        x = c - gw / 2 + i * gw / nx
        cv.line(x, c - gh / 2, x, c + gh / 2, major_w, col, alpha)
    for j in range(ny + 1):
        y = c - gh / 2 + j * gh / ny
        cv.line(c - gw / 2, y, c + gw / 2, y, major_w, col, alpha)
    for k in range(nx * 5 + 1):
        x = c - gw / 2 + k * gw / (nx * 5)
        cv.line(x, c - 3, x, c + 3, .8, col, alpha)
    for k in range(ny * 5 + 1):
        y = c - gh / 2 + k * gh / (ny * 5)
        cv.line(c - 3, y, c + 3, y, .8, col, alpha)


def draw_screens():
    S = cv_crt.W
    yy, xx = np.mgrid[0:S, 0:S] / S
    rr = np.sqrt((xx - .5) ** 2 + (yy - .5) ** 2) * 2
    # unlit: dark green-grey glass with faint graticule and a soft reflection
    cv_crt.alb[:] = np.array((.05, .075, .065))[None, None] * (1 - .4 * rr[..., None] ** 2)
    cv_crt.alb[:] += (np.clip(1 - np.sqrt((xx - .32) ** 2 + (yy - .28) ** 2) * 3.2, 0, 1) ** 2 * .10)[..., None]
    cv_crt.rough[:] = .08
    cv_crt.h[:] = 0
    graticule(cv_crt, (.16, .22, .19), 1.0, .9)
    # lit: phosphor glow + lit graticule; trace = same + bright sine and a dot
    S2 = cv_glow.W
    yy, xx = np.mgrid[0:S2, 0:S2] / S2
    rr = np.sqrt((xx - .5) ** 2 + (yy - .5) ** 2) * 2
    base = np.array((.03, .16, .09))[None, None] * (1 - .55 * rr[..., None] ** 2) + .015
    for cv in (cv_glow, cv_trace):
        cv.alb[:] = base
        graticule(cv, (.30, .62, .42), 1.1, .9)
    ink = np.zeros((S2, S2, 3))
    tmp = w.Canvas(ink, np.zeros((S2, S2)), np.zeros((S2, S2)))
    pts = []
    gw = S2 * .78
    for i in range(121):
        t = i / 120
        x = S2 / 2 - gw / 2 + t * gw
        y = S2 / 2 - S2 * .2 * math.sin(t * 2 * pi * 2.5) * (1 - .15 * t)
        pts.append((x, y))
    for p, q in zip(pts, pts[1:]):
        tmp.line(p[0], p[1], q[0], q[1], 2.6, (.65, 1.0, .65))
    halo = ink.copy()
    for _ in range(4):
        halo = (halo + np.roll(halo, 2, 0) + np.roll(halo, -2, 0) + np.roll(halo, 2, 1) + np.roll(halo, -2, 1)) / 5
    cv_trace.alb[:] = np.clip(cv_trace.alb + ink * .9 + halo * 1.4, 0, 1)


LAY = dict(crt=(-.058, .112), volts=(.052, .128), time=(.052, .074), vpos=(.1, .14), hpos=(.1, .085),
           level=(.1, .058), slide1=(.013, .13), slide2=(.013, .076), power=(-.098, .031), pilot=(-.076, .031),
           inten=(-.05, .031), focus=(-.026, .031), bnc1=(.022, .029), bnc2=(.054, .029), cal=(.086, .029))
SCALE_R = .0235


def draw_scope_panel(PW, PH, zc):
    cv = cv_scope
    satin_bg(cv, (.72, .72, .69))
    fm = fmap(PW, PH, cv.W, cv.H, 0, zc)
    blue = (.30, .44, .60)
    boxes = [(.003, .162, .116, .1, blue), (.003, .098, .116, .047, (.56, .56, .53)),
             (-.114, .052, -.004, .017, None), (.003, .045, .116, .017, None)]
    for (x0, z0, x1, z1, col) in boxes:
        a, b = fm(x0, z0)
        c, d = fm(x1, z1)
        if col:
            cv.rect(a, b, c, d, col, .5, rough=.4)
        for (p, q, r_, s_) in ((a, b, c, b), (c, b, c, d), (a, d, c, d), (a, b, a, d)):
            cv.line(p, q, r_, s_, 1.1, INK_K, height=-.6)
    for key, labs in (("volts", ["5", "2", "1", ".5", ".2", ".1", "50", "20", "10"]),
                      ("time", ["1", ".5", ".2", ".1", "50", "20", "10", "5", "2"])):
        cx, cy = fm(*LAY[key])
        R = SCALE_R / PW * cv.W
        cv.ticks(cx, cy, R * .74, R * .86, -135, 135, len(labs), 1.3, INK_K, height=-.6)
        for i, t in enumerate(labs):
            a = math.radians(-135 + 270 * i / (len(labs) - 1))
            cv.ctext(t, cx + math.sin(a) * R * 1.06, cy - math.cos(a) * R * 1.06, 1.1, INK_K, height=-.6)
    for key in ("vpos", "hpos", "level", "inten", "focus"):
        cx, cy = fm(*LAY[key])
        cv.arc(cx, cy, .0115 / PW * cv.W, -135, 135, 1.0, INK_K, height=-.6)
    for key, dz, sym in (("vpos", -.0165, "v"), ("hpos", -.0155, "h"), ("inten", .0155, "sun"), ("focus", .0155, "foc")):
        x, z = LAY[key]
        cx, cy = fm(x, z + dz)
        if sym == "v":
            for (a_, b_, c_, d_) in ((0, -5, 0, 5), (-3, -2, 0, -5), (3, -2, 0, -5), (-3, 2, 0, 5), (3, 2, 0, 5)):
                cv.line(cx + a_, cy + b_, cx + c_, cy + d_, 1.2, INK_K, height=-.6)
        elif sym == "h":
            for (a_, b_, c_, d_) in ((-6, 0, 6, 0), (-6, 0, -3, -3), (-6, 0, -3, 3), (6, 0, 3, -3), (6, 0, 3, 3)):
                cv.line(cx + a_, cy + b_, cx + c_, cy + d_, 1.2, INK_K, height=-.6)
        elif sym == "sun":
            cv.disk(cx, cy, 2.4, INK_K, height=-.6)
            for k in range(8):
                a = k * pi / 4
                cv.line(cx + math.cos(a) * 3.8, cy + math.sin(a) * 3.8, cx + math.cos(a) * 6, cy + math.sin(a) * 6, 1,
                        INK_K, height=-.6)
        else:
            cv.disk(cx, cy, 5, INK_K, r_in=3.8, height=-.6)
            cv.disk(cx, cy, 1.6, INK_K, height=-.6)
    for key in ("slide1", "slide2"):
        sx, sz = LAY[key]
        for k, sym in enumerate(("~", "g", "=")):
            cx, cy = fm(sx + .008, sz + .008 - k * .008)
            if sym == "g":
                for (a_, b_, c_, d_) in ((-3.5, -1, 3.5, -1), (-2.3, 1.2, 2.3, 1.2), (-1.1, 3.2, 1.1, 3.2), (0, -1, 0, -4)):
                    cv.line(cx + a_, cy + b_, cx + c_, cy + d_, 1.0, INK_K, height=-.6)
            else:
                cv.ctext(sym, cx, cy, 1.05, INK_K, height=-.6)
    for key, t in (("bnc1", "1"), ("bnc2", "2"), ("cal", ".5")):
        x, z = LAY[key]
        cv.ctext(t, *fm(x, z + .0115), 1.3, INK_K, height=-.6)
    cx, cy = fm(LAY["power"][0], LAY["power"][1] + .0135)
    cv.disk(cx, cy, 5.2, INK_K, r_in=4.0, height=-.6)
    cv.rect(cx - .7, cy - 7, cx + .7, cy - 1, INK_K, height=-.6)
    cv.ctext("1", *fm(.009, .156), 1.6, INK_W, height=-.6)
    cv.grime(np.random.default_rng(4), .14)


def oscilloscope_small():
    v = "oscilloscope_small"
    r = root(v)
    W, H, Dc = .25, .165, .24
    z0 = .008
    zc = z0 + H / 2
    yF = -Dc / 2
    B("cabinet", (0, .0, zc), (W, Dc, H), CAB, r, .007, uv=.09)
    for sx in (-1, 1):
        for i in range(7):
            B("side louvre", (sx * (W / 2 + .0002), .02 + i * .013, zc + .035), (.002, .006, .045), SLOTBK, r, .0008)
    for x in (-.1, .1):
        for y in (-.09, .09):
            C("foot", (x, y, z0 / 2), .012, z0, RUBBER, r, verts=14)
    PW, PH = W - .014, H - .014
    B("front panel", (0, yF - .0015, zc), (PW + .002, .003, PH + .002), BRUSHED, r, .0008)
    yp = yF - .003
    w.quad("panel print", (0, yp - .0001, zc), PW, PH, AT.mat(), r, uvrect=UV_SCOPE)
    draw_scope_panel(PW, PH, zc)
    w.screws("panel screw", [(sx * (PW / 2 - .006), yp, zc + sz * (PH / 2 - .006)) for sx in (-1, 1) for sz in (-1, 1)],
             .003, CHROME, r, axis="-Y", h=.0014)
    # CRT hood, unlit glass; lit glow and trace discs wait behind the glass until switched on
    cx, cz = LAY["crt"]
    Rs = .038
    w.lathe("crt hood", [(.046, 0), (.046, .003), (.0442, .013), (.0392, .0138), (Rs, .0045), (Rs, .0005)], BLACKB, r,
            loc=(cx, yp, cz), axis="-Y", segs=40)
    w.disk("crt glass", Rs, AT.mat(), r, loc=(cx, yp - .004, cz), axis="-Y", segs=40, uvrect=UV_CRT_OFF)
    w.screws("hood screw", [(cx + sx * .033, yp - .0035, cz - .033) for sx in (-1, 1)], .002, CHROME, r, axis="-Y",
             h=.001)
    scr = part(v, "screen", (cx, yp + .002, cz), r)
    w.disk("crt glow", Rs, SC.mat(), scr, loc=(0, -.0045, 0), axis="-Y", segs=40, uvrect=UV_CRT_GLOW)
    trc = part(v, "trace", (cx, yp + .0028, cz), r)
    w.disk("crt trace", Rs, SC.mat(), trc, loc=(0, -.005, 0), axis="-Y", segs=40, uvrect=UV_CRT_TRACE)
    for key in ("volts", "time"):
        x, z = LAY[key]
        knob(key + " knob", (x, yp, z), .011, r, BLACKB, skirt=.0165, h=.015, flutes=12)
    for key in ("vpos", "hpos", "level", "inten", "focus"):
        x, z = LAY[key]
        knob("small knob", (x, yp, z), .0066, r, BLACKB, h=.011)
    for key, pos in (("slide1", 0), ("slide2", 2)):
        sx, sz = LAY[key]
        B("slide slot", (sx, yp - .0004, sz), (.0045, .001, .02), SLOTBK, r, 0)
        B("slide knob", (sx, yp - .002, sz + .0065 - pos * .0065), (.0055, .004, .0058), BLACKB, r, .001)
    for key in ("bnc1", "bnc2"):
        x, z = LAY[key]
        bnc("bnc", (x, yp, z), r)
    x, z = LAY["cal"]
    C("cal post", (x, yp - .004, z), .0032, .008, BRASS, r, axis="Y", verts=10)
    w.sweep("cal loop", w.bezier_pts([(x, yp - .008, z), (x, yp - .013, z + .005), (x, yp - .016, z),
                                       (x, yp - .013, z - .005), (x, yp - .0085, z + .0002)], 10), .0009, NICKEL, r,
            segs=5)
    tx, tz = LAY["power"]
    C("toggle bushing", (tx, yp - .004, tz), .0045, .008, CHROME, r, axis="Y", verts=12)
    C("toggle nut", (tx, yp - .0015, tz), .0072, .003, CHROME, r, axis="Y", verts=6)
    tg = part(v, "power_switch", (tx, yp - .008, tz), r, rot=(.45, 0, 0))
    w.sweep("toggle bat", [(0, 0, 0), (0, -.02, 0)], lambda t: .0021 + .0011 * t, CHROME, tg, segs=10)
    m.sphere("bat tip", (0, -.0205, 0), .0032, CHROME, tg, seg=10)
    px_, pz_ = LAY["pilot"]
    w.lathe("pilot bezel", [(.0078, 0), (.0078, .005), (.0064, .0068), (.0052, .0068)], CHROME, r,
            loc=(px_, yp, pz_), axis="-Y", segs=16, cap=False)
    w.lathe("pilot jewel", [(.0052, 0), (.0052, .006), (.0036, .0098), (0, .0105)], JEWEL_OFF, r,
            loc=(px_, yp - .0005, pz_), axis="-Y", segs=10, smooth=False)
    lamp = part(v, "pilot", (px_, yp + .006, pz_), r)
    w.lathe("pilot lit", [(.0054, 0), (.0054, .006), (.0038, .0099), (0, .0107)], JEWEL_ON, lamp,
            loc=(0, -.0005, 0), axis="-Y", segs=10, smooth=False)
    zt = z0 + H
    for sx in (-1, 1):
        B("handle block", (sx * .09, -.01, zt + .006), (.016, .03, .012), BLACKB, r, .003)
    w.sweep("handle strap", w.bezier_pts([(-.09, -.01, zt + .009), (-.06, -.02, zt + .011), (0, -.024, zt + .0115),
                                          (.06, -.02, zt + .011), (.09, -.01, zt + .009)], 16), (.004, .009), BLACKB,
            r, segs=8)
    B("rear panel", (0, Dc / 2 + .001, zc), (W - .016, .002, H - .016), GREYPL, r, .001)
    for i in range(6):
        B("rear louvre", (.03, Dc / 2 + .0022, zc + .04 - i * .012), (.09, .0012, .005), SLOTBK, r, 0)
    pts = w.bezier_pts([(-.07, Dc / 2 + .002, .04), (-.072, Dc / 2 + .018, .03), (-.08, Dc / 2 + .03, .006),
                        (-.11, Dc / 2 + .028, .004)], 14)
    w.sweep("mains cord", pts, .0034, CORD["black"], r, segs=7)
    # probe on channel 1, cable down to the shelf, probe lying in front
    bx, bz = LAY["bnc1"]
    C("probe plug", (bx, yp - .019, bz), .0068, .014, NICKEL, r, axis="Y", verts=16)
    w.lathe("probe boot", [(.0055, 0), (.0055, .004), (.0034, .016), (.0028, .02)], CORD["grey"], r,
            loc=(bx, yp - .026, bz), axis="-Y", segs=12)
    ycab = yp - .045
    pts = w.bezier_pts([(bx, yp - .046, bz), (bx + .004, yp - .056, .014), (bx - .006, ycab - .016, .0036),
                        (bx - .05, ycab - .022, .0032), (-.05, ycab - .018, .0032)], 26)
    w.sweep("probe cable", pts, .0024, CORD["grey"], r, segs=7)
    pe = Vector(pts[-1])
    w.lathe("probe body", [(.0028, 0), (.0062, .006), (.0068, .012), (.0062, .05), (.0072, .056), (.0072, .062),
                           (.0058, .066), (.0034, .072)], GREYPL, r, loc=(pe.x, pe.y, .0078), axis="-X", segs=14)
    m.torus("probe ring", (pe.x - .059, pe.y, .0078), .0066, .0009, CORD["blue"], r, axis="X", seg=14)
    C("probe tip", (pe.x - .079, pe.y, .0078), .0012, .014, NICKEL, r, axis="X", verts=8, bev=0)
    w.sweep("tip hook", [(pe.x - .085, pe.y, .0078), (pe.x - .089, pe.y - .002, .0084), (pe.x - .09, pe.y - .004,
                                                                                        .0074)], .0007, NICKEL, r, segs=5)
    gl = w.bezier_pts([(pe.x - .045, pe.y + .006, .006), (pe.x - .05, pe.y + .02, .0025), (pe.x - .07, pe.y + .026,
                                                                                         .0022)], 10)
    w.sweep("ground lead", gl, .0011, CORD["black"], r, segs=5)
    B("ground clip", (pe.x - .076, pe.y + .027, .0022), (.011, .0042, .0034), NICKEL, r, .0008, rot=(0, 0, .3))
    B("clip boot", (pe.x - .066, pe.y + .024, .0026), (.009, .0058, .0048), CORD["black"], r, .0015, rot=(0, 0, .3))
    n = f"UI.{v}:power"
    m.anim(tg, "rotation_euler", [(1, (.45, 0, 0)), (4, (-.45, 0, 0)), (16, (-.45, 0, 0))], n)
    m.anim(lamp, "location", [(1, (px_, yp + .006, pz_)), (4, (px_, yp + .006, pz_)), (5, (px_, yp, pz_)),
                              (16, (px_, yp, pz_))], n)
    m.anim(scr, "location", [(1, (cx, yp + .002, cz)), (7, (cx, yp + .002, cz)), (8, (cx, yp, cz)), (16, (cx, yp, cz))], n)
    m.anim(trc, "location", [(1, (cx, yp + .0028, cz)), (11, (cx, yp + .0028, cz)), (12, (cx, yp, cz)),
                             (16, (cx, yp, cz))], n)
    return r


# ================================================================ items
def patch_bay():
    v = "patch_bay"
    r = root(v)
    PWd, PH = .34, .0445
    B("chassis", (0, .016, .021), (.296, .066, .042), GREYST, r, .002, uv=.06)
    yp = -.0185
    B("rack panel", (0, yp + .0015, PH / 2 + .001), (PWd, .003, PH), CRINK, r, .0008)
    w.quad("panel print", (0, yp - .0001, PH / 2 + .001), PWd - .003, PH - .003, AT.mat(), r, uvrect=UV_PATCH)
    cv = cv_patch
    crinkle_bg(cv)
    fm = fmap(PWd - .003, PH - .003, cv.W, cv.H, 0, PH / 2 + .001)
    xs = [-.132 + i * .024 for i in range(12)]
    rows = (.0325, .0135)
    a, b = fm(-.145, .0435)
    c, d = fm(.145, .0378)
    cv.rect(a, b, c, d, (.86, .84, .76), rough=.8, height=.3)
    for i, x in enumerate(xs):
        cv.ctext(str(i + 1), *fm(x, .0407), 1.05, INK_K)
        cv.ctext(str(i + 13), *fm(x, .0235), 1.05, INK_W, height=.4)
        if i:
            cv.line(*fm(x - .012, .041), *fm(x - .012, .0045), .8, (.5, .5, .48), .5)
    for sx in (-1, 1):
        for sz in (.0105, .034):
            a, b = fm(sx * .1615 - .0045, sz + .0025)
            c, d = fm(sx * .1615 + .0045, sz - .0025)
            cv.rect(a, b, c, d, (.02, .02, .02), height=-1)
            cv.disk((a + c) / 2 - (c - a) / 2, (b + d) / 2, (d - b) / 2, (.02, .02, .02), height=-1)
            cv.disk((a + c) / 2 + (c - a) / 2, (b + d) / 2, (d - b) / 2, (.02, .02, .02), height=-1)
    jacks = []
    for z in rows:
        for x in xs:
            jacks.append((x, z))
            w.lathe("jack ring", [(.0058, 0), (.0058, .0016), (.0049, .0024), (.0038, .0024), (.0036, .001)], NICKEL, r,
                    loc=(x, yp, z), axis="-Y", segs=12, cap=False)
            w.disk("jack hole", .0037, SLOTBK, r, loc=(x, yp - .001, z), axis="-Y", segs=12)
    # patch cords: (from, to, colour, sag depth)
    cords = [((0, 0), (1, 2), "red", .032), ((0, 3), (0, 6), "yellow", .04), ((1, 4), (1, 7), "blue", .028),
             ((0, 8), (1, 10), "green", .036), ((0, 10), (0, 11), "black", .022), ((1, 1), (0, 5), "grey", .045)]
    for (ra, ia), (rb, ib), col, sag in cords:
        ends = []
        for rr_, ii in ((ra, ia), (rb, ib)):
            x, z = xs[ii], rows[rr_]
            C("plug sleeve", (x, yp - .004, z), .0032, .008, NICKEL, r, axis="Y", verts=10)
            w.lathe("plug boot", [(.0052, 0), (.0056, .006), (.0052, .016), (.0036, .024), (.0028, .027)], CORD[col], r,
                    loc=(x, yp - .008, z), axis="-Y", segs=12)
            ends.append(Vector((x, yp - .034, z)))
        p0, p1 = ends
        mid = (p0 + p1) / 2
        low = Vector((mid.x, yp - .034 - sag, .004))
        pts = w.bezier_pts([tuple(p0), tuple(p0 + Vector((0, -.012, -.006))),
                            tuple(Vector((p0.x * .7 + low.x * .3, low.y + .012, .006))), tuple(low),
                            tuple(Vector((p1.x * .7 + low.x * .3, low.y + .012, .006))),
                            tuple(p1 + Vector((0, -.012, -.006))), tuple(p1)], 30)
        w.sweep("patch cord", pts, .0023, CORD[col], r, segs=7)
    return r


def thumbwheel_set():
    v = "thumbwheel_set"
    r = root(v)
    prof = [(-.04, .003), (.04, .003), (.04, .061), (.014, .061), (-.04, .017)]
    w.extrude("housing", prof, "X", -.06, .06, GREYST, r, bev=.003, uv=.06)
    tilt = math.atan2(.058 - .014, .014 + .04)
    face = part(v, "face", (0, -.013, .039), r, rot=(-(pi / 2 - tilt), 0, 0))
    PW_, PH_ = .11, .062
    B("front plate", (0, -.0008, 0), (PW_, .0016, PH_), BRUSHED, face, .0006)
    w.quad("plate print", (0, -.0017, 0), PW_ - .002, PH_ - .002, AT.mat(), face, uvrect=UV_TPLATE)
    satin_bg(cv_tplate, (.70, .70, .67))
    fm = fmap(PW_ - .002, PH_ - .002, cv_tplate.W, cv_tplate.H)
    # gang of 5 push-button thumbwheels between two end plates
    mw, n = .0102, 5
    x0 = -mw * n / 2
    digits = "04729"
    cv_tdig.fill((.03, .03, .03), rough=.4)
    for k, d in enumerate(digits):
        cv_tdig.ctext(d, k * 32 + 16, 24, 4.2, (.94, .92, .84), height=.5)
        cv_tdig.rect(k * 32, 0, k * 32 + 1.5, 48, (.12, .12, .12))
    cv_tbtn.fill((.035, .035, .035), rough=.45)
    cv_tbtn.ctext("+", 16, 16, 2.6, (.9, .88, .82), height=.5)
    cv_tbtn.ctext("-", 48, 16, 2.6, (.9, .88, .82), height=.5)
    for k in range(n):
        x = x0 + mw * (k + .5)
        B("wheel module", (x, -.0045, 0), (mw - .0004, .007, .036), BLACKB, face, .0006)
        u0, v0, u1, v1 = UV_TDIG
        w.quad("digit window", (x, -.0082, 0), mw * .7, .0098, AT.mat(), face,
               uvrect=(u0 + (u1 - u0) * k / 5, v0, u0 + (u1 - u0) * (k + 1) / 5, v1))
        for j, zz in enumerate((.0115, -.0115)):
            B("push button", (x, -.0095, zz), (mw * .66, .004, .0068), BLACKB, face, .0008)
            u0, v0, u1, v1 = UV_TBTN
            w.quad("button legend", (x, -.0116, zz), mw * .5, .005, AT.mat(), face,
                   uvrect=(u0 + (u1 - u0) * j / 2, v0, u0 + (u1 - u0) * (j + 1) / 2, v1))
        cv_tplate.ctext(str(k + 1), *fm(x, -.024), 1.4, INK_K, height=-.6)
    for sx in (-1, 1):
        B("end plate", (sx * (mw * n / 2 + .002), -.005, 0), (.004, .008, .044), BLACKB, face, .0008)
        w.screws("end screw", [(sx * (mw * n / 2 + .002), -.009, sz * .0185) for sz in (-1, 1)], .0016, CHROME, face,
                 axis="-Y", h=.0008)
    w.screws("plate screw", [(sx * .049, -.0016, sz * .025) for sx in (-1, 1) for sz in (-1, 1)], .0022, CHROME, face,
             axis="-Y", h=.001)
    a, b = fm(-.03, .0262)
    c, d = fm(.03, .0262)
    cv_tplate.line(a, b, c, d, 1.2, INK_K, height=-.6)
    for k in range(7):
        x = -.03 + k * .01
        cv_tplate.line(*fm(x, .0262), *fm(x, .0285), 1.0, INK_K, height=-.6)
    cv_tplate.grime(np.random.default_rng(9), .1)
    # rear gland + cable, rubber feet
    C("gland", (0, .041, .03), .007, .008, BLACKB, r, axis="Y", verts=6)
    pts = w.bezier_pts([(0, .045, .03), (.0, .06, .022), (.02, .07, .005), (.05, .07, .004)], 12)
    w.sweep("cable", pts, .0033, CORD["grey"], r, segs=7)
    for x in (-.048, .048):
        for y in (-.03, .03):
            C("foot", (x, y, .0015), .006, .003, RUBBER, r, verts=10)
    return r


def gauge_face(cv, kind):
    S = cv.W
    c = S / 2
    if kind == 1:
        cv.fill((.05, .05, .05), rough=.45)
        cv.disk(c, c, S / 2 - 1, (.06, .06, .055))
        ink = INK_W
        cv.arc(c, c, S * .40, -135, 135, 2.0, ink)
        cv.ticks(c, c, S * .36, S * .40, -135, 135, 41, 1.4, ink, major=5, r_major=S * .33, wmaj=2.6)
        for k in range(9):
            a = math.radians(-135 + 270 * k / 8)
            cv.ctext(str(k * 20), c + math.sin(a) * S * .25, c - math.cos(a) * S * .25, 2.2, ink)
        cv.arc(c, c, S * .42, 101, 135, 5, (.78, .1, .05))
    elif kind == 0:
        cv.fill((.92, .90, .82), rough=.5)
        ink = INK_K
        cv.arc(c, c, S * .40, -120, 120, 1.8, ink)
        cv.ticks(c, c, S * .35, S * .40, -120, 120, 25, 1.2, ink, major=4, r_major=S * .31, wmaj=2.4)
        for k, t in enumerate(("40", "60", "80", "100", "120", "140", "160")):
            a = math.radians(-120 + 240 * k / 6)
            cv.ctext(t, c + math.sin(a) * S * .23, c - math.cos(a) * S * .23, 2.0, ink)
        cv.arc(c, c, S * .42, 80, 120, 5, (.75, .1, .05))
        cv.arc(c, c, S * .42, -120, -80, 5, (.15, .3, .6))
        cv.disk(c, c + S * .2, S * .045, None)
        cv.line(c - 6, c + S * .2, c + 6, c + S * .2, 1.6, ink)
        cv.line(c, c + S * .2 - 9, c, c + S * .2 + 3, 1.6, ink)
    else:
        cv.fill((.92, .90, .82), rough=.5)
        ink = INK_K
        cv.arc(c, c, S * .40, -110, 110, 1.8, ink)
        cv.ticks(c, c, S * .35, S * .40, -110, 110, 31, 1.2, ink, major=5, r_major=S * .31, wmaj=2.4)
        for k, t in enumerate(("30", "20", "10", "0", "10", "20", "30")):
            a = math.radians(-110 + 220 * k / 6)
            cv.ctext(t, c + math.sin(a) * S * .23, c - math.cos(a) * S * .23, 2.0, ink)
        cv.ctext("-", c - S * .2, c + S * .24, 3.0, ink)
        cv.ctext("+", c + S * .2, c + S * .24, 3.0, ink)
    cv.grime(np.random.default_rng(kind + 30), .12)


def round_gauge_cluster():
    v = "round_gauge_cluster"
    r = root(v)
    m.box("walnut plinth", (0, 0, .0075), (.24, .075, .015), WALNUT, r, bev=.003, uv=.3)
    tilt = math.radians(12)
    pnl = part(v, "panel", (0, .004, .016), r, rot=(-tilt, 0, 0))
    PW_, PH_ = .228, .112
    B("panel", (0, .0015, PH_ / 2), (PW_, .003, PH_), CRINK, pnl, .0012)
    st, ct = math.sin(tilt), math.cos(tilt)
    for sx in (-1, 1):
        x0 = sx * (PW_ / 2 - .008)
        w.extrude("gusset", [(.0075, .015), (.06, .015), (.0075 + .075 * st, .015 + .075 * ct)], "X", x0 - .0015,
                  x0 + .0015, BRUSHED, r, bev=.0006)
    w.screws("panel screw", [(sx * (PW_ / 2 - .008), 0, PH_ / 2 + sz * (PH_ / 2 - .008)) for sx in (-1, 1)
                             for sz in (-1, 1)], .0028, CHROME, pnl, axis="-Y", h=.0013)
    specs = [(-.072, .058, .031, UV_G0, NEEDLE, -.7, 0), (.0, .06, .038, UV_G1, NEEDLE_W, .35, 1),
             (.072, .058, .031, UV_G2, NEEDLE, .25, 2)]
    for (x, z, R, uvr, nmat, ang, k) in specs:
        gauge_face([cv_g0, cv_g1, cv_g2][k], k)
        w.lathe("bezel", [(R + .0045, 0), (R + .0045, .002), (R + .0035, .0055), (R + .0005, .0068), (R - .0006, .006),
                          (R - .0006, .004)], CHROME, pnl, loc=(x, 0, z), axis="-Y", segs=40, cap=False)
        w.disk("dial", R, AT.mat(), pnl, loc=(x, -.0035, z), axis="-Y", segs=40, uvrect=uvr)
        w.lathe("glass", [(R, 0), (R, .0008), (R * .6, .0028), (0, .0034)], GLASS, pnl, loc=(x, -.0052, z), axis="-Y",
                segs=28)
        nd = Matrix.Rotation(ang, 3, "Y")
        tipv = nd @ Vector((0, 0, R * .82))
        B("needle", (x + tipv.x * .5, -.0042, z + tipv.z * .5), (.0013, .0005, R * .82), nmat, pnl, 0, rot=(0, ang, 0))
        B("needle tail", (x - tipv.x * .1, -.0042, z - tipv.z * .1), (.0035, .0005, R * .2), BLACKB, pnl, 0,
          rot=(0, ang, 0))
        C("hub", (x, -.0046, z), .0028, .0014, BLACKB, pnl, axis="Y", verts=12)
        C("gauge can", (x, .014, z), R + .002, .022, GREYST, pnl, axis="Y", verts=24)
        for sx in (-1, 1):
            C("terminal", (x + sx * .011, .027, z - .006), .0022, .006, BRASS, pnl, axis="Y", verts=6, bev=0)
    for (x, z, col) in ((-.036, .02, "green"), (.036, .02, "amber")):
        w.lathe("lamp bezel", [(.0062, 0), (.0062, .004), (.005, .0056), (.004, .0056)], CHROME, pnl,
                loc=(x, 0, z), axis="-Y", segs=14, cap=False)
        w.lathe("lamp jewel", [(.0042, 0), (.0042, .004), (.0028, .0075), (0, .008)], JEWEL[col], pnl,
                loc=(x, -.0005, z), axis="-Y", segs=8, smooth=False)
    # wiring from the gauge backs down into the plinth
    for k, (x, col) in enumerate(((-.083, "red"), (-.061, "black"), (.061, "black"), (.083, "white"))):
        pts = w.bezier_pts([(x, .03, .052), (x * .9, .04, .035), (x * .8, .034, .016), (x * .75, .028, .0)], 10)
        w.sweep("wire", pts, .0016, WIRE[col], pnl, segs=5)
    return r


SPECS = [
    ("oscilloscope_small", oscilloscope_small, "hero", "소형 오실로스코프", ["shelf", "counter", "table"],
     [("power", "toggle", "켜기")]),
    ("patch_bay", patch_bay, "item", "패치 베이", ["shelf", "counter", "table"], []),
    ("thumbwheel_set", thumbwheel_set, "item", "썸휠 스위치", ["shelf", "counter", "table"], []),
    ("round_gauge_cluster", round_gauge_cluster, "item", "원형 계기판", ["shelf", "counter", "table"], []),
]


def bake():
    draw_screens()
    AT.bake()
    SC.bake()


cg.run(KIT, K, PRE, SPECS, before_finalize=bake, meta={"shop": "UI", "supplement_of": "props_ui"},
       poses=[("oscilloscope_small", 16, "_on"), ("oscilloscope_small", 9, "_warmup")])
print("UI_B_DONE", flush=True)
