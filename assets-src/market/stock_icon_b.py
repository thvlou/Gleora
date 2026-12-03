"""ICON image-reference stock (stock_icon_b) — reference sheet cells 5-12, bulk goods for the sign workshop.

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_icon_b.py               # build + export + previews + ref renders
    ... -- dev chain_coil s_hook_rail                              # quick look, no export

Cells (design/asset-refs/icon/prop-reference-sheet.png):
 5 acrylic_sheets       three leaning translucent acrylic sheets      (sheet tint x3)
 6 reflective_rolls     two rolls of prismatic sheeting, tails out    (sheeting tint x2)
 7 rivet_boxes          two shallow open cartons of rivets
 8 bracket_bundle       tied bundle of perforated galvanised angles
 9 chain_coil           coil of mildly rusty chain
10 enamel_plate_stack   three overlapping blank enamel plates         (enamel tint x3)
11 lettering_brush_jar  lettering brushes in a plain glazed jar       (glaze tint)
12 s_hook_rail          five S-hooks on a short rail, on its own small stand (freestanding)
Opaque parts share one atlas; ` tint` materials = colour factor x light-grey detail image. No writing anywhere.
"""
import sys, math
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402
import stock_common_mci as S  # noqa: E402
import ci_c_common as ci  # noqa: E402

KIT = "stock_icon_b"
SHOP = "icon"
TAU = math.tau
PI = math.pi
P = "stock icon b "
smooth = m._smooth
RNG = ci.RNG

SPEC = {
    "acrylic_sheets": (.28, .23, .12), "reflective_rolls": (.32, .09, .22), "rivet_boxes": (.25, .07, .21),
    "bracket_bundle": (.17, .13, .08), "chain_coil": (.25, .05, .21), "enamel_plate_stack": (.25, .012, .20),
    "lettering_brush_jar": (.18, .28, .11), "s_hook_rail": (.31, .20, .09),
}
RED, BLUE, YELLOW, WHITE = (.72, .15, .13), (.13, .22, .54), (.90, .70, .14), (.90, .88, .82)


# ---------------------------------------------------------------- atlas cells

def card_cell(seed, col=(.78, .72, .60), w=128, h=64):
    rng = RNG(seed)
    cv = S.cell(w, h, col, .88, 0, seed, var=.1, grime=.3, scratches=8)
    cv.paint(smooth(c.noise(h, w, 4, rng, 4), .55, .75), (.55, .45, .30), opacity=.45)
    ci.splatter(cv, rng, [(.40, .32, .22), (.52, .42, .28)], 40, .5, 1.6, opacity=.7, rough=.9, h=0)
    cv.paint(c.edge_mask(h, w, 6), (.45, .36, .24), opacity=.5)
    return cv


def rivet_pile(seed, n=128):
    rng = RNG(seed)
    cv = c.Canvas(n, n, bg=(.42, .42, .41), rough=.5, metal=.6)
    for _ in range(280):
        x, y = rng.uniform(0, n), rng.uniform(0, n)
        a = rng.uniform(0, TAU)
        L = rng.uniform(8, 16)
        g = rng.uniform(.62, .90)
        cv.paint(cv.capsule((x, y), (x + math.cos(a) * L, y + math.sin(a) * L), 1.5), (g * .8, g * .8, g * .8), h=.4, rough=.35,
                 metal=.9)
        cv.paint(cv.circle((x, y), rng.uniform(3.0, 4.2)), (g, g, g * .98), h=.9, rough=.3, metal=.9)
        cv.paint(cv.circle((x - 1, y - 1), 1.2), (.95, .95, .95), opacity=.7)
    return cv


def galv_cell(seed, w=128, h=32, holes=6):
    rng = RNG(seed)
    alb, rough, hh = m.PRESETS["galvanized"](128, rng, (.62, .64, .64))
    cv = c.Canvas(w, h, metal=.75)
    cv.rgb, cv.rough, cv.hgt = alb[:h, :w], rough[:h, :w], hh[:h, :w]
    for k in range(holes):
        x = w * (k + .5) / holes
        cv.paint(cv.circle((x, h / 2), h * .16), (.05, .05, .05), h=-1, rough=.9, metal=0)
        cv.paint(cv.ring((x, h / 2), h * .19, 1.5), (.40, .40, .40), opacity=.5)
    cv.grime(rng, .2, 3)
    return cv


