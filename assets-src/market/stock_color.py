"""COLOR background stock (stock_color) — bulk goods for the paint & pigment shop shelves.

Run (headless):
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup \
        --python assets-src/market/stock_color.py                # build + export + previews
    ... --python assets-src/market/stock_color.py -- dev can_trio big_cans   # quick look, no export

Modules follow STOCK.md (COLOR table). Everything opaque shares ONE atlas (can wraps with drips, lids with paint
rings, pail plastics, chip strips, tube wraps, powders); jar glass is a flat alpha material. Labels carry
numbers and colour swatches only. Unlike DECOR.paint_cans (big unlabelled tins on the floor) these are small
labelled retail cans, plastic pails and pigment goods.
"""
import sys, math, random
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_core as m  # noqa: E402
import mci_common as c  # noqa: E402
import stock_common_mci as S  # noqa: E402

KIT = "stock_color"
SHOP = "color"
TAU = math.tau
PI = math.pi
P = "stock color "

SPEC = {
    "can_trio": (.26, .12, .10), "pigment_jars": (.30, .12, .10), "tube_box": (.22, .06, .15),
    "big_cans": (.30, .26, .18), "chip_fans": (.25, .04, .12), "top_buckets": (.55, .60, .30),
    "floor_buckets": (.55, .60, .40),
}

# paint colours (sRGB), a touch below the reference props' saturation
PAINT = {"red": (.76, .17, .11), "blue": (.15, .30, .60), "yellow": (.93, .73, .14), "green": (.14, .50, .30),
         "cream": (.91, .87, .76), "orange": (.93, .45, .12), "teal": (.07, .52, .55), "violet": (.44, .23, .53)}
CANS = list(PAINT)
POWDER = [(.16, .23, .66), (.82, .16, .09), (.93, .72, .10), (.02, .48, .40), (.60, .28, .12), (.52, .24, .58),
          (.93, .92, .88), (.95, .46, .08), (.90, .30, .52), (.12, .53, .78), (.36, .54, .14), (.35, .22, .13),
          (.10, .10, .10), (.0, .62, .64), (.72, .58, .35), (.66, .08, .16)]
HUES = [(.85, .2, .14), (.95, .55, .12), (.95, .82, .2), (.45, .7, .2), (.1, .55, .35), (.05, .55, .62), (.15, .35, .7),
        (.38, .25, .65), (.7, .25, .55), (.9, .45, .55), (.6, .4, .25), (.55, .6, .62), (.75, .7, .55), (.3, .45, .4),
        (.85, .65, .5), (.5, .2, .2)]


def shade(col, k):
    """k < 0 darker, k > 0 lighter (toward a warm white)."""
    col = np.array(col, float)
    return tuple(col + (np.array((.96, .95, .92)) - col) * k) if k > 0 else tuple(col * (1 + k))


# ---------------------------------------------------------------- textures

def drips(cv, rng, col, n, y0, ymax, wmin=1.2, wmax=2.6, x0=0, x1=None, rough=.22):
    x1 = cv.w if x1 is None else x1
    cov = np.zeros((cv.h, cv.w))
    for _ in range(n):
        x = rng.uniform(x0, x1)
        L = rng.uniform(3, ymax - y0)
        w = rng.uniform(wmin, wmax)
        cov = np.maximum(cov, cv.capsule((x, y0), (x + rng.uniform(-.6, .6), y0 + L), w))
        cov = np.maximum(cov, cv.circle((x, y0 + L), w * 1.35))
    cov = np.maximum(cov, cv.rect(x0, 0, x1, y0 + 1.5))
    cv.paint(cov, shade(col, -.08), rough=rough, metal=0.0, h=.35)
    return cov


