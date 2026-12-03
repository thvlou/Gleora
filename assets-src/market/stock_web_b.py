"""WEB 이미지 레퍼런스 재고 키트 (stock_web_b, IMAGE_ASSETS.md).

레퍼런스: ref_prototype/design/asset-refs/web/prop-reference-sheet.png 칸 5~12.
  5 세워 둔 소프트웨어 상자 (추상 색면만)      → STOCK.web.software_cartons  back, shelf      tint: 남색 상자 2개
  6 쌓은 투명 CD 케이스                     → STOCK.web.jewel_case_stack  shelf, counter   tint: 트레이
  7 은색 정전기 봉투에 든 확장 카드 줄         → STOCK.web.card_bags         back, shelf      tint: 봉투
  8 낡은 마우스 패드 더미                    → STOCK.web.mouse_pads        shelf, counter   tint: 맨 위 패드 천
  9 짧은 걸이에 건 회색 케이블 고리 (받침 틀째) → STOCK.web.cable_rail        back, shelf      tint: 케이블 피복
 10 메모리 모듈이 꽂힌 얕은 정리 트레이        → STOCK.web.ram_tray          shelf, counter   tint: 트레이
 11 부채꼴로 세운 플로피 디스크               → STOCK.web.floppy_fan        back, shelf      tint: 남색 디스크 2장
 12 베이지 마우스가 담긴 살 있는 상자          → STOCK.web.mouse_crate       shelf, counter   tint: 상자

실행:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_web_b.py [-- norender nopreview]
텍스처 세트 3개: 색 아틀라스(512×256), 회색 아틀라스(512×256, ' tint' 재질이 공유), 살 뚫린 회색 아틀라스(256×128, 알파).
글자·숫자·상표 없음 (상자 그림은 색면·줄무늬뿐, 라벨·셔터는 비움).
"""
import sys, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import market_core as m  # noqa: E402
import codeweb_c_common as cc  # noqa: E402
from codeweb_c_common import PI, RAD, MB  # noqa: E402

KIT, PRE = "stock_web_b", "stock web b "
K = "STOCK.web"
cc.setup()
rng = np.random.default_rng(9)
INK = (.03, .03, .03)
SILVER = (.70, .70, .68)
GOLD = (.72, .56, .22)

# ---------------------------------------------------------------- colour atlas
A = cc.Atlas(PRE + "atlas", 512, 256, bg=(.5, .5, .5), rough=.6)
CART2 = A.region(96, 192).fill((.15, .27, .24), .75)              # teal carton: cream lower field, diagonal split
CART2.poly([(0, .52), (1, .34), (1, 1), (0, 1)], (.56, .53, .44))
CART2.poly([(0, .50), (1, .32), (1, .35), (0, .53)], (.22, .36, .33))
CART2.noise(.14, 4, 31, grime=.25)
for x0, y0, x1, y1 in ((0, 0, 1, .012), (0, .988, 1, 1), (0, 0, .02, 1), (.98, 0, 1, 1)):
    CART2.rect(x0, y0, x1, y1, (.66, .64, .56))
CART2S = A.region(32, 96).fill((.15, .27, .24), .75).noise(.14, 4, 32, grime=.25)
CART2S.rect(0, 0, .06, 1, (.66, .64, .56)).rect(.94, 0, 1, 1, (.66, .64, .56))
CARD = A.region(192, 112).fill((.10, .27, .14), .45)              # expansion card (no silk-screen text)
r_ = np.random.default_rng(33)
for i in range(22):
    if r_.random() < .5:
        y = r_.random() * 112
        CARD.rect(r_.random() * 80, y, 90 + r_.random() * 100, y + 1.2, (.16, .40, .20), frac=False)
    else:
        x = r_.random() * 192
        CARD.rect(x, r_.random() * 40, x + 1.2, 50 + r_.random() * 60, (.16, .40, .20), frac=False)
for x, y, s in ((40, 22, 30), (88, 26, 26), (132, 20, 34), (60, 62, 22), (110, 64, 20)):
    CARD.rect(x, y, x + s, y + s, INK, .35, frac=False)
    CARD.rect(x - 2, y + 2, x, y + s - 2, SILVER, frac=False)
    CARD.rect(x + s, y + 2, x + s + 2, y + s - 2, SILVER, frac=False)