def rust_cell(seed, n=64):
    alb, rough, hh = m.PRESETS["rust_iron"](n, RNG(seed), (.20, .19, .18))
    cv = c.Canvas(n, n, metal=.5)
    cv.rgb, cv.rough, cv.hgt = alb * .80 + .09, rough, hh
    cv.metal = np.where(alb[..., 0] - alb[..., 2] > .12, .1, .7)
    return cv


def twine_cell(seed, w=64, h=16):
    rng = RNG(seed)
    cv = c.Canvas(w, h, bg=(.66, .54, .36), rough=.95)
    tw = np.sin((cv.X * .9 + cv.Y * 1.8)) * .5 + .5
    cv.rgb = cv.rgb * (.75 + .3 * tw)[..., None] * (.9 + .15 * c.noise(h, w, 8, rng, 2))[..., None]
    cv.hgt = tw
    return cv


def glaze_detail(name, n=256, seed=9):
    """Grey value map for the tintable cream jar glaze: drips, pooled glaze, brown specks, crazing."""
    rng = RNG(seed)
    cv = c.Canvas(n, n, bg=(.96, .96, .96))
    cv.rgb = cv.rgb * (.92 + .08 * c.noise(n, n, 4, rng, 4))[..., None]
    drip = smooth(c.noise(n, n, 3, rng, 4, sx=7, sy=.35), .58, .75)
    cv.paint(drip, (.78, .78, .78), opacity=.7)
    ci.splatter(cv, rng, [(.50, .50, .50), (.62, .62, .62)], 45, .8, 3, drip=.4)
    cr = m._cracks(n, rng, 9, .006)
    cv.rgb = cv.rgb * (1 - .12 * cr[..., None])
    cv.rgb = cv.rgb * (1 - .2 * smooth(c.noise(n, n, 3, rng, 4), .55, .85))[..., None]
    return c.save_img(name, np.clip(cv.rgb.mean(-1), 0, 1))


def materials():
    M = {}
    A = S.Atlas(P + "atlas", 512, 512, bg=(.5, .5, .5))
    A.put("card", card_cell(701))
    A.put("card_in", card_cell(702, (.64, .57, .44)))
    A.put("rivets", rivet_pile(703))
    A.put("rust", rust_cell(704))
    A.put("rust2", rust_cell(705))
    A.newrow()
    A.put("galv", galv_cell(706))
    A.put("galv2", galv_cell(707))
    A.put("galv_plain", galv_cell(708, 128, 32, 0))
    A.put("twine", twine_cell(709))
    A.put("twine2", twine_cell(710))
    A.newrow()
    solids = {"core": ((.60, .48, .33), .85, 0), "dark": ((.07, .06, .055), .9, 0), "steel": ((.66, .66, .64), .35, .9),
              "rivet": ((.74, .74, .72), .3, .9), "bristle_d": ((.20, .16, .13), .8, 0), "bristle_l": ((.74, .62, .42), .85, 0),
              "bristle_s": ((.42, .32, .24), .8, 0), "h_red": ((.60, .14, .11), .45, 0), "h_yellow": ((.84, .62, .16), .45, 0),
              "h_wood": ((.66, .50, .32), .55, 0), "h_black": ((.10, .09, .09), .4, 0), "wood": ((.52, .40, .26), .7, 0)}
    for i, (k, (col, ro, me)) in enumerate(solids.items()):
        A.put(k, S.cell(32, 32, col, ro, me, 720 + i, var=.05, grime=.05))
    M["A"] = A
    M["atlas"] = A.material(normal=.5)
    ds = ci.detail_scratch("stock_icon_b_detail_scratch", 256, 731)
    dh = ci.detail_hex("stock_icon_b_detail_hex", 256, 18, 732)
    de = ci.detail_enamel("stock_icon_b_detail_enamel", 256, 733)
    dg = glaze_detail("stock_icon_b_detail_glaze", 256, 734)
    for k, col in (("red", RED), ("blue", BLUE), ("yellow", YELLOW)):
        M["acr_" + k] = c.tint(P + f"acrylic {k} tint", ci.lin(col), .12, detail=ds, alpha=.82)
    M["sheet_silver"] = c.tint(P + "sheeting silver tint", ci.lin((.78, .79, .78)), .30, metal=.55, detail=dh)
    M["sheet_yellow"] = c.tint(P + "sheeting yellow tint", ci.lin((.86, .68, .14)), .32, metal=.30, detail=dh)
    for k, col in (("red", RED), ("blue", BLUE), ("white", WHITE)):
        M["en_" + k] = c.tint(P + f"enamel {k} tint", ci.lin(col), .22, detail=de)
    M["glaze"] = c.tint(P + "jar glaze tint", ci.lin((.88, .84, .72)), .28, detail=dg)
    return M