def can_wrap(col, number, seed, w=128, h=56):
    """Can side, u around / v up: steel chimes, full colour wrap, white band with number + swatch, drips."""
    rng = S.RNG(seed)
    r = random.Random(seed)
    cv = c.Canvas(w, h, bg=(.66, .66, .64), rough=.35, metal=.85)
    cv.rgb *= (.92 + .1 * c.noise(h, w, 8, rng, 3)[..., None])
    cv.paint(cv.rect(0, 5, w, h - 5), col, rough=.45, metal=0.0)
    cv.rgb *= (.94 + .08 * c.noise(h, w, 5, rng, 3)[..., None])
    by0, by1 = h * .52, h * .78
    cv.paint(cv.rect(0, by0, w, by1), (.93, .92, .87), rough=.6)
    for k in range(2):
        x = w * (.25 + .5 * k)
        cv.paint(cv.rect(x - 22, by0 + 2.5, x - 8, by1 - 2.5), col)
        S.text(cv, number, x + 6, (by0 + by1) / 2, 6.5, (.15, .14, .14), bold=.02, align="left")
    cv.paint(cv.rect(0, by0 - 1.5, w, by0), shade(col, -.35))
    for y in (2.5, h - 2.5):
        cv.paint(cv.rect(0, y - .8, w, y + .8), None, h=.5)
    drips(cv, rng, col, r.randint(4, 7), 5, h * .7)
    cv.grime(rng, .18, 3)
    return cv


def can_lid(col, seed, n=64):
    rng = S.RNG(seed)
    cv = c.Canvas(n, n, bg=(.68, .68, .66), rough=.32, metal=.85)
    cv.rgb *= (.9 + .12 * c.noise(n, n, 6, rng, 3)[..., None])
    cen = (n / 2, n / 2)
    for rr, hh in ((n * .47, .6), (n * .40, -.5), (n * .30, .3)):
        cv.paint(cv.ring(cen, rr, 1.6), None, h=hh)
        cv.rgb *= (1 - .12 * cv.ring(cen, rr, 1.6)[..., None])
    ring = cv.ring(cen, n * .44, 4.5) * c.smooth(c.noise(n, n, 6, rng, 3), .3, .55)
    smear = cv.circle((cen[0] + rng.uniform(-8, 8), cen[1] + rng.uniform(-8, 8)), n * .12) * \
        c.smooth(c.noise(n, n, 10, rng, 3), .45, .6)
    cv.paint(np.maximum(ring, smear), col, rough=.25, metal=0.0, h=.3)
    cv.grime(rng, .2, 3)
    return cv


def pail_wrap(col, drip_cols, seed, w=128, h=48):
    rng = S.RNG(seed)
    cv = S.cell(w, h, col, .5, 0, seed, var=.05, grime=.12)
    cv.paint(cv.rect(0, h * .55, w, h * .62), None, h=-.4)
    cv.rgb *= (1 - .08 * cv.rect(0, h * .55, w, h * .62)[..., None])
    for k, dc in enumerate(drip_cols):
        x0 = w * k / len(drip_cols)
        drips(cv, rng, dc, 3, 0, h * .8, 1.4, 3.2, x0 + 4, x0 + w / len(drip_cols) - 4)
    return cv


def pail_lid(col, drip, seed, n=64):
    rng = S.RNG(seed)
    cv = S.cell(n, n, col, .45, 0, seed, var=.04, grime=.15)
    cen = (n / 2, n / 2)
    for rr in (n * .46, n * .36, n * .22):
        cv.paint(cv.ring(cen, rr, 1.5), None, h=.5)
        cv.rgb *= (1 - .08 * cv.ring(cen, rr, 1.5)[..., None])
    sp = c.smooth(c.noise(n, n, 7, rng, 4), .62, .7) * cv.circle(cen, n * .45)
    cv.paint(sp, drip, rough=.3, h=.2)
    return cv


def chip_strip(hue, seed, w=24, h=96):
    """Colour sample strip: five chips light -> dark, white margins, tiny code ticks."""
    cv = c.Canvas(w, h, bg=(.95, .94, .91), rough=.6)
    for k in range(5):
        y0 = 4 + k * 17.6
        cv.paint(cv.rect(3, y0, w - 3, y0 + 14.5), shade(hue, .55 - .28 * k), rough=.5)
        cv.paint(cv.rect(4, y0 + 12.3, 9, y0 + 13.1), (.35, .35, .35), opacity=.5)
    cv.paint(cv.circle((w / 2, h - 4.5), 2.2), (.25, .25, .25))
    return cv


