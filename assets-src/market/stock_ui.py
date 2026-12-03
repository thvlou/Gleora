"""STOCK UI — 계기·스위치 부품상 배경 재고 키트 (stock_ui). See STOCK.md.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_ui.py [-- --sheet=<dir>]

Roots STOCK.ui.<name>, origin bottom centre, front -Y (glTF +Z). Bulk stock, not collectibles:
knob trays, parts boxes of switches, stacked panel meters, open-front bins, wire hanks, steel cases.
No brands, no words: meter faces carry ticks + needle only; bin / box labels carry meaningless numbers.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import stock_common_ugt as S  # noqa: E402
from stock_common_ugt import T  # noqa: E402

R = math.radians
kit = S.Kit("ui")

# ---------------------------------------------------------------- materials (4 pbr + 1 atlas)
ENAMEL = kit.pbr("grey enamel", "ugt_enamel_steel", (.36, .42, .40), seed=401, size=512, normal=.5)
REDEN = kit.pbr("red enamel", "ugt_enamel_steel", (.50, .10, .07), seed=402, size=256, normal=.5)
BAKE = kit.pbr("black bakelite", "black_plastic", None, seed=403, size=256, normal=.3)
CARD = kit.pbr("cardboard", "ugt_kraft", (.60, .47, .31), seed=404, size=256, normal=.4)

CREAM = kit.flat("cream knob", (.80, .75, .62), 0, .35)
REDK = kit.flat("red plastic", (.56, .08, .05), 0, .3)
GREENK = kit.flat("green plastic", (.10, .40, .16), 0, .3)
CHROME = kit.flat("chrome", (.78, .78, .76), 1.0, .22)
BRASS = kit.flat("brass", (.68, .52, .25), 1.0, .35)
DARK = kit.flat("dark steel", (.13, .13, .14), .6, .4)
BLUE = kit.flat("blue bin", (.18, .33, .55), 0, .45)
YEL = kit.flat("yellow bin", (.80, .60, .14), 0, .45)
REDB = kit.flat("red bin", (.58, .14, .09), 0, .45)
GREYB = kit.flat("grey bin", (.44, .46, .47), 0, .5)
BLUEGREY = kit.flat("blue grey case", (.25, .32, .38), .2, .45)
TIE = kit.flat("twist tie", (.20, .40, .24), 0, .6)
WIRE = {"red": kit.flat("wire red", (.55, .07, .05), 0, .4), "black": kit.flat("wire black", (.05, .05, .05), 0, .4),
        "yellow": kit.flat("wire yellow", (.80, .62, .10), 0, .4)}

# ---------------------------------------------------------------- print atlas (512)
AT = kit.atlas("print atlas", 512, bg=(.45, .45, .45))
arng = np.random.default_rng(4107)
INK = (.05, .05, .05)


def arc_band(img, cx, cy, r0, r1, a0, a1, color):
    """Band between radii r0..r1 for angles a0..a1 (degrees from straight up, clockwise)."""
    xs, ys = S._grid(img)
    d = np.hypot(xs - cx, ys - cy)
    a = np.degrees(np.arctan2(xs - cx, cy - ys))
    cov = np.clip(np.minimum(d - r0 + .5, r1 - d + .5), 0, 1) * np.clip(np.minimum(a - a0, a1 - a) * 2, 0, 1)
    S.blend(img, cov, color)


def meter_face(kind, needle):
    img, uv = AT.region(128, 112)
    bg, ink, ndl = {0: ((.90, .87, .76), INK, INK), 1: ((.93, .93, .90), INK, (.70, .07, .04)),
                    2: ((.06, .06, .06), (.88, .86, .80), (.92, .55, .10)), 3: ((.86, .84, .74), INK, INK)}[kind]
    img[:] = bg
    cx, cy, Rr = 64, 102, 80
    arc_band(img, cx, cy, Rr - .8, Rr + .8, -48, 48, ink)
    if kind in (0, 3):
        arc_band(img, cx, cy, Rr + 2, Rr + 6, 28, 48, (.72, .09, .05))
    if kind == 3:
        arc_band(img, cx, cy, Rr - 22.8, Rr - 21.2, -40, 40, ink)
    for k in range(41):
        a = R(-48 + 96 * k / 40)
        ri = Rr - (11 if k % 5 == 0 else 6)
        S.seg(img, cx + math.sin(a) * ri, cy - math.cos(a) * ri, cx + math.sin(a) * Rr, cy - math.cos(a) * Rr,
              2.0 if k % 5 == 0 else 1.1, ink)
    if kind == 3:
        for k in range(9):
            a = R(-40 + 10 * k)
            S.seg(img, cx + math.sin(a) * (Rr - 28), cy - math.cos(a) * (Rr - 28),
                  cx + math.sin(a) * (Rr - 22), cy - math.cos(a) * (Rr - 22), 1.4, ink)
    a = R(needle)
    S.seg(img, cx, cy, cx + math.sin(a) * (Rr + 3), cy - math.cos(a) * (Rr + 3), 1.8, ndl)
    S.disc(img, cx, cy, 7, (.10, .10, .10))
    S.rect(img, 0, 0, 128, 3, (0, 0, 0), .35)
    S.grime(img, arng, .10, 3)
    return uv


METER_UV = [meter_face(0, -18), meter_face(1, 22), meter_face(2, -5), meter_face(3, 34)]


def knob_top(col, line):
    img, uv = AT.region(48, 48)
    img[:] = col
    xs, ys = S._grid(img)
    d = np.hypot(xs - 24, ys - 24) / 24
    img *= (1.08 - .16 * d)[..., None]
    S.ring(img, 24, 24, 19, 21, np.asarray(col) * .7)
    S.seg(img, 24, 22, 24, 5, 3.2, line)
    return uv


KNOB_TOP = {"black": knob_top((.04, .04, .04), (.85, .84, .80)), "cream": knob_top((.80, .75, .62), INK),
            "red": knob_top((.56, .08, .05), (.90, .88, .82))}


def coil_stripes(col):
    """Wound-wire hank: strands run along u (around the ring), ~14 strands around the tube."""
    img, uv = AT.region(64, 64)
    xs, ys = S._grid(img)
    ph = ys / 64 * 2 * math.pi * 14 + np.sin(xs / 64 * 2 * math.pi * 3) * 1.2
    strand = np.abs(np.sin(ph / 2)) ** .5
    img[:] = np.asarray(col) * (.35 + .8 * strand)[..., None] + .10 * (strand ** 8)[..., None]
    for _ in range(6):
        y0 = arng.random() * 64
        S.seg(img, 0, y0, 64, y0 + arng.normal(0, 14), 1.2, np.asarray(col) * .4)
    return uv


COIL_UV = {"red": coil_stripes((.58, .08, .05)), "black": coil_stripes((.07, .07, .07)),
           "yellow": coil_stripes((.82, .64, .12))}


def label(num):
    img, uv = AT.region(56, 20)
    img[:] = (.92, .90, .84)
    S.rect(img, 0, 0, 56, 1.2, (.2, .2, .2), .6)
    S.rect(img, 0, 18.8, 56, 20, (.2, .2, .2), .6)
    S.text(img, num, 28, 15.5, 14, (.08, .08, .08))
    return uv


LABEL = [label(s) for s in ("12", "47", "3", "250", "68", "18", "33", "8")]


def parts_mix(kind):
    """Top-down texture of a heap of one kind of small part (dense, lit from above)."""
    img, uv = AT.region(96, 96)
    rng = np.random.default_rng({"screws": 11, "nuts": 12, "black": 13, "resistors": 14}[kind])
    base = {"screws": (.50, .40, .21), "nuts": (.42, .43, .44), "black": (.15, .15, .15), "resistors": (.56, .50, .38)}
    img[:] = base[kind]
    for _ in range(300):
        x, y = rng.random() * 96, rng.random() * 96
        a = rng.random() * math.pi
        sh = .75 + .45 * rng.random()
        S.disc(img, x + 1.2, y + 1.4, 3.2, (0, 0, 0), .35)
        if kind == "screws":
            c = np.array((.74, .58, .28)) * sh
            L = 5 + rng.random() * 3
            S.seg(img, x, y, x + math.cos(a) * L, y + math.sin(a) * L, 1.7, c)
            S.disc(img, x, y, 2.0, c * 1.12)
            S.seg(img, x - 1.2, y, x + 1.2, y, .6, c * .4)
        elif kind == "nuts":
            c = np.array((.66, .67, .68)) * sh
            S.disc(img, x, y, 3.0, c)
            S.disc(img, x, y, 1.1, (.14, .14, .15))
        elif kind == "black":
            c = np.array((.07, .07, .07)) if rng.random() < .7 else np.array(
                [(.62, .12, .07), (.86, .84, .78), (.12, .36, .16)][rng.integers(3)])
            S.rect(img, x - 2.5, y - 1.8, x + 2.5 + rng.random() * 2, y + 1.8, c * sh)
            S.rect(img, x - 2.5, y - 1.8, x + 2.5, y - 1.0, (.55, .55, .55), .45)
        else:
            body = np.array((.82, .72, .52)) * sh
            ex, ey = x + math.cos(a) * 11, y + math.sin(a) * 11
            S.seg(img, x, y, ex, ey, .8, (.78, .78, .78))
            mx, my = (x + ex) / 2, (y + ey) / 2
            S.seg(img, mx - math.cos(a) * 2.8, my - math.sin(a) * 2.8, mx + math.cos(a) * 2.8, my + math.sin(a) * 2.8,
                  2.6, body)
            for b, bc in zip((-1.3, 0, 1.3), [(.5, .1, .05), (.1, .1, .1), (.8, .5, .1)]):
                S.disc(img, mx + math.cos(a) * b, my + math.sin(a) * b, .9, bc)
    S.grime(img, rng, .10, 3)
    return uv


HEAP = {k: parts_mix(k) for k in ("screws", "nuts", "black", "resistors")}


def drawer_front():
    img, uv = AT.region(64, 40)
    img[:] = (.44, .50, .48)
    S.grime(img, arng, .12, 3)
    S.rect(img, 0, 0, 64, 1.5, (.1, .1, .1), .5)
    S.rect(img, 0, 38.5, 64, 40, (.1, .1, .1), .6)
    S.rect(img, 22, 9, 42, 17, (.88, .86, .80))
    S.rect(img, 22, 9, 42, 10, (.2, .2, .2), .5)
    S.rect(img, 20, 24, 44, 31, (.12, .12, .12))
    S.rect(img, 20, 24, 44, 25.5, (.7, .7, .7), .6)
    return uv


DRAWER_UV = drawer_front()
ATM = AT.material(rough=.6)

# ---------------------------------------------------------------- shared builders


def knob(md, c, r, h, color, rot=(0, 0, 0), M=None, lying=False):
    mat = {"black": BAKE, "cream": CREAM, "red": REDK}[color]
    X = T(c, rot, M)
    a0 = md.rng.random() * 6.3
    md.p(mat, .05).cyl((0, 0, 0), r, h, 12, M=X, r2=r * .86, top=False, bottom=lying, a0=a0)
    md.p(ATM).disc((0, 0, h / 2 + .0002), r * .86, 12, M=X, uv=KNOB_TOP[color], a0=a0)


def bin_(md, M, mat, label_uv, heap, items=2):
    w, d, hb, hf = .094, .16, .13, .068
    p = md.p(mat, .1)
    p.box((0, 0, .002), (w, d, .004), M=M, skip=("-z",))
    p.box((0, d / 2 - .002, hb / 2), (w, .004, hb), M=M, skip=("-z",))
    prof = [(-d / 2, 0), (d / 2, 0), (d / 2, hb), (-d / 2 + .035, hf + .012), (-d / 2, hf)]
    p.prism(prof, w / 2 - .0035, w / 2, axis="X", M=M)
    p.prism(prof, -w / 2, -w / 2 + .0035, axis="X", M=M)
    p.box((0, -d / 2 + .002, hf / 2), (w - .007, .004, hf), M=M, skip=("-z", "-x", "+x"))
    p.box((0, -d / 2 - .005, hf - .002), (w, .014, .004), M=M)
    md.p(ATM).quad((0, -d / 2 - .0002, .036), .052, .019, "-y", M=M, uv=label_uv)
    md.p(ATM).slope_heap((0, .002, 0), w - .008, d - .01, .060, .102, md.rng, nx=4, ny=4, M=M, uv=heap)
    for _ in range(items):
        x, y = md.rng.uniform(-.025, .025), md.rng.uniform(-.03, .03)
        z = .060 + (.102 - .060) * ((y / (d - .01)) + .5) ** .8 + .002
        md.p(BAKE).box((x, y, z), (.014, .010, .009), rot=(md.rng.uniform(-.4, .4), md.rng.uniform(-.4, .4),
                       md.rng.random() * 3), M=M)


def coil(md, c, Rr, r, color, rot=(0, 0, 0), M=None, ties=True, tail=True, stray=True):
    """Hank of hookup wire: flattened 16x5 ring with wound-strand texture, one stray loop, a tie, a loose end."""
    X = T(c, rot, M)
    md.p(ATM).torus((0, 0, 0), Rr, r, seg=16, sides=5, M=X, uv=COIL_UV[color], squash=.72)
    if stray:
        md.p(WIRE[color], .05).torus((.004, -.003, r * .45), Rr + r * .55, .0022, seg=14, sides=3, M=X,
                                     rot=(R(4), R(-3), 0))
    if ties:
        a = R(40)
        md.p(TIE).box((0, 0, 0), (2 * r + .003, .004, 2 * r * .72 + .003),
                      M=X @ T((Rr * math.cos(a), Rr * math.sin(a), 0), (0, 0, a)))
    if tail:
        a = R(120)
        p0 = (Rr * math.cos(a), Rr * math.sin(a), r * .6)
        pts = [p0, (p0[0] * 1.15, p0[1] * 1.15, r * .9), (p0[0] * 1.3 + .01, p0[1] * 1.25, r * .5),
               (p0[0] * 1.4 + .02, p0[1] * 1.28 - .01, -r * .8)]
        md.p(WIRE[color]).tube(pts, .0022, sides=4, M=X)


def toolbox_lid(md, M, w, d, hbody, hlid, mat):
    md.p(mat, .3).box((0, 0, hbody / 2), (w, d, hbody), M=M, skip=("-z",))
    md.p(mat, .3).box((0, 0, hbody + hlid / 2), (w + .005, d + .005, hlid), M=M)
    for x in (-w * .33, w * .33):
        md.p(CHROME).box((x, -d / 2 - .004, hbody), (.022, .007, .032), M=M)
    for sx in (-1, 1):
        md.p(DARK).box((sx * (w / 2 + .005), 0, hbody * .75), (.008, .07, .014), M=M)


# ---------------------------------------------------------------- modules

def knob_tray():
    md = kit.module("knob_tray", "노브 트레이", ["shelf", "counter"], (.25, .05, .16), 800)
    md.rng = S.rnd("ui knob_tray")
    md.p(ENAMEL, .2).tray((0, 0, 0), .25, .16, .024, .004)
    cols = ["black"] * 7 + ["cream"] * 4 + ["red"] * 3
    md.rng.shuffle(cols)
    k = 0
    upright = []
    for j, y in enumerate((-.048, 0, .048)):
        for i, x in enumerate((-.096, -.048, 0, .048, .096)):
            if (i, j) == (2, 1):
                continue
            r = md.rng.choice((.011, .013, .015))
            h = md.rng.uniform(.016, .022)
            c = (x + md.rng.uniform(-.006, .006), y + md.rng.uniform(-.005, .005))
            knob(md, (c[0], c[1], .004 + h / 2), r, h, cols[k])
            upright.append((c[0], c[1], r, .004 + h))
            k += 1
    # loose knobs tipped over, each resting on top of an upright knob (second layer of the heap)
    picks = sorted(upright, key=lambda u: -u[3])[:9]
    md.rng.shuffle(picks)
    for (ux, uy, ur, top), col in zip(picks[:6], ("cream", "black", "red", "black", "black", "cream")):
        r, h = md.rng.choice((.012, .014)), .018
        th = R(md.rng.uniform(62, 88))
        z = top + h / 2 * abs(math.cos(th)) + r * math.sin(th) - .002
        knob(md, (ux + md.rng.uniform(-.005, .005), uy + md.rng.uniform(-.005, .005), z), r, h, col,
             rot=(th, 0, md.rng.random() * 6.3), lying=True)
    return md.finish()


def switch_boxes():
    md = kit.module("switch_boxes", "스위치 부품 상자", ["shelf", "counter"], (.22, .12, .15), 800)
    md.rng = rng = S.rnd("ui switch_boxes")
    w, d, h, lid = .07, .136, .078, .012
    for i, x in enumerate((-.074, 0, .074)):
        M = T((x, rng.uniform(-.004, .004), 0), (0, 0, R(rng.uniform(-2.5, 2.5))))
        md.p(CARD, .12).box((0, 0, lid / 2), (w + .004, d + .004, lid), M=M, skip=("-z",))
        md.p(CARD, .12).tray((0, 0, lid), w, d, h, .003, M=M, floor=False)
        md.p(ATM).quad((0, -d / 2 - .0002, lid + h * .55), .044, .016, "-y", M=M, uv=LABEL[i])
        zf = lid + h - .016
        md.p(ATM).quad((0, 0, zf), w - .006, d - .006, "+z", M=M, uv=HEAP["black"])
        spots = [(-.016, -.045), (.016, -.03), (-.014, -.005), (.017, .015), (-.015, .035), (.015, .05)]
        for k, (sx, sy) in enumerate(spots[:6 if i == 0 else 5]):
            tilt = (R(rng.uniform(-25, 25)), R(rng.uniform(-25, 25)), rng.random() * 6.3)
            P = M @ T((sx + rng.uniform(-.003, .003), sy, zf + .007), tilt)
            if i == 0:     # toggle switches
                md.p(BAKE).box((0, 0, 0), (.013, .017, .015), M=P, skip=("-z",))
                md.p(CHROME).box((0, 0, .019), (.0035, .0035, .026), rot=(R(rng.uniform(-20, 20)), 0, 0), M=P,
                                 skip=("-z",))
            elif i == 1:   # push buttons
                md.p(BAKE).box((0, 0, 0), (.017, .017, .015), M=P, skip=("-z",))
                md.p(REDK if k % 2 == 0 else GREENK, .05).cyl((0, 0, .013), .0068, .012, 12, M=P, bottom=False)
            else:          # rocker switches
                md.p(BAKE).box((0, 0, 0), (.024, .013, .015), M=P, skip=("-z",))
                md.p(REDK).box((0, 0, .0095), (.019, .0095, .006), rot=(0, R(rng.choice((-9, 9))), 0), M=P,
                               skip=("-z",))
    return md.finish()


def meter_stack():
    md = kit.module("meter_stack", "패널 미터 더미", ["shelf", "back"], (.16, .20, .10), 800)
    md.rng = S.rnd("ui meter_stack")

    def meter(M, face, flange=BAKE, body=BAKE):
        md.p(flange, .1).box((0, 0, .034), (.076, .008, .068), M=M)
        md.p(body, .1).box((0, .0315, .031), (.062, .055, .056), M=M, skip=("-y",))
        md.p(ATM).quad((0, -.0042, .036), .064, .056, "-y", M=M, uv=face)
        for x in (-.016, .016):
            md.p(BRASS).box((x, .061, .03), (.006, .006, .006), M=M)

    meter(T((-.040, -.012, 0), (0, 0, R(3))), METER_UV[0])
    meter(T((.041, -.002, 0), (0, 0, R(-4))), METER_UV[1], flange=ENAMEL, body=ENAMEL)
    meter(T((-.004, .006, .068), (0, 0, R(-2))), METER_UV[2])
    meter(T((.010, .018, .136), (R(-12), 0, R(5))), METER_UV[3], flange=BAKE, body=ENAMEL)
    return md.finish()


def bin_row():
    md = kit.module("bin_row", "부품 통 줄", ["shelf"], (.40, .13, .16), 800)
    md.rng = S.rnd("ui bin_row")
    for i, (mat, heap) in enumerate(((BLUE, "screws"), (YEL, "resistors"), (REDB, "nuts"), (BLUE, "black"))):
        x = -.15 + i * .1
        bin_(md, T((x, md.rng.uniform(-.003, .003), 0), (0, 0, R(md.rng.uniform(-1.5, 1.5)))), mat, LABEL[3 + i],
             HEAP[heap])
    return md.finish()


def wire_coils():
    md = kit.module("wire_coils", "전선 코일", ["shelf", "counter"], (.25, .10, .15), 800)
    md.rng = S.rnd("ui wire_coils")
    coil(md, (-.068, -.02, .009), .046, .012, "red")
    coil(md, (.066, .005, .009), .050, .012, "black", rot=(0, 0, R(70)), tail=False)
    coil(md, (0, .04, .052), .043, .011, "yellow", rot=(R(72), 0, R(8)), stray=False)
    return md.finish()


def top_cases():
    md = kit.module("top_cases", "부품함 더미", ["top"], (.50, .65, .30), 1500)
    md.rng = rng = S.rnd("ui top_cases")
    # steel drawer cabinet, 4 x 4 small drawers
    cw, cd, ch = .48, .26, .25
    md.p(ENAMEL, .3).box((0, 0, ch / 2), (cw, cd, ch), skip=("-z",))
    for j in range(4):
        for i in range(4):
            x = -cw / 2 + .018 + (i + .5) * (cw - .036) / 4
            z = .016 + (j + .5) * (ch - .03) / 4
            md.p(ATM).quad((x, -cd / 2 - .002, z), .102, .048, "-y", uv=DRAWER_UV)
            md.p(DARK).box((x, -cd / 2 - .008, z - .009), (.04, .009, .007), skip=("-z", "+y"))
    for x in (-cw / 2 + .02, cw / 2 - .02):
        md.p(DARK).box((x, 0, -.006), (.03, cd - .02, .012), skip=("+z",))
    # red cantilever toolbox
    M2 = T((.02, -.008, ch), (0, 0, R(3)))
    toolbox_lid(md, M2, .42, .20, .12, .045, REDEN)
    md.p(CHROME).box((0, 0, .17), (.20, .016, .010), M=M2)
    # blue-grey small steel case
    M3 = T((-.07, .02, ch + .175), (0, 0, R(-4)))
    md.p(BLUEGREY, .3).box((0, 0, .055), (.30, .18, .11), M=M3, skip=("-z",))
    md.p(DARK).box((0, 0, .078), (.304, .184, .004), M=M3)
    for x in (-.09, .09):
        md.p(CHROME).box((x, -.093, .075), (.02, .006, .022), M=M3)
    md.p(DARK).box((0, -.094, .05), (.07, .008, .012), M=M3)
    # small cardboard parts box on top
    M4 = T((-.06, .0, ch + .175 + .11), (0, 0, R(7)))
    md.p(CARD, .12).box((0, 0, .0375), (.16, .12, .075), M=M4, skip=("-z",))
    md.p(ATM).quad((0, -.0602, .04), .05, .018, "-y", M=M4, uv=LABEL[5])
    # yellow wire coil lying on the toolbox lid
    coil(md, (.15, -.01, ch + .165 + .009), .052, .012, "yellow", M=T((0, 0, 0), (0, 0, R(3))), tail=False)
    return md.finish()


def floor_crate():
    md = kit.module("floor_crate", "공구 상자 더미", ["floor"], (.50, .55, .35), 2500)
    md.rng = S.rnd("ui floor_crate")
    # big red tool chest
    M1 = T((0, 0, 0))
    toolbox_lid(md, M1, .48, .30, .17, .05, REDEN)
    md.p(DARK).box((0, -.155, .12), (.05, .006, .03), M=M1)
    md.p(CHROME).quad((0, -.1582, .12), .014, .014, "-y", M=M1)
    # grey cantilever box on top with a carry handle
    M2 = T((-.015, .012, .22), (0, 0, R(-5)))
    toolbox_lid(md, M2, .40, .21, .12, .045, ENAMEL)
    for x in (-.065, .065):
        md.p(DARK).box((x, 0, .19), (.012, .014, .05), M=M2)
    md.p(CHROME).box((0, 0, .216), (.15, .016, .013), M=M2)
    # blue parts bin and a red wire coil on the grey box
    bin_(md, M2 @ T((-.13, 0, .165), (0, 0, R(2))), BLUE, LABEL[7], HEAP["nuts"], items=2)
    coil(md, (.135, .005, .165 + .009), .045, .012, "red", M=M2, tail=True)
    return md.finish()


for fn in (knob_tray, switch_boxes, meter_stack, bin_row, wire_coils, top_cases, floor_crate):
    fn()
kit.export(S.sheet_arg())