def loop_yz(x, w, h, z0, rr=.006, y0=0.0):
    pts = []
    for (cy, cz, a0) in ((w / 2 - rr, z0 + rr, -90), (w / 2 - rr, z0 + h - rr, 0), (-w / 2 + rr, z0 + h - rr, 90),
                         (-w / 2 + rr, z0 + rr, 180)):
        for k in range(3):
            a = math.radians(a0 + 45 * k)
            pts.append((x, y0 + cy + rr * math.cos(a), cz + rr * math.sin(a)))
    pts.append(pts[0])
    return pts


# ---------------------------------------------------------------- 5 acrylic sheets

def acrylic_sheets(M):
    r = m.empty("STOCK.icon.acrylic_sheets")
    A, mat = M["A"], M["atlas"]
    s, t = .215, .004
    for nm, x, y, tilt, rz in (("yellow", .030, .034, -.10, .05), ("blue", .002, .004, -.15, -.02), ("red", -.028, -.026, -.19, .03)):
        zc = s / 2 * math.cos(tilt) + t / 2 * abs(math.sin(tilt))
        yc = y + s / 2 * math.sin(-tilt)
        S.box("sheet " + nm, (s, t, s), M["acr_" + nm], r, M=S.xf((x, yc, zc), (tilt, 0, rz)), rect=(0, 0, 1, 1), skip=())
    S.box("rest block", (.19, .028, .075), mat, r, loc=(.02, .086, .0375), rect=A.dot("wood"))
    return r, {"label": "색 아크릴판 묶음", "display": ["back", "shelf", "counter"]}


# ---------------------------------------------------------------- 6 reflective rolls

def roll(r, name, M, tint, Mx, L, R, ri, tail):
    """Roll along local Z (placed by Mx); tail = length of the unrolled sheet lying toward local -Y at the floor."""
    A, mat = M["A"], M["atlas"]
    h = L / 2
    S.lathe(name, [(R, -h), (R, h)], tint, r, (0, 0, 3, 2), Mx, segs=14)
    for s in (-1, 1):
        prof = [(R, h), (ri, h + .0005)] if s > 0 else [(ri, -h - .0005), (R, -h)]
        S.lathe(name + " end", prof, mat, r, A.dot("core"), Mx, segs=14)
    S.lathe(name + " bore", [(ri, h + .0005), (ri, -h - .0005)], mat, r, A.dot("dark"), Mx, segs=14)
    if tail:
        # roll local: X = up after placement (see callers), tail leaves at the bottom tangent toward local -Y
        pts = [(-R, 0), (-R - .0005, -R * .5), (-R + .001, -R * 1.0), (-R + .0005, -tail * .6), (-R + .003, -tail)]
        verts, faces, fuvs = [], [], []
        for i, (x, y) in enumerate(pts):
            verts += [(x, y, -h), (x, y, h)]
        for i in range(len(pts) - 1):
            k = 2 * i
            faces.append((k, k + 2, k + 3, k + 1))
            v0, v1 = i / (len(pts) - 1) * 2, (i + 1) / (len(pts) - 1) * 2
            fuvs.append([(0, v0), (0, v1), (3, v1), (3, v0)])
        S.mk(name + " tail", verts, faces, fuvs, tint, r, Mx, smooth_faces=True)


def reflective_rolls(M):
    r = m.empty("STOCK.icon.reflective_rolls")
    # lathe axis Z -> lay along world X: rotate +90deg about Y (local X -> world -Z, so local -X side is the top...)
    lay = S.xf((0, 0, 0), (0, -PI / 2, 0))        # local Z -> world -X, local X -> world Z (up)
    roll(r, "silver", M, M["sheet_silver"], S.xf((-.030, .050, .046), (0, 0, -.22)) @ lay, .215, .045, .020, .09)
    roll(r, "yellow", M, M["sheet_yellow"], S.xf((.060, -.030, .034), (0, 0, .50)) @ lay, .150, .033, .016, .065)
    return r, {"label": "반사 시트 두루마리", "display": ["shelf", "counter"]}


