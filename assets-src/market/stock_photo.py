"""Gleora market — PHOTO shop background stock kit (stock_photo).

Bulk, low-poly shelf filler for the photo studio / used-camera shop: film cartons, capped lenses,
albums, empty frames, camera boxes, a top-shelf pile and a floor crate. See STOCK.md.

Run headless:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_photo.py [-- shots=<dir>]

Output: src/assets/market/stock_photo.glb + .json, assets-src/market/blend/stock_photo.blend,
assets-src/market/previews/stock_photo.png. No brands or words: printed faces carry only numbers.
"""
import sys, math, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m
import stock_common_pcw as sc
from stock_common_pcw import PI, rad

m.reset()
K = sc.Kit("photo")
A = sc.Atlas("stock photo atlas", 512, seed=21)

INK = (.035, .033, .03)
WHITE = (.84, .83, .79)
CREAM = (.86, .82, .70)
CHROME = (.74, .74, .72)

# ---------------------------------------------------------------- atlas: printed faces
# camera boxes: (upper colour, lower colour, stripe, number)
CAMBOX = [
    (WHITE, (.05, .05, .05), (.66, .14, .10), "35"),
    ((.07, .07, .07), (.60, .60, .58), (.82, .62, .16), "50"),
    ((.82, .78, .66), (.15, .29, .22), (.78, .66, .36), "28"),
]
CF, CS, CL = [], [], []
for up, lo, st, num in CAMBOX:
    r = A.region(96, 80).fill(up)
    r.rect(0, .62, 1, 1, lo).rect(0, .60, 1, .645, st)
    # generic camera pictogram (body, hump, lens) + number
    r.rect(.31, .36, .63, .56, lo).rect(.40, .31, .52, .37, lo).circle(.47, .46, 6, up).circle(.47, .46, 3.5, lo)
    r.text(num, .78, .81, 2, up)
    CF.append(r)
    s = A.region(80, 80).fill(up)
    s.rect(0, .62, 1, 1, lo).rect(0, .60, 1, .645, st).text(num, .5, .81, 1, up).rect(.12, .44, .5, .48, lo)
    CS.append(s)
    CL.append(A.region(48, 24).fill(up))

# film cartons: (body, band, extra stripe, number, number colour)
FILM = [
    ((.80, .60, .14), (.06, .05, .04), None, "135", (.92, .88, .78)),
    ((.14, .40, .30), (.88, .86, .80), None, "120", (.10, .30, .22)),
    ((.20, .30, .52), (.86, .44, .14), None, "36", (.95, .92, .85)),
    ((.62, .16, .12), (.88, .82, .68), None, "24", (.50, .12, .10)),
    ((.84, .82, .76), (.10, .10, .10), (.78, .24, .12), "400", (.85, .83, .78)),
]
FE, FS = [], []
for body, band, extra, num, nc in FILM:
    e = A.region(48, 30).fill(body).rect(0, .33, 1, .67, band).text(num, .5, .5, 1, nc)
    if extra:
        e.rect(0, .72, 1, .80, extra)
    FE.append(e)
    s = A.region(96, 30).fill(body).rect(.62, 0, .76, 1, band).rect(0, .84, 1, .92, band).text(num, .3, .45, 1, band)
    if extra:
        s.rect(.78, 0, .82, 1, extra)
    FS.append(s)

# album covers (cloth / leatherette), spines with gilt rules, page blocks
ALB = [((.38, .085, .07), "cloth"), ((.10, .24, .16), "cloth"), ((.09, .12, .22), "leather"),
       ((.48, .31, .17), "leather"), ((.05, .05, .05), "leather")]
COV, SPN = [], []
for col, fin in ALB:
    c = A.region(64, 56).fill(col, fin)
    c.border(4, 1, tuple(x * .6 for x in col), fin)
    COV.append(c)
    SPN.append(A.region(96, 14).fill(col, fin).rect(.10, 0, .125, 1, (.72, .54, .24), "gilt").rect(.875, 0, .9, 1, (.72, .54, .24), "gilt"))
PAGES = A.region(64, 24).fill(CREAM, "card").hlines(9, (.58, .54, .44), seed=1, jitter=.03)
PAGES_DK = A.region(64, 24).fill((.07, .07, .065), "card").hlines(8, (.20, .19, .17), seed=2, jitter=.03)

