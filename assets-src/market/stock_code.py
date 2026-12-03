"""Gleora market — CODE shop (electronics arcade) background stock kit (stock_code).

Bulk, low-poly shelf filler: wire spools, bare boards with static bags, a parts-drawer cassette,
adapter bricks, small parts boxes, plastic crates of salvage. See STOCK.md.

Run headless:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_code.py [-- shots=<dir>]

Output: src/assets/market/stock_code.glb + .json, assets-src/market/blend/stock_code.blend,
assets-src/market/previews/stock_code.png. No brands or words: printed faces carry only numbers.
"""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import stock_common_pcw as sc
from stock_common_pcw import PI, rad

m.reset()
K = sc.Kit("code")
A = sc.Atlas("stock code atlas", 512, seed=41)

INK = (.035, .033, .03)
WHITE = (.86, .85, .80)
PCB_G = (.07, .26, .12)

# ---------------------------------------------------------------- atlas
# boards: solder-mask green, copper-ish traces, pads, white silkscreen outlines (no text)
PCB = []
for k in range(2):
    r = A.region(128, 88).fill(PCB_G if k == 0 else (.05, .20, .16), "plastic")
    rng = random.Random(10 + k)
    for i in range(14):                                         # traces
        if rng.random() < .5:
            y = rng.random()
            r.rect(rng.random() * .4, y, .5 + rng.random() * .5, y + .012, (.16, .36, .14), "plastic")
        else:
            x = rng.random()
            r.rect(x, rng.random() * .4, x + .009, .5 + rng.random() * .5, (.16, .36, .14), "plastic")
    for i in range(5):                                          # chip footprints / outlines
        x, y = .05 + rng.random() * .65, .08 + rng.random() * .65
        w, h = .12 + rng.random() * .14, .1 + rng.random() * .12
        r.rect(x, y, x + w, y + .012, (.85, .86, .82)).rect(x, y + h, x + w, y + h + .012, (.85, .86, .82))
        r.rect(x, y, x + .008, y + h, (.85, .86, .82)).rect(x + w, y, x + w + .008, y + h + .012, (.85, .86, .82))
    r.specks(40, [(.78, .74, .62), (.70, .70, .68)], (0.8, 1.4), seed=k, finish="metal")      # pads
    r.rect(.0, .9, 1, .96, (.72, .58, .26), "metal")            # edge fingers
    PCB.append(r)
EDGE = A.region(32, 8).fill((.40, .48, .30), "plastic")
CHIP = A.region(32, 12).fill((.03, .03, .03), "plastic").rect(0, .55, 1, 1, (.03, .03, .03)).vlines(8, (.62, .62, .60), width=1, fy0=.55, fy1=1, finish="metal")
CHIPTOP = A.region(16, 16).fill((.035, .035, .035), "plastic")
CONN = A.region(24, 16).fill((.82, .79, .70), "plastic").rect(.1, .3, .9, .7, (.12, .12, .11))
# anti-static bags
BAG = A.region(96, 72).fill((.60, .60, .58), "crinkle").rect(0, .1, 1, .15, (.40, .40, .40), "metal").rect(0, .19, 1, .21, (.40, .40, .40), "metal")
BAG.rect(.62, .55, .86, .72, (.80, .62, .10), "print").rect(.66, .59, .82, .68, (.05, .05, .05), "print")
BAGSIDE = A.region(24, 12).fill((.55, .55, .53), "crinkle")
# wire windings: turns run around the spool (lines along u)
WIRE = {}
for nm, col in (("red", (.62, .09, .06)), ("blue", (.10, .22, .52)), ("yellow", (.80, .62, .10)),
                ("green", (.14, .42, .18)), ("black", (.04, .04, .04)), ("white", (.82, .81, .77))):
    WIRE[nm] = A.region(64, 24).fill(col, "gloss").hlines(12, tuple(c * .55 for c in col), width=1, finish="gloss")
# spool flanges
FL, FLE = [], []
for col in ((.05, .05, .05), (.84, .82, .74), (.48, .16, .10)):
    d = A.region(48, 48).fill(col, "plastic").circle(.5, .5, 6.5, (.02, .02, .02), "rubber").ring(.5, .5, 8, 9.5, tuple(c * .75 for c in col))
    for a in range(4):
        d.circle(.5 + .3 * math.cos(a * PI / 2 + .4), .5 + .3 * math.sin(a * PI / 2 + .4), 2.4, tuple(c * .4 for c in col))
    FL.append(d)
    FLE.append(A.region(24, 12).fill(col, "plastic"))