# ---------------------------------------------------------------- 7 rivet boxes

def rivet(r, name, M, Mx):
    A, mat = M["A"], M["atlas"]
    S.cyl(name + " head", .0046, .0026, mat, r, Mx, 6, side=A.dot("rivet"), top=A.dot("rivet"))
    S.cyl(name + " shank", .0017, .015, mat, r, Mx, 4, side=A.dot("steel"), z0=-.015)


def open_box(r, name, M, loc, BW, BD, BH, n_riv, seed, t=.004):
    A, mat = M["A"], M["atlas"]
    x, y = loc
    rng = RNG(seed)
    for nm, sz, lc in (("front", (BW - 2 * t, t, BH), (0, -BD / 2 + t / 2)), ("back", (BW - 2 * t, t, BH), (0, BD / 2 - t / 2)),
                       ("left", (t, BD, BH), (-BW / 2 + t / 2, 0)), ("right", (t, BD, BH), (BW / 2 - t / 2, 0))):
        S.box(f"{name} {nm}", sz, mat, r, loc=(x + lc[0], y + lc[1], BH / 2), rect=A.uv("card"), skip=("bottom",))
    zf = BH - .014
    S.quad(name + " fill", [(x - BW / 2 + t, y - BD / 2 + t, zf), (x + BW / 2 - t, y - BD / 2 + t, zf),
                            (x + BW / 2 - t, y + BD / 2 - t, zf), (x - BW / 2 + t, y + BD / 2 - t, zf)], mat, r, A.uv("rivets", 1))
    for k in range(n_riv):
        px = x + rng.uniform(-BW / 2 + .02, BW / 2 - .02)
        py = y + rng.uniform(-BD / 2 + .02, BD / 2 - .02)
        rivet(r, f"{name} rivet{k}", M, S.xf((px, py, zf + rng.uniform(.004, .009)),
                                              (PI / 2 + rng.uniform(-.5, .5), rng.uniform(-.4, .4), rng.uniform(0, TAU))))


def rivet_boxes(M):
    r = m.empty("STOCK.icon.rivet_boxes")
    open_box(r, "big", M, (-.035, .040), .170, .120, .070, 15, 71)
    open_box(r, "small", M, (.060, -.058), .115, .082, .046, 9, 72)
    return r, {"label": "리벳 상자", "display": ["shelf", "counter"]}


# ---------------------------------------------------------------- 8 bracket bundle

def bracket_bundle(M):
    r = m.empty("STOCK.icon.bracket_bundle")
    A, mat = M["A"], M["atlas"]
    La, Lb, wd, t = .135, .100, .030, .0032
    L_ = [(0, 0), (La, 0), (La, t), (t, t), (t, Lb), (0, Lb)]
    n = 6
    for j, (y, dx) in enumerate(((-.0165, 0.0), (.0165, .016))):
        for k in range(n):
            o = k * .0044
            S.plate(f"bracket{j}{k}", L_, wd, mat, r, A.dot("steel"), side=A.uv("galv" if (k + j) % 2 else "galv2", 1),
                    M=S.xf((dx + o, y, o), (0, 0, .012 * ((k * 3 + j) % 3 - 1))))
    top = n * .0044
    for x in (.075, .082):
        S.sweep("twine", loop_yz(x, 2 * wd + .008, top + .004, -.0005, rr=.004), .0021, mat, r, A.uv("twine", 1), sides=3)
    S.sweep("twine tail", [(.078, -.012, top + .004), (.070, -.022, top + .010), (.062, -.030, top + .003)], .0018, mat, r,
            A.uv("twine2", 1), sides=3)
    return r, {"label": "아연 꺾쇠 묶음", "display": ["shelf", "back", "counter"]}


# ---------------------------------------------------------------- 9 chain coil