# frame mouldings + mat boards
def moulding(col, fin, line):
    """Frame stock: base finish + two dark beads running along u (the bar length)."""
    r = A.region(48, 40).fill(col, fin)
    for y0 in (.22, .62):
        r.rect(0, y0, 1, y0 + .07, line, fin)
    return r


GILT = moulding((.80, .60, .27), "gilt", (.30, .20, .08))
LACQ = moulding((.04, .04, .04), "gloss", (.12, .11, .10))
DARKW = moulding((.30, .14, .07), "wood", (.13, .06, .03))
OAK = moulding((.60, .43, .24), "wood", (.36, .24, .12))
MAT_CR = A.region(32, 32).fill((.86, .83, .73), "print")
MAT_WH = A.region(32, 32).fill((.90, .90, .88), "print")
# lenses
KNURL = A.region(64, 16).fill((.03, .03, .03), "rubber").vlines(21, (.10, .10, .095), width=1, finish="rubber")
CAP = A.region(48, 48).fill((.035, .035, .033), "plastic").ring(.5, .5, 17, 18.5, (.10, .10, .095)).ring(.5, .5, 21.5, 24, (.07, .07, .065))
CHR = A.region(32, 32).fill(CHROME, "metal")
# bag, reflector, tape, label
CANVAS = A.region(64, 64).fill((.33, .32, .21), "cloth").border(3, 1, (.46, .44, .32), "cloth")
WEBB = A.region(32, 16).fill((.05, .05, .05), "cloth")
SILVER = A.region(64, 64).fill((.82, .82, .80), "crinkle")
GOLD = A.region(64, 64).fill((.82, .60, .28), "crinkle")
RIM = A.region(32, 16).fill((.04, .04, .04), "cloth")
TAPE = A.region(64, 16).fill((.66, .50, .28), "plastic")
LABEL = A.region(64, 40).fill((.88, .87, .82)).hlines(4, (.30, .30, .30), .45, .9, seed=3).text("12", .2, .22, 1, INK)
print("ATLAS USE", round(A.usage(), 3))

ATL = A.material(normal=.5)
CARD = sc.spbr("stock photo card", "pcw_kraft", (.56, .43, .29), seed=31, size=256, normal=.4)
WOOD = sc.spbr("stock photo wood", "wood", (.55, .40, .24), seed=32, size=256, normal=.5)
BLACK = sc.spbr("stock photo black", "black_plastic", (.04, .038, .036), seed=33, size=256, normal=.3)


# ---------------------------------------------------------------- shared pieces

def film_box(b, c, s, yaw, d):
    e, f = FE[d], FS[d]
    b.box(ATL, c, s, (0, 0, yaw), uv={"ny": e, "py": e, "px": f, "nx": f, "pz": f.rot(1), "nz": f.rot(1)})


def camera_box(b, c, w, d, h, k, yaw, lid=True):
    with b.at(c, (0, 0, yaw)):
        b.box(ATL, (0, 0, h / 2), (w, d, h), uv={"ny": CF[k], "py": CF[k], "px": CS[k], "nx": CS[k], "*": CL[k]},
              skip=("pz", "nz") if lid else ("nz",))
        if lid:
            lh = min(.034, h * .28)
            b.box(ATL, (0, 0, h - lh / 2 + .0015), (w + .004, d + .004, lh), uv=CL[k], skip=("nz",))


def kraft_box(b, c, w, d, h, yaw, label=True, tape=True):
    with b.at(c, (0, 0, yaw)):
        b.box(CARD, (0, 0, h / 2), (w, d, h), uv=.45, skip=("nz",))
        if tape:
            t = .05
            b.quad(ATL, [(-w / 2 - .001, -t / 2, h + .0008), (w / 2 + .001, -t / 2, h + .0008),
                         (w / 2 + .001, t / 2, h + .0008), (-w / 2 - .001, t / 2, h + .0008)], TAPE)
            for sx in (-1, 1):   # tape runs down the two ends
                x = sx * (w / 2 + .0008)
                pts = [(x, -t / 2, h - .06), (x, t / 2, h - .06), (x, t / 2, h + .0008), (x, -t / 2, h + .0008)]
                b.quad(ATL, pts if sx > 0 else pts[::-1][1:] + pts[::-1][:1], TAPE.rot(1))
        if label:
            y = -d / 2 - .0008
            b.quad(ATL, [(-w * .38, y, h * .35), (-w * .38 + .10, y, h * .35), (-w * .38 + .10, y, h * .35 + .062), (-w * .38, y, h * .35 + .062)], LABEL)