def deck_edge(w=96, h=24):
    cv = c.Canvas(w, h, bg=(.95, .94, .91), rough=.6)
    rng = random.Random(4)
    for x in range(0, w, 2):
        cv.paint(cv.rect(x, 0, x + 1.2, h), shade(HUES[rng.randrange(len(HUES))], rng.uniform(-.2, .4)))
    return cv


def tube_wrap(col, number, seed, w=32, h=64):
    """Paint tube, u around / v from crimp (bottom) to shoulder (top)."""
    rng = S.RNG(seed)
    cv = c.Canvas(w, h, bg=(.74, .74, .72), rough=.3, metal=1.0)
    cv.rgb *= (.9 + .12 * c.noise(h, w, 10, rng, 3)[..., None])
    cv.paint(cv.rect(0, 8, w, h - 12), (.93, .92, .88), rough=.55, metal=0.0)
    cv.paint(cv.rect(0, 14, w, 34), col, rough=.5, metal=0.0)
    S.text(cv, number, w / 2, 42, 6, (.2, .2, .2), bold=.02)
    for y in range(h - 9, h, 2):
        cv.paint(cv.rect(0, y, w, y + 1), None, h=.6)
    smear = c.smooth(c.noise(h, w, 8, rng, 3), .64, .7) * (cv.Y < 10)
    cv.paint(smear, col, metal=0.0, rough=.3)
    return cv


def box_print(seed, w=128, h=20):
    rng = S.RNG(seed)
    alb, rough, hh = m.PRESETS["cardboard"](128, rng, (.62, .48, .32))
    cv = c.Canvas(w, h)
    cv.rgb, cv.rough, cv.hgt = alb[:h, :w], rough[:h, :w], hh[:h, :w] * .5
    cv.paint(cv.rect(3, 3, w - 3, h - 3), (.92, .9, .84))
    for k in range(8):
        x0 = 7 + k * 12.5
        cv.paint(cv.rect(x0, 6, x0 + 10, h - 6), list(PAINT.values())[k])
    S.text(cv, "24", w - 11, h / 2, 7, (.18, .16, .15), bold=.03)
    return cv


def powder(col, seed, n=32):
    rng = S.RNG(seed)
    cv = c.Canvas(n, n, bg=col, rough=.95)
    g = c.noise(n, n, 12, rng, 2)
    cv.rgb *= (.85 + .25 * g[..., None])
    cv.hgt = g * .6
    return cv


def jar_label(col, number, seed, w=32, h=32):
    rng = S.RNG(seed)
    cv = S.cell(w, h, (.90, .87, .76), .85, 0, seed, var=.04, grime=.25)
    cv.paint(cv.rect(2, 2, w - 2, h - 2) - cv.rect(3.2, 3.2, w - 3.2, h - 3.2), (.35, .27, .2))
    cv.paint(cv.rect(5, 6, w - 5, 15), col)
    S.text(cv, number, w / 2, 23, 6.5, (.15, .12, .1), bold=.02)
    return cv


def galv(seed, w=128, h=48):
    alb, rough, hh = m.PRESETS["galvanized"](128, S.RNG(seed), (.62, .64, .64))
    cv = c.Canvas(w, h, metal=.8)
    cv.rgb, cv.rough, cv.hgt = alb[:h, :w], rough[:h, :w], hh[:h, :w]
    for y in (h * .3, h * .7):
        cv.paint(cv.rect(0, y - 1.2, w, y + 1.2), None, h=.8)
    rng = S.RNG(seed + 1)
    drips(cv, rng, PAINT["blue"], 2, 0, h * .6, 1.2, 2.2, 10, 50)
    drips(cv, rng, PAINT["cream"], 3, 0, h * .7, 1.2, 2.2, 70, 120)
    return cv


def wood_cell(col, seed, n=32):
    alb, rough, hh = m.PRESETS["wood"](n, S.RNG(seed), col)
    cv = c.Canvas(n, n)
    cv.rgb, cv.rough, cv.hgt = alb, rough, hh * .5
    return cv


# ---------------------------------------------------------------- materials