# parts-drawer cassette: frame + milky drawer fronts with contents and an empty label slot
FRAME = A.region(48, 48).fill((.30, .40, .52), "plastic")
CLEAR = A.region(24, 16).fill((.70, .74, .76), "gloss")
DRAWERS = []
PARTS = [[(.62, .55, .40), (.15, .25, .55)], [(.70, .10, .08), (.85, .80, .70)], [(.72, .58, .30), (.60, .60, .58)],
         [(.10, .10, .10), (.80, .70, .20)], [(.15, .45, .20), (.70, .10, .08)], [(.60, .60, .62), (.55, .45, .30)]]
for k, cols in enumerate(PARTS):
    d = A.region(40, 28).fill((.70, .74, .77), "gloss").shade(.25, 1, .28)
    d.specks(26, cols, (1.0, 2.2), seed=20 + k, box=(.08, .42, .92, .9))
    d.rect(.18, .08, .82, .30, (.86, .88, .88), "print").border(0, 1, (.62, .66, .70), "gloss")
    d.rect(.38, .86, .62, .97, (.50, .56, .62), "gloss")
    DRAWERS.append(d)
# small parts boxes (white / orange print, numbers only)
TUBE = [(WHITE, (.86, .42, .12), "6"), ((.84, .44, .14), (.90, .88, .82), "12"),
        ((.85, .80, .66), (.72, .22, .10), "84"), (WHITE, (.22, .30, .40), "50")]
TF, TS, TT = [], [], []
for base, band, num in TUBE:
    f = A.region(32, 96).fill(base).rect(0, .08, 1, .26, band).text(num, .5, .5, 1, band).circle(.5, .74, 4, band).circle(.5, .74, 2.2, base)
    TF.append(f)
    s = A.region(64, 64).fill(base).rect(0, .08, 1, .26, band).text(num, .5, .58, 2, band).rect(0, .88, 1, .92, band)
    TS.append(s)
    TT.append(A.region(24, 24).fill(base))
# adapter bricks: black with a grey rating sticker (micro-print lines, one number)
BRICK = A.region(64, 40).fill((.04, .04, .04), "plastic").rect(.18, .2, .82, .8, (.62, .62, .60), "print")
BRICK.hlines(5, (.30, .30, .30), .42, .76, seed=4).text("12", .32, .32, 1, (.15, .15, .15))
# crates: slotted walls
CRATE, CRATE_END, CRATE_IN = {}, {}, {}
for nm, col in (("blue", (.18, .32, .52)), ("yellow", (.80, .62, .16)), ("red", (.56, .18, .13))):
    dk = tuple(c * .28 for c in col)
    w = A.region(128, 64).fill(col, "plastic").rect(0, 0, 1, .12, tuple(c * 1.08 for c in col), "plastic")
    for i in range(7):
        for j in range(2):
            x0 = .06 + i * .128
            w.rect(x0, .3 + j * .32, x0 + .085, .3 + j * .32 + .2, dk, "rubber")
    CRATE[nm] = w
    e = A.region(64, 64).fill(col, "plastic").rect(.3, .14, .7, .28, dk, "rubber")
    for i in range(3):
        e.rect(.1 + i * .29, .44, .1 + i * .29 + .2, .86, dk, "rubber")
    CRATE_END[nm] = e
    CRATE_IN[nm] = A.region(32, 32).fill(tuple(c * .85 for c in col), "plastic")
JUNK = A.region(96, 64).fill((.10, .10, .09), "rubber").specks(70, [(.07, .25, .12), (.55, .55, .52), (.04, .04, .04), (.75, .60, .30), (.60, .10, .08), (.80, .78, .72)], (1.2, 4), seed=9)
GREY = A.region(16, 16).fill((.40, .40, .38), "rubber")
BEIGE = A.region(16, 16).fill((.70, .65, .54), "plastic")
STEEL = A.region(16, 16).fill((.70, .70, .68), "metal")
DEVICE = A.region(64, 32).fill((.28, .29, .29), "plastic").vlines(10, (.12, .12, .12), .1, .7, width=1, fy0=.2, fy1=.8).circle(.85, .5, 2, (.20, .60, .25), "gloss")
print("ATLAS USE", round(A.usage(), 3))

