"""WEB 보조 키트 — 90년대 컴퓨터 가게 물건 3종 (props_web_b, ITEMS_B.md 3단계).

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/props_web_b.py [-- only=cd_drive_external nosheet nopreview norender]

- 기존 props_web 과 같은 세계: 누렇게 바랜 베이지 ABS(aged_plastic), 검은 케이블, 크롬 커넥터.
- 인쇄면(연속 용지, CD 라벨, 스티커)은 webui_common 아틀라스 — 5x7 비트맵 숫자·기호만 (단어 없음).
- hero: 외장 CD 드라이브 — 꺼냄 버튼이 눌리고 트레이가 디스크를 싣고 나온다 (toggle: 0 s 닫힘 → 끝 열림).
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

KIT, K, PRE = "props_web_b", "WEB", "web b "
pi = math.pi
cg.setup()

# ---------------------------------------------------------------- materials (same families as props_web)
BEIGE = w.PBR("web b beige plastic", "aged_plastic", (.74, .69, .57), seed=211, size=512, normal=.35)
BEZEL = w.PBR("web b bezel plastic", "aged_plastic", (.62, .59, .52), seed=212, size=256, normal=.3)
DKEY = w.PBR("web b dark plastic", "aged_plastic", (.22, .21, .19), seed=213, size=256, normal=.3)
BLACK = w.PBR("web b black plastic", "black_plastic", seed=214, size=256, normal=.4)
RUBBER = w.PBR("web b rubber", "rubber", seed=215, size=256, normal=.5)
CHROME = w.PBR("web b chrome", "chrome", metallic=1.0, seed=216, size=256, normal=.3)
PAPER = pc.clean_paper("web b fanfold paper", (.93, .92, .87), 256, 217, fibre=.06)
SOFTBLK = w.FLAT("web b cable black", (.03, .03, .03), 0, .55)
CABLEGREY = w.FLAT("web b cable grey", (.55, .55, .52), 0, .5)
REDBTN = w.FLAT("web b fire button red", (.62, .05, .03), 0, .3)
SILVER = w.FLAT("web b disc silver", (.78, .79, .80), 1.0, .12)
SLOTBK = w.FLAT("web b slot black", (.012, .012, .012), 0, .8)
INSERT = w.FLAT("web b connector insert", (.10, .16, .32), 0, .5)
LED_OFF = w.FLAT("web b led dark", (.18, .10, .02), 0, .2)
LED_ON = w.FLAT("web b led amber lit", (1.0, .55, .08), 0, .2, emission=((1.0, .55, .08), 4.0))
LED_GREEN = w.FLAT("web b led green lit", (.25, .95, .2), 0, .2, emission=((.25, .95, .2), 2.5))

AT = w.Atlas("web b print atlas", 1024, bg=(.8, .78, .7), rough=.7, normal=.4)
rng = np.random.default_rng(31)
INK = (.14, .14, .17)


def B(name, c, s, mat, parent, bev=.002, rot=(0, 0, 0), uv=.08):
    return m.box(name, c, s, mat, parent, bev, rot, uv)


def C(name, c, r, d, mat, parent, axis="Z", verts=16, bev=.001, uv=.06):
    return m.cyl(name, c, r, d, mat, parent, axis=axis, verts=verts, bev=bev, uv=uv)


def root(v):
    return m.empty(f"WEB.{v}")


def part(v, p, loc, parent, rot=(0, 0, 0)):
    return m.empty(f"WEB.{v}.{p}", loc, parent, rot)


def fmap(W, H, wpx, hpx, cx=0.0, cz=0.0):
    return lambda x, z: ((x - cx + W / 2) / W * wpx, (cz + H / 2 - z) / H * hpx)


def plug_d(name, end, parent, d=1, wide=.034):
    """D-sub plug lying on the shelf at a cable end (cable along ±Y)."""
    B(name + " hood", (end[0], end[1] + d * .012, end[2]), (wide, .024, .012), BLACK, parent, .002)
    B(name + " shell", (end[0], end[1] + d * .027, end[2]), (wide * .7, .007, .0065), CHROME, parent, .0008)
    for sx in (-1, 1):
        C(name + " screw", (end[0] + sx * wide * .42, end[1] + d * .026, end[2]), .0022, .008, CHROME, parent, axis="Y",
          verts=8)


# ---------------------------------------------------------------- atlas regions
cv_paper, UV_PAPER = AT.region("fanfold", 512, 366)
cv_cd, UV_CD = AT.region("cd label", 256, 256)
cv_bez, UV_BEZ = AT.region("cd bezel", 384, 104)
cv_stk, UV_STK = AT.region("cd sticker", 128, 64)
cv_rear, UV_REAR = AT.region("cd rear", 256, 96)
cv_joy, UV_JOY = AT.region("joy top", 256, 160)


def draw_fanfold():
    cv = cv_paper
    Wp, Hp = cv.W, cv.H
    cv.fill((.93, .92, .87), rough=.85, height=0)
    ppm = Wp / .28
    band = .0127 * ppm
    m0 = .0127 * ppm
    y = 0.0
    k = 0
    while y < Hp:
        if k % 2 == 0:
            cv.rect(m0 + 2, y, Wp - m0 - 2, min(y + band, Hp), (.80, .89, .80), rough=.82)
        y += band
        k += 1
    for x in (m0, Wp - m0):                   # margin perforations
        for t in np.arange(0, Hp, 4):
            cv.rect(x - .5, t, x + .5, t + 2, (.6, .6, .56), .8, height=-.6)
    pitch = .0127 * ppm
    for t in np.arange(pitch / 2, Hp, pitch):  # tractor holes (show the sheet below)
        for x in (m0 / 2, Wp - m0 / 2):
            cv.disk(x, t, .002 * ppm, (.62, .62, .58), height=-1)
            cv.disk(x - .4, t - .4, .002 * ppm - 1.2, (.78, .78, .74), height=-1)
    rr = np.random.default_rng(5)
    yy = 5.0
    while yy < Hp - 8:
        cols = ["%04d" % rr.integers(0, 9999), "%02d.%02d" % (rr.integers(1, 12), rr.integers(1, 28)),
                "%5d" % rr.integers(0, 99999), "%4d.%02d" % (rr.integers(0, 9999), rr.integers(0, 99))]
        if rr.random() < .12:
            cols = ["", "", "", "-" * 9]
        cv.text("   ".join(cols), m0 + 14, yy, .95, INK, alpha=.85)
        yy += band / 2
    cv.grime(rr, .08)


def draw_cd_label():
    cv = cv_cd
    S = cv.W
    c = S / 2
    cv.fill((.80, .80, .82), rough=.2)
    cv.disk(c, c, S / 2 - 1, (.93, .92, .88), rough=.6)
    for k, col in enumerate(((.10, .30, .62), (.86, .32, .12), (.95, .78, .15))):
        cv.arc(c, c, S * (.42 - k * .035), -110 + k * 20, 40 + k * 25, S * .03, col)
    cv.disk(c, c, S * .145, (.72, .73, .75), rough=.15)
    cv.disk(c, c, S * .065, (0, 0, 0))
    cv.disk(c, c, S * .06, (.35, .35, .36))
    cv.ctext("01", c, c - S * .27, 3.6, (.10, .10, .12))
    cv.ctext("1995", c, c + S * .3, 1.6, (.25, .25, .28))
    for k in range(5):
        cv.rect(c - S * .28, c + S * .19 + k * 4.5 - 40, c - S * .08, c + S * .19 + k * 4.5 - 38.5, (.35, .35, .38), .8)


def draw_cd_bezel(FW, FH):
    cv = cv_bez
    n = max(cv.H, cv.W)
    g = m.fbm(n, 30, rng, 3)[:cv.H, :cv.W]
    cv.alb[:] = np.array((.60, .58, .51)) * (.92 + .1 * g[..., None])
    cv.rough[:] = .5
    cv.h[:] = g * .2
    fm = fmap(FW, FH, cv.W, cv.H, 0, .03)
    a, b = fm(-.069, .0415)
    c, d = fm(.069, .0305)
    cv.rect(a, b, c, d, (.03, .03, .03), height=-1)
    x, y = fm(.06, .0085)                       # eject symbol under the button
    cv.line(x - 4, y + 1, x + 4, y + 1, 1.2, INK)
    cv.line(x - 4, y - 1, x, y - 5, 1.2, INK)
    cv.line(x + 4, y - 1, x, y - 5, 1.2, INK)
    cv.line(x - 4, y - 1, x + 4, y - 1, 1.2, INK)
    x, y = fm(-.07, .0085)                      # headphones symbol
    cv.arc(x, y + 1, 4.5, -80, 80, 1.1, INK)
    cv.rect(x - 5, y, x - 3.5, y + 3, INK)
    cv.rect(x + 3.5, y, x + 5, y + 3, INK)
    x, y = fm(-.05, .0085)                      # volume wedge
    cv.line(x - 5, y + 2, x + 5, y + 2, 1.0, INK)
    cv.line(x + 5, y + 2, x + 5, y - 3, 1.0, INK)
    cv.line(x - 5, y + 2, x + 5, y - 3, 1.0, INK)
    x, y = fm(.035, .0085)
    cv.ctext("4", x - 6, y - 3, .9, INK)
    cv.disk(x + 3, y - 3, 1.4, INK)
    a, b = fm(-.086, .0036)
    c, d = fm(.086, .0029)
    cv.rect(a, b, c, d, (.48, .46, .41))


def draw_sticker():
    cv = cv_stk
    cv.fill((.90, .89, .85), rough=.6)
    cv.rect(0, 0, 128, 14, (.10, .22, .48))
    cv.ctext("650", 40, 34, 2.4, INK)
    cv.ctext("4", 98, 34, 2.4, INK)
    for k in range(18):
        x = 10 + k * 6
        cv.rect(x, 48, x + (2 if k % 3 else 3.5), 60, (.05, .05, .05))


def draw_rear():
    cv = cv_rear
    cv.fill((.06, .06, .06), rough=.5)
    for x, t in ((40, "0"), (78, "1"), (116, "2"), (154, "3")):
        cv.ctext(t, x, 14, 1.3, (.85, .83, .76))
    cv.ctext("50", 210, 14, 1.3, (.85, .83, .76))
    for k in range(4):
        cv.rect(32 + k * 38, 26, 48 + k * 38, 30, (.85, .83, .76))


def draw_joy():
    cv = cv_joy
    cv.fill((.20, .19, .18), rough=.45)
    for x in (2, 252):
        cv.rect(x, 0, x + 2, 160, (.85, .45, .10))
    for (x, y, t) in ((14, 128, "1"), (242, 128, "2")):
        cv.ctext(t, x, y, 2.0, (.88, .86, .80))
    for (x, y, sym) in ((48, 22, "h"), (208, 22, "v")):
        if sym == "h":
            for (a_, b_, c_, d_) in ((-9, 0, 9, 0), (-9, 0, -5, -4), (-9, 0, -5, 4), (9, 0, 5, -4), (9, 0, 5, 4)):
                cv.line(x + a_, y + b_, x + c_, y + d_, 1.6, (.88, .86, .80))
        else:
            for (a_, b_, c_, d_) in ((0, -9, 0, 9), (-4, -5, 0, -9), (4, -5, 0, -9), (-4, 5, 0, 9), (4, 5, 0, 9)):
                cv.line(x + a_, y + b_, x + c_, y + d_, 1.6, (.88, .86, .80))


# ================================================================ HERO: external CD drive
def cd_drive_external():
    v = "cd_drive_external"
    r0 = root(v)
    r = part(v, "body", (0, 0, 0), r0)          # static: recentres the footprint (rear cable) on the root origin
    W, H, z0 = .18, .05, .005
    y0, y1 = -.118, .128
    zc = z0 + H / 2
    pc.prism("case", [(x, z + zc) for x, z in pc.rounded_rect(W, H, .007, 3)], y0, y1, BEIGE, r, bev=.0015, axis="Y",
             uv=.3)
    for x in (-.03, .03):
        B("top groove", (x, .02, z0 + H + .0001), (.0015, .17, .0008), BEZEL, r, 0)
    w.quad("top sticker", (.045, .085, z0 + H + .0003), .05, .025, AT.mat(), r, axis="Z", uvrect=UV_STK)
    for sx in (-1, 1):
        for i in range(9):
            B("side vent", (sx * (W / 2 + .0002), .04 + i * .009, zc), (.002, .0045, .026), SLOTBK, r, .0006)
    for x in (-.07, .07):
        for y in (-.09, .1):
            C("foot", (x, y, z0 / 2), .009, z0, RUBBER, r, verts=12)
    # front bezel
    FW, FH = W - .004, H - .002
    yb = y0 - .006
    pc.prism("front bezel", [(x, z + zc) for x, z in pc.rounded_rect(FW, FH, .006, 3)], yb, y0 + .001, BEZEL, r,
             bev=.0012, axis="Y")
    w.quad("bezel print", (0, yb - .0002, zc), FW - .006, FH - .004, AT.mat(), r, uvrect=UV_BEZ)
    draw_cd_bezel(FW - .006, FH - .004)
    C("jack ring", (-.07, yb - .0008, z0 + .0135), .0042, .0016, CHROME, r, axis="Y", verts=14)
    w.disk("jack hole", .0024, SLOTBK, r, loc=(-.07, yb - .0017, z0 + .0135), axis="-Y", segs=12)
    vol = C("volume wheel", (-.05, yb + .0025, z0 + .0135), .0075, .007, DKEY, r, axis="X", verts=20)
    for i in range(14):
        a = 2 * pi * i / 14
        B("wheel rib", (-.05, yb + .0025 + math.sin(a) * .0075, z0 + .0135 + math.cos(a) * .0075), (.006, .001, .001),
          DKEY, r, 0, rot=(-a, 0, 0))
    w.lathe("led bezel", [(.0028, 0), (.0028, .001), (.002, .0012)], BEZEL, r, loc=(.035, yb, z0 + .0135), axis="-Y",
            segs=10, cap=False)
    w.disk("led", .002, LED_OFF, r, loc=(.035, yb - .0006, z0 + .0135), axis="-Y", segs=10)
    led = part(v, "led", (.035, yb + .002, z0 + .0135), r)
    w.disk("led lit", .0021, LED_ON, led, loc=(0, -.0009, 0), axis="-Y", segs=10)
    ej = part(v, "eject", (.06, yb, z0 + .0135), r)
    B("eject button", (0, -.002, 0), (.016, .0045, .0065), BEZEL, ej, .0012)
    # tray with disc (inside the case when closed)
    tz = z0 + .031
    tray = part(v, "tray", (0, 0, 0), r)
    B("tray front", (0, yb - .0012, tz + .0005), (.137, .0034, .0108), BEZEL, tray, .001)
    B("tray lip", (0, yb - .003, tz - .002), (.12, .0012, .0012), BEZEL, tray, 0)
    B("tray deck", (0, yb + .067, tz - .0005), (.134, .13, .0045), BLACK, tray, .001)
    dcy = yb + .062
    w.lathe("recess rim", [(.0608, 0), (.0608, .0008), (.0622, .0008), (.0622, 0)], DKEY, tray,
            loc=(0, dcy, tz + .0017), segs=48, cap=False)
    w.lathe("spindle", [(.0105, 0), (.0105, .0012), (.0072, .0016), (.0068, .0034), (.004, .0036), (0, .0036)],
            DKEY, tray, loc=(0, dcy, tz + .0017), segs=24)
    for s_ in (-1, 1):
        B("tray rail", (s_ * .0625, yb + .07, tz + .0024), (.004, .124, .0012), BLACK, tray, 0)
    w.lathe("disc", [(.0075, 0), (.06, 0), (.06, .0012), (.0075, .0012)], AT.mat(), tray,
            loc=(0, dcy, tz + .0021), segs=48, uvrect=UV_CD)
    w.lathe("disc underside", [(.06, -.0001), (.0075, -.0001)], SILVER, tray, loc=(0, dcy, tz + .0021), segs=48,
            cap=False)
    draw_cd_label()
    # rear: SCSI connectors, ID switch, power socket, rocker, cable
    yr = y1
    w.quad("rear print", (0, yr + .0003, zc), .16, .045, AT.mat(), r, axis="Y", uvrect=UV_REAR)
    draw_rear()
    for x in (-.045, .045):
        o = pc.prism("scsi shell", [(-.022, -.006), (.022, -.006), (.019, .006), (-.019, .006)], yr, yr + .008, CHROME,
                     r, bev=.0006, axis="Y")
        o.location = (x, 0, zc - .004)
        B("scsi insert", (x, yr + .0083, zc - .004), (.034, .001, .0072), INSERT, r, 0)
        for sx in (-1, 1):
            B("bail clip", (x + sx * .026, yr + .004, zc - .004), (.0025, .008, .012), CHROME, r, .0006)
    C("id switch", (.0, yr + .002, zc + .012), .006, .004, BLACK, r, axis="Y", verts=16)
    B("id window", (.0, yr + .0042, zc + .012), (.004, .0006, .0055), w.FLAT("web b id digit", (.85, .83, .76), 0, .5),
      r, 0)
    B("power socket", (-.07, yr + .004, zc + .013), (.016, .008, .011), BLACK, r, .0015)
    B("rocker", (.07, yr + .003, zc + .013), (.009, .006, .013), BLACK, r, .0015)
    o = pc.prism("cable plug", [(-.02, -.006), (.02, -.006), (.017, .007), (-.017, .007)], yr + .008, yr + .026, DKEY,
                 r, bev=.0015, axis="Y")
    o.location = (.045, 0, zc - .004)
    pts = w.bezier_pts([(.045, yr + .026, zc - .004), (.046, yr + .04, zc - .012), (.05, yr + .046, .006),
                        (.065, yr + .048, .0045), (.095, yr + .04, .0045)], 20)
    w.sweep("scsi cable", pts, .0042, CABLEGREY, r, segs=8)
    # open clip: button press, tray out (with ease), busy LED
    n = f"WEB.{v}:tray"
    m.anim(ej, "location", [(1, (.06, yb, z0 + .0135)), (3, (.06, yb + .0016, z0 + .0135)),
                            (6, (.06, yb, z0 + .0135)), (24, (.06, yb, z0 + .0135))], n)
    m.anim(led, "location", [(1, (.035, yb + .002, z0 + .0135)), (3, (.035, yb + .002, z0 + .0135)),
                             (4, (.035, yb, z0 + .0135)), (24, (.035, yb, z0 + .0135))], n)
    OUT = -.118
    m.anim(tray, "location", [(1, (0, 0, 0)), (6, (0, 0, 0)), (9, (0, OUT * .08, 0)), (16, (0, OUT * .72, 0)),
                              (21, (0, OUT * .98, 0)), (24, (0, OUT, 0))], n)
    bpy.context.view_layer.update()
    lo, hi = m.bounds(r0)
    r.location = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, 0)
    return r0


# ================================================================ items
def tractor_paper_stack():
    v = "tractor_paper_stack"
    r = root(v)
    PW, PD, T = .28, .20, .0017
    rr = np.random.default_rng(12)
    N = 20
    for i in range(N):
        dx, dy = rr.uniform(-.0012, .0012), rr.uniform(-.0015, .0015)
        B("fold block", (dx, dy + .01, T * i + T / 2), (PW + rr.uniform(-.001, .001), PD, T * .96), PAPER, r, .0004,
          uv=.12)
    ztop = T * N
    u0, v0, u1, v1 = UV_PAPER
    w.quad("top sheet", (0, .01, ztop + .0002), PW, PD, AT.mat(), r, axis="Z", uvrect=UV_PAPER)
    # top sheet's continuation, folded at the front perforation and draped onto the shelf
    yf = -PD / 2 + .01
    zt = ztop + .0002
    rb, rb2 = .006, .007
    path = [(yf + .002, zt)]
    for k in range(0, 9):
        a = k / 8 * pi / 2
        path.append((yf - math.sin(a) * rb, zt - rb + math.cos(a) * rb))
    for z in np.linspace(zt - rb - .004, rb2 + .0004 + .004, 3):
        path.append((yf - rb, z))
    cy_, cz_ = yf - rb - rb2, rb2 + .0004
    for k in range(0, 9):
        a = k / 8 * pi / 2
        path.append((cy_ + rb2 * math.cos(a), cz_ - rb2 * math.sin(a)))
    path.append((yf - .055, .0004))
    L = [0.0]
    for p, q in zip(path, path[1:]):
        L.append(L[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    tot = L[-1]
    vspan = (v1 - v0) * tot / PD

    def fn(u, vv):
        s = vv * tot
        i = max(0, min(len(L) - 2, next(k for k in range(len(L) - 1) if L[k + 1] >= s - 1e-9)))
        f = (s - L[i]) / max(1e-9, L[i + 1] - L[i])
        y = path[i][0] + (path[i + 1][0] - path[i][0]) * f
        z = path[i][1] + (path[i + 1][1] - path[i][1]) * f
        return (-PW / 2 + u * PW, y, z)
    o = w.surface("draped sheet", 2, 40, fn, AT.mat(), r, uvrect=(u0, v1 - vspan, u1, v1), both=True)
    lay = o.data.uv_layers.active.data
    for lp in o.data.loops:                     # v runs from the next page's top edge (print continues over the fold)
        uvv = lay[lp.index].uv
        lay[lp.index].uv = (uvv[0], v1 - (uvv[1] - (v1 - vspan)))
    # torn-off tractor strip curled on top
    wid, Ls, Rr, turns = .0125, .16, .0075, 2.4
    x0 = -.07

    def strip(u, vv):
        th = vv * turns * 2 * pi
        x = x0 + vv * Ls * .55 + (u - .5) * wid
        return (x, .045 + Rr * math.sin(th) + vv * .01, ztop + .0003 + Rr * (1 - math.cos(th)))
    o = w.surface("tractor strip", 2, 60, strip, STRIP, r, uvrect=(0, 0, 1, Ls / .0127))
    return r


def joystick_beige():
    v = "joystick_beige"
    r = root(v)
    prof = [(-.066, .004), (.064, .004), (.066, .04), (.05, .047), (-.05, .042), (-.066, .03)]
    w.extrude("base", prof, "X", -.07, .07, BEIGE, r, bev=.007, seg=3, uv=.1)
    B("bottom plate", (0, 0, .0025), (.134, .124, .004), DKEY, r, .001)
    for x in (-.055, .055):
        for y in (-.05, .05):
            w.lathe("suction cup", [(.011, 0), (.0095, .0025), (.005, .0045), (0, .0048)], RUBBER, r,
                    loc=(x, y, 0), segs=16)
    slope = math.atan2(.047 - .042, .1)
    ztop = .0445

    def top_pt(y):
        return .042 + (y + .05) * (.005 / .1)
    w.surface("top decal", 1, 1, lambda u, vv: (-.059 + u * .118, -.041 + vv * .074, top_pt(-.041 + vv * .074) + .0003),
              AT.mat(), r, uvrect=UV_JOY, smooth=False)
    draw_joy()
    # stick: bezel, boot, shaft, grip (slight forward lean)
    sz = top_pt(.002)
    w.lathe("stick bezel", [(.024, 0), (.024, .002), (.02, .004), (.012, .004)], BLACK, r, loc=(0, .002, sz), segs=28,
            cap=False)
    prof_b = [(.017, 0)]
    for k in range(5):
        prof_b += [(.0155 - k * .0016, .002 + k * .0042), (.0118 - k * .0012, .0042 + k * .0042)]
    prof_b += [(.0066, .024), (.0052, .025)]
    w.lathe("rubber boot", prof_b, RUBBER, r, loc=(0, .002, sz + .003), segs=20, cap=False)
    stk = part(v, "stick", (0, .002, sz + .006), r, rot=(math.radians(4), 0, 0))
    C("shaft", (0, 0, .024), .0042, .03, CHROME, stk, verts=12)
    grip = [(.0085, 0), (.0115, .004), (.0128, .014), (.0124, .024)]
    for k in range(4):
        grip += [(.0134, .03 + k * .009), (.0124, .0345 + k * .009)]
    grip += [(.0132, .068), (.0145, .078), (.0142, .086), (.011, .093), (.005, .096), (0, .0965)]
    w.lathe("grip", grip, BLACK, stk, loc=(0, 0, .036), segs=24)
    # two fire buttons and two trim wheels on the base
    for x in (-.045, .045):
        y = -.03
        z = top_pt(y)
        w.lathe("button collar", [(.0118, 0), (.0118, .0022), (.0102, .003), (.0098, .003)], BLACK, r, loc=(x, y, z),
                segs=24, cap=False)
        w.lathe("fire button", [(.0094, 0), (.0094, .005), (.0085, .0068), (.006, .0076), (0, .0078)], REDBTN, r,
                loc=(x, y, z + .0005), segs=24)
    for x, axis in ((-.049, "X"), (.049, "X")):
        y = .036
        z = top_pt(y)
        B("trim slot", (x, y, z + .0002), (.016, .006, .0012), SLOTBK, r, 0)
        C("trim wheel", (x, y, z - .0035), .0085, .004, DKEY, r, axis="Y", verts=20, bev=.0005)
    # cable to a game-port plug on the shelf
    pts = w.bezier_pts([(.0, .064, .02), (.0, .075, .016), (.01, .085, .005), (.04, .092, .004), (.07, .08, .004)], 18)
    w.sweep("cable", pts, .0028, SOFTBLK, r, segs=7)
    B("strain relief", (0, .068, .02), (.008, .012, .008), BLACK, r, .002)
    plug_d("game plug", (.07, .08, .0065), r, -1, wide=.03)
    return r


def strip_mat():
    W_, H_ = 64, 64                              # u = strip width (12.5 mm), v = one hole pitch (12.7 mm), repeats
    alb = np.ones((H_, W_, 3)) * np.array((.93, .92, .87))
    alpha = np.ones((H_, W_))
    yy, xx = np.mgrid[0:H_, 0:W_] + .5
    d = np.sqrt(((xx / W_ - .5) * .0125) ** 2 + ((yy / H_ - .5) * .0127) ** 2)
    alpha[d < .002] = 0
    alb[:, -1] = (.7, .7, .66)
    return cg.img_mat("web b tractor strip", alb, rough=.85, alpha=alpha)


SPECS = [
    ("cd_drive_external", cd_drive_external, "hero", "외장 CD 드라이브", ["shelf", "counter", "table"],
     [("tray", "toggle", "트레이 열기")]),
    ("tractor_paper_stack", tractor_paper_stack, "item", "연속 용지 더미", ["shelf", "counter", "table", "floor"], []),
    ("joystick_beige", joystick_beige, "item", "조이스틱", ["shelf", "counter", "table"], []),
]

STRIP = strip_mat()


def bake():
    draw_fanfold()
    draw_sticker()
    AT.bake()


cg.run(KIT, K, PRE, SPECS, before_finalize=bake, meta={"shop": "WEB", "supplement_of": "props_web"},
       poses=[("cd_drive_external", 24, "_open")])
print("WEB_B_DONE", flush=True)