def materials():
    M = {}
    A = S.Atlas(P + "atlas", 512, 512, bg=(.5, .5, .5))
    nums = ["101", "214", "330", "47", "512", "68", "705", "89"]
    for i, k in enumerate(CANS):
        A.put(f"can_{k}", can_wrap(PAINT[k], nums[i], 200 + i))
        if i == 3:
            A.newrow()
    A.newrow()
    for i, k in enumerate(CANS):
        A.put(f"lid_{k}", can_lid(PAINT[k], 220 + i))
    A.newrow()
    A.put("pail_white", pail_wrap((.90, .90, .87), [PAINT["red"], PAINT["blue"], PAINT["yellow"]], 230))
    A.put("pail_cream", pail_wrap((.86, .82, .70), [PAINT["green"], PAINT["orange"]], 231))
    A.put("pail_blue", pail_wrap((.42, .58, .70), [PAINT["cream"], PAINT["cream"]], 232))
    A.put("galv", galv(233))
    A.newrow()
    for i, hue in enumerate(HUES):
        A.put(f"strip{i}", chip_strip(hue, 240 + i))
    A.put("box_print", box_print(250))
    A.newrow()
    A.put("pail_lid_white", pail_lid((.90, .90, .87), PAINT["red"], 251))
    A.put("pail_lid_cream", pail_lid((.86, .82, .70), PAINT["green"], 252))
    for i, k in enumerate(["red", "blue", "yellow", "green", "orange", "teal", "violet", "cream"]):
        A.put(f"tube_{k}", tube_wrap(PAINT[k], str(10 + i * 7), 260 + i))
    A.put("cardboard", S.cell(64, 64, (.60, .47, .31), .85, 0, 270, var=.1, grime=.2))
    A.put("wood", wood_cell((.62, .45, .28), 271, 64))
    A.newrow()
    for i, col in enumerate(POWDER):
        A.put(f"powder{i}", powder(col, 280 + i))
    A.newrow()
    for i, k in enumerate(CANS):
        A.put(f"paint_{k}", S.cell(32, 32, shade(PAINT[k], -.05), .18, 0, 300 + i, var=.03, grime=0))
    for i in range(6):
        A.put(f"jlabel{i}", jar_label(POWDER[i], str(12 + i * 9), 310 + i))
    A.put("deck_edge", deck_edge(64, 24))
    A.newrow()
    solids = {"steel": ((.66, .66, .64), .35, .9), "wire": ((.45, .45, .44), .4, .9), "dark": ((.02, .02, .02), .9, 0),
              "cap_black": ((.05, .05, .05), .4, 0), "cap_white": ((.9, .89, .85), .4, 0), "plastic_white": ((.9, .9, .87), .45, 0),
              "plastic_cream": ((.86, .82, .70), .45, 0), "plastic_blue": ((.42, .58, .70), .45, 0),
              "bristle": ((.62, .50, .34), .8, 0), "handle_red": ((.65, .12, .08), .35, 0), "handle_black": ((.06, .06, .06), .35, 0),
              "grip": ((.12, .12, .13), .6, 0), "paper_white": ((.95, .94, .91), .6, 0), "murky": ((.33, .36, .38), .15, 0),
              "lid_gold": ((.72, .58, .30), .3, .9), "cardboard_dark": ((.42, .32, .21), .85, 0)}
    for i, (k, (col, ro, me)) in enumerate(solids.items()):
        A.put(k, S.cell(32, 32, col, ro, me, 330 + i, var=.04, grime=.04))
    M["A"] = A
    M["atlas"] = A.material(normal=.45)
    M["glass"] = m.flat(P + "glass", S.lin((.74, .82, .80)), 0, .05, alpha=.13)
    return M


# ---------------------------------------------------------------- parts