ATL = A.material(normal=.5)
BLACK = sc.spbr("stock code black", "black_plastic", (.04, .04, .039), seed=51, size=256, normal=.3)


# ---------------------------------------------------------------- pieces

def board(b, c, L, W, rot, k, comps=True):
    with b.at(c, rot):
        b.box(ATL, (0, 0, .0009), (L, W, .0018), uv={"pz": PCB[k].uv, "nz": PCB[k].uv, "*": EDGE})
        if comps:
            b.box(ATL, (-L * .2, W * .1, .0038), (.034, .014, .004), uv={"pz": CHIPTOP, "*": CHIP}, skip=("nz",))
            b.box(ATL, (L * .18, -W * .12, .0035), (.026, .012, .0035), uv={"pz": CHIPTOP, "*": CHIP}, skip=("nz",))
            b.box(ATL, (L * .05, W * .38, .0055), (.06, .008, .0075), uv=CONN, skip=("nz",))


def crate(b, c, W, D, H, col, yaw=0.0):
    t = .008
    with b.at(c, (0, 0, yaw)):
        b.box(ATL, (0, 0, t / 2), (W - 2 * t, D - 2 * t, t), uv=CRATE_IN[col], skip=("nz",))
        for sy in (-1, 1):
            b.box(ATL, (0, sy * (D / 2 - t / 2), H / 2), (W, t, H), uv={"ny": CRATE[col], "py": CRATE[col], "*": CRATE_IN[col]}, skip=("nz",))
        for sx in (-1, 1):
            b.box(ATL, (sx * (W / 2 - t / 2), 0, H / 2), (t, D - 2 * t, H), uv={"px": CRATE_END[col], "nx": CRATE_END[col], "*": CRATE_IN[col]}, skip=("nz", "py", "ny"))
        r = .007
        for sy in (-1, 1):
            b.box(ATL, (0, sy * (D / 2 - t / 2 + r / 2), H - .009), (W + 2 * r, t + r, .018), uv=CRATE_IN[col])
        for sx in (-1, 1):
            b.box(ATL, (sx * (W / 2 - t / 2 + r / 2), 0, H - .009), (t + r, D - 2 * t, .018), uv=CRATE_IN[col], skip=("py", "ny"))


# ---------------------------------------------------------------- modules

def cable_spools(b):
    def reel(x, R, w, k, wire, yaw, tail):
        with b.at((x, 0, R), (0, 0, yaw)):
            for sx in (-1, 1):
                b.cyl(ATL, (sx * (w / 2 - .003), 0, 0), R, .006, axis="X", n=14, uv=FLE[k], top=FL[k], bot=FL[k])
            b.cyl(ATL, (0, 0, 0), R - .009, w - .012, axis="X", n=14, uv=WIRE[wire], caps=(False, False))
            if tail:
                rw = R - .009
                b.sweep(ATL, [(.012, -.004, rw), (.016, -.035, rw - .004), (.02, -.062, rw * .5), (.01, -.072, -R * .4), (.022, -.08, -R + .003), (.04, -.07, -R + .002)], .0016, sides=4, uv=WIRE[wire], smooth_path=1)
    reel(-.080, .070, .064, 0, "red", rad(2), True)
    reel(.0, .066, .068, 1, "blue", rad(-2), False)
    reel(.078, .060, .060, 2, "yellow", rad(3), True)


def board_stack(b):
    rng = random.Random(7)
    j = lambda a: (rng.random() - .5) * a
    for i in range(7):
        board(b, (-.052 + j(.012), j(.012), i * .0115), .15, .115, (0, 0, rad(j(8))), i % 2)
    b.box(ATL, (.068, -.01, .003), (.12, .18, .006), (0, 0, rad(6)), uv={"pz": BAG, "*": BAGSIDE}, taper=(.94, .95), skip=("nz",))
    b.box(ATL, (.062, .012, .0095), (.11, .17, .006), (rad(2), 0, rad(-8)), uv={"pz": BAG, "*": BAGSIDE}, taper=(.94, .95), skip=("nz",))