def chain_coil(M):
    r = m.empty("STOCK.icon.chain_coil")
    A, mat = M["A"], M["atlas"]
    LL, LW, wr = .046, .030, .0048
    a, b = LL / 2 - wr, LW / 2 - wr
    e = a - b                                   # stadium: straights of half-length e, round ends of radius b
    ring = [(e + b, 0, 0), (e + b * .5, b * .87, 0), (-e - b * .5, b * .87, 0), (-e - b, 0, 0), (-e - b * .5, -b * .87, 0),
            (e + b * .5, -b * .87, 0), (e + b, 0, 0)]
    ring = [ring[0], (e + b * .87, b * .5, 0), ring[1], ring[2], (-e - b * .87, b * .5, 0), ring[3], (-e - b * .87, -b * .5, 0),
            ring[4], ring[5], (e + b * .87, -b * .5, 0), ring[0]]
    pitch = LL - 4 * wr + .002
    rng = RNG(91)
    # coil centre line: ~2 turns, radius shrinking, later turns resting on the earlier ones
    pos, s_acc, th = [], 0.0, 0.0
    k = 0
    while th < TAU * 2.4 and k < 24:
        turn = th / TAU
        rad = .094 - .024 * turn + .005 * math.sin(3 * th)
        x, y = rad * 1.12 * math.cos(th), rad * .96 * math.sin(th)
        z = .012 * max(0.0, turn - .9) + (.008 if turn > 1.0 else 0)
        tang = math.atan2(.96 * math.cos(th), -1.12 * math.sin(th))
        pos.append((x, y, z, tang))
        th += pitch / rad
        k += 1
    for i, (x, y, z, tang) in enumerate(pos):
        flat = i % 2 == 0
        roll_ = (0 if flat else PI / 2) + rng.uniform(-.25, .25)
        zc = z + (wr if flat else LW / 2) + rng.uniform(0, .002)
        Mx = S.xf((x, y, zc), (0, 0, tang + rng.uniform(-.08, .08))) @ S.xf((0, 0, 0), (roll_, 0, 0))
        S.sweep(f"link{i}", ring, wr, mat, r, A.uv("rust" if i % 3 else "rust2", 1), sides=3, M=Mx)
    return r, {"label": "녹슨 쇠사슬 타래", "display": ["counter", "floor"]}


# ---------------------------------------------------------------- 10 enamel plates

def enamel_plate_stack(M):
    r = m.empty("STOCK.icon.enamel_plate_stack")
    A, mat = M["A"], M["atlas"]
    flat = S.xf((0, 0, 0), (-PI / 2, 0, 0))
    for nm, w, h, x, y, z, rz, tx in (("red", .225, .165, -.012, .020, .0016, -.10, 0.0),
                                      ("blue", .215, .158, .004, .004, .0050, .07, .010),
                                      ("white", .200, .148, .014, -.012, .0086, -.04, .018)):
        Mx = S.xf((x, y, z), (tx, 0, rz))
        S.plate("plate " + nm, S.rounded_rect(w, h, .012, 3), .003, M["en_" + nm], r, (0, 0, 1, 1), side=(.45, .45, .55, .55),
                M=Mx @ flat)
        for sx in (-1, 1):
            for sy in (-1, 1):
                S.cyl(f"hole {nm}", .0042, .0004, mat, r, Mx @ S.xf((sx * (w / 2 - .014), sy * (h / 2 - .014), .0015)), 6,
                      top=A.dot("dark"))
    return r, {"label": "빈 법랑 판 더미", "display": ["shelf", "counter"]}


# ---------------------------------------------------------------- 11 lettering brushes in a jar

def up_brush(r, name, M, base, tilt, L, kind, handle, bristle, w=.012):
    A, mat = M["A"], M["atlas"]
    d = Vector(tilt).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    T = Matrix.Translation(Vector(base)) @ q
    S.cyl(name + " handle", .0050, L, mat, r, T, 6, side=A.dot(handle), r2=.0042)
    if kind == "flat":
        S.box(name + " ferrule", (w, w * .36, .026), mat, r, M=T @ S.xf((0, 0, L + .013)), rect=A.dot("steel"), skip=())
        S.cyl(name + " bristle", w * .55, .040, mat, r, T @ S.xf((0, 0, L + .026)) @ S.xf(scale=(1, .34, 1)), 6,
              side=A.dot(bristle), top=A.dot("bristle_d"), r2=w * .66)
    else:
        S.cyl(name + " ferrule", .0048, .022, mat, r, T @ S.xf((0, 0, L)), 6, side=A.dot("steel"), r2=.0044)
        S.cyl(name + " bristle", .0056, .034, mat, r, T @ S.xf((0, 0, L + .022)), 6, side=A.dot(bristle), r2=.0008)