def paint_can(r, name, M, loc, R, H, col, a0=0.0, lid="closed", bail=None, segs=14, tilt=None):
    """Retail paint can standing at loc (bottom). lid: closed / ajar / none. bail: None / 'up' / 'down'."""
    A, mat = M["A"], M["atlas"]
    x, y, z = loc
    Mx = S.xf((x, y, z), (0, 0, a0))
    S.cyl(name + " body", R, H, mat, r, Mx, segs, side=A.uv(f"can_{col}", 1))
    S.cyl(name + " top chime", R + .0022, .006, mat, r, Mx @ S.xf((0, 0, H - .005)), segs, side=A.dot("steel"))
    S.cyl(name + " foot chime", R + .0018, .006, mat, r, Mx, segs, side=A.dot("steel"))
    if lid == "closed":
        S.cyl(name + " lid", R, .001, mat, r, Mx @ S.xf((0, 0, H - .002)), segs, top=A.uv(f"lid_{col}", 1))
    else:
        S.cyl(name + " paint", R - .001, .001, mat, r, Mx @ S.xf((0, 0, H - .016)), segs, top=A.uv(f"paint_{col}"))
        if lid == "ajar":
            S.cyl(name + " lid", R + .0015, .005, mat, r,
                  Mx @ S.xf((R * .25, -R * .1, H + .004), (math.radians(9), math.radians(-6), 0)), segs,
                  side=A.dot("steel"), top=A.uv(f"lid_{col}", 1))
    if bail:
        ze = H - .022
        for s in (-1, 1):
            S.box(name + " ear", (.006, .014, .014), mat, r, M=Mx @ S.xf((s * (R + .002), 0, ze)), rect=A.dot("steel"))
        pts = []
        for k in range(11):
            t = PI * k / 10
            if bail == "up":
                pts.append(((R + .004) * math.cos(t), -.004 * math.sin(t), ze + .052 * math.sin(t) ** 1.2))
            else:
                pts.append(((R + .004) * math.cos(t), -(R + .004) * math.sin(t), ze - .05 * math.sin(t) ** 1.5))
        S.sweep(name + " bail", pts, .0016, mat, r, A.dot("wire"), sides=4, M=Mx)
        if bail == "up":
            S.cyl(name + " grip", .006, .05, mat, r, Mx @ S.xf((-.025, -.004, ze + .052), (0, PI / 2, 0)), 6,
                  side=A.dot("handle_black"))


def pail(r, name, M, loc, R0, R1, H, wrap, a0=0.0, lid=None, rimkey="plastic_white", segs=14):
    A, mat = M["A"], M["atlas"]
    x, y, z = loc
    Mx = S.xf((x, y, z), (0, 0, a0))
    S.cyl(name + " side", R0, H - .014, mat, r, Mx, segs, side=A.uv(wrap, 1), r2=R0 + (R1 - R0) * (H - .014) / H)
    S.cyl(name + " rim", R1 + .004, .016, mat, r, Mx @ S.xf((0, 0, H - .016)), segs, side=A.dot(rimkey),
          r2=R1 + .005)
    if lid:
        S.cyl(name + " lid", R1 + .006, .012, mat, r, Mx @ S.xf((0, 0, H - .004)), segs, side=A.dot(rimkey),
              top=A.uv(lid, 1))


def paint_tube(r, name, M, L, R, cell, cap, Mx):
    """Crimped tube along +Y: flat crimp (y=0) -> round body -> shoulder -> cap (6 sides)."""
    A, mat = M["A"], M["atlas"]
    sides = 6
    rings = [(0.0, 1.35, .14), (.45 * L, 1.12, .7), (.9 * L, 1.0, 1.0), (L, .45, .45)]
    verts, faces, fuvs = [], [], []
    rect = A.uv(cell, 1)
    W = sides + 1
    for j, (yy, ka, kb) in enumerate(rings):
        for i in range(W):
            a = TAU * i / sides
            verts.append((R * ka * math.cos(a), yy, R + R * kb * math.sin(a)))
    for j in range(len(rings) - 1):
        for i in range(sides):
            faces.append((j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i))
            v0, v1 = rings[j][0] / L, rings[j + 1][0] / L
            fuvs.append([S._map(rect, i / sides, v0), S._map(rect, (i + 1) / sides, v0),
                         S._map(rect, (i + 1) / sides, v1), S._map(rect, i / sides, v1)])
    S.mk(name, verts, faces, fuvs, mat, r, Mx, smooth_faces=True)
    S.cyl(name + " cap", R * .55, .013, mat, r, Mx @ S.xf((0, L - .001, R), (-PI / 2, 0, 0)), 6, side=A.dot(cap),
          top=A.dot(cap), z0=0)