def parts_cassette(b):
    W, H, D, t = .24, .22, .15, .006
    b.box(ATL, (0, 0, t / 2), (W, D, t), uv=FRAME, skip=("nz",))
    b.box(ATL, (0, 0, H - t / 2), (W, D, t), uv=FRAME)
    for sx in (-1, 1):
        b.box(ATL, (sx * (W / 2 - t / 2), 0, H / 2), (t, D, H - 2 * t), uv=FRAME, skip=("pz", "nz"))
    b.box(ATL, (0, D / 2 - t / 2, H / 2), (W - 2 * t, t, H - 2 * t), uv=FRAME, skip=("pz", "nz", "px", "nx"))
    rng = random.Random(3)
    cw, ch = (W - 2 * t) / 3, (H - 2 * t) / 4
    for col in range(3):
        for row in range(4):
            x = -W / 2 + t + cw * (col + .5)
            z = t + ch * (row + .5)
            pull = rng.choice([0, 0, 0, .008, .018, .03])
            d = rng.randrange(6)
            dd = D - .012
            y = -D / 2 + dd / 2 - pull + .002
            b.box(ATL, (x, y, z), (cw - .005, dd, ch - .005), uv={"ny": DRAWERS[d], "*": CLEAR}, skip=("py", "nz"))
            b.box(ATL, (x, y - dd / 2 - .003, z - ch / 2 + .008), (.026, .006, .005), uv=CLEAR, skip=("py",))


def psu_bricks(b):
    def brick(c, s, rot):
        b.box({"pz": ATL, "*": BLACK}, c, s, rot, uv={"pz": BRICK, "*": .1}, skip=("nz",))
    brick((-.054, .045, .022), (.10, .065, .044), (0, 0, rad(2)))
    brick((.054, .048, .022), (.10, .065, .044), (0, 0, rad(-3)))
    brick((.004, .044, .0655), (.11, .066, .042), (0, rad(-4), PI / 2 + rad(5)))
    # wall-wart with prongs at the front
    with b.at((-.055, -.048, 0), (0, 0, rad(-12))):
        b.box({"pz": ATL, "*": BLACK}, (0, 0, .031), (.055, .05, .062), uv={"pz": BRICK, "*": .1}, skip=("nz",))
        for sx in (-1, 1):
            b.box(ATL, (sx * .0062, -.029, .036), (.0022, .012, .009), uv=STEEL)
    # coiled lead + plug
    for R, z in ((.031, .0045), (.027, .0125)):
        b.torus(BLACK, (.06, -.045, z), R, .0042, nmaj=12, nmin=4, uv=.05)
    b.sweep(BLACK, [(-.03, -.05, .02), (-.005, -.065, .006), (.03, -.05, .0045)], .003, sides=4, uv=.05, smooth_path=1)
    b.cyl(ATL, (.095, -.075, .006), .0055, .026, axis="X", rot=(0, 0, rad(-30)), n=12, uv=GREY, top=STEEL)