for i in range(10):
    CARD.rect(150 + (i % 5) * 7, 62 + (i // 5) * 12, 154 + (i % 5) * 7, 70 + (i // 5) * 12, (.70, .62, .42), frac=False)
for i in range(26):
    CARD.rect(34 + i * 4.6, 100, 37 + i * 4.6, 112, GOLD, .3, frac=False)
CARD.rect(0, 100, 30, 112, (.5, .5, .5), frac=False)
CARD.noise(.15, 4, 34)
RAM = A.region(192, 40).fill((.10, .28, .14), .45)                # memory module
for i in range(8):
    RAM.rect(8 + i * 22.5, 6, 26 + i * 22.5, 26, INK, .35, frac=False)
    RAM.rect(8 + i * 22.5, 4, 26 + i * 22.5, 6, SILVER, frac=False)
RAM.rect(0, 32, 192, 40, GOLD, .3, frac=False)
for i in range(48):
    RAM.rect(i * 4, 32, i * 4 + 1, 40, (.45, .34, .12), frac=False)
RAM.disc(4, 16, 2.5, (.03, .03, .03), frac=False).disc(188, 16, 2.5, (.03, .03, .03), frac=False)
SHUT = A.region(48, 32).fill((.62, .60, .55), .35)                # blank metal shutter with its window
SHUT.rect(.56, .12, .80, .88, (.05, .05, .06))
SHUT.noise(.2, 5, 35, grime=.2)
DARKR = A.region(16, 16).fill((.05, .05, .05), .7)
CHROME = A.region(16, 16).fill((.66, .66, .64), .3)
ATL = A.material(normal=.3)

# ---------------------------------------------------------------- grey atlas (lightness only; shared by tints)
G = cc.Atlas(PRE + "grey atlas", 512, 256, bg=(.85, .85, .85), rough=.5)
GRAIN = G.region(128, 128).fill((.88, .88, .88), .5).noise(.14, 5, 71, grime=.22)
FABRIC = G.region(128, 128).fill((.80, .80, .80), .9)
i_ = np.arange(128)
wv = (np.sin(i_[None, :] * 1.5) * np.sin(i_[:, None] * 1.5)) * .5 + .5
FABRIC.img[...] *= (.86 + .14 * wv)[..., None]
FABRIC.hgt[...] += wv * .4
FABRIC.noise(.22, 5, 72, grime=.3)
FABRIC.specks(120, [(.98, .98, .98), (.6, .6, .6)], .5, 1.3, seed=73)
CRINK = G.region(128, 128).fill((.86, .86, .86), .25)
c1 = cc.fbm(128, 5, np.random.default_rng(76), 5)
c2 = 1 - cc._sm(np.abs(cc.fbm(128, 7, np.random.default_rng(77), 4) - .5), 0, .05)
CRINK.img[...] *= (.70 + .4 * c1 + .10 * c2)[..., None]
CRINK.hgt[...] += c1 * .8 + c2 * .5
TRAYR = G.region(112, 112).fill((.86, .86, .86), .3)              # jewel-case tray: hub ring and teeth
TRAYR.ring(56, 56, 46, 48, (.62, .62, .62), frac=False).ring(56, 56, 12, 16, (.55, .55, .55), frac=False)
for k in range(12):
    a = k * PI / 6
    TRAYR.disc(56 + math.cos(a) * 9, 56 + math.sin(a) * 9, 1.6, (.5, .5, .5), frac=False)
TRAYR.disc(56, 56, 6, (.70, .70, .70), frac=False)
CART1 = G.region(80, 128).fill((.60, .60, .60), .75)              # carton print as lightness: big arc field
CART1.disc(-8, 150, 112, (1.0, 1.0, 1.0), frac=False)
CART1.ring(-8, 150, 112, 116, (.80, .80, .80), frac=False)
CART3 = G.region(64, 128).fill((.60, .60, .60), .75)              # carton print: three diagonal stripes
for k in range(3):
    y0 = .58 + k * .11
    CART3.poly([(0, y0 + .22), (1, y0), (1, y0 + .05), (0, y0 + .27)], (1.0, 1.0, 1.0))
for c_ in (CART1, CART3):
    c_.noise(.16, 4, 78, grime=.25)
    for x0, y0, x1, y1 in ((0, 0, 1, .015), (0, .985, 1, 1), (0, 0, .03, 1), (.97, 0, 1, 1)):
        c_.rect(x0, y0, x1, y1, (1.0, 1.0, 1.0))
CARTP = G.region(32, 64).fill((.60, .60, .60), .75).noise(.16, 4, 79, grime=.25)
CARTP.rect(0, 0, .08, 1, (1, 1, 1)).rect(.92, 0, 1, 1, (1, 1, 1))
METAL = G.region(64, 64).fill((.84, .84, .84), .4).noise(.3, 6, 80, grime=.4)
FLOP = G.region(96, 100).fill((.86, .86, .86), .55)               # floppy shell: recess lines, corner notches
FLOP.rect(.04, .50, .96, .51, (.62, .62, .62)).rect(.10, .0, .11, .36, (.62, .62, .62)).rect(.86, .0, .87, .36, (.62, .62, .62))
FLOP.rect(.03, .90, .09, .96, (.3, .3, .3)).rect(.91, .90, .97, .96, (.3, .3, .3))
FLOP.noise(.16, 5, 81, grime=.25)
for k in range(14):
    x, y = rng.random() * 96, rng.random() * 100
    FLOP.line(x, y, x + rng.random() * 30 - 15, y + rng.random() * 30 - 15, .8, (.98, .98, .98), frac=False)

# cut-out grey atlas (alpha MASK): slatted crate walls
C = cc.Atlas(PRE + "cutout", 256, 128, bg=(.85, .85, .85), rough=.55)
SLATS = C.region(192, 96).fill((.86, .86, .86), .55).noise(.2, 5, 82, grime=.3)
for k in range(12):
    SLATS.rect(8 + k * 15.2, 22, 16 + k * 15.2, 54, alpha=0.0, frac=False)
    SLATS.rect(8 + k * 15.2, 60, 16 + k * 15.2, 82, alpha=0.0, frac=False)
SOLID = C.region(32, 32).fill((.86, .86, .86), .55).noise(.2, 5, 83, grime=.3)


def gmat(label, factor, metallic=0.0, blend=None, tint=True):
    name = f"{PRE}{label}" + (" tint" if tint else "")
    return cc.tex_mat(name, G.img, G.rough, G.hgt, .4, metallic, factor=factor, blend=blend, tag=PRE + "grey atlas")


# factors are as-seen (sRGB) colours; tex_mat stores them linear
# (the studio render lifts mid-tones ~1.7x, so these sit a little under the sheet colours)
CARTON_T = gmat("carton", (.20, .24, .41))
TRAY_T = gmat("tray", (.66, .70, .70), blend=.22)
EDGE = gmat("case edge", (.74, .80, .80), blend=.38, tint=False)
BAG_T = gmat("bag", (.56, .56, .56), metallic=.35, blend=.48)
PAD_T = gmat("pad", (.17, .20, .33))
PADG = gmat("pad grey", (.45, .46, .47), tint=False)
PADB = gmat("pad blue", (.30, .40, .50), tint=False)
FOAM = gmat("pad foam", (.60, .57, .47), tint=False)
CABLE_T = gmat("cable", (.55, .55, .52))
RAILM = gmat("rail steel", (.46, .43, .37), metallic=.4, tint=False)
RTRAY_T = gmat("organizer", (.42, .48, .42), blend=.45)
DISK_T = gmat("disk", (.15, .18, .31))
DISKS = [gmat("disk grey", (.42, .43, .43), tint=False), gmat("disk pink", (.55, .40, .42), tint=False),
         gmat("disk sage", (.40, .45, .40), tint=False), gmat("disk blue", (.33, .42, .56), tint=False)]
MOUSE = gmat("mouse beige", (.64, .60, .50), tint=False)
MCABLE = gmat("mouse cable", (.52, .50, .43), tint=False)
CRATE_T = cc.tex_mat(PRE + "crate tint", C.img, C.rough, C.hgt, .4, 0.0, factor=(.23, .33, .37), mask=C.alpha)
CASE = cc.flat(PRE + "case clear", (.55, .64, .64), 0, .05, alpha=.06)
CONB = cc.flat(PRE + "plug beige", (.55, .51, .42), 0, .5)
CONP = cc.flat(PRE + "plug purple", (.36, .26, .42), 0, .5)
CONV = cc.flat(PRE + "plug blue", (.10, .18, .45), 0, .5)
CHR = cc.flat(PRE + "plug metal", (.62, .62, .60), 1.0, .3)


def root(v):
    return m.empty(f"{K}.{v}")


# ---------------------------------------------------------------- 5 software cartons

def software_cartons():
    r = root("software_cartons")
    b = MB()
    with b.at((-.066, .022, .1075), (0, 0, RAD(4))):
        b.box(CARTON_T, (0, 0, 0), (.105, .05, .215), uv={"ny": CART1, "py": CART1, "*": CARTP})
    with b.at((.014, -.03, .0925), (0, 0, RAD(-5))):
        b.box(ATL, (0, 0, 0), (.078, .045, .185), uv={"ny": CART2, "py": CART2, "*": CART2S})
    with b.at((.090, -.038, .0825), (0, 0, RAD(7))):
        b.box(CARTON_T, (0, 0, 0), (.068, .045, .165), uv={"ny": CART3, "py": CART3, "*": CARTP})
    b.build("cartons", r)
    return r


# ---------------------------------------------------------------- 6 CD jewel cases

def jewel_case_stack():
    r = root("jewel_case_stack")
    b = MB()
    off = [(0, 0, 0), (.003, -.002, 2), (-.002, .003, -3), (.004, .001, 1), (-.003, -.003, -2), (.002, .004, 5)]
    for i, (dx, dy, yaw) in enumerate(off):
        z = i * .0106
        with b.at((dx, dy, z), (0, 0, RAD(yaw))):
            b.box(TRAY_T, (.006, 0, .0032), (.126, .119, .003), uv={"pz": TRAYR, "*": GRAIN})
            b.box(EDGE, (-.064, 0, .0051), (.012, .124, .0098), uv=GRAIN, skip=("nz",))
            for sy in (-1, 1):                                    # crisp case edges (front / back rims)
                b.box(EDGE, (.006, sy * .0618, .0051), (.128, .0014, .0098), uv=GRAIN, skip=("nz", "px", "nx"))
            b.box(EDGE, (.0703, 0, .0051), (.0014, .125, .0098), uv=GRAIN, skip=("nz", "py", "ny"))
            b.box(CASE, (0, 0, .0051), (.142, .125, .0102), uv=.1)
    b.build("cases", r)
    return r


# ---------------------------------------------------------------- 7 expansion cards in antistatic bags

def card_bags():
    r = root("card_bags")
    b = MB()
    for i in range(4):
        tilt = RAD(-9 - i * 1.5)
        with b.at((-.036 + i * .024, .036 - i * .024, 0), (tilt, 0, RAD(-3 + i * 2))):
            with b.at((0, 0, .066)):
                b.box(ATL, (.012, 0, -.012), (.128, .003, .078), uv={"ny": CARD, "py": CARD, "*": DARKR})
                b.box(ATL, (-.058, 0, -.004), (.004, .012, .096), uv=CHROME)
                b.box(BAG_T, (0, 0, 0), (.172, .011, .13), uv=CRINK, taper=(1.0, .35))
                b.box(BAG_T, (0, 0, .059), (.172, .004, .012), uv=CRINK)
    b.build("bags", r)
    return r


# ---------------------------------------------------------------- 8 mouse pads

def mouse_pads():
    r = root("mouse_pads")
    b = MB()
    out = cc.rrect(.19, .155, .026, 3)
    for (x, y, z, yaw, tilt, top) in ((.0, .0275, 0, 14, 0, PADB), (.026, .0, .0042, -9, 0, PADG),
                                      (-.024, -.0275, .0086, 6, 2.0, PAD_T)):
        with b.at((x, y, z), (RAD(tilt), 0, RAD(yaw))):
            b.prism({"cap": top, "side": FOAM, "bot": FOAM}, out, 0, .004, uv=GRAIN, cap_uv=FABRIC)
    b.build("pads", r)
    return r


# ---------------------------------------------------------------- 9 cable loops on a short rail

def cable_rail():
    r = root("cable_rail")
    b = MB()
    Wr, Hr = .28, .225
    b.box(RAILM, (0, .014, .004), (Wr - .02, .06, .008), uv=METAL)
    for sx in (-1, 1):
        b.box(RAILM, (sx * (Wr / 2 - .012), .024, Hr / 2), (.007, .007, Hr), uv=METAL, skip=("nz",))
    b.box(RAILM, (0, .024, Hr - .009), (Wr, .005, .018), uv=METAL)
    plugs = [(CONB, "box"), (CONP, "din"), (CONV, "box")]
    for k in range(3):
        x = -.09 + k * .09
        z0 = Hr - .009
        b.sweep(RAILM, [(x, .024, z0 + .008), (x, .012, z0 + .006), (x, .008, z0 - .016), (x, .014, z0 - .028)],
                .0022, 4, uv=METAL)
        cz = z0 - .028 - .052 + .008
        for rx, rz, dy, dx, n in ((.028, .055, .007, 0, 12), (.024, .050, .0, .004, 12), (.020, .046, .008, -.003, 12)):
            pts = [(x + dx + math.sin(2 * PI * i / n) * rx, .010 + dy, cz + math.cos(2 * PI * i / n) * rz) for i in range(n + 1)]
            b.sweep(CABLE_T, pts, .0036, 3, uv=GRAIN, caps=False)
        b.box(CABLE_T, (x - .024, .012, cz - .01), (.012, .016, .006), uv=GRAIN)
        px = x - .016 + k * .006
        b.sweep(CABLE_T, [(px, .010, cz - .04), (px - .004, .008, cz - .068), (px - .004, .008, cz - .082)], .0034, 4,
                uv=GRAIN)
        mat, kind = plugs[k]
        zc = cz - .094
        if kind == "box":
            b.box(mat, (px - .004, .008, zc), (.034, .013, .024), uv=.05, taper=(.7, 1.0))
            b.box(CHR, (px - .004, .008, zc - .016), (.026, .008, .008), uv=.05)
        else:
            b.cyl(mat, (px - .004, .008, zc + .002), .0062, .026, "Z", 8, uv=.05)
            b.cyl(CHR, (px - .004, .008, zc - .015), .0045, .008, "Z", 8, uv=.05)
    b.build("cables", r)
    return r


# ---------------------------------------------------------------- 10 RAM organizer tray

def ram_tray():
    r = root("ram_tray")
    b = MB()
    W, D, H, t = .22, .19, .034, .003
    with b.at((0, 0, 0), (0, 0, RAD(-6))):
        for i in range(7):
            y = -.066 + i * .023
            with b.at((0, y, .0045), (RAD(-38), 0, 0)):
                b.box(ATL, (0, 0, .015), (.134, .0025, .030), uv={"ny": RAM, "py": RAM, "*": DARKR})
        b.box(RTRAY_T, (0, 0, t / 2), (W, D, t), uv=GRAIN)
        for sy in (-1, 1):
            b.box(RTRAY_T, (0, sy * (D / 2 - t / 2), H / 2), (W, t, H), uv=GRAIN, skip=("nz",))
        for sx in (-1, 1):
            b.box(RTRAY_T, (sx * (W / 2 - t / 2), 0, H / 2), (t, D - 2 * t, H), uv=GRAIN, skip=("nz", "py", "ny"))
            b.box(RTRAY_T, (sx * .074, 0, .011), (.002, D - 2 * t, .018), uv=GRAIN, skip=("nz", "py", "ny"))
        b.box(RTRAY_T, (0, -D / 2 - .003, .008), (.05, .006, .004), uv=GRAIN)
    b.build("tray", r)
    return r


# ---------------------------------------------------------------- 11 fanned floppy disks

def floppy_fan():
    r = root("floppy_fan")
    b = MB()
    W, H, T = .090, .094, .0033
    mats = [DISKS[3], DISK_T, DISKS[2], DISKS[1], DISKS[0], DISK_T]
    for i in range(6):
        roll = RAD(-17 + i * 4.2)
        x = -.060 + i * .023
        y = .032 - i * .013
        lift = W / 2 * abs(math.sin(roll))
        with b.at((x, y, lift), (RAD(-13), 0, 0)):
            with b.at((0, 0, 0), (0, roll, 0)):
                b.box(mats[i], (0, 0, H / 2), (W, T, H), uv={"ny": FLOP, "py": FLOP, "*": GRAIN})
                b.fquad(ATL, (.006, -T / 2 - .0004, H - .0165), .050, .031, "-Y", SHUT)
    b.build("floppies", r)
    return r


# ---------------------------------------------------------------- 12 slatted crate of mice

def mouse_crate():
    r = root("mouse_crate")
    b = MB()
    W, D, H = .25, .215, .105
    with b.at((0, 0, 0), (0, 0, RAD(-6))):
        for sy, f in ((-1, "-Y"), (1, "Y")):
            b.fquad(CRATE_T, (0, sy * D / 2, H / 2), W, H, f, SLATS)
        for sx, f in ((-1, "-X"), (1, "X")):
            b.fquad(CRATE_T, (sx * W / 2, 0, H / 2), D, H, f, SLATS)
        b.fquad(CRATE_T, (0, 0, .002), W, D, "Z", SOLID)
        for sy in (-1, 1):
            b.box(CRATE_T, (0, sy * D / 2, H - .006), (W + .012, .012, .012), uv=SOLID)
        for sx in (-1, 1):
            b.box(CRATE_T, (sx * W / 2, 0, H - .006), (.012, D - .012, .012), uv=SOLID, skip=("py", "ny"))
            for sy in (-1, 1):
                b.box(CRATE_T, (sx * W / 2, sy * D / 2, H / 2 - .006), (.012, .012, H - .012), uv=SOLID, skip=("pz", "nz"))
        mice = [(-.058, .044, .058, 35, 14, -8), (.036, .052, .066, -20, -10, 6), (.066, -.022, .056, 70, 12, 10),
                (-.010, -.036, .070, 10, -16, -6), (-.070, -.044, .050, -50, 8, 14)]
        for x, y, z, yaw, tx, ty in mice:
            with b.at((x, y, z), (RAD(tx), RAD(ty), RAD(yaw)), (1.0, 1.72, 1.0)):
                b.lathe(MOUSE, [(.028, 0), (.0305, .008), (.0285, .018), (.022, .027), (.012, .0325), (0, .034)],
                        (0, 0, 0), "Z", 10, uv=GRAIN, caps=(True, False))
                b.box(ATL, (0, .017, .0318), (.0012, .022, .002), uv=DARKR, skip=("nz",))
        cab = [[(-.058, .08, .06), (-.03, .09, .085), (.02, .07, .07), (.06, .02, .08), (.03, -.05, .06), (-.03, -.08, .05)],
               [(.04, .09, .07), (.09, .05, .09), (.10, -.02, .07), (.05, -.08, .075), (-.02, -.06, .09), (-.07, 0, .06)],
               [(.066, .02, .06), (.02, .03, .095), (-.04, .01, .085), (-.10, .03, .07), (-.09, .07, .05)]]
        for pts in cab:
            b.sweep(MCABLE, pts, .0026, 4, uv=GRAIN)
    b.build("crate", r)
    return r


SPECS = [
    ("software_cartons", software_cartons, "prop", "소프트웨어 상자 줄", ["back", "shelf"], [], 5),
    ("jewel_case_stack", jewel_case_stack, "prop", "투명 CD 케이스 더미", ["shelf", "counter"], [], 6),
    ("card_bags", card_bags, "prop", "정전기 봉투 확장 카드", ["back", "shelf"], [], 7),
    ("mouse_pads", mouse_pads, "prop", "마우스 패드 더미", ["shelf", "counter"], [], 8),
    ("cable_rail", cable_rail, "prop", "케이블 고리 걸이", ["back", "shelf"], [], 9, {"large": True}),
    ("ram_tray", ram_tray, "prop", "메모리 모듈 트레이", ["shelf", "counter"], [], 10),
    ("floppy_fan", floppy_fan, "prop", "플로피 디스크 부채", ["back", "shelf"], [], 11),
    ("mouse_crate", mouse_crate, "prop", "마우스 상자", ["shelf", "counter"], [], 12),
]
DIRS = {f"{K}.software_cartons": (.32, -1.0, .28), f"{K}.jewel_case_stack": (.35, -1.0, .5),
        f"{K}.card_bags": (.3, -1.0, .32), f"{K}.mouse_pads": (.2, -1.0, .8), f"{K}.cable_rail": (.05, -1.0, .12),
        f"{K}.ram_tray": (.28, -1.0, .7), f"{K}.floppy_fan": (.2, -1.0, .35), f"{K}.mouse_crate": (.3, -1.0, .62)}

cc.run(KIT, K, PRE, SPECS, "web", stock=True, dirs=DIRS,
       meta={"shop": "WEB", "supplement_of": "stock_web", "source": "IMAGE_ASSETS.md"})
print("STOCK_WEB_B_DONE", flush=True)