def lettering_brush_jar(M):
    r = m.empty("STOCK.icon.lettering_brush_jar")
    A, mat = M["A"], M["atlas"]
    prof = [(.044, 0), (.052, .006), (.055, .060), (.054, .100), (.047, .114), (.043, .120), (.047, .124), (.0475, .132),
            (.041, .133)]
    S.lathe("jar", prof, M["glaze"], r, (0, 0, 2, 1), None, segs=16)
    S.cyl("jar inside", .041, .001, mat, r, S.xf((0, 0, .120)), 16, top=A.dot("dark"))
    specs = [((-.020, .004), (-.22, .04, 1), .165, "flat", "h_wood", "bristle_d", .030),
             ((-.008, -.012), (-.10, -.10, 1), .175, "round", "h_red", "bristle_s", 0),
             ((.004, .010), (.02, .10, 1), .195, "flat", "h_yellow", "bristle_l", .024),
             ((.012, -.008), (.10, -.06, 1), .160, "flat", "h_wood", "bristle_d", .018),
             ((.022, .008), (.24, .06, 1), .170, "flat", "h_black", "bristle_s", .034)]
    for k, (xy, tl, L, kind, hd, bm, w) in enumerate(specs):
        up_brush(r, f"brush{k}", M, (xy[0], xy[1], .02), tl, L, kind, hd, bm, w or .012)
    return r, {"label": "글씨 붓 꽂힌 단지", "display": ["back", "shelf", "counter"]}


# ---------------------------------------------------------------- 12 S-hooks on a rail (own small stand)

def s_hook_rail(M):
    r = m.empty("STOCK.icon.s_hook_rail")
    A, mat = M["A"], M["atlas"]
    zr, hx = .182, .142
    for sx in (-1, 1):
        S.box("foot", (.030, .085, .006), mat, r, loc=(sx * hx, 0, .003), rect=A.uv("galv_plain"), skip=("bottom",))
        S.box("upright", (.014, .005, zr + .012), mat, r, loc=(sx * hx, .012, (zr + .012) / 2), rect=A.uv("galv_plain"),
              skip=("bottom",))
        S.box("rail bracket", (.024, .004, .030), mat, r, loc=(sx * (hx - .002), .0045, zr), rect=A.uv("galv_plain"), skip=())
        S.cyl("bracket screw", .0045, .003, mat, r, S.xf((sx * (hx - .002), .0025, zr + .008), (PI / 2, 0, 0)), 6,
              side=A.dot("steel"), top=A.dot("dark"))
        S.cyl("bracket screw", .0045, .003, mat, r, S.xf((sx * (hx - .002), .0025, zr - .008), (PI / 2, 0, 0)), 6,
              side=A.dot("steel"), top=A.dot("dark"))
    S.box("rail", (2 * hx + .004, .005, .016), mat, r, loc=(0, .0005, zr), rect=A.uv("galv_plain"), skip=())
    # S-hook in the YZ plane, hung over the rail top edge
    hook = [(0, .0080, -.006), (0, .0085, .008), (0, .003, .0155), (0, -.0050, .0145), (0, -.0085, .006), (0, -.0085, -.036),
            (0, -.0070, -.066), (0, -.0150, -.090), (0, -.0320, -.100), (0, -.0490, -.088), (0, -.0540, -.066)]
    rng = RNG(121)
    for k in range(5):
        x = -.110 + k * .055 + rng.uniform(-.006, .006)
        Mx = S.xf((x, .0005, zr), (rng.uniform(-.05, .05), 0, rng.uniform(-.35, .35)))
        S.sweep(f"hook{k}", hook, .0038, mat, r, A.uv("galv_plain", 1), sides=4, M=Mx)
    return r, {"label": "S 고리 걸이", "display": ["back", "shelf", "counter"]}


BUILD = [acrylic_sheets, reflective_rolls, rivet_boxes, bracket_bundle, chain_coil, enamel_plate_stack, lettering_brush_jar,
         s_hook_rail]


def main():
    import bpy
    man = S.run(KIT, SHOP, BUILD, SPEC, materials, shots=False)
    if not man:
        return
    roots = [bpy.data.objects[v["node"]] for v in man["variants"]]
    for rt in roots:
        back = ci.isolate(roots, rt.name)
        ci.ref_shot(KIT, rt.name, dist=1.0)
        back()
    for v in man["variants"]:
        print("SUMMARY", v["node"], v["size"], v["tris"], v["display"], flush=True)


if __name__ == "__main__":
    main()