# ---------------------------------------------------------------- modules

def film_box_stack(b):
    rng = random.Random(5)
    j = lambda a: (rng.random() - .5) * a
    seq = [0, 1, 2, 3, 0, 4, 2, 1, 3]
    n = 0
    for x in (-.066, 0, .066):                                  # layer 1: 120-size cartons, end-on
        film_box(b, (x, j(.008), .018), (.064, .090, .036), rad(j(5)), seq[n]); n += 1
    for x in (-.052, .008, .068):                               # layer 2: shifted half a step
        film_box(b, (x, j(.010), .036 + .020), (.058, .088, .040), rad(j(8)), seq[n]); n += 1
    for x, y in ((-.046, -.010), (.047, .012)):                 # layer 3: crosswise
        film_box(b, (x, y, .076 + .019), (.064, .090, .038), PI / 2 + rad(j(7)), seq[n]); n += 1


def lens_row(b):
    def lens(x, y, h, r, silver=False):
        prof = [(r * .93, 0), (r * .93, .012), (r, .017), (r, h * .45), (r, h * .72), (r, h * .78), (r * 1.015, h), (0, h)]
        mats = [BLACK, ATL, ATL if silver else BLACK, ATL, ATL, BLACK, ATL]
        uvs = [.1, CHR, CHR if silver else .1, KNURL, CHR, .1, CAP]
        b.lathe(prof, mats, (x, y, 0), n=12, uv=uvs, phase=x * 40)
    lens(-.096, -.018, .098, .030)
    lens(-.032, .018, .074, .029, silver=True)
    lens(.032, -.016, .090, .031)
    lens(.096, .018, .066, .0285)


def album_stack(b):
    def album(c, yaw, L, W, T, k, dark):
        ct = .0035
        with b.at(c, (0, 0, yaw)):
            b.box(ATL, (0, 0, ct / 2), (L, W, ct), uv=COV[k], skip=("nz",))
            b.box(ATL, (0, 0, T - ct / 2), (L, W, ct), uv=COV[k])
            b.box(ATL, (0, -W / 2 + ct / 2, T / 2), (L, ct, T), uv={"ny": SPN[k], "*": COV[k]})
            pw = W - ct - .005
            b.box(ATL, (0, -W / 2 + ct + pw / 2, T / 2), (L - .008, pw, T - 2 * ct), uv=PAGES_DK if dark else PAGES, skip=("pz", "nz"))
    album((0, 0, 0), 0, .29, .23, .032, 0, False)
    album((.008, .004, .032), PI + rad(5), .27, .22, .030, 1, True)
    album((-.010, -.006, .062), rad(-4), .28, .215, .029, 2, False)
    album((.012, .008, .091), rad(9), .24, .19, .026, 3, True)


def frame_lean(b):
    def frame(x, y, w, h, mw, md, lean, fin, mat_r):
        with b.at((x, y, 0), (-lean, 0, 0)):        # pivot = bottom back edge, top falls toward the wall
            b.box(ATL, (0, -md / 2, mw / 2), (w, md, mw), uv=fin, skip=("nz",))
            b.box(ATL, (0, -md / 2, h - mw / 2), (w, md, mw), uv=fin)
            for sx in (-1, 1):
                b.box(ATL, (sx * (w / 2 - mw / 2), -md / 2, h / 2), (mw, md, h - 2 * mw), uv=fin.rot(1), skip=("pz", "nz"))
            b.box(ATL, (0, -md * .4, h / 2), (w - 2 * mw + .006, .004, h - 2 * mw + .006), uv=mat_r, skip=("pz", "nz", "nx", "px"))
    frame(.0, .0, .28, .30, .036, .022, rad(9), GILT, MAT_CR)
    frame(-.026, -.026, .23, .25, .028, .020, rad(10), DARKW, MAT_WH)
    frame(.046, -.050, .19, .21, .024, .018, rad(11), LACQ, MAT_CR)
    frame(-.062, -.072, .15, .12, .020, .016, rad(12), OAK, MAT_WH)


def camera_box_tall(b):
    camera_box(b, (0, 0, 0), .21, .15, .12, 0, 0)
    camera_box(b, (.006, -.003, .1215), .19, .14, .10, 1, rad(4))
    camera_box(b, (-.008, .002, .2230), .16, .12, .085, 2, rad(-7))