def jar(r, name, M, loc, R, H, pcol, fill, capkey, label, a0):
    A, mat = M["A"], M["atlas"]
    x, y, z = loc
    Mx = S.xf((x, y, z), (0, 0, a0))
    S.cyl(name + " glass", R, H, M["glass"], r, Mx, 12, side=A.dot("paper_white"))
    S.cyl(name + " powder", R - .0022, fill, mat, r, Mx @ S.xf((0, 0, .002)), 12, side=A.uv(f"powder{pcol}", 2),
          top=A.uv(f"powder{pcol}", 2))
    S.cyl(name + " cap", R + .0012, .017, mat, r, Mx @ S.xf((0, 0, H - .006)), 12, side=A.dot(capkey), top=A.dot(capkey))
    S.arc(name + " label", R + .0006, -PI / 2 - .55, -PI / 2 + .55, H * .25, H * .25 + .026, mat, r,
          A.uv(f"jlabel{label}", 1), M=S.xf((x, y, z)))


def brush(r, name, M, base, tip_dir, L, wbr, handle, paint):
    """Flat brush: handle from base along tip_dir... bristles at the base end (stuck into the bucket)."""
    A, mat = M["A"], M["atlas"]
    d = Vector(tip_dir).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    T = Matrix.Translation(Vector(base)) @ q
    S.box(name + " bristles", (wbr, wbr * .4, .04), mat, r, M=T @ S.xf((0, 0, .02)),
          rects={"front": A.dot(paint), "back": A.dot(paint), "top": A.dot("bristle")}, rect=A.dot("bristle"), skip=())
    S.cyl(name + " ferrule", wbr * .55, .028, mat, r, T @ S.xf((0, 0, .038)), 8, side=A.dot("steel"))
    S.cyl(name + " handle", .0065, L, mat, r, T @ S.xf((0, 0, .064)), 6, side=A.dot(handle), r2=.0048,
          top=A.dot(handle))


# ---------------------------------------------------------------- modules

def can_trio(M):
    r = m.empty("STOCK.color.can_trio")
    for k, (x, y, col, lid, a0) in enumerate(((-.087, .006, "red", "closed", .4), (0, -.006, "cream", "closed", 2.0),
                                              (.087, .004, "blue", "ajar", 4.1))):
        paint_can(r, f"can {k}", M, (x, y, 0), .042, .104, col, a0, lid)
    return r, {"label": "작은 페인트 깡통", "display": ["shelf", "counter"]}


def pigment_jars(M):
    r = m.empty("STOCK.color.pigment_jars")
    rng = random.Random(7)
    cols = [0, 1, 2, 3, 4, 5]
    for k, pc in enumerate(cols):
        x = -.12 + k * .048
        y = -.02 if k % 2 == 0 else .02
        jar(r, f"jar {k}", M, (x, y, 0), .029, .1 + rng.uniform(-.004, .004), pc, rng.uniform(.055, .078),
            ["cap_black", "lid_gold", "cap_white"][k % 3], k, rng.uniform(-.2, .2))
    return r, {"label": "안료 유리병", "display": ["shelf", "back"]}


def tube_box(M):
    r = m.empty("STOCK.color.tube_box")
    A, mat = M["A"], M["atlas"]
    # counter display box: low printed front so the tube caps show, full-height back and sides
    W, D, H, Hf, t = .22, .15, .056, .03, .003
    cb = A.uv("cardboard", 2)
    S.box("box floor", (W, D, .003), mat, r, M=S.xf((0, 0, .0015)), rect=cb)
    S.box("box front", (W, t, Hf), mat, r, M=S.xf((0, -D / 2 + t / 2, Hf / 2)), rect=cb, rects={"front": A.uv("box_print", 1)})
    S.box("box back", (W, t, H), mat, r, M=S.xf((0, D / 2 - t / 2, H / 2)), rect=cb)
    for s in (-1, 1):
        pts = [(-D / 2, 0), (D / 2, 0), (D / 2, H), (-D / 2 + .03, H), (-D / 2, Hf)]
        S.plate("box side", pts, t, mat, r, cb, side=A.dot("cardboard_dark"),
                M=S.xf((s * (W / 2 - t / 2), 0, 0), (0, 0, PI / 2)))
    cols = ["red", "yellow", "blue", "green", "orange", "violet", "teal", "cream", "red"]
    caps = ["cap_black", "cap_white"]
    rng = random.Random(3)
    R = .0098
    for k, col in enumerate(cols):
        x = -W / 2 + .013 + k * .0216
        L = rng.uniform(.112, .124)
        y0 = -D / 2 + .018 + rng.uniform(0, .006)
        Mx = S.xf((x, y0 + L + .012, .003), (0, 0, PI)) if k % 4 != 2 else S.xf((x, y0, .003))
        paint_tube(r, f"tube {k}", M, L, R, f"tube_{col}", caps[k % 2], Mx)
    for k, (x, y, ang, col) in enumerate(((-.03, -.02, 1.45, "teal"), (.01, .015, 1.62, "orange"), (.045, -.03, 1.5, "blue"))):
        Mx = S.xf((x, y, .0195 + .0005 * k), (0, 0, ang)) @ S.xf((0, -.06, 0))
        paint_tube(r, f"top tube {k}", M, .118, R, f"tube_{col}", caps[k % 2], Mx)
    return r, {"label": "물감 튜브 상자", "display": ["shelf", "counter"]}