def tube_boxes(b):
    rng = random.Random(11)
    D = .12

    def tbox(x, z, w, h, k, rot=(0, 0, 0), y=0.0):
        b.box(ATL, (x, y, z + h / 2), (w, D, h), rot, uv={"ny": TF[k], "py": TF[k], "px": TS[k], "nx": TS[k], "*": TT[k]}, skip=("nz",))
    x = -.125
    for i in range(6):                                          # tier 1: one product line, even height
        w = .040
        tbox(x + w / 2, 0, w, .13, (i // 2) % 2, (0, 0, rad((rng.random() - .5) * 3)), (rng.random() - .5) * .006)
        x += w + .002
    x = -.125
    for i in range(6):                                          # tier 2: mixed, one gap, one leaning
        w = rng.choice([.036, .040, .044])
        h = rng.choice([.115, .125, .132])
        if i == 3:
            x += w + .002
            continue
        if i == 4:                                              # leans into the gap, resting on its corner
            be = rad(14)
            dz = (w / 2) * math.sin(be) + (h / 2) * math.cos(be)
            tbox(x + w / 2 - .012, .1305 + dz - h / 2, w, h, 2 + (i % 2), (0, -be, 0))
        else:
            tbox(x + w / 2, .1305, w, h, 2 + (i % 2), (0, 0, rad((rng.random() - .5) * 4)), (rng.random() - .5) * .006)
        x += w + .002


def top_crates(b):
    crate(b, (0, 0, 0), .52, .27, .24, "blue")
    crate(b, (.008, .002, .2405), .50, .26, .22, "yellow", rad(1.5))
    zb = .2405 + .008
    rng = random.Random(5)
    for i, (x, ry, rx) in enumerate(((-.16, 14, -8), (-.09, -10, 6), (.15, 18, -5))):
        board(b, (x, -.03 + .04 * i, zb + .19), .15, .14, (rad(90 + rx), rad(ry), 0), i % 2)
    b.box(ATL, (-.03, .05, zb + .19), (.18, .11, .05), (rad(-14), rad(6), rad(8)), uv={"pz": DEVICE, "*": GREY})
    b.sweep(BLACK, [(.04, .0, zb + .14), (.07, -.09, zb + .24), (.10, -.139, zb + .22), (.115, -.141, zb + .14), (.13, -.142, zb + .05)], .0045, sides=5, uv=.05)
    b.sweep(ATL, [(-.12, .06, zb + .12), (-.08, .03, zb + .27), (.0, .0, zb + .31), (.07, .02, zb + .27), (.10, .06, zb + .14)], .004, sides=5, uv=GREY)
    b.torus(BLACK, (.17, .05, zb + .2), .055, .006, rot=(rad(70), 0, rad(10)), nmaj=12, nmin=4, uv=.05)


def floor_crate(b):
    W, D, H = .54, .39, .30
    crate(b, (0, 0, 0), W, D, H, "red")
    b.box(ATL, (0, 0, .135), (W - .03, D - .03, .25), uv={"pz": JUNK, "*": CRATE_IN["red"]}, skip=("nz", "ny", "py", "px", "nx"))
    z = .26
    for i, (x, y, ry, rx, L) in enumerate(((-.17, -.06, 18, -10, .18), (-.06, .08, -12, 8, .15), (.10, -.04, 25, -6, .17), (.19, .09, -8, 12, .14))):
        board(b, (x, y, z + .03), L, .12, (rad(90 + rx), rad(ry), rad(i * 9)), i % 2)
    b.box(ATL, (.02, .05, z + .03), (.22, .16, .06), (rad(12), rad(-16), rad(20)), uv={"pz": DEVICE, "*": GREY})
    b.sweep(BLACK, [(-.22, .05, z), (-.18, -.05, z + .08), (-.08, -.10, z + .07), (.0, -.02, z + .02), (.08, .08, z + .06), (.2, .02, z + .04)], .005, sides=5, uv=.05)
    b.sweep(ATL, [(-.15, .12, z), (-.05, .14, z + .09), (.05, .10, z + .1), (.12, .0, z + .06), (.16, -.12, z + .05), (.18, -.2, z + .0), (.185, -.205, z - .14)], .0045, sides=5, uv=GREY)
    b.sweep(ATL, [(.0, -.12, z), (-.03, -.18, z + .06), (-.05, -.2, z + .02), (-.055, -.205, z - .12)], .004, sides=5, uv=BEIGE)
    b.torus(BLACK, (-.12, .02, z + .07), .07, .006, rot=(rad(12), rad(-8), 0), nmaj=12, nmin=4, uv=.05, squash=.9)
    b.torus(ATL, (.14, .1, z + .1), .06, .0055, rot=(rad(-20), rad(30), 0), nmaj=12, nmin=4, uv=GREY)


K.module("cable_spools", "전선 릴", ["shelf", "counter"], cable_spools, 800)
K.module("board_stack", "기판 더미", ["shelf", "counter"], board_stack, 800)
K.module("parts_cassette", "부품 서랍함", ["back", "shelf"], parts_cassette, 800)
K.module("psu_bricks", "어댑터 더미", ["shelf"], psu_bricks, 800)
K.module("tube_boxes", "부품 상자 줄", ["back", "shelf"], tube_boxes, 300)
K.module("top_crates", "운반 상자 더미", ["top"], top_crates, 1500)
K.module("floor_crate", "고물 상자", ["floor"], floor_crate, 2500)
K.export()
