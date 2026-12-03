"""STOCK GRAPHIC — 인쇄소·화방 배경 재고 키트 (stock_graphic). See STOCK.md.

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_graphic.py [-- --sheet=<dir>]

Roots STOCK.graphic.<name>, origin bottom centre, front -Y (glTF +Z). Bulk paper stock: wrapped reams,
tied paper rolls, ink tins, leaning portfolios, messy print bundles, roll pyramids, a paper pallet.
Prints are abstract shapes / colour bars only (no words, no brands); labels carry meaningless numbers.
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import stock_common_ugt as S  # noqa: E402
from stock_common_ugt import T  # noqa: E402

R = math.radians
kit = S.Kit("graphic")

# ---------------------------------------------------------------- materials (4 pbr + 1 atlas)
KRAFT = kit.pbr("kraft wrap", "ugt_kraft", (.58, .43, .27), seed=501, size=512, normal=.4)
WHITE = kit.pbr("white wrap", "ugt_clean_paper", (.90, .89, .85), seed=502, size=256, normal=.3)
CLOTH = kit.pbr("portfolio cloth", "fabric", (.11, .14, .26), seed=503, size=256, normal=.5)
PALLET = kit.pbr("pallet wood", "wood_weathered", (.66, .58, .46), seed=504, size=256, normal=.5)

TIN = kit.flat("tinplate", (.70, .70, .68), 1.0, .3)
LID = {"red": kit.flat("lid red", (.64, .11, .07), 0, .35), "blue": kit.flat("lid blue", (.10, .28, .56), 0, .35),
       "black": kit.flat("lid black", (.05, .05, .06), 0, .3), "yellow": kit.flat("lid yellow", (.88, .67, .12), 0, .35)}
TWINE = kit.flat("twine", (.68, .57, .40), 0, .9)
STRAP = kit.flat("blue strap", (.18, .36, .62), 0, .5)
RIBBON = kit.flat("ribbon black", (.05, .05, .06), 0, .6)
BAND = {"red": kit.flat("band red", (.72, .16, .10), 0, .6), "blue": kit.flat("band blue", (.16, .32, .62), 0, .6),
        "green": kit.flat("band green", (.16, .46, .30), 0, .6), "yellow": kit.flat("band yellow", (.90, .70, .16), 0, .6)}
ROLLC = {"blue": kit.flat("roll pale blue", (.58, .70, .80), 0, .85), "salmon": kit.flat("roll salmon", (.86, .55, .48), 0, .85),
         "yellow": kit.flat("roll pale yellow", (.90, .82, .50), 0, .85), "mint": kit.flat("roll mint", (.60, .79, .68), 0, .85)}
SHEET = {"red": kit.flat("sheet red", (.76, .18, .12), 0, .85), "blue": kit.flat("sheet blue", (.18, .34, .64), 0, .85),
         "yellow": kit.flat("sheet yellow", (.93, .76, .24), 0, .85)}

# ---------------------------------------------------------------- print atlas (512)
AT = kit.atlas("print atlas", 512, bg=(.85, .84, .80))
arng = np.random.default_rng(5107)
CREAM, WHITEP, INK = (.93, .91, .84), (.95, .95, .93), (.07, .07, .08)
PAL = {"cream": (.92, .88, .76), "white": (.95, .95, .92), "red": (.78, .18, .12), "blue": (.18, .34, .64),
       "yellow": (.94, .76, .22), "grey": (.58, .58, .56), "black": (.08, .08, .09), "green": (.20, .50, .34)}


def edges(kind, seed):
    """Side of a stack of sheets: thin horizontal layers (u = along the edge, v = up the stack)."""
    img, uv = AT.region(128, 32)
    rng = np.random.default_rng(seed)
    if kind == "mixed":
        names, w = list(PAL), np.array([3, 3, 1, 1, 1, 1, .6, .8])
    else:
        names, w = [kind], np.array([1.0])
    y = 0
    while y < 32:
        th = int(rng.integers(1, 3)) if kind != "mixed" else int(rng.integers(1, 5))
        col = np.array(PAL[rng.choice(names, p=w / w.sum())]) * (.9 + .12 * rng.random())
        img[y:y + th] = col
        img[y] *= .78
        y += th
    xs, ys = S._grid(img)
    img *= (1 - .06 * np.sin(xs / 128 * 2 * math.pi * 3 + ys * .3) ** 2)[..., None]
    S.grime(img, rng, .07, 3)
    return uv


EDGE = {"white": edges("white", 1), "cream": edges("cream", 2), "mixed": edges("mixed", 3), "mixed2": edges("mixed", 4)}


def print_sheet(k):
    """Top sheet of a print bundle: abstract poster / proof sheet, no lettering."""
    img, uv = AT.region(96, 128)
    rng = np.random.default_rng(40 + k)
    img[:] = CREAM if k != 1 else WHITEP
    if k == 0:
        S.disc(img, 54, 50, 30, PAL["red"])
        for i in range(5):
            S.rect(img, 12, 88 + i * 6, 12 + rng.integers(30, 72), 91 + i * 6, INK)
        S.disc(img, 28, 26, 9, PAL["blue"])
    elif k == 1:
        xs, ys = S._grid(img)
        cx, cy = (xs % 5) - 2.5, (ys % 5) - 2.5
        rad = 2.3 * np.clip(1 - ys / 110, 0, 1)
        dots = np.clip(rad - np.hypot(cx, cy) + .5, 0, 1) * ((xs > 10) & (xs < 86) & (ys > 10) & (ys < 80))
        S.blend(img, dots, PAL["blue"])
        S.rect(img, 40, 50, 86, 118, PAL["yellow"], .85)
        S.rect(img, 10, 96, 34, 118, INK)
    elif k == 2:
        cols = ["blue", "red", "yellow", "black", "green", "grey"]
        for j in range(5):
            for i in range(6):
                c = np.array(PAL[cols[(i + j) % 6]]) * (.55 + .45 * (5 - j) / 5) + .45 * (j / 5)
                S.rect(img, 12 + i * 12, 20 + j * 14, 22 + i * 12, 30 + j * 14, np.clip(c, 0, 1))
        for (x, y) in ((8, 8), (88, 8), (8, 120), (88, 120)):
            S.ring(img, x, y, 3, 4.2, INK)
            S.seg(img, x - 6, y, x + 6, y, .8, INK)
            S.seg(img, x, y - 6, x, y + 6, .8, INK)
        S.rect(img, 12, 96, 84, 102, PAL["red"])
        S.rect(img, 12, 106, 60, 110, INK, .8)
    else:
        S.rect(img, 8, 8, 88, 120, (.10, .11, .14))
        S.ring(img, 48, 56, 18, 24, PAL["yellow"])
        for i in range(4):
            S.rect(img, 18, 96 + i * 5, 78, 97.5 + i * 5, (.9, .88, .82))
    S.grime(img, rng, .06, 3)
    return uv


PRINT = [print_sheet(k) for k in range(4)]


def label(num):
    img, uv = AT.region(64, 24)
    img[:] = (.95, .95, .92)
    S.rect(img, 1, 1, 63, 23, (.2, .2, .2), .0)
    S.rect(img, 0, 0, 64, 1.5, INK, .7)
    S.rect(img, 0, 22.5, 64, 24, INK, .7)
    S.rect(img, 3, 5, 9, 19, PAL["red"])
    S.text(img, num, 37, 17.5, 15, INK)
    return uv


LABEL = [label(s) for s in ("500", "80", "250", "120", "500", "70")]


def roll_end(col, seed):
    img, uv = AT.region(64, 64)
    rng = np.random.default_rng(seed)
    xs, ys = S._grid(img)
    d = np.hypot(xs - 32, ys - 32) / 31.5
    wob = S.m.fbm(64, 4, rng, 3)
    rings = .82 + .18 * np.sin(d * 2 * math.pi * 16 + wob * 3) ** 2
    img[:] = np.asarray(col) * rings[..., None]
    S.ring(img, 32, 32, 7.5, 10.5, (.55, .42, .27))
    S.disc(img, 32, 32, 7.5, (.08, .07, .06))
    S.ring(img, 32, 32, 29.5, 33, np.asarray(col) * .75)
    return uv


ROLL_END = {"white": roll_end(WHITEP, 61), "kraft": roll_end((.60, .45, .29), 62), "blue": roll_end((.58, .70, .80), 63),
            "salmon": roll_end((.86, .55, .48), 64), "yellow": roll_end((.90, .82, .50), 65),
            "mint": roll_end((.60, .79, .68), 66)}
ROLL_MAT = {"white": WHITE, "kraft": KRAFT, "blue": ROLLC["blue"], "salmon": ROLLC["salmon"],
            "yellow": ROLLC["yellow"], "mint": ROLLC["mint"]}


def tin_label(ink, num, seed):
    img, uv = AT.region(128, 32)
    rng = np.random.default_rng(seed)
    img[:] = CREAM
    S.rect(img, 0, 0, 128, 7, ink)
    S.rect(img, 0, 27, 128, 32, ink)
    for x in (22, 86):
        S.disc(img, x, 17, 7, ink)
        S.text(img, num, x + 20, 21.5, 11, INK)
    for _ in range(4):
        x = rng.random() * 128
        S.seg(img, x, 6, x + rng.normal(0, 1), 7 + rng.random() * 12, 2.2, ink)
    S.grime(img, rng, .1, 3)
    return uv


TIN_LABEL = {"red": tin_label(PAL["red"], "21", 71), "blue": tin_label(PAL["blue"], "07", 72),
             "black": tin_label(PAL["black"], "48", 73), "yellow": tin_label(PAL["yellow"], "15", 74)}
ATM = AT.material(rough=.8)


# ---------------------------------------------------------------- builders

def sheet_stack(md, M, w, d, h, top_uv, edge_uv, skip=("-z",)):
    """Stack of loose sheets: edges striped on all sides, printed top."""
    uvs = {"+z": top_uv, "-y": edge_uv, "+y": edge_uv, "+x": edge_uv, "-x": edge_uv}
    md.p(ATM).box((0, 0, h / 2), (w, d, h), M=M, skip=skip, uvs=uvs)


def package(md, M, w, d, h, wrap, twine=False, skip=("-z",), tx=.0):
    md.p(wrap, .25).box((0, 0, h / 2), (w, d, h), M=M, skip=skip)
    if twine:
        md.p(TWINE).box((tx, 0, h / 2), (.006, d + .004, h + .004), M=M, skip=("-z", "-x", "+x"))
        md.p(TWINE).box((0, .02, h / 2), (w + .004, .006, h + .004), M=M, skip=("-z", "-y", "+y"))


def roll(md, M, r, L, kind, front_cap=True, back_cap=False):
    """Paper roll along local Z (rot it to lay it down); caps show the wound end."""
    md.p(ROLL_MAT[kind], .12).cyl((0, 0, 0), r, L, 12, M=M, top=False, bottom=False)
    if front_cap:
        md.p(ATM).disc((0, 0, L / 2 + .0002), r, 12, M=M, uv=ROLL_END[kind])
    if back_cap:
        md.p(ATM).disc((0, 0, -L / 2 - .0002), r, 12, M=M, uv=ROLL_END[kind], flip=True)


# ---------------------------------------------------------------- modules

def ream_stack():
    md = kit.module("ream_stack", "종이 연 더미", ["shelf", "counter"], (.30, .20, .21), 800)
    for i, (wrap, band, dx, dy, rz, bx) in enumerate(((KRAFT, "red", 0, -.002, 1.0, -.07),
                                                       (WHITE, "blue", .004, .003, -2.0, .05),
                                                       (KRAFT, "green", -.005, -.004, 2.2, -.03),
                                                       (WHITE, "yellow", .003, .002, -1.2, .08))):
        M = T((dx, dy, i * .05), (0, 0, R(rz)))
        md.p(wrap, .25).box((0, 0, .025), (.297, .21, .05), M=M, skip=("-z",) if i else ())
        md.p(BAND[band]).box((bx, 0, .025), (.045, .2125, .0515), M=M, skip=("-z", "-x", "+x"))
        md.p(ATM).quad((bx + (.085 if bx < 0 else -.085), -.1056, .025), .064, .024, "-y", M=M, uv=LABEL[i])
        if i == 1:   # torn wrapper corner: sheet edges show through
            md.p(ATM).quad((.115, -.1054, .025), .06, .046, "-y", M=M, uv=EDGE["white"])
    return md.finish()


def roll_bundle():
    md = kit.module("roll_bundle", "종이 두루마리 묶음", ["back", "shelf"], (.20, .34, .16), 800)
    rng = S.rnd("graphic roll_bundle")
    sp = .064
    centres = [(0, 0)] + [(sp * math.cos(R(60 * k)), sp * .86 * math.sin(R(60 * k))) for k in range(6)]
    kinds = ["white", "kraft", "blue", "white", "kraft", "salmon", "white"]
    outer = []
    for (x, y), kind in zip(centres, kinds):
        r = rng.uniform(.027, .031)
        h = rng.uniform(.27, .322)
        tilt = (R(rng.uniform(-2, 2)), R(rng.uniform(-2, 2)), rng.random() * 6.3)
        M = T((x, y, 0), tilt) @ T((0, 0, h / 2))
        roll(md, M, r, h, kind)
        if (x, y) != (0, 0):
            outer.append((x, y, r))
    for z in (.085, .215):
        pts = []
        for x, y, r in sorted(outer, key=lambda c: math.atan2(c[1], c[0])):
            a = math.atan2(y, x)
            for da in (-.55, .55):
                pts.append((x + math.cos(a + da) * (r + .002), y + math.sin(a + da) * (r + .002), z))
        md.p(TWINE).tube(pts, .0018, sides=4, closed=True)
    x, y, r = outer[1]
    a = math.atan2(y, x)
    md.p(TWINE).lump((x + math.cos(a) * (r + .004), y + math.sin(a) * (r + .004), .215), (.012, .012, .012),
                     rng, sub=1, jitter=.2, flatten=-1)
    return md.finish()


def ink_tins():
    md = kit.module("ink_tins", "잉크 깡통", ["shelf", "counter"], (.24, .10, .12), 800)
    r, h = .028, .084

    def tin(M, lid, bottom=False):
        md.p(TIN, .1).cyl((0, 0, h / 2), r, h, 16, M=M, top=False, bottom=bottom)
        md.p(ATM).cyl((0, 0, h * .48), r + .0006, h * .6, 16, M=M, top=False, bottom=False, side_uv=TIN_LABEL[lid])
        md.p(LID[lid], .05).cyl((0, 0, h + .0035), r + .0012, .007, 16, M=M, bottom=False)

    tin(T((-.088, -.022, 0), (0, 0, R(30))), "red")
    tin(T((-.029, .024, 0), (0, 0, R(-70))), "blue")
    tin(T((.030, -.018, 0), (0, 0, R(160))), "black")
    tin(T((.089, .026, 0), (0, 0, R(95))), "yellow")
    return md.finish()


def folder_lean():
    md = kit.module("folder_lean", "화첩·판지", ["back"], (.30, .32, .06), 800)
    th = R(-6)
    y = .0
    boards = ((CLOTH, .30, .298, .02, 0.0), (WHITE, .26, .27, .004, -.02), (KRAFT, .21, .205, .003, .045))
    for k, (mat, w, h, t, x) in enumerate(boards):
        M = T((x, y, 0), (th, 0, 0))
        md.p(mat, .3).box((0, -t / 2, h / 2), (w, t, h), M=M)
        if k == 0:   # portfolio: ribbon ties on the open edge, carry-handle loop on top
            for z in (.12, .165):
                md.p(RIBBON).box((w / 2 + .008, -t / 2, z), (.022, .004, .006), M=M, rot=(0, R(8), 0))
            md.p(RIBBON).tube([(-.045, -t / 2, h - .012), (-.035, -t / 2, h + .022), (.035, -t / 2, h + .022),
                               (.045, -t / 2, h - .012)], .004, sides=4, M=M)
        y -= t / math.cos(th)
    return md.finish()


def print_pile():
    md = kit.module("print_pile", "인쇄물 묶음", ["shelf", "counter"], (.30, .10, .22), 800)
    z = 0.0
    spec = ((.29, .21, .026, 1.5, 0, 0, 0, "mixed"), (.27, .19, .024, -5, .008, -.004, 1, "white"),
            (.26, .185, .022, 7, -.01, .004, 2, "mixed2"), (.24, .17, .02, -2.5, .012, -.006, 3, "cream"))
    for i, (w, d, h, rz, dx, dy, pk, ek) in enumerate(spec):
        M = T((dx, dy, z), (0, 0, R(rz)))
        sheet_stack(md, M, w, d, h, PRINT[pk], EDGE[ek], skip=("-z",))
        if i == 2:
            md.p(KRAFT, .1).box((.05, 0, h / 2), (.035, d + .003, h + .003), M=M, skip=("-z", "-x", "+x"))
        z += h
    for (x, y, zz, rz, col, w, d) in ((.02, -.01, .026, 16, "red", .22, .15), (-.02, .008, .05, -13, "yellow", .21, .15),
                                       (.015, .004, .072, 19, "blue", .2, .14)):
        md.p(SHEET[col]).box((x, y, zz + .0006), (w, d, .0012), rot=(0, 0, R(rz)), skip=("-z",))
    md.p(ATM).quad((-.01, .01, z + .0006), .2, .14, "+z", rot=(0, 0, R(-9)), uv=PRINT[0])
    md.p(ATM).quad((.03, -.01, z + .0012), .17, .12, "+z", rot=(0, 0, R(14)), uv=PRINT[2])
    return md.finish()


def top_paper():
    md = kit.module("top_paper", "종이 꾸러미 더미", ["top"], (.60, .55, .30), 1500)
    rng = S.rnd("graphic top_paper")
    z = 0.0
    for i, (w, d, h, rz, dx, wrap) in enumerate(((.58, .27, .07, 0, 0, KRAFT), (.56, .26, .065, 1.4, .008, WHITE),
                                                  (.55, .26, .06, -1.1, -.006, KRAFT))):
        M = T((dx, 0, z), (0, 0, R(rz)))
        package(md, M, w, d, h, wrap, twine=(i != 1), skip=("-z",) if i else (), tx=.12 if i == 0 else -.15)
        if i == 1:
            md.p(ATM).quad((-.16, -d / 2 - .0004, h / 2), .064, .024, "-y", M=M, uv=LABEL[4])
            md.p(ATM).quad((.17, -d / 2 - .0004, h / 2), .09, .05, "-y", M=M, uv=EDGE["mixed2"])
        z += h
    kinds = ["white", "kraft", "white", "blue", "kraft", "white", "salmon", "kraft", "white", "yellow", "kraft",
             "white", "mint", "kraft", "white", "white", "kraft", "salmon"]
    rows, dd = (6, 5, 4, 3), .082
    k = 0
    for j, n in enumerate(rows):
        for i in range(n):
            x = (i - (n - 1) / 2) * dd
            zz = z + dd / 2 + j * dd * math.sin(R(60))
            r = dd / 2 - rng.uniform(0, .004)
            L = rng.uniform(.235, .265)
            M = T((x + rng.uniform(-.003, .003), rng.uniform(-.008, .008), zz - (dd / 2 - r)), (R(90), 0, 0))
            roll(md, M, r, L, kinds[k % len(kinds)])
            k += 1
    return md.finish()


def floor_paper():
    md = kit.module("floor_paper", "종이 팔레트 더미", ["floor"], (.60, .50, .45), 2500)
    W, D = .60, .45
    for y in (-.185, 0, .185):
        md.p(PALLET, .4).box((0, y, .008), (W, .08, .016), skip=("-z",))
    for x in (-.27, 0, .27):
        md.p(PALLET, .4).box((x, 0, .05), (.05, D, .068), skip=("-z", "+z"))
    for y in (-.19, -.095, 0, .095, .19):
        md.p(PALLET, .4).box((0, y, .092), (W, .07, .016))
    z = .10
    stack = ((.56, .42, .075, .8, 0, WHITE, False), (.555, .415, .07, -.6, .004, None, False),
             (.55, .41, .07, -1.0, -.005, KRAFT, True), (.54, .40, .065, 1.5, .006, WHITE, False))
    for i, (w, d, h, rz, dx, wrap, tw) in enumerate(stack):
        M = T((dx, 0, z), (0, 0, R(rz)))
        if wrap is None:
            sheet_stack(md, M, w, d, h, EDGE["white"], EDGE["white"], skip=("-z", "+z"))
        else:
            package(md, M, w, d, h, wrap, twine=tw, tx=.1)
        if i == 3:
            md.p(ATM).quad((.16, -d / 2 - .0004, h / 2), .064, .024, "-y", M=M, uv=LABEL[5])
        z += h
    top_z = z
    for (x, rz, wrap) in ((-.135, 3, KRAFT), (.14, -2, KRAFT)):
        M = T((x, -.02, z), (0, 0, R(rz)))
        package(md, M, .26, .19, .05, wrap, twine=True)
    for x in (-.16, .16):   # plastic strapping over the whole load
        hz = top_z - .10
        md.p(STRAP).box((x, -.2115, .10 + hz / 2), (.016, .002, hz), skip=("+y", "-z"))
        md.p(STRAP).box((x, .2115, .10 + hz / 2), (.016, .002, hz), skip=("-y", "-z"))
        md.p(STRAP).box((x, 0, top_z + .001), (.016, .425, .002), skip=("-z",))
    return md.finish()


for fn in (ream_stack, roll_bundle, ink_tins, folder_lean, print_pile, top_paper, floor_paper):
    fn()
kit.export(S.sheet_arg())