def big_cans(M):
    r = m.empty("STOCK.color.big_cans")
    paint_can(r, "can a", M, (-.076, -.014, 0), .071, .225, "green", 1.0, "closed", bail="up", segs=16)
    paint_can(r, "can b", M, (.077, .016, 0), .071, .225, "orange", 3.3, "closed", bail="down", segs=16)
    return r, {"label": "큰 페인트 통", "display": ["back", "shelf"]}


def fan(r, name, M, piv, base, spread, n, keys, z0=0.0, L=.11, Wd=.023, T=.0012):
    A, mat = M["A"], M["atlas"]
    for k in range(n):
        ang = base + spread * k / (n - 1)
        Mx = S.xf((piv[0], piv[1], z0 + T / 2 + k * T), (0, 0, ang)) @ S.xf((L / 2 - .006, 0, 0), (0, 0, -PI / 2))
        S.box(f"{name} strip", (Wd, L, T), mat, r, M=Mx, rect=A.dot("paper_white"),
              rects={"top": A.uv(f"strip{keys[k % len(keys)]}", 1.5)})
    S.cyl(name + " rivet", .0042, n * T + .0016, mat, r, S.xf((piv[0], piv[1], z0)), 8, side=A.dot("steel"),
          top=A.dot("steel"))


def chip_fans(M):
    r = m.empty("STOCK.color.chip_fans")
    A, mat = M["A"], M["atlas"]
    # closed deck under the middle fan
    S.box("deck", (.023, .11, .028), mat, r, M=S.xf((.0, .026, .014), (0, 0, .1 + PI / 2)), rect=A.uv("deck_edge", 1),
          rects={"top": A.uv("strip3", 1.5)})
    S.box("deck 2", (.023, .11, .012), mat, r, M=S.xf((.035, .03, .034), (0, 0, -.12 + PI / 2)), rect=A.uv("deck_edge", 1),
          rects={"top": A.uv("strip10", 1.5)})
    fan(r, "fan a", M, (-.115, -.036), math.radians(-8), math.radians(55), 8, [0, 1, 2, 3, 4, 5, 6, 7])
    fan(r, "fan b", M, (-.05, .018), math.radians(-24), math.radians(34), 7, [8, 9, 10, 11, 12, 13, 14], z0=.028)
    fan(r, "fan c", M, (.025, -.046), math.radians(4), math.radians(46), 8, [15, 6, 7, 0, 1, 2, 3, 4])
    return r, {"label": "색상 견본 부채", "display": ["shelf", "counter"]}