def top_boxes(b):
    kraft_box(b, (-.015, 0, 0), .46, .27, .26, 0)
    camera_box(b, (-.045, .008, .2608), .36, .24, .18, 0, rad(5), lid=False)
    # soft camera bag
    with b.at((-.05, .0, .4408), (0, 0, rad(-4))):
        b.box(ATL, (0, 0, .065), (.26, .14, .13), uv=CANVAS, taper=(.95, .86), skip=("nz",))
        b.box(ATL, (0, .002, .136), (.255, .126, .012), uv=CANVAS, taper=(.96, .9))
        b.box(ATL, (0, -.066, .105), (.24, .012, .062), uv=CANVAS)
        b.box(ATL, (.142, 0, .05), (.026, .09, .08), uv=CANVAS, taper=(.8, .9), skip=("nz",))
        b.sweep(ATL, [(-.128, 0, .03), (-.132, 0, .11), (-.10, -.01, .146), (0, -.024, .15), (.10, -.01, .146), (.132, 0, .11), (.128, 0, .03)],
                .006, sides=4, uv=WEBB)
        b.box(ATL, (0, -.073, .09), (.03, .004, .02), uv=CHR)
    # folded tripod leaning on the pile
    with b.at((.236, -.01, 0), (0, rad(-6), 0)):
        for i in range(3):
            a = 2 * PI * i / 3 + .4
            ox, oy = .013 * math.cos(a), .013 * math.sin(a)
            b.cyl(BLACK, (ox, oy, .43), .0085, .44, n=12, uv=.08, caps=(False, False))
            b.cyl(ATL, (ox, oy, .12), .0065, .22, n=12, uv=CHR, caps=(False, False))
            b.cyl(BLACK, (ox, oy, .012), .0095, .024, n=12, uv=.08, caps=(False, True))
        b.box(BLACK, (0, 0, .672), (.05, .05, .034), uv=.08)
        b.cyl(BLACK, (.0, -.06, .66), .006, .12, axis="Y", rot=(rad(-25), 0, 0), n=12, uv=.08)


def floor_crate(b):
    W, D, H = .44, .40, .30
    t, p = .012, .034
    b.box(WOOD, (0, 0, .006), (W - 2 * t, D - 2 * t, .012), uv=.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(WOOD, (sx * (W / 2 - t - p / 2), sy * (D / 2 - t - p / 2), H / 2), (p, p, H), uv=.5, skip=("nz",))
    for z in (.048, .148, .248):
        for sy in (-1, 1):
            b.box(WOOD, (0, sy * (D / 2 - t / 2), z), (W, t, .074), uv=.5)
        for sx in (-1, 1):
            b.box(WOOD, (sx * (W / 2 - t / 2), 0, z), (t, D - 2 * t, .074), uv=.5)
    # contents seen through the slat gaps
    kraft_box(b, (-.03, .07, .012), .30, .18, .25, 0, label=False, tape=False)
    camera_box(b, (.035, -.08, .012), .25, .14, .2, 2, rad(3), lid=False)
    # boxes stacked on the crate
    kraft_box(b, (-.01, .0, H), .40, .34, .20, rad(3))
    camera_box(b, (-.03, .01, H + .2008), .30, .24, .16, 1, rad(-6))
    # round collapsible reflector leaning on the side
    beta = rad(-12)
    r = .215
    b.cyl(ATL, (.272, .0, r * math.cos(beta) + .006), r, .008, axis="X", rot=(0, beta, 0), n=16, uv=RIM, top=SILVER, bot=GOLD)


K.module("film_box_stack", "필름 상자 더미", ["shelf", "back"], film_box_stack, 300)
K.module("lens_row", "렌즈 줄", ["shelf", "counter"], lens_row, 800)
K.module("album_stack", "사진 앨범 더미", ["shelf", "counter"], album_stack, 300)
K.module("frame_lean", "빈 액자 묶음", ["back", "shelf"], frame_lean, 300)
K.module("camera_box_tall", "카메라 상자 더미", ["back", "shelf"], camera_box_tall, 300)
K.module("top_boxes", "상자 더미", ["top"], top_boxes, 1500)
K.module("floor_crate", "나무 궤짝 더미", ["floor"], floor_crate, 2500)
K.export()
