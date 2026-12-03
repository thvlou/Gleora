"""COLOR image-reference stock (stock_color_b) — reference sheet cells 5-12, bulk goods for the paint shop.

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_color_b.py              # build + export + previews + ref renders
    ... -- dev spray_can_row pigment_sacks                         # quick look, no export

Cells (design/asset-refs/color/prop-reference-sheet.png):
 5 spray_can_row        bare worn cans, bright caps                (caps tint)
 6 roller_cover_bundle  four nap covers tied with twine
 7 pigment_sacks        three tied fabric sacks, muted primaries   (sack cloth tint)
 8 stir_stick_bundles   two tied bundles of flat stir sticks        (wood tint)
 9 tube_box_open        low open carton of blank paint tubes        (caps tint)
10 empty_jars           four empty glass jars
11 brush_cup            assorted brushes in a cream tin cup        (cup tin tint)
12 tester_pot_row       six small paint pots with bright lids       (pot tint)
Opaque parts share one atlas; tintable parts are `stock color b ... tint` materials = colour factor x a light-grey
detail image (value / grain only) so the runtime can recolour them per instance. No writing anywhere.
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

KIT = "stock_color_b"
SHOP = "color"
TAU = math.tau
PI = math.pi
P = "stock color b "
smooth = m._smooth

SPEC = {
    "spray_can_row": (.30, .165, .058), "roller_cover_bundle": (.26, .13, .19), "pigment_sacks": (.30, .25, .15),
    "stir_stick_bundles": (.27, .04, .18), "tube_box_open": (.23, .06, .20), "empty_jars": (.20, .125, .16),
    "brush_cup": (.19, .27, .14), "tester_pot_row": (.30, .05, .046),
}
# reference colours (sRGB)
CAP = {"red": (.74, .16, .12), "yellow": (.92, .74, .12), "blue": (.17, .31, .66), "green": (.14, .50, .26),
       "white": (.90, .88, .82), "orange": (.92, .44, .10), "violet": (.44, .24, .58)}
SACK = {"yellow": (.80, .62, .18), "red": (.66, .24, .19), "blue": (.22, .33, .58)}


# ---------------------------------------------------------------- atlas cells

def can_metal(seed, w=128, h=64):
    rng = RNG(seed)
    alb, rough, hh = m.PRESETS["chrome"](128, rng, (.66, .66, .64))
    cv = c.Canvas(w, h, metal=.85)
    cv.rgb, cv.rough, cv.hgt = alb[:h, :w], np.clip(rough[:h, :w] * 1.6, 0, 1), hh[:h, :w]
    st = c.noise(h, w, 6, rng, 3, sx=6, sy=.3)
    cv.rgb = cv.rgb * (.85 + .2 * st)[..., None]
    ci.splatter(cv, rng, [(.82, .66, .22), (.55, .30, .12), (.70, .55, .30)], 22, .6, 1.8, rough=.6, h=.1)
    rust = smooth(c.noise(h, w, 8, rng, 5), .66, .74)
    cv.paint(rust, (.48, .26, .10), rough=.85, metal=0, opacity=.7)
    cv.paint(cv.rect(0, 0, w, 3), (.45, .45, .44), opacity=.6)
    return cv


def nap_cell(seed, w=128, h=64):
    rng = RNG(seed)
    cv = c.Canvas(w, h, bg=(.86, .80, .67), rough=.97)
    fl = c.noise(h, w, 34, rng, 3)
    curl = smooth(c.noise(h, w, 20, rng, 3), .55, .7)
    cv.rgb = cv.rgb * (.70 + .36 * fl)[..., None] * (1 - .12 * curl)[..., None]
    cv.hgt = fl + .5 * curl
    for k, col in ((0, (.74, .36, .30)), (1, (.42, .46, .64))):
        s = ((cv.X + cv.Y * 1.6) / w * 2 + k * .5) % 1
        band = np.clip(1.5 - np.abs(s - .5) * w / 2 / 1.8, 0, 1) * smooth(c.noise(h, w, 16, rng, 2), .2, .5)
        cv.paint(band, col, opacity=.9)
    cv.grime(rng, .15, 3)
    return cv


def twine_cell(seed, w=64, h=16):
    rng = RNG(seed)
    cv = c.Canvas(w, h, bg=(.66, .54, .36), rough=.95)
    tw = np.sin((cv.X * .9 + cv.Y * 1.8)) * .5 + .5
    cv.rgb = cv.rgb * (.75 + .3 * tw)[..., None] * (.9 + .15 * c.noise(h, w, 8, rng, 2))[..., None]
    cv.hgt = tw
    return cv


def tube_cell(seed, w=128, h=64):
    rng = RNG(seed)
    cv = c.Canvas(w, h, bg=(.86, .86, .84), rough=.45, metal=.55)
    cr = c.noise(h, w, 14, rng, 5)
    folds = np.abs(c.noise(h, w, 9, rng, 3, sx=.4, sy=1.5) - .5)
    cv.rgb = cv.rgb * (.60 + .50 * cr)[..., None] * (1 - .35 * smooth(folds, .0, .06) + .15)[..., None]
    cv.hgt = cr * 1.6 - folds * 2
    ci.splatter(cv, rng, [(.86, .70, .18), (.20, .32, .64), (.74, .18, .12), (.20, .50, .30)], 18, .8, 2.5, rough=.4, h=.2,
                drip=.3)
    cv.grime(rng, .25, 3)
    return cv


def cardboard_cell(seed, col=(.78, .71, .57), w=128, h=64):
    rng = RNG(seed)
    cv = S.cell(w, h, col, .88, 0, seed, var=.1, grime=.3, scratches=8)
    stain = smooth(c.noise(h, w, 4, rng, 4), .55, .75)
    cv.paint(stain, (.55, .45, .30), opacity=.45)
    ci.splatter(cv, rng, [(.40, .32, .22), (.52, .42, .28)], 40, .5, 1.6, opacity=.7, rough=.9, h=0)
    cv.paint(c.edge_mask(h, w, 6), (.45, .36, .24), opacity=.5)
    return cv


def tin_detail(name, n=256, seed=9):
    """Grey value map for the tintable cream brush-cup tin: splatter specks, drips, rust spots, grime."""
    rng = RNG(seed)
    cv = c.Canvas(n, n, bg=(.95, .95, .95))
    cv.rgb = cv.rgb * (.92 + .08 * c.noise(n, n, 5, rng, 4))[..., None]
    ci.splatter(cv, rng, [(.55, .55, .55), (.70, .70, .70), (.40, .40, .40)], 40, 1.2, 5, drip=.5)
    rust = smooth(c.noise(n, n, 10, rng, 5), .66, .72)
    cv.paint(rust, (.35, .35, .35), opacity=.8)
    cv.rgb = cv.rgb * (1 - .25 * smooth(c.noise(n, n, 3, rng, 4), .5, .85))[..., None]
    return c.save_img(name, np.clip(cv.rgb.mean(-1), 0, 1))


RNG = ci.RNG


def materials():
    M = {}
    A = S.Atlas(P + "atlas", 512, 512, bg=(.5, .5, .5))
    A.put("can_metal", can_metal(501))
    A.put("can_metal2", can_metal(502))
    A.put("nap", nap_cell(503))
    A.put("tube", tube_cell(504))
    A.newrow()
    A.put("cardboard", cardboard_cell(505))
    A.put("cardboard_in", cardboard_cell(506, (.66, .58, .44)))
    A.put("twine", twine_cell(507))
    A.put("twine2", twine_cell(508))
    A.newrow()
    solids = {"core": ((.62, .50, .34), .85, 0), "dark": ((.08, .07, .06), .9, 0), "steel": ((.68, .68, .66), .35, .9),
              "brass": ((.66, .52, .28), .35, .9), "bristle_l": ((.70, .58, .40), .85, 0), "bristle_d": ((.28, .20, .13), .8, 0),
              "bristle_s": ((.50, .36, .22), .8, 0), "h_red": ((.62, .16, .12), .45, 0), "h_wood": ((.68, .50, .30), .55, 0),
              "h_blue": ((.22, .34, .56), .45, 0), "h_black": ((.08, .07, .07), .4, 0), "h_brown": ((.38, .22, .13), .5, 0),
              "valve": ((.85, .84, .80), .4, 0), "glass_rim": ((.78, .82, .80), .1, 0), "paint_blue": ((.22, .36, .66), .3, 0),
              "paint_red": ((.72, .18, .12), .3, 0)}
    for i, (k, (col, ro, me)) in enumerate(solids.items()):
        A.put(k, S.cell(32, 32, col, ro, me, 520 + i, var=.05, grime=.05))
    M["A"] = A
    M["atlas"] = A.material(normal=.45)
    M["glass"] = m.flat(P + "jar glass", ci.lin((.70, .76, .74)), 0, .12, alpha=.24)
    dp = ci.detail_plastic("stock_color_b_detail_plastic", 256, 531)
    df = ci.detail_fabric("stock_color_b_detail_fabric", 256, 532)
    dw = ci.detail_wood("stock_color_b_detail_wood", 256, 533)
    dt = tin_detail("stock_color_b_detail_tin", 256, 534)
    for k, col in CAP.items():
        M["cap_" + k] = c.tint(P + f"cap {k} tint", ci.lin(col), .35, detail=dp)
    for k, col in SACK.items():
        M["sack_" + k] = c.tint(P + f"sack {k} tint", ci.lin(col), .92, detail=df)
    M["stick_light"] = c.tint(P + "stick light tint", ci.lin((.82, .68, .48)), .75, detail=dw)
    M["stick_dark"] = c.tint(P + "stick dark tint", ci.lin((.60, .44, .30)), .75, detail=dw)
    M["cup"] = c.tint(P + "cup tin tint", ci.lin((.86, .80, .66)), .55, detail=dt)
    return M


TILE = (0, 0, 1, 1)


# ---------------------------------------------------------------- 5 spray cans

def spray_can_row(M):
    r = m.empty("STOCK.color.spray_can_row")
    A, mat = M["A"], M["atlas"]
    R, H = .0275, .113
    for k, col in enumerate(["red", "yellow", "blue", "green", "white"]):
        x = -.118 + k * .059
        Mx = S.xf((x, .002 * ((k * 7) % 3 - 1), 0), (0, 0, k * 1.7))
        prof = [(R, 0), (R, H), (R * .93, H + .006), (R * .62, H + .011), (.011, H + .013)]
        S.lathe(f"can{k}", prof, mat, r, A.uv("can_metal" if k % 2 else "can_metal2", 1), Mx, segs=12)
        cap = M["cap_" + col]
        S.cyl(f"cap{k}", R + .0008, .045, cap, r, Mx, 12, side=(0, 0, 2, 1), z0=H - .001)
        S.lathe(f"cap{k} dome", [(R + .0008, H + .044), (R * .82, H + .0475), (0, H + .049)], cap, r, (0, 0, 1, 1), Mx,
                segs=12, planar=True)
    return r, {"label": "스프레이 깡통 줄", "display": ["shelf", "back", "counter"]}


# ---------------------------------------------------------------- 6 roller covers

def roller_cover(r, name, M, Mx, L=.23, R=.031, ri=.015):
    A, mat = M["A"], M["atlas"]
    h = L / 2
    S.lathe(name, [(R - .004, -h), (R, -h + .005), (R, h - .005), (R - .004, h)], mat, r, A.uv("nap", 1), Mx, segs=10)
    for s in (-1, 1):
        S.lathe(name + " end", [(R - .004, s * h), (ri, s * h + s * .001)] if s > 0 else [(ri, -h - .001), (R - .004, -h)],
                mat, r, A.dot("core"), Mx, segs=10)
    S.lathe(name + " core", [(ri, h + .001), (ri, -h - .001)], mat, r, A.dot("dark"), Mx, segs=10, smooth=True)


def loop_yz(x, w, h, z0, n=10, rr=.006):
    """Closed rounded-rect loop in the YZ plane at x (bundle wrap)."""
    pts = []
    for (cy, cz, a0) in ((w / 2 - rr, z0 + rr, -90), (w / 2 - rr, z0 + h - rr, 0), (-w / 2 + rr, z0 + h - rr, 90),
                         (-w / 2 + rr, z0 + rr, 180)):
        for k in range(3):
            a = math.radians(a0 + 45 * k)
            pts.append((x, cy + rr * math.cos(a), cz + rr * math.sin(a)))
    pts.append(pts[0])
    return pts


def roller_cover_bundle(M):
    r = m.empty("STOCK.color.roller_cover_bundle")
    A, mat = M["A"], M["atlas"]
    R = .031
    places = [(-.012, .030, R, .02), (.012, -.030, R, -.03), (-.020, .028, 3 * R - .004, .05), (.006, -.026, 3 * R - .006, -.02)]
    rz = S.xf((0, 0, 0), (0, 0, -.32))
    for k, (x, y, z, a) in enumerate(places):
        roller_cover(r, f"cover{k}", M, rz @ S.xf((x, y, z), (0, PI / 2, a)))
    for x in (-.04, .045):
        pts = loop_yz(x, 2 * (.030 + R) + .002, 4 * R - .004, -.001, rr=.026)
        S.sweep("twine", pts, .0022, mat, r, A.uv("twine", 1), sides=3, M=rz)
    # bow on top
    zt = 4 * R - .004
    for s in (-1, 1):
        lp = [(.045, 0, zt), (.045 + s * .010, -.006, zt + .006), (.045 + s * .022, 0, zt + .004), (.045 + s * .012, .006, zt + .002),
              (.045, 0, zt)]
        S.sweep("bow", lp, .0018, mat, r, A.uv("twine2", 1), sides=3, M=rz)
        S.sweep("tail", [(.045, 0, zt), (.045 + s * .006, -.012, zt - .004), (.045 + s * .014, -.020, zt - .016)], .0016, mat, r,
                A.uv("twine2", 1), sides=3, M=rz)
    return r, {"label": "롤러 덮개 묶음", "display": ["shelf", "counter"]}


# ---------------------------------------------------------------- 7 pigment sacks

def sack(r, name, M, loc, H, Rr, mat, seed, a0=0.0, sq=.72):
    A = M["A"]
    rng = RNG(seed)
    prof = [(0, 0), (Rr * .86, 0), (Rr * 1.03, .12 * H), (Rr * 1.02, .45 * H), (Rr * .80, .72 * H),
            (Rr * .40, .84 * H), (.017, .87 * H), (.028, .91 * H), (.038, .97 * H), (0, .985 * H)]
    Mx = S.xf(loc, (0, 0, a0))
    o = S.lathe(name, prof, mat, r, (0, 0, 2.5, 2.5), Mx, segs=11)
    ph = rng.uniform(0, TAU, 3)
    for v in o.data.vertices:
        x, y, z = v.co
        a = math.atan2(y, x)
        t = z / H
        k = 1 + .06 * math.sin(5 * a + ph[0]) * t + .04 * math.sin(3 * a + ph[1])
        if t > .88:
            k *= 1 + .30 * math.sin(7 * a + ph[2])
        v.co.x, v.co.y = x * k, y * k * sq
    # twine tie with two tails
    zt = .87 * H
    pts = [(.020 * math.cos(TAU * i / 7), .020 * sq * math.sin(TAU * i / 7), zt) for i in range(8)]
    S.sweep(name + " tie", pts, .0026, M["atlas"], r, A.uv("twine", 1), sides=3, M=Mx)
    for s in (-1, 1):
        S.sweep(name + " tail", [(s * .016, -.010, zt), (s * .028, -.020, zt - .012), (s * .030, -.024, zt - .030)], .0017,
                M["atlas"], r, A.uv("twine2", 1), sides=3, M=Mx)


def pigment_sacks(M):
    r = m.empty("STOCK.color.pigment_sacks")
    sack(r, "sack red", M, (.004, .030, 0), .245, .062, M["sack_red"], 71, .2)
    sack(r, "sack yellow", M, (-.090, -.020, 0), .200, .058, M["sack_yellow"], 72, -.3)
    sack(r, "sack blue", M, (.090, -.012, 0), .205, .060, M["sack_blue"], 73, .5)
    return r, {"label": "안료 자루", "display": ["shelf", "counter"]}


# ---------------------------------------------------------------- 8 stir stick bundles

def stick_bundle(r, name, M, loc, a, mat, seed, n_across=3, layers=8, L=.215):
    A = M["A"]
    rng = RNG(seed)
    Mx = S.xf(loc, (0, 0, a))
    w, t = .024, .0042
    for j in range(layers):
        for i in range(n_across - (j % 2)):
            x = rng.uniform(-.012, .012)
            y = (i - (n_across - 1 - (j % 2)) / 2) * (w + .0005)
            z = j * (t + .0002) + t / 2
            S.box(f"{name} stick", (L, w, t), mat, r, M=Mx @ S.xf((x, y, z), (0, rng.uniform(-.02, .02), rng.uniform(-.04, .04))),
                  rect=(0, 0, 1, .12), skip=("bottom",))
    hh = layers * (t + .0002)
    ww = n_across * (w + .0005) + .002
    for x, key in ((-.040, "twine"), (.043, "twine2")):
        S.sweep(name + " twine", loop_yz(x, ww, hh + .002, -.0005, rr=.004), .0019, M["atlas"], r, A.uv(key, 1),
                sides=3, M=Mx)


def stir_stick_bundles(M):
    r = m.empty("STOCK.color.stir_stick_bundles")
    stick_bundle(r, "back", M, (-.012, .034, 0), -.10, M["stick_light"], 81)
    stick_bundle(r, "front", M, (.015, -.036, 0), .12, M["stick_dark"], 82)
    return r, {"label": "젓는 막대 묶음", "display": ["shelf", "counter"]}


# ---------------------------------------------------------------- 9 tube box

def paint_tube(r, name, M, L, R, cap, Mx):
    """Crimped tube along +Y (stock_color style): flat crimp -> round body -> shoulder -> cap."""
    A, mat = M["A"], M["atlas"]
    sides = 6
    rings = [(0.0, 1.38, .12), (.12 * L, 1.30, .45), (.5 * L, 1.10, .80), (.9 * L, 1.0, 1.0), (L, .55, .62)]
    verts, faces, fuvs = [], [], []
    rect = A.uv("tube", 1)
    W = sides + 1
    for j, (yy, ka, kb) in enumerate(rings):
        for i in range(W):
            aa = TAU * i / sides
            verts.append((R * ka * math.cos(aa), yy, R * kb + R * kb * math.sin(aa)))
    for j in range(len(rings) - 1):
        for i in range(sides):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
            v0, v1 = rings[j][0] / L, rings[j + 1][0] / L
            fuvs.append([S._map(rect, i / sides, v0), S._map(rect, (i + 1) / sides, v0),
                         S._map(rect, (i + 1) / sides, v1), S._map(rect, i / sides, v1)])
    S.mk(name, verts, faces, fuvs, mat, r, Mx, smooth_faces=True)
    S.cyl(name + " cap", R * .60, .018, cap, r, Mx @ S.xf((0, L - .001, R * .62), (-PI / 2, 0, 0)), 8,
          side=(0, 0, 1, 1), top=(0, 0, 1, 1))


def tube_box_open(M):
    r = m.empty("STOCK.color.tube_box_open")
    A, mat = M["A"], M["atlas"]
    BW, BD, BH, t = .225, .195, .052, .004
    S.box("box floor", (BW - 2 * t, BD - 2 * t, t), mat, r, loc=(0, 0, t / 2), rect=A.uv("cardboard_in"),
          skip=("bottom", "front", "back", "left", "right"))
    for nm, sz, lc, h in (("front", (BW - 2 * t, t, BH * .72), (0, -BD / 2 + t / 2, 0), BH * .72),
                          ("back", (BW - 2 * t, t, BH), (0, BD / 2 - t / 2, 0), BH),
                          ("left", (t, BD, BH), (-BW / 2 + t / 2, 0, 0), BH), ("right", (t, BD, BH), (BW / 2 - t / 2, 0, 0), BH)):
        S.box("box " + nm, sz, mat, r, loc=(lc[0], lc[1], h / 2), rect=A.uv("cardboard"), skip=("bottom",))
    for k, col in enumerate(["red", "yellow", "blue", "green", "white"]):
        x = -.076 + k * .034
        Mx = S.xf((x, -.086, t), (0, 0, -.18 + .012 * k)) @ S.xf((0, 0, 0), (.16, 0, 0))
        paint_tube(r, f"tube{k}", M, .150, .0185, M["cap_" + col], Mx)
    return r, {"label": "물감 튜브 상자", "display": ["shelf", "counter"]}


# ---------------------------------------------------------------- 10 empty jars

def jar(r, name, M, loc, R, H, a0=0.0):
    prof = [(0, 0), (R * .94, 0), (R, .008), (R, H * .80), (R * .80, H * .89), (R * .80, H * .975), (R * .76, H)]
    S.lathe(name, prof, M["glass"], r, (0, 0, 1, 1), S.xf(loc, (0, 0, a0)), segs=12)
    S.cyl(name + " thread", R * .82, .004, M["atlas"], r, S.xf((loc[0], loc[1], H * .93)), 12, side=M["A"].dot("glass_rim"))


def empty_jars(M):
    r = m.empty("STOCK.color.empty_jars")
    jar(r, "jar a", M, (-.058, .022, 0), .036, .124)
    jar(r, "jar b", M, (.058, .030, 0), .037, .104)
    jar(r, "jar c", M, (-.004, -.030, 0), .031, .078)
    jar(r, "jar d", M, (.054, -.048, 0), .028, .056)
    return r, {"label": "빈 유리병 무리", "display": ["shelf", "back", "counter"]}


# ---------------------------------------------------------------- 11 brush cup

def up_brush(r, name, M, base, tilt, L, kind, handle, bristle, w=.012):
    """Brush standing bristles-up: handle from base along tilt direction, ferrule, bristle tuft."""
    A, mat = M["A"], M["atlas"]
    d = Vector(tilt).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    T = Matrix.Translation(Vector(base)) @ q
    S.cyl(name + " handle", .0052, L, mat, r, T, 6, side=A.dot(handle), r2=.0040)
    if kind == "flat":
        S.box(name + " ferrule", (w, w * .38, .024), mat, r, M=T @ S.xf((0, 0, L + .012)), rect=A.dot("steel"), skip=())
        S.cyl(name + " bristle", w * .55, .034, mat, r, T @ S.xf((0, 0, L + .024)) @ S.xf(scale=(1, .36, 1)), 6,
              side=A.dot(bristle), top=A.dot("bristle_d"), r2=w * .58)
    else:
        S.cyl(name + " ferrule", .0048, .020, mat, r, T @ S.xf((0, 0, L)), 6, side=A.dot("brass"), r2=.0042)
        S.cyl(name + " bristle", .0052, .030, mat, r, T @ S.xf((0, 0, L + .020)), 6, side=A.dot(bristle), r2=.0006)


def brush_cup(M):
    r = m.empty("STOCK.color.brush_cup")
    A, mat = M["A"], M["atlas"]
    R, H = .047, .118
    S.cyl("cup", R, H, M["cup"], r, None, 16, side=(0, 0, 1.6, 1))
    S.cyl("cup rim", R + .0018, .005, M["cup"], r, S.xf((0, 0, H - .005)), 16, side=(0, 0, 1.6, .05))
    S.cyl("cup inside", R - .001, .001, mat, r, S.xf((0, 0, H - .022)), 16, top=A.dot("dark"))
    specs = [((-.016, .006), (-.30, .05, 1), .165, "flat", "h_blue", "bristle_s", .028),
             ((-.004, -.012), (-.10, -.12, 1), .185, "round", "h_wood", "bristle_s", 0),
             ((.006, .010), (.02, .10, 1), .195, "round", "h_brown", "bristle_d", 0),
             ((.014, -.004), (.18, -.03, 1), .175, "flat", "h_black", "bristle_d", .020),
             ((.022, .012), (.32, .10, 1), .175, "round", "h_red", "bristle_s", 0),
             ((-.010, .018), (-.12, .22, 1), .170, "round", "h_wood", "bristle_l", 0),
             ((.004, -.020), (.10, -.25, 1), .150, "flat", "h_brown", "bristle_s", .018)]
    for k, (xy, tl, L, kind, hd, bm, w) in enumerate(specs):
        up_brush(r, f"brush{k}", M, (xy[0], xy[1], .02), tl, L, kind, hd, bm, w or .012)
    return r, {"label": "붓 꽂힌 깡통", "display": ["back", "shelf", "counter"]}


# ---------------------------------------------------------------- 12 tester pots

def tester_pot_row(M):
    r = m.empty("STOCK.color.tester_pot_row")
    A, mat = M["A"], M["atlas"]
    R = .0215
    for k, col in enumerate(["yellow", "orange", "red", "green", "blue", "violet"]):
        x = -.125 + k * .050
        Mx = S.xf((x, .0015 * ((k * 5) % 3 - 1), 0), (0, 0, k * 1.3))
        tm = M["cap_" + col]
        S.lathe(f"pot{k}", [(R * .92, 0), (R, .004), (R, .028), (R * .86, .033), (R * .86, .036)], tm, r, (0, 0, 2, .5), Mx,
                segs=12)
        S.cyl(f"pot{k} lid", R + .0012, .017, tm, r, Mx @ S.xf((0, 0, .035)), 12, side=(0, 0, 2, .4), top=(0, 0, 1, 1))
    return r, {"label": "견본 페인트 병 줄", "display": ["shelf", "back", "counter"]}


BUILD = [spray_can_row, roller_cover_bundle, pigment_sacks, stir_stick_bundles, tube_box_open, empty_jars, brush_cup,
         tester_pot_row]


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