def top_buckets(M):
    r = m.empty("STOCK.color.top_buckets")
    # nested pails, lid on top, two small cans on the lid
    px, py = -.142, .0
    for k, (wrap, rim) in enumerate((("pail_white", "plastic_white"), ("pail_cream", "plastic_cream"), ("pail_blue", "plastic_blue"))):
        pail(r, f"pail {k}", M, (px, py, k * .038), .116, .133 - .003 * k, .25, wrap, a0=k * 1.9,
             lid="pail_lid_white" if k == 2 else None, rimkey=rim)
    zt = 2 * .038 + .25 + .008
    paint_can(r, "lid can a", M, (px + .01, py - .02, zt), .042, .104, "yellow", .8, "closed")
    paint_can(r, "lid can b", M, (px - .004, py - .012, zt + .110), .042, .104, "violet", 2.6, "closed")
    # big can columns
    paint_can(r, "col a 0", M, (.07, -.05, 0), .07, .19, "blue", .3, "closed", bail="down", segs=14)
    paint_can(r, "col a 1", M, (.073, -.046, .196), .07, .19, "red", 2.2, "closed", segs=14)
    paint_can(r, "col a 2", M, (.066, -.05, .392), .042, .104, "teal", 4.0, "closed")
    paint_can(r, "col b 0", M, (.207, .052, 0), .07, .19, "cream", 1.4, "closed", bail="up", segs=14)
    paint_can(r, "col b 1", M, (.21, .06, .196), .042, .104, "orange", 5.0, "ajar")
    return r, {"label": "들통 더미", "display": ["top"]}


def floor_buckets(M):
    r = m.empty("STOCK.color.floor_buckets")
    A, mat = M["A"], M["atlas"]
    # 20 L pail with lid and wire handle, a big can on its lid
    px, py, H = -.115, -.02, .36
    pail(r, "big pail", M, (px, py, 0), .138, .152, H, "pail_white", a0=.6, lid="pail_lid_white")
    ze = H - .04
    Rh = .158
    pts = [(px + Rh * math.cos(t), py - Rh * math.sin(t), ze - .1 * math.sin(t) ** 1.3) for t in np.linspace(0, PI, 11)]
    S.sweep("pail handle", pts, .0022, mat, r, A.dot("wire"), sides=4)
    S.cyl("pail grip", .009, .07, mat, r, S.xf((px - .035, py - Rh - .002, ze - .1), (0, PI / 2, 0)), 6, side=A.dot("grip"),
          z0=0)
    for s in (-1, 1):
        S.box("pail ear", (.012, .02, .022), mat, r, M=S.xf((px + s * .153, py, ze)), rect=A.dot("plastic_white"))
    paint_can(r, "pail top can", M, (px + .015, py + .01, H + .008), .071, .19, "red", 2.4, "closed", bail="down", segs=14)
    # galvanised bucket with murky water and brushes
    bx, by = .195, .055
    S.cyl("bucket", .105, .2, mat, r, S.xf((bx, by, 0), (0, 0, .5)), 14, side=A.uv("galv", 1), r2=.124)
    S.cyl("bucket rim", .126, .008, mat, r, S.xf((bx, by, .195)), 14, side=A.dot("steel"))
    S.cyl("bucket water", .118, .001, mat, r, S.xf((bx, by, .155)), 14, top=A.dot("murky"))
    rng = random.Random(9)
    brushes = [((-.04, -.03), (-.35, -.25, 1), .2, "handle_red", "paint_blue"), ((.03, -.035), (.3, -.35, 1), .22, "wood", "paint_red"),
               ((.0, .04), (.05, .4, 1), .25, "handle_black", "paint_cream"), ((-.045, .03), (-.4, .3, 1), .19, "wood", "paint_green"),
               ((.045, .02), (.42, .15, 1), .2, "handle_red", "paint_yellow")]
    for k, ((dx, dy), d, L, hk, pk) in enumerate(brushes):
        brush(r, f"brush {k}", M, (bx + dx, by + dy, .1), d, L, .035 + .01 * (k % 2),
              hk, pk)
    # small can lying on its side in front
    S.cyl("lying can", .042, .104, mat, r, S.xf((.15, -.13, .044), (0, PI / 2, .25)), 14, side=A.uv("can_yellow", 1),
          bottom=A.dot("steel"), top=A.uv("lid_yellow", 1), z0=-.052)
    return r, {"label": "바닥 들통 더미", "display": ["floor"]}


BUILD = [can_trio, pigment_jars, tube_box, big_cans, chip_fans, top_buckets, floor_buckets]

if __name__ == "__main__":
    S.run(KIT, SHOP, BUILD, SPEC, materials)
