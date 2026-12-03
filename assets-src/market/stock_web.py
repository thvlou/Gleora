"""Gleora market — WEB shop (90s computer store) background stock kit (stock_web).

Bulk, low-poly shelf filler: floppy-disk boxes, beige keyboards, a tray of ball mice, manual binders,
blank-CD spindles, a pile of parts boxes and a boxed CRT. See STOCK.md.

Run headless:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_web.py [-- shots=<dir>]

Output: src/assets/market/stock_web.glb + .json, assets-src/market/blend/stock_web.blend,
assets-src/market/previews/stock_web.png. No brands or words: printed faces carry only numbers / pictograms.
"""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import stock_common_pcw as sc
from stock_common_pcw import PI, rad

m.reset()
K = sc.Kit("web")
A = sc.Atlas("stock web atlas", 512, seed=61)

PUT = (.66, .61, .50)          # putty / beige plastic
IVORY = (.80, .76, .64)
KGREY = (.52, .50, .45)
WHITE = (.88, .87, .83)
INK = (.05, .05, .05)


def mix(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


# ---------------------------------------------------------------- atlas: printed / tinted faces
# box prints: white boxes, colour band, a simple pictogram, no text
BOXC = [(.16, .40, .62), (.70, .18, .14), (.12, .46, .40), (.82, .60, .14)]


def pictogram(r, k, cx, cy, s, col):
    """s = size in pixels; generic shapes only."""
    W, H = r.w, r.h
    fx, fy = s / W, s / H
    if k == 0:      # monitor
        r.rect(cx - fx * .6, cy - fy * .55, cx + fx * .6, cy + fy * .35, col).rect(cx - fx * .45, cy - fy * .42, cx + fx * .45, cy + fy * .22, WHITE)
        r.rect(cx - fx * .15, cy + fy * .35, cx + fx * .15, cy + fy * .45, col).rect(cx - fx * .4, cy + fy * .45, cx + fx * .4, cy + fy * .55, col)
    elif k == 1:    # keyboard
        r.rect(cx - fx * .8, cy - fy * .25, cx + fx * .8, cy + fy * .25, col)
        for i in range(7):
            for j in range(2):
                x0 = cx - fx * .7 + i * fx * .2
                r.rect(x0, cy - fy * .15 + j * fy * .16, x0 + fx * .12, cy - fy * .05 + j * fy * .16, WHITE)
    elif k == 2:    # disk
        r.rect(cx - fx * .5, cy - fy * .5, cx + fx * .5, cy + fy * .5, col).rect(cx - fx * .22, cy - fy * .5, cx + fx * .22, cy - fy * .18, WHITE)
        r.rect(cx - fx * .32, cy + fy * .05, cx + fx * .32, cy + fy * .42, WHITE)
    else:           # chip
        r.rect(cx - fx * .38, cy - fy * .38, cx + fx * .38, cy + fy * .38, col)
        for i in range(4):
            o = -.3 + i * .2
            r.rect(cx + fx * (o - .05), cy - fy * .55, cx + fx * (o + .05), cy - fy * .38, col).rect(cx + fx * (o - .05), cy + fy * .38, cx + fx * (o + .05), cy + fy * .55, col)


BF, BS = [], []
for k, col in enumerate(BOXC):
    f = A.region(96, 64).fill(WHITE).rect(0, .70, 1, .86, col).rect(0, .88, 1, .91, col)
    pictogram(f, k, .5, .38, 30, col)
    BF.append(f)
    s = A.region(80, 64).fill(WHITE).rect(0, .70, 1, .86, col).rect(0, .88, 1, .91, col)
    pictogram(s, k, .5, .4, 20, mix(col, WHITE, .3))
    BS.append(s)
BT = A.region(48, 48).fill(WHITE)
TAPE = A.region(48, 12).fill((.74, .66, .48), "gloss")
MF = A.region(112, 96).fill(WHITE).rect(0, .72, 1, .86, BOXC[0]).rect(0, .88, 1, .91, BOXC[0])
pictogram(MF, 0, .5, .38, 52, BOXC[0])
MS = A.region(96, 96).fill(WHITE).rect(0, .72, 1, .86, BOXC[0]).ellipse(.5, .22, 14, 5, (.10, .10, .10))
pictogram(MS, 0, .5, .5, 22, mix(BOXC[0], WHITE, .3))

# keyboards: key field seen from above (back row at the top of the image), blank keycaps
KEYS = []
for k, (alpha, mod) in enumerate(((IVORY, KGREY), (mix(IVORY, (.6, .6, .6), .35), (.36, .35, .33)))):
    r = A.region(176, 60).fill(mix(PUT, INK, .45), "plastic")
    U = 176 / 23.0
    rows = [(.02, .15, [(0, 1, 1)] + [(1.6 + i, 1, 0) for i in range(4)] + [(6.2 + i, 1, 0) for i in range(4)] + [(10.8 + i, 1, 0) for i in range(4)]),
            (.24, .37, [(i, 1, 0) for i in range(13)] + [(13, 2, 1)]),
            (.39, .52, [(0, 1.5, 1)] + [(1.5 + i, 1, 0) for i in range(12)] + [(13.5, 1.5, 0)]),
            (.54, .67, [(0, 1.8, 1)] + [(1.8 + i, 1, 0) for i in range(11)] + [(12.8, 2.2, 1)]),
            (.69, .82, [(0, 2.3, 1)] + [(2.3 + i, 1, 0) for i in range(10)] + [(12.3, 2.7, 1)]),
            (.84, .97, [(0, 1.5, 1), (1.5, 1.5, 1), (3, 7, 0), (10, 1.5, 1), (11.5, 1.5, 1), (13, 2, 1)])]
    for y0, y1, keys in rows:
        for x, w, is_mod in keys:
            r.rect((x * U + 1.5) / 176, y0, ((x + w) * U - .5) / 176, y1, mod if is_mod else alpha, "plastic")
        if y0 > .2:
            for i in range(3):                                  # navigation cluster
                if y0 < .5 or (y0 > .8 and True) or (y0 > .66 and i == 1):
                    r.rect(((15.4 + i) * U + 1) / 176, y0, ((16.4 + i) * U - .5) / 176, y1, mod, "plastic")
            for i in range(4):                                  # numeric pad
                r.rect(((18.9 + i) * U + 1) / 176, y0, ((19.9 + i) * U - .5) / 176, y1, alpha if i < 3 and y0 > .3 else mod, "plastic")
    r.rect(.86, .03, .97, .1, mix(PUT, INK, .15), "plastic").circle(.88, .065, 1, (.25, .55, .25)).circle(.91, .065, 1, (.25, .55, .25))
    KEYS.append(r)
KEYSIDE = A.region(24, 12).fill(mix(IVORY, INK, .2), "plastic")
BEIGE = A.region(32, 32).fill(PUT, "plastic")

# floppy boxes: tinted clear plastic with a disk seen through the lid
FLOP = [(.25, .38, .58), (.62, .16, .14), (.22, .48, .28), (.28, .28, .30)]
FT, FL, FB = [], [], []
for tint in FLOP:
    t = A.region(56, 56).fill(tint, "gloss")
    t.rect(.12, .12, .88, .88, mix(tint, (.06, .06, .07), .55), "gloss").rect(.34, .12, .66, .40, mix(tint, (.75, .75, .74), .55), "gloss")
    t.rect(.22, .55, .78, .86, mix(tint, (.9, .9, .88), .5), "gloss")
    FT.append(t)
    FL.append(A.region(48, 12).fill(mix(tint, WHITE, .1), "gloss").rect(0, .7, 1, 1, mix(tint, INK, .3), "gloss"))
    FB.append(A.region(56, 24).fill(mix(tint, (.06, .06, .07), .45), "gloss").hlines(9, mix(tint, (.65, .65, .65), .45), .1, .95, finish="gloss"))
# mice (top-projected: front at the image bottom), underside, tray
MT, MB = [], None
for col in (PUT, mix(PUT, (.62, .62, .62), .5)):
    r = A.region(40, 56).fill(col, "plastic").rect(.1, .62, .9, .655, mix(col, INK, .5), "plastic").rect(.485, .655, .515, 1, mix(col, INK, .5), "plastic")
    r.shade(.0, .55, -.06)
    MT.append(r)
MB = A.region(40, 56).fill(mix(PUT, INK, .2), "plastic").circle(.5, .62, 8.5, (.08, .08, .08), "gloss").ring(.5, .62, 8.5, 10.5, mix(PUT, INK, .45))
MB.rect(.15, .12, .32, .2, (.10, .10, .10)).rect(.68, .12, .85, .2, (.10, .10, .10))
TRAY = A.region(48, 48).fill((.56, .62, .64), "plastic")
CORD = A.region(16, 16).fill(mix(PUT, (.5, .5, .5), .4), "rubber")
GREYC = A.region(16, 16).fill((.20, .20, .20), "rubber")
# binders: vinyl covers, spine with an empty-ish label window carrying a number, finger hole
BIND = [((.86, .85, .80), "1"), ((.62, .63, .62), "2"), ((.18, .32, .56), "3"), ((.86, .85, .80), "4"),
        ((.12, .16, .30), "5"), ((.40, .50, .60), "6")]
SP, CV = [], []
for col, num in BIND:
    s = A.region(28, 112).fill(col, "plastic")
    s.rect(.14, .10, .86, .32, (.92, .91, .87)).border(4, 1, mix(col, INK, .4))
    s.text(num, .5, .21, 1, INK).ring(.5, .84, 3, 5, mix(col, INK, .5)).circle(.5, .84, 3, mix(col, INK, .7))
    s.rect(.1, .40, .9, .42, mix(col, INK, .25)).rect(.1, .44, .9, .46, mix(col, INK, .25))
    SP.append(s)
    CV.append(A.region(24, 24).fill(col, "plastic"))
PAGES = A.region(48, 16).fill((.88, .86, .78), "card").vlines(14, (.62, .60, .52), width=1, finish="card")
# blank CDs: printable top (silver / gold), stacked edges
DT = []
for col in ((.80, .80, .80), (.80, .66, .34)):
    d = A.region(56, 56).fill(col, "metal").ring(.5, .5, 7, 10, (.70, .74, .76), "gloss").circle(.5, .5, 4, (.06, .06, .06), "rubber")
    d.ring(.5, .5, 26, 28, mix(col, (.4, .4, .4), .4), "metal")
    DT.append(d)
DS = A.region(56, 16).fill((.70, .70, .70), "metal").hlines(12, (.40, .40, .42), finish="metal")
SPBLK = A.region(24, 24).fill((.05, .05, .05), "plastic")
# CRT
BEZEL = A.region(96, 88).fill(PUT, "plastic")
BEZEL.rect(.10, .08, .90, .80, mix(PUT, INK, .5), "plastic").rect(.13, .11, .87, .77, (.05, .06, .055), "gloss")
BEZEL.rect(.70, .86, .76, .91, mix(PUT, INK, .35)).rect(.78, .86, .84, .91, mix(PUT, INK, .35)).circle(.62, .885, 1.2, (.2, .7, .3), "gloss")
GLASS = A.region(48, 40).fill((.07, .09, .085), "glass").shade(0, 1, .35)
VENT = A.region(64, 48).fill(PUT, "plastic").hlines(10, mix(PUT, INK, .55), .2, .8, width=2)
print("ATLAS USE", round(A.usage(), 3))

ATL = A.material(normal=.4)
PUTTY = sc.spbr("stock web putty", "pcw_plastic", PUT, seed=71, size=256, normal=.35)
CLEAR = sc.sflat("stock web clear plastic", (.80, .82, .84), 0, .06, alpha=.22)


# ---------------------------------------------------------------- pieces

def pbox(b, c, W, D, H, k, yaw, tape=True):
    with b.at(c, (0, 0, yaw)):
        b.box(ATL, (0, 0, H / 2), (W, D, H), uv={"ny": BF[k], "py": BF[k], "px": BS[k], "nx": BS[k], "*": BT}, skip=("nz",))
        if tape:
            t = .045
            z = H + .0008
            b.quad(ATL, [(-W / 2, -t / 2, z), (W / 2, -t / 2, z), (W / 2, t / 2, z), (-W / 2, t / 2, z)], TAPE)


def keyboard(b, c, yaw, k, tilt=0.0):
    W, D, hf, hb = .42, .17, .018, .026
    with b.at(c, (tilt, 0, yaw)):
        C = [((i & 1) * W - W / 2, ((i >> 1) & 1) * D - D / 2, 0 if not (i & 4) else (hb if (i >> 1) & 1 else hf)) for i in range(8)]
        b.hexa(PUTTY, C, .2, skip=("nz",))
        y0, y1 = -D / 2 + .03, D / 2 - .012
        z = lambda y: hf + (hb - hf) * (y + D / 2) / D
        kw = .40
        C2 = [((i & 1) * kw - kw / 2, y1 if (i >> 1) & 1 else y0, z(y1 if (i >> 1) & 1 else y0) - .002 + (.009 if i & 4 else 0)) for i in range(8)]
        b.hexa(ATL, C2, {"pz": KEYS[k], "*": KEYSIDE}, skip=("nz", "py"))


# ---------------------------------------------------------------- modules

def floppy_boxes(b):
    def case(c, k, yaw):
        W = .098
        with b.at(c, (0, 0, yaw)):
            b.box(ATL, (0, 0, .016), (W - .003, W - .003, .032), uv=FB[k], skip=("nz", "pz"))
            b.box(ATL, (0, 0, .039), (W, W, .018), uv={"pz": FT[k], "*": FL[k]}, skip=("nz",))
    case((-.050, .0, 0), 0, rad(1.5))
    case((.051, .002, 0), 1, rad(-2))
    case((-.047, -.003, .048), 2, rad(4))
    case((.052, .003, .048), 3, rad(-3))


def keyboard_stack(b):
    keyboard(b, (0, 0, 0), 0, 0)
    keyboard(b, (.012, .004, .031), PI + rad(3), 1, rad(-2.5))
    keyboard(b, (-.008, -.002, .067), rad(-2), 0)
    b.sweep(ATL, [(.15, .08, .09), (.20, .06, .09), (.215, -.02, .07), (.205, -.07, .04), (.19, -.09, .006), (.15, -.095, .003)], .0028, sides=4, uv=CORD)


def mouse_tray(b):
    W, D, H, t = .30, .20, .034, .004
    b.box(ATL, (0, 0, t / 2), (W - 2 * t, D - 2 * t, t), uv=TRAY, skip=("nz", "ny", "py", "px", "nx"))
    for sy in (-1, 1):
        b.box(ATL, (0, sy * (D / 2 - t / 2), H / 2), (W, t, H), uv=TRAY, skip=("nz",))
    for sx in (-1, 1):
        b.box(ATL, (sx * (W / 2 - t / 2), 0, H / 2), (t, D - 2 * t, H), uv=TRAY, skip=("nz", "ny", "py"))
    rx, ry, rz = .030, .054, .034

    def mouse(x, y, yaw, k, z=t, tilt=(0, 0)):
        b.dome(ATL, (x, y, z), rx, ry, rz, rot=(tilt[0], tilt[1], yaw), nseg=8, nring=3, uv=MT[k], bottom=False, flat=.28)
    mouse(-.095, -.035, rad(12), 0)
    mouse(-.030, .045, rad(-20), 1)
    mouse(.040, -.040, rad(28), 0)
    mouse(.105, .040, rad(-6), 0)
    # one mouse turned over (ball up), resting across two others
    b.dome(ATL, (-.004, .004, .058), rx, ry, rz, rot=(PI + rad(6), rad(-14), rad(75)), nseg=8, nring=3, uv=MT[0], bottom=True, bot_uv=MB, flat=.28)
    for (x, y, R) in ((-.11, .05, .022), (.105, -.05, .02), (.035, .07, .019)):
        b.torus(ATL, (x, y, t + .003), R, .0026, nmaj=10, nmin=3, uv=CORD, squash=.8)
    b.sweep(ATL, [(-.10, -.088, .02), (-.12, -.07, .008), (-.12, .03, .007)], .0024, sides=4, uv=CORD, smooth_path=1)
    b.sweep(ATL, [(.05, -.09, .02), (.08, -.075, .008), (.09, -.055, .007)], .0024, sides=4, uv=CORD, smooth_path=1)


def binder_row(b):
    D = .17

    def binder(x0, T, H, k, lean=0.0):
        """x0 = left edge; leaning pivots about the bottom-left edge."""
        with b.at((x0, 0, 0), (0, lean, 0)), b.at((T / 2, 0, 0)):
            ct = .003
            for sx in (-1, 1):
                b.box(ATL, (sx * (T / 2 - ct / 2), 0, H / 2), (ct, D, H), uv=CV[k], skip=("nz",))
            b.box(ATL, (0, -D / 2 + ct / 2, H / 2), (T - 2 * ct, ct, H), uv={"ny": SP[k], "*": CV[k]}, skip=("nz", "px", "nx"))
            b.box(ATL, (0, ct, H / 2 - .002), (T - 2 * ct - .002, D - 2 * ct, H - .014), uv=PAGES, skip=("nz", "px", "nx", "ny"))
    xs = -.13
    for k, (T, H) in enumerate(((.040, .29), (.044, .29), (.036, .28), (.048, .30), (.036, .29))):
        binder(xs, T, H, k)
        xs += T + .0015
    be, T, H = rad(7), .042, .27
    # last binder leans on its neighbour's top corner
    binder(xs - .0015 + H * math.sin(be) + .002, T, H, 5, -be)


def cd_spindle(b):
    def spindle(c, k, fill, yaw):
        with b.at(c, (0, 0, yaw)):
            b.cyl(ATL, (0, 0, .004), .068, .008, n=16, uv=SPBLK, top=SPBLK, caps=(True, False))
            b.cyl(ATL, (0, 0, .008 + fill / 2), .060, fill, n=16, uv=DS, top=DT[k], caps=(True, False))
            b.cyl(CLEAR, (0, 0, .008 + .025), .0655, .050, n=16, uv=.2, caps=(True, False))
    spindle((0, 0, 0), 0, .040, 0)
    spindle((.003, -.002, .0585), 1, .022, rad(20))


def top_boxes(b):
    pbox(b, (0, 0, 0), .52, .28, .24, 0, 0)
    pbox(b, (-.02, .006, .2408), .44, .26, .20, 1, rad(4))
    pbox(b, (.015, -.004, .4416), .34, .24, .16, 2, rad(-5))
    pbox(b, (-.01, .004, .6024), .24, .20, .12, 3, rad(9), tape=False)
    b.torus(ATL, (.04, .0, .7264), .05, .005, nmaj=12, nmin=4, uv=GREYC, squash=.8)
    b.torus(ATL, (.035, .004, .7344), .045, .005, nmaj=12, nmin=4, uv=GREYC, squash=.8)


def floor_monitor(b):
    W, D, H = .44, .42, .40
    b.box(ATL, (0, 0, H / 2), (W, D, H), uv={"ny": MF, "py": MF, "px": MS, "nx": MS, "*": BT}, skip=("nz",))
    t = .05
    b.quad(ATL, [(-W / 2, -t / 2, H + .0008), (W / 2, -t / 2, H + .0008), (W / 2, t / 2, H + .0008), (-W / 2, t / 2, H + .0008)], TAPE)
    z0 = H + .0008
    b.cyl(PUTTY, (0, .02, z0 + .009), .10, .018, n=16, uv=.2, caps=(True, False))
    b.box(PUTTY, (0, .02, z0 + .028), (.11, .11, .022), uv=.2)
    zb = z0 + .038
    by = -.13
    b.box({"ny": ATL, "*": PUTTY}, (0, by, zb + .17), (.36, .05, .34), uv={"ny": BEZEL, "*": .2}, taper=(.985, .96))
    b.dome(ATL, (0, by - .0245, zb + .17 + .023), .135, .104, .007, rot=(PI / 2, 0, 0), nseg=12, nring=2, uv=GLASS, bottom=False)
    yf, yb = by + .025, .19
    C = []
    for i in range(8):
        sx, sy, sz = (i & 1) * 2 - 1, (i >> 1) & 1, (i >> 2) & 1
        if sy == 0:
            C.append((sx * .172, yf, zb + (.33 if sz else .012)))
        else:
            C.append((sx * .11, yb, zb + (.27 if sz else .05)))
    b.hexa({"pz": ATL, "*": PUTTY}, C, {"pz": VENT, "*": .2}, skip=("ny",))
    b.torus(ATL, (.15, -.14, z0 + .006), .042, .005, nmaj=12, nmin=4, uv=GREYC, squash=.8)
    b.torus(ATL, (.148, -.138, z0 + .015), .038, .005, nmaj=12, nmin=4, uv=GREYC, squash=.8)


K.module("floppy_boxes", "플로피 디스크 상자", ["shelf", "counter"], floppy_boxes, 300)
K.module("keyboard_stack", "키보드 더미", ["shelf", "counter"], keyboard_stack, 800)
K.module("mouse_tray", "마우스 트레이", ["shelf", "counter"], mouse_tray, 800)
K.module("binder_row", "설명서 바인더 줄", ["back", "shelf"], binder_row, 800)
K.module("cd_spindle", "공 CD 통", ["shelf"], cd_spindle, 800)
K.module("top_boxes", "컴퓨터 부품 상자 더미", ["top"], top_boxes, 1500)
K.module("floor_monitor", "모니터 상자", ["floor"], floor_monitor, 2500)
K.export()
